"""Market data for the bot, as the plain bar dicts tjl/ uses (oldest first, ET times, session labels).

Free plan (FEED "iex"): consolidated SIP bars are used up to now - 16 min (volume, premarket high, RVOL);
the newest minutes come from IEX bars and the IEX last trade: prices as they are, volume scaled up to the full market
(volume_scale; a bar with a scaled volume carries "est": True). With FEED "sip" there is no delay.
"""
import datetime as dt

from tjl.webull import ET

from tjl.config import RTH_OPEN

from . import settings as S


def _ts(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def _session(t):
    m = t.hour * 60 + t.minute
    if 4 * 60 <= m < 9 * 60 + 30:
        return "PRE"
    if 9 * 60 + 30 <= m < 16 * 60:
        return "RTH"
    if 16 * 60 <= m < 20 * 60:
        return "ATH"
    return "OVN"


def to_bars(raw, daily=False):
    out = []
    for b in raw:
        t = _ts(b["t"]).astimezone(ET)
        out.append({"t": t, "date": t.date(), "open": float(b["o"]), "high": float(b["h"]), "low": float(b["l"]),
                    "close": float(b["c"]), "volume": float(b.get("v") or 0), "session": "" if daily else _session(t)})
    return sorted(out, key=lambda b: b["t"])


def _iso(t):
    return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def et(day, hhmm):
    hh, mm = map(int, hhmm.split(":"))
    return dt.datetime(day.year, day.month, day.day, hh, mm, tzinfo=ET)


def volume_scale(sip, iex, cutoff):
    """Full-market volume per IEX share today, from {bar start minute: volume} of the 5m bars completed by minute
    `cutoff`. The 9:30 bar is left out: it holds the opening auction, which IEX doesn't run, so it would inflate every
    later estimate. None when IEX has no volume to scale from."""
    seen = [m for m in sip if RTH_OPEN + 5 <= m and m + 5 <= cutoff]
    base = sum(iex.get(m, 0) for m in seen)
    return sum(sip[m] for m in seen) / base if base else None


class Market:
    def __init__(self, api, feed=S.FEED, delay_min=S.SIP_DELAY_MIN, clock=None, volume=S.VOLUME):
        self.volume = volume
        self.api, self.feed, self.delay = api, feed, dt.timedelta(minutes=delay_min)
        self.clock = clock or (lambda: dt.datetime.now(ET))

    def _sip_end(self, want):
        return min(want, self.clock() - self.delay - dt.timedelta(seconds=30))

    def _get(self, symbols, tf, start, end, feed="sip", daily=False, adjustment="raw"):
        out = {}
        for i in range(0, len(symbols), 50):
            chunk = symbols[i:i + 50]
            raw = self.api.bars(chunk, tf, _iso(start), _iso(end), feed, adjustment)
            out.update({s: to_bars(v, daily) for s, v in raw.items()})
        return out

    def daily(self, symbols, day, days=400):
        """Daily bars through the session before `day` (split-adjusted)."""
        return self._get(symbols, "1Day", et(day, "00:00") - dt.timedelta(days=days), et(day, "00:00") - dt.timedelta(minutes=1),
                         daily=True, adjustment="split")

    def hist5(self, symbols, day, sessions_back=25):
        """Consolidated 5m bars (PRE + RTH) for the ~15 sessions before `day` (calendar padding included)."""
        return self._get(symbols, "5Min", et(day, "04:00") - dt.timedelta(days=sessions_back), et(day, "00:00"))

    def premarket(self, symbols, day, upto="09:00"):
        """Today's consolidated PRE bars up to `upto` (or as late as the delay allows)."""
        end = self._sip_end(et(day, upto))
        if end <= et(day, "04:00"):
            return {}
        return self._get(symbols, "5Min", et(day, "04:00"), end)

    def today(self, symbols, day):
        """Today's 5m bars up to now, the cutoff (ET HH:MM) up to which volume is consolidated, and last prices."""
        now = self.clock()
        sip_end = self._sip_end(now)
        bars = self._get(symbols, "5Min", et(day, "04:00"), sip_end) if sip_end > et(day, "04:00") else {}
        if self.feed != "sip":
            since = sip_end - dt.timedelta(minutes=5)
            iex = self._get(symbols, "5Min", min(since, et(day, "09:30")), now, feed="iex")
            for s, rb in iex.items():
                have = {b["t"] for b in bars.get(s, [])}
                bars.setdefault(s, []).extend(b for b in rb if b["t"] >= since and b["t"] not in have)
                bars[s].sort(key=lambda b: b["t"])
                if self.volume == "blend":
                    _scale_recent(bars[s], rb, sip_end.astimezone(ET))
        last = self.last(symbols)
        for s, (px, _ts_) in last.items():
            if px:
                _with_current_bar(bars.setdefault(s, []), now, px)
        cutoff = sip_end.astimezone(ET)
        return bars, f"{cutoff.hour:02d}:{cutoff.minute:02d}", last

    def last(self, symbols):
        out = {}
        for i in range(0, len(symbols), 100):   # the stock list has a few hundred names; keep each URL short
            raw = self.api.latest_trades(symbols[i:i + 100], self.feed)
            out.update({s: (float(v["p"]), _ts(v["t"])) for s, v in raw.items()})
        return out

    def news(self, symbols, start, end):
        return self.api.news(symbols, _iso(start), _iso(end))


def _scale_recent(bars, iex_bars, cutoff):
    """Replace the volume of the regular-session bars not yet complete in the consolidated feed with IEX x the scale."""
    end = cutoff.hour * 60 + cutoff.minute
    minute = lambda b: b["t"].hour * 60 + b["t"].minute   # noqa: E731
    rth = {minute(b): b for b in bars if b["session"] == "RTH"}
    iex = {minute(b): b["volume"] for b in iex_bars if b["session"] == "RTH"}
    scale = volume_scale({m: b["volume"] for m, b in rth.items()}, iex, end)
    if scale is None:
        return
    for m, b in rth.items():
        if m + 5 > end and m in iex:
            b["volume"], b["est"] = max(b["volume"], iex[m] * scale), True   # max: a bar the delay cut off part-way


def _with_current_bar(bars, now, px):
    """Make the in-progress 5m bar end at the latest trade, so tjl.trigger.chart sees the price now."""
    start = now.replace(minute=now.minute - now.minute % 5, second=0, microsecond=0)
    if bars and bars[-1]["t"] == start:
        b = bars[-1]
        b["close"] = px
        b["high"], b["low"] = max(b["high"], px), min(b["low"], px)
    elif not bars or bars[-1]["t"] < start:
        bars.append({"t": start, "date": start.date(), "open": px, "high": px, "low": px, "close": px,
                     "volume": 0.0, "session": _session(start)})

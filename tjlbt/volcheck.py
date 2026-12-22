"""Can free data stand in for live full-market volume? (read-only comparison, no orders, no rule change)

Version B needs intraday RVOL >= 2.0, but the free plan shows consolidated (SIP) volume 16 minutes late. For every
universe name that opened 3%+ above its prior close, each completed 5m bar from 10:05 to 15:30 ET is scored three ways
against the true RVOL (consolidated volume up to that minute vs the same window on the prior 14 sessions):
  delayed  what the bot sees today: the RVOL of 16 minutes ago
  iex      IEX volume up to now vs IEX's own prior 14 sessions
  blend    today's consolidated volume up to 16 minutes ago, plus IEX volume since then scaled up to the full market
           (the bot's own tjlbot.market.volume_scale), vs the consolidated prior 14 sessions
"""
import datetime as dt
import json
import os
import statistics as st

from tjl import config as C
from tjl.webull import ET
from tjlbot.market import volume_scale

METHODS = ("delayed", "iex", "blend")
FIRST, LAST = 10 * 60 + 5, 15 * 60 + 30


def _by_day(raw):
    """{date: {bar start minute: (volume, open, close)}}, regular session only."""
    out = {}
    for b in raw:
        t = dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(ET)
        m = t.hour * 60 + t.minute
        if C.RTH_OPEN <= m < C.RTH_CLOSE:
            out.setdefault(t.date(), {})[m] = (b.get("v") or 0, b["o"], b["c"])
    return out


def vol(day, end):
    """Volume of the 5m bars completed by minute `end`."""
    return sum(v[0] for m, v in day.items() if m + 5 <= end)


def readings(sip, iex, day, hist, now):
    """(true, delayed, iex, blend) RVOL at minute `now`; None where it can't be computed."""
    n = len(hist)
    base = lambda src, c: sum(vol(src.get(d, {}), c) for d in hist) / n   # noqa: E731
    seen = now - 17                      # as live: now - 16 min - 30 s, whole minutes
    seen -= seen % 5                     # the last completed 5m bar inside it
    b_now, b_seen, b_iex = base(sip, now), base(sip, seen), base(iex, now)
    if not b_now or not b_seen:
        return None
    s_seen, i_seen, i_now = vol(sip[day], seen), vol(iex.get(day, {}), seen), vol(iex.get(day, {}), now)
    scale = volume_scale({m: v[0] for m, v in sip[day].items()}, {m: v[0] for m, v in iex.get(day, {}).items()}, seen)
    return (vol(sip[day], now) / b_now, s_seen / b_seen, i_now / b_iex if b_iex else None,
            (s_seen + (i_now - i_seen) * scale) / b_now if scale else None)


def collect(sip, iex, start):
    rows = []
    for s in sorted(sip):
        days = sorted(sip[s])
        for i in range(C.RVOL_LOOKBACK, len(days)):
            d = days[i]
            bars, prev = sip[s][d], sip[s][days[i - 1]]
            if d < start or C.RTH_OPEN not in bars:
                continue
            if bars[C.RTH_OPEN][1] / prev[max(prev)][2] - 1 < C.GAP_MIN:
                continue
            for now in range(FIRST, LAST + 1, 5):
                r = readings(sip[s], iex.get(s, {}), d, days[i - C.RVOL_LOOKBACK:i], now)
                if r:
                    rows.append({"ticker": s, "date": d.isoformat(), "now": now, "true": r[0],
                                 **dict(zip(METHODS, r[1:]))})
    return rows


def score(rows, method):
    x = [r for r in rows if r[method] is not None]
    says = [r for r in x if r[method] >= C.RVOL_B]
    yes = [r for r in x if r["true"] >= C.RVOL_B]
    both = [r for r in says if r["true"] >= C.RVOL_B]
    # first time each stock-day reads 2x, compared with the first time it truly was
    first = {}
    for r in x:
        k = first.setdefault((r["ticker"], r["date"]), [None, None])
        for j, key in enumerate(("true", method)):
            if k[j] is None and r[key] >= C.RVOL_B:
                k[j] = r["now"]
    lag = [b - a for a, b in first.values() if a is not None and b is not None]
    return {"readings": len(x), "median_error": st.median(abs(r[method] / r["true"] - 1) for r in x if r["true"]),
            "right_when_says_2x": len(both) / len(says) if says else None,
            "catches_true_2x": len(both) / len(yes) if yes else None,
            "days_true_2x": sum(a is not None for a, _ in first.values()),
            "days_false_2x": sum(a is None and b is not None for a, b in first.values()),
            "days_missed": sum(a is not None and b is None for a, b in first.values()),
            "median_lag_min": st.median(lag) if lag else None,
            "mean_lag_min": st.mean(lag) if lag else None,
            "early_over_5min": sum(v < -5 for v in lag), "late_over_5min": sum(v > 5 for v in lag), "days_both": len(lag)}


def run(api, start, end, out):
    d0 = dt.date.fromisoformat(start)
    a, b = (d0 - dt.timedelta(days=35)).isoformat(), end
    data = {}
    for feed in ("sip", "iex"):
        data[feed] = {}
        syms = sorted(C.UNIVERSE)
        for i in range(0, len(syms), 25):
            for s, raw in api.bars(syms[i:i + 25], "5Min", f"{a}T00:00:00Z", f"{b}T23:59:59Z", feed, "split").items():
                data[feed][s] = _by_day(raw)
        print(f"{feed}: {len(data[feed])} symbols")
    rows = collect(data["sip"], data["iex"], d0)
    share = [vol(data["iex"].get(r["ticker"], {}).get(dt.date.fromisoformat(r["date"]), {}), LAST)
             / vol(data["sip"][r["ticker"]][dt.date.fromisoformat(r["date"])], LAST) for r in rows if r["now"] == LAST]
    res = {"start": start, "end": end, "stock_days": len({(r["ticker"], r["date"]) for r in rows}),
           "median_iex_share": st.median(share) if share else None,
           "all_day": {m: score(rows, m) for m in METHODS},
           "until_noon": {m: score([r for r in rows if r["now"] <= 12 * 60], m) for m in METHODS},
           "U_2026-12-21": [r for r in rows if r["ticker"] == "U" and r["date"] == "2026-12-21" and r["now"] <= 12 * 60]}
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "volcheck.json"), "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1))
    return res


def main(start, end, out):
    from tjlbot.broker import Alpaca
    run(Alpaca(), start, end, out)


if __name__ == "__main__":
    import sys
    main(*sys.argv[1:4])

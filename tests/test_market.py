"""Free live-volume estimate (Market.today): consolidated volume to 16 minutes ago + scaled IEX volume since."""
import datetime as dt

import pytest

from tjl import trigger
from tjlbot.market import Market, et, volume_scale

DAY = dt.date(2026, 12, 21)


class Api:
    """25 IEX shares per 1,000 consolidated from 9:35; the 9:30 bar holds an auction IEX doesn't see. Volume triples
    from 10:40, inside the delay at 10:55."""

    def __init__(self, iex=True):
        self.has_iex, self.calls = iex, []

    def full(self, m):
        return 50_000 if m == 570 else 3_000 if m >= 640 else 1_000

    def bars(self, syms, tf, start, end, feed, adjustment="raw"):
        self.calls.append(feed)
        if feed == "iex" and not self.has_iex:
            return {}
        a, b = (dt.datetime.fromisoformat(x.replace("Z", "+00:00")) for x in (start, end))
        out = []
        for m in range(570, 960, 5):
            t = et(DAY, f"{m // 60:02d}:{m % 60:02d}")
            if a <= t <= b:
                v = self.full(m) if feed == "sip" else (100 if m == 570 else self.full(m) / 40)
                out.append({"t": t.astimezone(dt.timezone.utc).isoformat(), "o": 10, "h": 10, "l": 10, "c": 10, "v": v})
        return {s: out for s in syms}

    def latest_trades(self, syms, feed):
        return {s: {"p": 10, "t": et(DAY, "10:55").isoformat()} for s in syms}


def rth(bars, upto):
    return sum(b["volume"] for b in bars if (b["t"].hour * 60 + b["t"].minute) + 5 <= upto)


def test_scale_ignores_the_opening_auction():
    assert volume_scale({570: 50_000, 575: 1_000, 580: 1_000}, {570: 100, 575: 25, 580: 25}, 585) == 40
    assert volume_scale({575: 1_000}, {}, 585) is None


def test_blend_matches_the_full_market():
    api = Api()
    bars, cutoff, _ = Market(api, feed="iex", delay_min=16, clock=lambda: et(DAY, "10:55"), volume="blend").today(["U"], DAY)
    assert cutoff == "10:38" and api.calls == ["sip", "iex"]          # no extra request
    assert rth(bars["U"], 655) == pytest.approx(sum(api.full(m) for m in range(570, 655, 5)))
    assert [b["t"].strftime("%H:%M") for b in bars["U"] if b.get("est")] == ["10:35", "10:40", "10:45", "10:50", "10:55"]
    hist = [dict(b, date=DAY - dt.timedelta(days=i), t=b["t"] - dt.timedelta(days=i), volume=1_000.0)
            for i in range(1, 15) for b in bars["U"]]
    live, _ = trigger.intraday_rvol(hist, DAY, 655, bars["U"])
    old, _ = trigger.intraday_rvol(hist, DAY, 638, bars["U"])
    assert live != old


@pytest.mark.parametrize("volume,iex", [("delayed", True), ("blend", False)])
def test_falls_back_to_the_delayed_reading(volume, iex):
    bars, cutoff, _ = Market(Api(iex), feed="iex", delay_min=16, clock=lambda: et(DAY, "10:55"), volume=volume).today(["U"], DAY)
    assert cutoff == "10:38" and not any(b.get("est") for b in bars["U"])

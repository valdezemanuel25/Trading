"""The replay of the live bot's whole day (tjlbt/livesim.py): re-check, headlines, fills, 15:45 decision, overnight."""
import datetime as dt
import json

import pytest

from tests.test_tjlbt import _bar, _gap_setup
from tjl import sessions
from tjlbt import livesim
from tjlbt.replay import Replay

CAPS = {"NVDA": 2e12}


def _rth(bars, day):
    return [b for b in bars if b["date"] == day and b["session"] == "RTH"]


def _wide_stop(intra, tick, day):
    """A deep low at 9:35 puts the stop 8% away: a small position, under the overnight cap."""
    b = _rth(intra[tick], day)[1]
    b["low"] = b["open"] * 0.92


def _next_day(intra, tick, day, path):
    """One more day; path maps an ET minute to the price from then on."""
    p = path[4 * 60]
    for m in range(4 * 60, 16 * 60, 5):
        new = path.get(m, p)
        intra[tick].append(_bar(day, m // 60, m % 60, p, max(p, new), min(p, new), new, 5_000))
        p = new


def _run(daily, intra, days, **kw):
    rp = Replay(daily, intra, CAPS, **kw)
    recs = [rp.run_day(d) for d in days]
    rp.finish()
    return rp, recs


def test_buy_pays_the_slip_and_sells_at_1545_when_not_carried():
    day, tick, daily, intra = _gap_setup()
    rp, _ = _run(daily, intra, [day])
    t = rp.trades[0]
    assert t["level"] < t["entry"] <= round(t["level"] * (1 + livesim.ENTRY_SLIP), 2) + 0.005
    assert t["entry_time"] == "10:00" and t["nights"] == 0
    # 1% stop: the rest is far over $5,000, so the 15:45 check sells it
    assert (t["exit_time"], t["exit_reason"], t["carry_no"]) == ("15:45", "Time 3:51", "over the $5,000 overnight cap")
    assert t["fee_r"] > 0 and t["r"] == pytest.approx(t["r_gross"] - t["fee_r"], abs=0.002)


def test_small_winner_is_held_overnight_and_sold_below_the_21_ema():
    day, tick, daily, intra = _gap_setup()
    _wide_stop(intra, tick, day)
    last = intra[tick][-1]["close"]
    nxt = sessions.next_trading_day(day)
    _next_day(intra, tick, nxt, {240: last * 1.02, 10 * 60: last * 1.01})     # opens higher, turns down at 10:00
    rp, _ = _run(daily, intra, [day, nxt])
    t = rp.trades[0]
    assert t["version"] == "A" and t["nights"] == 1 and t["exit_date"] == nxt.isoformat()
    assert t["exit_reason"] == "Overnight exit" and t["exit_time"] == "10:05"      # after the 10:00 bar closed below it
    assert rp.open == [] and t["r"] > 0


def test_gap_through_the_stop_overnight_fills_at_the_open():
    day, tick, daily, intra = _gap_setup()
    _wide_stop(intra, tick, day)
    nxt = sessions.next_trading_day(day)
    e = _run(daily, intra, [day])[0].trades[0]["entry"]
    _next_day(intra, tick, nxt, {240: e * 0.9})
    rp, _ = _run(daily, intra, [day, nxt])
    t = rp.trades[0]
    assert t["exit_time"] == "09:30" and t["exit_date"] == nxt.isoformat()
    left = t["qty"] - t["qty"] // 3                     # one target was sold the day before
    lost = left * (t["entry"] - e * 0.9 * (1 - livesim.EXIT_SLIP))
    won = (t["qty"] // 3) * (t["entry"] - t["stop"])
    assert t["pnl"] == pytest.approx(won - lost, rel=0.02)


@pytest.mark.parametrize("day,notional,why", [
    (dt.date(2025, 6, 10), 4_000, ""), (dt.date(2025, 6, 10), 5_001, "over"), (dt.date(2025, 6, 13), 4_000, "weekend"),
    (dt.date(2025, 6, 18), 4_000, "weekend or holiday"), (dt.date(2025, 7, 2), 4_000, "half day")])
def test_carry_limits(day, notional, why):
    got = livesim.carry_block(day, notional)
    assert got.startswith(why) and bool(got) == bool(why)


def _late_gapper():
    """No gap at 9:00; the price jumps after the open, so only the re-check can find it."""
    day, tick, daily, intra = _gap_setup()
    prior = daily[tick][-1]["close"]
    for b in intra[tick]:
        if b["date"] == day and b["session"] == "PRE":
            b.update(open=prior, high=prior * 1.001, low=prior * 0.999, close=prior, volume=20_000)
    return day, tick, daily, intra


def test_recheck_finds_a_name_the_scan_missed():
    day, tick, daily, intra = _late_gapper()
    first, _ = _run(daily, intra, [day], trigger_mode="dayonly")
    assert not first.trades and not first.days[0]["final"]
    rp, (rec,) = _run(daily, intra, [day])
    assert rec["final"] == [tick] and rec["rechecked"][tick] == "09:30"
    t = rp.trades[0]
    assert t["recheck"] == "09:30" and t["entry_time"] >= "10:00"
    assert t["level"] >= max(b["high"] for b in _rth(intra[tick], day)[:6])        # a fresh high only


class News:
    def __init__(self, headline):
        self.headline, self.calls = headline, 0

    def news(self, names, start, end):
        self.calls += 1
        return [{"headline": self.headline, "symbols": list(names)}]


def test_trap_drops_the_name_and_the_verdict_is_kept(tmp_path):
    day, tick, daily, intra = _gap_setup()
    path = str(tmp_path / "c.json")
    api = News("Nvidia announces $2 billion stock offering")
    cats = livesim.Catalysts(path, api, pause=0)
    rp, (rec,) = _run(daily, intra, [day], catalysts=cats)
    assert rec["final"] == [] and not rp.trades and any("catalyst trap" in n for n in rec["notes"])
    cats.save()
    kept = json.load(open(path))
    assert set(kept.values()) == {"trap"} and "offering" not in json.dumps(kept)
    calls = api.calls
    again, _ = _run(daily, intra, [day], catalysts=livesim.Catalysts(path, api, pause=0))
    assert not again.trades and api.calls == calls and again.catalysts.unknown == 0


def test_day_loss_limit_closes_everything():
    day, tick, daily, intra = _gap_setup()
    nxt = sessions.next_trading_day(day)
    _next_day(intra, tick, nxt, {240: 100.0, 600: 97.0})
    p = livesim.Position(day, 600, tick, "A", 100.0, {"high": 101.0}, 50.0, 12_500)     # $25,000: 3% down is -$750
    p.trade, p.last = {}, 100.0
    rp = Replay(daily, intra, CAPS)
    rp.open = [p]
    rec = rp.run_day(nxt)
    assert (p.left, p.trade["exit_reason"], p.trade["exit_time"]) == (0, "Manual", "10:05")
    assert any("day loss" in n for n in rec["notes"]) and not rp.trades


def test_only_the_last_400_days_of_daily_bars_count():
    """As the live bot asks for them: older bars must not complete the 200-day average."""
    day, tick, daily, intra = _gap_setup()
    old = [{**b, "t": b["t"] - dt.timedelta(days=900), "date": b["date"] - dt.timedelta(days=900)} for b in daily[tick]]
    daily[tick] = old + daily[tick][-150:]
    _, (rec,) = _run(daily, intra, [day])
    assert rec["final"] == [] and rec["step1"] == 0


def test_a_ticker_taken_over_has_only_the_new_company_s_bars():
    """SPCX and TEVA: asked from the first day of the new listing on, Alpaca shows the live bot no older bars."""
    day, tick, daily, intra = _gap_setup()
    first = daily[tick][-150]["date"]
    _, (rec,) = _run(daily, intra, [day], starts={tick: first})
    assert rec["final"] == [] and rec["step1"] == 0
    _, (rec,) = _run(daily, intra, [day], starts={tick: day + dt.timedelta(days=1)})     # before the change: as it was then
    assert rec["final"] == [tick]


def test_no_news_data_is_not_a_quiet_day(tmp_path):
    day, tick, daily, intra = _gap_setup()

    class Empty:
        quiet = False

        def news(self, names, start, end):
            return [{"headline": "Apple ships", "symbols": ["AAPL"]}] if self.quiet and "AAPL" in names else []

    api, seen = Empty(), {}
    for api.quiet in (False, True):
        cats = livesim.Catalysts(None, api, pause=0)
        rp, _ = _run(daily, intra, [day], catalysts=cats)
        assert rp.trades and rp.trades[0]["catalyst"] == "None"
        seen[api.quiet] = (cats.unknown, cats.first)
    assert seen == {False: (1, None), True: (0, day)}

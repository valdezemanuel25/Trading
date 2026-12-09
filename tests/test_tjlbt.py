"""Backtest replay (tjlbt) on synthetic bars: a gap-and-go day must give one trade through the bot's own rules."""
import datetime as dt
import math

from tjl import config as C
from tjl import sessions
from tjl.webull import ET
from tjlbt import data, stats
from tjlbt.replay import Replay, patch_calendar
from tjlbt.report import report

patch_calendar()


def _days(end, n):
    out, d = [], end
    while len(out) < n:
        if sessions.is_trading_day(d):
            out.append(d)
        d -= dt.timedelta(days=1)
    return out[::-1]


def _daily(days, p0, step, rng=0.05, vol=5e6):
    out, p = [], p0
    for d in days:
        p *= 1 + step
        out.append({"t": dt.datetime(d.year, d.month, d.day, tzinfo=ET), "date": d, "open": p, "high": p * (1 + rng / 2),
                    "low": p * (1 - rng / 2), "close": p, "volume": vol, "session": ""})
    return out


def _bar(d, hh, mm, o, h, lo, c, v):
    t = dt.datetime(d.year, d.month, d.day, hh, mm, tzinfo=ET)
    return {"t": t, "date": d, "open": o, "high": h, "low": lo, "close": c, "volume": v,
            "session": "PRE" if (hh, mm) < (9, 30) else "RTH"}


def _intraday(days, closes, gap_day):
    out = []
    for d in days:
        prior = closes[d]
        if d == gap_day:
            p = prior * 1.05
            pvol, rvol = 20_000, 60_000
        else:
            p = prior
            pvol, rvol = 2_000, 20_000
        for m in range(4 * 60, 9 * 60 + 30, 5):
            out.append(_bar(d, m // 60, m % 60, p, p * 1.001, p * 0.999, p, pvol))
        pmh = p * 1.001
        for m in range(9 * 60 + 30, 16 * 60, 5):
            if d == gap_day and m >= 10 * 60:
                k = (m - 600) / 5
                lo, hi = pmh * (1 + 0.002 * k), pmh * (1 + 0.002 * (k + 1))
                out.append(_bar(d, m // 60, m % 60, lo, hi, lo * 0.999, hi, rvol))
            else:
                out.append(_bar(d, m // 60, m % 60, p, p * 1.0005, p * 0.995, p, rvol))
    return out


def test_replay_gap_day_trades():
    test_day = dt.date(2025, 6, 10)
    days = _days(sessions.prev_trading_day(test_day), 300)
    tick = "NVDA"
    daily = {tick: _daily(days, 50, 0.003)}
    for s in ("SPY", "QQQ", "SMH", "IGV", "XLE", "XBI"):
        daily[s] = _daily(days, 400, 0.002, rng=0.01)
    # yesterday's close: the gap day's prior close
    closes = {}
    all_days = days + [test_day]
    for i, d in enumerate(all_days[1:], 1):
        closes[d] = daily[tick][i - 1]["close"]
    intra_days = all_days[-20:]
    # prior day bars for 5m: flat at the prior close
    intra = {tick: _intraday(intra_days, closes, test_day)}
    rp = Replay(daily, intra, {tick: 2e12})
    rec = rp.run_day(test_day)
    assert rec["final"] == [tick], rec
    assert len(rp.trades) == 1
    t = rp.trades[0]
    assert t["version"] in ("A", "B") and t["entry_time"] == "10:00"
    assert t["outside_spy_rule"] is False and t["risk_planned"] == C.RISK_NORMAL
    assert t["r"] > 0, t
    s = stats.summary(rp.trades)
    assert s["n"] == 1 and s["win_rate"] == 1.0
    md, _ = report(rp, "2025-06-10", "2025-06-10", intra)
    assert "1 trades" in md


def test_summary_drawdown():
    tr = [{"pnl": p, "r": p / 100, "date": f"2025-01-0{i + 1}"} for i, p in enumerate([100, -50, -80, 40, 200])]
    s = stats.summary(tr)
    assert s["max_dd"] == 130 and s["max_losing_streak"] == 2 and s["win_rate"] == 0.6


def test_data_roundtrip(tmp_path):
    raw = [{"t": "2025-06-10T13:30:00Z", "o": 1, "h": 2, "l": 0.5, "c": 1.5, "v": 100}]
    data.save(str(tmp_path), "5Min", "NVDA", "2025-06", raw)
    b = data.load(str(tmp_path), "5Min", "NVDA")
    assert b[0]["session"] == "RTH" and b[0]["t"].hour == 9 and b[0]["close"] == 1.5


def _m1_from_5m(b5):
    """Five 1m bars per 5m bar: open, a step to the high, a step to the low, close (enough for the exit study)."""
    out = []
    for b in b5:
        if b["session"] != "RTH":
            continue
        pts = [b["open"], b["high"], b["low"], b["close"], b["close"]]
        for k in range(5):
            o = pts[k - 1] if k else b["open"]
            c = pts[k]
            out.append({"t": (b["t"] + dt.timedelta(minutes=k)).isoformat(), "o": o, "h": max(o, c), "l": min(o, c),
                        "c": c, "v": b["volume"] / 5})
    return out


def test_exit_study_runs_on_replay_entries(tmp_path):
    from tjlbt import exits
    test_day = dt.date(2025, 6, 10)
    days = _days(sessions.prev_trading_day(test_day), 300)
    tick = "NVDA"
    daily = {tick: _daily(days, 50, 0.003)}
    for s in ("SPY", "QQQ", "SMH", "IGV", "XLE", "XBI"):
        daily[s] = _daily(days, 400, 0.002, rng=0.01)
    closes = {}
    all_days = days + [test_day]
    for i, d in enumerate(all_days[1:], 1):
        closes[d] = daily[tick][i - 1]["close"]
    intra = {tick: _intraday(all_days[-20:], closes, test_day)}
    rp = Replay(daily, intra, {tick: 2e12})
    rp.run_day(test_day)
    tr = rp.trades[0]
    assert tr["level"] > 0 and tr["entry_min"] == 600 and set(tr["stops_all"]) == {"A", "B"}
    m1 = _m1_from_5m([b for b in intra[tick] if b["date"] == test_day])
    data.save_file(exits.path_1m(str(tmp_path), tick, tr["date"]), m1)
    assert len(exits.load_1m(str(tmp_path), tick, tr["date"])) == len(m1)
    study = exits.run(rp.trades, str(tmp_path), rp.intra, log=lambda *_: None)
    assert not study["missing"] and len(study["preps"]) == 1
    by_name = {v["name"]: per for v, per in study["results"]}
    # a steady trend day: every variant that holds wins; the time exit at 11:30 earns less than holding to 15:50
    base = by_name["current stop | current | out by 15:50"]
    assert base and base[0][2] > 0
    early = by_name["current stop | current | out by 11:30"][0][2]
    assert 0 < early
    md, csv_ = exits.report(study)
    assert "Current rules on 1m bars" in md and csv_.count("\n") > 100


def test_exit_sim_stop_before_target_and_sizing():
    from tjlbt import exits
    t0 = dt.datetime(2025, 6, 10, 10, 0, tzinfo=ET)
    bar = lambda k, o, h, lo, c: {"t": t0 + dt.timedelta(minutes=k), "open": o, "high": h, "low": lo, "close": c,  # noqa: E731
                                  "session": "RTH", "date": t0.date(), "volume": 1}
    tr = {"version": "A", "stops_all": {"A": 95.0, "B": 94.0}, "risk_planned": 250.0, "level": 100.0}
    pp = {"entry": 100.0, "entry_bar": bar(0, 99.5, 100.2, 99.4, 100.1), "em": 600, "atr": 1.0, "ema_at": {}, "b5": {},
          "after": [bar(1, 100, 101.2, 98.9, 101), bar(2, 101, 103, 100.5, 102.5)]}
    v = {"stop": ("pct", 0.01), "exit": "all at +1R", "p": {"targets": [(1.0, 1.0)]}, "time": exits.FLAT}
    ex, stop0 = exits.simulate(tr, pp, v)
    assert stop0 == 99.0 and ex == [(1.0, 99.0)]          # low 98.9 hits the 1% stop before the +1R target (101)
    d, r = exits.pnl(tr, pp, (ex, stop0))
    assert math.isclose(d, 250 * -1 - 0.0015 * 100 * 250)  # 250 shares: $25k cap, $250 risk at 1%
    v2 = dict(v, stop=("orig", None))
    ex2, _ = exits.simulate(tr, pp, v2)
    assert ex2 == [(1.0, 102.5)]                          # 5% stop holds, +1R (105) never reached: last close

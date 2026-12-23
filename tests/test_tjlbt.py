"""Backtest replay (tjlbt) on synthetic bars: a gap-and-go day must give one trade through the bot's own rules."""
import datetime as dt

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


def _gap_setup():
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
    return test_day, tick, daily, intra


def test_or15_variant_uses_opening_range_high_from_945():
    test_day, tick, daily, intra = _gap_setup()
    today = [b for b in intra[tick] if b["date"] == test_day and b["session"] == "RTH"]
    orh = max(b["high"] for b in today[:3])
    b945 = today[3]
    b945["high"] = orh * 1.004            # the 9:45 bar breaks the opening range high
    rp = Replay(daily, intra, {tick: 2e12}, trigger_mode="or15")
    rp.run_day(test_day)
    assert len(rp.trades) == 1
    t = rp.trades[0]
    assert t["entry_time"] == "09:45" and t["version"] == "A" and abs(t["level"] - orh) < 1e-9
    assert t["stop"] <= round(orh * 0.99, 4) + 1e-4
    # the bot's own rules on the same bars: nothing before 10:00
    rp2 = Replay(daily, intra, {tick: 2e12})
    rp2.run_day(test_day)
    assert all(x["entry_time"] >= "10:00" for x in rp2.trades)


def test_novolume_variant_buys_what_the_volume_rule_blocks():
    test_day, tick, daily, intra = _gap_setup()
    for b in intra[tick]:
        if b["date"] == test_day:
            b["volume"] = 2_000 if b["session"] == "PRE" else 20_000    # same as every other day: RVOL 1 on both rules
    rp = Replay(daily, intra, {tick: 2e12})
    assert rp.run_day(test_day)["final"] == [tick] and not rp.trades
    rp = Replay(daily, intra, {tick: 2e12}, trigger_mode="novolume")
    rp.run_day(test_day)
    assert [(t["entry_time"], t["version"], t["vol_ok"]) for t in rp.trades] == [("10:00", "A", False)]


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


def test_vix_skip_day(tmp_path):
    from tjlbt import vix as V
    test_day, tick, daily, intra = _gap_setup()
    prior = sessions.prev_trading_day(test_day)
    p = tmp_path / "vix.csv"
    p.write_text(f"DATE,OPEN,HIGH,LOW,CLOSE\n{prior:%m/%d/%Y},24,27,23,26.5\n")
    vix = V.load(str(p))
    assert V.prior_close(vix, test_day) == 26.5 and V.bucket(26.5) == "25-30" and V.bucket(None) == "unknown"
    rp = Replay(daily, intra, {tick: 2e12}, vix=vix, vix_max=25)
    rec = rp.run_day(test_day)
    assert rp.trades == [] and rec["vix_prev"] == 26.5 and "skipped" in rec["notes"][0]
    rp2 = Replay(daily, intra, {tick: 2e12}, vix=vix, vix_max=30)    # below the threshold: trades as usual
    rp2.run_day(test_day)
    assert len(rp2.trades) == 1
    base = tmp_path / "base.csv"
    stats.write_csv(str(base), rp2.trades)
    test = tmp_path / "test.csv"
    stats.write_csv(str(test), [])
    md = V.compare(str(base), str(test), vix, 25, "a", "b")
    assert "VIX 25-30" in md and "skips: 1" in md


def test_confirm_variant_long_when_next_candle_closes_higher():
    test_day, tick, daily, intra = _gap_setup()
    rp = Replay(daily, intra, {tick: 2e12}, trigger_mode="confirm")
    rp.run_day(test_day)
    assert len(rp.trades) == 1
    t = rp.trades[0]
    today = [b for b in intra[tick] if b["date"] == test_day and b["session"] == "RTH"]
    b1005 = next(b for b in today if b["t"].hour == 10 and b["t"].minute == 5)
    assert t["side"] == "long" and t["entry_time"] == "10:10" and t["entry"] == round(b1005["close"], 4)
    assert t["stop"] < t["entry"] and t["r"] > 0


def test_confirm_variant_short_when_next_candle_closes_lower():
    test_day, tick, daily, intra = _gap_setup()
    today = [b for b in intra[tick] if b["date"] == test_day and b["session"] == "RTH"]
    i = next(k for k, b in enumerate(today) if b["t"].hour == 10 and b["t"].minute == 0)
    brk = today[i]
    p = brk["close"]
    for k, b in enumerate(today[i + 1:], 1):     # from 10:05 the price falls 0.3% a bar
        hi, lo = p * (1 - 0.003 * (k - 1)), p * (1 - 0.003 * k)
        b.update(open=hi, high=hi * 1.0005, low=lo * 0.9995, close=lo)
    rp = Replay(daily, intra, {tick: 2e12}, trigger_mode="confirm")
    rp.run_day(test_day)
    assert len(rp.trades) == 1
    t = rp.trades[0]
    assert t["side"] == "short" and t["entry_time"] == "10:10"
    assert t["stop"] == round(brk["high"], 4) and t["stop"] > t["entry"]
    assert t["r"] > 0 and t["pnl"] > 0, t
    assert t["qty"] * (t["stop"] - t["entry"]) <= C.RISK_NORMAL + 1


def test_confirmwick_short_stop_is_next_candle_high():
    test_day, tick, daily, intra = _gap_setup()
    today = [b for b in intra[tick] if b["date"] == test_day and b["session"] == "RTH"]
    i = next(k for k, b in enumerate(today) if b["t"].hour == 10 and b["t"].minute == 0)
    brk = today[i]
    p = brk["close"]
    for k, b in enumerate(today[i + 1:], 1):
        hi, lo = p * (1 - 0.003 * (k - 1)), p * (1 - 0.003 * k)
        b.update(open=hi, high=hi * 1.0005, low=lo * 0.9995, close=lo)
    nxt = today[i + 1]
    nxt["high"] = brk["high"] * 1.004            # the next candle's wick pokes above the breakout high
    rp = Replay(daily, intra, {tick: 2e12}, trigger_mode="confirmwick")
    rp.run_day(test_day)
    t = rp.trades[0]
    assert t["side"] == "short" and t["stop"] == round(nxt["high"], 4)


def test_universe_filters_and_ranks():
    import datetime as dt
    from tjlbt import universe as U
    assets = [
        {"symbol": "AAA", "name": "Aaa Inc. Common Stock", "exchange": "NASDAQ", "tradable": True},
        {"symbol": "SPYX", "name": "Some S&P 500 ETF", "exchange": "NYSE", "tradable": True},
        {"symbol": "BRK.B", "name": "Berkshire", "exchange": "NYSE", "tradable": True},
        {"symbol": "OTCX", "name": "Otc Co", "exchange": "OTC", "tradable": True},
        {"symbol": "BBB", "name": "Bbb Corp", "exchange": "NYSE", "tradable": True},
        {"symbol": "CHEAP", "name": "Cheap Corp", "exchange": "NYSE", "tradable": True},
    ]
    rows, dropped = U.stock_assets(assets)
    assert [r["symbol"] for r in rows] == ["AAA", "BBB", "CHEAP"] and dropped == ["SPYX"]

    def bars(px, vol):
        d0 = dt.date(2026, 1, 1)
        return [{"date": d0 + dt.timedelta(days=i), "open": px, "high": px * 1.04, "low": px, "close": px,
                 "volume": vol} for i in range(30)]
    ranked = U.rank(rows, {"AAA": bars(10, 2e6), "BBB": bars(100, 3e6), "CHEAP": bars(3, 9e6)})
    assert [r["symbol"] for r in ranked] == ["BBB", "AAA"]          # CHEAP fails $5
    assert ranked[0]["rank"] == 1 and abs(ranked[0]["adr20"] - 0.04) < 1e-9


def test_fetch_gets_only_new_symbols(tmp_path):
    from tjlbt import data

    class Api:
        def __init__(self):
            self.asked = []

        def bars(self, syms, tf, start, end, feed, adj):
            self.asked.append(list(syms))
            return {s: [{"t": start, "o": 1, "h": 1, "l": 1, "c": 1, "v": 1}] for s in syms if s != "NEW2"}
    root = str(tmp_path)
    data.save(root, "1Day", "OLD", "2024-01", [{"t": "2024-01-02T05:00:00Z", "o": 1, "h": 1, "l": 1, "c": 1, "v": 1}])
    (tmp_path / "1d" / ".done").write_text("2024-01-01_2024-01-31")       # old format: whole list of the time
    api = Api()
    data.fetch(api, root, ["OLD", "NEW", "NEW2"], "1Day", "2024-01-01", "2024-01-31", log=lambda *_: None)
    assert api.asked == [["NEW", "NEW2"]]
    api.asked.clear()
    data.fetch(api, root, ["OLD", "NEW", "NEW2"], "1Day", "2024-01-01", "2024-01-31", log=lambda *_: None)
    assert api.asked == []                     # NEW2 had no bars that month; it is still marked done


def test_levels_old_high_and_turned_away():
    from tjlbt import levels
    days = _days(dt.date(2026, 6, 10), 12)
    d = days[-1]
    daily = _daily(days[:-1], 90, 0)
    daily[4]["high"], daily[7]["high"] = 101.0, 103.0        # 101 is within 1.5% of the line, 103 is not
    b5 = [_bar(d, 9, 0, 98, 99, 97, 98, 1)]
    for m in range(570, 960, 5):
        px = 99.7 if m < 605 else 98.0                       # comes within 0.5% at 10:00, closes 2% lower at 10:05
        b5.append(_bar(d, m // 60, m % 60, px, 100.0 if m == 570 else px, px, px, 1))
    r = levels.study_day(b5, daily)
    assert (r["line"], r["old_high"], r["broke"], r["turned"]) == (100.0, 101.0, False, 0.0)
    assert r["high_early"] and round(r["fall"], 4) == -0.02
    up = [dict(b, high=101.0) if b["t"].hour == 11 else b for b in b5]
    r2 = levels.study_day(up, daily)
    assert r2["broke"] and r2["turn_broke"] and r2["after_break"] < 0
    md = levels.report([dict(r), dict(r2)], "a", "b")
    assert "| Broke the buy line | 50% of 2 | 50% of 2 | none |" in md


def test_five_scenarios():
    from tjlbt.five import Suite
    day, tick, daily, intra = _gap_setup()
    suite = Suite(daily, intra, {tick: 2e12})
    suite.run_day(day)
    assert len(suite.cases) == 6
    assert all(len(c.trades) == 1 for c in suite.cases.values())
    assert suite.trades[0]["entry_time"] == "10:00"
    assert suite.cases["close5"].trades[0]["entry_time"] == "10:05"
    for b in intra[tick]:
        if b["date"] == day:
            b["volume"] = 2000 if b["session"] == "PRE" else 30000
    suite = Suite(daily, intra, {tick: 2e12})
    suite.run_day(day)
    assert [n for n, c in suite.cases.items() if c.trades] == ["volume15"]
    assert suite.cases["volume15"].trades[0]["version"] == "B"


def test_five_exits():
    from tjl.shadow import simulate
    from tjlbt.five import Suite
    cases = Suite({}, {}, {}).cases
    day = dt.date(2025, 6, 10)
    bars = [_bar(day, 10, 5, 100, 101, 99, 101, 100), _bar(day, 10, 10, 101, 101, 98, 99, 100)]
    for version in ("A", "B"):
        for name, price in [("baseline", 99), ("partial05", 100.5), ("partial10", 101), ("breakeven10", 100)]:
            sim = simulate(bars, day, 605, 100, 95, version, **cases[name].exit_options)
            assert sim["exits"][0][1] == price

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
    assert t["stop"] <= orh * 0.99 + 0.005      # whole cents, as ordered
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


def _gap_down_setup():
    """The gap-and-go day upside down: a falling stock gaps 5% down and keeps breaking its premarket low."""
    test_day, tick, daily, intra = _gap_setup()
    days = [b["date"] for b in daily[tick]]
    daily[tick] = _daily(days, 200, -0.003)
    closes = {d: daily[tick][i]["close"] for i, d in enumerate(days[1:] + [test_day])}
    bars = _intraday(sorted({b["date"] for b in intra[tick]}), closes, test_day)
    for b in bars:            # reflect each day around its prior close
        x = 2 * closes[b["date"]]
        b.update(open=x - b["open"], high=x - b["low"], low=x - b["high"], close=x - b["close"])
    return test_day, tick, daily, {tick: bars}


def test_pmlshort_shorts_the_break_of_the_premarket_low():
    test_day, tick, daily, intra = _gap_down_setup()
    rp = Replay(daily, intra, {tick: 2e12}, trigger_mode="pmlshort")
    rec = rp.run_day(test_day)
    assert rec["final"] == [tick], rec
    t, = rp.trades
    pml = min(b["low"] for b in intra[tick] if b["date"] == test_day and b["session"] == "PRE")
    assert t["side"] == "short" and t["entry_time"] == "10:00" and t["entry"] <= round(pml, 4)
    assert t["stop"] > t["entry"] and t["r"] > 0 and t["pnl"] > 0 and t["ssr"] is False
    assert t["outside_spy_rule"] is True and t["risk_planned"] == C.RISK_NORMAL / 2     # SPY strong: half risk
    # an exit below the entry is a gain: the legs add up to the reported gross R
    gross = sum(leg * (t["entry"] - px) for leg, px, _ in t["legs_out"]) / (t["stop"] - t["entry"])
    assert abs(gross - t["r_gross"]) < 0.01


def test_pmlshort_rally_hits_the_stop_and_loses():
    test_day, tick, daily, intra = _gap_down_setup()
    today = [b for b in intra[tick] if b["date"] == test_day and b["session"] == "RTH"]
    for b in today:
        if b["t"].hour * 60 + b["t"].minute >= 10 * 60 + 5:
            p = today[0]["open"] * 1.03
            b.update(open=p, high=p * 1.001, low=p * 0.999, close=p)
    rp = Replay(daily, intra, {tick: 2e12}, trigger_mode="pmlshort")
    rp.run_day(test_day)
    t, = rp.trades
    assert t["exit_reason"] == "Stop" and t["r"] < -1 and t["pnl"] < 0


def test_pmlshort_ignores_gap_ups_and_bot_rules_ignore_gap_downs():
    test_day, tick, daily, intra = _gap_setup()
    rp = Replay(daily, intra, {tick: 2e12}, trigger_mode="pmlshort")
    assert rp.run_day(test_day)["final"] == [] and rp.trades == []
    test_day, tick, daily, intra = _gap_down_setup()
    rp = Replay(daily, intra, {tick: 2e12})
    assert rp.run_day(test_day)["final"] == [] and rp.trades == []


def _rejected(intra, tick, test_day, back_above_line=False):
    """The gap day tops before 10:00 and then slides 0.2% a bar (or, from 11:00, breaks out after all)."""
    today = [b for b in intra[tick] if b["date"] == test_day and b["session"] == "RTH"]
    line = max(b["high"] for b in intra[tick] if b["date"] == test_day and b["session"] == "PRE")
    p = today[5]["close"]
    for b in today:
        m = b["t"].hour * 60 + b["t"].minute
        if m < 9 * 60 + 55:
            continue
        o, p = p, p * 0.998
        if back_above_line and m >= 11 * 60:
            o = p = line * 1.02
        b.update(open=o, high=max(o, p) * 1.0002, low=min(o, p) * 0.9998, close=p)
    return line


def test_reject_shorts_a_watched_name_below_vwap_with_the_line_as_stop():
    test_day, tick, daily, intra = _gap_setup()
    line = _rejected(intra, tick, test_day)
    rp = Replay(daily, intra, {tick: 2e12}, trigger_mode="reject")
    rp.run_day(test_day)
    t, = rp.trades
    b955 = next(b for b in intra[tick] if b["date"] == test_day and (b["t"].hour, b["t"].minute) == (9, 55))
    assert t["side"] == "short" and t["entry_time"] == "10:00" and t["entry"] == round(b955["close"], 4)
    assert t["stop"] == round(line, 4) and t["pnl"] > 0


def test_reject_is_stopped_at_the_line_and_a_breakout_is_never_shorted():
    test_day, tick, daily, intra = _gap_setup()
    line = _rejected(intra, tick, test_day, back_above_line=True)
    b = next(b for b in intra[tick] if b["date"] == test_day and (b["t"].hour, b["t"].minute) == (9, 55))
    rp = Replay(daily, intra, {tick: 2e12}, trigger_mode="reject")
    rp.run_day(test_day)
    t, = rp.trades
    assert t["pnl"] < 0 or t["mfe_r"] >= 1
    assert all(px <= line + 1e-6 for _, px, _ in t["legs_out"]) and b["close"] < line
    test_day, tick, daily, intra = _gap_setup()          # breaks out at 10:00: shorts nothing, two-way buys it
    rp = Replay(daily, intra, {tick: 2e12}, trigger_mode="reject")
    rp.run_day(test_day)
    assert [x for x in rp.trades if x["entry_time"] > "10:00"] == []


def test_twoway_buys_the_breakout_when_there_was_no_rejection():
    test_day, tick, daily, intra = _gap_setup()
    for b in intra[tick]:       # hold above VWAP into 10:00
        if b["date"] == test_day and (b["t"].hour, b["t"].minute) == (9, 55):
            b["close"] = b["high"]
    base = Replay(daily, intra, {tick: 2e12}, trigger_mode="dayonly")
    base.run_day(test_day)
    rp = Replay(daily, intra, {tick: 2e12}, trigger_mode="twoway")
    rp.run_day(test_day)
    assert [(t["entry"], t["pnl"]) for t in rp.trades] == [(t["entry"], t["pnl"]) for t in base.trades] != []


def test_fetch_waits_out_the_rate_limit(monkeypatch):
    from tjlbot.broker import AlpacaError
    calls, naps = [], []

    class Api:
        def bars(self, *a):
            calls.append(a)
            if len(calls) == 1:
                raise AlpacaError("too many requests", 429)
            return {"X": []}

    monkeypatch.setattr(data.time, "sleep", naps.append)
    assert data._bars(Api(), ["X"], "5Min", "a", "b", lambda s: None) == {"X": []} and naps == [60]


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


def test_oldhigh_variant_waits_for_the_old_high():
    from tjlbt import levels
    test_day, tick, daily, intra = _gap_setup()
    base = Replay(daily, intra, {tick: 2e12})
    base.run_day(test_day)
    t0 = base.trades[0]
    assert t0["old_high"] is None
    daily[tick][-20]["high"] = old = t0["level"] * 1.01
    runs = []
    for mode in ("pmh", "oldhigh"):
        rp = Replay(daily, intra, {tick: 2e12}, trigger_mode=mode)
        rp.run_day(test_day)
        rp.finish()
        runs.append(rp.trades)
    (same,), (late,) = runs
    assert same["entry"] == t0["entry"] and same["old_high"] == old        # only labelled
    assert late["level"] == old and late["entry"] >= round(old, 4) and late["entry_time"] > same["entry_time"]
    md = levels.compare(*runs, "a", "b")
    assert "Wait for the old high | 1 |" in md


def _raw(t, c=1):
    return {"t": t, "o": c, "h": c, "l": c, "c": c, "v": 1}


def test_fetch_keeps_a_month_already_stored_to_a_later_day(tmp_path):
    asked = []

    class Api:
        def bars(self, syms, tf, start, end, feed, adj):
            asked.append(end[:10])
            return {s: [_raw("2024-02-01T15:00:00Z"), _raw(f"{end[:10]}T15:00:00Z")] for s in syms}
    root, quiet = str(tmp_path), lambda *_: None
    assert data.fetch(Api(), root, ["A"], "5Min", "2024-02-01", "2024-02-20", quiet) == 1
    assert data.fetch(Api(), root, ["A"], "5Min", "2024-02-01", "2024-02-08", quiet) == 0     # would cut the file short
    assert data.fetch(Api(), root, ["A"], "5Min", "2024-02-01", "2024-02-27", quiet) == 1
    assert asked == ["2024-02-20", "2024-02-27"]
    assert data.load(root, "5Min", "A")[-1]["date"] == dt.date(2024, 2, 27)


def test_fetch_pulls_the_last_days_again(tmp_path):
    class Api:
        def bars(self, syms, *a):
            return {}
    end = dt.date.today().isoformat()
    start = dt.date.today().replace(day=1).isoformat()
    assert [data.fetch(Api(), str(tmp_path), ["A"], "5Min", start, end, lambda *_: None) for _ in range(2)] == [1, 1]


def test_split_drops_only_the_stock_that_split(tmp_path):
    class Api:
        def bars(self, syms, *a):
            return {s: [_raw("2024-01-02T05:00:00Z", 10 if s == "SPLIT" else 100)] for s in syms}
    root = str(tmp_path)
    for tf, day in (("1Day", "2024-01-02T05:00:00Z"), ("5Min", "2024-01-02T15:00:00Z")):
        for s in ("SPLIT", "SAME"):
            data.save(root, tf, s, "2024-01", [_raw(day, 100)])
        (tmp_path / data.TF_DIR[tf] / ".done").write_text("2024-01-01_2024-01-31 SAME\n2024-01-01_2024-01-31 SPLIT")
    assert data.drop_split(Api(), root, ["SPLIT", "SAME", "NEVER"], lambda *_: None) == ["SPLIT"]
    for tf in ("1Day", "5Min"):
        assert data.load(root, tf, "SAME") and not data.load(root, tf, "SPLIT")
        assert (tmp_path / data.TF_DIR[tf] / ".done").read_text() == "2024-01-01_2024-01-31 SAME"


def test_starts_finds_a_ticker_taken_over(tmp_path):
    """One request over all days returns only today's company; a request per month also returned the old one's bars."""
    class Api:
        def bars(self, syms, tf, start, end, feed, adj):
            days = {"NEW": ["2026-06-12", "2026-06-15"], "SAME": ["2026-05-01", "2026-06-15"], "GONE": [], "NEVER": []}
            return {s: [_raw(f"{d}T04:00:00Z") for d in days[s]] for s in syms if days[s]}
    root = str(tmp_path)
    for s in ("NEW", "SAME", "GONE"):
        data.save(root, "1Day", s, "2026-05", [_raw("2026-05-01T04:00:00Z")])
    assert data.starts(root) == {}
    data.find_starts(Api(), root, ["NEW", "SAME", "GONE", "NEVER"], "2026-05-01", "2026-06-15", lambda *_: None)
    assert data.starts(root) == {"NEW": dt.date(2026, 6, 12)}


def test_comparison_needs_the_same_setup(tmp_path):
    import json
    import pytest
    from tjlbt import runinfo
    good = runinfo.setup("2024-02-01", "2026-12-08", {"A": 1})
    for name, s in (("base", good), ("ok", {**good, "code": "other"}), ("old", {**good, "names": 75, "names_id": "x"}), ("none", None)):
        (tmp_path / name).mkdir()
        (tmp_path / name / "summary.json").write_text(json.dumps({"setup": s} if s else {}))
    p = {n: str(tmp_path / n / "trades.csv") for n in ("base", "ok", "old", "none")}
    runinfo.check(p["base"], p["ok"])
    with pytest.raises(SystemExit, match="number of stocks: 75 vs 311"):
        runinfo.check(p["old"], p["ok"])
    (tmp_path / "old" / "summary.json").write_text(json.dumps({"setup": runinfo.setup("2024-02-01", "2026-12-08", {"A": 1}, live=True)}))
    with pytest.raises(SystemExit, match="replay version: 1 vs 2"):
        runinfo.check(p["base"], p["old"])
    with pytest.raises(SystemExit, match="does not say"):
        runinfo.check(p["none"], p["ok"])


def test_bars_and_replay_workflows_share_one_store():
    import os
    import re
    root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".github", "workflows")
    texts = [open(os.path.join(root, f)).read() for f in ("tjl-bars.yml", "tjl-backtest.yml", "tjl-live-vs-replay.yml")]
    for pattern in (r'FETCH_FROM: "([\d-]+)"', r"(tjlbt-bars-v\d+)"):
        assert len({m for t in texts for m in re.findall(pattern, t)}) == 1

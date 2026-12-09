"""Entry-signal study (tjlbt/broad.py, tjlbt/entries.py) on synthetic bars."""
import datetime as dt
import os
import random

from tjl.webull import ET
from tjlbt import broad, entries


def _b(m, o, h, lo, c, v=1000.0):
    return {"m": m, "open": o, "high": h, "low": lo, "close": c, "volume": v}


def _flat_day(p=100.0, n=78):
    return [_b(570 + 5 * i, p, p + 0.1, p - 0.1, p) for i in range(n)]


def test_walk_stop_target_time():
    rth = _flat_day()
    rth[3] = _b(585, 100, 103, 99.9, 102.5)          # reaches +2R for entry 100 / stop 99
    assert entries.walk(rth, 1, 100.0, 99.0, 102.0, False)[:2] == (102.0, "target")
    rth[2] = _b(580, 100, 100.1, 98.5, 99.5)         # stop is hit first
    assert entries.walk(rth, 1, 100.0, 99.0, 102.0, False)[:2] == (99.0, "stop")
    px, why, _ = entries.walk(_flat_day(), 1, 100.0, 99.0, None, False)
    assert why == "time" and px == 100.0             # flat at the 15:50 open
    rth = _flat_day()
    rth[5] = _b(595, 100, 100.5, 98.0, 98.2)         # entry bar closes under the stop: stopped
    assert entries.walk(rth, 5, 100.2, 99.0, None, True)[:2] == (99.0, "stop")


def test_outcome_sizing_and_cost():
    rth = _flat_day()
    o = entries.outcome(rth, 1, 100.0, 99.0, False)
    # $250 risk / $1 = 250 shares, capped at $25k / $100 = 250; flat exit -> only the cost
    assert abs(o["close"] + 0.0015 * 100 * 250 / 250) < 1e-9
    o = entries.outcome(rth, 1, 100.0, 99.99, False)  # too tight: widened to 0.25%
    assert abs(o["stop_pct"] - 0.0025) < 1e-9


def test_orb_and_gap_fill_signals():
    rth = _flat_day()
    rth[1] = _b(575, 100, 100.4, 99.5, 100.2)
    rth[2] = _b(580, 100.2, 100.3, 99.8, 100.0)
    rth[4] = _b(590, 100.1, 101.0, 100.0, 100.9)      # breaks the 15-min high 100.4
    pre = [_b(500, 99, 99.5, 98.8, 99.2)]
    s = entries.signals(rth, pre, prev_close=104.0, seed=1)
    k, entry, stop, inside = s["orb15"]
    assert (k, entry, stop, inside) == (4, 100.4, 99.5, True)
    assert "gap_fill" not in s                        # never got back to 104
    assert "random" in s and s["random"][0] >= 1


def _write_daily(root, syms, days):
    rng = random.Random(7)
    rows = []
    for s in syms:
        p = 50.0
        for i, d in enumerate(days):
            ts = int(dt.datetime(d.year, d.month, d.day, 0, 0, tzinfo=ET).timestamp())
            o = p * (1.05 if (s == "AAA" and i % 20 == 0) else 1.0)
            c = o * (1 + rng.uniform(-0.01, 0.012))
            rows.append((s, ts, o, max(o, c) * 1.01, min(o, c) * 0.99, c, 2e6))
            p = c
    by_m = {}
    for r in rows:
        d = dt.datetime.fromtimestamp(r[1], ET).date()
        by_m.setdefault(f"{d:%Y-%m}", []).append(r)
    for m, rr in by_m.items():
        broad._write(os.path.join(root, "1d", f"{m}.csv.gz"), rr)


def _write_5m(root, day, syms, daily):
    rng = random.Random(day.toordinal())
    rows = []
    for s in syms:
        c = daily.cols[s]
        i = list(c["d"]).index(day.toordinal())
        p = c["o"][i] * 0.99
        for m in list(range(240, 570, 30)) + list(range(570, 960, 5)):
            t = dt.datetime(day.year, day.month, day.day, m // 60, m % 60, tzinfo=ET)
            if m == 570:
                p = c["o"][i]
            o = p
            p = p * (1 + rng.uniform(-0.004, 0.0045))
            rows.append((s, int(t.timestamp()), o, max(o, p) * 1.001, min(o, p) * 0.999, p, 5000))
    broad._write(os.path.join(root, "5m", f"{day}.csv.gz"), rows)


def test_end_to_end(tmp_path):
    root = str(tmp_path)
    days, d = [], dt.date(2024, 1, 2)
    while len(days) < 420:
        if d.weekday() < 5:
            days.append(d)
        d += dt.timedelta(days=1)
    _write_daily(root, ["AAA", "BBB", "SPY"], days)
    daily = broad.Daily.load(root, min_month_usd=1e6)
    assert set(daily.cols) >= {"AAA", "SPY"}
    old = broad.MIN_ADV_USD
    broad.MIN_ADV_USD = 1e6
    try:
        cands, spy200 = broad.candidates(daily, "2024-06-01", days[-1].isoformat())
    finally:
        broad.MIN_ADV_USD = old
    gapdays = [k for k, v in cands.items() if v]
    assert gapdays and all(r[0] == "AAA" for k in gapdays for r in cands[k])
    for k in gapdays:
        _write_5m(root, dt.date.fromisoformat(k), ["AAA", "SPY"], daily)
    trades = entries.collect(root, cands, spy200, "2024-06-01", days[-1].isoformat(), log=lambda *_: None)
    assert trades and {t["half"] for t in trades} == {"IS", "OOS"}
    assert {"orb5", "random"} <= {t["family"] for t in trades}
    vs = entries.variants(trades)
    assert len(vs) == len({(t["family"], t["dir"]) for t in trades}) * 4 * 64 * 3
    v = next(v for v in vs if v["family"] == "orb5" and v["gapbin"] == "any" and v["filters"] == "none"
             and v["exit"] == "close")
    sel = entries.select(trades, v)
    assert v["IS_n"] + v["OOS_n"] == len(sel)
    old = entries.MIN_IS
    entries.MIN_IS = 1
    try:
        md, csv_ = entries.report(trades, vs, "synthetic")
        v.update(IS_t=3.0, OOS_t=3.0)
        assert "## 6." in entries.report(trades, vs, "synthetic")[0]
    finally:
        entries.MIN_IS = old
    assert "## 4." in md and csv_.startswith("family,")

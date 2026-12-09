"""Swing-strategy study (tjlbt/swing.py) on synthetic daily bars: trades and yardstick match a plain loop."""
import datetime as dt

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("pandas")

from tjlbt import swing  # noqa: E402


def _data(ns=40, nd=330, seed=3):
    rng = np.random.default_rng(seed)
    syms = [f"S{i:02d}" for i in range(ns)] + ["SPY"]
    r = rng.normal(0.0003, 0.02, (nd, ns + 1))
    c = 50 * np.exp(np.cumsum(r, axis=0))
    o = c * np.exp(rng.normal(0, 0.006, c.shape))
    h, lo = np.maximum(o, c) * 1.01, np.minimum(o, c) * 0.99
    v = rng.uniform(1e6, 2e6, c.shape)
    c[300:, 7] = np.nan                                      # S07 delisted on day 300
    for m in (o, h, lo, v):
        m[300:, 7] = np.nan
    d0 = dt.date(2024, 1, 1)
    dates = [d0 + dt.timedelta(days=i) for i in range(nd)]
    return swing.Data(dates, syms, o, h, lo, c, v)


def test_trades_match_a_plain_loop():
    D = _data()
    ind = swing.Ind(D)
    sig = ind.rsi2 < 20
    ex = swing.EXITS["sma5"]
    t = swing.trades(ind, sig.copy(), -ind.rsi2, 100, ex)
    assert len(t["d"]) > 50
    bc, bo = ind.bench(100)
    for i in range(0, len(t["d"]), 7):
        d, s = int(t["d"][i]), int(t["s"][i])
        e = d + 1
        assert ind.U[100][d, s] and sig[d, s]
        H = ex["hold"]
        for j in range(H):
            k = e + j
            if j < H - 1 and ind.C[k, s] > ind.sma5[k, s]:
                px, xk, xo = ind.Of[k + 1, s], k + 1, 1
                break
            if j == H - 1:
                px, xk, xo = ind.Cf[k, s], k, 0
        assert (int(t["x"][i]), int(t["xo"][i])) == (xk, xo)
        assert t["ret"][i] == pytest.approx(px / D.o[e, s] - 1 - swing.COST)
        # yardstick: same list (as of d) and volatility fifth, same entry open and exit moment
        b = ind.bucket[d, s]
        u = [q for q in range(ind.ns) if ind.U[100][d, q] and ind.bucket[d, q] == b and not np.isnan(D.o[e, q])]
        P = ind.Of if xo else ind.Cf
        want = np.mean([P[xk, q] / ind.Of[e, q] for q in u]) - 1
        assert t["exc"][i] == pytest.approx(t["ret"][i] - want, abs=1e-5)


def test_time_exit_and_month_exit():
    D = _data()
    ind = swing.Ind(D)
    sig = np.zeros((ind.nd, ind.ns), bool)
    sig[260, 3] = True
    t = swing.trades(ind, sig.copy(), np.zeros_like(D.c), 100, swing.EXITS["t5"])
    assert int(t["x"][0]) == 265 and int(t["xo"][0]) == 0
    assert t["ret"][0] == pytest.approx(D.c[265, 3] / D.o[261, 3] - 1 - swing.COST)
    me = int(np.flatnonzero(ind.month_end[262:])[0]) + 262
    t = swing.trades(ind, sig.copy(), np.zeros_like(D.c), 100, swing.EXITS["month"])
    assert (int(t["x"][0]), int(t["xo"][0])) == (me + 1, 1)


def test_delisted_stock_leaves_the_list_and_exits_flat():
    D = _data()
    ind = swing.Ind(D)
    assert not ind.U[1000][300:, 7].any()
    sig = np.zeros((ind.nd, ind.ns), bool)
    sig[296, 7] = True
    t = swing.trades(ind, sig.copy(), np.zeros_like(D.c), 100, swing.EXITS["t10"])
    assert t["ret"][0] == pytest.approx(D.c[299, 7] / D.o[297, 7] - 1 - swing.COST)


def test_portfolio_books_one_trade():
    D = _data()
    ind = swing.Ind(D)
    sig = np.zeros((ind.nd, ind.ns), bool)
    sig[260, 3] = True
    t = swing.trades(ind, sig.copy(), np.zeros_like(D.c), 100, swing.EXITS["t5"])
    eq = swing.portfolio(ind, t, k=5, start=255, end=275)
    assert eq[-1] - 1 == pytest.approx((t["ret"][0]) / 5, rel=2e-2)


def test_load_reads_month_files(tmp_path):
    import csv
    import gzip
    root = tmp_path / "d"
    (root / "1d").mkdir(parents=True)
    rows = []
    for i, day in enumerate((dt.date(2024, 1, 2), dt.date(2024, 1, 3))):
        ts = int(dt.datetime(day.year, day.month, day.day, 5, tzinfo=dt.timezone.utc).timestamp())
        rows += [("SPY", ts, 400, 401, 399, 400 + i, 5e7), ("AAA", ts, 100, 101, 99, 100, 1e5),
                 ("BIG", ts, 50, 51, 49, 50 + i, 1e6)]
    with gzip.open(root / "1d" / "2024-01.csv.gz", "wt", newline="") as f:
        csv.writer(f).writerows(rows)
    D = swing.Data.load(str(root))
    assert D.dates == [dt.date(2024, 1, 2), dt.date(2024, 1, 3)]
    assert set(D.syms) == {"SPY", "BIG"}                      # AAA never reaches $20M a day
    assert D.c[1, D.col["BIG"]] == 51

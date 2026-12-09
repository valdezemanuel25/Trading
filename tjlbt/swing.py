"""Swing-strategy study: genuinely different strategy families on daily bars, held for days to a month.

Research only; nothing here touches the bot. Why: the replay, the exit study and the entry study all found no edge in
intraday momentum/catalyst trading, so this tests other styles on the same free Alpaca data:

  pullback   buy a short dip in a liquid stock (RSI(2) low), optionally only in an uptrend (above its 200-day)
  drop       buy after a 5-day fall of 5/10/15% (short-term reversal)
  breakout   buy a close at a new 20/50/252-day high (trend following), trailing or time exits
  gapup      buy the day after a big gap up on heavy volume (news/earnings drift proxy), hold 5-60 days
  gapdown    buy the day after a big gap down (rebound)
  monthly    once a month hold the top 10/30 names by 12-1 or 6-1 month momentum, 3-month return, nearness to the
             52-week high, lowest volatility, or worst last month (reversal)
  index      SPY/QQQ/IWM/DIA timing: RSI(2) dips, turn of the month, 200-day trend
  random     random stocks with the same exits: what chance looks like

Point in time: each day's list is that day's most liquid US stocks (top 100/500/1000 by 20-day dollar volume, close
>= $10, 252+ days of history), including names later delisted. Signals use the close of day D; every trade enters at
D+1's open, so nothing looks ahead. Exits: a time exit at the close of the Nth day held, or a signal exit (seen at a
close) at the next open. Costs: 0.15% a round trip.

The yardstick for every trade is the average stock of the same list and the same volatility fifth, bought at the same
open and sold at the same moment ("excess"). That removes the market's drift and most of the "it just bought riskier
stocks" effect, so a positive excess is skill, not a bull market. Pick on 2017-01 to 2025-06 (in sample), check on
2025-07 on (out of sample). t is on monthly averages of excess, to allow for overlapping holds.

Files under ROOT (Actions cache, never git): assets.json and 1d/YYYY-MM.csv.gz as in broad.py, from 2016.
Needs numpy and pandas (the workflow installs them for this mode only; the bot stays stdlib).
"""
import datetime as dt
import gzip
import math
import os
import sys

import numpy as np
import pandas as pd

COST = 0.0015
IS_END = dt.date(2025, 7, 1)           # first out-of-sample day
STATS_FROM = dt.date(2017, 1, 1)       # 252 days of warm-up after the first bar (2016-01)
ORIG_IS = dt.date(2024, 2, 1)          # the earlier studies' in-sample start, shown for comparison
ETFS = ["SPY", "QQQ", "IWM", "DIA"]
TOPS = (100, 500, 1000)
MIN_PRICE = 10.0
MIN_MONTH_USD = 20e6
JUMP = 3.0                             # a day's close/close beyond x3 or /3: bad data (unadjusted split etc.)
NB = 5                                 # volatility fifths for the yardstick
HMAX = 121


def log(*a):
    print(*a, file=sys.stderr, flush=True)


# ---------- data ----------
def fetch(api, root, start, end):
    from . import broad
    syms = broad.fetch_assets(api, root)
    syms = sorted(set(syms) | set(ETFS))
    broad.fetch_daily(api, root, syms, start, end)


def _read(p):
    return pd.read_csv(p, header=None, names=["s", "t", "o", "h", "l", "c", "v"], compression="gzip",
                       dtype={"s": str, "t": np.int64, "o": float, "h": float, "l": float, "c": float, "v": float})


class Data:
    """Dense day x symbol matrices. Symbols kept: ETFS plus any stock with a month of >= $20M average dollar volume."""

    def __init__(self, dates, syms, o, h, l, c, v):
        self.dates = list(dates)                      # datetime.date, ascending
        self.syms = list(syms)
        self.o, self.h, self.l, self.c, self.v = o, h, l, c, v
        self.col = {s: i for i, s in enumerate(self.syms)}

    @classmethod
    def load(cls, root, min_month_usd=MIN_MONTH_USD):
        d1 = os.path.join(root, "1d")
        files = [os.path.join(d1, f) for f in sorted(os.listdir(d1)) if f.endswith(".csv.gz")]
        keep = set(ETFS)
        for p in files:
            df = _read(p)
            dv = (df.c * df.v).groupby(df.s).mean()
            keep |= set(dv.index[dv >= min_month_usd])
        frames = []
        for p in files:
            df = _read(p)
            frames.append(df[df.s.isin(keep)])
        df = pd.concat(frames, ignore_index=True)
        df["d"] = df.t // 86400                       # daily bars are stamped at midnight ET = 04:00/05:00 UTC
        df = df.drop_duplicates(["s", "d"], keep="last")
        spy_days = sorted(df.d[df.s == "SPY"].unique())
        mats = {}
        for k in "ohlcv":
            m = df.pivot(index="d", columns="s", values=k).reindex(spy_days)
            mats[k] = m
        syms = list(mats["c"].columns)
        dates = [dt.date(1970, 1, 1) + dt.timedelta(days=int(x)) for x in spy_days]
        return cls(dates, syms, *(mats[k][syms].to_numpy(dtype=np.float64) for k in "ohlcv"))


# ---------- indicators ----------
class Ind:
    """Everything a signal or exit needs, as day x symbol arrays (row = the close of that day)."""

    def __init__(self, D):
        self.D = D
        nd, ns = D.c.shape
        self.nd, self.ns = nd, ns
        C = pd.DataFrame(D.c)
        O, H, L, V = (pd.DataFrame(x) for x in (D.o, D.h, D.l, D.v))
        self.Cf = C.ffill().to_numpy()
        self.Of = O.fillna(C.ffill()).to_numpy()      # after a delisting: flat at the last close
        self.Of = np.where(np.isnan(self.Of), self.Cf, self.Of)
        self.has_o = ~np.isnan(D.o)
        prev = C.shift(1)
        r1 = C / prev
        self.jump = ((r1 > JUMP) | (r1 < 1 / JUMP)).to_numpy()
        adv = (C * V).rolling(20, min_periods=15).mean()
        nhist = C.notna().cumsum()
        stock = np.array([s not in ETFS for s in D.syms])
        base = (C >= MIN_PRICE) & (nhist >= 252) & adv.notna() & C.notna()
        base = base & pd.DataFrame(np.broadcast_to(stock, (nd, ns)))
        rank = adv.where(base).rank(axis=1, ascending=False, method="first").to_numpy()
        self.U = {t: (rank <= t) for t in TOPS}
        self.sma5 = C.rolling(5).mean().to_numpy()
        self.sma200 = C.rolling(200, min_periods=180).mean().to_numpy()
        diff = C.diff()
        ag = diff.clip(lower=0).ewm(alpha=0.5, adjust=False, ignore_na=True).mean()
        al = (-diff).clip(lower=0).ewm(alpha=0.5, adjust=False, ignore_na=True).mean()
        rsi = 100 - 100 / (1 + ag / al.replace(0, np.nan))
        self.rsi2 = rsi.where(al > 0, 100.0).where(C.notna()).to_numpy()
        hv, lv, pv = D.h, D.l, prev.to_numpy()
        tr = pd.DataFrame(np.fmax(np.fmax(hv - lv, np.abs(hv - pv)), np.abs(lv - pv)))
        atr = tr.rolling(14, min_periods=10).mean()
        self.atr = atr.to_numpy()
        self.hi = {n: H.rolling(n, min_periods=int(n * 0.9)).max().shift(1).to_numpy() for n in (20, 50, 252)}
        self.lo20 = L.rolling(20, min_periods=18).min().shift(1).to_numpy()
        self.ret5 = (C / C.shift(5) - 1).to_numpy()
        self.ret21 = (C / C.shift(21) - 1).to_numpy()
        self.ret63 = (C / C.shift(63) - 1).to_numpy()
        self.mom12 = (C.shift(21) / C.shift(252) - 1).to_numpy()
        self.mom6 = (C.shift(21) / C.shift(126) - 1).to_numpy()
        self.vol60 = np.log(r1).rolling(60, min_periods=50).std().to_numpy()
        self.volrel = (V / V.rolling(50, min_periods=40).mean().shift(1)).to_numpy()
        self.gap = (O / prev - 1).to_numpy()
        self.C, self.O, self.H, self.L = D.c, D.o, D.h, D.l
        # volatility fifth within the top-1000 list (the yardstick compares like with like)
        ap = (atr / C).where(pd.DataFrame(self.U[1000]))
        pct = ap.rank(axis=1, pct=True).to_numpy()
        self.bucket = np.where(np.isnan(pct), -1, np.minimum(np.floor(np.nan_to_num(pct) * NB), NB - 1)).astype(np.int8)
        months = np.array([d.year * 12 + d.month for d in D.dates])
        self.month_end = np.r_[months[1:] != months[:-1], False]
        spy = D.col["SPY"]
        self.spy_up = np.nan_to_num(D.c[:, spy] > self.sma200[:, spy]).astype(bool)
        self.spy = spy
        self.mon = months
        self._bench = {}

    # yardstick: average return of the same list and volatility fifth, from the open of e to day e+j
    def bench(self, top):
        if top in self._bench:
            return self._bench[top]
        nd, W = self.nd, HMAX + 1
        bc = np.full((nd, W, NB), np.nan, np.float32)
        bo = np.full((nd, W, NB), np.nan, np.float32)
        U, B = self.U[top], self.bucket
        for e in range(1, nd):
            u = np.flatnonzero(U[e - 1] & self.has_o[e])
            if not len(u):
                continue
            w = min(W, nd - e)
            o0 = self.Of[e, u]
            rc = self.Cf[e:e + w][:, u] / o0
            ro = self.Of[e:e + w][:, u] / o0
            rc[(rc > JUMP) | (rc < 1 / JUMP)] = np.nan
            ro[(ro > JUMP) | (ro < 1 / JUMP)] = np.nan
            b = B[e - 1, u]
            for k in range(NB):
                m = b == k
                if m.sum() >= 3:
                    with np.errstate(all="ignore"):
                        bc[e, :w, k] = np.nanmean(rc[:, m], axis=1) - 1
                        bo[e, :w, k] = np.nanmean(ro[:, m], axis=1) - 1
        self._bench[top] = (bc, bo)
        return bc, bo


# ---------- trades ----------
def exit_matrix(I, name):
    """Boolean day x symbol (or day) matrix: an exit seen at that close, taken at the next open."""
    if name == "sma5":
        return I.C > I.sma5
    if name == "rsi70":
        return I.rsi2 > 70
    if name == "lo20":
        return I.C < I.lo20
    if name == "month":
        return I.month_end
    raise ValueError(name)


def trades(I, sig, score, top, ex, chunk=20000):
    """All trades of a signal mask (day x symbol, at the close) with exit spec ex = {hold, sig?, trail?}.
    Returns a dict of arrays: d (signal day), e (entry day), s, x (exit day), xo (1 = exit at that open, 0 = close),
    ret (net of costs), exc (ret - yardstick), spy (ret - SPY same window), score."""
    U = I.U[top]
    sig = sig & U
    sig[-1] = False
    d, s = np.nonzero(sig)
    e = d + 1
    ok = I.has_o[e, s]
    d, s, e = d[ok], s[ok], e[ok]
    H = ex["hold"]
    W = H + 1
    xm = exit_matrix(I, ex["sig"]) if ex.get("sig") else None
    bc, bo = I.bench(top)
    out = {k: [] for k in ("d", "e", "s", "x", "xo", "ret", "exc", "spy", "score")}
    for a in range(0, len(d), chunk):
        dd, ss, ee = d[a:a + chunk], s[a:a + chunk], e[a:a + chunk]
        rows = ee[:, None] + np.arange(W)[None, :]
        inb = rows < I.nd
        rows_c = np.minimum(rows, I.nd - 1)
        Cw = I.Cf[rows_c, ss[:, None]]
        Ow = I.Of[rows_c, ss[:, None]]
        hit = np.zeros((len(dd), H), bool)
        if xm is not None:
            hit |= (xm[rows_c[:, :H]] if xm.ndim == 1 else xm[rows_c[:, :H], ss[:, None]])
        if ex.get("trail"):
            hc = np.fmax.accumulate(Cw[:, :H], axis=1)
            atr0 = I.atr[dd, ss]
            hit |= Cw[:, :H] < hc - ex["trail"] * atr0[:, None]
        hit &= inb[:, :H]
        first = np.where(hit.any(1), hit.argmax(1), H)
        sig_exit = first < H - 1                     # a signal on the last day loses to the time exit at that close
        j = np.where(sig_exit, first + 1, H - 1)
        xo = sig_exit.astype(np.int8)
        valid = (ee + j) < I.nd
        idx = np.arange(len(dd))
        px = np.where(sig_exit, Ow[idx, np.minimum(j, W - 1)], Cw[idx, np.minimum(j, W - 1)])
        entry = Ow[:, 0]
        gross = px / entry - 1
        jw = I.jump[rows_c, ss[:, None]] & inb & (np.arange(W)[None, :] <= j[:, None]) & (np.arange(W)[None, :] > 0)
        valid &= ~jw.any(1) & np.isfinite(gross)
        b = I.bucket[dd, ss]
        jj = np.minimum(j, W - 1)
        ben = np.where(sig_exit, bo[ee, jj, np.maximum(b, 0)], bc[ee, jj, np.maximum(b, 0)])
        valid &= (b >= 0) & np.isfinite(ben)
        sp = I.spy
        spx = np.where(sig_exit, I.Of[np.minimum(ee + j, I.nd - 1), sp], I.Cf[np.minimum(ee + j, I.nd - 1), sp])
        spr = spx / I.Of[ee, sp] - 1
        net = gross - COST
        v = valid
        for k, arr in (("d", dd), ("e", ee), ("s", ss), ("x", ee + j), ("xo", xo), ("ret", net),
                       ("exc", net - ben), ("spy", net - spr), ("score", score[dd, ss])):
            out[k].append(arr[v])
    ints = ("d", "e", "s", "x", "xo")
    return {k: (np.concatenate(v) if v else np.array([], dtype=int if k in ints else float)) for k, v in out.items()}


def top_n_per_day(sig, score, n):
    """Keep only the n best-scored signals of each day."""
    sc = np.where(sig, score, -np.inf)
    keep = np.zeros_like(sig)
    for r in np.flatnonzero(sig.any(1)):
        row = sc[r]
        k = min(n, int(np.isfinite(row).sum()))
        idx = np.argpartition(-row, k - 1)[:k]
        keep[r, idx] = True
    return keep & sig


# ---------- variants ----------
TIME = {f"t{n}": {"hold": n} for n in (3, 5, 10, 20, 60)}
EXITS = dict(TIME, sma5={"hold": 10, "sig": "sma5"}, rsi70={"hold": 10, "sig": "rsi70"},
             trail3={"hold": 120, "trail": 3.0}, lo20={"hold": 120, "sig": "lo20"},
             month={"hold": 30, "sig": "month"})


def variants():
    """(family, label, top, exit, builder(I) -> (sig, score)). Builders are cheap mask expressions."""
    V = []
    for top in TOPS:
        for a in (5, 10, 20):
            for tr in (False, True):
                for x in ("sma5", "rsi70", "t5", "t10"):
                    V.append(("pullback", f"RSI2<{a}{' above 200d' if tr else ''}", top, x,
                              lambda I, a=a, tr=tr: ((I.rsi2 < a) & ((I.C > I.sma200) if tr else True), -I.rsi2)))
        for b in (0.05, 0.10, 0.15):
            for tr in (False, True):
                for x in ("t3", "t5", "t10", "sma5"):
                    V.append(("drop", f"5-day drop {b:.0%}+{' above 200d' if tr else ''}", top, x,
                              lambda I, b=b, tr=tr: ((I.ret5 <= -b) & ((I.C > I.sma200) if tr else True), -I.ret5)))
        for n in (20, 50, 252):
            for tr in (False, True):
                for vf in (False, True):
                    for x in ("trail3", "lo20", "t20", "t60"):
                        V.append(("breakout", f"new {n}-day high{' above 200d' if tr else ''}"
                                              f"{' vol 1.5x' if vf else ''}", top, x,
                                  lambda I, n=n, tr=tr, vf=vf: ((I.C > I.hi[n]) & ((I.C > I.sma200) if tr else True)
                                                                & ((I.volrel >= 1.5) if vf else True), I.volrel)))
        for g in (0.04, 0.08):
            for vr in (2, 4):
                for st in (False, True):
                    for x in ("t5", "t20", "t60", "trail3"):
                        V.append(("gapup", f"gap up {g:.0%}+ vol {vr}x{' strong close' if st else ''}", top, x,
                                  lambda I, g=g, vr=vr, st=st: (
                                      (I.gap >= g) & (I.volrel >= vr)
                                      & (((I.C > I.O) & (I.C - I.L >= 0.5 * (I.H - I.L))) if st else True), I.gap)))
        for g in (0.04, 0.08):
            for rv in (False, True):
                for x in ("t3", "t5", "t10", "t20"):
                    V.append(("gapdown", f"gap down {g:.0%}+{' green day' if rv else ''}", top, x,
                              lambda I, g=g, rv=rv: ((I.gap <= -g) & ((I.C > I.O) if rv else True), -I.gap)))
        metrics = {"12-1 momentum": lambda I: I.mom12, "6-1 momentum": lambda I: I.mom6,
                   "3-month return": lambda I: I.ret63, "near 52w high": lambda I: I.C / I.hi[252],
                   "low volatility": lambda I: -I.vol60, "worst last month": lambda I: -I.ret21}
        for mname, f in metrics.items():
            for n in (10, 30):
                for rg in (False, True):
                    V.append(("monthly", f"top {n} {mname}{' if SPY above 200d' if rg else ''}", top, "month",
                              lambda I, f=f, n=n, rg=rg, top=top: _monthly(I, f(I), n, rg, top)))
    for top in (500, 1000):
        for k in (3, 20):
            for x in ("t3", "t10", "t60", "sma5"):
                for seed in (1, 2, 3):
                    V.append(("random", f"{k} random a day seed {seed}", top, x,
                              lambda I, k=k, seed=seed, top=top: _random(I, top, k, seed)))
    for top in TOPS:
        for seed in (1, 2, 3):
            V.append(("random", f"10 random monthly seed {seed}", top, "month",
                      lambda I, seed=seed, top=top: _random(I, top, 10, seed, monthly=True)))
    return V


def _monthly(I, score, n, regime, top):
    sig = np.isfinite(score) & I.month_end[:, None] & I.U[top]
    if regime:
        sig &= I.spy_up[:, None]
    return top_n_per_day(sig, np.nan_to_num(score, nan=-np.inf), n), np.nan_to_num(score, nan=-1e9)


def _random_like(I, top, sig, seed):
    """Random stocks of the same list, as many each day as the rule had signals that day."""
    counts = (sig & I.U[top]).sum(1)
    rng = np.random.default_rng(seed)
    sc = rng.random(I.U[top].shape)
    sc = np.where(I.U[top], sc, -np.inf)
    out = np.zeros_like(I.U[top])
    for r in np.flatnonzero(counts):
        n = min(int(counts[r]), int(I.U[top][r].sum()))
        if n:
            out[r, np.argpartition(-sc[r], n - 1)[:n]] = True
    return out, sc


def _random(I, top, k, seed, monthly=False):
    rng = np.random.default_rng(seed)
    sc = rng.random(I.U[top].shape)
    sig = I.U[top].copy()
    if monthly:
        sig &= I.month_end[:, None]
    return top_n_per_day(sig, sc, k), sc


# ---------- statistics ----------
def period_masks(I, t):
    dates = np.array([x.toordinal() for x in I.D.dates])
    dd = dates[t["d"]]
    return {"is": (dd >= STATS_FROM.toordinal()) & (dd < IS_END.toordinal()),
            "oos": dd >= IS_END.toordinal(),
            "orig_is": (dd >= ORIG_IS.toordinal()) & (dd < IS_END.toordinal())}


def summarize(I, t, m):
    n = int(m.sum())
    if n == 0:
        return {"n": 0}
    exc, ret = t["exc"][m], t["ret"][m]
    mon = I.mon[t["d"][m]]
    df = pd.DataFrame({"m": mon, "x": exc})
    mm = df.groupby("m").x.mean()
    tval = float(mm.mean() / mm.std(ddof=1) * math.sqrt(len(mm))) if len(mm) > 2 and mm.std(ddof=1) > 0 else 0.0
    hold = (t["x"][m] - t["e"][m] + 1).mean()
    return {"n": n, "months": len(mm), "win": float((ret > 0).mean()), "ret": float(ret.mean()),
            "exc": float(exc.mean()), "vs_spy": float(t["spy"][m].mean()), "t": tval, "hold": float(hold),
            "per_month": n / max(len(mm), 1)}


def by_year(I, t, m):
    yrs = np.array([I.D.dates[x].year for x in t["d"][m]])
    df = pd.DataFrame({"y": yrs, "x": t["exc"][m]})
    return df.groupby("y").x.agg(["mean", "count"])


# ---------- portfolio ----------
def portfolio(I, t, k=5, start=None, end=None, cost=COST):
    """K equal slots (1/K of equity at entry), best score first, no stock twice. Daily equity series (start = 1)."""
    nd = I.nd
    d0 = 0 if start is None else start
    d1 = nd if end is None else end
    order = np.lexsort((-t["score"], t["e"]))
    by_e = {}
    for i in order:
        e = int(t["e"][i])
        if d0 < e < d1:
            by_e.setdefault(e, []).append(i)
    cash, pos, eq = 1.0, {}, []          # pos: s -> (shares, x, xo)
    last_eq = 1.0
    for day in range(d0, d1):
        sold = {}
        for s, (sh, x, xo) in list(pos.items()):
            if xo == 1 and x == day:
                sold[s] = sh * I.Of[day, s]
                cash += sold[s] * (1 - cost / 2)
                del pos[s]
        for i in by_e.get(day, ()):
            if len(pos) >= k:
                break
            s = int(t["s"][i])
            if s in pos:
                continue
            size = min(last_eq / k, cash)
            if size <= 0:
                break
            c_in = cost / 2
            if s in sold:                                   # a re-buy of what was just sold: no round trip really
                cash += sold.pop(s) * cost / 2
                c_in = 0.0
            pos[s] = (size * (1 - c_in) / I.Of[day, s], int(t["x"][i]), int(t["xo"][i]))
            cash -= size
        for s, (sh, x, xo) in list(pos.items()):
            if xo == 0 and x == day:
                cash += sh * I.Cf[day, s] * (1 - cost / 2)
                del pos[s]
        last_eq = cash + sum(sh * I.Cf[day, s] for s, (sh, _, _) in pos.items())
        eq.append(last_eq)
    return np.array(eq)


def perf(eq, dates=None):
    if len(eq) < 2:
        return {}
    r = np.diff(eq) / eq[:-1]
    yrs = len(eq) / 252
    cagr = eq[-1] ** (1 / yrs) - 1 if eq[-1] > 0 else -1.0
    dd = float((eq / np.maximum.accumulate(eq) - 1).min())
    sh = float(r.mean() / r.std() * math.sqrt(252)) if r.std() > 0 else 0.0
    pnl = np.diff(eq)
    tot = eq[-1] - eq[0]
    best10 = float(np.sort(pnl)[-10:].sum() / tot) if tot > 0 else float("nan")
    return {"total": float(eq[-1] - 1), "cagr": float(cagr), "maxdd": dd, "sharpe": sh, "best10": best10}


def spy_equity(I, a, b):
    c = I.Cf[a:b, I.spy]
    return c / I.Of[a, I.spy]


# ---------- index timing ----------
def index_study(I):
    rows = []
    dates = I.D.dates
    nd = I.nd
    is_a = next(i for i, d in enumerate(dates) if d >= STATS_FROM)
    oos_a = next((i for i, d in enumerate(dates) if d >= IS_END), nd)
    days_in_month = np.zeros(nd, int)
    for i in range(nd):
        days_in_month[i] = 1 if i == 0 or I.mon[i] != I.mon[i - 1] else days_in_month[i - 1] + 1
    for etf in ETFS:
        if etf not in I.D.col:
            continue
        s = I.D.col[etf]
        C, O = I.Cf[:, s], I.Of[:, s]
        rules = {
            "RSI2<10 above 200d, out when above 5-day": (I.rsi2[:, s] < 10) & (C > I.sma200[:, s]),
            "RSI2<10, out when above 5-day": I.rsi2[:, s] < 10,
            "turn of month (last day to 3rd day)": None,
            "above 200-day average": C > I.sma200[:, s],
        }
        for name, entry in rules.items():
            inpos = np.zeros(nd, bool)       # held over day i (open i to open i+1)
            held, cnt = False, 0
            for i in range(1, nd):
                if name.startswith("turn"):
                    held = I.month_end[i] or days_in_month[i] <= 3
                elif name.startswith("above"):
                    held = bool(entry[i - 1])
                else:
                    if held:
                        cnt += 1
                        if C[i - 1] > I.sma5[i - 1, s] or cnt >= 10:
                            held = False
                    if not held and entry[i - 1]:
                        held, cnt = True, 0
                inpos[i] = held
            # open-to-open daily returns; costs when the position changes
            oo = np.r_[O[1:] / O[:-1] - 1, 0.0]
            sw = np.r_[inpos[0], inpos[1:] != inpos[:-1]]
            r = np.where(inpos, oo, 0.0) - sw * COST / 2
            for per, a, b in (("is", is_a, oos_a), ("oos", oos_a, nd - 1)):
                if b - a < 20:
                    continue
                eq = np.cumprod(1 + r[a:b])
                bh = np.cumprod(1 + oo[a:b])
                p, q = perf(np.r_[1.0, eq]), perf(np.r_[1.0, bh])
                inm = inpos[a:b]
                x_in, x_all = oo[a:b][inm], oo[a:b]
                tv = ((x_in.mean() - x_all.mean()) / (x_in.std(ddof=1) / math.sqrt(len(x_in)))
                      if len(x_in) > 2 else 0.0)
                rows.append({"etf": etf, "rule": name, "period": per, "exposure": float(inm.mean()),
                             "cagr": p["cagr"], "maxdd": p["maxdd"], "sharpe": p["sharpe"],
                             "bh_cagr": q["cagr"], "bh_maxdd": q["maxdd"], "bh_sharpe": q["sharpe"],
                             "day_in": float(x_in.mean()) if len(x_in) else 0.0, "day_all": float(x_all.mean()),
                             "t": float(tv)})
    return rows


# ---------- run + report ----------
def run(root, out, k=5, picks=5, only=None):
    D = Data.load(root)
    log(f"data: {len(D.dates)} days {D.dates[0]}..{D.dates[-1]}, {len(D.syms)} symbols")
    I = Ind(D)
    log("indicators done")
    for top in TOPS:
        I.bench(top)
    log("yardsticks done")
    rows = []
    V = variants()
    if only:
        V = [v for v in V if v[0] in only]
    for n, (fam, label, top, x, build) in enumerate(V):
        sig, score = build(I)
        sig = np.asarray(np.broadcast_to(sig, (I.nd, I.ns))) if np.ndim(sig) < 2 else sig
        t = trades(I, sig.copy(), np.nan_to_num(np.asarray(score, float), nan=-1e9), top, EXITS[x])
        pm = period_masks(I, t)
        row = {"family": fam, "variant": label, "top": top, "exit": x}
        for per, m in pm.items():
            for kk, vv in summarize(I, t, m).items():
                row[f"{per}_{kk}"] = vv
        rows.append(row)
        if n % 25 == 0:
            log(f"{n + 1}/{len(V)} {fam} {label} top{top} {x}: IS n={row.get('is_n')} exc={row.get('is_exc', 0):+.4f}"
                f" t={row.get('is_t', 0):+.1f}")
    df = pd.DataFrame(rows)
    md = report(I, V, df, k, picks)
    os.makedirs(out, exist_ok=True)
    df.to_csv(os.path.join(out, "swing_variants.csv"), index=False, float_format="%.5f")
    with open(os.path.join(out, "swing_report.md"), "w") as f:
        f.write(md + "\n")
    return md


def _pct(x, d=2):
    return "" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x * 100:+.{d}f}%"


def _row(r, p):
    if not (r.get(f"{p}_n", 0) > 0):
        return "0 | | | | | |"
    return (f"{int(r[f'{p}_n'])} | {r[f'{p}_win'] * 100:.0f}% | {_pct(r[f'{p}_ret'])} | {_pct(r[f'{p}_exc'])} | "
            f"{r[f'{p}_t']:+.1f} | {r[f'{p}_hold']:.0f}")


def report(I, V, df, k, picks):
    L = []
    D = I.D
    a = next(d for d in D.dates if d >= STATS_FROM)
    L.append("# Swing-strategy study: different strategy families on daily bars\n")
    L.append(f"Daily bars {D.dates[0]} to {D.dates[-1]}; {len(D.syms)} symbols ever liquid enough (incl. delisted). "
             f"In sample (IS, used to pick) = {a} to {IS_END - dt.timedelta(days=1)}; out of sample (OOS, only "
             f"looked at) = {IS_END} on. Entry at the next open after a signal; costs {COST:.2%} a round trip.\n")
    L.append("**Excess** = the trade's return minus the average stock of the same list and volatility fifth over the "
             "same days, so it is what the rule adds beyond 'be in the market'. t is on monthly averages; about 2 "
             "or more is what a real effect tends to show, but with hundreds of variants several will clear 2 in "
             "sample by luck. The random rows show what chance does.\n")
    real = df[df.family != "random"]
    rnd = df[df.family == "random"]
    elig = real[(real.is_n >= 300) & (real.is_months >= 36)]
    # 1. families
    L.append("## 1. Each family: share of variants with positive excess, and the median variant\n")
    L.append("| Family | Variants | IS excess > 0 | IS t >= 2 | of those, OOS excess > 0 | Median IS excess | "
             "Median OOS excess |")
    L.append("|---|---|---|---|---|---|---|")
    for fam, g in df.groupby("family", sort=False):
        g2 = g[g.is_n >= 100]
        hit = g2[g2.is_t >= 2]
        L.append(f"| {fam} | {len(g)} | {(g2.is_exc > 0).sum()} | {len(hit)} | {(hit.oos_exc > 0).sum()} | "
                 f"{_pct(g2.is_exc.median())} | {_pct(g2.oos_exc.median())} |")
    L.append("")
    # 2. top picks
    L.append(f"## 2. Best {20} in-sample picks (IS t on excess; at least 300 IS trades; at most 3 per family), "
             "then out of sample\n")
    L.append("| # | Family | Variant | List | Exit | IS trades | IS win | IS avg | IS excess | IS t | IS hold (days) | "
             "OOS trades | OOS win | OOS avg | OOS excess | OOS t | OOS hold (days) |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    top = elig.sort_values("is_t", ascending=False)
    chosen, per_fam, seen = [], {}, set()
    for _, r in top.iterrows():
        if per_fam.get(r.family, 0) >= 3 or (r.family, r.variant, r.exit, r.is_n) in seen:
            continue                                  # same trades on a bigger list: show once
        seen.add((r.family, r.variant, r.exit, r.is_n))
        per_fam[r.family] = per_fam.get(r.family, 0) + 1
        chosen.append(r)
        if len(chosen) >= 20:
            break
    for i, r in enumerate(chosen, 1):
        L.append(f"| {i} | {r.family} | {r.variant} | top {r.top} | {r.exit} | {_row(r, 'is')} | {_row(r, 'oos')} |")
    L.append("")
    # chance
    L.append("## 3. Chance: real rules vs random picks\n")
    L.append("| Group | Variants (300+ IS trades) | IS excess > 0 | IS t >= 2 | of those, OOS excess > 0 | "
             "of those, OOS t >= 2 |")
    L.append("|---|---|---|---|---|---|")
    for name, g in (("Real rules", elig), ("Random picks", rnd[rnd.is_n >= 300])):
        h = g[g.is_t >= 2]
        L.append(f"| {name} | {len(g)} | {(g.is_exc > 0).sum()} | {len(h)} | {(h.oos_exc > 0).sum()} | "
                 f"{(h.oos_t >= 2).sum()} |")
    both = elig[(elig.is_t >= 2) & (elig.oos_exc > 0)].sort_values("oos_t", ascending=False)
    L.append("")
    L.append(f"Real variants with IS t >= 2 and positive OOS excess: {len(both)}.\n")
    if len(both):
        L.append("| Family | Variant | List | Exit | IS trades | IS win | IS avg | IS excess | IS t | IS hold (days) | "
                 "OOS trades | OOS win | OOS avg | OOS excess | OOS t | OOS hold (days) |")
        L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for _, r in both.head(25).iterrows():
            L.append(f"| {r.family} | {r.variant} | top {r.top} | {r.exit} | {_row(r, 'is')} | {_row(r, 'oos')} |")
        L.append("")
    # 4. portfolios for the top picks
    L.append(f"## 4. The top {picks} picks as a real account: {k} equal slots, best signal first, vs SPY and vs "
             f"random picks with the same exits\n")
    L.append("Random = the same list, the same exit rule and slots, but random stocks (20 tries; the median, and how "
             "many of the 20 the rule beat). Best 10 days = share of the period's profit made on its 10 best days.\n")
    L.append("| # | Variant | Period | Return | CAGR | Max drawdown | Sharpe | Best 10 days | SPY CAGR | SPY max DD | "
             "SPY Sharpe | Random CAGR (median) | Beat random |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    dates = D.dates
    is_a = next(i for i, d in enumerate(dates) if d >= STATS_FROM)
    oos_a = next((i for i, d in enumerate(dates) if d >= IS_END), I.nd)
    lookup = {(v[0], v[1], v[2], v[3]): v for v in V}
    yearly = []
    for i, r in enumerate(chosen[:picks], 1):
        fam, label, tp, x, build = lookup[(r.family, r.variant, r.top, r.exit)]
        sig, score = build(I)
        sig = np.asarray(np.broadcast_to(sig, (I.nd, I.ns))) if np.ndim(sig) < 2 else sig
        score = np.nan_to_num(np.asarray(score, float), nan=-1e9)
        t = trades(I, sig.copy(), score, tp, EXITS[x])
        rand_t = [trades(I, *_random_like(I, tp, sig, 100 + sd), tp, EXITS[x]) for sd in range(20)]
        for per, a, b in (("IS", is_a, oos_a), ("OOS", oos_a, I.nd)):
            if b - a < 20:
                continue
            eq = portfolio(I, t, k, a, b)
            p = perf(np.r_[1.0, eq])
            q = perf(np.r_[1.0, spy_equity(I, a, b)])
            rc = [perf(np.r_[1.0, portfolio(I, rt, k, a, b)])["cagr"] for rt in rand_t]
            beat = sum(p["cagr"] > c for c in rc)
            L.append(f"| {i} | {fam}: {label}, top {tp}, {x} | {per} | {_pct(p['total'], 0)} | {_pct(p['cagr'], 1)} | "
                     f"{_pct(p['maxdd'], 0)} | {p['sharpe']:.2f} | {_pct(p['best10'], 0)} | {_pct(q['cagr'], 1)} | "
                     f"{_pct(q['maxdd'], 0)} | {q['sharpe']:.2f} | {_pct(float(np.median(rc)), 1)} | {beat}/20 |")
            if per == "IS":
                yearly.append((i, f"{fam}: {label}, top {tp}, {x}", by_year(I, t, period_masks(I, t)["is"]
                                                                               | period_masks(I, t)["oos"])))
    L.append("")
    if yearly:
        yrs = sorted({y for _, _, g in yearly for y in g.index})
        L.append("Average excess per trade by year (all trades of the rule, before slot limits):\n")
        L.append("| # | Variant | " + " | ".join(str(y) for y in yrs) + " |")
        L.append("|---|---|" + "---|" * len(yrs))
        for i, name, g in yearly:
            L.append(f"| {i} | {name} | " + " | ".join(_pct(g["mean"].get(y), 2) if y in g.index else ""
                                                       for y in yrs) + " |")
        L.append("")
    # 5. index timing
    L.append("## 5. Index ETF timing (100% in or out, open to open, same costs) vs buy and hold\n")
    L.append("t compares the average day held with the average of all days.\n")
    L.append("| ETF | Rule | Period | Time in market | CAGR | Max DD | Sharpe | Buy & hold CAGR | B&H max DD | "
             "B&H Sharpe | Avg day held | Avg day | t |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in index_study(I):
        L.append(f"| {r['etf']} | {r['rule']} | {r['period'].upper()} | {r['exposure']:.0%} | {_pct(r['cagr'], 1)} | "
                 f"{_pct(r['maxdd'], 0)} | {r['sharpe']:.2f} | {_pct(r['bh_cagr'], 1)} | {_pct(r['bh_maxdd'], 0)} | "
                 f"{r['bh_sharpe']:.2f} | {_pct(r['day_in'], 3)} | {_pct(r['day_all'], 3)} | {r['t']:+.1f} |")
    L.append("")
    # 6. same split as the earlier studies
    L.append("## 6. The earlier studies' split (pick on 2024-02 to 2025-06), for comparison\n")
    e2 = real[real.orig_is_n >= 150].sort_values("orig_is_t", ascending=False).head(10)
    L.append("| Family | Variant | List | Exit | 2024-02..2025-06 trades | excess | t | OOS trades | OOS excess | "
             "OOS t |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    for _, r in e2.iterrows():
        L.append(f"| {r.family} | {r.variant} | top {r.top} | {r.exit} | {int(r.orig_is_n)} | {_pct(r.orig_is_exc)} | "
                 f"{r.orig_is_t:+.1f} | {int(r.oos_n) if r.oos_n == r.oos_n else 0} | {_pct(r.oos_exc)} | "
                 f"{r.oos_t:+.1f} |")
    L.append("")
    L.append("## Limits\n")
    L.append("- Prices are split-adjusted but not dividend-adjusted (holding stocks and SPY both miss dividends).\n"
             "- Delisted names come from Alpaca's inactive asset list; some old delistings have no bars, so a little "
             "survivorship is left.\n"
             "- Days where a close jumps x3 or /3 are treated as bad data; trades through them are dropped.\n"
             "- Fills are at the official open or close; real fills, mostly for top-1000 names, can be a bit worse "
             "than the 0.15% cost.\n"
             "- Long only, as the project requires.")
    return "\n".join(L)


# ---------- momentum as a long-term account ----------
def momentum_account(root, out, seeds=20):
    """Momentum held as a real diversified account: each month-end, hold the N stocks with the best 12-1 (or 6-1)
    month return, equal weight, rebalanced at the next open; compared with SPY and with N random stocks of the same
    list (seeds tries). Answers: as an investment, would it have beaten just holding SPY?"""
    D = Data.load(root)
    I = Ind(D)
    dates = D.dates
    a = next(i for i, d in enumerate(dates) if d >= STATS_FROM)
    o = next((i for i, d in enumerate(dates) if d >= IS_END), I.nd)
    periods = (("2017-01 to 2025-06 (picked on)", a, o), ("2025-07 on (not seen)", o, I.nd),
               ("Whole 2017 on", a, I.nd))
    L = ["# Momentum as a 30-stock account vs SPY\n",
         f"Daily bars {dates[0]} to {dates[-1]}. At each month's last close, rank that day's most liquid stocks "
         "(top 500 or 1000 by 20-day dollar volume, close >= $10) by their return from 12 (or 6) months ago to 1 "
         "month ago; at the next open hold the best N in equal parts, selling what dropped out. Costs 0.15% a "
         "round trip on each change (a stock kept costs nothing). Prices are not dividend-adjusted, for SPY "
         "either (SPY's ~1.5% a year in dividends is missing on both sides, a little more than momentum stocks "
         "pay). Random = N random stocks of the same list each month, same rules but with no costs at all (they would "
         "otherwise lose on turnover alone; median of "
         f"{seeds} tries, and how many of them momentum beat).\n"]
    rows = []
    yearly = {}
    spy_y = {}
    curves = {}
    for top in (500, 1000):
        for name, f in (("12-1 momentum", I.mom12), ("6-1 momentum", I.mom6)):
            for n in (30, 50):
                for rg in (False, True):
                    sig, score = _monthly(I, f, n, rg, top)
                    t = trades(I, sig.copy(), score, top, EXITS["month"])
                    eq = portfolio(I, t, n, a, I.nd)
                    rt = [trades(I, *_random_like(I, top, sig, 500 + sd), top, EXITS["month"]) for sd in range(seeds)]
                    req = [portfolio(I, r, n, a, I.nd, cost=0.0) for r in rt]   # random pays no costs: a strict bar
                    label = f"top {n} by {name}, top-{top} list{', only when SPY above 200-day' if rg else ''}"
                    curves[label] = eq
                    for per, p0, p1 in periods:
                        if p1 - p0 < 20:
                            continue
                        seg = eq[p0 - a:p1 - a] / (eq[p0 - a - 1] if p0 > a else 1.0)
                        p = perf(np.r_[1.0, seg])
                        rc = []
                        for r in req:
                            rs = r[p0 - a:p1 - a] / (r[p0 - a - 1] if p0 > a else 1.0)
                            rc.append(perf(np.r_[1.0, rs])["cagr"])
                        q = perf(np.r_[1.0, spy_equity(I, p0, p1)])
                        mret = _monthly_returns(I, seg, p0)
                        rows.append((label, per, p, q, float(np.median(rc)), sum(p["cagr"] > c for c in rc),
                                     float(mret.min())))
                    yearly[label] = _yearly(I, eq, a)
    spy_y = _yearly(I, spy_equity(I, a, I.nd), a)
    L.append("## 1. Results by period\n")
    L.append("| Rule | Period | Return | CAGR | Max drawdown | Sharpe | Worst month | SPY CAGR | SPY max DD | SPY Sharpe "
             "| Random CAGR (median) | Beat random |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for label, per, p, q, rmed, beat, worst in rows:
        L.append(f"| {label} | {per} | {_pct(p['total'], 0)} | {_pct(p['cagr'], 1)} | {_pct(p['maxdd'], 0)} | "
                 f"{p['sharpe']:.2f} | {_pct(worst, 0)} | {_pct(q['cagr'], 1)} | {_pct(q['maxdd'], 0)} | "
                 f"{q['sharpe']:.2f} | {_pct(rmed, 1)} | {beat}/{seeds} |")
    L.append("")
    yrs = sorted(spy_y)
    L.append("## 2. Calendar-year returns\n")
    L.append("| Rule | " + " | ".join(str(y) for y in yrs) + " |")
    L.append("|---|" + "---|" * len(yrs))
    L.append("| SPY | " + " | ".join(_pct(spy_y[y], 0) for y in yrs) + " |")
    for label, yv in yearly.items():
        L.append(f"| {label} | " + " | ".join(_pct(yv.get(y), 0) for y in yrs) + " |")
    L.append("")
    os.makedirs(out, exist_ok=True)
    md = "\n".join(L)
    with open(os.path.join(out, "momentum_report.md"), "w") as fh:
        fh.write(md + "\n")
    return md


def _monthly_returns(I, seg, p0):
    mon = I.mon[p0:p0 + len(seg)]
    ends = np.r_[np.flatnonzero(mon[1:] != mon[:-1]), len(seg) - 1]
    vals = np.r_[1.0, seg[ends]]
    return vals[1:] / vals[:-1] - 1


def _yearly(I, eq, a):
    out, prev = {}, 1.0
    yrs = np.array([d.year for d in I.D.dates[a:a + len(eq)]])
    for y in sorted(set(yrs)):
        last = eq[np.flatnonzero(yrs == y)[-1]]
        out[int(y)] = float(last / prev - 1)
        prev = last
    return out

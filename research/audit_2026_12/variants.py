#!/usr/bin/env python3
"""Part 2-3: pre-declared rule variants on the longest history available (research only, no orders).

DATA: common.long_series(): Databento daily series in the repo (stocks from 2019-01, futures from 2020-01) to
2026-10-28, extended with Liquid weekday OHLC to 2026-12-11. 200-day SMA = 200 weekday closes (no value, so no
signal, before 200 closes exist). All tests start at the first day all five markets have a 200-day SMA
(2020-10-07) so periods are comparable. Decisions and fills at the daily close; $5,000 a trade, $5 per round trip,
no funding. Trades still open on 2026-12-11 are marked to that close (flagged).

SIMULATION: day by day across the five markets, as the live check does: exits first, then entries; at most 2
positions and one per market; same-day entries in the live priority (RSI2 family first, in market order CL, SP500,
GOOGL, NQ100, NVDA; then TR family CL, GOOGL, NQ100, NVDA; then watch-list setups). "Standalone" = the same rule with
no slot cap (one position per market).

PERIODS (fixed before running): ALL = entries 2020-10-07..2026-12-11; IS = entries before 2025-01-01 (~69% of the
span); OOS = 2025-01-01..2026-12-11; POST = entries from the go-live candle 2026-11-25.

VARIANT GRID (declared before any result was looked at; each changes ONE thing vs live):
 A. RSI(2) trend filter (threshold 10, exit close > 5-day SMA):
    A0 live: close > SMA200 | A1 no filter | A2 close > 0.95 x SMA200 | A3 close > 0.90 x SMA200
    A4 close > SMA100 | A5 close > SMA50
 B. RSI(2) entry threshold (filter SMA200, exit 5-day SMA): B5 < 5 | (B10 = live) | B15 < 15 | B20 < 20
 C. RSI(2) exit (filter SMA200, threshold 10): exit E in {sma5 (live), prevhigh: close > prior day's high,
    rsi70: RSI(2) > 70} x max hold in {none, 5, 10 days} x stop in {none, -8% from entry on the daily low, filled at
    the stop or the open if lower}. 18 combinations, 17 non-live.
 D. Trend reclaim (exit close < SMA200 or 20 days, unchanged): D0 live first close above | D1 confirmation: second
    close in a row above (entry on the 2nd) | D2 buffer: first close above 1.01 x SMA200.
 E. Watch list promotion (added to the live portfolio as a third priority, taking slots):
    E1 DEEP (NVDA, GOOGL): RSI(2) < 10, close <= 0.90 x SMA200, exit close > 5-day SMA
    E2 DOWN4-B200 (SP500, NQ100, NVDA, GOOGL): 4+ lower closes, close < SMA200, exit close > 5-day SMA

PORTFOLIO VERSION: A/B/C replace the live RSI(2) rule (live TR kept); D replaces live TR (live RSI(2) kept); E adds.

ROBUSTNESS TEST (declared before running): a variant is "robust enough to shadow" only if, in the 2-slot
portfolio, (1) net beats live in IS and (2) in OOS, (3) it still beats live with NVDA removed from both (ALL),
(4) it still beats live (ALL) after removing each side's 3 best trades, and (5) its worst trade and max drawdown are
no more than 1.5x live's.

  python3 research/audit_2026_12/variants.py   # writes out/variants.md, out/variant_trades.csv
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import COST_USD, GO_LIVE, KEYS, LAST, NOTIONAL, long_series  # noqa: E402

OUT = os.path.join(HERE, "out")
START = pd.Timestamp("2020-10-07")
SPLIT = pd.Timestamp("2025-01-01")
PERIODS = {"ALL": (START, LAST), "IS": (START, SPLIT - pd.Timedelta(days=1)), "OOS": (SPLIT, LAST),
           "POST": (GO_LIVE, LAST)}
RSI2_ORDER = ["CL", "SP500", "GOOGL", "NQ100", "NVDA"]
TR_ORDER = ["CL", "GOOGL", "NQ100", "NVDA"]
FAM_PRIO = {"RSI2": 0, "TR": 1, "WATCH": 2}


# ------------------------------------------------------------------ rules
class Rule:
    def __init__(self, name, fam, markets, entry, exit_, max_days=None, stop=None):
        self.name, self.fam, self.markets = name, fam, markets
        self.entry, self.exit, self.max_days, self.stop = entry, exit_, max_days, stop


def rsi2_rule(name, filt="sma200", thr=10, exit_="sma5", max_days=None, stop=None):
    def entry(a, i):
        c = a["close"][i]
        ok = {"sma200": c > a["sma200"][i], "none": True, "k95": c > 0.95 * a["sma200"][i],
              "k90": c > 0.90 * a["sma200"][i], "sma100": c > a["sma100"][i], "sma50": c > a["sma50"][i]}[filt]
        return bool(ok) and a["rsi2"][i] < thr and np.isfinite(a["sma200"][i])

    ex = {"sma5": lambda a, i, j: a["close"][j] > a["sma5"][j],
          "prevhigh": lambda a, i, j: a["close"][j] > a["high"][j - 1],
          "rsi70": lambda a, i, j: a["rsi2"][j] > 70}[exit_]
    return Rule(name, "RSI2", RSI2_ORDER, entry, ex, max_days, stop)


def tr_rule(name, mode="live"):
    def entry(a, i):
        c, s = a["close"], a["sma200"]
        if i < 2 or not np.isfinite(s[i - 2]):
            return False
        if mode == "live":
            return c[i] > s[i] and c[i - 1] <= s[i - 1]
        if mode == "confirm2":
            return c[i] > s[i] and c[i - 1] > s[i - 1] and c[i - 2] <= s[i - 2]
        if mode == "buf101":
            return c[i] > 1.01 * s[i] and c[i - 1] <= 1.01 * s[i - 1]
    return Rule(name, "TR", TR_ORDER, entry, lambda a, i, j: a["close"][j] < a["sma200"][j], 20)


def deep_rule():
    return Rule("E1 DEEP", "WATCH", ["NVDA", "GOOGL"],
                lambda a, i: np.isfinite(a["sma200"][i]) and a["rsi2"][i] < 10 and a["close"][i] <= 0.9 * a["sma200"][i],
                lambda a, i, j: a["close"][j] > a["sma5"][j])


def down4_rule():
    return Rule("E2 DOWN4-B200", "WATCH", ["SP500", "NQ100", "NVDA", "GOOGL"],
                lambda a, i: np.isfinite(a["sma200"][i]) and a["down"][i] >= 4 and a["close"][i] < a["sma200"][i],
                lambda a, i, j: a["close"][j] > a["sma5"][j])


# ------------------------------------------------------------------ simulation
def prep(S):
    A = {}
    for k, s in S.items():
        A[k] = {c: s[c].to_numpy(dtype=float) for c in ("open", "high", "low", "close", "sma200", "sma100", "sma50",
                                                         "sma5", "rsi2", "down")}
        A[k]["dates"] = s.index
        A[k]["pos"] = {d: i for i, d in enumerate(s.index)}
    return A


def simulate(A, rules, slots=2, markets=None, start=START, end=LAST):
    markets = markets or KEYS
    dates = sorted({d for k in markets for d in A[k]["dates"] if start <= d <= end})
    order = []                                   # (family prio, rule idx, market order idx, market, rule)
    for ri, r in enumerate(rules):
        for mi, m in enumerate(r.markets):
            if m in markets:
                order.append((FAM_PRIO[r.fam], ri, mi, m, r))
    order.sort(key=lambda x: (x[0], x[1], x[2]))
    open_, trades = {}, []
    for d in dates:
        exited = set()
        for m in list(open_):
            p, a = open_[m], A[m]
            j = a["pos"].get(d)
            if j is None:
                continue
            r, i = p["rule"], p["i"]
            px = None
            if r.stop is not None:
                lvl = a["close"][i] * (1 - r.stop)
                if a["low"][j] <= lvl:
                    px = min(lvl, a["open"][j])
            if px is None and (r.exit(a, i, j) or (r.max_days and j - i >= r.max_days)):
                px = a["close"][j]
            if px is not None:
                trades.append(rec(p, a, j, px, False))
                del open_[m]
                exited.add(m)              # live: a market sold today is not bought again the same day
        for _, _, _, m, r in order:
            if m in open_ or m in exited or (slots and len(open_) >= slots):
                continue
            a = A[m]
            i = a["pos"].get(d)
            if i is None or i < 205:
                continue
            if r.entry(a, i):
                open_[m] = dict(rule=r, i=i, market=m)
    for m, p in open_.items():
        a = A[m]
        j = a["pos"].get(end, max(k for d, k in a["pos"].items() if d <= end))
        trades.append(rec(p, a, j, a["close"][j], True))
    t = pd.DataFrame(trades)
    if not t.empty:
        t = t.sort_values(["exit_date", "entry_date"]).reset_index(drop=True)
    return t


def rec(p, a, j, px, is_open):
    i, e = p["i"], a["close"][p["i"]]
    return dict(rule=p["rule"].name, fam=p["rule"].fam, market=p["market"], entry_date=a["dates"][i],
                exit_date=a["dates"][j], days=j - i, entry_px=e, exit_px=px, ret=px / e - 1,
                usd=NOTIONAL * (px / e - 1) - COST_USD, open=is_open)


def per(t, p):
    a, b = PERIODS[p]
    return t[(t.entry_date >= a) & (t.entry_date <= b)] if not t.empty else t


def stats(x):
    if x is None or x.empty:
        return dict(n=0, win=np.nan, net=0.0, avg=np.nan, worst=np.nan, dd=0.0, days=np.nan, open=0)
    eq = x.sort_values("exit_date").usd.cumsum()
    return dict(n=len(x), win=100 * (x.usd > 0).mean(), net=x.usd.sum(), avg=x.usd.mean(), worst=x.usd.min(),
                dd=min(0.0, (eq - eq.cummax()).min()), days=x.days.mean(), open=int(x.open.sum()))


def cell(st):
    if st["n"] == 0:
        return "0 tr"
    return (f"{st['n']} tr, {st['win']:.0f}% win, ${st['net']:+,.0f} (avg ${st['avg']:+,.0f}), worst ${st['worst']:+,.0f}, "
            f"DD ${st['dd']:+,.0f}, {st['days']:.1f} d" + (f", {st['open']} open" if st["open"] else ""))


def short(st):
    return "0" if st["n"] == 0 else f"{st['n']} / ${st['net']:+,.0f}"


# ------------------------------------------------------------------ extra checks
def worst3(t):
    return ", ".join(f"{r.market} {r.entry_date.date()} ${r.usd:+,.0f}" for r in t.nsmallest(3, "usd").itertuples())


def extras(A, L_RSI, L_TR, fams, live_pf):
    md = []
    pick = {v.name: v for vs in fams.values() for v in vs}
    focus = [L_RSI, pick["A1 no filter"], pick["C rsi70"], pick["E1 DEEP"], pick["E2 DOWN4-B200"]]
    md.append("\n### Tail risk: worst trades and the period the main test leaves out\n")
    md.append("The main window starts 2020-10-07 (first day ES/NQ have a 200-day SMA), so it leaves out the "
              "Feb-Apr 2020 crash. NVDA, GOOGL and CL have data from 2019-01, so they can be tested from 2019-10-15 "
              "(their 200-day SMA) through 2020-10-06. Standalone, one per market, no slot cap.\n")
    md.append("| Rule | 3 worst trades, main window (standalone) | 2019-10-15..2020-10-06, NVDA/GOOGL/CL only | "
              "3 worst trades in that early window |\n|---|---|---|---|")
    for v in focus:
        main_ = simulate(A, [v], slots=None)
        early = simulate(A, [v], slots=None, markets=["NVDA", "GOOGL", "CL"], start=pd.Timestamp("2019-10-15"),
                         end=pd.Timestamp("2020-10-06"))
        md.append(f"| {v.name} | {worst3(main_)} | {cell(stats(early))} | {worst3(early) if len(early) else '-'} |")
    md.append("\n### What dropping the filter adds: A1 trades entered at or below the 200-day SMA (standalone)\n")
    a1 = simulate(A, [pick["A1 no filter"]], slots=None)
    # classify each A1 trade by where the close was vs the 200-day SMA at entry
    below = []
    for r in a1.itertuples():
        a = A[r.market]
        i = a["pos"][r.entry_date]
        below.append(a["close"][i] <= a["sma200"][i])
    a1 = a1.assign(below=below)
    md.append("| Market | below-SMA trades ALL | IS | OOS | worst |\n|---|---|---|---|---|")
    for m in RSI2_ORDER + ["ALL"]:
        x = a1[a1.below & ((a1.market == m) if m != "ALL" else True)]
        md.append(f"| {m} | {cell(stats(per(x, 'ALL')))} | {short(stats(per(x, 'IS')))} | {short(stats(per(x, 'OOS')))} | "
                  f"{x.usd.min() if len(x) else 0:+,.0f} |")
    md.append("\n### Portfolio net by entry year: live vs the variants that passed\n")
    yrs = list(range(2020, 2027))
    md.append("| Portfolio | " + " | ".join(str(y) for y in yrs) + " |\n|---|" + "---|" * len(yrs))
    rows = [("LIVE", live_pf)]
    for v in focus[1:]:
        rules = [v, L_TR] if v.fam == "RSI2" else [L_RSI, L_TR, v]
        rows.append((v.name, simulate(A, rules)))
    for nm, t in rows:
        g = t.groupby(t.entry_date.dt.year).usd.sum()
        md.append(f"| {nm} | " + " | ".join(f"{g.get(y, 0):+,.0f}" for y in yrs) + " |")
    md.append("\n### Share of standalone net from NVDA (ALL)\n")
    for v in focus:
        t = simulate(A, [v], slots=None)
        nv = t[t.market == "NVDA"].usd.sum()
        md.append(f"- {v.name}: NVDA ${nv:+,.0f} of ${t.usd.sum():+,.0f} ({100 * nv / t.usd.sum():.0f}%)")
    return md


# ------------------------------------------------------------------ main
def main():
    os.makedirs(OUT, exist_ok=True)
    S, checks = long_series()
    A = prep(S)
    L_RSI, L_TR = rsi2_rule("A0 live RSI2"), tr_rule("D0 live TR")
    fams = {}
    fams["A"] = [rsi2_rule("A1 no filter", "none"), rsi2_rule("A2 >0.95xSMA200", "k95"),
                 rsi2_rule("A3 >0.90xSMA200", "k90"), rsi2_rule("A4 >SMA100", "sma100"),
                 rsi2_rule("A5 >SMA50", "sma50")]
    fams["B"] = [rsi2_rule(f"B{t} RSI<{t}", thr=t) for t in (5, 15, 20)]
    fams["C"] = []
    for ex in ("sma5", "prevhigh", "rsi70"):
        for md in (None, 5, 10):
            for st in (None, 0.08):
                if ex == "sma5" and md is None and st is None:
                    continue
                nm = f"C {ex}" + (f" max{md}d" if md else "") + (" stop8%" if st else "")
                fams["C"].append(rsi2_rule(nm, exit_=ex, max_days=md, stop=st))
    fams["D"] = [tr_rule("D1 TR confirm 2 closes", "confirm2"), tr_rule("D2 TR buffer 1.01x", "buf101")]
    fams["E"] = [deep_rule(), down4_rule()]

    def portfolio_rules(v):
        if v.fam == "RSI2":
            return [v, L_TR]
        if v.fam == "TR":
            return [L_RSI, v]
        return [L_RSI, L_TR, v]

    md, all_trades = [], []
    md.append("### Data check: Databento vs saved Liquid closes where both exist (daily returns)\n")
    md.append("| Market | days | return correlation | mean abs daily diff | cum. return Databento / Liquid |"
              "\n|---|---|---|---|---|")
    for k, c in checks.items():
        md.append(f"| {k} | {c['days']} ({c['first']} to {c['last']}) | {c['corr']:.3f} | {c['mean_abs_diff_bp']:.0f} bp | "
                  f"{100 * c['cum_db']:+.1f}% / {100 * c['cum_lq']:+.1f}% |")

    live_pf = simulate(A, [L_RSI, L_TR])
    live_pf_nonvda = simulate(A, [L_RSI, L_TR], markets=[k for k in KEYS if k != "NVDA"])
    live_parts = {"A0 live RSI2": simulate(A, [L_RSI], slots=None), "D0 live TR": simulate(A, [L_TR], slots=None)}
    all_trades.append(live_pf.assign(variant="LIVE portfolio"))
    LS = {p: stats(per(live_pf, p)) for p in PERIODS}
    md.append("\n### Live rules on the long data (2 slots, one per market)\n")
    md.append("| Period | Live portfolio (RSI2 + TR) |\n|---|---|")
    for p in PERIODS:
        md.append(f"| {p} | {cell(LS[p])} |")
    lp = per(live_pf, "POST")
    md.append("\nLive portfolio trades entered since go-live on this data: " + (", ".join(
        f"{r.market} {r.rule.split()[-1]} {r.entry_date.date()} -> {r.exit_date.date()} ${r.usd:+,.2f}"
        + (" (open)" if r.open else "") for r in lp.itertuples()) or "none") + ".")

    summary = []
    for fam, vs in fams.items():
        base_alone = live_parts["A0 live RSI2"] if fam in "ABC" else (live_parts["D0 live TR"] if fam == "D" else None)
        md.append(f"\n### Family {fam}\n")
        md.append("Standalone = the rule alone, no slot cap (one per market). Portfolio = 2 slots with the other "
                  "live rule(s). Δ = portfolio net minus live portfolio net.\n")
        md.append("| Variant | Standalone ALL | Standalone IS / OOS (trades / net) | Portfolio ALL | Portfolio IS / OOS / POST "
                  "(trades / net) | Δ IS | Δ OOS | Δ ALL ex-NVDA | Δ ALL minus its 3 best trades | Worst / DD vs live | "
                  "Net by market (standalone ALL) | Robust? |")
        md.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
        rows = ([("live", L_RSI if fam in "ABC" else L_TR)] if fam in "ABCD" else []) + [("var", v) for v in vs]
        for kind, v in rows:
            alone = simulate(A, [v], slots=None) if kind == "var" else base_alone
            pf = simulate(A, portfolio_rules(v)) if kind == "var" else live_pf
            pf_nn = (simulate(A, portfolio_rules(v), markets=[k for k in KEYS if k != "NVDA"]) if kind == "var"
                     else live_pf_nonvda)
            all_trades.append(pf.assign(variant=v.name + " portfolio"))
            all_trades.append(alone.assign(variant=v.name + " standalone"))
            sA = {p: stats(per(alone, p)) for p in PERIODS}
            sP = {p: stats(per(pf, p)) for p in PERIODS}
            d_is, d_oos = sP["IS"]["net"] - LS["IS"]["net"], sP["OOS"]["net"] - LS["OOS"]["net"]
            d_nn = stats(per(pf_nn, "ALL"))["net"] - stats(per(live_pf_nonvda, "ALL"))["net"]
            top3 = lambda x: x.usd.nlargest(3).sum() if len(x) else 0.0  # noqa: E731
            d_ex3 = (sP["ALL"]["net"] - top3(per(pf, "ALL"))) - (LS["ALL"]["net"] - top3(per(live_pf, "ALL")))
            w_ok = sP["ALL"]["worst"] >= 1.5 * LS["ALL"]["worst"] and sP["ALL"]["dd"] >= 1.5 * LS["ALL"]["dd"]
            bym = alone.groupby("market").usd.sum() if not alone.empty else pd.Series(dtype=float)
            robust = (kind == "var" and d_is > 0 and d_oos > 0 and d_nn > 0 and d_ex3 > 0 and w_ok)
            name = (v.name + " (LIVE)") if kind == "live" else v.name
            md.append(
                f"| {name} | {cell(sA['ALL'])} | {short(sA['IS'])} / {short(sA['OOS'])} | {cell(sP['ALL'])} | "
                f"{short(sP['IS'])} / {short(sP['OOS'])} / {short(sP['POST'])} | "
                + (f"{d_is:+,.0f} | {d_oos:+,.0f} | {d_nn:+,.0f} | {d_ex3:+,.0f} | "
                   f"${sP['ALL']['worst']:+,.0f} / ${sP['ALL']['dd']:+,.0f} | " if kind == "var" else
                   f"- | - | - | - | ${sP['ALL']['worst']:+,.0f} / ${sP['ALL']['dd']:+,.0f} | ")
                + ", ".join(f"{m} {bym.get(m, 0):+,.0f}" for m in v.markets)
                + f" | {'YES' if robust else ('-' if kind == 'live' else 'no')} |")
            summary.append(dict(variant=name, fam=fam, d_is=d_is if kind == "var" else 0, d_oos=d_oos if kind == "var" else 0,
                                d_nn=d_nn if kind == "var" else 0, d_ex3=d_ex3 if kind == "var" else 0, robust=robust,
                                pf_all=sP["ALL"]["net"], pf_post=sP["POST"]["net"], pf_post_n=sP["POST"]["n"],
                                alone_all=sA["ALL"]["net"], alone_n=sA["ALL"]["n"], alone_worst=sA["ALL"]["worst"],
                                alone_dd=sA["ALL"]["dd"], pf_worst=sP["ALL"]["worst"], pf_dd=sP["ALL"]["dd"],
                                alone_post=sA["POST"]["net"], alone_post_n=sA["POST"]["n"], pf_n=sP["ALL"]["n"],
                                pf_win=sP["ALL"]["win"], pf_avg=sP["ALL"]["avg"], pf_days=sP["ALL"]["days"],
                                alone_win=sA["ALL"]["win"], alone_avg=sA["ALL"]["avg"], alone_days=sA["ALL"]["days"],
                                pf_is=sP["IS"]["net"], pf_oos=sP["OOS"]["net"]))
        if fam in "ABE":
            md.append("\nPost-go-live trades (standalone) for this family: " + "; ".join(
                f"{v.name}: " + (", ".join(f"{r.market} {r.entry_date.date()}->{r.exit_date.date()} ${r.usd:+,.0f}"
                                           + ("*" if r.open else "") for r in per(simulate(A, [v], slots=None), "POST").itertuples())
                                 or "none") for v in vs) + " (* = open, marked at 12-11).")
    md.append("\n### Compact comparison (portfolio = 2 slots, one per market; Δ vs live portfolio)\n")
    md.append("| Variant | Trades | Win | Net ALL | Avg | Worst | Max DD | Avg days | Net IS / OOS | Δ IS | Δ OOS | "
              "POST trades / net | Standalone: trades, net, worst, DD | Passes screen |")
    md.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    seen = set()
    for r in summary:
        if r["variant"] in seen:
            continue
        seen.add(r["variant"])
        live = "LIVE" in r["variant"]
        md.append(f"| {r['variant']} | {r['pf_n']} | {r['pf_win']:.0f}% | ${r['pf_all']:+,.0f} | ${r['pf_avg']:+,.0f} | "
                  f"${r['pf_worst']:+,.0f} | ${r['pf_dd']:+,.0f} | {r['pf_days']:.1f} | ${r['pf_is']:+,.0f} / "
                  f"${r['pf_oos']:+,.0f} | " + ("- | - | " if live else f"{r['d_is']:+,.0f} | {r['d_oos']:+,.0f} | ")
                  + f"{r['pf_post_n']} / ${r['pf_post']:+,.0f} | {r['alone_n']}, ${r['alone_all']:+,.0f}, "
                  f"${r['alone_worst']:+,.0f}, ${r['alone_dd']:+,.0f} | {'-' if live else ('YES' if r['robust'] else 'no')} |")
    md += extras(A, L_RSI, L_TR, fams, live_pf)
    md.append(f"\nVariants tested: {sum(len(v) for v in fams.values())} (A {len(fams['A'])}, B {len(fams['B'])}, "
              f"C {len(fams['C'])}, D {len(fams['D'])}, E {len(fams['E'])}).")
    pd.DataFrame(summary).to_csv(os.path.join(OUT, "variant_summary.csv"), index=False)
    keep = ("LIVE", "A0 ", "D0 ", "A1 no filter", "C rsi70 ", "E1 ", "E2 ")   # live + the variants discussed
    tr = pd.concat(all_trades)
    tr = tr[tr.variant.str.startswith(keep) | (tr.variant == "C rsi70 portfolio") | (tr.variant == "C rsi70 standalone")]
    tr = tr[~tr.variant.str.contains("max|stop")]
    tr = tr[~tr.variant.isin(["A0 live RSI2 portfolio", "D0 live TR portfolio"])].drop_duplicates()   # = LIVE portfolio
    tr.to_csv(os.path.join(OUT, "variant_trades.csv"), index=False, float_format="%.4f")
    md.append("\nVariants passing every robustness test: " +
              (", ".join(s["variant"] for s in summary if s["robust"]) or "none") + ".")
    text = "\n".join(md)
    open(os.path.join(OUT, "variants.md"), "w").write(text + "\n")
    print(text)


if __name__ == "__main__":
    main()

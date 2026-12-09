"""Exit-rule study: the replay's entries (same names, same breakouts, same $ risk) managed with other exits.

Research only: nothing here changes the bot. Entries come from tjlbt.replay (the bot's current entry rules). Each
trade is then re-run on 1-minute bars of its day (Alpaca SIP, free plan, fetched for the trade days only) under a
grid of exit variants: stop placement, profit targets, breakeven, trails, time exits, and entry-window filters.

Conventions (conservative where the data can't tell):
- Entry: the first 1m bar inside the 5m breakout bar whose high clears the level; price max(level, that bar's
  open). If that same minute closes at or below the stop, the trade is stopped there. Management starts the next
  minute.
- Inside a minute the stop is checked before targets; a gap through the stop fills at the minute's open.
- Rules that read 5m closes (21 EMA exit, swing-low trail) are checked when a 5m bar completes (its last minute).
  The 21 EMA runs over the day's 5m bars including premarket, as tjl.shadow does.
- Sizing: the replay trade's planned $ risk; shares = floor(min(risk / stop %, $25k) / entry). A tighter stop buys
  more shares up to the $25k notional cap. Cost 0.15% of notional round trip. R = net $ / planned risk.
- Flat at the 15:50 open at the latest (overnight carries are not simulated, same as the replay).
"""
import datetime as dt
import math
import os
import random
import statistics

from tjl import config as C
from tjl.indicators import ema_series
from tjl.webull import minutes_et
from tjlbot import settings as S

from . import data

SPLIT = "2025-07-01"          # in-sample before, out-of-sample from this date
FLAT = 15 * 60 + 50


# ---------- 1-minute bars for the trade days ----------
def path_1m(root, sym, day):
    return os.path.join(root, "1m", sym, f"{day}.csv.gz")


def fetch_1m(api, root, trades, log=print):
    """1m SIP bars (RTH) for each (ticker, date) the replay traded; one request per date, skips files on disk."""
    need = {}
    for t in trades:
        if not os.path.exists(path_1m(root, t["ticker"], t["date"])):
            need.setdefault(t["date"], set()).add(t["ticker"])
    for i, (day, syms) in enumerate(sorted(need.items())):
        raw = api.bars(sorted(syms), "1Min", f"{day}T13:00:00Z", f"{day}T21:00:00Z", "sip", "split")
        for s in syms:
            p = path_1m(root, s, day)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            data.save_file(p, raw.get(s) or [])
        if i % 25 == 0:
            log(f"1m bars: {i + 1}/{len(need)} days")


def load_1m(root, sym, day):
    return [b for b in data.load_file(path_1m(root, sym, day), "1Min") if b["session"] == "RTH"]


# ---------- variants ----------
def make_variants():
    stops = [("orig", None)] + [("pct", x) for x in (0.0075, 0.01, 0.015, 0.02, 0.03)] + \
            [("atr", k) for k in (1.0, 1.5, 2.0, 3.0)]
    exits = [("current", {})]
    exits += [(f"all at +{t}R", {"targets": [(1.0, t)]}) for t in (0.5, 0.75, 1.0, 1.5, 2.0, 3.0)]
    exits += [("half +1R, BE, 21 EMA runner", {"targets": [(0.5, 1.0)], "be_at": 1.0, "trail": "ema"}),
              ("half +1R, BE, swing-low runner", {"targets": [(0.5, 1.0)], "be_at": 1.0, "trail": "swing"}),
              ("BE at +0.5R, then 21 EMA exit", {"be_at": 0.5, "trail": "ema", "trail_after": 0.5}),
              ("BE at +1R, then 21 EMA exit", {"be_at": 1.0, "trail": "ema", "trail_after": 1.0}),
              ("trail 2 ATR from high", {"chand": 2.0}),
              ("trail 3 ATR from high", {"chand": 3.0}),
              ("trail 4 ATR from high", {"chand": 4.0})]
    times = [FLAT, 14 * 60, 12 * 60 + 30, 11 * 60 + 30]
    out = []
    for sk, sv in stops:
        for en, ev in exits:
            for tm in times:
                out.append({"stop": (sk, sv), "exit": en, "p": ev, "time": tm,
                            "name": f"{stop_label((sk, sv))} | {en} | out by {tm // 60}:{tm % 60:02d}"})
    return out


def stop_label(s):
    k, v = s
    return "current stop" if k == "orig" else (f"stop {v * 100:g}%" if k == "pct" else f"stop {v:g} ATR")


WINDOWS = {"all": (0, 24 * 60), "10:00-11:00": (0, 11 * 60), "10:00-12:00": (0, 12 * 60),
           "11:00 on": (11 * 60, 24 * 60)}


# ---------- one trade ----------
def prep(tr, m1, b5_day, hist5):
    """Entry minute and price on 1m bars, 5m ATR(14) before entry, 21 EMA on the day's 5m bars."""
    m0 = tr["entry_min"]
    inside = [b for b in m1 if m0 <= minutes_et(b["t"]) < m0 + 5]
    hit = next((i for i, b in enumerate(inside) if b["high"] > tr["level"]), None)
    if hit is None:
        return None
    eb = inside[hit]
    entry = max(tr["level"], eb["open"])
    em = minutes_et(eb["t"])
    rth_prev = [b for b in hist5 if b["session"] == "RTH"] + \
               [b for b in b5_day if b["session"] == "RTH" and minutes_et(b["t"]) < m0]
    rth_prev = rth_prev[-15:]
    trs = [max(b["high"], p["close"]) - min(b["low"], p["close"]) for p, b in zip(rth_prev, rth_prev[1:])]
    atr = sum(trs) / len(trs) if trs else None
    e21 = ema_series([b["close"] for b in b5_day], 21)
    ema_at = {minutes_et(b["t"]): e for b, e in zip(b5_day, e21)}
    close5 = {minutes_et(b["t"]): b for b in b5_day}
    return {"entry": entry, "entry_bar": eb, "em": em, "atr": atr, "ema_at": ema_at, "b5": close5,
            "after": [b for b in m1 if minutes_et(b["t"]) > em]}


def legs_for(v, version):
    if v["exit"] == "current":
        if version == "A":
            return {"targets": [(1 / 3, 1.0), (1 / 3, 2.0)], "trail": "ema", "trail_when_targets_done": True}
        return {"targets": [(1 / 3, 0.75)], "be_at": 1.0, "trail": "swing"}
    return v["p"]


def simulate(tr, pp, v):
    """Fractions sold and prices for one trade under variant v. Returns (exits, stop0) or None (no valid stop)."""
    entry = pp["entry"]
    sk, sv = v["stop"]
    stop = tr["stops_all"][tr["version"]]
    if sk == "pct":
        stop = max(stop, entry * (1 - sv))
    elif sk == "atr":
        if not pp["atr"]:
            return None
        stop = max(stop, entry - sv * pp["atr"])
    if stop >= entry:
        return None
    stop0 = stop
    one_r = entry - stop
    p = legs_for(v, tr["version"])
    targets = sorted(p.get("targets", []), key=lambda x: x[1])
    filled = [False] * len(targets)
    runner = 1.0 - sum(f for f, _ in targets)
    left = 1.0
    out = []
    eb = pp["entry_bar"]
    if eb["close"] <= stop:
        return [(1.0, stop)], stop0
    hh = entry
    be_done = False
    trail_on = False
    swing = []          # 5m bars after entry, for swing lows
    tm_exit = min(v["time"], FLAT)
    for b in pp["after"]:
        m = minutes_et(b["t"])
        if m >= tm_exit:
            out.append((left, b["open"]))
            left = 0
            break
        if b["low"] <= stop:
            out.append((left, min(stop, b["open"])))
            left = 0
            break
        for i, (f, rm) in enumerate(targets):
            if not filled[i] and b["high"] >= entry + rm * one_r:
                filled[i] = True
                out.append((f, max(entry + rm * one_r, b["open"])))
                left -= f
        if left <= 1e-9:
            left = 0
            break
        hh = max(hh, b["high"])
        if p.get("be_at") is not None and not be_done and hh >= entry + p["be_at"] * one_r:
            be_done = True
            stop = max(stop, entry)
        if p.get("chand") and pp["atr"]:
            stop = max(stop, hh - p["chand"] * pp["atr"])
        if (m + 1) % 5 == 0:                       # a 5m bar completed
            m5 = m - 4
            bar5 = pp["b5"].get(m5)
            if bar5 is not None:
                swing.append(bar5)
            tr_kind = p.get("trail")
            if tr_kind == "ema":
                if p.get("trail_when_targets_done"):
                    trail_on = all(filled)
                elif "trail_after" in p:
                    trail_on = trail_on or hh >= entry + p["trail_after"] * one_r
                else:
                    trail_on = all(filled) if targets else True
                e = pp["ema_at"].get(m5)
                if trail_on and bar5 is not None and e and bar5["close"] < e:
                    out.append((left, b["close"]))
                    left = 0
                    break
            elif tr_kind == "swing" and be_done and len(swing) >= 5:
                j = len(swing) - 3
                lo = swing[j]["low"]
                if all(lo < swing[j - q]["low"] for q in (1, 2)) and all(lo <= swing[j + q]["low"] for q in (1, 2)):
                    stop = max(stop, lo)
    if left > 0:
        last = pp["after"][-1] if pp["after"] else eb
        out.append((left, last["close"]))
    _ = runner
    return out, stop0


def pnl(tr, pp, res):
    exits, stop0 = res
    entry = pp["entry"]
    risk = tr["risk_planned"]
    qty = math.floor(min(risk / ((entry - stop0) / entry), S.NOTIONAL_CAP) / entry)
    if qty <= 0:
        return 0.0, 0.0
    gross = sum(f * qty * (px - entry) for f, px in exits)
    net = gross - C.FEE_ROUND_TRIP_EST * entry * qty
    return net, net / risk


# ---------- whole study ----------
def stats(rows):
    """rows: [(date, $, R)] in date order."""
    if not rows:
        return {"n": 0}
    rs = [r for _, _, r in rows]
    ds = [d for _, d, _ in rows]
    wins = [d for d in ds if d > 0]
    loss = [d for d in ds if d <= 0]
    eq = pk = dd = 0.0
    for d in ds:
        eq += d
        pk = max(pk, eq)
        dd = max(dd, pk - eq)
    sd = statistics.pstdev(rs) if len(rs) > 1 else 0.0
    return {"n": len(rs), "win": len(wins) / len(rs), "exp": statistics.mean(rs), "total": sum(ds),
            "pf": (sum(wins) / -sum(loss)) if loss and sum(loss) < 0 else None, "dd": dd,
            "t": statistics.mean(rs) / (sd / math.sqrt(len(rs))) if sd > 0 else 0.0}


def boot_ci(rs, n=2000, seed=7):
    if len(rs) < 5:
        return None
    rnd = random.Random(seed)
    means = sorted(statistics.mean(rnd.choices(rs, k=len(rs))) for _ in range(n))
    return means[int(0.025 * n)], means[int(0.975 * n)]


def run(trades, root, intra, log=print):
    """trades: replay trades (with level, entry_min, stops_all). intra: {sym: replay.Day}. Returns the study."""
    preps, missing = [], []
    for tr in trades:
        m1 = load_1m(root, tr["ticker"], tr["date"])
        day = dt.date.fromisoformat(tr["date"])
        b5 = [b for b in intra[tr["ticker"]].on(day)]
        pp = prep(tr, m1, b5, intra[tr["ticker"]].window(day, 1)) if m1 else None
        (preps.append((tr, pp)) if pp else missing.append(tr["id"]))
    variants = make_variants()
    results = []
    for v in variants:
        per = []
        for tr, pp in preps:
            res = simulate(tr, pp, v)
            if res is None:
                continue
            d, r = pnl(tr, pp, res)
            per.append((tr["date"], d, r, pp["em"]))
        results.append((v, per))
    log(f"exit study: {len(preps)} trades with 1m bars, {len(missing)} without, {len(variants)} variants")
    return {"preps": preps, "missing": missing, "results": results}


def _slice(per, window, part):
    lo, hi = WINDOWS[window]
    rows = [(d, x, r) for d, x, r, em in per if lo <= em < hi]
    if part == "is":
        rows = [x for x in rows if x[0] < SPLIT]
    elif part == "oos":
        rows = [x for x in rows if x[0] >= SPLIT]
    return rows


def _fmt(s):
    if not s["n"]:
        return "0 | | | | "
    pf = "-" if s["pf"] is None else f"{s['pf']:.2f}"
    return f"{s['n']} | {s['win'] * 100:.0f}% | {s['exp']:+.3f}R | {pf} | ${s['total']:+,.0f}"


def report(study, baseline5m=None):
    res = study["results"]
    rows = []      # (variant, window, is, oos, all)
    for v, per in res:
        for w in WINDOWS:
            rows.append((v, w, stats(_slice(per, w, "is")), stats(_slice(per, w, "oos")),
                         stats(_slice(per, w, "all"))))
    base = next(r for r in rows if r[0]["stop"][0] == "orig" and r[0]["exit"] == "current" and r[0]["time"] == FLAT
                and r[1] == "all")
    n_is, n_oos = base[2]["n"], base[3]["n"]
    hdr = ["| Variant | Entries | In-sample: n, win, exp, PF, $ | | | | | Out-of-sample: n, win, exp, PF, $ | | | | |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    hdr = ["| Variant | Entries | IS n | IS win | IS exp | IS PF | IS $ | OOS n | OOS win | OOS exp | OOS PF | OOS $ |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|"]

    def line(r):
        return f"| {r[0]['name']} | {r[1]} | {_fmt(r[2])} | {_fmt(r[3])} |"

    out = ["# Exit-rule study on the replay's entries", "",
           f"In-sample: entries before {SPLIT} ({n_is} trades). Out-of-sample: {SPLIT} on ({n_oos} trades). "
           f"{len(res)} exit variants x {len(WINDOWS)} entry windows = {len(rows)} combinations tested. "
           f"Trades without 1m bars: {len(study['missing'])}.", ""]
    if baseline5m:
        out += [f"Replay on 5m bars (current rules, for reference): {baseline5m}", ""]
    out += ["## Current rules on 1m bars (the baseline every variant is compared with)", "", *hdr, line(base), ""]

    # chosen on in-sample only
    elig = [r for r in rows if r[2]["n"] >= 30 and r[3]["n"] >= 30]
    top = sorted(elig, key=lambda r: r[2]["exp"], reverse=True)[:20]
    out += ["## The 20 best in-sample, and what they did out-of-sample", "",
            "Picked only on in-sample expectancy (at least 30 trades in each half). If the edge is real, the "
            "out-of-sample column holds up; if it is curve-fit, it falls back toward the baseline or below.", "",
            *hdr, *[line(r) for r in top], ""]
    best = top[0] if top else None
    if best:
        per = next(p for v, p in res if v is best[0])
        oos_r = [r for _, _, r in _slice(per, best[1], "oos")]
        ci = boot_ci(oos_r)
        out += [f"Best in-sample pick: **{best[0]['name']}**, entries {best[1]}. Out-of-sample "
                f"{best[3]['exp']:+.3f}R a trade over {best[3]['n']} trades (t = {best[3]['t']:.2f}"
                + (f", bootstrap 95% range {ci[0]:+.3f}R to {ci[1]:+.3f}R" if ci else "") + ").", ""]
        oos_rank = sorted(elig, key=lambda r: r[3]["exp"], reverse=True)
        pos = next(i for i, r in enumerate(oos_rank) if r is best)
        out += [f"Its out-of-sample rank among the {len(elig)} combinations: {pos + 1}.", ""]

    both = [r for r in elig if r[2]["exp"] > 0 and r[3]["exp"] > 0 and (r[2]["pf"] or 0) > 1.1 and (r[3]["pf"] or 0) > 1.1]
    both.sort(key=lambda r: min(r[2]["exp"], r[3]["exp"]), reverse=True)
    out += [f"## Positive in both halves (PF > 1.1 in each): {len(both)} of {len(elig)}", "",
            "Sorted by the weaker half. Many close cousins of one idea in this list are one finding, not many.", "",
            *hdr, *[line(r) for r in both[:25]], ""]

    def one_factor(title, pred):
        sel = [r for r in rows if pred(r)]
        return [f"## {title}", "", *hdr, *[line(r) for r in sel], ""]

    out += one_factor("One change at a time: exit style (current stop, out by 15:50, all entries)",
                      lambda r: r[0]["stop"][0] == "orig" and r[0]["time"] == FLAT and r[1] == "all")
    out += one_factor("One change at a time: stop (current exits, out by 15:50, all entries)",
                      lambda r: r[0]["exit"] == "current" and r[0]["time"] == FLAT and r[1] == "all")
    out += one_factor("One change at a time: time exit (current stop and exits, all entries)",
                      lambda r: r[0]["stop"][0] == "orig" and r[0]["exit"] == "current" and r[1] == "all")
    out += one_factor("One change at a time: entry window (current stop and exits, out by 15:50)",
                      lambda r: r[0]["stop"][0] == "orig" and r[0]["exit"] == "current" and r[0]["time"] == FLAT)

    # excursions on 1m bars from the real entry, current stop
    mfe = []
    for tr, pp in study["preps"]:
        one_r = pp["entry"] - tr["stops_all"][tr["version"]]
        hi = max([b["high"] for b in pp["after"] if minutes_et(b["t"]) < FLAT] or [pp["entry"]])
        mfe.append((hi - pp["entry"]) / one_r if one_r > 0 else 0)
    mfe.sort()
    if mfe:
        q = lambda f: mfe[min(len(mfe) - 1, int(f * len(mfe)))]   # noqa: E731
        out += ["## How far trades ran (best price before 15:50, in R of the current stop)", "",
                f"Median {q(0.5):+.2f}R, 75th percentile {q(0.75):+.2f}R, 90th {q(0.9):+.2f}R. "
                f"Reached +1R: {sum(1 for x in mfe if x >= 1) / len(mfe) * 100:.0f}%; +2R: "
                f"{sum(1 for x in mfe if x >= 2) / len(mfe) * 100:.0f}%.", ""]
    out += ["## How to read this", "",
            f"- {len(rows)} combinations on ~{n_is + n_oos} trades: the best of that many will look good in-sample "
            "by luck alone. Only the out-of-sample column is evidence, and even it is a small sample.",
            "- The 75 names were picked in November 2026, many after big runs: every year here is flattered by "
            "hindsight, the earlier years most.",
            "- Entries are the replay's (the bot's rules); the $500 day budget and lane sizing stay as the replay "
            "set them, not recomputed for each variant.",
            "- 1m bars still hide the order of high and low inside a minute; the stop is assumed first.",
            "- Overnight carries are not simulated (marked at 15:50)."]
    csv = ["variant,window,is_n,is_exp,is_pf,is_total,oos_n,oos_exp,oos_pf,oos_total"]
    for r in rows:
        f = lambda s, k: "" if not s["n"] or s.get(k) is None else f"{s[k]:.4f}"   # noqa: E731
        csv.append(f"\"{r[0]['name']}\",{r[1]},{r[2]['n']},{f(r[2], 'exp')},{f(r[2], 'pf')},{f(r[2], 'total')},"
                   f"{r[3]['n']},{f(r[3], 'exp')},{f(r[3], 'pf')},{f(r[3], 'total')}")
    return "\n".join(out), "\n".join(csv) + "\n"

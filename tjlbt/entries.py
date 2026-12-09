"""Entry-signal study on a broad, point-in-time stock list (tjlbt/broad.py). Research only: nothing here changes the bot.

Question: is there an intraday long entry on gapping stocks that makes money after costs, chosen on data before
July 2025 and still positive after it? The replay (PR 16) and the exit study (PR 17) showed the bot's current entry
has no follow-through on its 75 names, so this tests other entries on a wider list.

Setup, per trading day (2024-02 to 2026-12):
- Candidates: broad.candidates (top 1000 liquid US stocks that morning, price >= $10, gap >= 3% up or down at the open).
- Each entry family below gives at most one trade per stock per day, on 5-minute SIP bars, long only:
    orb5/orb15/orb30   first break above the opening range high (first 5/15/30 min) before 15:00; stop = range low
    pmh10              the bot's Version A idea: first break above max(premarket high, high of day) from 10:00;
                       stop = min(premarket high x 0.99, low of day)
    pmh935             the same from 9:35
    hod13              first new high of day after 13:00; stop = low of the last 30 minutes
    vwap_reclaim       a 5m close back above VWAP after a close below it (from 9:45); buy the next open; stop = LOD
    vwap_pullback      first 30 min all close above VWAP, later a bar dips to VWAP and closes above; next open;
                       stop just under that bar's low / VWAP
    first_bar          first 5m bar green and closing in its top 30%; buy 9:35 open; stop = that bar's low
    gap_fill           gap-downs: first trade back above the prior close; stop = LOD
    random             CHANCE YARDSTICK: buy a random bar's open 9:35-14:30; stop = LOD so far
- Filters crossed with every family: gap direction, gap size (3-6%, 6-10%, 10%+), stock above its 50-day average,
  SPY above its 200-day, stock stronger than SPY since the open at entry, premarket volume >= 5% of its 20-day
  average daily volume ("in play"), top-300 liquidity, entry before 11:00. Each filter is "any" or "required".
- Exits (kept few on purpose, the exit study found no edge there): stop or flat at the 15:50 open ("close"), or a
  1R / 2R profit target first.
- Fills: a break fills at max(level, bar open); if that bar closes at or below the stop it counts as stopped. A
  next-open entry fills at that open. Inside a bar the stop is checked before the target; a gap through the stop
  fills at the open. Stops are at least 0.25% below entry.
- Sizing as the bot: $250 risk, $25k notional cap, whole shares; cost 0.15% of notional round trip. R = net $ / $250.

Honesty: every variant is ranked on the in-sample half only (before 2025-07-01); the out-of-sample half is looked at
after. The random family runs through the same search, so its results show what chance alone produces.
"""
import csv
import datetime as dt
import io
import math
import random
import statistics
import zlib

from tjl import config as C

from . import broad

SPLIT = "2025-07-01"
RISK, CAP, COST, MIN_STOP = 250.0, 25000.0, 0.0015, 0.0025
FLAT, LAST_ENTRY, OPEN = 15 * 60 + 50, 15 * 60, 9 * 60 + 30
EXITS = ("close", "1R", "2R")
FAMILIES = ("orb5", "orb15", "orb30", "pmh10", "pmh935", "hod13", "vwap_reclaim", "vwap_pullback", "first_bar",
            "gap_fill", "random")
FILTERS = ("above50", "spy200", "rs", "pmv", "top300", "early")
FILTER_TEXT = {"above50": "above 50-day", "spy200": "SPY above 200-day", "rs": "stronger than SPY",
               "pmv": "premarket volume in play", "top300": "top-300 liquidity", "early": "entry before 11:00"}
GAPBINS = ("3-6%", "6-10%", "10%+")
MIN_IS = 200


# ---------- one trade ----------
def walk(rth, k, entry, stop, tgt, inside):
    """(exit price, reason, best high seen) managing from bar k (k+1 when the entry happened inside bar k)."""
    best = entry
    j = k
    if inside:
        if rth[k]["close"] <= stop:
            return stop, "stop", max(best, rth[k]["high"])
        best = max(best, rth[k]["close"])
        j = k + 1
    for b in rth[j:]:
        if b["m"] >= FLAT:
            return b["open"], "time", best
        if b["open"] <= stop:
            return b["open"], "stop", best
        if b["low"] <= stop:
            return stop, "stop", best
        if tgt is not None and b["high"] >= tgt:
            return max(b["open"], tgt), "target", max(best, tgt)
        best = max(best, b["high"])
    return rth[-1]["close"], "time", best


def outcome(rth, k, entry, stop, inside):
    """{exit: r} plus cost_r and mfe_r, or None when no whole share fits."""
    stop = min(stop, entry * (1 - MIN_STOP))
    risk = entry - stop
    qty = math.floor(min(RISK / risk, CAP / entry))
    if qty < 1:
        return None
    cost = COST * entry * qty
    out = {}
    for name, tgt in (("close", None), ("1R", entry + risk), ("2R", entry + 2 * risk)):
        px, _why, best = walk(rth, k, entry, stop, tgt, inside)
        out[name] = (qty * (px - entry) - cost) / RISK
        if name == "close":
            out["mfe"] = (best - entry) / risk
    out["cost_r"] = cost / RISK
    out["stop_pct"] = risk / entry
    return out


# ---------- signals ----------
def vwaps(rth):
    out, pv, vv = [], 0.0, 0.0
    for b in rth:
        pv += (b["high"] + b["low"] + b["close"]) / 3 * b["volume"]
        vv += b["volume"]
        out.append(pv / vv if vv else b["close"])
    return out


def _first_break(rth, k0, level_fn, stop_fn):
    for k in range(k0, len(rth)):
        if rth[k]["m"] > LAST_ENTRY:
            return None
        lv = level_fn(k)
        if rth[k]["high"] > lv:
            entry = max(lv, rth[k]["open"])
            return k, entry, stop_fn(k), True
    return None


def signals(rth, pre, prev_close, seed):
    """{family: (k, entry, stop, inside)} for one stock-day. rth: RTH 5m bars from 9:30 (bar["m"] = start minute)."""
    out = {}
    if len(rth) < 60 or rth[0]["m"] != OPEN:
        return out
    hi = [b["high"] for b in rth]
    lo = [b["low"] for b in rth]
    for n in (5, 15, 30):
        nb = n // 5
        orh, orl = max(hi[:nb]), min(lo[:nb])
        s = _first_break(rth, nb, lambda k, orh=orh: orh, lambda k, orl=orl: orl)
        if s:
            out[f"orb{n}"] = s
    if pre:
        pmh = max(b["high"] for b in pre)
        for fam, k0 in (("pmh10", 6), ("pmh935", 1)):
            s = _first_break(rth, k0, lambda k: max([pmh] + hi[:k]),
                             lambda k: min(pmh * 0.99, min(lo[:k] + [rth[k]["open"]])))
            if s:
                out[fam] = s
    k13 = next((k for k, b in enumerate(rth) if b["m"] >= 13 * 60), None)
    if k13:
        s = _first_break(rth, k13, lambda k: max(hi[:k]), lambda k: min(lo[k - 6:k]))
        if s:
            out["hod13"] = s
    vw = vwaps(rth)
    below = False
    for k in range(len(rth) - 1):
        if rth[k + 1]["m"] > LAST_ENTRY:
            break
        if rth[k]["close"] < vw[k]:
            below = True
        elif below and k >= 3 and rth[k]["close"] > vw[k]:
            out["vwap_reclaim"] = (k + 1, rth[k + 1]["open"], min(lo[:k + 2]), False)
            break
    if all(rth[k]["close"] > vw[k] for k in range(6)):
        for k in range(6, len(rth) - 1):
            if rth[k + 1]["m"] > LAST_ENTRY:
                break
            if rth[k]["low"] <= vw[k] * 1.002 and rth[k]["close"] > vw[k]:
                out["vwap_pullback"] = (k + 1, rth[k + 1]["open"], min(rth[k]["low"], vw[k]) * 0.998, False)
                break
    b0 = rth[0]
    if b0["close"] > b0["open"] and b0["high"] > b0["low"] and (b0["close"] - b0["low"]) / (b0["high"] - b0["low"]) >= 0.7:
        out["first_bar"] = (1, rth[1]["open"], b0["low"], False)
    if rth[0]["open"] < prev_close:
        s = _first_break(rth, 1, lambda k: prev_close, lambda k: min(lo[:k] + [rth[k]["open"]]))
        if s:
            out["gap_fill"] = s
    last = max(k for k, b in enumerate(rth) if b["m"] <= 14 * 60 + 30)
    k = random.Random(seed).randint(1, last)
    out["random"] = (k, rth[k]["open"], min(lo[:k]), False)
    return out


# ---------- the whole study ----------
def collect(root, cands, spy200, start, end, log=print):
    """Trade rows (dicts) for every family on every candidate stock-day."""
    trades = []
    days = sorted(d for d in cands if start <= d <= end)
    for i, day in enumerate(days):
        bars = broad.load_5m(root, day)
        spy = [b for b in bars.get("SPY", []) if OPEN <= b["m"] < 960]
        for sym, gap, rank, _usd, adv_sh, above50, _atr, pc in cands[day]:
            b5 = bars.get(sym) or []
            pre = [b for b in b5 if b["m"] < OPEN]
            rth = [b for b in b5 if OPEN <= b["m"] < 960]
            seed = zlib.crc32(f"{sym}{day}".encode())
            sig = signals(rth, pre, pc, seed)
            if not sig:
                continue
            pmv = sum(b["volume"] for b in pre) / adv_sh if adv_sh else 0.0
            for fam, (k, entry, stop, inside) in sig.items():
                if entry <= stop:
                    continue
                o = outcome(rth, k, entry, stop, inside)
                if o is None:
                    continue
                m = rth[k]["m"]
                spy_before = [b for b in spy if b["m"] < m]
                rs = None
                if spy and spy_before:
                    rs = (entry / rth[0]["open"] - 1) - (spy_before[-1]["close"] / spy[0]["open"] - 1) > 0
                ag = abs(gap)
                trades.append({
                    "family": fam, "date": day, "sym": sym, "half": "IS" if day < SPLIT else "OOS",
                    "dir": "up" if gap > 0 else "down", "gapbin": 0 if ag < 0.06 else 1 if ag < 0.10 else 2,
                    "gap": gap, "above50": bool(above50), "spy200": bool(spy200.get(day)), "rs": bool(rs),
                    "pmv": pmv >= 0.05, "top300": rank <= 300, "early": m < 11 * 60, "in75": sym in C.TICKER_GROUP,
                    "entry_m": m, "entry": entry, **{f"r_{x}": o[x] for x in EXITS},
                    "cost_r": o["cost_r"], "mfe": o["mfe"], "stop_pct": o["stop_pct"]})
        if i % 50 == 0:
            log(f"{day}: {len(trades)} trade rows so far")
    return trades


def _key(t):
    return (t["family"], t["dir"], t["gapbin"]) + tuple(t[f] for f in FILTERS)


def variants(trades):
    """Every (family, exit, direction, gap bin or any, filter mask) with IS and OOS n / mean / sd / t / win rate."""
    cells = {}
    for t in trades:
        c = cells.setdefault(_key(t), {})
        for x in EXITS:
            a = c.setdefault((x, t["half"]), [0, 0.0, 0.0, 0])
            r = t[f"r_{x}"]
            a[0] += 1
            a[1] += r
            a[2] += r * r
            a[3] += r > 0
    by_fd = {}
    for k, v in cells.items():
        by_fd.setdefault(k[:2], []).append((k, v))
    out = []
    for (fam, d), group in sorted(by_fd.items()):
        for gb in (None, 0, 1, 2):
            for mask in range(64):
                req = [bool(mask >> i & 1) for i in range(6)]
                sel = [v for k, v in group if (gb is None or k[2] == gb)
                       and all(not rq or k[3 + i] for i, rq in enumerate(req))]
                for x in EXITS:
                    row = {"family": fam, "dir": d, "gapbin": "any" if gb is None else GAPBINS[gb], "exit": x,
                           "filters": "+".join(f for f, rq in zip(FILTERS, req) if rq) or "none"}
                    for h in ("IS", "OOS"):
                        n = s = ss = w = 0
                        for v in sel:
                            a = v.get((x, h))
                            if a:
                                n, s, ss, w = n + a[0], s + a[1], ss + a[2], w + a[3]
                        mean = s / n if n else 0.0
                        sd = math.sqrt(max(ss / n - mean * mean, 0) * n / (n - 1)) if n > 1 else 0.0
                        row.update({f"{h}_n": n, f"{h}_mean": mean, f"{h}_win": w / n if n else 0.0,
                                    f"{h}_t": mean / (sd / math.sqrt(n)) if n > 1 and sd > 0 else 0.0})
                    out.append(row)
    return out


def select(trades, v):
    gb = None if v["gapbin"] == "any" else GAPBINS.index(v["gapbin"])
    req = [] if v["filters"] == "none" else v["filters"].split("+")
    return [t for t in trades if t["family"] == v["family"] and t["dir"] == v["dir"]
            and (gb is None or t["gapbin"] == gb) and all(t[f] for f in req)]


def clustered(ts, x, extra_cost=0.0):
    """n, mean R, win rate, and a t-stat on daily sums (trades on the same day are not independent)."""
    if not ts:
        return {"n": 0, "mean": 0.0, "win": 0.0, "t": 0.0, "days": 0}
    rs = [t[f"r_{x}"] - extra_cost * t["cost_r"] for t in ts]
    per = {}
    for t, r in zip(ts, rs):
        per[t["date"]] = per.get(t["date"], 0.0) + r
    d = list(per.values())
    tday = 0.0
    if len(d) > 1 and statistics.stdev(d) > 0:
        tday = statistics.mean(d) / (statistics.stdev(d) / math.sqrt(len(d)))
    return {"n": len(rs), "mean": statistics.mean(rs), "win": sum(r > 0 for r in rs) / len(rs), "t": tday,
            "days": len(d), "median_mfe": statistics.median(t["mfe"] for t in ts)}


def book(ts, x, per_day=2):
    """The bot's way: at most `per_day` trades a day, first come first served. $ net, max drawdown, trades/year."""
    by = {}
    for t in sorted(ts, key=lambda t: (t["date"], t["entry_m"], t["sym"])):
        if len(by.setdefault(t["date"], [])) < per_day:
            by[t["date"]].append(t)
    taken = [t for d in sorted(by) for t in by[d]]
    eq = peak = dd = 0.0
    for t in taken:
        eq += t[f"r_{x}"] * RISK
        peak = max(peak, eq)
        dd = max(dd, peak - eq)
    yrs = 0.0
    if taken:
        yrs = max((dt.date.fromisoformat(taken[-1]["date"]) - dt.date.fromisoformat(taken[0]["date"])).days / 365.25,
                  0.25)
    return {"n": len(taken), "net": eq, "dd": dd, "per_year": len(taken) / yrs if yrs else 0,
            "win": sum(t[f"r_{x}"] > 0 for t in taken) / len(taken) if taken else 0.0}


# ---------- report ----------
def _name(v):
    f = "no filter" if v["filters"] == "none" else ", ".join(FILTER_TEXT[x] for x in v["filters"].split("+"))
    g = "" if v["gapbin"] == "any" else f" {v['gapbin']}"
    return f"{v['family']} | gap {v['dir']}{g} | {f} | exit {v['exit']}"


def _c(s):
    return f"{s['n']} | {s['win'] * 100:.0f}% | {s['mean']:+.3f}R | {s['t']:+.1f}" if s["n"] else "0 | | |"


def report(trades, vs, meta):
    L = ["# Entry-signal study: other entries, broad point-in-time stock list", ""]
    L.append(meta)
    L.append("")
    tIS = [t for t in trades if t["half"] == "IS"]
    tOOS = [t for t in trades if t["half"] == "OOS"]
    L += ["In-sample (IS) = before 2025-07-01, used to pick. Out-of-sample (OOS) = 2025-07-01 on, only looked at. "
          "R = net $ / $250 risk after 0.15% costs. t = t-stat on daily totals; about 2 or more is what a real "
          "effect tends to show, but with thousands of variants tried, several will clear 2 in-sample by luck.", ""]

    L += ["## 1. Each entry family on its own (no filters, gap up and gap down separately, exit at close)", "",
          "| Family | Gap | IS trades | IS win | IS avg | IS t | OOS trades | OOS win | OOS avg | OOS t | Median best run (OOS) |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for fam in FAMILIES:
        for d in ("up", "down"):
            a = clustered([t for t in tIS if t["family"] == fam and t["dir"] == d], "close")
            b = clustered([t for t in tOOS if t["family"] == fam and t["dir"] == d], "close")
            if a["n"] or b["n"]:
                L.append(f"| {fam} | {d} | {_c(a)} | {_c(b)} | {b.get('median_mfe', 0):+.2f}R |")
    L.append("")

    L += ["## 2. Is the stock list the problem? Bot-like entry (pmh10, gap up, exit at close): the 75 names vs the rest",
          "", "| Names | IS trades | IS win | IS avg | IS t | OOS trades | OOS win | OOS avg | OOS t |", "|---|---|---|---|---|---|---|---|---|"]
    for lab, f in (("bot's 75", True), ("everything else", False)):
        a = clustered([t for t in tIS if t["family"] == "pmh10" and t["dir"] == "up" and t["in75"] == f], "close")
        b = clustered([t for t in tOOS if t["family"] == "pmh10" and t["dir"] == "up" and t["in75"] == f], "close")
        L.append(f"| {lab} | {_c(a)} | {_c(b)} |")
    L.append("")

    ok = [v for v in vs if v["IS_n"] >= MIN_IS]
    real = [v for v in ok if v["family"] != "random"]
    rnd = [v for v in ok if v["family"] == "random"]
    L += ["## 3. The search, and what chance alone does",
          "", f"{len(vs)} variants built; {len(ok)} have at least {MIN_IS} in-sample trades "
          f"({len(real)} real entries, {len(rnd)} random-entry yardsticks). Many overlap (a filter that removes "
          "nothing gives the same trades), so they are not independent tries.", "",
          "| Group | Variants | IS avg > 0 | IS t >= 2 | of those, OOS avg > 0 | of those, OOS t >= 2 |", "|---|---|---|---|---|---|"]
    for lab, g in (("Real entries", real), ("Random entries (chance)", rnd)):
        p = [v for v in g if v["IS_mean"] > 0]
        s2 = [v for v in g if v["IS_t"] >= 2]
        L.append(f"| {lab} | {len(g)} | {len(p)} ({len(p) / max(len(g), 1) * 100:.0f}%) | {len(s2)} | "
                 f"{sum(v['OOS_mean'] > 0 for v in s2)} | {sum(v['OOS_t'] >= 2 for v in s2)} |")
    L.append("")
    L.append("(t in this table is per trade, for speed; the tables below use daily totals.)")
    L.append("")

    top = sorted(real, key=lambda v: -v["IS_t"])
    picks = []
    for v in top:
        if sum(1 for p in picks if (p["family"], p["dir"]) == (v["family"], v["dir"])) >= 3:
            continue
        picks.append(v)
        if len(picks) >= 20:
            break
    L += ["## 4. Best 20 in-sample picks (at most 3 per family and direction), then out of sample", "",
          "| # | Variant | IS trades | IS win | IS avg | IS t | OOS trades | OOS win | OOS avg | OOS t | OOS avg, double costs |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    rows_csv = []
    for i, v in enumerate(picks, 1):
        ts = select(trades, v)
        a = clustered([t for t in ts if t["half"] == "IS"], v["exit"])
        b = clustered([t for t in ts if t["half"] == "OOS"], v["exit"])
        b2 = clustered([t for t in ts if t["half"] == "OOS"], v["exit"], extra_cost=1.0)
        L.append(f"| {i} | {_name(v)} | {_c(a)} | {_c(b)} | {b2['mean']:+.3f}R |")
        rows_csv.append((v, ts))
    L.append("")

    L += ["## 5. The top 5 picks traded the bot's way (max 2 a day, first come first served, $250 risk)", "",
          "| # | Variant | IS trades/yr | IS net $ | IS max drawdown | OOS trades/yr | OOS net $ | OOS max drawdown |",
          "|---|---|---|---|---|---|---|---|"]
    for i, (v, ts) in enumerate(rows_csv[:5], 1):
        a = book([t for t in ts if t["half"] == "IS"], v["exit"])
        b = book([t for t in ts if t["half"] == "OOS"], v["exit"])
        L.append(f"| {i} | {_name(v)} | {a['per_year']:.0f} | ${a['net']:+,.0f} | ${a['dd']:,.0f} | "
                 f"{b['per_year']:.0f} | ${b['net']:+,.0f} | ${b['dd']:,.0f} |")
    L.append("")

    ranked_oos = sorted(real, key=lambda v: -v["OOS_mean"])
    pos = {id(v): i for i, v in enumerate(ranked_oos, 1)}
    if picks:
        L.append(f"Where the #1 in-sample pick lands out of sample: rank {pos[id(picks[0])]} of {len(real)} by OOS average.")
    both = [v for v in real if v["IS_t"] >= 2 and v["OOS_t"] >= 2]
    L.append(f"Variants with t >= 2 in both halves: {len(both)} real, "
             f"{sum(1 for v in rnd if v['IS_t'] >= 2 and v['OOS_t'] >= 2)} random.")
    L.append("")
    if both:
        L += ["## 6. Closer look at the variants positive in both halves", "",
              "Daily-total t, the bot's way of trading them (max 2 a day), each year, and how much of the total "
              "comes from the 10 best days.", "",
              "| Variant | IS (n, win, avg, t) | OOS (n, win, avg, t) | Book IS $ / OOS $ (2 a day) | OOS avg, double costs | "
              "By year avg R | Share of total R from 10 best days | Total R without 10 best days |",
              "|---|---|---|---|---|---|---|---|"]
        for v in sorted(both, key=lambda v: -v["OOS_t"])[:10]:
            ts = select(trades, v)
            x = v["exit"]
            a = clustered([t for t in ts if t["half"] == "IS"], x)
            b = clustered([t for t in ts if t["half"] == "OOS"], x)
            b2 = clustered([t for t in ts if t["half"] == "OOS"], x, extra_cost=1.0)
            ba = book([t for t in ts if t["half"] == "IS"], x)
            bb = book([t for t in ts if t["half"] == "OOS"], x)
            yrs = {}
            per = {}
            for t in ts:
                yrs.setdefault(t["date"][:4], []).append(t[f"r_{x}"])
                per[t["date"]] = per.get(t["date"], 0.0) + t[f"r_{x}"]
            ytxt = ", ".join(f"{y}: {statistics.mean(r):+.3f}" for y, r in sorted(yrs.items()))
            tot = sum(per.values())
            best10 = sum(sorted(per.values(), reverse=True)[:10])
            share = f"{best10 / tot * 100:.0f}%" if tot > 0 else "n/a (total <= 0)"
            L.append(f"| {_name(v)} | {a['n']}, {a['win'] * 100:.0f}%, {a['mean']:+.3f}R, {a['t']:+.1f} | "
                     f"{b['n']}, {b['win'] * 100:.0f}%, {b['mean']:+.3f}R, {b['t']:+.1f} | "
                     f"${ba['net']:+,.0f} / ${bb['net']:+,.0f} | {b2['mean']:+.3f}R | {ytxt} | {share} | "
                     f"{tot - best10:+.1f}R |")
        L.append("")
    return "\n".join(L), _csv(vs)


def _csv(vs):
    f = io.StringIO()
    keys = ["family", "dir", "gapbin", "filters", "exit", "IS_n", "IS_win", "IS_mean", "IS_t", "OOS_n", "OOS_win",
            "OOS_mean", "OOS_t"]
    w = csv.DictWriter(f, keys, extrasaction="ignore")
    w.writeheader()
    for v in vs:
        if v["IS_n"] >= 50:
            w.writerow({k: (round(v[k], 4) if isinstance(v[k], float) else v[k]) for k in keys})
    return f.getvalue()


def write_trades(path, trades):
    keys = ["family", "date", "sym", "half", "dir", "gap", "above50", "spy200", "rs", "pmv", "top300", "early",
            "in75", "entry_m", "entry", "stop_pct", "r_close", "r_1R", "r_2R", "cost_r", "mfe"]
    import gzip
    with gzip.open(path, "wt", newline="") as f:
        w = csv.DictWriter(f, keys, extrasaction="ignore")
        w.writeheader()
        for t in trades:
            w.writerow(t)

"""The tables of runs/tjl-backtest/asof-proof/results.md from the output of tjlbt/hindsight.py (one JSON per run).

  python3 -m tjlbt.hindsight_report --runs DIR --out FILE

A signal's result is the average of versions A and B when both were allowed. Ranges: 95%, drawing whole days with
replacement (4,000 draws), so stocks that moved together on a day count as one piece of news."""
import argparse
import csv
import json
import os
import random

from tjl import config as C

DRAWS = 4000


def both(t):
    x = [t["r"], *(t["other_version_r"] or {}).values()]
    return sum(x) / len(x)


def boot(trades, stat):
    """(stat, low, high) with whole days drawn again. stat gets {key: [sum, n]} per group: see mean/diff."""
    days = {}
    for t in trades:
        g = days.setdefault(t["date"], {})
        for k in t["in"]:
            o = g.setdefault(k, [0.0, 0])
            o[0] += t["x"]
            o[1] += 1
    rows, rnd = list(days.values()), random.Random(1)

    def total(sample):
        s = {}
        for g in sample:
            for k, (a, n) in g.items():
                o = s.setdefault(k, [0.0, 0])
                o[0] += a
                o[1] += n
        return s
    got = []
    for _ in range(DRAWS):
        try:
            got.append(stat(total(rnd.choices(rows, k=len(rows)))))
        except (KeyError, ZeroDivisionError):
            pass
    got.sort()
    return stat(total(rows)), got[int(0.025 * len(got))], got[int(0.975 * len(got))]


def mean(k):
    return lambda s: s[k][0] / s[k][1]


def diff(a, b):
    return lambda s: s[a][0] / s[a][1] - s[b][0] / s[b][1]


def rng(x, d=3):
    return f"{x[0]:+.{d}f} ({x[1]:+.{d}f} to {x[2]:+.{d}f})"


def tagged(trades):
    """One row per stock and breakout, with the groups it belongs to."""
    out, seen = [], set()
    for t in sorted(trades, key=lambda t: (t["date"], t["entry_time"], t["ticker"])):
        name = t["today"] or t["ticker"]
        if (t["date"], name) in seen:            # the same stock under two tickers
            continue
        seen.add((t["date"], name))
        g = ["all"]
        now, then = bool(t["today"]), t["then_rank"] is not None
        g += ["today"] * now + ["then"] * then
        g.append("both" if now and then else "today only" if now else "then only" if then else "neither")
        if g[-1] == "today only":
            g.append("today only, hand-picked" if name in C.CORE else "today only, added")
        if then and t.get("ahead_place") is not None:
            g.append("future winner" if t["ahead_place"] >= 0.75 else "not a future winner")
            g.append("future loser" if t["ahead_place"] < 0.25 else "not a future loser")
        out.append({**t, "x": both(t), "in": g})
    return out


def _key(t):
    return t["date"], t["ticker"], t["version"], str(t["entry_time"]), round(float(t["entry"]), 2), round(float(t["pnl"]), 2)


def repeats(run, path):
    with open(path) as f:
        old = {_key(t) for t in csv.DictReader(f)}
    new = {_key(t) for t in run["trades"]}
    return len(old), len(new), sorted(old - new), sorted(new - old)


def pair(a, b, x=lambda t: t["r"]):
    """Total R of run a minus run b, days drawn again, over all 716 days."""
    by = {}
    for sg, r in ((1, a), (-1, b)):
        for t in r["trades"]:
            by[t["date"]] = by.get(t["date"], 0.0) + sg * x(t)
    v = list(by.values()) + [0.0] * (a["days"] - len(by))
    rnd = random.Random(1)
    s = sorted(sum(rnd.choices(v, k=len(v))) for _ in range(DRAWS))
    return sum(v), s[int(0.025 * DRAWS)], s[int(0.975 * DRAWS)]


def report(runs):
    sig = tagged([t for y in ("2024", "2025", "2026") for t in runs["signals-" + y]["trades"]])
    out = ["## Every breakout on its own", "", "| Signals | Number | Average R (95% range) |", "|---|---|---|"]
    for k in ("today", "then", "both", "today only", "today only, hand-picked", "today only, added", "then only", "future winner",
              "not a future winner", "future loser", "not a future loser"):
        out.append(f"| {k} | {sum(k in t['in'] for t in sig):,} | {rng(boot(sig, mean(k)))} |")
    out += ["", "| Difference in average R | |", "|---|---|"]
    for a, b in (("today", "then"), ("today only", "then only"), ("today only, added", "then only"), ("today only, added", "then"),
                 ("today only, hand-picked", "then only"), ("today only, hand-picked", "today only, added"),
                 ("future winner", "not a future winner"), ("future winner", "future loser")):
        out.append(f"| {a} minus {b} | {rng(boot(sig, diff(a, b)))} |")
    for y in ("2024", "2025", "2026"):
        p = [t for t in sig if t["date"][:4] == y]
        out.append(f"| {y}: today minus then | {rng(boot(p, diff('today', 'then')))} |")
        out.append(f"| {y}: today only, added, minus then only | {rng(boot(p, diff('today only, added', 'then only')))} |")
    out += ["", "## The replay as the bot trades (2 a day)", "", "| Run | Trades | $ | R |", "|---|---|---|---|"]
    for n, r in runs.items():
        if n.startswith(("base", "asof")):
            out.append(f"| {n} | {len(r['trades'])} | {sum(t['pnl'] for t in r['trades']):+,.0f} | {sum(t['r'] for t in r['trades']):+.1f} |")
    out += ["", "| Today's list minus the other, R in total | |", "|---|---|"]
    for a, b in [("base", "asof"), ("base-A", "asof-A"), ("base-B", "asof-B"), ("base-300", "asof")] + \
            [("base", n) for n in runs if n.startswith("asof-") and n not in ("asof-A", "asof-B")]:
        out.append(f"| {a} minus {b} | {rng(pair(runs[a], runs[b]), 1)} |")
    out += ["", "## Do the two committed runs repeat?", ""]
    for n, p in (("base", "baseline"), ("asof", "asof")):
        o, w, lost, new = repeats(runs[n], f"runs/tjl-backtest/{p}/trades.csv")
        out.append(f"- {p}: {o} trades then, {w} now; {len(lost)} only then, {len(new)} only now. {lost[:5]} {new[:5]}")
    out += ["", "## Were the bars of dead companies there?", "", json.dumps(runs["asof"]["coverage"])]
    h = runs["hold"]
    t, b = [x["ret"] for x in h["then"]], list(h["today"].values())
    med = lambda x: sorted(x)[len(x) // 2]     # noqa: E731
    out += ["", f"## Owning each list, {h['from']} to {h['to']}, price only", "",
            f"- As known then: {len(t)} stocks, average {sum(t) / len(t):+.0%}, median {med(t):+.0%}",
            f"- Today's list: {len(b)} stocks trading then, average {sum(b) / len(b):+.0%}, median {med(b):+.0%}; "
            f"{len(h['today_not_trading_yet'])} not trading yet", f"- SPY: {h['spy']:+.0%}"]
    out += ["", "Errors: " + str({n: r["errors"] for n, r in runs.items() if r.get("errors")})]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--runs", required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    got = {}
    for d, _, fs in sorted(os.walk(a.runs)):
        for f in fs:
            if f.endswith(".json"):
                with open(os.path.join(d, f)) as h:
                    x = json.load(h)
                if "run" in x:
                    got[x["run"]] = x
    with open(a.out, "w") as f:
        f.write(report(got))

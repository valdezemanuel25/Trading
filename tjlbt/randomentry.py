"""Does the bot's breakout beat buying the same watched stocks at random times? (runs/tjl-backtest/random-entry/plan.md)

  python3 -m tjlbt.randomentry YEAR --bars DIR --asof DIR --out DIR      one year: every breakout and its random entries
  python3 -m tjlbt.randomentry report --out DIR                          the tables and the verdict from the three years

Read-only, no orders."""
import argparse
import gc
import glob
import json
import os
import random

from tjl.indicators import adr

from . import __main__ as cli
from . import asof, hindsight, livesim
from .hindsight_report import boot, diff, mean, rng
from .replay import Replay

DRAWS_PER_DAY = 10
FIRST, LAST = 600, livesim.LAST_ENTRY_BAR
MATTERS = 0.05


class Watch(Replay):
    """The replay, noting what the rules saw at every breakout."""
    seen = None

    def _trigger(self, day, t, row, b5, hist, m, cur, spy):
        st = super()._trigger(day, t, row, b5, hist, m, cur, spy)
        if self.seen is None:
            self.seen = {}
        if st:
            self.seen[day.isoformat(), t, m] = st
        return st


def buy(rp, day, t, m, v, stop_ref, risk, price, at_open=False):
    """R of one purchase at `price` (cost on top), run to its end by the bot's exits; None if no share or no stop.
    at_open: bought at the bar's first price, so its whole low came after the buy and can hit the stop."""
    cur = livesim.rth(rp.intra[t].on(day)).get(m)
    if cur is None:
        return None
    try:
        p = livesim.Position(day, m, t, v, price, cur, stop_ref, risk)
    except ValueError:
        return None
    if p.qty <= 0 or p.risk <= 0:
        return None
    if at_open and cur["low"] <= p.stop:
        p.in_bar(day, m, cur)
        return p.pnl / p.risk
    return livesim.alone(rp, p)


class Year:
    def __init__(self, rp, rnd):
        self.rp, self.rnd, self.ranges = rp, rnd, {}
        self.watched = {}            # (day, stock): first minute it was watched
        for d in rp.days:
            for t in d.get("final", []):
                at = (d.get("rechecked") or {}).get(t)
                self.watched[d["date"], t] = max(FIRST, int(at[:2]) * 60 + int(at[3:]) if at else 0)
        self.breaks = {}             # (day, stock): minute of its trade
        self.signals = []
        self.unsure = 0              # breakouts whose first bar also touched the stop, before or after the buy
        self.gap = 0.0               # largest difference from the replay's own result
        for t in rp.trades:
            self.signal(t)

    def day_range(self, day, t):
        if (day, t) not in self.ranges:
            self.ranges[day, t] = adr([b for b in self.rp.daily[t] if b["date"] < day][-20:], 20)
        return self.ranges[day, t]

    def signal(self, t):
        day, m, name = cli.dt.date.fromisoformat(t["date"]), t["entry_min"], t["ticker"]
        st, res, stops = self.rp.seen[t["date"], name, m], {}, {}
        for v in [t["version"], *(t["other_version_r"] or {})]:
            res[v] = buy(self.rp, day, name, m, v, st["stops"][v], t["risk_planned"], st["entry"])
            fill = max(st["entry"], t["entry"])
            stops[v] = (fill - st["stops"][v]) / fill / self.day_range(day, name)
        low = livesim.rth(self.rp.intra[name].on(day))[m]["low"]
        self.unsure += any(low <= st["stops"][v] and res[v] is not None and res[v] > -0.9 for v in res)
        want = {t["version"]: t["r"], **(t["other_version_r"] or {})}
        self.gap = max([self.gap] + [abs(res[v] - want[v]) if res[v] is not None else 9.0 for v in want])
        self.breaks[t["date"], name] = m
        self.signals.append({"date": t["date"], "ticker": name, "m": m, "risk": t["risk_planned"], "stops": stops,
                             "x": sum(want.values()) / len(want), "by": want})

    def draw(self, day, name, m, like):
        """The purchase of `name` at minute m with the stop distance, version and risk of the breakout `like`."""
        d = cli.dt.date.fromisoformat(day)
        cur = livesim.rth(self.rp.intra[name].on(d)).get(m)
        if cur is None or m < self.watched[day, name] or (d.isoformat(), name, m) in self.rp.seen or not self.day_range(d, name):
            return None
        got = {}
        for v, dist in like["stops"].items():
            px = cur["open"]
            fill = max(px, min(px * (1 + livesim.ENTRY_SLIP), cur["high"]))
            r = buy(self.rp, d, name, m, v, fill * (1 - dist * self.day_range(d, name)), like["risk"], px, at_open=True)
            if r is not None:
                got[v] = r
        return {"date": day, "ticker": name, "m": m, "x": sum(got.values()) / len(got), "by": got} if got else None

    def run(self):
        out = {"breakout": self.signals, "random": [], "any minute": [], "same minute": [], "before a breakout": []}

        def add(k, x):
            if x:
                out[k].append(x)
        minutes = range(FIRST, LAST + 1, 5)
        for (day, name) in sorted(self.watched):
            if name not in self.rp.intra:
                continue
            for _ in range(DRAWS_PER_DAY):
                s = self.rnd.choice(self.signals)
                add("random", self.draw(day, name, s["m"], s))
            for _ in range(DRAWS_PER_DAY // 2):
                add("any minute", self.draw(day, name, self.rnd.choice(minutes), self.rnd.choice(self.signals)))
            b = self.breaks.get((day, name))
            early = [m for m in minutes if b and m < b]
            for _ in range(DRAWS_PER_DAY if early else 0):
                add("before a breakout", self.draw(day, name, self.rnd.choice(early), self.rnd.choice(self.signals)))
        for s in self.signals:
            for (day, name) in [k for k in self.watched if k[0] == s["date"] and k[1] != s["ticker"]]:
                if name in self.rp.intra:
                    add("same minute", self.draw(day, name, s["m"], s))
        return out


def one_year(a):
    year = a.what
    rk, size, info, _ = asof.build(a.asof)
    rk = {d: x for d, x in rk.items() if d <= hindsight.END}
    listed = {lid for x in rk.values() for lid, _ in x[:asof.TOP]}
    gc.disable()
    months = {f"{int(year) - 1}-{m}" for m in ("11", "12")} | {f"{year}-{m:02d}" for m in range(1, 13)}
    need = {lid: m & months for lid, m in asof.months_needed(rk).items()}
    hindsight.no_limits()
    asof.install(listed, info)
    loaded = asof.load(a.asof, a.bars, listed, need)
    gc.freeze()
    gc.enable()
    eve = hindsight.eve
    ns = argparse.Namespace(data=a.bars, start=max(hindsight.START, year + "-01-01"), end=min(hindsight.END, year + "-12-31"), news=None)
    rp = cli.replay(ns, cls=Watch, loaded=loaded, mode="asof", caps_on=lambda day: size.get(eve(day), {}),
                    names_on=lambda day: {lid for lid, _ in rk.get(eve(day), [])[:asof.TOP]})
    y = Year(rp, random.Random(int(year)))
    out = {"year": year, "errors": [d for d in rp.days if d.get("error")], "stock_days": len(y.watched), "largest_gap": y.gap, "unsure": y.unsure}
    print(out, len(y.signals), "breakouts", flush=True)
    if y.gap <= 0.002 and not a.check:
        out["entries"] = {k: [[e["date"], e["ticker"], e["m"], round(e["x"], 4), {v: round(r, 4) for v, r in e["by"].items()}]
                              for e in x] for k, x in y.run().items()}
        print({k: len(x) for k, x in out["entries"].items()})
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, f"{year}.json"), "w") as f:
        json.dump(out, f)
    if out["errors"] or y.gap > 0.002:
        raise SystemExit("the tool does not repeat the replay's own trades")


def verdict(low, high):
    out = ["the breakout adds something"] * (low > 0) + ["waiting for the breakout costs money"] * (high < 0)
    out += ["the breakout adds nothing that matters"] * (high < MATTERS)
    return "; ".join(out) or "not settled"


def compare(rows, *keys):
    """Average of keys[0], or its difference from keys[1], with the 95% range over days."""
    few = [{**r, "in": [k for k in r["in"] if k in keys]} for r in rows if set(keys) & set(r["in"])]
    return boot(few, diff(*keys) if len(keys) == 2 else mean(*keys))


def report(a):
    rows, days, gap, unsure = [], 0, 0.0, 0
    for p in sorted(glob.glob(os.path.join(a.out, "20??.json"))):
        with open(p) as f:
            y = json.load(f)
        days, gap = days + y["stock_days"], max(gap, y["largest_gap"])
        unsure += y["unsure"]
        for k, x in y["entries"].items():
            for date, name, m, r, by in x:
                rows.append({"date": date, "x": r, "in": [k, f"{date[:4]} {k}"]})
                rows += [{"date": date, "x": z, "in": [f"{v} {k}"]} for v, z in by.items()]
    n = {}
    for r in rows:
        for k in r["in"]:
            n[k] = n.get(k, 0) + 1
    kinds = ["breakout", "random", "any minute", "same minute", "before a breakout"]
    label = {"breakout": "Breakouts, as the bot buys them", "random": "Same stocks, random entries", "any minute": "Same stocks, any minute 10:00-15:25",
             "same minute": "Other watched stocks, same minute as a breakout", "before a breakout": "Knows the future: before a later breakout"}
    main, know = compare(rows, "breakout", "random"), compare(rows, "before a breakout", "random")
    works = gap <= 0.002 and know[1] > 0
    out = ["# The breakout against random entry times: results", "",
           f"**{verdict(*main[1:]).capitalize() if works else 'The tool failed its own check: no result'}.** Breakouts minus random entries: "
           f"{rng(main)}R a trade.", "", f"{days:,} watched stock-days. Ranges are 95%.", "", "| Entries | Number | Average R |", "|---|---|---|"]
    out += [f"| {label[k]} | {n[k]:,} | {rng(compare(rows, k))} |" for k in kinds]
    out += ["", "| Breakouts minus | R a trade |", "|---|---|"]
    out += [f"| {label[k]} | {rng(compare(rows, 'breakout', k))} |" for k in kinds[1:4]]
    out += [f"| Random entries, {x} only | {rng(compare(rows, f'{x} breakout', f'{x} random'))} |" for x in ("2024", "2025", "2026")]
    out += [f"| Random entries, version {v} | {rng(compare(rows, f'{v} breakout', f'{v} random'))} |" for v in "AB"]
    out += ["", "## Does the tool work?", "", f"- Largest difference from the replay's own breakout trades: {gap:.4f}R (limit 0.002R).",
            f"- Entries that know the future minus random entries: {rng(know)}R (must be wholly above zero).",
            f"- Breakouts whose first 5 minutes also touched the stop, counted as not stopped like in the replay: {unsure}.", ""]
    with open(os.path.join(a.out, "results.md"), "w") as f:
        f.write("\n".join(out))
    print("\n".join(out))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("what", choices=["2024", "2025", "2026", "report"])
    p.add_argument("--bars")
    p.add_argument("--asof")
    p.add_argument("--out", required=True)
    p.add_argument("--check", action="store_true", help="only see whether the breakout trades repeat; no random entries")
    args = p.parse_args()
    report(args) if args.what == "report" else one_year(args)

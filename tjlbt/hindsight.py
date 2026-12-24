"""Attack on the result of tjlbt/asof.py: does today's stock list flatter the replay? (runs/tjl-backtest/asof-proof/plan.md)

  python3 -m tjlbt.hindsight RUN --bars DIR --asof DIR --out DIR        one of RUNS, read-only, no orders

base, asof        the two committed runs again, from bars downloaded a second time
*-A, *-B          the same, but a breakout both versions may take always goes to that version: no alternation
base-300          today's list without the hand-picked names the volume rule would not pick today either
asof-200, -250    a shorter list of the time
asof-groups1, 2   the hand-assigned sector groups dealt out at random
asof-half         every company size halved
signals-<year>    every breakout of every stock on either list, each on its own: no 2-a-day limit, no shared budget
hold              no trading: what owning each list from 2024-01-31 to 2026-12-08 made
"""
import argparse
import bisect
import csv
import gc
import json
import os
import random

from tjl import config as C
from tjl import sessions, trigger
from tjlbot import settings as S

from . import __main__ as cli
from . import asof, asof_groups, data, livesim

RUNS = ["base", "base-A", "base-B", "base-300", "asof", "asof-A", "asof-B", "asof-200", "asof-250", "asof-groups1", "asof-groups2",
        "asof-half", "signals-2024", "signals-2025", "signals-2026", "hold"]
START, END = "2024-02-01", "2026-12-08"
AHEAD = 126          # sessions: half a year
KEEP = ("date ticker version shadow entry_time entry stop qty risk_actual r pnl gap pm_rvol grade outside_spy_rule recheck nights "
        "exit_reason exit_date other_version_r").split()


def eve(day):
    return sessions.prev_trading_day(day).isoformat()


def fix_version(v):
    old = trigger.choose
    trigger.choose = lambda eligible, prev: (v, "AB".replace(v, "")) if len(eligible) == 2 else old(eligible, prev)


def no_limits():
    """Every breakout on its own: the 2-a-day limit, the shared day budget and the shared overnight cap are off."""
    C.MAX_TRADES_PER_DAY = S.MAX_OPEN_POSITIONS = 10 ** 6
    S.DAILY_MAX_LOSS = 1e12
    decide = livesim.Position.decide
    livesim.Position.decide = lambda self, day, m, bars, others: decide(self, day, m, bars, 0.0)


def mark(o, h, low, c, v):
    """What a split adjustment leaves as it was in a daily row: dollars traded and the shape of the bar."""
    return c * v, c / o, h / low


def same_company(a, b):
    """Two marks of one day belong to one company. Dollars alone will not do: among 300 stocks two are often that close."""
    return bool(a and b) and abs(a[0] / b[0] - 1) < 0.002 and abs(a[1] - b[1]) < 0.0005 and abs(a[2] - b[2]) < 0.0005


class Lists:
    """Who was on which list on the evening before a trade, whatever the ticker is called today."""

    def __init__(self, root, bot_daily, rk):
        self.root, self.rk = root, rk
        self.bot = {t: {b["date"].isoformat(): mark(b["open"], b["high"], b["low"], b["close"], b["volume"])
                        for b in bot_daily.get(t, []) if b["volume"]} for t in asof.BOT_NAMES}

    def mark(self, lid, d):
        try:
            x = asof._at(self.root, lid, d)
        except FileNotFoundError:         # never traded enough for the census
            return None
        return mark(*x[1:6]) if x and x[5] else None

    def today(self, lid, d):
        """The name of this stock on today's list, or None."""
        if lid in self.bot and (lid not in self.ids(d) or same_company(self.bot[lid].get(d), self.mark(lid, d))):
            return lid
        u = self.mark(lid, d)
        return next((t for t, x in self.bot.items() if same_company(x.get(d), u)), None)

    def ids(self, d):
        return [x[0] for x in self.rk.get(d, [])[:asof.TOP]]

    def rank(self, name, d):
        """Its place on the list of that evening (1 = most traded), or None."""
        ids = self.ids(d)
        u = self.bot[name].get(d) if name in self.bot else self.mark(name, d)
        if name in ids and (name not in self.bot or same_company(u, self.mark(name, d))):
            return ids.index(name) + 1
        return next((i + 1 for i, lid in enumerate(ids) if same_company(u, self.mark(lid, d))), None)


def run(a):
    name = a.run
    rk, size, info, lst = asof.build(a.asof)
    rk = {d: x for d, x in rk.items() if d <= END}
    listed = {lid for x in rk.values() for lid, _ in x[:asof.TOP]}
    gc.disable()                          # the bars nearly fill a runner's memory; scanning them for garbage stalls it
    kw, mode, top, start, end = {}, "pmh", asof.TOP, START, END
    if name[-2:] in ("-A", "-B"):
        fix_version(name[-1])
    if name.startswith("base"):
        loaded = cli.load_all(a.bars)
        if name == "base-300":
            with open("runs/tjl-universe/candidates.csv") as f:
                rule = {r["symbol"] for r in list(csv.DictReader(f))[:300]}
            kw["names_on"] = lambda day: rule
    else:
        mode = "asof"
        if name.startswith("asof-2"):
            top = int(name[5:])
        if name.startswith("asof-groups"):
            by_hand = [t for v in asof_groups.GROUPS.values() for t in v]
            dealt = by_hand[:]
            random.Random(int(name[-1])).shuffle(dealt)
            it = iter(dealt)
            asof_groups.GROUPS = {g: [next(it) for _ in v] for g, v in asof_groups.GROUPS.items()}
        if name == "asof-half":
            size = {d: {k: v / 2 for k, v in x.items()} for d, x in size.items()}
        both = name.startswith("signals")
        need = asof.months_needed(rk)
        if both:
            year = name[-4:]              # one year at a time: both lists together do not fit in a runner's memory
            start, end = max(START, year + "-01-01"), min(END, year + "-12-31")
            months = {f"{int(year) - 1}-{m}" for m in ("11", "12")} | {f"{year}-{m:02d}" for m in range(1, 13)}
            need = {lid: m & months for lid, m in need.items()}
            no_limits()
        asof.install(listed | asof.BOT_NAMES if both else listed, info)
        daily, intra = asof.load(a.asof, a.bars, listed, need)
        if both:
            d2, i2 = {}, {}
            for s in asof.BOT_NAMES:
                d2[s] = data.load(a.bars, "1Day", s)
                i2[s] = [b for m in sorted(months) for b in data.load_file(data._path(a.bars, "5Min", s, m), "5Min")]
            daily.update({s: b for s, b in d2.items() if b})
            intra.update({s: b for s, b in i2.items() if b})
        loaded = daily, intra
        caps = cli.load_caps()
        kw["caps_on"] = lambda day: {**(caps if both else {}), **size.get(eve(day), {})}
        kw["names_on"] = lambda day: {lid for lid, _ in rk.get(eve(day), [])[:top]} | (asof.BOT_NAMES if both else frozenset())
    gc.freeze()
    gc.enable()
    ns = argparse.Namespace(data=a.bars, start=start, end=end, news=None if name.startswith("signals") else "runs/tjl-backtest/catalysts.json")
    rp = cli.replay(ns, loaded=loaded, mode=mode, **kw)
    lists = Lists(a.asof, loaded[0], rk)
    if name.startswith("asof"):       # today's names, for the tags
        lists = Lists(a.asof, {t: data.load(a.bars, "1Day", t) for t in asof.BOT_NAMES}, rk)
    ahead = Ahead(a.asof, lists, sorted(rk)) if name.startswith("signals") else None
    rows = []
    for t in rp.trades:
        d = eve(cli.dt.date.fromisoformat(t["date"]))
        rows.append({**{k: t.get(k) for k in KEEP}, "then_rank": lists.rank(t["ticker"], d), "today": lists.today(t["ticker"], d),
                     **(ahead.of(t["ticker"], d) if ahead else {})})
    out = {"run": name, "days": len(rp.days), "errors": [x for x in rp.days if x.get("error")], "trades": rows}
    if name == "asof":
        out["coverage"] = coverage(rp, rk, lst)
    write(a, out)


class Ahead:
    """Where a stock's next half year placed it among the stocks listed that evening: 1 = the best, 0 = the worst."""

    def __init__(self, root, lists, days):
        self.root, self.lists, self.days, self.memo = root, lists, days, {}

    def _ret(self, lid, d):
        asof._at(self.root, lid, d)
        x, i = asof._DAILY[lid], bisect.bisect_left(self.days, d) + AHEAD
        if i >= len(self.days) or d not in x:
            return None
        last = [q for q in x if q <= self.days[i]][-1]
        return x[last][4] / x[d][4] - 1

    def of(self, name, d):
        if d not in self.memo:
            self.memo[d] = {lid: r for lid in self.lists.ids(d) if (r := self._ret(lid, d)) is not None}
        all_ = self.memo[d]
        if name not in all_:
            return {"ahead": None, "ahead_place": None}
        return {"ahead": round(all_[name], 4), "ahead_place": round(sum(v < all_[name] for v in all_.values()) / len(all_), 4)}


def coverage(rp, rk, lst):
    """Were the 5-minute bars there? Stock-days on the list, by whether the ticker still trades, and those without
    premarket or without regular bars."""
    last = {r["id"]: r["last"] for r in lst}
    out, worst = {}, {}
    for r in rp.days:
        day = cli.dt.date.fromisoformat(r["date"])
        if sessions.is_half_day(day):
            continue
        for lid, _ in rk.get(eve(day), [])[:asof.TOP]:
            if last[lid] < r["date"]:
                k = "gone that morning"
            else:
                k = "ticker still trades" if last[lid] >= "2026-12-01" else "ticker gone since"
            o = out.setdefault(k, {"stock_days": 0, "no_premarket": 0, "no_regular": 0})
            b = rp.intra[lid].on(day) if lid in rp.intra else []
            o["stock_days"] += 1
            o["no_premarket"] += not any(x["session"] == "PRE" for x in b)
            if not any(x["session"] == "RTH" for x in b):
                o["no_regular"] += 1
                if k != "gone that morning":
                    worst[lid] = worst.get(lid, 0) + 1
    out["without_regular_bars"] = dict(sorted(worst.items(), key=lambda q: -q[1])[:25])
    return out


def hold(a):
    """Equal money in every stock of each list on 2024-01-31, price only, kept to END (a stock that is gone: its last price)."""
    rk, _, info, lst = asof.build(a.asof)
    d0 = "2024-01-31"
    lists = Lists(a.asof, {t: data.load(a.bars, "1Day", t) for t in asof.BOT_NAMES}, rk)
    cand = [r for r in lst if r["last"] >= d0]
    marks = {r["id"]: lists.mark(r["id"], d0) for r in cand}

    def ret(lid):
        """Through later tickers of the same company too: the newest listing that shows the same day."""
        one = max((r for r in cand if r["id"] == lid or same_company(marks[r["id"]], marks[lid])), key=lambda r: r["last"])
        x = asof._DAILY[one["id"]]
        z = max(q for q in x if q <= END)
        return {"stock": lid, "followed_as": one["id"], "to": z, "ret": round(x[z][4] / x[d0][4] - 1, 4)}
    bot = {}
    for t in asof.BOT_NAMES:
        b = {x["date"].isoformat(): x["close"] for x in data.load(a.bars, "1Day", t)}
        if d0 in b:
            bot[t] = round(b[max(q for q in b if q <= END)] / b[d0] - 1, 4)
    write(a, {"run": "hold", "from": d0, "to": END, "then": [ret(x) for x in lists.ids(d0)], "today": bot,
              "today_not_trading_yet": sorted(asof.BOT_NAMES - set(bot)),
              "spy": (lambda b: b[END] / b[d0] - 1)({x["date"].isoformat(): x["close"] for x in data.load(a.bars, "1Day", "SPY")})})


def write(a, x):
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, x["run"] + ".json"), "w") as f:
        json.dump(x, f, indent=0, default=str)
    print(x["run"], len(x.get("trades", [])), "trades", sum(t["pnl"] for t in x.get("trades", [])), "errors", len(x.get("errors", [])))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("run", choices=RUNS)
    for k in ("bars", "asof", "out"):
        p.add_argument("--" + k, required=True)
    args = p.parse_args()
    hold(args) if args.run == "hold" else run(args)

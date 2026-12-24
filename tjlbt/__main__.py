"""Backtest CLI.

  python3 -m tjlbt fetch --data DIR --start 2023-11-01 --end 2026-12-08     (needs ALPACA_KEY_ID / ALPACA_SECRET_KEY)
  python3 -m tjlbt run --data DIR --start 2024-02-01 --end 2026-12-08 --out DIR [--book book.json]

The strategy studies (exits, entries, swing/momentum, earnings drift) were removed on 2026-12-10 once the user stopped
parameter searches; their code is in git history and their results in runs/tjl-backtest/.

`run` writes trades.csv, days.jsonl, summary.json and report.md to --out. --book (tjl-state's runs/tjl-bot/book.json)
adds the comparison with the bot's paper trades.
"""
import argparse
import datetime as dt
import json
import os
import sys

from tjl import config as C
from tjlbot import settings as S

from . import data, plans, runinfo, stats
from .replay import LIVE_MODES, Replay

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def cmd_fetch(a):
    from tjlbot.broker import Alpaca
    api = Alpaca()
    syms = sorted(set(C.UNIVERSE) | set(S.ETFS))
    d0 = dt.date.fromisoformat(a.start)
    if a.end == "auto":     # the newest day whose bars are final (data.fetch)
        a.end = (dt.date.today() - dt.timedelta(days=4)).isoformat()
    data.drop_split(api, a.data, syms)
    daily_from = (d0 - dt.timedelta(days=420)).isoformat()
    n = data.fetch(api, a.data, syms, "1Day", daily_from, a.end)
    data.find_starts(api, a.data, syms, daily_from, a.end)
    n += data.fetch(api, a.data, sorted(C.UNIVERSE), "5Min", a.start, a.end)
    print(f"{n} symbol-months downloaded")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"fetched={n}\n")


def load_all(root):
    syms = sorted(set(C.UNIVERSE) | set(S.ETFS))
    daily = {s: data.load(root, "1Day", s) for s in syms}
    intra = {s: data.load(root, "5Min", s) for s in C.UNIVERSE}
    return {s: b for s, b in daily.items() if b}, {s: b for s, b in intra.items() if b}


def load_caps():
    with open(os.path.join(HERE, "tjlbot", "caps.json")) as f:
        caps = json.load(f)
    return caps.get("caps", caps)


def load_catalysts(a):
    """The headline verdicts of --news; missing ones are asked from Alpaca when the paper keys are set."""
    from . import livesim
    api = None
    if getattr(a, "news", None) and os.environ.get("ALPACA_KEY_ID"):
        from tjlbot.broker import Alpaca
        api = Alpaca()
    return livesim.Catalysts(getattr(a, "news", None), api)


def replay(a, cls=Replay, loaded=None, mode=None, **kw):
    daily, intra = loaded or load_all(a.data)
    caps = load_caps()
    vix = None
    if getattr(a, "vix", None):
        from . import vix as V
        vix = V.load(a.vix)
    rp = cls(daily, intra, caps, trigger_mode=mode or "pmh", vix=vix, vix_max=getattr(a, "vix_max", None),
             catalysts=load_catalysts(a), starts=data.starts(a.data), **kw)
    d = dt.date.fromisoformat(a.start)
    end = dt.date.fromisoformat(a.end)
    from tjl import sessions
    if not sessions.is_trading_day(d):
        d = sessions.next_trading_day(d)
    n = 0
    while d <= end:
        try:
            rp.run_day(d)
        except Exception as e:   # a broken day is reported, not fatal
            rp.days.append({"date": d.isoformat(), "error": f"{type(e).__name__}: {e}"})
        n += 1
        if n % 50 == 0:
            print(f"{d}: {len(rp.trades)} trades so far", file=sys.stderr)
        d = sessions.next_trading_day(d)
    rp.finish()
    rp.catalysts.save()
    return rp


def cmd_run(a):
    """Several --trigger modes share one load of the bars (they fill most of a runner's memory): one subfolder each."""
    if a.trigger == ["asof"]:
        return run_asof(a)
    daily, intra = load_all(a.data)
    for mode in a.trigger:
        out = os.path.join(a.out, mode) if len(a.trigger) > 1 else a.out
        write_run(a, replay(a, loaded=(daily, intra), mode=mode), intra, out)


def run_asof(a):
    """The bot's rules on the stock list as it was known each morning (tjlbt/asof.py)."""
    from tjl import sessions
    from . import asof
    rk, size, info, _ = asof.build(a.asof)
    rk = {d: x for d, x in rk.items() if d <= a.end}
    listed = {lid for x in rk.values() for lid, _ in x[:asof.TOP]}
    asof.install(listed, info)
    daily, intra = asof.load(a.asof, a.data, listed, asof.months_needed(rk))

    def eve(day):
        return sessions.prev_trading_day(day).isoformat()
    rp = replay(a, loaded=(daily, intra), mode="asof", caps_on=lambda day: size.get(eve(day), {}),
                names_on=lambda day: {lid for lid, _ in rk.get(eve(day), [])[:asof.TOP]})
    write_run(a, rp, intra, a.out)
    base = plans.read_trades(os.path.join(plans.DIR, "baseline", "trades.csv"))
    with open(os.path.join(a.out, "compare.md"), "w") as f:
        f.write(asof.compare(base, rp.trades, a.asof, a.data, rk, plans._days(a.start, a.end)))


def cmd_asof(a):
    from . import asof
    asof.cmd_fetch(a.data, a.out)


def write_run(a, rp, intra, out):
    book = None
    if a.book:
        with open(a.book) as f:
            book = json.load(f)
    os.makedirs(out, exist_ok=True)
    stats.write_csv(os.path.join(out, "trades.csv"), rp.trades)
    with open(os.path.join(out, "days.jsonl"), "w") as f:
        for r in rp.days:
            f.write(json.dumps(r, default=str) + "\n")
    from .report import report
    md, summ = report(rp, a.start, a.end, intra, book)
    summ["setup"] = runinfo.setup(a.start, a.end, load_caps(), rp.live)
    with open(os.path.join(out, "summary.json"), "w") as f:
        json.dump(summ, f, indent=1, default=str)
    with open(os.path.join(out, "report.md"), "w") as f:
        f.write(md + "\n")
    print(md)


def cmd_plan(a):
    """First step of the workflow: may this run start? Also tells the later steps where its results go."""
    sd = plans.spread(plans.read_trades(os.path.join(plans.DIR, "baseline", "trades.csv")))
    if a.effect:
        n = plans.needed(a.effect, sd)
        print(f"A profit of {a.effect:g}R a trade: about {n:,} trades. A gain of {a.effect:g}R over the bot's rules: up to "
              f"{plans.needed(a.effect, sd, 2):,} in each run, fewer when both take many of the same trades.")
        return
    if a.table:
        tests = plans.load()
        for t in tests:
            if t.get("trades") and not t.get("result"):
                t["needed"] = plans.size(t, sd)[1]
        plans.save(tests)
        return
    live = a.mode == "levels" or a.trigger in LIVE_MODES
    with open(os.path.join(plans.DIR, "baseline" if live else "baseline-dayonly", "summary.json")) as f:
        baseline = json.load(f).get("setup")
    t = plans.check(plans.load(), a.test or None, {k: getattr(a, k) for k in plans.RUN_MUST_MATCH},
                    runinfo.setup(a.start, a.end, load_caps(), live), baseline, sd)
    dest = "" if not t else t["id"] if t["kind"] == "test" else "baseline" if live else "baseline-dayonly"
    print(f"{t['id']}: {t['question']}" if t else "the bot's own rules: no plan needed")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"dest={dest}\n")


def cmd_score(a):
    tests = plans.load()
    t = plans.find(tests, a.test)
    if t["kind"] == "test":
        base = os.path.join(plans.DIR, plans.base_dir(t, LIVE_MODES), "trades.csv")
        runinfo.check(base, a.trades, allow=t.get("changes", ()))
    else:
        base = os.path.join(plans.DIR, a.dest, "trades.csv")
    md = plans.score(tests, a.test, plans.read_trades(base), plans.read_trades(a.trades))
    with open(a.out, "w") as f:
        f.write(md)
    plans.save(tests)
    print(md)


def cmd_levels(a):
    """tjlbt/levels.py on every stock-day the morning rules ranked, then the replay with and without waiting for the old high."""
    from . import levels
    rows = []

    class Watch(Replay):
        def watch(self, day, ms):
            for t in set(ms["ranked"]) | set(ms["final"]):
                r = t in self.intra and levels.study_day(self.intra[t].on(day), [b for b in self.daily[t] if b["date"] < day])
                if r:
                    rows.append({"date": day, "ticker": t, **r})

    loaded = load_all(a.data)      # once: two copies do not fit in a runner's memory
    base = replay(a, Watch, loaded)
    base.intra = None
    test = replay(a, loaded=loaded, mode="oldhigh")
    os.makedirs(a.out, exist_ok=True)
    stats.write_csv(os.path.join(a.out, "oldhigh_trades.csv"), test.trades)
    with open(os.path.join(a.out, "summary.json"), "w") as f:
        json.dump({"summary": stats.summary(test.trades), "setup": runinfo.setup(a.start, a.end, load_caps(), test.live)}, f, indent=1)
    md = levels.report(rows, a.start, a.end) + "\n" + levels.compare(base.trades, test.trades, a.start, a.end)
    with open(os.path.join(a.out, "levels.md"), "w") as f:
        f.write(md)
    print(md)


def main(argv=None):
    p = argparse.ArgumentParser(prog="tjlbt")
    sub = p.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("--data", required=True)
    f.add_argument("--start", required=True, help="first 5m date (daily bars start 420 days earlier)")
    f.add_argument("--end", required=True, help="last date, or auto = four days ago")
    r = sub.add_parser("run")
    r.add_argument("--data", required=True)
    r.add_argument("--start", required=True)
    r.add_argument("--end", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--trigger", nargs="+", default=["pmh"], choices=["pmh", "or15", "confirm", "confirmwick", "pmlshort", "reject", "twoway",
                                                                     "novolume", "dayonly", "asof"],
                   help="pmh = the bot's rules, following the live bot's whole day (tjlbt/livesim.py); dayonly = the same in "
                        "the first replay, the baseline of the finished confirm and short comparisons; or15 = 15-min opening range high as the trigger, A from 9:45; "
                        "confirm = confirm-or-reverse on the candle after the breakout (long or short); "
                        "confirmwick = the same, short stop at the next candle's high; pmlshort = the rules "
                        "mirrored into a short below the premarket low; reject / twoway = short a rejection at the buy line, "
                        "alone / with the bot's buys (tjlbt/shortside.py); "
                        "novolume = the bot's rules without the volume condition")
    r.add_argument("--book", help="tjl-state runs/tjl-bot/book.json, for the paper comparison")
    r.add_argument("--news", help="JSON file with the headline verdicts (livesim.Catalysts); missing ones need the paper keys")
    r.add_argument("--vix", help="Cboe VIX_History.csv (tjlbt/vix.py)")
    r.add_argument("--vix-max", type=float, help="with --vix: skip days whose prior VIX close is above this")
    r.add_argument("--asof", help="with --trigger asof: the folder of `asof` below")
    af = sub.add_parser("asof", help="rebuild each past day's stock list as known then, and check it (tjlbt/asof.py)")
    af.add_argument("--data", required=True)
    af.add_argument("--out", required=True)
    v = sub.add_parser("vixcompare", help="bot's rules vs the VIX skip-day run, by VIX level (tjlbt/vix.py)")
    v.add_argument("--vix", required=True)
    v.add_argument("--vix-max", type=float, required=True)
    v.add_argument("--base", required=True, help="trades.csv of the bot's rules")
    v.add_argument("--test", required=True, help="trades.csv of the skip-day run")
    v.add_argument("--start", required=True)
    v.add_argument("--end", required=True)
    v.add_argument("--out", required=True)
    c = sub.add_parser("confirmcompare", help="bot's rules vs the confirm-or-reverse run (tjlbt/confirm.py)")
    c.add_argument("--base", required=True)
    c.add_argument("--test", required=True)
    c.add_argument("--start", required=True)
    c.add_argument("--end", required=True)
    c.add_argument("--out", required=True)
    sc = sub.add_parser("shortcompare", help="bot's rules vs the mirrored short (tjlbt/shortside.py)")
    for k in ("--base", "--test", "--start", "--end", "--out"):
        sc.add_argument(k, required=True)
    sc.add_argument("--borrow", help="output of shortcheck")
    sc.add_argument("--both", help="trades.csv of twoway: --test is then the reject run")
    k = sub.add_parser("shortcheck", help="may the paper account short, and which names can be borrowed (read-only)")
    k.add_argument("--out", required=True)
    d = sub.add_parser("day", help="one past day through the bot's own code (tjlbt/dayrun.py)")
    d.add_argument("--date", required=True)
    d.add_argument("--state", required=True, help="dir with caps.json, earnings.json, runs/tjl-bot/book.json")
    d.add_argument("--out", required=True)
    u = sub.add_parser("universe", help="rank US stocks by dollar volume, for the stock list (tjlbt/universe.py)")
    u.add_argument("--out", required=True)
    u.add_argument("--top", type=int, default=800)
    lv = sub.add_parser("levels", help="old highs above the buy line, one fixed check (tjlbt/levels.py)")
    for x in ("--data", "--start", "--end", "--out"):
        lv.add_argument(x, required=True)
    lc = sub.add_parser("livecheck", help="the replay next to what the live bot did, day by day (tjlbt/livecheck.py)")
    for x in ("--data", "--state", "--start", "--end", "--out"):
        lc.add_argument(x, required=True)
    lc.add_argument("--news")
    wk = sub.add_parser("weekcheck", help="add the last week to the live-against-replay log on tjl-state")
    wk.add_argument("--state", required=True)
    wk.add_argument("--data")
    wk.add_argument("--news")
    pl = sub.add_parser("plan", help="stop a run whose test was not written down first (tjlbt/plans.py)")
    pl.add_argument("--table", action="store_true", help="only write tests.md again after an edit of tests.json")
    pl.add_argument("--effect", type=float, help="only say how many trades it takes to see a gain of this many R a trade")
    for x in ("--test", "--mode", "--trigger", "--vix-max", "--start", "--end"):
        pl.add_argument(x, default="")
    so = sub.add_parser("score", help="compare a planned test with the baseline and write its result into the log")
    for x in ("--test", "--trades", "--out"):
        so.add_argument(x, required=True)
    so.add_argument("--dest", default="baseline", help="for a new baseline: the folder it replaces")
    a = p.parse_args(argv)
    {"fetch": cmd_fetch, "run": cmd_run, "day": cmd_day, "vixcompare": cmd_vixcompare,
     "confirmcompare": cmd_confirmcompare, "universe": cmd_universe, "levels": cmd_levels,
     "shortcompare": cmd_shortcompare, "shortcheck": cmd_shortcheck, "livecheck": cmd_livecheck,
     "asof": cmd_asof, "plan": cmd_plan, "score": cmd_score, "weekcheck": cmd_weekcheck}[a.cmd](a)


def cmd_livecheck(a):
    from . import livecheck
    book, live = livecheck.load(a.state, a.start, a.end)
    rp = replay(a, names_on=livecheck.names_on, mode="pmh", ab_last=livecheck.ab_last(book, a.start))
    md = livecheck.report(rp, book, live, a.start, a.end)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w") as f:
        f.write(md + "\n")
    print(md)


def cmd_weekcheck(a):
    """Add the days since the last check to the live-against-replay log. Without --data: only tell the workflow which days."""
    from . import livecheck
    log = livecheck.read_log(a.state)
    span = livecheck.span(log, livecheck.today())
    print("days to add:", " to ".join(span) if span else "none")
    if not a.data:
        if span and os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                f.write(f"end={span[1]}\n")
        return
    if not span:
        return
    a.start, a.end = span
    book, live = livecheck.load(a.state, *span)
    rp = replay(a, names_on=livecheck.names_on, mode="pmh", ab_last=livecheck.ab_last(book, a.start))
    print(livecheck.write_log(a.state, log, livecheck.day_rows(rp, book, live, *span)))


def cmd_vixcompare(a):
    from . import vix as V
    runinfo.check(a.base, a.test)
    md = V.compare(a.base, a.test, V.load(a.vix), a.vix_max, a.start, a.end)
    with open(a.out, "w") as f:
        f.write(md + "\n")
    print(md)


def cmd_confirmcompare(a):
    from . import confirm
    runinfo.check(a.base, a.test)
    md = confirm.compare(a.base, a.test, a.start, a.end)
    with open(a.out, "w") as f:
        f.write(md + "\n")
    print(md)


def cmd_shortcompare(a):
    from . import shortside
    runinfo.check(a.base, *filter(None, (a.test, a.both)))
    borrow = None
    if a.borrow:
        with open(a.borrow) as f:
            borrow = json.load(f)
    md = (shortside.compare_twoway(a.base, a.test, a.both, a.start, a.end) if a.both
          else shortside.compare(a.base, a.test, a.start, a.end, borrow))
    with open(a.out, "w") as f:
        f.write(md + "\n")
    print(md)


def cmd_shortcheck(a):
    from tjlbot.broker import Alpaca
    from . import shortside
    r = shortside.account_check(Alpaca())
    with open(a.out, "w") as f:
        json.dump(r, f, indent=1)
    print(json.dumps(r))


def cmd_universe(a):
    from tjlbot.broker import Alpaca
    from . import universe
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    universe.build(Alpaca(), a.out, a.top)


def cmd_day(a):
    from tjlbot.broker import Alpaca
    from . import dayrun
    print(dayrun.run(Alpaca(), dt.date.fromisoformat(a.date), a.state, a.out))


if __name__ == "__main__":
    main()

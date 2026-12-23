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

from . import data, stats
from .replay import Replay

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def cmd_fetch(a):
    from tjlbot.broker import Alpaca
    api = Alpaca()
    syms = sorted(set(C.UNIVERSE) | set(S.ETFS))
    d0 = dt.date.fromisoformat(a.start)
    data.fetch(api, a.data, syms, "1Day", (d0 - dt.timedelta(days=420)).isoformat(), a.end)
    data.fetch(api, a.data, sorted(C.UNIVERSE), "5Min", a.start, a.end)


def load_all(root):
    syms = sorted(set(C.UNIVERSE) | set(S.ETFS))
    daily = {s: data.load(root, "1Day", s) for s in syms}
    intra = {s: data.load(root, "5Min", s) for s in C.UNIVERSE}
    return {s: b for s, b in daily.items() if b}, {s: b for s, b in intra.items() if b}


def replay(a, cls=Replay, loaded=None):
    daily, intra = loaded or load_all(a.data)
    with open(os.path.join(HERE, "tjlbot", "caps.json")) as f:
        caps = json.load(f)
    caps = caps.get("caps", caps)
    vix = None
    if getattr(a, "vix", None):
        from . import vix as V
        vix = V.load(a.vix)
    rp = cls(daily, intra, caps, trigger_mode=getattr(a, "trigger", "pmh"), vix=vix, vix_max=getattr(a, "vix_max", None))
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
    return rp, intra


def cmd_run(a):
    rp, intra = replay(a)
    book = None
    if a.book:
        with open(a.book) as f:
            book = json.load(f)
    os.makedirs(a.out, exist_ok=True)
    stats.write_csv(os.path.join(a.out, "trades.csv"), rp.trades)
    with open(os.path.join(a.out, "days.jsonl"), "w") as f:
        for r in rp.days:
            f.write(json.dumps(r, default=str) + "\n")
    from .report import report
    md, summ = report(rp, a.start, a.end, intra, book)
    with open(os.path.join(a.out, "summary.json"), "w") as f:
        json.dump(summ, f, indent=1, default=str)
    with open(os.path.join(a.out, "report.md"), "w") as f:
        f.write(md + "\n")
    print(md)


def cmd_levels(a):
    """tjlbt/levels.py on every stock-day the morning rules ranked, then the replay with and without waiting for the old high."""
    from . import levels
    rows = []

    class Watch(Replay):
        def _intraday(self, day, ms, final, hist, rec):
            for t in set(ms["ranked"]) | set(final):
                r = t in self.intra and levels.study_day(self.intra[t].on(day), [b for b in self.daily[t] if b["date"] < day])
                if r:
                    rows.append({"date": day, "ticker": t, **r})
            super()._intraday(day, ms, final, hist, rec)

    loaded = load_all(a.data)      # once: two copies do not fit in a runner's memory
    base, _ = replay(a, Watch, loaded)
    base.intra = None
    a.trigger = "oldhigh"
    test, _ = replay(a, loaded=loaded)
    os.makedirs(a.out, exist_ok=True)
    stats.write_csv(os.path.join(a.out, "oldhigh_trades.csv"), test.trades)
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
    f.add_argument("--end", required=True)
    r = sub.add_parser("run")
    r.add_argument("--data", required=True)
    r.add_argument("--start", required=True)
    r.add_argument("--end", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--trigger", default="pmh", choices=["pmh", "or15", "confirm", "confirmwick"],
                   help="pmh = the bot's rules; or15 = 15-min opening range high as the trigger, A from 9:45; "
                        "confirm = confirm-or-reverse on the candle after the breakout (long or short); "
                        "confirmwick = the same, short stop at the next candle's high")
    r.add_argument("--book", help="tjl-state runs/tjl-bot/book.json, for the paper comparison")
    r.add_argument("--vix", help="Cboe VIX_History.csv (tjlbt/vix.py)")
    r.add_argument("--vix-max", type=float, help="with --vix: skip days whose prior VIX close is above this")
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
    a = p.parse_args(argv)
    {"fetch": cmd_fetch, "run": cmd_run, "day": cmd_day, "vixcompare": cmd_vixcompare,
     "confirmcompare": cmd_confirmcompare, "universe": cmd_universe, "levels": cmd_levels}[a.cmd](a)


def cmd_vixcompare(a):
    from . import vix as V
    md = V.compare(a.base, a.test, V.load(a.vix), a.vix_max, a.start, a.end)
    with open(a.out, "w") as f:
        f.write(md + "\n")
    print(md)


def cmd_confirmcompare(a):
    from . import confirm
    md = confirm.compare(a.base, a.test, a.start, a.end)
    with open(a.out, "w") as f:
        f.write(md + "\n")
    print(md)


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

"""Backtest CLI.

  python3 -m tjlbt fetch --data DIR --start 2023-11-01 --end 2026-12-08     (needs ALPACA_KEY_ID / ALPACA_SECRET_KEY)
  python3 -m tjlbt run --data DIR --start 2024-02-01 --end 2026-12-08 --out DIR [--book book.json]

  python3 -m tjlbt entries --data DIR --start 2024-02-01 --end 2026-12-08 --out DIR   (entry-signal study)
  python3 -m tjlbt swing --data DIR --start 2016-01-01 --end 2026-12-08 --out DIR     (swing-strategy study, numpy+pandas)
  python3 -m tjlbt earnings --data DIR --start 2016-01-01 --end 2026-12-08 --out DIR  (earnings-drift study, SEC data)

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


def replay(a):
    daily, intra = load_all(a.data)
    with open(os.path.join(HERE, "tjlbot", "caps.json")) as f:
        caps = json.load(f)
    caps = caps.get("caps", caps)
    rp = Replay(daily, intra, caps)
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


def cmd_exits(a):
    """Exit-rule study (tjlbt/exits.py) on the replay's entries; fetches 1m bars for the trade days first."""
    from . import exits
    rp, _intra = replay(a)
    if os.environ.get("ALPACA_KEY_ID"):
        from tjlbot.broker import Alpaca
        exits.fetch_1m(Alpaca(), a.data, rp.trades)
    study = exits.run(rp.trades, a.data, rp.intra)
    s = stats.summary(rp.trades)
    base = (f"{s['n']} trades, {s['win_rate'] * 100:.0f}% wins, {s['expectancy_r']:+.3f}R a trade, "
            f"net ${s['total']:+,.0f}.") if s["n"] else "no trades."
    md, csv_ = exits.report(study, base)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "exits_report.md"), "w") as f:
        f.write(md + "\n")
    with open(os.path.join(a.out, "exits_variants.csv"), "w") as f:
        f.write(csv_)
    print(md)


def cmd_entries(a):
    """Entry-signal study on a broad point-in-time list (tjlbt/broad.py, tjlbt/entries.py)."""
    from . import broad, entries
    root = os.path.join(a.data, "broad")
    os.makedirs(root, exist_ok=True)
    d0 = dt.date.fromisoformat(a.start)
    api = None
    if os.environ.get("ALPACA_KEY_ID"):
        from tjlbot.broker import Alpaca
        api = Alpaca()
        syms = broad.fetch_assets(api, root)
        broad.fetch_daily(api, root, syms, (d0 - dt.timedelta(days=420)).isoformat(), a.end)
    daily = broad.Daily.load(root)
    print(f"daily table: {len(daily.cols)} symbols", file=sys.stderr)
    cands, spy200 = broad.candidates(daily, a.start, a.end)
    del daily
    with open(os.path.join(root, "candidates.json"), "w") as f:
        json.dump(cands, f)
    if api:
        broad.fetch_5m(api, root, cands)
    trades = entries.collect(root, cands, spy200, a.start, a.end)
    vs = entries.variants(trades)
    n_c = sum(len(v) for v in cands.values())
    meta = (f"{len(cands)} trading days {a.start} to {a.end}; {n_c} candidate stock-days "
            f"({n_c / max(len(cands), 1):.0f} a day on average, {len({r[0] for v in cands.values() for r in v})} "
            f"different stocks); {len(trades)} trade rows over {len(entries.FAMILIES)} entry families.")
    md, csv_ = entries.report(trades, vs, meta)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "entries_report.md"), "w") as f:
        f.write(md + "\n")
    with open(os.path.join(a.out, "entries_variants.csv"), "w") as f:
        f.write(csv_)
    entries.write_trades(os.path.join(a.out, "entries_trades.csv.gz"), trades)
    print(md)


def cmd_swing(a):
    """Swing-strategy study on daily bars of all liquid US stocks (tjlbt/swing.py); fetches when keys are set."""
    from . import swing
    root = os.path.join(a.data, "swing")
    os.makedirs(root, exist_ok=True)
    if os.environ.get("ALPACA_KEY_ID"):
        from tjlbot.broker import Alpaca
        swing.fetch(Alpaca(), root, a.start, a.end)
    if a.momentum:
        print(swing.momentum_account(root, a.out))
    else:
        print(swing.run(root, a.out))


def cmd_earnings(a):
    """Earnings-drift study (tjlbt/earnings.py): swing daily bars + free SEC earnings dates and EPS."""
    from . import earnings, swing
    root = os.path.join(a.data, "swing")
    ed = os.path.join(a.data, "edgar")
    os.makedirs(root, exist_ok=True)
    if os.environ.get("ALPACA_KEY_ID"):
        from tjlbot.broker import Alpaca
        api = Alpaca()
        swing.fetch(api, root, a.start, a.end)
        earnings.fetch_names(api, root)
    earnings.fetch_edgar(ed)
    print(earnings.run(root, ed, a.out))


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
    r.add_argument("--book", help="tjl-state runs/tjl-bot/book.json, for the paper comparison")
    x = sub.add_parser("exits", help="exit-rule study on the replay's entries (fetches 1m bars when keys are set)")
    x.add_argument("--data", required=True)
    x.add_argument("--start", required=True)
    x.add_argument("--end", required=True)
    x.add_argument("--out", required=True)
    e = sub.add_parser("entries", help="entry-signal study on a broad point-in-time list (fetches when keys are set)")
    e.add_argument("--data", required=True)
    e.add_argument("--start", required=True)
    e.add_argument("--end", required=True)
    e.add_argument("--out", required=True)
    w = sub.add_parser("swing", help="swing-strategy study on daily bars (fetches when keys are set)")
    w.add_argument("--data", required=True)
    w.add_argument("--start", required=True, help="first daily bar to fetch (stats start a year later)")
    w.add_argument("--end", required=True)
    w.add_argument("--out", required=True)
    w.add_argument("--momentum", action="store_true", help="only the momentum-as-an-account test")
    g = sub.add_parser("earnings", help="earnings-drift study on daily bars + free SEC data (fetches when keys are set)")
    g.add_argument("--data", required=True)
    g.add_argument("--start", required=True, help="first daily bar to fetch (stats start a year later)")
    g.add_argument("--end", required=True)
    g.add_argument("--out", required=True)
    a = p.parse_args(argv)
    {"fetch": cmd_fetch, "run": cmd_run, "exits": cmd_exits, "entries": cmd_entries, "swing": cmd_swing,
     "earnings": cmd_earnings}[a.cmd](a)


if __name__ == "__main__":
    main()

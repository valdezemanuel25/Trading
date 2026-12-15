"""python3 -m tjlbot auto   [--state DIR] [--no-sync]   one scheduled job (GitHub Actions)
   python3 -m tjlbot status [--state DIR]               account, positions, today's plan
   python3 -m tjlbot preflight [--state DIR]            read-only check of the account and every data call
   python3 -m tjlbot smoke [--state DIR] [--symbol SPY] [--qty 3]
        a tiny real paper round trip through the bot's order code (tjlbot/smoke.py); refuses unless it is safe.
        Both exit 1 on FAIL or REFUSED and write runs/tjl-bot/checks/<date>-<HHMM>-<mode>.md under DIR.
   python3 -m tjlbot crosscheck --state DIR --date D --snapshot F [F ...] --pre F [F ...]
        compare the bot's 9:15 scan with Webull data (saved get_stock_snapshot / get_stock_bars M5 PRE results);
        writes runs/tjl-bot/<D>/crosscheck.md and .json under DIR. Needs no Alpaca keys.
   python3 -m tjlbot missed --state DIR --date D --bars F [F ...]
        the daily missed-trades log (tjlbot/missed.py) from saved Webull get_stock_bars M5 PRE,RTH results: writes
        runs/tjl-bot/<D>/missed.md and .json and updates runs/tjl-bot/missed-log.jsonl and missed-summary.md.
        Also refreshes that week's summary.
   python3 -m tjlbot weekly --state DIR [--date D]
        week-to-date summary (tjlbot/weekly.py) of trades taken, missed trades and problems, from files already on
        tjl-state: writes runs/tjl-bot/weekly/<Monday>.md under DIR. Needs no keys.
"""
import argparse
import json
import os


def main(argv=None):
    p = argparse.ArgumentParser(prog="tjlbot")
    p.add_argument("cmd", choices=["auto", "status", "crosscheck", "missed", "preflight", "smoke", "weekly"])
    p.add_argument("--state", default=os.environ.get("TJL_STATE_DIR", "state"))
    p.add_argument("--no-sync", action="store_true")
    p.add_argument("--date")
    p.add_argument("--snapshot", nargs="*", default=[])
    p.add_argument("--pre", nargs="*", default=[])
    p.add_argument("--bars", nargs="*", default=[])
    p.add_argument("--symbol", default=None, help="smoke/preflight symbol (default SPY)")
    p.add_argument("--qty", type=int, default=None, help="smoke shares (default 3)")
    a = p.parse_args(argv)
    if a.cmd == "crosscheck":
        from tjl.webull import load_bars, load_snapshot
        from . import crosscheck
        day_dir = os.path.join(a.state, "runs", "tjl-bot", a.date)
        st = crosscheck.run(day_dir, load_snapshot(a.snapshot) if a.snapshot else {},
                            load_bars(a.pre) if a.pre else {}, a.date)
        md = crosscheck.report(st)
        os.makedirs(day_dir, exist_ok=True)
        with open(os.path.join(day_dir, "crosscheck.json"), "w") as f:
            json.dump(st, f, indent=1, default=str)
        with open(os.path.join(day_dir, "crosscheck.md"), "w") as f:
            f.write(md + "\n")
        print(md)
        return

    if a.cmd == "missed":
        from tjl.webull import load_bars
        from . import missed
        root = os.path.join(a.state, "runs", "tjl-bot")
        day_dir = os.path.join(root, a.date)
        st = missed.run(day_dir, load_bars(a.bars), a.date)
        md = missed.report(st)
        os.makedirs(day_dir, exist_ok=True)
        with open(os.path.join(day_dir, "missed.json"), "w") as f:
            json.dump(st, f, indent=1, default=str)
        with open(os.path.join(day_dir, "missed.md"), "w") as f:
            f.write(md + "\n")
        missed.update_log(root, st)
        from . import weekly
        weekly.write(root, a.date)
        print(md)
        return

    if a.cmd == "weekly":
        import datetime as dt
        from tjl.webull import ET
        from . import weekly
        path, md = weekly.write(os.path.join(a.state, "runs", "tjl-bot"), a.date or dt.datetime.now(ET).date())
        print(md)
        return

    from . import alerts, broker, market
    notify = alerts.Telegram()
    if a.cmd in ("preflight", "smoke"):
        from . import smoke
        api = broker.Alpaca()
        mk = market.Market(api)
        kw = {k: v for k, v in (("symbol", a.symbol), ("qty", a.qty)) if v is not None}
        if a.cmd == "preflight":
            kw.pop("qty", None)
            res = smoke.run_preflight(api, mk, a.state, clock=None, **kw)
        else:
            res = smoke.run_smoke(api, mk, a.state, clock=None, **kw)
        verdict = "REFUSED" if res["refused"] else ("PASS" if res["ok"] else "FAIL")
        bad = [f"{r['step']}: {r['detail'][:200]}" for r in res["steps"] if r["result"] in ("FAIL", "REFUSED", "WARN")]
        notify(f"{'✅' if verdict == 'PASS' else '❌'} tjl-bot {a.cmd}: {verdict}" + "".join(f"\n- {b}" for b in bad))
        raise SystemExit(0 if res["ok"] else 1)

    from .engine import Bot
    from .sync import GitSync
    api = broker.Alpaca()
    bot = Bot(api, market.Market(api), a.state, sync=None if a.no_sync else GitSync(a.state),
              notify=notify if notify.enabled else None)
    if a.cmd == "auto":
        bot.auto()
    else:
        acct = api.account()
        print(json.dumps({"equity": acct["equity"], "last_equity": acct["last_equity"],
                          "positions": [(x["symbol"], x["qty"], x["unrealized_pl"]) for x in api.positions()],
                          "day": bot.daily, "open_trades": [t["id"] for t in bot.trades("open")]}, indent=1, default=str))


if __name__ == "__main__":
    main()

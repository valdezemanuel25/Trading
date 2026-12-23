"""Weekly summary: trades taken, missed trades and problems, Monday to Friday of one week.

Built only from files the bot and the 16:37 task already write on tjl-state (book.json, <date>/day.json,
<date>/events.jsonl, missed-log.jsonl), so it adds no data calls and no rules. Rewritten week-to-date by the bot's
end-of-day report and again by `tjlbot missed`, so Friday's final version includes Friday's missed trades.
Output: runs/tjl-bot/weekly/<Monday>.md. Data only: no rule changes come from it.
"""
import datetime as dt
import json
import os

from tjl import sessions

from . import report, shortwatch

DIR = "weekly"


def _load(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _events(day_dir):
    try:
        with open(os.path.join(day_dir, "events.jsonl")) as f:
            return [json.loads(x) for x in f if x.strip()]
    except (OSError, ValueError):
        return []


def week_days(day):
    """The week's trading days, Monday up to and including `day`."""
    day = day if isinstance(day, dt.date) else dt.date.fromisoformat(day)
    mon = day - dt.timedelta(days=day.weekday())
    return mon, [mon + dt.timedelta(days=i) for i in range(day.weekday() + 1)
                 if sessions.is_trading_day(mon + dt.timedelta(days=i))]


def build(root, day):
    mon, days = week_days(day)
    fri = mon + dt.timedelta(days=4)
    iso = [d.isoformat() for d in days]
    out = [f"# TJL bot: week of {mon.isoformat()} to {fri.isoformat()}",
           f"Trading days so far: {len(days)} ({', '.join(d.strftime('%a %m-%d') for d in days) or 'none'}). "
           "Data only: no rule changes come from this summary.", ""]

    # ---- trades taken
    book = _load(os.path.join(root, "book.json"), {"trades": {}})
    trades = sorted((t for t in book["trades"].values() if t["date"] in iso and t["status"] != "failed"),
                    key=lambda t: t["id"])
    out.append("## Trades taken")
    if not trades:
        out.append("None this week.")
    else:
        out += ["| Date | Ticker | Ver | Grade | Result | Exit | Rule deviations |", "|---|---|---|---|---|---|---|"]
        for t in trades:
            if t.get("pnl") is not None and t.get("risk_actual"):
                res = f"${t['pnl']:+,.2f} ({t['pnl'] / t['risk_actual']:+.2f}R)"
            else:
                res = t["status"].upper()
            out.append(f"| {t['date']} | {t['ticker']} | {t['version']} | {t['grade']} | {res} | "
                       f"{t.get('exit_reason') or '-'} | {len(t.get('deviations') or [])} |")
        closed = [t for t in trades if t.get("pnl") is not None and t.get("risk_actual")]
        if closed:
            rs = [t["pnl"] / t["risk_actual"] for t in closed]
            out.append(f"\nClosed: {len(closed)}, won {sum(r > 0 for r in rs)}, net ${sum(t['pnl'] for t in closed):+,.2f} "
                       f"({sum(rs):+.2f}R). Followed the rules: "
                       f"{sum(not t.get('deviations') for t in trades)} of {len(trades)}.")
    names = {d: (_load(os.path.join(root, d, "day.json"), {}) or {}).get("final") or [] for d in iso}
    out.append("Names flagged: " + ("; ".join(f"{d[5:]} {', '.join(n)}" for d, n in names.items() if n) or "none") + ".")

    # ---- missed trades
    out += ["", "## Missed trades (bar simulation, version A unless only B broke out)"]
    try:
        with open(os.path.join(root, "missed-log.jsonl")) as f:
            log = [x for x in (json.loads(s) for s in f if s.strip()) if x["date"] in iso]
    except (OSError, ValueError):
        log = []
    logged = sorted({x["date"] for x in log})
    best = lambda x: max((x[v]["r"] for v in ("A", "B") if x.get(v)), default=0)   # noqa: E731
    missed = sorted((x for x in log if x["stage"] != "traded" and best(x) > 0), key=lambda x: -best(x))
    sum_a = sum(x["A"]["r"] for x in log if x.get("A"))
    out.append(f"Days logged: {len(logged)} of {len(days)}. Breakouts under the bot's rule: {len(log)}; profitable and "
               f"not traded: {len(missed)}. All breakouts together: {sum_a:+.2f}R (A).")
    if missed:
        out += ["", "| Date | Ticker | Best R | Excluded by |", "|---|---|---|---|"]
        out += [f"| {x['date']} | {x['ticker']} | {best(x):+.2f}R | {x['why'][:120]} |" for x in missed[:5]]
    gone = [d for d in iso if d not in logged]
    if gone:
        out.append(f"No missed-trades log for: {', '.join(gone)} (the 16:37 task writes it).")

    # ---- rejection shorts (log only)
    out += ["", "## Rejection shorts tracked (no orders)", shortwatch.line(shortwatch.read(root), iso)]

    # ---- problems
    out += ["", "## Problems"]
    issues = []
    for d in iso:
        dd = os.path.join(root, d)
        if not os.path.isdir(dd):
            issues.append(f"{d}: no bot files at all (the job never ran or never pushed).")
            continue
        issues += [f"{d}: {x}" for x in report.problems(_events(dd))]
        if not (_load(os.path.join(dd, "day.json"), {}) or {}).get("eod_done"):
            issues.append(f"{d}: no end-of-day report.")
    out += [f"- {x}" for x in issues] if issues else ["None logged."]
    return "\n".join(out)


def write(root, day):
    mon, _ = week_days(day)
    os.makedirs(os.path.join(root, DIR), exist_ok=True)
    path = os.path.join(root, DIR, f"{mon.isoformat()}.md")
    md = build(root, day)
    with open(path, "w") as f:
        f.write(md + "\n")
    return path, md

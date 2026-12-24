"""How closely the replay follows the live bot: the same days side by side, from the bot's own logs on tjl-state.

The stock list is the one the bot had on each day: 75 names until 2026-12-17, 311 since 2026-12-18. Market caps are
today's. The re-check started on 2026-12-14, so earlier days are not comparable.

Every Saturday `weekcheck` (tjl-live-vs-replay.yml) adds the week to runs/tjl-bot/replay-log.jsonl on tjl-state, one line a
day, and writes replay-check.md from it. A logged day is never replayed again: later rules must not be held against it."""
import datetime as dt
import json
import os
import statistics

from tjl import config as C
from tjl import sessions
from tjl.webull import ET

ALL_NAMES_FROM = "2026-12-18"
LOG_FROM = "2026-12-14"
ENOUGH = 30                      # matching trades before the replay is trusted much
# A pair matches when stock, version and exit reason are the same and these are within: (set on 2026-12-24, before the log)
MAX_ENTRY_PCT, MAX_ENTRY_MIN, MAX_R = 0.3, 10, 0.10


def names_on(day):
    return C.CORE if day.isoformat() < ALL_NAMES_FROM else C.UNIVERSE


def load(state, start, end):
    root = os.path.join(state, "runs", "tjl-bot")
    with open(os.path.join(root, "book.json")) as f:
        book = json.load(f)
    live = {}
    for d in sorted(os.listdir(root)):
        p = os.path.join(root, d, "events.jsonl")
        if not start <= d <= end or not os.path.exists(p):
            continue
        with open(p) as f:
            events = [json.loads(x) for x in f if x.strip()]
        plan = next((e for e in events if e["kind"] == "plan" and "final" in e), None)
        if not plan:
            continue
        names = {t: "9:15" for t in plan["final"]}
        for e in events:
            if e["kind"] == "recheck":
                names.update({t: e["rows"][t]["time"] for t in e["added"]})
        live[d] = names
    return book, live


def ab_last(book, start):
    """The version of the last paired trade before the first day, so A and B alternate from the same point."""
    old = [t for t in book["trades"].values() if t["date"] < start and t.get("shadow") and t.get("status") == "closed"]
    return max(old, key=lambda t: t["entry_time"])["version"] if old else None


def _min(hhmm):
    return int(hhmm[:2]) * 60 + int(hhmm[3:5])


def pair(x, y):
    """One live trade (book.json) next to the replay's trade of the same stock and day; either may be None."""
    row = {"ticker": (x or y)["ticker"], "live": x and _live_trade(x), "replay": y and _sim_trade(y)}
    if not (x and y):
        return {**row, "match": False, "why": "only the live bot traded it" if x else "only the replay traded it"}
    live_r, r = x["pnl"] / x["risk_actual"], y["r"]
    pct = (y["entry"] / x["fill"] - 1) * 100
    late = _min(y["entry_time"]) - _min(x["entry_time"][11:16])
    why = [f"version {x['version']} vs {y['version']}"] if x["version"] != y["version"] else []
    if abs(pct) > MAX_ENTRY_PCT:
        why.append(f"entry price {pct:+.2f}%")
    if abs(late) > MAX_ENTRY_MIN:
        why.append(f"entry {late:+d} min")
    if x.get("exit_reason") != y["exit_reason"]:
        why.append(f"exit {x.get('exit_reason')} vs {y['exit_reason']}")
    if abs(r - live_r) > MAX_R:
        why.append("result")
    return {**row, "live_r": round(live_r, 3), "replay_r": round(r, 3), "match": not why, "why": ", ".join(why)}


def day_rows(rp, book, live, start, end):
    """One log line for every day on which the live bot had a plan."""
    days, out = {d["date"]: d for d in rp.days}, []
    for d in sorted(live):
        if not start <= d <= end:
            continue
        rec = days.get(d) or {"error": "not replayed"}
        x = {t["ticker"]: t for t in book["trades"].values() if t["date"] == d and t.get("status") == "closed"}
        y = {t["ticker"]: t for t in rp.trades if t["date"] == d}
        row = {"date": d, "live_names": list(live[d]), "replay_names": list(rec.get("final", [])),
               "trades": [pair(x.get(t), y.get(t)) for t in sorted(set(x) | set(y))]}
        still = [t["ticker"] for t in book["trades"].values() if t["date"] == d and t.get("status") not in ("closed", "failed")]
        out.append({**row, **({"open": still} if still else {}), **({"error": rec["error"]} if "error" in rec else {})})
    return out


def trade_lines(rows):
    out = ["| Date | Stock | Live | Replay | Live R | Replay R | Same? |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        for t in r["trades"]:
            a, b = (f"{t[k]:+.2f}" if k in t else "-" for k in ("live_r", "replay_r"))
            out.append(f"| {r['date']} | {t['ticker']} | {t['live'] or '-'} | {t['replay'] or '-'} | {a} | {b} | "
                       f"{'yes' if t['match'] else 'NO: ' + t['why']} |")
    return out if len(out) > 2 else ["No trades."]


def summary_lines(rows):
    trades = [t for r in rows for t in r["trades"]]
    both = [t for t in trades if "live_r" in t]
    ok, n_live = sum(t["match"] for t in trades), sum(t["live"] is not None for t in trades)
    names = [(set(r["live_names"]), set(r["replay_names"])) for r in rows]
    out = [f"**{ok} of {n_live} live trades match.** {ok} of the {ENOUGH} matches wanted before the replay is trusted much.", "",
           f"- Traded only by the live bot: {sum(t['replay'] is None for t in trades)}; only by the replay: "
           f"{sum(t['live'] is None for t in trades)}."]
    from . import plans
    need = round(plans.needed(plans.SMALLEST, plans.SPREAD), -1)
    out.append(f"- This says whether the bot does what its rules say, not whether it makes money: a profit of {plans.SMALLEST:.2f}R a "
               f"trade needs about {need} live trades to show, and there are {n_live}.")
    if both:
        d = statistics.mean(t["replay_r"] - t["live_r"] for t in both)
        out.append(f"- On the {len(both)} trades both took, the replay's result is {abs(d):.3f}R a trade "
                   f"{'better than' if d > 0 else 'worse than' if d < 0 else 'different from'} the live one. Better means it exaggerates.")
    out.append(f"- Stocks flagged by the live bot: {sum(len(a) for a, _ in names)}; the replay flagged "
               f"{sum(len(a & b) for a, b in names)} of them and {sum(len(b - a) for a, b in names)} others.")
    out += [f"- {r['date']}: the replay failed ({r['error']})." for r in rows if "error" in r]
    out += [f"- {r['date']}: {', '.join(r['open'])} was still open and is not compared." for r in rows if r.get("open")]
    return out


def read_log(state):
    p = os.path.join(state, "runs", "tjl-bot", "replay-log.jsonl")
    if not os.path.exists(p):
        return []
    with open(p) as f:
        return [json.loads(x) for x in f if x.strip()]


def span(log, today):
    """The days to add: after the last logged one, up to the last trading day before today. None when up to date."""
    start = (dt.date.fromisoformat(log[-1]["date"]) + dt.timedelta(days=1)).isoformat() if log else LOG_FROM
    end = sessions.prev_trading_day(today).isoformat()
    return (start, end) if start <= end else None


def write_log(state, log, new):
    rows, root = log + new, os.path.join(state, "runs", "tjl-bot")
    with open(os.path.join(root, "replay-log.jsonl"), "w") as f:
        f.writelines(json.dumps(r) + "\n" for r in rows)
    md = [f"# Live trades next to the replay, {rows[0]['date']} to {rows[-1]['date']}", "",
          "Does the replay on past prices trade like the live bot? Added every Saturday (tjlbt/livecheck.py). A trade matches "
          f"when stock, version and exit are the same, the entry is within {MAX_ENTRY_PCT}% and {MAX_ENTRY_MIN} minutes, and the "
          f"result within {MAX_R:.2f}R.", "", *summary_lines(rows), "", "## Every trade", "", *trade_lines(rows), ""]
    with open(os.path.join(root, "replay-check.md"), "w") as f:
        f.write("\n".join(md))
    return "\n".join(md)


def today():
    return dt.datetime.now(ET).date()


def report(rp, book, live, start, end):
    days = {d["date"]: d for d in rp.days}
    real = {}
    for t in book["trades"].values():
        if t.get("status") == "closed" and start <= t["date"] <= end:
            real.setdefault(t["date"], []).append(t)
    sim = {}
    for t in rp.trades:
        sim.setdefault(t["date"], []).append(t)
    out = [f"# Replay next to the live bot, {start} to {end}", "", "| Date | Live names | Replay names | Live trades | Replay trades |",
           "|---|---|---|---|---|"]
    n = hit = extra = t_live = t_hit = t_extra = 0
    for d in sorted(live):
        rec = days.get(d) or {}
        a, b = live[d], {t: (rec.get("rechecked") or {}).get(t, "9:15") for t in rec.get("final", [])}
        n, hit, extra = n + len(a), hit + len(set(a) & set(b)), extra + len(set(b) - set(a))
        x, y = real.get(d, []), sim.get(d, [])
        tx, ty = {t["ticker"] for t in x}, {t["ticker"] for t in y}
        t_live, t_hit, t_extra = t_live + len(tx), t_hit + len(tx & ty), t_extra + len(ty - tx)
        out.append("| " + " | ".join([d, _names(a), _names(b), "; ".join(map(_live_trade, x)) or "-",
                                      "; ".join(map(_sim_trade, y)) or "-"]) + " |")
        if "error" in rec:
            out.append(f"| {d} | replay error: {rec['error']} | | | |")
    out += ["", *trade_lines(day_rows(rp, book, live, start, end)), "", f"Names the live bot flagged: {n}; the replay flagged {hit} of them and {extra} others.",
            f"Trades the live bot took: {t_live}; the replay took {t_hit} of them and {t_extra} others."]
    notes = [f"- {d['date']}: {x}" for d in rp.days for x in d.get("notes", [])]
    return "\n".join(out + (["", "Replay notes:", "", *notes] if notes else []))


def _names(x):
    return ", ".join(f"{t} ({at})" for t, at in x.items()) or "-"


def _live_trade(t):
    return (f"{t['ticker']} {t['version']} {t['entry_time'][11:16]} {t['qty']} @ {t['fill']:.2f}, stop {t['stop0']:.2f}, "
            f"{t.get('exit_reason')} {t['pnl']:+.2f}")


def _sim_trade(t):
    return (f"{t['ticker']} {t['version']} {t['entry_time']} {t['qty']} @ {t['entry']:.2f}, stop {t['stop']:.2f}, "
            f"{t['exit_reason']} {t['pnl']:+.2f}")

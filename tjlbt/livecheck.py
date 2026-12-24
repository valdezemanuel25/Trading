"""How closely the replay follows the live bot: the same days side by side, from the bot's own logs on tjl-state.

The stock list is the one the bot had on each day: 75 names until 2026-12-17, 311 since 2026-12-18. Market caps are
today's. The re-check started on 2026-12-14, so earlier days are not comparable."""
import json
import os

from tjl import config as C

ALL_NAMES_FROM = "2026-12-18"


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
    out += ["", f"Names the live bot flagged: {n}; the replay flagged {hit} of them and {extra} others.",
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

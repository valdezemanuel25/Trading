"""Forward log of the rejection short (user 2026-12-23: "Track shorts, no orders"). Nothing here places an order.

After the close, each name on the bot's own final list is checked for the short in tjl/rejection.py, and the result is
simulated on the day's consolidated 5m bars. One line per name goes to short-log.jsonl, totals to short-summary.md
(both under runs/tjl-bot/ on tjl-state). The replay of past days found no edge (docs/shorts.md); its later entries
looked better, seen only after the fact, so this log splits entries at exactly 10:00 ET from later ones.
The user reviews it at about REVIEW_AT shorts. No rule changes come from it before that.
"""
import datetime as dt
import json
import math
import os

from tjl import config as C
from tjl import rejection, sessions
from tjl.webull import minutes_et

from .market import et

LOG, SUMMARY = "short-log.jsonl", "short-summary.md"
FIRST_DAY = dt.date(2026, 12, 28)   # only days after the rule was fixed count: earlier ones were already looked at
LOOK_BACK = 14                      # calendar days: picks up a day whose report ran early or never ran
REVIEW_AT = 30


def _load(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def read(root):
    try:
        with open(os.path.join(root, LOG)) as f:
            return [json.loads(x) for x in f if x.strip()]
    except OSError:
        return []


def check(b5, day, start, risk):
    """The day's first rejection short on one name's bars, or None when there was none."""
    for m in range(start, rejection.END + 1, 5):
        sig = rejection.signal(b5, m, start)
        if not sig:
            continue
        entry, stop = sig["entry"], sig["line"]
        s, fee = rejection.simulate(b5, day, m, entry, stop)
        r = s["r_gross"] - fee
        return {"time": f"{m // 60:02d}:{m % 60:02d}", "entry": round(entry, 4), "stop": round(stop, 4),
                "r": round(r, 3), "usd": round(r * risk, 2), "mfe_r": round(s["mfe_r"], 2),
                "mae_r": round(s["mae_r"], 2), "exit": "Time 3:50" if s["final_reason"].startswith(("Carry", "Time"))
                else s["final_reason"], "exit_time": s["final_time"].strftime("%H:%M")}
    return None


def _start(row):
    """10:00, or the first full 5m bar after a 9:30-12:00 re-check put the name on the list."""
    added = (row.get("recheck") or {}).get("time")
    if not added:
        return rejection.START
    hh, mm = map(int, added.split(":"))
    return max(rejection.START, math.ceil((hh * 60 + mm) / 5) * 5)


def update(root, today, mk):
    """Log every name not logged yet on the days up to `today`, rewrite the summary; the report's one-line text."""
    lines = read(root)
    done = {(x["date"], x["ticker"]) for x in lines}
    first = max(FIRST_DAY, today - dt.timedelta(days=LOOK_BACK))
    for i in range((today - first).days + 1):
        day = first + dt.timedelta(days=i)
        plan = _load(os.path.join(root, day.isoformat(), "morning.json"))
        final = _load(os.path.join(root, day.isoformat(), "day.json")).get("final") or []   # catalyst traps are out
        names = [t for t in final if (day.isoformat(), t) not in done]
        if not names or sessions.is_half_day(day):
            continue
        risk = C.risk_for("Normal", plan.get("spy") or {})[0]
        bars = mk._get(names, "5Min", et(day, "04:00"), mk._sip_end(et(day, "16:00")))
        for t in names:
            b5 = [b for b in bars.get(t, []) if b["date"] == day]
            if not b5 or minutes_et(b5[-1]["t"]) < C.FLAT_BY - 1:
                continue        # the day's bars are not complete yet: the next report picks it up
            row = (plan.get("all_rows") or {}).get(t) or {}
            lines.append({"date": day.isoformat(), "ticker": t, "short": check(b5, day, _start(row), risk)})
    lines.sort(key=lambda x: (x["date"], x["ticker"]))
    if not lines:
        return None
    with open(os.path.join(root, LOG), "w") as f:
        f.writelines(json.dumps(x) + "\n" for x in lines)
    with open(os.path.join(root, SUMMARY), "w") as f:
        f.write(summary(lines) + "\n")
    return line(lines, [today.isoformat()])


def line(lines, dates):
    """One sentence for the given days, then the running total."""
    now = [x for x in lines if x["date"] in dates]
    shorts = [x for x in now if x["short"]]
    txt = ("; ".join(f"{x['ticker']} {x['date'][5:]} at {x['short']['time']} ET {x['short']['r']:+.2f}R "
                     f"(${x['short']['usd']:+.0f}), {x['short']['exit']}" for x in shorts)
           or ("no rejection on the watched names" if now else "no watched names logged"))
    every = [x["short"] for x in lines if x["short"]]
    return (f"{txt}. So far {len(every)} of {REVIEW_AT}: {sum(s['r'] for s in every):+.2f}R, "
            f"${sum(s['usd'] for s in every):+.0f}.")


def _row(name, ss):
    if not ss:
        return f"| {name} | 0 | - | - | - | - |"
    rs = [s["r"] for s in ss]
    mean = sum(rs) / len(rs)
    err = (2 * math.sqrt(sum((r - mean) ** 2 for r in rs) / (len(rs) - 1) / len(rs))) if len(rs) > 1 else None
    return (f"| {name} | {len(rs)} | {sum(r > 0 for r in rs) / len(rs) * 100:.0f}% | {mean:+.3f}R | "
            f"{'-' if err is None else f'{err:.3f}R'} | ${sum(s['usd'] for s in ss):+,.0f} |")


def summary(lines):
    ss = [x["short"] for x in lines if x["short"]]
    out = ["# Rejection shorts: tracked on new days, no orders",
           f"Names watched: {len(lines)} on {len({x['date'] for x in lines})} days from {FIRST_DAY}. "
           f"Shorts: {len(ss)}; the user reviews at about {REVIEW_AT}. Simulated on 5m bars, net of the 0.15% cost "
           "estimate, at the day's normal risk. Each short stands alone: the bot's 2-trade cap and daily budget are "
           "not applied. Rule: tjl/rejection.py; past-days test: docs/shorts.md.", "",
           "| Shorts | Trades | Win % | Per trade | +/- (2 std. errors) | Net $ |", "|---|---|---|---|---|---|",
           _row("All", ss), _row("Entered at 10:00 ET", [s for s in ss if s["time"] == "10:00"]),
           _row("Entered later", [s for s in ss if s["time"] > "10:00"]), "",
           "| Date | Ticker | Short at (ET) | Entry | Stop | Result | Exit |", "|---|---|---|---|---|---|---|"]
    for x in reversed(lines):
        s = x["short"]
        out.append(f"| {x['date']} | {x['ticker']} | " + (
            f"{s['time']} | {s['entry']:.2f} | {s['stop']:.2f} | {s['r']:+.2f}R (${s['usd']:+.0f}) | {s['exit']} "
            f"{s['exit_time']} |" if s else "no rejection | - | - | - | - |"))
    return "\n".join(out)

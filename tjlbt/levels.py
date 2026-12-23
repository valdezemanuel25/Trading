"""One fixed check (2026-12-22, user's question): do sellers sit at old highs above the bot's buy line, and does a stock
that comes back to the line and turns away keep falling? No orders, no rule change, no other settings tried.

Per qualifying stock and day (tjl.morning's ranked names), from the replay's bars:
  buy line   the highest price before 10:00 (premarket or the first 30 minutes), as tjl/trigger.py at 10:00
  old high   a daily swing high (tjl.indicators.swing_highs, last 126 sessions) from the line to 1.5% above it
  broke      a 5m high above the line, 10:00-15:30
  turned     after 10:00 a 5m high within 0.5% of the line, no break, then a 5m close 1% or more under the line
The status page draws the same old high (tjl-starter/src/console.js, oldHigh)."""
from statistics import mean, stdev

from tjl import indicators
from tjl.webull import minutes_et

from .stats import HEAD, _row, summary

NEAR, BACK = 0.015, 126


def old_high(daily, line):
    """Lowest daily swing high from the line to 1.5% above it, or None. daily: bars before the day, oldest first."""
    b = daily[-BACK:]
    hs = [b[i]["high"] for i in indicators.swing_highs(b) if line <= b[i]["high"] <= line * (1 + NEAR)]
    return min(hs) if hs else None


def study_day(b5, daily):
    """One stock-day as a dict, or None without enough bars."""
    rth = [(minutes_et(b["t"]), b) for b in b5 if b["session"] == "RTH"]
    early = [b["high"] for b in b5 if b["session"] == "PRE"] + [b["high"] for m, b in rth if m < 600]
    after = [(m, b) for m, b in rth if 600 <= m <= 950]
    if not early or len(rth) < 60 or not after:
        return None
    line, end = max(early), after[-1][1]["open"]
    out = {"line": line, "old_high": old_high(daily, line), "broke": False, "after_break": None, "turned": None,
           "turn_broke": False, "high_early": max(b["high"] for m, b in rth if m < 600) >= max(b["high"] for _, b in after),
           "fall": end / max(b["high"] for _, b in rth) - 1}
    touched = False
    for m, b in after:
        if m > 930:
            break
        if b["high"] > line:
            out.update(broke=True, after_break=end / max(line, b["open"]) - 1, turn_broke=out["turned"] is not None)
            break
        touched = touched or b["high"] >= line * 0.995
        if touched and out["turned"] is None and b["close"] <= line * 0.99:
            out["turned"] = end / b["close"] - 1       # what a holder from this close to 15:50 made
    return out


def _avg(xs):
    if not xs:
        return "none"
    se = stdev(xs) / len(xs) ** 0.5 if len(xs) > 1 else 0
    return f"{mean(xs):+.2%} (n {len(xs)}, +/- {2 * se:.2%})"


def report(rows, start, end):
    pct = lambda xs: f"{sum(xs) / len(xs):.0%} of {len(xs)}" if xs else "none"   # noqa: E731
    out = [f"# Old highs above the buy line, {start} to {end}", "", __doc__.split("\n\n")[0], "",
           "| | all | old high just above | none just above |", "|---|---|---|---|"]
    groups = [rows, [r for r in rows if r["old_high"]], [r for r in rows if not r["old_high"]]]
    for name, f in [
            ("Broke the buy line", lambda g: pct([r["broke"] for r in g])),
            ("Break then ended below the line", lambda g: pct([r["after_break"] < 0 for r in g if r["broke"]])),
            ("Line to 15:50 after a break", lambda g: _avg([r["after_break"] for r in g if r["broke"]])),
            ("Never broke: day's high was before 10:00", lambda g: pct([r["high_early"] for r in g if not r["broke"]])),
            ("Never broke: day's high to 15:50", lambda g: _avg([r["fall"] for r in g if not r["broke"]])),
            ("Turned away: move from there to 15:50", lambda g: _avg([r["turned"] for r in g if r["turned"] is not None])),
            ("Turned away: broke the line later anyway", lambda g: pct([r["turn_broke"] for r in g if r["turned"] is not None]))]:
        out.append(f"| {name} | " + " | ".join(f(g) for g in groups) + " |")
    return "\n".join(out) + "\n\n+/- is two standard errors: a move smaller than that is not distinguishable from zero.\n"


def compare(base, test, start, end):
    """The bot's rules vs waiting for the old high (replay trigger_mode "oldhigh"), and the bot's own trades by old high."""
    a, b = {(t["date"], t["ticker"]): t for t in base}, {(t["date"], t["ticker"]): t for t in test}
    out = [f"# Wait for the old high, vs the bot's rules (replay, {start} to {end})", "",
           "One comparison, no other settings tried. When an old daily high sits up to 1.5% above the buy line, the buy "
           "waits until price breaks that old high too. Everything else is the bot's rules.", "", HEAD[0], HEAD[1],
           _row("Bot's rules", summary(base)), _row("Wait for the old high", summary(test)), "",
           "## The bot's own trades, by what was above the buy line", "", HEAD[0], HEAD[1],
           _row("Old high just above (a skip rule drops these)", summary([t for t in base if t["old_high"]])),
           _row("None just above", summary([t for t in base if not t["old_high"]])), "",
           "## What waiting changed", "", HEAD[0], HEAD[1],
           _row("Dropped", summary([t for k, t in a.items() if k not in b])),
           _row("Added", summary([t for k, t in b.items() if k not in a])),
           _row("Other entry, bot's rules", summary([t for k, t in a.items() if k in b and b[k]["entry"] != t["entry"]])),
           _row("Other entry, waiting", summary([t for k, t in b.items() if k in a and a[k]["entry"] != t["entry"]])), "",
           "## By year", "", HEAD[0], HEAD[1]]
    for y in sorted({t["date"][:4] for t in base + test}):
        out.append(_row(f"{y} bot's rules", summary([t for t in base if t["date"][:4] == y])))
        out.append(_row(f"{y} waiting", summary([t for t in test if t["date"][:4] == y])))
    return "\n".join(out) + "\n"

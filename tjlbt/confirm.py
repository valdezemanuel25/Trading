"""Confirm-or-reverse comparison (2026-12-16, one variant; replay trigger_mode "confirm", see tjlbt/replay.py).

Markdown: the bot's rules vs the variant, combined, longs and shorts, by whether the bot's volume conditions passed at
the breakout candle, and by year.
"""
import csv

from .stats import HEAD, _row, summary


def _read(path):
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["pnl"], r["r"] = float(r["pnl"]), float(r["r"])
    return rows


def compare(base_csv, test_csv, start, end):
    base, test = _read(base_csv), _read(test_csv)
    longs = [t for t in test if t.get("side") == "long"]
    shorts = [t for t in test if t.get("side") == "short"]
    ok = [t for t in test if t.get("vol_ok") == "True"]
    no = [t for t in test if t.get("vol_ok") != "True"]
    out = [f"# Confirm-or-reverse rule vs the bot's rules (replay, {start} to {end})", "",
           "One comparison, asked for on 2026-12-16. Every break of the bot's level (the higher of the premarket high "
           "and the earlier high of day) on the morning scan's final names, 10:00 to 15:30 ET, with no volume "
           "condition. When the next 5-minute candle closes above the breakout candle's close: long; below it: short. "
           "Entry at that close. Long stop: the bot's A stop; short stop: the breakout candle's high. Exits: 1/3 at "
           "+1R, 1/3 at +2R, last third on a 5-minute close through the 21 EMA, flat at 15:50. Same sizing, daily "
           "budget and 2-trade cap as the bot. No other settings were tried.", "",
           HEAD[0], HEAD[1], _row("Bot's rules", summary(base)), _row("Confirm-or-reverse, all", summary(test)),
           _row("  longs", summary(longs)), _row("  shorts", summary(shorts)), "",
           "## By the bot's volume conditions at the breakout candle", "",
           "Pass = version A's premarket RVOL or version B's intraday RVOL would have passed.", "",
           HEAD[0], HEAD[1], _row("Volume pass, all", summary(ok)), _row("Volume fail, all", summary(no))]
    for name, grp in (("pass", ok), ("fail", no)):
        for side in ("long", "short"):
            out.append(_row(f"Volume {name}, {side}s", summary([t for t in grp if t.get("side") == side])))
    out += ["", "## By year", "", HEAD[0], HEAD[1]]
    for y in sorted({t["date"][:4] for t in base + test}):
        out.append(_row(f"{y} bot's rules", summary([t for t in base if t["date"][:4] == y])))
        for side in ("long", "short"):
            out.append(_row(f"{y} confirm {side}s", summary([t for t in test if t["date"][:4] == y
                                                               and t.get("side") == side])))
    exits = {}
    for t in test:
        exits.setdefault((t.get("side", ""), t["exit_reason"]), []).append(t)
    out += ["", "## Exits", "", "| Side | Exit | Trades | Net $ |", "|---|---|---|---|"]
    for (side, why), g in sorted(exits.items()):
        out.append(f"| {side} | {why} | {len(g)} | ${sum(t['pnl'] for t in g):+,.0f} |")
    return "\n".join(out)

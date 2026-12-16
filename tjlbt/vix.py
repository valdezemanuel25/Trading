"""VIX skip-day comparison (one variant, asked for on 2026-12-16; not a bot rule).

Rule tested: skip the whole day when the VIX's prior close is above one fixed threshold (25, chosen up front, no
search). The prior close is known well before the 9:15 ET scan. Data: Cboe's free daily VIX history CSV
(https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv), downloaded on Actions and never committed.
"""
import csv
import datetime as dt

from .stats import HEAD, _row, summary

BUCKETS = [(0, 15, "under 15"), (15, 20, "15-20"), (20, 25, "20-25"), (25, 30, "25-30"), (30, 1e9, "30+")]


def load(path):
    """{date: close} from Cboe's CSV (DATE as MM/DD/YYYY, CLOSE)."""
    out = {}
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            row = {k.strip().upper(): v for k, v in row.items() if k}
            try:
                d = dt.datetime.strptime(row["DATE"].strip(), "%m/%d/%Y").date()
                out[d] = float(row["CLOSE"])
            except (KeyError, ValueError):
                continue
    return out


def prior_close(vix, day):
    """The last VIX close before `day` (None if the history has none within 5 calendar days)."""
    for k in range(1, 6):
        d = day - dt.timedelta(days=k)
        if d in vix:
            return vix[d]
    return None


def bucket(v):
    if v is None:
        return "unknown"
    return next(name for lo, hi, name in BUCKETS if lo <= v < hi)


def _read_trades(path):
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["pnl"], r["r"] = float(r["pnl"]), float(r["r"])
    return rows


def compare(base_csv, test_csv, vix, vix_max, start, end):
    """Markdown: the bot's rules vs the skip-day variant, and both by the prior VIX close."""
    base, test = _read_trades(base_csv), _read_trades(test_csv)
    for t in base + test:
        t["vix_prev"] = prior_close(vix, dt.date.fromisoformat(t["date"]))
    sb, st = summary(base), summary(test)
    skipped = [t for t in base if t["vix_prev"] is not None and t["vix_prev"] > vix_max]
    out = [f"# VIX skip-day rule vs the bot's rules (replay, {start} to {end})", "",
           f"One comparison, asked for on 2026-12-16. Rule: no trades on a day when the VIX closed above {vix_max:g} the "
           "day before. Threshold chosen up front; no other values were tried. Everything else is the bot's rules.", "",
           HEAD[0], HEAD[1], _row("Bot's rules", sb), _row(f"Skip if VIX > {vix_max:g}", st), "",
           f"Base trades on days the rule skips: {len(skipped)}, net ${sum(t['pnl'] for t in skipped):+,.0f} "
           f"({sum(t['r'] for t in skipped):+.1f}R). Trades on other days can differ a little too, because the A/B "
           "alternation carries across days.", "",
           "## Bot's rules, by the prior day's VIX close", "", HEAD[0], HEAD[1]]
    for _lo, _hi, name in BUCKETS + [(0, 0, "unknown")]:
        grp = [t for t in base if bucket(t["vix_prev"]) == name]
        if grp:
            out.append(_row(f"VIX {name}", summary(grp)))
    out += ["", "## By year", "", HEAD[0], HEAD[1]]
    for y in sorted({t["date"][:4] for t in base + test}):
        out.append(_row(f"{y} bot's rules", summary([t for t in base if t["date"][:4] == y])))
        out.append(_row(f"{y} skip rule", summary([t for t in test if t["date"][:4] == y])))
    return "\n".join(out)

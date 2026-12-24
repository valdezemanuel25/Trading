"""Results of a replay: trade table, summary numbers and the markdown report."""
import csv
import math
import statistics

FIELDS = ["id", "date", "ticker", "version", "shadow", "outside_spy_rule", "entry_time",
          "entry", "stop", "qty", "risk_planned", "risk_actual", "r_gross", "fee_r", "r", "pnl", "mfe_r", "mae_r",
          "exit_reason", "exit_time", "gap", "pm_rvol", "rvol_b", "other_version_r", "side", "vol_ok", "ssr",
          "grade", "catalyst", "recheck", "nights", "exit_date", "carry_no"]


def write_csv(path, trades):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, FIELDS, extrasaction="ignore")
        w.writeheader()
        for t in trades:
            w.writerow(t)


def r_range(trades):
    """95% range of the average R. Trades of one day move together, so each day counts as one observation.
    None with fewer than 10 days."""
    n, mean, days = len(trades), statistics.mean(t["r"] for t in trades), {}
    for t in trades:
        days[t["date"]] = days.get(t["date"], 0.0) + t["r"] - mean
    k = len(days)
    if k < 10:
        return None
    half = 1.96 * math.sqrt(sum(x * x for x in days.values()) * k / (k - 1)) / n
    return mean - half, mean + half


def range_text(s):
    r = s["range_r"]
    return f"{s['expectancy_r']:+.3f}R" + (f" ({r[0]:+.2f} to {r[1]:+.2f})" if r else "")


def summary(trades):
    """Win rate, average win/loss, expectancy, profit factor, max drawdown (on the running $ total, trade by
    trade in entry order), longest losing streak."""
    if not trades:
        return {"n": 0}
    pnl = [t["pnl"] for t in trades]
    rs = [t["r"] for t in trades]
    wins = [p for p in pnl if p > 0]
    losses = [p for p in pnl if p <= 0]
    eq = peak = dd = 0.0
    dd_from = dd_to = cur_peak_at = trades[0]["date"]
    for t in trades:
        eq += t["pnl"]
        if eq > peak:
            peak, cur_peak_at = eq, t["date"]
        if peak - eq > dd:
            dd, dd_from, dd_to = peak - eq, cur_peak_at, t["date"]
    streak = best = 0
    for p in pnl:
        streak = streak + 1 if p <= 0 else 0
        best = max(best, streak)
    days = sorted({t["date"] for t in trades})
    return {"n": len(trades), "days_traded": len(days), "wins": len(wins), "win_rate": len(wins) / len(trades),
            "avg_win": statistics.mean(wins) if wins else 0.0, "avg_loss": statistics.mean(losses) if losses else 0.0,
            "avg_win_r": statistics.mean([r for r in rs if r > 0]) if wins else 0.0,
            "avg_loss_r": statistics.mean([r for r in rs if r <= 0]) if losses else 0.0,
            "expectancy_r": statistics.mean(rs), "total": sum(pnl), "total_r": sum(rs),
            "profit_factor": (sum(wins) / -sum(losses)) if losses and sum(losses) < 0 else None,
            "max_dd": dd, "dd_from": dd_from, "dd_to": dd_to, "max_losing_streak": best,
            "median_r": statistics.median(rs), "range_r": r_range(trades)}


def _row(name, s):
    if not s["n"]:
        return f"| {name} | 0 | | | | | | |"
    pf = "-" if s["profit_factor"] is None else f"{s['profit_factor']:.2f}"
    return (f"| {name} | {s['n']} | {s['win_rate'] * 100:.0f}% | ${s['avg_win']:+.0f} / ${s['avg_loss']:+.0f} | "
            f"{range_text(s)} | {pf} | ${s['total']:+,.0f} | ${s['max_dd']:,.0f} |")


HEAD = ["| Slice | Trades | Win % | Avg win / avg loss | Expectancy (95% range) | Profit factor | Net $ | Max drawdown |",
        "|---|---|---|---|---|---|---|---|"]


def by(trades, key):
    groups = {}
    for t in trades:
        groups.setdefault(key(t), []).append(t)
    return [(k, summary(v)) for k, v in sorted(groups.items(), key=lambda kv: str(kv[0]))]

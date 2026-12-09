"""Daily missed-trades log (run by Claude's 4:37 PM report task; docs/missed-trades-routine.md).

For every universe name, with Webull's 5m PRE+RTH bars of the day: where the name dropped out of the bot's funnel
(daily screen, morning rules, ranking, trap, traded), the move the day offered, and what the bot's own breakout
(tjl.shadow.breakout) and exits (tjl.shadow.simulate) would have made with version A and B at the day's normal risk.
It writes the day's missed.json / missed.md and keeps a log across days (missed-log.jsonl, missed-summary.md) that
tallies results by the rule that excluded each name. It only measures: no rule changes until the user decides, after
20-30 trading days of this log (user, 2026-12-03).
"""
import datetime as dt
import json
import os

from tjl import config as C
from tjl import shadow
from tjl.morning import _pre_stats
from tjl.webull import minutes_et

LOG = "missed-log.jsonl"
SUMMARY = "missed-summary.md"
DECISION_DAYS = (20, 30)


def _load(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _stage(t, ac, ms, daily, traded):
    """(stage, bucket, why): where the name left the funnel. bucket is the key the log tallies by."""
    m = (ac.get("all") or {}).get(t)
    rows = ms.get("all_rows") or {}
    final = set(daily.get("final") or [])
    plan_final = set(ms.get("final") or [])
    skipped = daily.get("skipped") or {}
    if t in traded:
        return "traded", "traded", "traded: " + ", ".join(traded[t])
    if not m:
        return "no data", "no data", "not in the bot's daily screen (no daily bars?)"
    if not m.get("step1"):
        fails = m.get("step1_fails") or ["?"]
        nums = []
        if m.get("sma200"):
            nums.append(f"close {m['close']:.2f} vs 200d {m['sma200']:.2f}")
        if m.get("adr20") is not None:
            nums.append(f"ADR20 {m['adr20'] * 100:.1f}%")
        return "daily screen", "screen: " + fails[0], "daily screen: " + ", ".join(fails) + (
            f" ({', '.join(nums)})" if nums else "")
    r = rows.get(t)
    if not r:
        return "morning", "morning: no premarket data", "no premarket bars on the bot's feed"
    if t in skipped and t in plan_final and not skipped[t].get("st"):
        return "trap", "trap", skipped[t].get("why", "catalyst trap")
    if t in skipped:
        return "not taken", "setup not taken", skipped[t].get("why", "setup not taken")
    if not r["core"]:
        failed = [k for k, ok in r["checks"].items() if not ok]
        return "morning", "morning: " + failed[0], f"morning rules: fails {', '.join(failed)} (gap {r['gap'] * 100:+.1f}%)"
    if t in final:
        return "final", "final: no breakout", "in the final list; no trade"
    ranked = [x["ticker"] for x in ms.get("rows", []) if x["core"] and not x.get("blocked")]
    i = ranked.index(t) + 1 if t in ranked else None
    return "unranked", "unranked", f"ranked {i} of {len(ranked)} (A+ boxes, then gap)"


def run(day_dir, bars, date):
    """bars: {ticker: tjl bar dicts}, Webull 5m PRE+RTH bars that include `date`."""
    day = dt.date.fromisoformat(date)
    ac = _load(os.path.join(day_dir, "after_close.json"), {}) or {}
    ms = _load(os.path.join(day_dir, "morning.json"), {}) or {}
    daily = _load(os.path.join(day_dir, "day.json"), {}) or {}
    book = _load(os.path.join(os.path.dirname(day_dir), "book.json"), {}) or {}
    traded = {}
    for tr in (book.get("trades") or {}).values():
        if tr.get("date") == date and tr.get("status") != "failed":
            lane = tr.get("lane", "core")
            traded.setdefault(tr["ticker"], []).append(tr["id"] + ("" if lane == "core" else f" (fallback {lane})"))
    spy = ms.get("spy") or {}
    risk = C.risk_for("Normal", spy)[0]
    watch = daily.get("watch") or {}
    out = {"date": date, "bot_ran": bool(ms), "risk": risk, "spy": spy.get("state"), "names": {}}
    for t in C.UNIVERSE:
        b = [x for x in bars.get(t, []) if x["date"] == day]
        stage, bucket, why = _stage(t, ac, ms, daily, traded)
        rec = {"stage": stage, "bucket": bucket, "why": why}
        m = (ac.get("all") or {}).get(t) or {}
        prior = (m.get("levels") or {}).get("prior_close") or m.get("close")
        rth = [x for x in b if x["session"] == "RTH"]
        if not rth or not prior:
            rec["no_bars"] = True
            out["names"][t] = rec
            continue
        pm = _pre_stats(bars[t], day, 9 * 60)
        row = (ms.get("all_rows") or {}).get(t) or {}
        o, c, hod = rth[0]["open"], rth[-1]["close"], max(x["high"] for x in rth)
        pm_rvol = next((x for x in (row.get("pm_rvol"), (watch.get(t) or {}).get("pm_rvol"), pm and pm["pm_rvol"])
                        if x is not None), None)   # the bot's number first; else from Webull PRE history if given
        rec.update(gap=round(pm["pm_last"] / prior - 1, 4) if pm else None, day_pct=round(c / prior - 1, 4),
                   open_close=round(c / o - 1, 4), open_high=round(hod / o - 1, 4), pm_rvol=pm_rvol)
        for v in ("A", "B"):
            bo = shadow.breakout(bars[t], day, v)
            if not bo:
                rec[v] = None
                continue
            sim = shadow.simulate(bars[t], day, bo["start_min"], bo["entry"], bo["stop"], v)
            r = sim["r_gross"] - shadow.fee_r(bo["entry"], bo["stop"])   # net of the cost estimate: conservative
            if v == "A":
                vol = None if pm_rvol is None else pm_rvol > C.RVOL_A
            else:
                wb = (watch.get(t) or {}).get("B") or {}
                vol = wb.get("volume_ok")     # intraday RVOL needs 14 sessions of history: from the bot when it has it
            rec[v] = {"time": bo["time"], "entry": round(bo["entry"], 2), "stop": round(bo["stop"], 2),
                      "r": round(r, 3), "usd": round(r * risk, 2),
                      "mfe_r": round(sim["mfe_r"], 2), "exit": sim["final_reason"],
                      "exit_time": sim["final_time"].strftime("%H:%M"), "volume_ok": vol}
        out["names"][t] = rec
    return out


def _best(rec):
    legs = [rec.get(v) for v in ("A", "B") if rec.get(v)]
    return max((x["r"] for x in legs), default=None)


def report(st):
    names = st["names"]
    trig = {t: r for t, r in names.items() if r.get("A") or r.get("B")}
    missed = sorted(((t, r) for t, r in trig.items() if r["stage"] != "traded" and (_best(r) or 0) > 0),
                    key=lambda x: -_best(x[1]))
    sum_a = sum(r["A"]["r"] for r in trig.values() if r.get("A"))
    out = [f"### Missed trades ({st['date']})",
           f"SPY {st['spy'] or '?'}; normal risk ${st['risk']:.0f}. Breakouts under the bot's rule: {len(trig)} of "
           f"{len(names)} names; profitable and not traded: {len(missed)}. All breakouts together: {sum_a:+.2f}R (A).",
           "One day proves nothing: the log adds up across days (missed-summary.md). No rule change before the user "
           "decides.", ""]
    if missed:
        out += ["| Ticker | Day / open-close / open-high | A | B | Excluded by | PM RVOL |", "|---|---|---|---|---|---|"]
        for t, r in missed:
            cell = lambda x: "-" if not x else (   # noqa: E731
                f"{x['time']} {x['r']:+.2f}R (${x['usd']:+.0f})" + ("" if x["volume_ok"] else
                                                                   " vol no" if x["volume_ok"] is False else " vol ?"))
            rv = "-" if r.get("pm_rvol") is None else f"{r['pm_rvol']:.1f}"
            out.append(f"| {t} | {r['day_pct'] * 100:+.1f}% / {r['open_close'] * 100:+.1f}% / {r['open_high'] * 100:+.1f}% | "
                       f"{cell(r.get('A'))} | {cell(r.get('B'))} | {r['why']} | {rv} |")
    else:
        out.append("No profitable breakout outside the bot's trades.")
    return "\n".join(out)


def update_log(root, st):
    """Replace this date's lines in missed-log.jsonl, then rebuild missed-summary.md from the whole log."""
    path = os.path.join(root, LOG)
    lines = []
    if os.path.exists(path):
        with open(path) as f:
            lines = [json.loads(x) for x in f if x.strip()]
    lines = [x for x in lines if x["date"] != st["date"]]
    for t, r in sorted(st["names"].items()):
        if r.get("A") or r.get("B"):
            lines.append({"date": st["date"], "ticker": t, "stage": r["stage"], "bucket": r["bucket"], "why": r["why"],
                          "gap": r.get("gap"), "pm_rvol": r.get("pm_rvol"),
                          "A": r.get("A") and {k: r["A"][k] for k in ("r", "usd", "volume_ok", "time")},
                          "B": r.get("B") and {k: r["B"][k] for k in ("r", "usd", "volume_ok", "time")}})
    lines.sort(key=lambda x: (x["date"], x["ticker"]))
    with open(path, "w") as f:
        for x in lines:
            f.write(json.dumps(x) + "\n")
    with open(os.path.join(root, SUMMARY), "w") as f:
        f.write(summary(lines) + "\n")
    return lines


def summary(lines):
    days = sorted({x["date"] for x in lines})
    lo, hi = DECISION_DAYS
    out = ["# Missed-trades log: summary across days",
           f"Trading days logged: {len(days)} ({days[0] if days else '-'} to {days[-1] if days else '-'}). "
           f"Decision point: the user reviews after {lo}-{hi} trading days. Until then this is data only: no rule "
           "changes, and no change is called validated.",
           "", "By the rule that excluded the name (every breakout under the bot's rule, version A, R net of the 0.15% cost estimate; "
           "'volume rule met' = premarket RVOL > 1.5, unknown counts as not met):", "",
           "| Excluded by | Days | Breakouts | Win % | Mean R | Sum R | Volume rule met: n / mean R |",
           "|---|---|---|---|---|---|---|"]
    buckets = {}
    for x in lines:
        if x.get("A"):
            buckets.setdefault(x["bucket"], []).append(x)
    for b, xs in sorted(buckets.items(), key=lambda kv: -sum(x["A"]["r"] for x in kv[1])):
        rs = [x["A"]["r"] for x in xs]
        ok = [x["A"]["r"] for x in xs if x["A"]["volume_ok"]]
        out.append(f"| {b} | {len({x['date'] for x in xs})} | {len(rs)} | {sum(r > 0 for r in rs) / len(rs) * 100:.0f}% | "
                   f"{sum(rs) / len(rs):+.2f} | {sum(rs):+.2f} | {len(ok)} / {(sum(ok) / len(ok)) if ok else 0:+.2f} |")
    out += ["", "Sim conventions: tjl/shadow.py (entry at the break level, stop checked before targets inside a bar, "
            "marked at the 15:50 open). Real fills were above the level on 2026-12-03; treat small edges as noise."]
    return "\n".join(out)

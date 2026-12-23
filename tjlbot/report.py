"""End-of-day output: P&L from Alpaca fills, both versions simulated on the day's 5m bars (sim vs sim for A/B),
rows in the Notion "TJL Trades" schema (same keys the manual routine writes), and a markdown report."""
import json
import os

from tjl import shadow
from tjl import trigger
from tjl import config as C

from . import settings as S

LIQUID_ONLY = ("Leverage", "Margin $")
OUTSIDE_NOTE = "Outside SPY rule (SPY below its 200-day or sideways: half risk)"


def apply_fills(t, fills):
    """Entry and exit fills of this trade, in time order, until the position is flat again."""
    bq = bv = sq = sv = 0.0
    last = None
    for f in sorted(fills, key=lambda f: f["transaction_time"]):
        q, p = float(f["qty"]), float(f["price"])
        if f["side"] == "buy":
            if bq and sq >= bq:
                break
            bq, bv = bq + q, bv + q * p
        else:
            sq, sv, last = sq + q, sv + q * p, f
        if bq and sq >= bq - 1e-9:
            break
    t["bought"], t["sold"] = bq, sq
    if bq:
        t["fill"] = bv / bq
    if bq and sq >= bq - 1e-9 and last:
        t["pnl"] = round(sv - bv, 2)
        t["exit_px"] = round(sv / sq, 4)
        t["final_exit_px"] = float(last["price"])
        t["exit_time"] = last["transaction_time"]
    else:
        t["pnl"] = None


def simulate(st, bars, day):
    """Both versions' exits on the day's bars from the trigger time (tjl.shadow conventions, no fees on Alpaca)."""
    hh, mm = map(int, st["time_et"].split(":"))
    out = {}
    for v, leg in (st.get("legs") or {}).items():
        try:
            s = shadow.simulate(bars, day, hh * 60 + mm, st["chart"]["last"], leg["webull_stop"], v)
        except (ValueError, IndexError, ZeroDivisionError):
            continue
        out[v] = {"r": round(s["r_gross"], 3), "mfe_r": round(s["mfe_r"], 2), "mae_r": round(s["mae_r"], 2),
                  "final_price": s["final_price"], "final_reason": s["final_reason"],
                  "final_time": s["final_time"].isoformat(), "risk": leg["risk"]}
    return out


def _clean(props):
    return {k: v for k, v in props.items() if v is not None and k not in LIQUID_ONLY}


def _exit_reason(reason):
    return reason if reason in ("Stop", "Breakeven", "Trail", "Time 3:51") else (
        "Time 3:51" if str(reason).startswith("Carry") else "Manual")


def notion_rows(bot, touched, sims):
    today = bot.day.isoformat()
    rows = []
    for t in touched:
        st, v = t["st"], t["version"]
        base = dict((st.get("notion") or [{}])[0])
        sim = sims.get(t["id"], {})
        cat = t.get("catalyst") or {}
        props = {**base, "Status": "Closed" if t["status"] == "closed" else "Open",
                 "Entry price": round(t["fill"], 2), "Stop price": t["stop0"],
                 "Stop %": round((t["fill"] - t["stop0"]) / t["fill"] * 100, 2), "Risk $": t.get("risk_actual"),
                 "Position $": round(t["fill"] * t["qty"], 2), "Fees $": 0, "Funding $": 0,
                 "Held overnight": "__YES__" if t.get("carried") else "__NO__",
                 "Rule followed": "__NO__" if t.get("deviations") else "__YES__",
                 "Liquid order IDs": ", ".join(t.get("order_ids", []))}
        tps = [x["price"] for x in sorted(t.get("targets", []), key=lambda x: x["n"])]
        props["Partial 1 price"] = tps[0] if tps else None
        props["Partial 2 price"] = tps[1] if len(tps) > 1 else None
        if t.get("pnl") is not None:
            props.update({"P&L $": t["pnl"], "Final exit price": t["final_exit_px"],
                          "date:Exit time:start": t["exit_time"], "date:Exit time:is_datetime": 1,
                          "Exit reason": t.get("exit_reason") or "Manual"})
        if v in sim:
            props["MFE R"], props["MAE R"] = sim[v]["mfe_r"], sim[v]["mae_r"]
        props["Notes"] = "; ".join(x for x in (
            OUTSIDE_NOTE if st.get("outside_spy_rule") else "",
            f"Executor: Alpaca paper bot (feed {S.FEED})",
            f"planned risk ${t['risk_planned']:.0f}" + (f" (target ${st.get('risk_target')})" if st.get("risk_target") else ""),
            f"sim_r={sim[v]['r']:+.3f}" if v in sim else "",
            f"catalyst auto: {cat.get('type', 'None')} - {cat.get('headline', '')}"[:300],
            f"exit: {t.get('exit_why', '')}" if t.get("exit_why") else "",
            f"stop moved to {t['stop_now']}" if t["stop_now"] != t["stop0"] else "",
            ("rule deviations: " + " | ".join(t["deviations"]))[:900] if t.get("deviations") else "") if x)
        if t["date"] == today or t["status"] == "closed":
            rows.append({"key": props["Trade"], "action": "upsert", "properties": _clean(props)})
        sv = st.get("shadow")
        if t["date"] == today and sv and sv in sim and len(st.get("notion") or []) > 1:
            s = sim[sv]
            sh = {**st["notion"][1], "Status": "Shadow", "Final exit price": round(s["final_price"], 4),
                  "date:Exit time:start": s["final_time"], "date:Exit time:is_datetime": 1,
                  "Exit reason": _exit_reason(s["final_reason"]), "MFE R": s["mfe_r"], "MAE R": s["mae_r"],
                  "Fees $": 0, "P&L $": round(s["r"] * s["risk"], 2),
                  # a simulation follows the rules by construction; unset, Notion's checkbox read as "broken"
                  "Rule followed": "__YES__",
                  "Notes": "; ".join(x for x in (
                      OUTSIDE_NOTE if st.get("outside_spy_rule") else "",
                                f"Executor: Alpaca paper bot; shadow simulated from 5m bars; sim_r={s['r']:+.3f}") if x)}
            rows.append({"key": sh["Trade"], "action": "upsert", "properties": _clean(sh)})
    for name, sk in bot.daily["skipped"].items():
        if any(t["ticker"] == name and t["date"] == today for t in touched):
            continue
        st = sk.get("st") or {}
        sim = sims.get("skip-" + name, {})
        r = (bot.plan or {}).get("all_rows", {}).get(name, {})
        props = {"Trade": f"{today} {name} (skipped)", "date:Date:start": today, "date:Date:is_datetime": 0,
                 "Ticker": name, "Status": "Skipped", "Grade": st.get("grade"), "Sector": r.get("group"),
                 "SPY regime": (bot.plan or {}).get("spy", {}).get("state"),
                 "Gap %": round(r["gap"] * 100, 2) if r.get("gap") is not None else None,
                 "Premarket RVOL": round(r["pm_rvol"], 2) if r.get("pm_rvol") else None,
                 "Trigger price": st.get("trigger_level"),
                 "Notes": f"Executor: Alpaca paper bot; not taken at {sk.get('time', 'premarket')}: {sk['why']}"[:1500]
                          + "".join(f"; would-be {v} sim {x['r']:+.2f}R" for v, x in sim.items())}
        rows.append({"key": props["Trade"], "action": "upsert", "properties": _clean(props)})
    return rows


PROBLEMS = ("error", "order error", "stop missing", "stop adopted", "stop restored", "entry failed", "kill",
            "unplanned carry", "partial skipped", "partial recovered", "closed outside", "stop resized")


def day_events(bot):
    try:
        with open(os.path.join(bot.dd, "events.jsonl")) as f:
            return [json.loads(x) for x in f if x.strip()]
    except OSError:
        return []


def problems(events):
    """What needs a look in today's log, so a crashed or half-working day doesn't read like a quiet one."""
    out = []
    if not any(e["kind"] == "plan" or (e["kind"] == "closed" and "market closed" in str(e.get("why", "")))
               for e in events):
        out.append("No 9:15 plan was made today: the morning job didn't run or stopped before the scan "
                   "(check the Actions tab).")
    out += [f"Heartbeat gap {a}-{b} ET ({m} min) before noon: the 30 s loop stalled or the job stopped "
            "(check the Actions tab)." for a, b, m in beat_gaps(events)]
    for e in events:
        if e["kind"] in PROBLEMS:
            detail = ", ".join(f"{k}={v}" for k, v in e.items() if k not in ("ts", "kind", "trace"))
            out.append(f"{e['ts'][11:16]} {e['kind']}: {detail}"[:400])
    return out


BEAT_GAP_MIN = 20       # heartbeats come every 15 min (settings.HEARTBEAT_SECONDS); more than this = a gap


def _hm(ts):
    return int(ts[11:13]) * 60 + int(ts[14:16])


def beat_gaps(events):
    """Gaps between heartbeats from the 9:15 scan to noon ET, the hours a job always runs (re-checks until 12:00).
    Noon counts as the last beat, so a job that died at 10:30 shows a gap to 12:00. After noon an idle day
    legitimately has no job. [(from, to, minutes)]"""
    plan = next((e for e in events if e["kind"] == "plan"), None)
    if not plan or "half day" in str(plan.get("why", "")):
        return []   # no scan: problems() already says so; a half day has no trades, so the job ends after the plan
    beats = [_hm(e["ts"]) for e in events if e["kind"] == "heartbeat" and _hm(plan["ts"]) <= _hm(e["ts"]) < 12 * 60]
    pts = sorted(set([_hm(plan["ts"])] + beats + [12 * 60]))
    fmt = lambda m: f"{m // 60}:{m % 60:02d}"   # noqa: E731
    return [(fmt(a), fmt(b), b - a) for a, b in zip(pts, pts[1:]) if b - a > BEAT_GAP_MIN]


def run_check(bot, events):
    """One line: did every expected step happen today (9:15 scan, re-checks, the 15-min heartbeats)."""
    plan = next((e for e in events if e["kind"] == "plan"), None)
    beats = [e for e in events if e["kind"] == "heartbeat"]
    gaps = beat_gaps(events)
    n = bot.daily.get("rechecks", 0)
    return (f"**Run check:** 9:15 scan {'at ' + plan['ts'][11:16] if plan else 'MISSING'}; "
            f"re-checks {n} (up to 30 from 9:30 to 12:00, fewer once 2 names are flagged); "
            f"heartbeats {len(beats)}" + (f", last {beats[-1]['ts'][11:16]}" if beats else "") + "; "
            + (f"gaps before noon: {', '.join(f'{a}-{b}' for a, b, _ in gaps)}." if gaps else "no gaps before noon."))


def _open_label(t, today):
    if t.get("carry_date") == today:
        return "OPEN (carried by the 15:45 decision)"
    return ("OPEN, NOT a planned carry (no 15:45 decision ran, so it missed the 15:51 flatten): the bot closes it "
            "at the next open; check the Actions tab for the missing afternoon job")


def summary(bot, touched):
    """The end-of-day push alert: regime, names, each trade's result, problems."""
    today = bot.day.isoformat()
    plan = bot.plan or {}
    lines = [f"📊 TJL {today}: SPY {plan.get('spy', {}).get('state', '?')}. "
             f"Names: {', '.join(bot.daily['final']) or 'none'}."]
    for t in touched:
        tag = (", outside SPY rule" if t["st"].get("outside_spy_rule") else "")
        if t.get("pnl") is not None and t.get("risk_actual"):
            lines.append(f"{t['ticker']} {t['version']} ({t['grade']}{tag}): ${t['pnl']:+,.2f} "
                         f"({t['pnl'] / t['risk_actual']:+.2f}R), {t.get('exit_reason')}")
        else:
            lines.append(f"{t['ticker']} {t['version']} ({t['grade']}{tag}): {t['status'].upper()}")
    if not touched:
        lines.append("No trades.")
    issues = problems(day_events(bot))
    if issues:
        lines.append(f"⚠️ {len(issues)} problem(s): see report.md on tjl-state.")
    return "\n".join(lines)


def markdown(bot, touched, sims):
    today = bot.day.isoformat()
    d = bot.daily
    out = [f"## Trend Join bot: {today}", ""]
    issues = problems(day_events(bot))
    if issues:
        out += ["**Problems today** (details in events.jsonl)"] + [f"- {x}" for x in issues] + [""]
    plan = bot.plan or {}
    out.append(f"SPY regime: {plan.get('spy', {}).get('state', '?')}. Final names: {', '.join(d['final']) or 'none'}"
               + "."
               + (f" Halted: {d['halted']}." if d["halted"] else ""))
    if plan.get("final_rows"):
        out += ["", "| Ticker | Gap | PM high | PM RVOL | Boxes | Catalyst (auto) |", "|---|---|---|---|---|---|"]
        for t, r in plan["final_rows"].items():
            c = d["catalyst"].get(t, {})
            rv = "-" if r.get("pm_rvol") is None else f"{r['pm_rvol']:.1f}"
            rc = r.get("recheck")
            gap = f"{r['gap'] * 100:+.1f}%" + (f" at {rc['time']} (9:00 {rc['gap_9am'] * 100:+.1f}%)" if rc else "")
            out.append(f"| {t} | {gap} | {r['pmh']:.2f} | {rv} | {r['box_count']}/8 | "
                       f"{c.get('type', '-')}: {c.get('headline', '')[:80]} |")
    out += ["", "**Trades**"]
    if not touched:
        out.append("- none")
    for t in touched:
        sim = sims.get(t["id"], {})
        r = (t["pnl"] / t["risk_actual"]) if t.get("pnl") is not None and t.get("risk_actual") else None
        out.append(f"- {t['id']} ({t['grade']}{', outside SPY rule' if t['st'].get('outside_spy_rule') else ''}): {t['qty']} @ {t['fill']:.2f}, stop {t['stop0']} -> {t['stop_now']}, "
                   f"risk ${t.get('risk_actual', 0):.0f}; "
                   + (f"P&L ${t['pnl']:+.2f} ({r:+.2f}R), exit {t.get('exit_reason')} ({t.get('exit_why', '')})"
                      if t.get("pnl") is not None else _open_label(t, today) if t["status"] == "open"
                      else "closed, fills missing")
                   + "".join(f"; sim {v} {x['r']:+.2f}R" for v, x in sim.items())
                   + (f"; ⚠ {len(t['deviations'])} rule deviation(s): {t['deviations'][0]}" if t.get("deviations") else ""))
    if d["skipped"]:
        out += ["", "**Setups not taken**"] + [f"- {k}: {v['why']}" for k, v in d["skipped"].items()]
    closed = [t for t in bot.book["trades"].values() if t["status"] == "closed" and t.get("pnl") is not None
              and t.get("risk_actual")]
    if closed:
        rs = [t["pnl"] / t["risk_actual"] for t in closed]
        out += ["", f"**Test so far:** {len(rs)}/{30} closed trades, expectancy {sum(rs) / len(rs):+.2f}R, "
                f"win {sum(r > 0 for r in rs) / len(rs) * 100:.0f}%, net ${sum(t['pnl'] for t in closed):+,.2f}."]
    if d.get("short_log"):
        out.append(f"\n**Shorts tracked, no orders:** {d['short_log']}")
    out.append(f"\n{run_check(bot, day_events(bot))}")
    out.append(f"\nOrders sent today: {d['orders']}. Full log: events.jsonl.")
    return "\n".join(out)

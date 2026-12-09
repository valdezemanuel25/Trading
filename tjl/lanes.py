"""Fallback lanes (user 2026-12-09; docs/superpowers/specs/2026-12-09-fallback-lanes-design.md).

A lane is a narrow way into the final list for a name the main rules ("core") don't take. Fallback lanes fill only
the slots core left empty, and each trades at quarter size until its own closed trades show whether it makes money:
10+ trades averaging >= +0.2R -> full size ("earned"); <= -0.3R -> no more trades ("off"); otherwise quarter size.
Pure functions on plain dicts (book.json trades, after_close metrics).
"""
from . import config as C


def near_lane(m):
    """The fallback lane for a name that failed only one daily-screen rule, or None."""
    fails = m.get("step1_fails") or []
    if not fails:
        return None
    if all(f == "below 200d" or f.startswith("no 200d SMA") for f in fails):
        return "below200"
    if fails == ["ADR20 < 3%"] and (m.get("adr20") or 0) >= C.ADR_FALLBACK:
        return "adr25"
    return None


def record(trades, lane):
    """Closed real trades of `lane` (trades with no lane are core): count, wins, average R, P&L.
    R = P&L / risk at the fill. Trades before C.LANE_SINCE[lane] are left out."""
    since = C.LANE_SINCE.get(lane, "")
    rs, pnl = [], 0.0
    for t in trades:
        if t.get("lane", "core") != lane or t.get("status") != "closed" or t.get("pnl") is None:
            continue
        if (t.get("date") or "") < since or not t.get("risk_actual"):
            continue
        rs.append(t["pnl"] / t["risk_actual"])
        pnl += t["pnl"]
    return {"lane": lane, "n": len(rs), "wins": sum(1 for r in rs if r > 0),
            "avg_r": sum(rs) / len(rs) if rs else None, "pnl": round(pnl, 2)}


def status(rec):
    """trial (quarter size), earned (full size) or off (no trades), from a lane's record."""
    if rec["n"] < C.LANE_MIN_TRADES:
        st, factor = "trial", C.LANE_TRIAL_FACTOR
    elif rec["avg_r"] >= C.LANE_EARN_R:
        st, factor = "earned", 1.0
    elif rec["avg_r"] <= C.LANE_OFF_R:
        st, factor = "off", 0.0
    else:
        st, factor = "trial", C.LANE_TRIAL_FACTOR
    return {**rec, "status": st, "factor": factor}


def statuses(trades):
    """{lane: status dict} for every fallback lane."""
    trades = list(trades)
    return {lane: status(record(trades, lane)) for lane in C.FALLBACK_LANES}


CORE = {"lane": "core", "n": None, "wins": None, "avg_r": None, "pnl": None, "status": "core", "factor": 1.0}


def note(lane, st):
    """One line for Notion and the report: 'Fallback below200 (below 200d, strong gapper): trial, 3/10 trades, avg +0.12R'."""
    if lane == "core":
        return ""
    avg = "-" if st.get("avg_r") is None else f"{st['avg_r']:+.2f}R"
    return (f"Fallback {lane} ({C.LANE_NAMES[lane]}): {st['status']}, {st['n']}/{C.LANE_MIN_TRADES} trades, "
            f"avg {avg}")

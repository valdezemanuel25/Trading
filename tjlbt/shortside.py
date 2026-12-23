"""Short comparisons (2026-12-22, the user's ask). Two setups, one fixed definition each, no other settings tried.

1. Mirrored short, replay trigger_mode "pmlshort". The bot's own rules turned upside down, no new thresholds:
  stock list  the bot's daily screen, but below the 200-day average instead of above it
  9:00        down 3%+ on the prior close, below the prior-day low, 20k+ premarket shares; at most 2 names, ranked by
              the mirrored boxes (cold sector, lower part of the 52-week range, not stretched below the 20-day), then
              by the bigger gap down
  entry       10:00-15:30, first break below min(premarket low, earlier low of day), with the bot's volume rules
              (A: premarket RVOL > 1.5; B: intraday RVOL >= 2, 16 minutes late)
  stop        A: max(premarket low x 1.01, high of day); B: high of day x 1.01
  exits       the bot's, mirrored; flat at the 15:50 open
  risk        full only when SPY is below its 200-day and not sideways, otherwise half (risk_for mirrored)
2. Rejection at the buy line, trigger_mode "reject" (shorts only) and "twoway" (with the bot's own breakout buys):
  stock list  the bot's own final names (gap-ups), at most 2 a day
  signal      from 10:00 to 15:30: the first 5m candle that closes below the day's VWAP while the buy line (premarket
              high or earlier high of day) has not been broken since 10:00, when the bot may first buy
  entry       at that close; no volume rule
  stop        the buy line itself: if the stock breaks out after all, the short is over
  exits       version A's, mirrored (1/3 at 1R, 1/3 at 2R, the rest on a close above the 21 EMA); flat at 15:50
  risk        the bot's risk_for(SPY), daily budget, 2 trades a day and one trade per name a day, shared by both sides

`ssr` marks trades where the SEC short-sale rule (Rule 201: down 10%+ on the prior close, that day and the next) was on
at the entry: a short may then only fill above the best bid, so a break-down entry like this one would often be missed.

`account_check` (read-only) asks Alpaca whether the paper account may short and which listed names can be borrowed.
It writes no balances: the repo is public.
"""
import csv
import math

from tjl import config as C
from tjl import morning, shadow, trigger
from tjl.indicators import vwap_series
from tjl.webull import minutes_et
from tjlbot import settings as S

from .stats import HEAD, _row, summary

SSR_DROP = 0.10


def risk_for(spy):
    if not spy["above200"] and spy["state"] != "Sideways":
        return C.RISK_NORMAL, False
    return C.RISK_NORMAL * C.SPY_LOW_CONFIDENCE_FACTOR, True


def candidates(ac):
    """Names that pass the bot's daily screen except that they are below the 200-day average."""
    return [t for t, m in ac["all"].items() if m["step1_fails"] == ["below 200d"]]


def morning_scan(ac, pre, day, now_min):
    """(final <= 2 names, {ticker: row}) for the mirrored morning rules."""
    ranked = [r["group"] for r in ac["heat"] if r["rank"]]
    cold = ranked[-C.HOT_GROUPS:]
    rows = []
    for t in candidates(ac):
        pm = morning._pre_stats(pre[t], day, now_min) if t in pre else None
        if not pm or not pm["pm_last"]:
            continue
        m = ac["all"][t]
        lv = m["levels"]
        gap = pm["pm_last"] / lv["prior_close"] - 1
        if gap > -C.GAP_MIN or pm["pm_last"] >= lv["pdl"] or pm["pm_vol"] < C.PM_VOL_MIN:
            continue
        pos, ext = m["pos52"], m["ext20"]
        boxes = [m["adr20"] >= C.ADR_APLUS, m["dollar_vol20"] >= C.DOLLAR_VOL_APLUS, m["mcap"] >= C.MCAP_APLUS,
                 m["group"] in cold, ext is not None and ext >= -C.EXT_MAX,
                 (pos is not None and pos <= 1 - C.POS52_MIN) or m["close"] / m["lo52"] - 1 <= C.FROM_HIGH_MAX]
        rvol = pm["pm_rvol"]
        rows.append({"ticker": t, "gap": gap, "prior_close": lv["prior_close"], **pm, "box_count": sum(boxes),
                     "a_rvol_ok": rvol is not None and rvol > C.RVOL_A})
    rows.sort(key=lambda r: (-r["box_count"], r["gap"]))
    return [r["ticker"] for r in rows[:C.MAX_TRADES_PER_DAY]], {r["ticker"]: r for r in rows}


def breakdown(day, row, b5, hist, m, cur):
    """Break of the low on bar `cur` (start minute m) and the versions whose conditions pass, or None."""
    pre = [b for b in b5 if b["session"] == "PRE"]
    before = [b for b in b5 if b["session"] == "RTH" and minutes_et(b["t"]) < m]
    if not pre:
        return None
    pml = min(b["low"] for b in pre)
    level = min([pml] + [b["low"] for b in before])
    if cur["low"] >= level:
        return None
    entry = min(level, cur["open"])
    hod = max([b["high"] for b in before] + [cur["open"]])
    stops = {"A": max(pml * 1.01, hod), "B": hod * 1.01}
    rvol_b, _n = trigger.intraday_rvol(hist, day, m - S.SIP_DELAY_MIN - 1, b5) if hist else (None, 0)
    ok = {"A": C.WINDOW["A"][0] <= m <= C.WINDOW["A"][1] and row["a_rvol_ok"],
          "B": C.WINDOW["B"][0] <= m <= C.WINDOW["B"][1] and rvol_b is not None and rvol_b >= C.RVOL_B}
    eligible = [v for v in ("A", "B") if ok[v] and stops[v] > entry]
    if not eligible:
        return None
    return {"m": m, "level": level, "entry": entry, "stops": stops, "eligible": eligible, "rvol_b": rvol_b,
            "ssr": ssr_on(row, hist, before, entry)}


def ssr_on(row, hist, before, entry):
    """Rule 201 at the entry: 10%+ below the prior close earlier today, or at any time in the prior session."""
    if min([b["low"] for b in before] + [entry]) <= row["prior_close"] * (1 - SSR_DROP):
        return True
    rth = [b for b in hist if b["session"] == "RTH"]
    dates = sorted({b["date"] for b in rth})
    if len(dates) < 2:
        return False
    base = [b for b in rth if b["date"] == dates[-2]][-1]["close"]
    return min(b["low"] for b in rth if b["date"] == dates[-1]) <= base * (1 - SSR_DROP)


def rejection(day, row, b5, hist, m):
    """The last completed bar (start m - 5) closes below VWAP with the buy line unbroken since 10:00, or None."""
    pre = [b for b in b5 if b["session"] == "PRE"]
    before = [b for b in b5 if b["session"] == "RTH" and minutes_et(b["t"]) < m]
    if not pre or not before or minutes_et(before[-1]["t"]) != m - 5 or not row.get("tradable"):
        return None
    line = max(b["high"] for b in pre)
    for b in before:
        if b["high"] > line:
            if minutes_et(b["t"]) >= C.WINDOW["A"][0]:
                return None                    # it did break out while the bot could buy
            line = b["high"]
    entry = before[-1]["close"]
    if entry >= vwap_series(before)[-1] or entry >= line:
        return None
    return {"m": m, "level": line, "entry": entry, "stops": {"A": line}, "eligible": ["A"], "rvol_b": None,
            "sim_from": m, "ssr": ssr_on(row, hist, before, entry)}


def enter(day, t, row, st, b5, risk_cap, risk_outside, ab_last):
    """The simulated short trade (same dict as Replay._sim's), or None when not even one share fits."""
    v, other_v = trigger.choose(st["eligible"], ab_last)
    risk, outside = risk_outside
    risk = min(risk, risk_cap)
    entry, stop, m = st["entry"], st["stops"][v], st["m"]
    per = stop - entry
    qty = math.floor(min(risk / (per / entry), S.NOTIONAL_CAP) / entry)
    if qty <= 0:
        return None
    # a short is a long on -price: the exit rules only compare prices and average them
    neg = [{**b, "open": -b["open"], "high": -b["low"], "low": -b["high"], "close": -b["close"]} for b in b5]

    def sim(w):
        s = shadow.simulate(neg, day, st.get("sim_from", m + 5), -entry, -st["stops"][w], w)
        fee = C.FEE_ROUND_TRIP_EST / ((st["stops"][w] - entry) / entry)
        return s, fee

    s, fee = sim(v)
    other = {}
    for w in ("A", "B"):
        if w != v and st["stops"].get(w, 0) > entry:
            s2, f2 = sim(w)
            other[w] = round(s2["r_gross"] - f2, 3)
    closes = {b["t"]: b["close"] for b in b5}

    def price_at(tm):
        ks = [k for k in closes if k < tm]
        return closes[max(ks)] if ks else entry

    r = s["r_gross"] - fee
    return {"id": f"{day}-{t}-{v}-S", "date": day.isoformat(), "ticker": t, "version": v, "shadow": other_v,
            "side": "short", "ssr": st["ssr"], "grade": "Normal", "outside_spy_rule": outside,
            "entry_time": f"{m // 60:02d}:{m % 60:02d}",
            "entry_t": next(b["t"] for b in b5 if b["session"] == "RTH" and minutes_et(b["t"]) == m),
            "entry": round(entry, 4), "stop": round(stop, 4), "qty": qty, "risk_planned": round(risk, 2),
            "risk_actual": round(qty * per, 2), "r_gross": round(s["r_gross"], 3), "fee_r": round(fee, 3),
            "r": round(r, 3), "pnl": round(r * qty * per, 2), "mfe_r": round(s["mfe_r"], 2),
            "mae_r": round(s["mae_r"], 2), "exit_reason": s["final_reason"],
            "exit_time": s["final_time"].strftime("%H:%M"), "status": "closed", "gap": row["gap"],
            "pm_rvol": row["pm_rvol"], "rvol_b": st["rvol_b"], "other_version_r": other,
            "legs_out": [(1 / 3, -px, tt) for _k, px, _why, tt in s["exits"]], "price_at": price_at,
            "level": st["level"], "entry_min": m, "stops_all": dict(st["stops"])}


# ---------- results ----------

def _read(path):
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["pnl"], r["r"] = float(r["pnl"]), float(r["r"])
    return rows


def compare(base_csv, test_csv, start, end, borrow=None):
    base, test = _read(base_csv), _read(test_csv)
    both = sorted(base + test, key=lambda t: (t["date"], t["entry_time"]))
    out = [f"# Mirrored short (break below the premarket low) vs the bot's rules, replay {start} to {end}", "",
           "One comparison, asked for on 2026-12-22. The bot's own rules upside down: stocks below their 200-day "
           "average, down 3%+ before the open and below the prior-day low, shorted on a break below the premarket low "
           "(or the earlier low of day) from 10:00 to 15:30 ET with the bot's volume rules; stops and exits mirrored; "
           "0.15% round-trip cost, no borrow fee. Full risk only when SPY is below its 200-day and not sideways. "
           "Details in tjlbt/shortside.py. No other settings were tried.", "",
           *HEAD, _row("Bot's rules (long)", summary(base)), _row("Mirrored short", summary(test)),
           _row("Both added together*", summary(both)), "",
           "*Simple sum: the shared 2-trade cap and $500 daily budget are not applied across the two.", "",
           "## By year", "", *HEAD]
    for y in sorted({t["date"][:4] for t in base + test}):
        out.append(_row(f"{y} long", summary([t for t in base if t["date"][:4] == y])))
        out.append(_row(f"{y} short", summary([t for t in test if t["date"][:4] == y])))
    out += ["", "## Shorts by SPY risk and version", "", *HEAD]
    for name, key, val in (("Full risk (SPY weak)", "outside_spy_rule", "False"), ("Half risk", "outside_spy_rule", "True"),
                           ("Version A", "version", "A"), ("Version B", "version", "B")):
        out.append(_row(name, summary([t for t in test if t[key] == val])))
    out += ["", "## Could the short have been filled?", "",
            "SEC Rule 201: after a 10% drop, shorts that day and the next may only fill above the best bid.", "", *HEAD,
            _row("Rule off at entry", summary([t for t in test if t["ssr"] != "True"])),
            _row("Rule on at entry", summary([t for t in test if t["ssr"] == "True"]))]
    if borrow:
        etb = set(borrow["easy"])
        out += [_row("Easy to borrow at Alpaca today", summary([t for t in test if t["ticker"] in etb])),
                _row("Not easy to borrow today", summary([t for t in test if t["ticker"] not in etb]))]
    ex = {}
    for t in test:
        ex.setdefault(t["exit_reason"], []).append(t["pnl"])
    out += ["", "## Short exits", "", "| Exit | Trades | Net $ |", "|---|---|---|"]
    out += [f"| {k} | {len(v)} | ${sum(v):+,.0f} |" for k, v in sorted(ex.items())]
    return "\n".join(out)


def compare_twoway(base_csv, reject_csv, both_csv, start, end):
    base, rej, both = _read(base_csv), _read(reject_csv), _read(both_csv)
    longs = [t for t in both if t["side"] != "short"]
    shorts = [t for t in both if t["side"] == "short"]
    out = [f"# Two-way plan (buy the breakout, short the rejection) vs the bot's rules, replay {start} to {end}", "",
           "One comparison, asked for on 2026-12-22. Same watched stocks as the bot. Rejection = from 10:00 ET, the "
           "first 5-minute candle that closes below the day's VWAP while the buy line has not been broken since "
           "10:00. Short at that close, stop at the buy line, version A's exits mirrored, flat at 15:50. The two-way "
           "row shares the bot's 2 trades a day, one trade per stock a day and $500 daily budget. 0.15% round-trip "
           "cost. Details in tjlbt/shortside.py. No other settings were tried.", "",
           *HEAD, _row("Bot's rules (buys only)", summary(base)), _row("Rejection shorts only", summary(rej)),
           _row("Two-way plan", summary(both)), _row("  its buys", summary(longs)),
           _row("  its shorts", summary(shorts)), "", "## By year", "", *HEAD]
    for y in sorted({t["date"][:4] for t in base + both}):
        for name, g in (("bot's rules", base), ("shorts only", rej), ("two-way", both)):
            out.append(_row(f"{y} {name}", summary([t for t in g if t["date"][:4] == y])))
    out += ["", "## Rejection shorts by entry time", "", *HEAD]
    for name, lo, hi in (("10:00", "10:00", "10:00"), ("10:05-11:00", "10:05", "11:00"), ("After 11:00", "11:05", "16:00")):
        out.append(_row(name, summary([t for t in rej if lo <= t["entry_time"] <= hi])))
    ex = {}
    for t in rej:
        ex.setdefault(t["exit_reason"], []).append(t["pnl"])
    out += ["", "## Rejection short exits", "", "| Exit | Trades | Net $ |", "|---|---|---|"]
    out += [f"| {k} | {len(v)} | ${sum(v):+,.0f} |" for k, v in sorted(ex.items())]
    return "\n".join(out)


def account_check(api):
    """Whether the paper account may short, and which of the bot's names are easy to borrow. No balances."""
    a = api.account()
    cfg = api._req("GET", f"{api.t}/v2/account/configurations") or {}
    assets = {x["symbol"]: x for x in api.assets()}
    names = [assets.get(t, {}) | {"symbol": t} for t in C.UNIVERSE]
    easy = [x["symbol"] for x in names if x.get("shortable") and x.get("easy_to_borrow")]
    return {"shorting_enabled": a.get("shorting_enabled"), "no_shorting": cfg.get("no_shorting"),
            "margin_account": float(a.get("multiplier") or 0) >= 2, "equity_over_2000": float(a["equity"]) >= 2000,
            "names": len(names), "easy": easy, "not_easy": sorted(set(C.UNIVERSE) - set(easy))}

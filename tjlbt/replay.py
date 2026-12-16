"""Replay the bot's current rules day by day on past bars (no orders; nothing touches a broker).

Per trading day, with the bot's own rule code (tjl/):
  9:15  after_close.run on daily bars to the prior session, prior-day high/low from RTH bars, morning.run on 5m
        bars (PRE up to 9:00, 14+ prior sessions for RVOL); main rules only (no fallback lanes since 2026-12-10).
  10:00-15:30  each final name: a 5m bar whose high clears max(premarket high, earlier high of day) is a breakout.
        Version A needs premarket RVOL > 1.5; B needs 10:05+ and intraday RVOL >= 2 on volume 16 minutes old (the
        free feed's delay, as live). Both eligible: alternate (book ab_last). Entry at the level, or the bar's open
        if it opened above it; stops as tjl/trigger.py (A: min(PMH x 0.99, LOD); B: LOD x 0.99), LOD from the bars
        before plus the bar's open. Whole shares, $25k notional cap, risk capped by the $500 daily budget.
  exits tjl.shadow.simulate (the bot's own exit simulation): stop checked before targets inside a bar, flat at the
        15:50 open. Cost: tjl.shadow.fee_r (0.15% of notional round trip, for slippage).
Not replayable, so left out: the catalyst classifier (no past headlines; so no catalyst trap and no A+ grade: every
trade is Normal), overnight carries (marked at the 15:50 open), the -$3,000 test pause (reported, not applied).
"""
import datetime as dt
import math

from tjl import after_close, morning, sessions, shadow, trigger
from tjl import config as C
from tjl.webull import minutes_et
from tjlbot import settings as S

# NYSE calendar before 2026 (tjl/sessions.py covers 2026-2027 only). Added here, not in the live code.
HOLIDAYS = {
    "2023-01-02", "2023-01-16", "2023-02-20", "2023-04-07", "2023-05-29", "2023-06-19", "2023-07-04", "2023-09-04",
    "2023-11-23", "2023-12-25",
    "2024-01-01", "2024-01-15", "2024-02-19", "2024-03-29", "2024-05-27", "2024-06-19", "2024-07-04", "2024-09-02",
    "2024-11-28", "2024-12-25",
    "2025-01-01", "2025-01-09", "2025-01-20", "2025-02-17", "2025-04-18", "2025-05-26", "2025-06-19", "2025-07-04",
    "2025-09-01", "2025-11-27", "2025-12-25",
}
HALF_DAYS = {"2023-07-03", "2023-11-24", "2024-07-03", "2024-11-29", "2024-12-24", "2025-07-03", "2025-11-28",
             "2025-12-24"}


def patch_calendar():
    sessions.HOLIDAYS |= HOLIDAYS
    sessions.HALF_DAYS |= HALF_DAYS
    sessions.YEARS |= {2023, 2024, 2025}


OR_END = 9 * 60 + 45     # or15 variant: the opening range is the 9:30, 9:35 and 9:40 5m bars


def _m(hhmm):
    return int(hhmm[:2]) * 60 + int(hhmm[3:])


class Day:
    """5m bars of one symbol indexed by date, so a day's windows are cheap."""

    def __init__(self, bars):
        self.by = {}
        for b in bars:
            self.by.setdefault(b["date"], []).append(b)
        self.dates = sorted(self.by)

    def window(self, day, back):
        """Bars of the `back` trading dates before `day` (that have bars), oldest first."""
        import bisect
        i = bisect.bisect_left(self.dates, day)
        return [b for d in self.dates[max(0, i - back):i] for b in self.by[d]]

    def on(self, day):
        return self.by.get(day, [])


def trade_pnl_at(tr, tm):
    """(realized $, open $, open risk $) of a replayed trade at ET datetime tm (bar closes; carries not simulated)."""
    if tm < tr["entry_t"]:
        return 0.0, 0.0, 0.0
    qty, entry = tr["qty"], tr["entry"]
    real = sum(leg * (px - entry) * qty for leg, px, t in tr["legs_out"] if t <= tm)
    left = sum(leg for leg, px, t in tr["legs_out"] if t > tm)
    if left <= 0:
        return real, 0.0, 0.0
    px = tr["price_at"](tm)
    return real, left * (px - entry) * qty, left * qty * max(0.0, px - tr["stop"])


class Replay:
    def __init__(self, daily, intraday, caps, log=print, trigger_mode="pmh", vix=None, vix_max=None):
        """daily: {sym: daily bars} for the universe + ETFs. intraday: {sym: 5m bars}. caps: {ticker: market cap}.
        trigger_mode: "pmh" = the bot's rules; "or15" = one comparison variant (2026-12-15, user asked to see it):
        the 15-minute opening range high (9:30-9:45 ET bars) replaces the premarket high as the trigger and in A's
        stop, and A may enter from 9:45 instead of 10:00. Everything else unchanged (B still from 10:05).
        vix / vix_max: one comparison variant (2026-12-16, tjlbt/vix.py): {date: VIX close}; with vix_max set, a day
        whose prior VIX close is above it has no trades."""
        if trigger_mode not in ("pmh", "or15"):
            raise ValueError(f"unknown trigger_mode {trigger_mode}")
        self.trigger_mode = trigger_mode
        self.a_start = OR_END if trigger_mode == "or15" else C.WINDOW["A"][0]
        patch_calendar()
        self.daily = daily
        self.stock = {s: b for s, b in daily.items() if s in C.TICKER_GROUP}
        self.etf = {s: b for s, b in daily.items() if s in S.ETFS}
        self.intra = {s: Day(b) for s, b in intraday.items()}
        self.snap = {t: {"market_value": caps.get(t, 0)} for t in C.UNIVERSE}
        self.log = log
        self.trades = []          # closed replay trades, in entry order
        self.ab_last = None
        self.vix, self.vix_max = vix, vix_max
        self.days = []            # per-day records

    # ---------- one day ----------
    def run_day(self, day):
        rec = {"date": day.isoformat(), "final": [], "trades": [], "notes": []}
        self.days.append(rec)
        if sessions.is_half_day(day):
            rec["notes"].append("half day: no trades")
            return rec
        if self.vix is not None:
            from .vix import prior_close
            rec["vix_prev"] = prior_close(self.vix, day)
            if self.vix_max is not None and rec["vix_prev"] is not None and rec["vix_prev"] > self.vix_max:
                rec["notes"].append(f"VIX prior close {rec['vix_prev']:.2f} > {self.vix_max:g}: day skipped")
                return rec
        prior = sessions.prev_trading_day(day)
        ac = after_close.run(self.stock, self.etf, self.snap, {}, asof=prior)
        if ac["session"] != prior.isoformat():
            rec["notes"].append(f"no daily bars for {prior}")
            return rec
        step1 = ac["step1_pass"]
        pre, hist = {}, {}
        for t in step1:
            if t not in self.intra:
                continue
            h = self.intra[t].window(day, 16)
            today = [b for b in self.intra[t].on(day) if b["session"] == "PRE" and minutes_et(b["t"]) < 9 * 60]
            hist[t] = h
            pre[t] = [b for b in h if b["session"] == "PRE"] + today   # morning.run reads PRE bars only
            rth = [b for b in h if b["date"] == prior and b["session"] == "RTH"]
            if rth:
                lv = ac["all"][t]["levels"]
                lv["pdh"], lv["pdl"] = max(b["high"] for b in rth), min(b["low"] for b in rth)
        ms = morning.run(ac, {}, pre, day, now=S.PM_DATA_TO)
        final = list(ms["final"])
        rec.update(final=list(final), spy=ms["spy"]["state"], above200=ms["spy"]["above200"],
                   step1=len(step1))
        self._intraday(day, ms, final, hist, rec)
        return rec

    def _intraday(self, day, ms, final, hist, rec):
        rows = ms["all_rows"]
        bars = {t: self.intra[t].on(day) for t in set(ms.get("ranked", [])) | set(final) if t in self.intra}
        today = []                      # this day's replay trades
        for m in range(self.a_start, C.WINDOW["A"][1] + 1, 5):
            if len(today) >= C.MAX_TRADES_PER_DAY:
                break
            for t in final:
                if any(x["ticker"] == t for x in today) or len(today) >= C.MAX_TRADES_PER_DAY:
                    continue
                b5 = bars.get(t) or []
                cur = next((b for b in b5 if b["session"] == "RTH" and minutes_et(b["t"]) == m), None)
                if cur is None:
                    continue
                at = cur["t"]
                open_now = [x for x in today if any(tt > at for _, _, tt in x["legs_out"])]
                if len(open_now) >= S.MAX_OPEN_POSITIONS:
                    continue
                st = self._trigger(day, t, rows[t], b5, hist.get(t, []), m, cur, ms["spy"])
                if not st:
                    continue
                # daily budget (tjlbot.risk.budget) at this bar's open, from the day's earlier replay trades
                real = op = orisk = 0.0
                for x in today:
                    r_, o_, k_ = trade_pnl_at(x, at)
                    real, op, orisk = real + r_, op + o_, orisk + k_
                budget = S.DAILY_MAX_LOSS + real + op - orisk
                if budget < S.MIN_RISK:
                    rec["notes"].append(f"{t} {m // 60}:{m % 60:02d}: budget ${budget:.0f} < ${S.MIN_RISK}")
                    continue
                tr = self._enter(day, t, rows[t], st, b5, min(budget, C.RISK_APLUS), ms["spy"])
                if tr:
                    today.append(tr)
                    self.trades.append(tr)
                    rec["trades"].append(tr["id"])

    def _trigger(self, day, t, row, b5, hist, m, cur, spy):
        """Breakout on bar `cur` (start minute m) and the versions whose conditions pass, or None."""
        pre = [b for b in b5 if b["session"] == "PRE"]
        rth_before = [b for b in b5 if b["session"] == "RTH" and minutes_et(b["t"]) < m]
        if not pre:
            return None
        pmh = max(b["high"] for b in pre)
        if self.trigger_mode == "or15":
            orb = [b for b in rth_before if minutes_et(b["t"]) < OR_END]
            if len(orb) < 3:
                return None
            pmh = max(b["high"] for b in orb)      # the opening range high stands in for PMH (trigger and A's stop)
        level = max([pmh] + [b["high"] for b in rth_before])
        if cur["high"] <= level:
            return None
        entry = max(level, cur["open"])
        lod = min([b["low"] for b in rth_before] + [cur["open"]])
        stops = {"A": min(pmh * 0.99, lod), "B": lod * 0.99}
        cutoff = m - S.SIP_DELAY_MIN - 1
        rvol_b, _n = trigger.intraday_rvol(hist, day, cutoff, b5) if hist else (None, 0)
        conds = {"A": self.a_start <= m <= C.WINDOW["A"][1] and bool(row.get("a_rvol_ok")),
                 "B": C.WINDOW["B"][0] <= m <= C.WINDOW["B"][1] and rvol_b is not None and rvol_b >= C.RVOL_B}
        if not row.get("tradable", row.get("core")):
            return None
        eligible = [v for v in ("A", "B") if conds[v] and stops[v] < entry]
        if not eligible:
            return None
        return {"m": m, "level": level, "entry": entry, "stops": stops, "eligible": eligible, "pmh": pmh, "rvol_b": rvol_b,
                "lod": lod}

    def _enter(self, day, t, row, st, b5, risk_cap, spy):
        real, shadow_v = trigger.choose(st["eligible"], self.ab_last)
        grade = "Normal"    # A+ needs box 6 (a real catalyst): no past headlines to classify
        risk, outside = C.risk_for(grade, spy)
        risk = min(risk, risk_cap)
        entry, stop = st["entry"], st["stops"][real]
        notional = min(risk / ((entry - stop) / entry), S.NOTIONAL_CAP)
        qty = math.floor(notional / entry)
        if qty <= 0:
            return None
        return self._sim(day, t, row, st, b5, real, shadow_v, qty, entry, stop, risk, outside)

    def _sim(self, day, t, row, st, b5, v, shadow_v, qty, entry, stop, risk, outside):
        cur_m = st["m"]
        sim = shadow.simulate(b5, day, cur_m + 5, entry, stop, v)
        fee = shadow.fee_r(entry, stop)
        risk_actual = qty * (entry - stop)
        legs_out = [(1 / 3, px, tt) for _k, px, _why, tt in sim["exits"]]
        r_net = sim["r_gross"] - fee
        other = {}
        for w in ("A", "B"):
            if w != v and st["stops"][w] < entry:
                s2 = shadow.simulate(b5, day, cur_m + 5, entry, st["stops"][w], w)
                other[w] = round(s2["r_gross"] - shadow.fee_r(entry, st["stops"][w]), 3)
        if shadow_v:
            self.ab_last = v       # alternation advances on paired days only (engine.enter)
        closes = {b["t"]: b["close"] for b in b5}

        def price_at(tm, closes=closes):
            ks = [k for k in closes if k < tm]
            return closes[max(ks)] if ks else entry

        tr = {"id": f"{day}-{t}-{v}", "date": day.isoformat(), "ticker": t, "version": v, "shadow": shadow_v,
              "grade": "Normal",
              "outside_spy_rule": outside, "entry_time": f"{cur_m // 60:02d}:{cur_m % 60:02d}",
              "entry_t": next(b["t"] for b in b5 if b["session"] == "RTH" and minutes_et(b["t"]) == cur_m),
              "entry": round(entry, 4), "stop": round(stop, 4), "qty": qty, "risk_planned": round(risk, 2),
              "risk_actual": round(risk_actual, 2), "r_gross": round(sim["r_gross"], 3), "fee_r": round(fee, 3),
              "r": round(r_net, 3), "pnl": round(r_net * risk_actual, 2), "mfe_r": round(sim["mfe_r"], 2),
              "mae_r": round(sim["mae_r"], 2), "exit_reason": sim["final_reason"],
              "exit_time": sim["final_time"].strftime("%H:%M"), "status": "closed", "gap": row.get("gap"),
              "pm_rvol": row.get("pm_rvol"), "rvol_b": st["rvol_b"], "other_version_r": other,
              "legs_out": legs_out, "price_at": price_at,
              "level": st["level"], "entry_min": cur_m, "stops_all": dict(st["stops"])}
        return tr

    # ---------- whole period ----------
    def run(self, start, end):
        d = dt.date.fromisoformat(start)
        end = dt.date.fromisoformat(end)
        if not sessions.is_trading_day(d):
            d = sessions.next_trading_day(d)
        while d <= end:
            self.run_day(d)
            d = sessions.next_trading_day(d)
        return self.trades

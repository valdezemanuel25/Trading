"""Replay the bot's current rules day by day on past bars (no orders; nothing touches a broker).

Per trading day, with the bot's own rule code (tjl/):
  9:15  after_close.run on daily bars to the prior session, prior-day high/low from RTH bars, morning.run on 5m
        bars (PRE up to 9:00, 14+ prior sessions for RVOL).
  10:00-15:30  each flagged name: a 5m bar whose high clears max(premarket high, earlier high of day) is a breakout.
        Version A needs premarket RVOL > 1.5; B needs 10:05+ and intraday RVOL >= 2 on volume 16 minutes old (the
        free feed's delay, as live). Both eligible: alternate (book ab_last). Entry at the level, or the bar's open
        if it opened above it; stops as tjl/trigger.py (A: min(PMH x 0.99, LOD); B: LOD x 0.99), LOD from the bars
        before plus the bar's open. Whole shares, $25k notional cap, risk capped by the $500 daily budget.
Everything else of the day (re-check, headlines, fills, exits, overnight holds) is tjlbt/livesim.py.
The first replay, kept for the finished comparisons (LIVE_MODES says which modes): only the 9:15 names, exits by
tjl.shadow.simulate on the same day, positions the bot would hold overnight marked at the 15:50 open, 0.15% cost.
"""
import bisect
import datetime as dt
import math

from tjl import after_close, morning, sessions, shadow, trigger
from tjl import config as C
from tjl.webull import minutes_et
from tjlbot import settings as S

from . import levels, livesim, shortside

# Modes that follow the live bot's whole day (tjlbt/livesim.py). The others are finished comparisons that keep the first
# replay (no re-check, no headlines, no overnight holds); "dayonly" is the bot's rules in that first replay.
LIVE_MODES = ("pmh", "or15", "oldhigh", "novolume", "asof")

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


def _since(bars, day):
    return bars[bisect.bisect_left(bars, day, key=lambda b: b["date"]):]


class Day:
    """5m bars of one symbol indexed by date, so a day's windows are cheap."""

    def __init__(self, bars):
        self.by = {}
        for b in bars:
            self.by.setdefault(b["date"], []).append(b)
        self.dates = sorted(self.by)

    def window(self, day, back):
        """Bars of the `back` trading dates before `day` (that have bars), oldest first."""
        i = bisect.bisect_left(self.dates, day)
        return [b for d in self.dates[max(0, i - back):i] for b in self.by[d]]

    def on(self, day):
        return self.by.get(day, [])


def trade_pnl_at(tr, tm):
    """(realized $, open $, open risk $) of a replayed trade at ET datetime tm (bar closes; carries not simulated)."""
    if tm < tr["entry_t"]:
        return 0.0, 0.0, 0.0
    qty, entry = tr["qty"], tr["entry"]
    sg = -1 if tr.get("side") == "short" else 1
    real = sum(leg * sg * (px - entry) * qty for leg, px, t in tr["legs_out"] if t <= tm)
    left = sum(leg for leg, px, t in tr["legs_out"] if t > tm)
    if left <= 0:
        return real, 0.0, 0.0
    px = tr["price_at"](tm)
    return real, left * sg * (px - entry) * qty, left * qty * max(0.0, sg * (px - tr["stop"]))


class Replay:
    def __init__(self, daily, intraday, caps, log=print, trigger_mode="pmh", vix=None, vix_max=None, catalysts=None,
                 names_on=None, ab_last=None, starts=None, caps_on=None):
        """daily: {sym: daily bars} for the universe + ETFs. intraday: {sym: 5m bars}. caps: {ticker: market cap}.
        catalysts: livesim.Catalysts (None = no headlines known). names_on: day -> the bot's stock list on that day.
        caps_on: day -> {ticker: market cap then}, instead of `caps`.
        starts: data.starts, the first day of today's company for a ticker that another listing used before.
        trigger_mode: "pmh" = the bot's rules, the live bot's day; "dayonly" = the same in the first replay; "or15" = one comparison variant (2026-12-15, user asked to see it):
        the 15-minute opening range high (9:30-9:45 ET bars) replaces the premarket high as the trigger and in A's
        stop, and A may enter from 9:45 instead of 10:00. Everything else unchanged (B still from 10:05).
        vix / vix_max: one comparison variant (2026-12-16, tjlbt/vix.py): {date: VIX close}; with vix_max set, a day
        whose prior VIX close is above it has no trades.
        trigger_mode "confirm": one comparison variant (2026-12-16, the user's confirm-or-reverse rule). Every break of
        the bot's level (max(premarket high, earlier high of day)) on a final name from 10:00 to 15:30, with no volume
        condition, is a breakout candle. When the next 5m candle closes: above the breakout candle's close -> long, below
        it -> short, equal -> nothing (later breakouts of the name still count). Entry at that close. Long: the bot's A
        stop (min(PMH x 0.99, LOD to the entry)) and A's exits (1/3 at +1R, 1/3 at +2R, last third on a 5m close below
        the 21 EMA, flat at 15:50). Short: stop at the breakout candle's high, the same exits mirrored. Sizing as the
        bot's (risk / per-share risk, $25k notional cap, daily budget); trade caps as the bot's.
        trigger_mode "confirmwick": the same, but the short's stop is the high (wick) of the candle after the breakout
        candle, the entry candle (2026-12-17, the user's stop idea from PANW 12-16). Longs unchanged.
        trigger_mode "novolume": one comparison variant (2026-12-22, the user asked if weak volume holds the bot back):
        the bot's rules, but a breakout that fails both volume conditions is bought too, as version A. vol_ok on each
        trade says whether the bot's volume rule passed at the breakout.
        trigger_mode "oldhigh": one comparison variant (2026-12-22, the user asked for stronger key levels): the bot's
        rules, but with an old daily high up to 1.5% above the buy line (tjlbt/levels.py) the buy waits until price
        breaks that old high too, and enters there.
        trigger_mode "asof": the bot's rules on the stock list as it was known each morning (2026-12-24, tjlbt/asof.py).
        trigger_mode "pmlshort": the bot's rules mirrored into a short (2026-12-22, tjlbt/shortside.py).
        trigger_mode "reject" / "twoway": short a watched name rejected at its buy line, alone / with the bot's buys."""
        if trigger_mode not in ("pmh", "or15", "confirm", "confirmwick", "oldhigh", "pmlshort", "reject", "twoway",
                                "novolume", "dayonly", "asof"):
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
        self.ab_last = ab_last
        self.vix, self.vix_max = vix, vix_max
        self.days = []            # per-day records
        self.live = trigger_mode in LIVE_MODES
        self.open = []            # livesim positions held overnight
        self.catalysts = catalysts or livesim.Catalysts()
        self.names_on, self.caps_on = names_on, caps_on
        self.starts = starts or {}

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
                if self.live:
                    livesim.run_day(self, day, None, {}, rec)      # a position held overnight is still managed
                return rec
        prior = sessions.prev_trading_day(day)
        stock = {s: b for s, b in self.stock.items() if s in self.names_on(day)} if self.names_on else self.stock
        if self.live:     # what the live bot sees: 400 days, and nothing from an earlier listing with the same ticker
            def seen(sym, bars):
                first = self.starts.get(sym, day)
                return _since(bars, max(day - dt.timedelta(days=400), first if first < day else dt.date.min))
            stock = {s: w for s, b in stock.items() if (w := seen(s, b))}
        snap = {t: {"market_value": v} for t, v in self.caps_on(day).items()} if self.caps_on else self.snap
        ac = after_close.run(stock, self.etf, snap, {}, asof=prior)
        if ac["session"] != prior.isoformat():
            rec["notes"].append(f"no daily bars for {prior}")
            if self.live:
                livesim.run_day(self, day, None, {}, rec)
            return rec
        short = self.trigger_mode == "pmlshort"
        step1 = shortside.candidates(ac) if short else ac["step1_pass"]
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
        if short:
            final, rows = shortside.morning_scan(ac, pre, day, _m(S.PM_DATA_TO))
            ms = {"final": final, "all_rows": rows, "spy": ac["spy"]}
        else:
            ms = morning.run(ac, {}, pre, day, now=S.PM_DATA_TO)
        final = list(ms["final"])
        rec.update(final=list(final), spy=ms["spy"]["state"], above200=ms["spy"]["above200"],
                   step1=len(step1))
        self.watch(day, ms)
        if self.live:
            livesim.run_day(self, day, ms, hist, rec)
        else:
            self._intraday(day, ms, final, hist, rec)
        return rec

    def watch(self, day, ms):
        """Hook for a study that looks at the day's plan (tjlbt/__main__.py cmd_levels)."""

    def finish(self):
        """After the last day: value what is still held at its last price."""
        for p in self.open:
            livesim.finish(p)
        self.open = []

    def _intraday(self, day, ms, final, hist, rec):
        rows = ms["all_rows"]
        bars = {t: self.intra[t].on(day) for t in set(ms.get("ranked", [])) | set(final) if t in self.intra}
        today = []                      # this day's replay trades
        confirm = self.trigger_mode in ("confirm", "confirmwick")
        lo, hi = (self.a_start + 5, C.WINDOW["A"][1] + 5) if confirm else (self.a_start, C.WINDOW["A"][1])
        for m in range(lo, hi + 1, 5):
            if len(today) >= C.MAX_TRADES_PER_DAY:
                break
            for t in final:
                if any(x["ticker"] == t for x in today) or len(today) >= C.MAX_TRADES_PER_DAY:
                    continue
                b5 = bars.get(t) or []
                cur = next((b for b in b5 if b["session"] == "RTH" and minutes_et(b["t"]) == m), None)
                if cur is None:
                    continue
                at = cur["t"] + dt.timedelta(minutes=5) if confirm else cur["t"]
                open_now = [x for x in today if any(tt > at for _, _, tt in x["legs_out"])]
                if len(open_now) >= S.MAX_OPEN_POSITIONS:
                    continue
                if self.trigger_mode == "pmlshort":
                    st = shortside.breakdown(day, rows[t], b5, hist.get(t, []), m, cur)
                elif self.trigger_mode in ("reject", "twoway"):
                    st = shortside.rejection(day, rows[t], b5, hist.get(t, []), m)
                    if not st and self.trigger_mode == "twoway":
                        st = self._trigger(day, t, rows[t], b5, hist.get(t, []), m, cur, ms["spy"])
                elif confirm:
                    st = self._confirm(day, t, rows[t], b5, hist.get(t, []), m, cur, rec)
                else:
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
                enter = (self._enter_short if "ssr" in st
                         else self._enter_confirm if confirm else self._enter)
                tr = enter(day, t, rows[t], st, b5, min(budget, C.RISK_APLUS), ms["spy"])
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
        level = max([pmh, (row.get("recheck") or {}).get("level") or 0] + [b["high"] for b in rth_before])
        if cur["high"] <= level:
            return None
        old = levels.old_high([b for b in self.daily[t] if b["date"] < day], level)
        if self.trigger_mode == "oldhigh" and old:
            level = old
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
        vol_ok = bool(eligible)
        if not eligible and self.trigger_mode == "novolume" and stops["A"] < entry and not (conds["A"] or conds["B"]):
            eligible = ["A"]
        if not eligible:
            return None
        return {"m": m, "level": level, "entry": entry, "stops": stops, "eligible": eligible, "pmh": pmh, "rvol_b": rvol_b,
                "lod": lod, "old_high": old, "vol_ok": vol_ok}

    def _confirm(self, day, t, row, b5, hist, m, cur, rec):
        """confirm variant: bar `cur` (start minute m) is the candle after a breakout candle (start m - 5)?
        Returns the long or short entry, or None."""
        mb = m - 5
        brk = next((b for b in b5 if b["session"] == "RTH" and minutes_et(b["t"]) == mb), None)
        pre = [b for b in b5 if b["session"] == "PRE"]
        if brk is None or not pre or not row.get("tradable", row.get("core")):
            return None
        pmh = max(b["high"] for b in pre)
        rth_before = [b for b in b5 if b["session"] == "RTH" and minutes_et(b["t"]) < mb]
        level = max([pmh] + [b["high"] for b in rth_before])
        if brk["high"] <= level:
            return None
        c1, c2 = brk["close"], cur["close"]
        if c2 == c1:
            rec["notes"].append(f"{t} {mb // 60}:{mb % 60:02d}: next candle closed level with the breakout candle")
            return None
        side = "long" if c2 > c1 else "short"
        lod = min([b["low"] for b in rth_before] + [brk["low"], cur["low"]])
        stop = min(pmh * 0.99, lod) if side == "long" else (cur["high"] if self.trigger_mode == "confirmwick" else brk["high"])
        if (side == "long" and stop >= c2) or (side == "short" and stop <= c2):
            return None
        # would the bot's volume conditions have passed at the breakout candle? (reported only, not a filter)
        rvol_b, _n = trigger.intraday_rvol(hist, day, mb - S.SIP_DELAY_MIN - 1, b5) if hist else (None, 0)
        a_ok = bool(row.get("a_rvol_ok"))
        b_ok = mb >= C.WINDOW["B"][0] and rvol_b is not None and rvol_b >= C.RVOL_B
        return {"m": m + 5, "brk_m": mb, "level": level, "entry": c2, "stop": stop, "side": side, "pmh": pmh,
                "rvol_b": rvol_b, "lod": lod, "vol_ok": a_ok or b_ok, "c1": c1}

    def _enter_confirm(self, day, t, row, st, b5, risk_cap, spy):
        risk, outside = C.risk_for("Normal", spy)
        risk = min(risk, risk_cap)
        entry, stop, side = st["entry"], st["stop"], st["side"]
        per = abs(entry - stop)
        qty = math.floor(min(risk / (per / entry), S.NOTIONAL_CAP) / entry)
        if qty <= 0:
            return None
        em = st["m"]          # entry at the close of the candle after the breakout = start of the bar at em
        if side == "long":
            sim = shadow.simulate(b5, day, em, entry, stop, "A")
            exits = sim["exits"]
        else:                 # mirror prices: a short is a long on -price (EMA and R math are linear)
            neg = [{**b, "open": -b["open"], "high": -b["low"], "low": -b["high"], "close": -b["close"]} for b in b5]
            sim = shadow.simulate(neg, day, em, -entry, -stop, "A")
            exits = [(k, -px, why, tt) for k, px, why, tt in sim["exits"]]
            sim = {**sim, "final_price": -sim["final_price"]}
        fee = C.FEE_ROUND_TRIP_EST / (per / entry)
        risk_actual = qty * per
        r_net = sim["r_gross"] - fee
        closes = {b["t"]: b["close"] for b in b5}

        def price_at(tm, closes=closes):
            ks = [k for k in closes if k < tm]
            return closes[max(ks)] if ks else entry

        t0 = next(b["t"] for b in b5 if b["session"] == "RTH" and minutes_et(b["t"]) == st["brk_m"])
        return {"id": f"{day}-{t}-{side[0].upper()}", "date": day.isoformat(), "ticker": t, "version": "A",
                "shadow": None, "side": side, "vol_ok": st["vol_ok"], "grade": "Normal", "outside_spy_rule": outside,
                "entry_time": f"{em // 60:02d}:{em % 60:02d}", "entry_t": t0 + dt.timedelta(minutes=10),
                "entry": round(entry, 4), "stop": round(stop, 4), "qty": qty, "risk_planned": round(risk, 2),
                "risk_actual": round(risk_actual, 2), "r_gross": round(sim["r_gross"], 3), "fee_r": round(fee, 3),
                "r": round(r_net, 3), "pnl": round(r_net * risk_actual, 2), "mfe_r": round(sim["mfe_r"], 2),
                "mae_r": round(sim["mae_r"], 2), "exit_reason": sim["final_reason"],
                "exit_time": sim["final_time"].strftime("%H:%M"), "status": "closed", "gap": row.get("gap"),
                "pm_rvol": row.get("pm_rvol"), "rvol_b": st["rvol_b"], "other_version_r": {},
                "legs_out": [(1 / 3, px, tt) for _k, px, _why, tt in exits], "price_at": price_at,
                "level": st["level"], "entry_min": em, "stops_all": {}}

    def _enter_short(self, day, t, row, st, b5, risk_cap, spy):
        tr = shortside.enter(day, t, row, st, b5, risk_cap, shortside.risk_for(spy) if self.trigger_mode == "pmlshort"
                             else C.risk_for("Normal", spy), self.ab_last)
        if tr and tr["shadow"]:
            self.ab_last = tr["version"]
        return tr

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
              "outside_spy_rule": outside, "old_high": st["old_high"], "entry_time": f"{cur_m // 60:02d}:{cur_m % 60:02d}",
              "entry_t": next(b["t"] for b in b5 if b["session"] == "RTH" and minutes_et(b["t"]) == cur_m),
              "entry": round(entry, 4), "stop": round(stop, 4), "qty": qty, "risk_planned": round(risk, 2),
              "risk_actual": round(risk_actual, 2), "r_gross": round(sim["r_gross"], 3), "fee_r": round(fee, 3),
              "r": round(r_net, 3), "pnl": round(r_net * risk_actual, 2), "mfe_r": round(sim["mfe_r"], 2),
              "mae_r": round(sim["mae_r"], 2), "exit_reason": sim["final_reason"],
              "exit_time": sim["final_time"].strftime("%H:%M"), "status": "closed", "gap": row.get("gap"),
              "pm_rvol": row.get("pm_rvol"), "rvol_b": st["rvol_b"], "other_version_r": other,
              "vol_ok": st["vol_ok"],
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
        self.finish()
        return self.trades

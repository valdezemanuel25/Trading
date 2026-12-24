"""The live bot's trading day on past 5-minute bars (replay version 2, 2026-12-24): what tjlbot/engine.py does after the
9:15 plan, with the bot's own rule code (tjl.morning.recheck, tjl.manage.run, tjl.trigger.leg_plan).

What version 1 (trigger "dayonly") left out:
  - the re-check every 5 minutes, 9:30-12:00 ET, on the price at that minute (the bar's open);
  - headlines: a trap drops the name, a real catalyst can make a trade A+ (Alpaca's past news, Catalysts below);
  - overnight holds: the 15:45 decision, its limits, and the next days until the trade is closed;
  - a trade that is not held overnight is sold at 15:45, not 15:50; whole shares per partial, as ordered;
  - fills: a buy costs ENTRY_SLIP above the break level, every sale loses EXIT_SLIP.
Order inside a 5-minute bar: at its open a stop the price has jumped, the kill switch, exits decided on finished bars,
the re-check; then new entries; then the stop before the targets (conservative).
Still different from live: 5-minute bars instead of a look every 30 seconds, no earnings dates (live never holds a
stock overnight into earnings), today's market caps, no headlines
before late April 2026 (Alpaca returns none), and no -$3,000 pause."""
import datetime as dt
import json
import os
import time

from tjl import config as C
from tjl import manage, morning, sessions, trigger
from tjl.webull import minutes_et
from tjlbot import catalyst
from tjlbot import settings as S
from tjlbot.engine import cents, split_legs
from tjlbot.market import _iso, et

VERSION = 2
# From the bot's paper fills up to 2026-12-23: its four buys filled 0.10%, 0.32%, 0.21% and 0.13% above the break level
# (average 0.19%); its two sales with a known price before the order lost 0.05% and 0.02%.
ENTRY_SLIP = 0.0020
EXIT_SLIP = 0.0005
LAST_ENTRY_BAR = C.WINDOW["A"][1] - 5     # live stops buying at 15:30: the 15:25 bar is the last whole one


def hhmm(m):
    return f"{m // 60:02d}:{m % 60:02d}"


class Catalysts:
    """The bot's headline read for past days. Only its verdict is stored (a JSON file, no headlines), so a second run
    needs no news calls and gives the same result. "?" = Alpaca has no news for that day."""

    def __init__(self, path=None, api=None, pause=0.6):
        self.path, self.api, self.pause = path, api, pause     # the pause leaves room for the live bot's own calls
        self.seen, self.unknown, self.checks, self.new = {}, 0, 0, 0
        self.first, self.control = None, {}      # first day with news data; day -> any news at all
        if path and os.path.exists(path):
            with open(path) as f:
                self.seen = json.load(f)

    def get(self, names, day, prior, now):
        keys = {t: f"{day} {now} {t}" for t in names}
        want = [t for t in names if keys[t] not in self.seen]
        news = self._news(names, prior, day, now) if want and self.api else []    # as live: all names together, newest 50
        if want and self.api and not news and not self._covered(prior, day, now):
            for t in want:
                self.seen[keys[t]] = "?"
                self.new += 1
        elif want and self.api:
            for t in want:
                sym = t.split("~")[0]            # "TEVA~2": an earlier company of that ticker (tjlbt/asof.py)
                c = catalyst.classify([n for n in news if sym in (n.get("symbols") or [])], t if sym == t else sym)
                self.seen[keys[t]] = "trap" if c["trap"] else c["type"] if c["catalyst"] else ""
                self.new += 1
        out = {}
        for t in names:
            got = self.seen.get(keys[t])
            missing = got in (None, "?")
            self.checks, self.unknown = self.checks + 1, self.unknown + missing
            if not missing:
                self.first = min(self.first or day, day)
            out[t] = {"trap": got == "trap", "catalyst": not missing and got not in ("", "trap"),
                      "type": "None" if missing else got or "None"}
        return out

    def _covered(self, prior, day, now):
        """Does Alpaca have any news for this window? The paper keys got none before late April 2026, and an empty
        answer must not pass for a quiet day: so ask for three stocks that are in the news every day."""
        if day not in self.control:
            self.control[day] = bool(self._news(["AAPL", "NVDA", "TSLA"], prior, day, now))
        return self.control[day]

    def _news(self, names, prior, day, now):
        for attempt in range(6):
            time.sleep(self.pause * (1 if not attempt else 20 * attempt))
            try:
                return self.api.news([t.split("~")[0] for t in names], _iso(et(prior, "16:00")), _iso(et(day, now)))
            except Exception:   # noqa: BLE001  rate limit or a dropped connection: wait and ask again
                if attempt == 5:
                    raise

    def save(self):
        if self.path and self.new:
            with open(self.path, "w") as f:
                json.dump(self.seen, f, indent=0, sort_keys=True)


class Position:
    """One trade from its fill to its last sale."""

    def __init__(self, day, m, ticker, v, level_px, bar, stop_ref, risk):
        # never above what the bar traded
        self.fill = cents(max(level_px, min(level_px * (1 + ENTRY_SLIP), bar["high"])))
        leg = trigger.leg_plan(v, self.fill, stop_ref, self.fill, risk, 0, C.LEV_MAX, cents)
        self.qty = self.left = int(leg["quantity"])
        self.stop0 = self.stop = leg["liquid_stop"]
        self.day0, self.m0, self.ticker, self.v = day, m, ticker, v
        self.targets = [{"n": n, "qty": q, "price": p, "done": False}
                        for n, q, p in split_legs(self.qty, v, [x["price"] for x in leg["partials"]]) if p]
        self.cost = self.qty * (self.fill - level_px)
        self.sales = []             # (shares, price, date, minute, reason)
        self.today_cash, self.base = 0.0, self.qty * self.fill     # for the day's P&L
        self.last = self.fill
        self.nights, self.carry_day, self.why = 0, None, ""
        self.hi, self.lo = self.fill, self.fill
        self.spec = {"real": v, "date": day.isoformat(), "ticker": ticker, "liquid": ticker, "time_et": hhmm(m + 1),
                     "chart": {"last": self.fill},
                     "legs": {v: {"webull_stop": self.stop0, "liquid_entry_ref": self.fill, "liquid_stop": self.stop0,
                                  "quantity": self.qty}}}

    # ----- numbers -----
    @property
    def risk(self):
        return self.qty * (self.fill - self.stop0)

    @property
    def pnl(self):
        return sum(q * (px - self.fill) for q, px, *_ in self.sales) + self.left * (self.last - self.fill)

    def day_pnl(self):
        return self.today_cash + self.left * self.last - self.base

    def open_risk(self):
        return self.left * max(0.0, self.last - self.stop)

    # ----- one day -----
    def new_day(self, bars, day):
        """A held position's next morning: P&L counts from the last close; the premarket high counts for targets."""
        self.today_cash, self.base = 0.0, self.left * self.last
        pre = [b["high"] for b in bars if b["date"] == day and b["session"] == "PRE" and b["volume"] > 0]
        self.hi = max([self.hi] + pre)

    def sell(self, qty, px, day, m, why):
        px_net = px * (1 - EXIT_SLIP)
        self.cost += qty * px * EXIT_SLIP
        self.sales.append((qty, px_net, day, m, why))
        self.today_cash += qty * px_net
        self.left -= qty

    def _stop_reason(self, day):
        if day != self.day0:
            return "Overnight exit"
        return "Stop" if self.stop < self.fill - 0.005 else "Breakeven" if abs(self.stop - self.fill) <= 0.01 else "Trail"

    def _partials(self, day, m, px_now=None):
        for t in self.targets:
            if not t["done"] and self.hi >= t["price"] and t["qty"] < self.left:
                t["done"] = True
                self.sell(t["qty"], px_now if px_now is not None else t["price"], day, m, f"Partial {t['n']}")

    def at_open(self, day, m, bar):
        """The bar's first price: a stop it opened below is filled there."""
        if bar is None:
            return
        self.last = bar["open"]
        self.hi, self.lo = max(self.hi, self.last), min(self.lo, self.last)
        if self.last <= self.stop:
            self.sell(self.left, self.last, day, m, self._stop_reason(day))

    def decide(self, day, m, bars, others_carried):
        """What the bot does at minute m with the bars finished by then (engine.manage)."""
        if m > C.CARRY_CHECK:
            return
        done = any(b["date"] == day and minutes_et(b["t"]) + 5 <= m for b in bars)
        if m < C.CARRY_CHECK:
            self._partials(day, m, self.last)
        if not done:
            return
        res = manage.run(self.spec, {self.ticker: bars}, hhmm(m), self.left, self.stop, self.last, fill_price=self.fill,
                         sz_decimals=0, today=day, partials_filled=sum(t["done"] for t in self.targets), price_round=cents)
        shut = next((a for a in res["actions"] if a["do"] == "close"), None)
        if m == C.CARRY_CHECK:
            self.why = "rule said no" if shut else carry_block(day, others_carried + self.left * self.last)
            if self.why:
                self.sell(self.left, self.last, day, m, "Time 3:51")
                return
            self.nights, self.carry_day = self.nights + 1, day
        elif shut:
            self.sell(self.left, self.last, day, m, "Overnight exit" if day != self.day0 else "Trail")
            return
        for a in res["actions"]:
            if a["do"] == "move stop" and a["to"] > self.stop:
                self.stop = a["to"]

    def in_bar(self, day, m, bar, entry_bar=False):
        """The rest of the bar: the stop first, then targets. In the entry bar the low may be from before the buy, so
        only a close at or below the stop counts."""
        if bar is None or not self.left:
            return
        if (bar["close"] if entry_bar else bar["low"]) <= self.stop:
            self.lo = min(self.lo, self.stop)
            self.sell(self.left, min(self.stop, self.fill if entry_bar else bar["open"]), day, m, self._stop_reason(day))
            return
        self.hi = max(self.hi, bar["high"])
        self.lo = min(self.lo, bar["close"] if entry_bar else bar["low"])
        if m < C.CARRY_CHECK:
            self._partials(day, m)
        self.last = bar["close"]


def carry_block(day, notional):
    """engine.carry_policy without the earnings calendar: "" when the position may stay overnight."""
    if notional > S.CARRY_MAX_NOTIONAL:
        return "over the $5,000 overnight cap"
    nxt = sessions.next_trading_day(day)
    if nxt != day + dt.timedelta(days=1):
        return "weekend or holiday next"
    return "half day next" if sessions.is_half_day(nxt) else ""


def rth(bars):
    return {minutes_et(b["t"]): b for b in bars if b["session"] == "RTH"}


def alone(rp, pos, limit=60):
    """Run one position to its end by itself (the other version of an entry): net R."""
    day, first = pos.day0, True
    for _ in range(limit):
        bars = rp.intra[pos.ticker].on(day)
        by = rth(bars)
        if not first:
            pos.new_day(bars, day)
        for m in range(pos.m0 if first else C.RTH_OPEN, C.RTH_CLOSE, 5):
            entry_bar = first and m == pos.m0
            if not entry_bar:
                pos.at_open(day, m, by.get(m))
                if pos.left:
                    pos.decide(day, m, bars, 0.0)
            pos.in_bar(day, m, by.get(m), entry_bar)
            if not pos.left:
                return pos.pnl / pos.risk
        day, first = sessions.next_trading_day(day), False
        if day > rp.intra[pos.ticker].dates[-1]:
            break
    return pos.pnl / pos.risk


def run_day(rp, day, ms, hist, rec):
    """One day: positions held from yesterday, then the plan's names. ms None = no new trades today."""
    held = list(rp.open)
    for p in held:
        p.new_day(rp.intra[p.ticker].on(day), day)
    today, touched, final, dropped = [], list(held), [], set()
    prior = sessions.prev_trading_day(day)
    cats = {}
    if ms:
        final = list(ms["final"])
        cats = rp.catalysts.get(final, day, prior, "09:15") if final else {}
        for t in [t for t in final if cats[t]["trap"]]:
            final.remove(t)
            dropped.add(t)
            rec["notes"].append(f"{t}: catalyst trap")
        ms = {**ms, "final": final, "all_rows": dict(ms["all_rows"])}
        rec["rechecked"] = {}
    bars, by = {}, {}

    def load(t):
        if t not in bars:
            bars[t] = rp.intra[t].on(day) if t in rp.intra else []
            by[t] = rth(bars[t])
        return by[t]

    halted = ms is None
    for m in range(C.RTH_OPEN, C.RTH_CLOSE, 5):
        live = [p for p in touched if p.left]
        for p in live:
            p.at_open(day, m, load(p.ticker).get(m))
        if touched and sum(p.day_pnl() for p in touched) <= -S.DAILY_MAX_LOSS:
            still = [p for p in touched if p.left]
            for p in still:
                p.sell(p.left, p.last, day, m, "Manual")
            if still:
                rec["notes"].append(f"{hhmm(m)}: -$500 day loss, all closed")
            halted = True
        for p in live:
            if p.left:
                p.decide(day, m, bars[p.ticker], sum(x.left * x.last for x in touched if x is not p and x.carry_day == day))
        if not halted and m < C.RECHECK_UNTIL and len(final) < C.MAX_TRADES_PER_DAY and len(today) < C.MAX_TRADES_PER_DAY:
            _recheck(rp, day, prior, m, ms, final, dropped, cats, load, bars, rec)
        new = []
        if not halted and rp.a_start <= m <= LAST_ENTRY_BAR:
            new = _entries(rp, day, m, ms, final, cats, today, touched, hist, load, bars, rec)
        for p in live:
            p.in_bar(day, m, by[p.ticker].get(m))
        for p in new:
            p.in_bar(day, m, by[p.ticker].get(m), entry_bar=True)
    rec["final"] = list(final)
    for p in touched:
        if not p.left:
            finish(p)
        elif p.carry_day != day:       # its last bars are missing, so no 15:45 decision: close at the last price
            p.sell(p.left, p.last, day, C.CARRY_CHECK, "Time 3:51")
            finish(p)
    rp.open = [p for p in touched if p.left]


def _recheck(rp, day, prior, m, ms, final, dropped, cats, load, bars, rec):
    prices = {}
    for t in ms["all_rows"]:
        if t not in final and t not in dropped and m in load(t):
            prices[t] = load(t)[m]["open"]
    found = morning.recheck(ms, prices, hhmm(m))
    if not found:
        return
    got = rp.catalysts.get(list(found), day, prior, hhmm(m))
    slots = C.MAX_TRADES_PER_DAY - len(final)
    for t, row in found.items():
        if got[t]["trap"]:
            dropped.add(t)
            rec["notes"].append(f"{t}: catalyst trap ({hhmm(m)})")
        elif slots > 0:
            slots -= 1
            highs = [b["high"] for b in bars[t] if minutes_et(b["t"]) < m]
            row["recheck"]["level"] = max([row["pmh"], prices[t]] + highs)     # buy only on a fresh break
            ms["all_rows"][t] = row
            final.append(t)          # ms["final"] is this same list
            cats[t] = got[t]
            rec["rechecked"][t] = hhmm(m)


def _entries(rp, day, m, ms, final, cats, today, touched, hist, load, bars, rec):
    new = []
    for t in final:
        still_open = [p for p in touched if p.left]
        if len(today) >= C.MAX_TRADES_PER_DAY or len(still_open) >= S.MAX_OPEN_POSITIONS:
            break
        cur = load(t).get(m)
        if cur is None or any(p.ticker == t for p in today):
            continue
        row = ms["all_rows"][t]
        if t not in hist:
            hist[t] = rp.intra[t].window(day, 16)
        st = rp._trigger(day, t, row, bars[t], hist[t], m, cur, ms["spy"])
        if not st:
            continue
        if any(p.ticker == t for p in still_open):     # live, Alpaca refuses a buy while this stock's stop order rests
            rec["notes"].append(f"{t} {hhmm(m)}: breakout of a stock already held overnight, not bought again")
            continue
        budget = S.DAILY_MAX_LOSS + sum(p.day_pnl() for p in touched) - sum(p.open_risk() for p in still_open)
        if budget < S.MIN_RISK:
            rec["notes"].append(f"{t} {hhmm(m)}: budget ${budget:.0f} < ${S.MIN_RISK}")
            continue
        boxes = {**{int(k): v for k, v in row["boxes"].items()}, 6: cats[t]["catalyst"]}
        grade = "A+" if all(boxes.values()) else "Normal"
        risk, outside = C.risk_for(grade, ms["spy"])
        risk = min(risk, budget, C.RISK_APLUS)

        def make(v):
            try:
                p = Position(day, m, t, v, st["entry"], cur, st["stops"][v], risk)
            except ValueError:       # the stop rounds to the entry price
                return None
            return p if p.qty > 0 else None

        made = {v: p for v in ("A", "B") if (p := make(v))}
        real, other = trigger.choose([v for v in st["eligible"] if v in made], rp.ab_last)
        if not real:
            continue
        if other:
            rp.ab_last = real       # alternation advances on paired days only (engine.enter)
        p = made.pop(real)
        p.trade = {"id": f"{day}-{t}-{real}", "date": day.isoformat(), "ticker": t, "version": real, "shadow": other,
                   "grade": grade, "catalyst": cats[t]["type"], "outside_spy_rule": outside, "old_high": st["old_high"],
                   "entry_time": hhmm(m), "entry": p.fill, "stop": p.stop0, "qty": p.qty, "risk_planned": round(risk, 2),
                   "risk_actual": round(p.risk, 2), "status": "open", "gap": row.get("gap"), "pm_rvol": row.get("pm_rvol"),
                   "rvol_b": st["rvol_b"], "vol_ok": st["vol_ok"], "level": st["level"], "entry_min": m,
                   "recheck": rec["rechecked"].get(t, ""),
                   "other_version_r": {v: round(alone(rp, x), 3) for v, x in made.items()}}
        new.append(p)
        today.append(p)
        touched.append(p)
        rp.trades.append(p.trade)
        rec["trades"].append(p.trade["id"])
    return new


def finish(p):
    """Write the result into the trade row (also for a position still open when the bars end)."""
    if p.left:
        d, m, why = None, None, "Still open (marked)"
    else:
        _q, _px, d, m, why = p.sales[-1]
    per = p.fill - p.stop0
    r = p.pnl / p.risk
    p.trade.update(pnl=round(p.pnl, 2), r=round(r, 3), fee_r=round(p.cost / p.risk, 3),
                   r_gross=round(r + p.cost / p.risk, 3), mfe_r=round((p.hi - p.fill) / per, 2),
                   mae_r=round((p.lo - p.fill) / per, 2), exit_reason=why, exit_time=hhmm(m) if m is not None else "",
                   exit_date=d.isoformat() if d else "", nights=p.nights, carry_no=p.why, status="closed")

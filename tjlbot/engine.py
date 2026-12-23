"""The bot's trading day. Every rule decision is made by tjl/ (after_close, morning, trigger, manage, shadow), the
same code the manual routines use; this file only fetches data, places Alpaca orders and keeps state.

State (all JSON, under <state_dir>/runs/tjl-bot/):
  book.json            open/closed trades across days, A/B alternation, test starting equity
  <date>/day.json      the day's counters, plan, halts, skipped setups
  <date>/after_close.json, morning.json   the tjl states (same format as the manual routine)
  <date>/events.jsonl  every decision, order and error
  <date>/report.md, notion_rows.json      end-of-day output (rows in the TJL Trades schema)
Orders per trade: a market buy, one GTC stop for the whole position, market sells for partials and exits.
Client ids "<date>-<ticker>-<version>-<E|S|P|X><n>" let a restarted job rebuild its trades.
"""
import datetime as dt
import json
import os
import time
import traceback

from tjl import after_close, manage, morning, sessions, shadow, trigger
from tjl import config as C
from tjl.webull import ET, minutes_et

from . import alerts, catalyst, risk, report, shortwatch, weekly
from . import settings as S
from .broker import AlpacaError
from .market import et

HERE = os.path.dirname(os.path.abspath(__file__))
TERMINAL = {"filled", "canceled", "expired", "rejected", "replaced", "done_for_day"}
RESTING = {"new", "accepted", "held"}   # a stop that just sits at the broker: no fill yet, no replace pending
# Events that mean a trade's execution went off-plan: its Notion row gets "Rule followed" = NO with the reasons
# (go/no-go criterion 4), so an execution problem is never mistaken for the strategy's result.
DEVIATIONS = ("order error", "stop missing", "stop adopted", "stop restored", "entry failed", "unplanned carry",
              "partial skipped", "partial recovered", "closed outside")


def cents(p):
    return round(p + 1e-9, 2)


def hhmm(t):
    return f"{t.hour:02d}:{t.minute:02d}"


def mins(t):
    return t.hour * 60 + t.minute


def _load(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=1, default=str)
    os.replace(tmp, path)


def split_legs(qty, version, partial_prices):
    """A: thirds, TP at +1R and +2R, last third stop only. B: one third TP at +0.75R, the rest stop only."""
    if version == "A":
        q1 = q2 = qty // 3
        parts = [(1, q1, partial_prices[0]), (2, q2, partial_prices[1]), (3, qty - q1 - q2, None)]
    else:
        q1 = qty // 3
        parts = [(1, q1, partial_prices[0]), (2, qty - q1, None)]
    return [p for p in parts if p[1] > 0]



def load_caps(state_dir):
    """Market caps by ticker: tjl-state's caps.json (refreshed by the 16:37 task) wins; any name it lacks falls back
    to the repo's snapshot (tjlbot/caps.json), so a name added to the stock list is never screened out as "cap < $1B"
    only because the daily refresh hasn't covered it yet."""
    out = {}
    for path in (os.path.join(HERE, "caps.json"), os.path.join(state_dir, "caps.json")):
        c = _load(path, None) or {}
        out.update({t: v for t, v in c.get("caps", c).items() if isinstance(v, (int, float)) and v > 0})
    return out

class Bot:
    def __init__(self, api, market, state_dir, clock=None, sleep=time.sleep, sync=None, log=print, notify=None):
        self.api, self.mk = api, market
        self.notify = notify          # push alerts (tjlbot/alerts.py); None = off
        self.state_dir = state_dir
        self.root = os.path.join(state_dir, "runs", "tjl-bot")
        self.clock = clock or (lambda: dt.datetime.now(ET))
        self.sleep, self.sync, self.log = sleep, sync, log
        self.book = _load(self._p("book.json"), {"trades": {}, "ab_last": None})
        self.book.pop("start_equity", None)   # an account balance has no place on the public state branch (audit 12-03)
        self.day = self.clock().date()
        self.dd = os.path.join(self.root, self.day.isoformat())
        self.daily = _load(os.path.join(self.dd, "day.json"), {
            "date": self.day.isoformat(), "orders": 0, "halted": None, "plan_done": False, "eod_done": False,
            "final": [], "catalyst": {}, "skipped": {}, "notes": []})
        self.plan = _load(os.path.join(self.dd, "morning.json"), None)
        self.hist = {}
        self.close_min, self.half = 16 * 60, False
        self.errors = 0
        self.ticks, self.last_beat = 0, None

    # ---------- plumbing ----------
    def _p(self, name):
        return os.path.join(self.root, name)

    def save(self):
        _save(self._p("book.json"), self.book)
        _save(os.path.join(self.dd, "day.json"), self.daily)

    def event(self, kind, **kw):
        rec = {"ts": self.clock().isoformat(timespec="seconds"), "kind": kind, **kw}
        os.makedirs(self.dd, exist_ok=True)
        with open(os.path.join(self.dd, "events.jsonl"), "a") as f:
            f.write(json.dumps(rec, default=str) + "\n")
        self.log(f"[{rec['ts']}] {kind}: " + ", ".join(f"{k}={v}" for k, v in kw.items()))
        tr = self.book["trades"].get(kw.get("trade")) if kind in DEVIATIONS else None
        if tr is not None:
            note = f"{kind} {rec['ts'][5:16]}: {kw.get('error') or kw.get('why') or kw.get('status') or ''}"[:200]
            tr.setdefault("deviations", []).append(note)
        if self.notify:
            try:
                self.notify(alerts.message(kind, rec))
            except Exception as e:   # noqa: BLE001  an alert must never stop trading
                self.log(f"alert failed: {e!r}"[:200])

    def _sync(self, force=False):
        if self.sync:
            try:
                self.sync(force)
            except Exception as e:   # noqa: BLE001  (a failed push must never stop trading)
                self.log(f"sync failed: {e}")

    def checkpoint(self):
        """Save and push the state now. Used after every change at the broker (stop moves, partials, carries) so a
        runner that dies between the 10-minute syncs can't leave the next job with a stale stop id."""
        self.save()
        self._sync(force=True)

    def flags(self):
        return {f: os.path.exists(os.path.join(self.state_dir, f)) for f in ("HALT", "FLATTEN")}

    def trades(self, *status):
        return [t for t in self.book["trades"].values() if not status or t["status"] in status]

    def trades_today(self):
        return [t for t in self.book["trades"].values() if t["date"] == self.day.isoformat() and t["status"] != "failed"]

    # ---------- calendar ----------
    def load_calendar(self):
        cal = self.api.calendar(self.day, self.day)
        if not cal or cal[0]["date"] != self.day.isoformat():
            return False
        hh, mm = map(int, cal[0]["close"].split(":"))
        self.close_min = hh * 60 + mm
        self.half = self.close_min < 16 * 60
        return True

    def flatten_at(self):
        return min(S.FLATTEN_AT, self.close_min - 10)

    # ---------- premarket ----------
    def premarket(self):
        day = self.day
        if self.half:   # doc: no Trend Join trades on half days
            self.daily.update(plan_done=True, final=[])
            self.event("plan", final=[], why="half day: no new trades")
            self.save()
            return []
        daily = self.mk.daily(C.UNIVERSE + S.ETFS, day)
        stock = {s: b for s, b in daily.items() if s in C.TICKER_GROUP}
        etf = {s: b for s, b in daily.items() if s in S.ETFS}
        caps = load_caps(self.state_dir)
        earn = self.earnings()
        snap = {t: {"market_value": caps.get(t, 0)} for t in C.UNIVERSE}
        ac = after_close.run(stock, etf, snap, {t: v for t, v in earn.items() if t in stock})
        step1 = ac["step1_pass"]
        fetch = list(step1)
        hist = self.mk.hist5(fetch, day) if fetch else {}
        pre_today = self.mk.premarket(fetch, day, S.PM_DATA_TO) if fetch else {}
        prior = dt.date.fromisoformat(ac["session"])
        pre = {}
        for t in fetch:
            bars = hist.get(t, []) + pre_today.get(t, [])
            pre[t] = bars
            rth = [b for b in bars if b["date"] == prior and b["session"] == "RTH"]
            if rth:   # prior-day high/low from regular-hours bars (the doc's levels are RTH levels)
                lv = ac["all"][t]["levels"]
                lv["pdh"], lv["pdl"] = max(b["high"] for b in rth), min(b["low"] for b in rth)
        ms = morning.run(ac, {}, pre, day, now=S.PM_DATA_TO)
        _save(os.path.join(self.dd, "after_close.json"), ac)
        _save(os.path.join(self.dd, "morning.json"), ms)
        self.plan = ms
        final = list(ms["final"])
        cats = {}
        if final:
            cats = self.catalysts(final)
        for t in list(final):
            if cats[t]["trap"]:
                final.remove(t)
                self.daily["skipped"][t] = {"why": f"catalyst trap: {cats[t]['headline']}"}
        self.hist = {t: hist.get(t, []) for t in final}
        self.daily.update(plan_done=True, final=final, catalyst=cats, spy=ms["spy"]["state"])
        self.event("plan", final=final, spy=ms["spy"]["state"], step1=len(step1),
                   gappers=[r["ticker"] for r in ms["rows"] if r["gap"] >= C.GAP_MIN])
        self.save()
        self._sync(force=True)
        return final

    def catalysts(self, names):
        """Headlines since the prior session's close, classified per name (box 6; a trap drops the name)."""
        prior = dt.date.fromisoformat(self.plan["prior_session"])
        news = self.mk.news(names, et(prior, "16:00"), self.clock())
        return {t: catalyst.classify([n for n in news if t in (n.get("symbols") or [])], t) for t in names}

    def recheck_due(self, m):
        if self.plan is None or self.half or self.daily["halted"] or not C.RTH_OPEN <= m < C.RECHECK_UNTIL:
            return False
        if len(self.daily["final"]) >= C.MAX_TRADES_PER_DAY or len(self.trades_today()) >= C.MAX_TRADES_PER_DAY:
            return False
        last = self.daily.get("recheck_at")
        return last is None or m - last >= C.RECHECK_EVERY

    def recheck(self, now):
        """9:30-12:00 ET, every 5 min (user 2026-12-11): the names not on the list, checked again with the morning
        rules on the live price (tjl.morning.recheck). A name that passes joins the list after the trap check."""
        m = mins(now)
        self.daily["recheck_at"] = m
        self.daily["rechecks"] = self.daily.get("rechecks", 0) + 1
        names = [t for t in self.plan["all_rows"] if t not in self.daily["final"] and t not in self.daily["skipped"]]
        if not names:
            return
        last = self.mk.last(names)
        prices = {t: px for t, (px, ts) in last.items()
                  if px and ts and (now - ts).total_seconds() <= S.STALE_TRADE_SEC}
        new = morning.recheck(self.plan, prices, hhmm(now))
        slots = C.MAX_TRADES_PER_DAY - len(self.daily["final"])
        added = []
        if new:
            cats = self.catalysts(list(new))
            for t in new:
                if cats[t]["trap"]:
                    self.daily["skipped"][t] = {"why": f"catalyst trap: {cats[t]['headline']}", "time": hhmm(now)}
                    continue
                if len(added) < slots:
                    added.append(t)
                    self.daily["catalyst"][t] = cats[t]
        if added:
            # Buy only on a fresh break: the trigger must clear the high as it stood when the name was added
            # (premarket high and today's high so far, current bar included), never on the adding tick itself.
            bars, _cut, _last = self.mk.today(added, self.day)
            for t in added:
                row = new[t]
                highs = [b["high"] for b in bars.get(t, []) if b["date"] == self.day]
                row["recheck"]["level"] = round(max([row["pmh"], prices[t]] + highs), 4)
                self.plan["all_rows"][t] = row
                self.plan["final_rows"][t] = row
            self.plan["rows"] = [self.plan["all_rows"].get(r["ticker"], r) for r in self.plan["rows"]]
            self.daily["final"] += added
            self.plan["final"] = list(self.daily["final"])
            _save(os.path.join(self.dd, "morning.json"), self.plan)
            self.event("recheck", added=added, checked=len(prices), rows={t: new[t]["recheck"] for t in added})
            self.save()
            self._sync(force=True)

    def earnings(self):
        e = _load(os.path.join(self.state_dir, "earnings.json"), {})
        return e.get("earnings", e) if isinstance(e, dict) else {}

    def hist_for(self, names):
        missing = [t for t in names if t not in self.hist]
        if missing:
            h = self.mk.hist5(missing, self.day)
            for t in missing:
                self.hist[t] = h.get(t, [])
        return {t: self.hist[t] for t in names}

    # ---------- the loop ----------
    def run_until(self, end_min, eod=False):
        while True:
            now = self.clock()
            m = mins(now)
            if eod and m >= S.EOD_AT and not self.trades("open", "pending") or (eod and m >= S.DAY_END - 2):
                self.eod()
                return
            if m >= end_min or (not eod and self.idle(m)):
                break
            try:
                self.tick(now)
                self.errors = 0
            except Exception as e:   # noqa: BLE001  stops sit at the broker; keep going, log, no entries for a while
                self.errors += 1
                self.event("error", where="tick", error=repr(e), trace=traceback.format_exc(limit=3)[-600:])
            self.heartbeat(now)
            self.save()
            self._sync()
            self.sleep(S.LOOP_SECONDS)
        self.save()
        self._sync(force=True)

    def idle(self, m):
        """Nothing left to do today: the re-check window is over, no name is flagged and nothing is open."""
        return m >= C.RECHECK_UNTIL and not self.daily["final"] and not self.trades("open", "pending")

    def heartbeat(self, now):
        """Proof the 30 s loop is alive (audit 12-03: 3 h with no trace). day.json gets the last tick time, so the
        10-minute state commit changes even on a quiet afternoon; events.jsonl gets a line every HEARTBEAT_SECONDS
        with the HALT/FLATTEN flags as the job sees them (the 60 s pull from tjl-state)."""
        self.ticks += 1
        self.daily["last_tick"] = now.isoformat(timespec="seconds")
        if self.last_beat is None or (now - self.last_beat).total_seconds() >= S.HEARTBEAT_SECONDS:
            self.last_beat = now
            fl = self.flags()
            self.event("heartbeat", ticks=self.ticks, errors=self.errors, open=[t["id"] for t in self.trades("open")],
                       halt=fl["HALT"], flatten=fl["FLATTEN"], halted=self.daily["halted"])

    def test_pnl(self, acct):
        """P&L since the test started, without storing a balance: closed trades of earlier days (P&L from fills)
        plus today's account change (realized and open)."""
        today = self.day.isoformat()
        past = sum(t["pnl"] for t in self.book["trades"].values()
                   if t.get("pnl") is not None and t["date"] < today and t["status"] == "closed")
        return past + risk.day_pnl(acct)

    def tick(self, now):
        m = mins(now)
        fl = self.flags()
        acct = self.api.account()
        positions = self.api.positions()
        self.reconcile(positions, now)
        positions = self.api.positions()
        live = self.trades("open")
        if fl["FLATTEN"] or risk.breached(acct):
            why = "FLATTEN file" if fl["FLATTEN"] else f"daily loss {risk.day_pnl(acct):+.0f} reached -${S.DAILY_MAX_LOSS}"
            if live or not self.daily["halted"]:
                self.event("kill", why=why, closing=[t["id"] for t in live])
            for t in live:
                self.close(t, "Manual", why)
            self.daily["halted"] = why
            return
        if live and m >= C.RTH_OPEN:   # before 9:30 only the broker stops act: no exits or partials on premarket bars
            bars, _cut, last = self.mk.today(sorted({t["ticker"] for t in live}), self.day)
            pos = {p["symbol"]: p for p in positions}
            for t in live:
                self.manage(t, bars, last, pos.get(t["ticker"]), now)
        if not fl["HALT"] and self.recheck_due(m):
            self.recheck(now)
        if self.entry_allowed(now, acct, fl):
            self.scan_entries(now, acct)

    # ---------- entries ----------
    def entry_allowed(self, now, acct, fl):
        m = mins(now)
        if self.half or not self.daily["final"] or self.errors >= 3:
            return False
        if fl["HALT"] or self.daily["halted"]:
            return False
        if not (C.WINDOW["A"][0] <= m <= C.WINDOW["A"][1]):
            return False
        if len(self.trades_today()) >= C.MAX_TRADES_PER_DAY or len(self.trades("open", "pending")) >= S.MAX_OPEN_POSITIONS:
            return False
        if self.daily["orders"] >= S.MAX_ORDERS_PER_DAY:
            return False
        if self.test_pnl(acct) <= S.TEST_DRAWDOWN_PAUSE:
            self.daily["halted"] = "test drawdown reached -$3,000: paused for review (go/no-go rule)"
            self.event("kill", why=self.daily["halted"])
            return False
        return True

    def scan_entries(self, now, acct):
        done = {t["ticker"] for t in self.trades_today()}
        names = [t for t in self.daily["final"] if t not in done]
        if not names:
            return
        positions = self.api.positions()
        stops = {t["ticker"]: t["stop_now"] for t in self.trades("open")}
        budget = risk.budget(acct, positions, stops)
        if budget < S.MIN_RISK:
            if not self.daily.get("budget_note"):
                self.daily["budget_note"] = True
                self.event("no entries", why=f"daily loss budget left ${budget:.0f} < ${S.MIN_RISK}")
            return
        bars, cutoff, last = self.mk.today(names, self.day)
        hist = self.hist_for(names)
        for t in names:
            px, ts = last.get(t, (None, None))
            if not px or (now - ts).total_seconds() > S.STALE_TRADE_SEC:
                continue
            cat = self.daily["catalyst"].get(t, {})
            try:
                st = trigger.run(t, self.plan, bars, hist, px, hhmm(now), day_pnl=risk.day_pnl(acct),
                                 trades_today=len(self.trades_today()), prev_version=self.book["ab_last"],
                                 catalyst=bool(cat.get("catalyst")), catalyst_text=cat.get("headline", ""),
                                 catalyst_type=cat.get("type", "None"), sz_decimals=0, max_lev=C.LEV_MAX,
                                 vol_cutoff=cutoff, price_round=cents, risk_cap=min(budget, C.RISK_APLUS))
            except ValueError as e:
                self.event("trigger skipped", ticker=t, why=str(e))
                continue
            if not st["real"]:
                if st["holds"] and t not in self.daily["skipped"]:
                    why = "; ".join(st["blocks"]) or "; ".join(
                        f"{v}: " + ", ".join(k for k, ok in c.items() if not ok) for v, c in st["conditions"].items())
                    self.daily["skipped"][t] = {"why": why, "time": hhmm(now), "st": _slim(st)}
                    self.event("setup not taken", ticker=t, why=why)
                continue
            self.enter(st, now)
            return   # one entry per tick; the budget is recomputed next tick

    def enter(self, st, now):
        """Market buy, then one GTC stop for the whole position.
        Partial targets are taken by the bot (stop shrunk first, then a market sell), so open sell orders never exceed
        the position and no buy ever meets a resting sell order (Alpaca's wash-trade check)."""
        v = st["real"]
        leg = st["legs"][v]
        qty = int(leg["quantity"])
        stop = leg["liquid_stop"]
        ref = float(leg["liquid_entry_ref"])          # the last price the trigger decided on
        tid = f"{st['date']}-{st['ticker']}-{v}"
        prev = self.book["trades"].get(tid) or {}     # a failed entry earlier today: keep counting client ids
        t = {"id": tid, "date": st["date"], "ticker": st["ticker"], "version": v, "shadow": st["shadow"],
             "grade": st["grade"], "status": "pending", "entry_time": now.isoformat(), "st": _slim(st),
             "risk_planned": leg["risk"], "stop0": stop, "stop_now": stop, "partials_filled": 0, "targets": [],
             "entry_id": None, "stop_id": None, "order_ids": list(prev.get("order_ids", [])), "n": prev.get("n", 0),
             "catalyst": self.daily["catalyst"].get(st["ticker"], {}),
             "entry_ref": ref}
        self.book["trades"][tid] = t
        self.save()
        order = {"symbol": st["ticker"], "qty": str(qty), "side": "buy", "type": "market", "time_in_force": "day"}
        r = self._submit(t, order, "E")
        if not r:
            t["status"] = "failed"
            self.save()
            return
        t["entry_id"] = r["id"]
        self.save()
        o = self._await(r["id"])
        if o["status"] != "filled":
            self.api.cancel(r["id"])
            o = self._await_entry(r["id"])   # a cancel is asynchronous: shares can still fill until it settles
        filled = int(float(o.get("filled_qty") or 0))
        if not filled:
            t["status"] = "failed"
            self.event("entry failed", trade=tid, status=o["status"])
            self.save()
            return
        self._opened(t, filled, float(o["filled_avg_price"]))
        if st["shadow"]:
            self.book["ab_last"] = v     # alternation advances on paired days only (audit I3)
        self.event("entry", trade=tid, grade=st["grade"], qty=filled, fill=round(t["fill"], 2), stop=stop,
                   order_id=r["id"], client_order_id=r.get("client_order_id"), order_type=order["type"],
                   last=ref, trigger_level=st.get("trigger_level"), slip=round(t["fill"] - ref, 4),
                   slip_r=round((t["fill"] - ref) / max(ref - stop, 0.01), 4),
                   risk=t["risk_actual"], targets=[(x["n"], x["qty"], x["price"]) for x in t["targets"]],
                   shadow=st["shadow"], catalyst=t["catalyst"].get("type"),
                   outside_spy_rule=bool(st.get("outside_spy_rule")))
        if not self.place_stop(t):
            self.close(t, "Manual", "the stop order was rejected, so the position was closed")
        self.save()
        self._sync(force=True)

    def _opened(self, t, filled, fill):
        prices = [p["price"] for p in t["st"]["legs"][t["version"]]["partials"]]
        t.update(fill=round(fill, 4), qty=filled, qty_open=filled, status="open",
                 risk_actual=round(filled * (fill - t["stop0"]), 2),     # audit I6: R uses the risk at the fill
                 targets=[{"n": n, "qty": q, "price": tp, "done": False}
                          for n, q, tp in split_legs(filled, t["version"], prices) if tp])

    def _submit(self, t, order, tag, retries=0):
        """retries: how often to retry, 1 s apart, an order refused for "insufficient qty" (shares still held by an
        order Alpaca is replacing or cancelling; it does both asynchronously)."""
        for attempt in range(retries + 1):
            t["n"] += 1
            o = dict(order, client_order_id=f"{t['id']}-{tag}{t['n']}")
            try:
                r = self.api.submit(o)
            except AlpacaError as e:
                if attempt < retries and e.code == 403 and "insufficient qty" in str(e):
                    self.event("order retry", trade=t["id"], order=tag, error=str(e)[:300])
                    self.sleep(1)
                    continue
                self.event("order error", trade=t["id"], order=tag, error=str(e))
                return None
            self.daily["orders"] += 1
            t["order_ids"].append(r["id"])
            return r
        return None

    def _await_entry(self, oid):
        """Counted reads (not a clock) so tests don't wait: about S.ENTRY_WAIT_SEC seconds on the real broker."""
        for _ in range(S.ENTRY_WAIT_SEC):
            o = self.api.order(oid)
            if o["status"] in TERMINAL:
                return o
            self.sleep(1)
        return self.api.order(oid)

    def _await(self, oid, timeout=45):
        end = time.monotonic() + timeout
        while True:
            o = self.api.order(oid)
            if o["status"] in TERMINAL or time.monotonic() > end:
                return o
            self.sleep(1)

    def place_stop(self, t):
        for _ in range(2):
            r = self._submit(t, {"symbol": t["ticker"], "qty": str(t["qty_open"]), "side": "sell", "type": "stop",
                                 "stop_price": f"{t['stop_now']:.2f}", "time_in_force": "gtc"}, "S")
            if r:
                t["stop_id"] = r["id"]
                self.event("stop placed", trade=t["id"], qty=t["qty_open"], stop=t["stop_now"], order_id=r["id"],
                           client_order_id=r.get("client_order_id"))
                return True
        return False

    # ---------- management ----------
    def manage(self, t, bars, last, pos, now):
        m = mins(now)
        today = self.day.isoformat()
        qty = int(float(pos["qty"])) if pos else 0
        price = last.get(t["ticker"], (None, None))[0] or (float(pos["current_price"]) if pos else None)
        if not qty or not price:
            return
        t["qty_open"] = qty
        if t["date"] != today and t.get("carry_date") != sessions.prev_trading_day(self.day).isoformat():
            why = (f"unplanned carry: no 15:45 decision kept it (last carry check {t.get('carry_checked') or 'none'}); "
                   "it should have been flat by 15:51")
            self.event("unplanned carry", trade=t["id"], why=why)
            self.close(t, "Overnight exit", why)
            return
        if m >= self.flatten_at():
            if t.get("carry_date") != today:
                self.close(t, "Time 3:51", "flat by 15:51")
            return
        if m >= C.CARRY_CHECK and not self.half:
            if t.get("carry_checked") != today:
                self.carry_decision(t, bars, price, qty, now)
            return
        entry_bar_end = dt.datetime.fromisoformat(t["entry_time"]).replace(second=0, microsecond=0)
        entry_bar_end += dt.timedelta(minutes=5 - entry_bar_end.minute % 5)
        highs = [b["high"] for b in bars.get(t["ticker"], []) if b["t"] >= entry_bar_end and b["volume"] > 0]
        t["hi_seen"] = max([t.get("hi_seen") or 0, price] + highs)
        self.take_partials(t)
        qty = t["qty_open"]
        res = manage.run(self._for_manage(t), bars, hhmm(now), qty, t["stop_now"], price, fill_price=t["fill"],
                         sz_decimals=0, today=self.day, partials_filled=t["partials_filled"], price_round=cents)
        for a in res["actions"]:
            if a["do"] == "move stop" and a["to"] > t["stop_now"]:
                self.move_stop(t, a["to"], a["why"])
            elif a["do"] == "close":
                self.close(t, "Overnight exit" if t["date"] != today else "Trail", a["why"])

    def take_partials(self, t):
        """Shrink the stop, wait until Alpaca has done it, then sell the partial at market. Alpaca replaces orders
        asynchronously: until the old stop shows "replaced" it still holds the shares, and a sale is refused with
        "insufficient qty" (smoke run 2026-12-01). If the sale is still refused, the stop goes back over the whole
        position, so no share is left without a stop; the next tick tries again."""
        for tg in t["targets"]:
            if tg["done"] or t["hi_seen"] < tg["price"] or tg["qty"] >= t["qty_open"]:
                continue
            keep = t["qty_open"] - tg["qty"]
            old = t["stop_id"]
            try:   # shrink the stop first, so the stop plus the sale never exceed the position
                r = self.api.replace(old, qty=keep)
                t["stop_id"] = r["id"]
                self.daily["orders"] += 1
            except AlpacaError as e:
                self.event("order error", trade=t["id"], action="partial: shrink stop", error=str(e))
                return
            if self._await(old, timeout=10).get("status") == "filled":   # the stop was hit meanwhile: nothing to sell
                self.event("partial skipped", trade=t["id"], target=tg["n"], why="the stop filled while it was shrunk")
                return
            r = self._submit(t, {"symbol": t["ticker"], "qty": str(tg["qty"]), "side": "sell", "type": "market",
                                 "time_in_force": "day"}, f"P{tg['n']}-", retries=5)
            if not r:
                self.restore_stop(t)
                return
            o = self._await(r["id"])
            tg.update(done=True, fill=o.get("filled_avg_price"))
            t["partials_filled"] += 1
            t["qty_open"] = keep
            self.event("partial", trade=t["id"], target=tg["n"], qty=tg["qty"], at=tg["price"], fill=tg["fill"])
            self.checkpoint()

    def restore_stop(self, t):
        """Put the stop back over every share still held (after a partial sale was refused)."""
        try:
            r = self.api.replace(t["stop_id"], qty=t["qty_open"])
        except AlpacaError as e:
            self.event("order error", trade=t["id"], action="partial refused: restore stop", error=str(e))
            return
        t["stop_id"] = r["id"]
        self.daily["orders"] += 1
        self.event("stop restored", trade=t["id"], qty=t["qty_open"], why="the partial sale was refused")
        self.checkpoint()

    def resize_stop(self, t, stop_qty):
        """Make the stop cover exactly the shares held (2026-12-17 review): a stop for fewer shares leaves some
        unprotected, one for more can be refused or sell shares the bot no longer holds. Only a resting stop (not
        partly filled, no replace pending) is resized, so it never races a partial sale in progress."""
        try:
            r = self.api.replace(t["stop_id"], qty=t["qty_open"])
        except AlpacaError as e:
            self.event("order error", trade=t["id"], action="resize stop to the position", error=str(e))
            return
        t["stop_id"] = r["id"]
        self.daily["orders"] += 1
        self.event("stop resized", trade=t["id"], was=stop_qty, qty=t["qty_open"],
                   why=f"the stop covered {stop_qty} shares, the position {t['qty_open']}")
        self.checkpoint()

    def _for_manage(self, t):
        st = json.loads(json.dumps(t["st"]))
        leg = st["legs"][t["version"]]
        leg["liquid_entry_ref"], leg["liquid_stop"], leg["quantity"] = t["fill"], t["stop0"], t["qty"]
        st["real"] = t["version"]
        return st

    def carry_decision(self, t, bars, price, qty, now):
        today = self.day.isoformat()
        t["carry_checked"] = today
        res = manage.run(self._for_manage(t), bars, hhmm(now), qty, t["stop_now"], price, fill_price=t["fill"],
                         sz_decimals=0, today=self.day, partials_filled=t["partials_filled"], price_round=cents)
        close = [a for a in res["actions"] if a["do"] == "close"]
        if close:
            self.event("carry check", trade=t["id"], carry=False, price=price, why=close[0]["why"])
            self.close(t, "Time 3:51", close[0]["why"])
            return
        ok, why = self.carry_policy(t, price, qty)
        if not ok:
            self.event("carry check", trade=t["id"], carry=False, price=price, why=f"carry rule passed but {why}")
            self.close(t, "Time 3:51", f"carry rule passed but {why}")
            return
        self.event("carry check", trade=t["id"], carry=True, price=price, why="; ".join(res["notes"]) or "carry rule passed")
        for a in res["actions"]:
            if a["do"] == "move stop" and a["to"] > t["stop_now"]:
                self.move_stop(t, a["to"], a["why"])
        t["carry_date"] = today
        t["carried"] = True
        self.event("carry", trade=t["id"], qty=qty, stop=t["stop_now"], notes=res["notes"])
        self.checkpoint()

    def carry_policy(self, t, price, qty):
        """Assumptions where the doc is silent (docs/tjl-bot.md): no carry into a weekend, holiday or half day, or
        into earnings; carried size capped so a 10% overnight gap stays within the $500 daily cap."""
        today = self.day.isoformat()
        pos = {p["symbol"]: p for p in self.api.positions()}
        others = sum(float(pos[x["ticker"]]["qty"]) * float(pos[x["ticker"]]["current_price"])
                     for x in self.trades("open") if x["id"] != t["id"] and x.get("carry_date") == today
                     and x["ticker"] in pos)
        if others + qty * price > S.CARRY_MAX_NOTIONAL:   # the cap is for everything held overnight together
            return False, (f"carried total ${others + qty * price:,.0f} (this ${qty * price:,.0f}) > "
                           f"${S.CARRY_MAX_NOTIONAL:,} carry cap")
        nxt = self.api.calendar(self.day + dt.timedelta(days=1), self.day + dt.timedelta(days=10))
        if not nxt or nxt[0]["date"] != (self.day + dt.timedelta(days=1)).isoformat():
            return False, "next session is not tomorrow (weekend or holiday)"
        if nxt[0]["close"] != "16:00":
            return False, "next session is a half day"
        info = _load(os.path.join(self.state_dir, "earnings.json"), None)
        if not isinstance(info, dict) or not info.get("as_of"):
            return False, "no earnings calendar (earnings.json) to check"
        age = (self.day - dt.date.fromisoformat(str(info["as_of"])[:10])).days
        if age > S.EARNINGS_MAX_AGE_DAYS:
            return False, f"earnings calendar is {age} days old (written by the 16:37 Claude task)"
        earn = info.get("earnings", {})
        when = str(earn.get(t["ticker"], ""))[:10]
        if when and when <= nxt[0]["date"]:
            return False, f"earnings {earn[t['ticker']]}"
        return True, ""

    def move_stop(self, t, to, why):
        to = cents(to)
        try:
            r = self.api.replace(t["stop_id"], stop_price=f"{to:.2f}")
        except AlpacaError as e:
            self.event("order error", trade=t["id"], action="move stop", error=str(e))
            return
        t["stop_id"] = r["id"]
        self.daily["orders"] += 1
        self.event("move stop", trade=t["id"], frm=t["stop_now"], to=to, why=why)
        t["stop_now"] = to
        self.checkpoint()

    def close(self, t, reason, why):
        """Cancel every open order for the ticker, not only the remembered stop (after a lost state sync the live
        stop can have another id and would keep the shares), wait until Alpaca has cancelled them, then sell."""
        self.cancel_all(t["ticker"])
        self.wait_no_orders(t["ticker"])
        pos = {p["symbol"]: p for p in self.api.positions()}.get(t["ticker"])
        qty = int(float(pos["qty"])) if pos else 0
        if qty > 0:
            r = self._submit(t, {"symbol": t["ticker"], "qty": str(qty), "side": "sell", "type": "market",
                                 "time_in_force": "day"}, "X", retries=5)
            if not r:
                t["qty_open"] = qty
                self.place_stop(t)    # the close failed: put a stop back over what is still held
                self.checkpoint()
                return
            o = self._await(r["id"])
            fill = float(o["filled_avg_price"]) if o.get("filled_avg_price") else None
            extra = {"fill": round(fill, 4) if fill else None, "order_id": r["id"],
                     "client_order_id": r.get("client_order_id"), "status": o.get("status")}
        else:
            extra = {}
        t["exit_reason"], t["exit_why"] = reason, why
        self.event("close", trade=t["id"], reason=reason, why=why, qty=qty, **extra)
        self.save()
        self._sync(force=True)

    # ---------- reconcile ----------
    def reconcile(self, positions, now):
        pos = {p["symbol"]: p for p in positions}
        mine = set()
        for t in self.trades("open", "pending"):
            mine.add(t["ticker"])
            if t["status"] == "pending":   # a job stopped mid-entry: rebuild from the client order ids
                try:
                    orders = self.api.orders("all", after=t["entry_time"], symbols=[t["ticker"]])
                except AlpacaError as e:
                    self.event("error", where="reconcile", error=str(e))
                    continue
                mine_o = [o for o in orders if (o.get("client_order_id") or "").startswith(t["id"] + "-")]
                entries = [o for o in mine_o if o["client_order_id"].startswith(t["id"] + "-E")]
                for o in entries:   # an entry left open by a job that died must not fill later, unwatched
                    if o["status"] not in TERMINAL:
                        self.api.cancel(o["id"])
                        o.update(self._await_entry(o["id"]))
                entry = max(entries, key=lambda o: float(o.get("filled_qty") or 0), default=None)
                filled = int(float(entry.get("filled_qty") or 0)) if entry else 0
                if not filled:
                    if t["ticker"] not in pos:
                        t["status"] = "failed"
                    continue
                t["entry_id"] = entry["id"]
                t["order_ids"] = [o["id"] for o in mine_o]
                self._opened(t, filled, float(entry["filled_avg_price"]))
                stop = next((o for o in mine_o if o["client_order_id"].startswith(t["id"] + "-S")
                             and o["status"] not in TERMINAL), None)
                t["stop_id"] = stop["id"] if stop else None
                self.event("entry recovered", trade=t["id"], qty=filled, stop=bool(stop))
            if t["ticker"] not in pos:
                t["status"] = "closed"
                t["closed_at"] = now.isoformat()
                t["qty_open"] = 0
                by = "bot" if t.get("exit_reason") else "broker"   # no exit reason yet: the stop filled at Alpaca
                stop_st = self.api.order(t["stop_id"]).get("status") if t.get("stop_id") and by == "broker" else None
                if by == "broker" and stop_st is not None and stop_st != "filled" and stop_st != "replaced":
                    # the stop didn't fill (still open, or cancelled by someone else): closed outside the bot
                    by = "outside"
                    t["exit_reason"], t["exit_why"] = "Manual", f"closed outside the bot (its stop was {stop_st})"
                    self.event("closed outside", trade=t["id"], why=t["exit_why"])
                if not t.get("exit_reason"):
                    s, f = t["stop_now"], t["fill"]
                    t["exit_reason"] = "Stop" if s < f - 0.005 else ("Breakeven" if abs(s - f) <= 0.01 else "Trail")
                    if t["date"] != self.day.isoformat():
                        t["exit_reason"] = "Overnight exit"
                self.cancel_all(t["ticker"])   # no orphan orders left behind
                self.event("closed", trade=t["id"], reason=t["exit_reason"], by=by)
                continue
            t["qty_open"] = int(float(pos[t["ticker"]]["qty"]))
            self._sync_partials(t)
            so = self.api.order(t["stop_id"]) if t.get("stop_id") else {}
            st = so.get("status")
            if st in RESTING and so.get("qty") and int(float(so["qty"])) != t["qty_open"]:
                self.resize_stop(t, int(float(so["qty"])))
                continue
            if st is None or (st in TERMINAL and st != "filled"):   # every position keeps a stop at the broker
                live_stop = self._live_stop(t["ticker"])
                if live_stop:   # the saved id is stale (lost sync): the stop at the broker is still there
                    t["stop_id"], t["stop_now"] = live_stop["id"], float(live_stop["stop_price"])
                    self.event("stop adopted", trade=t["id"], stop=t["stop_now"], qty=live_stop["qty"], was=st)
                    self.checkpoint()
                    continue
                self.event("stop missing", trade=t["id"], status=st)
                if not self.place_stop(t):
                    self.close(t, "Manual", "no stop at the broker and it could not be replaced")
                self.checkpoint()
        for sym, p in pos.items():   # the account is the bot's alone: nothing runs unmanaged
            if sym not in mine and float(p["qty"]) != 0:
                self.event("kill", why=f"unknown position {sym} {p['qty']}: closing it")
                self.cancel_all(sym)
                self.api.submit({"symbol": sym, "qty": str(abs(int(float(p["qty"])))),
                                 "side": "sell" if float(p["qty"]) > 0 else "buy", "type": "market",
                                 "time_in_force": "day",   # U = unknown position, labelled for the order history
                                 "client_order_id": f"{self.day.isoformat()}-{sym}-U-X{int(time.time() * 1000) % 10**8}"})

    def _live_stop(self, sym):
        stops = [o for o in self.api.orders("open", symbols=[sym])
                 if o["side"] == "sell" and o["type"] == "stop" and o["status"] not in TERMINAL]
        return stops[-1] if stops else None

    def _sync_partials(self, t):
        """Mark the partial targets the position size shows are already sold (a lost sync or a restart must not sell
        the same third twice)."""
        sold = (t.get("qty") or 0) - t["qty_open"]
        done = 0
        for tg in sorted(t.get("targets", []), key=lambda x: x["n"]):
            done += tg["qty"]
            if sold >= done and not tg["done"]:
                tg["done"] = True
                t["partials_filled"] = sum(1 for x in t["targets"] if x["done"])
                self.event("partial recovered", trade=t["id"], target=tg["n"], why="position already reduced")

    def wait_no_orders(self, sym, tries=20):
        """Alpaca cancels asynchronously ("pending_cancel"); wait until no order for the ticker is open."""
        for _ in range(tries):
            if not self.api.orders("open", symbols=[sym]):
                return True
            self.sleep(1)
        return False

    def cancel_all(self, sym):
        for o in self.api.orders("open", symbols=[sym]):
            for x in [o] + list(o.get("legs") or []):
                if x.get("status") not in TERMINAL:
                    self.api.cancel(x["id"])

    # ---------- end of day ----------
    def eod(self):
        if self.daily["eod_done"]:
            return
        today = self.day.isoformat()
        touched = [t for t in self.book["trades"].values() if t["status"] != "failed" and
                   (t["date"] == today or t["status"] == "open" or (t.get("closed_at") or "")[:10] == today)]
        for t in touched:
            try:
                fills = [f for f in self.api.fills(after=t["entry_time"]) if f["symbol"] == t["ticker"]]
            except AlpacaError as e:
                self.event("error", where="eod fills", error=str(e))
                fills = []
            report.apply_fills(t, fills)
        sims = {}
        traded = sorted({t["ticker"] for t in touched if t["date"] == today} |
                        {s for s in self.daily["skipped"] if self.daily["skipped"][s].get("st")})
        if traded:
            bars = self.mk._get(traded, "5Min", et(self.day, "04:00"), self.mk._sip_end(et(self.day, "16:00")))
            for t in touched:
                if t["date"] == today:
                    sims[t["id"]] = report.simulate(t["st"], bars.get(t["ticker"], []), self.day)
            for s, sk in self.daily["skipped"].items():
                if sk.get("st"):
                    sims["skip-" + s] = report.simulate(sk["st"], bars.get(s, []), self.day)
        try:
            self.daily["watch"] = self.watch(touched)
        except Exception as e:   # noqa: BLE001  the watch-only study must never cost the day's report
            self.event("error", where="eod watch", error=repr(e), trace=traceback.format_exc(limit=3)[-600:])
        try:
            self.daily["short_log"] = shortwatch.update(self.root, self.day, self.mk)   # log only, never an order
        except Exception as e:   # noqa: BLE001
            self.event("error", where="eod short log", error=repr(e), trace=traceback.format_exc(limit=3)[-600:])
        rows = report.notion_rows(self, touched, sims)
        _save(os.path.join(self.dd, "notion_rows.json"), rows)
        with open(os.path.join(self.dd, "report.md"), "w") as f:
            f.write(report.markdown(self, touched, sims) + "\n")
        self.daily["eod_done"] = True
        self.event("eod", trades=len(touched), rows=len(rows))
        if self.notify:
            try:
                self.notify(report.summary(self, touched))
            except Exception as e:   # noqa: BLE001
                self.log(f"alert failed: {e!r}"[:200])
        self.save()
        try:
            weekly.write(self.root, self.day)     # week-to-date summary; must never cost the day's report
        except Exception as e:   # noqa: BLE001
            self.event("error", where="eod weekly", error=repr(e))
        self._sync(force=True)

    # ---------- watch-only study (no orders) ----------
    def watch_candidates(self):
        """Names the bot watched but did not trade (user 2026-12-03, from the missed-trades review): every name that
        passed the morning rules but was not in the final 2 ("unranked"), and every universe name that gapped >= 3%
        by 9:00 but a rule filtered out ("filtered"), with the rule and its numbers. {ticker: info}"""
        plan = self.plan or {}
        if not plan.get("all_rows"):
            return {}
        taken = {t["ticker"] for t in self.trades_today()} | {k for k, v in self.daily["skipped"].items() if v.get("st")}
        rows, out = plan["all_rows"], {}
        ranked = [r["ticker"] for r in plan.get("rows", []) if r["core"] and not r.get("blocked")]
        for i, t in enumerate(ranked):
            r = rows[t]
            if t in taken or t in self.daily["final"]:
                continue
            if t in self.daily["skipped"]:   # dropped at 9:15 (catalyst trap)
                why = self.daily["skipped"][t]["why"]
                out[t] = {"kind": "filtered", "why": why, "gap": r["gap"], "pm_rvol": r.get("pm_rvol"),
                          "group": r.get("group")}
            elif t not in plan.get("final", []):
                out[t] = {"kind": "unranked", "why": f"ranked {i + 1} of {len(ranked)} (A+ boxes, then gap; "
                          f"max {C.MAX_TRADES_PER_DAY} trades a day)", "gap": r["gap"], "pm_rvol": r.get("pm_rvol"),
                          "group": r.get("group")}
        for t, r in rows.items():
            if not r["core"] and not r.get("tradable") and r["gap"] >= C.GAP_MIN and t not in taken:
                failed = ", ".join(k for k, ok in r["checks"].items() if not ok)
                out[t] = {"kind": "filtered", "why": f"morning rules: fails {failed}", "gap": r["gap"],
                          "pm_rvol": r.get("pm_rvol"), "group": r.get("group")}
        ac = _load(os.path.join(self.dd, "after_close.json"), None)
        if ac:   # the daily screen's rejects: their premarket gap is only known from today's bars
            rest = [t for t in C.UNIVERSE if t not in rows and t in ac.get("all", {})]
            pre = self.mk.premarket(rest, self.day, S.PM_DATA_TO) if rest else {}
            for t in rest:
                bars = [b for b in pre.get(t, []) if b["session"] == "PRE" and minutes_et(b["t"]) < S.SCAN_AT - 15]
                m = ac["all"][t]
                prior = (m.get("levels") or {}).get("prior_close") or m.get("close")
                if not bars or not prior:
                    continue
                gap = bars[-1]["close"] / prior - 1
                if gap < C.GAP_MIN:
                    continue
                nums = [f"close {m['close']:.2f} vs 200d {m['sma200']:.2f}" if m.get("sma200") else "no 200d SMA",
                        f"ADR20 {m['adr20'] * 100:.1f}%" if m.get("adr20") is not None else ""]
                out[t] = {"kind": "filtered", "why": "daily screen: " + ", ".join(m.get("step1_fails") or ["?"])
                          + " (" + ", ".join(x for x in nums if x) + ")", "gap": gap, "pm_rvol": None,
                          "group": m.get("group")}
        keep = sorted(out, key=lambda t: (out[t]["kind"] != "unranked", -out[t]["gap"]))[:S.WATCH_MAX]
        return {t: out[t] for t in keep}

    def watch(self, touched):
        """Replay the bot's breakout on each watch-only name with the day's bars, both versions, and simulate the exits
        (tjl.shadow): the evidence for or against ranking and filter changes. Volume eligibility is recorded, not
        enforced, so a result can be split by it. Nothing here places an order."""
        cand = self.watch_candidates()
        if not cand:
            return {}
        names = sorted(cand)
        bars = self.mk._get(names, "5Min", et(self.day, "04:00"), self.mk._sip_end(et(self.day, "16:00")))
        hist = self.mk.hist5(names, self.day)
        risk_usd = C.risk_for("Normal", (self.plan or {}).get("spy") or {})[0]
        for t, w in cand.items():
            b, h = bars.get(t, []), hist.get(t, [])
            if w["pm_rvol"] is None:
                pm = morning._pre_stats(h + b, self.day, S.SCAN_AT - 15)
                w["pm_rvol"] = pm and pm["pm_rvol"]
            w["risk"] = risk_usd
            for v in ("A", "B"):
                bo = shadow.breakout(b, self.day, v)
                if not bo:
                    w[v] = None
                    continue
                sim = shadow.simulate(b, self.day, bo["start_min"], bo["entry"], bo["stop"], v)
                r_net = sim["r_gross"] - shadow.fee_r(bo["entry"], bo["stop"])
                if v == "A":
                    ok = w["pm_rvol"] is not None and w["pm_rvol"] > C.RVOL_A
                    rv = w["pm_rvol"]
                else:
                    rv, _n = trigger.intraday_rvol(h, self.day, max(bo["minutes"] - S.SIP_DELAY_MIN, 9 * 60 + 35), b)
                    ok = rv is not None and rv >= C.RVOL_B
                w[v] = {"time": bo["time"], "entry": round(bo["entry"], 2), "stop": round(bo["stop"], 2),
                        "r": round(r_net, 3), "usd": round(r_net * risk_usd, 2),
                        "mfe_r": round(sim["mfe_r"], 2), "mae_r": round(sim["mae_r"], 2),
                        "exit": sim["final_reason"], "exit_time": sim["final_time"].strftime("%H:%M"),
                        "rvol": round(rv, 2) if rv is not None else None, "volume_ok": ok}
            w["gap"] = round(w["gap"], 4)
            w["pm_rvol"] = round(w["pm_rvol"], 2) if w["pm_rvol"] is not None else None
        return cand

    # ---------- the job ----------
    def auto(self):
        """One GitHub Actions job: decides by the ET clock what to do (see docs/tjl-bot.md)."""
        now = self.clock()
        m = mins(now)
        if not self.load_calendar():
            if not self.daily.get("closed_logged"):
                self.daily["closed_logged"] = True
                self.event("closed", why="market closed today")
                self.save()
                self._sync(force=True)
            return
        if m < 8 * 60 + 20:
            self.log("too early for this slot (the other DST cron line); exiting")
            return
        if m >= S.DAY_END:
            self.eod()
            return
        if not self.daily["plan_done"]:
            if m < S.SCAN_AT:
                self.sleep((S.SCAN_AT - m) * 60 - now.second)
            try:
                self.premarket()
            except Exception as e:   # noqa: BLE001  no plan -> no new trades today, open positions still managed
                self.daily.update(plan_done=True, final=[])
                self.event("error", where="premarket", error=repr(e), trace=traceback.format_exc(limit=4)[-800:])
                self.save()
        elif self.plan is None and self.daily["final"]:
            self.daily["final"] = []
        if not self.daily["final"] and not self.trades("open", "pending") and (
                self.plan is None or self.half or mins(self.clock()) >= C.RECHECK_UNTIL):
            self.eod()   # nothing flagged, nothing open, and no re-check left today
            return
        if mins(self.clock()) < S.MORNING_END - 5:
            self.run_until(S.MORNING_END)
            if self.trades("open", "pending") or (self.daily["final"] and len(self.trades_today()) < C.MAX_TRADES_PER_DAY):
                return   # the afternoon job carries on
            self.eod()
            return
        self.run_until(S.DAY_END, eod=True)


def _slim(st):
    """The parts of a trigger state that management, simulation and the Notion rows need."""
    keep = ("kind", "date", "time_et", "ticker", "liquid", "group", "chart", "pmh", "trigger_level", "confirm_5m",
            "rvol_b", "rvol_days", "pm_rvol", "conditions", "blocks", "eligible", "real", "shadow", "grade", "boxes",
            "risk", "risk_target", "legs", "spy_state", "catalyst", "catalyst_type", "gap", "row", "notion",
            "outside_spy_rule")
    return {k: st.get(k) for k in keep}

"""Check modes, started from the Actions tab (Run workflow > mode). Both write a report to
<state>/runs/tjl-bot/checks/<date>-<HHMM>-<mode>.md, which the workflow pushes to the tjl-state branch.

preflight  Read-only. Account (status, equity vs the pattern day trader rule), market clock, positions, open orders,
           order history of 30 days by sender (bot, smoke, Worker backstop, other: from the client order id),
           and every data call the bot makes (latest trade, daily bars, 5m history, today's bars, news, fills).
smoke      A tiny real paper round trip through the engine's own order code (tjlbot/engine.py), so the order path is
           proven before a real setup needs it: market buy of 3 shares, GTC stop, both partials (shrink the stop,
           then sell), a stop move, reconcile, close, and P&L from the fills.

The smoke refuses to trade unless: no HALT/FLATTEN file, the market is open, it is 10:00-14:00 ET (done well before
the 14:15 afternoon hand-over), the account has no positions or open orders, the bot has no open trade and today's
9:15 plan has no names. Whatever happens after the entry, it ends flat (cancel everything, sell what is left).
"""
import datetime as dt
import json
import os
import re
import time

from tjl import config as C
from tjl.webull import ET

from . import report
from . import settings as S
from .engine import TERMINAL, Bot, _load, cents, hhmm, mins

SMOKE_SYMBOL = "SPY"                 # very liquid and outside the bot's universe
SMOKE_QTY = 3                        # one share per third: two partials, then the bot closes the last share
SMOKE_WINDOW = (10 * 60, 14 * 60)    # ET minutes
PDT_MIN = 25_000                     # pattern day trader rule: day trades need $25,000+ of equity
PROBLEMS = ("order error", "error", "stop missing", "entry failed", "kill")


class Steps:
    def __init__(self):
        self.rows = []

    def add(self, step, result, detail=""):
        self.rows.append({"step": step, "result": result, "detail": str(detail)})

    def failed(self):
        return any(r["result"] in ("FAIL", "REFUSED") for r in self.rows)


def _clock(clock):
    return clock or (lambda: dt.datetime.now(ET))


def _iso(t):
    return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _bot_state(state_dir, day):
    root = os.path.join(state_dir, "runs", "tjl-bot")
    daily = _load(os.path.join(root, day.isoformat(), "day.json"), {})
    book = _load(os.path.join(root, "book.json"), {"trades": {}})
    live = [t for t in book.get("trades", {}).values() if t.get("status") in ("open", "pending")]
    return daily, live


ORDER_HISTORY_DAYS = 30
_BOT_ID = re.compile(r"^\d{4}-\d{2}-\d{2}-[A-Z.]+-([AB]-[ESPX]|U-X)\d+")   # engine: <date>-<TICKER>-<A|B>-<E|S|P|X><n>; U-X = unknown position closed
_SMOKE_ID = re.compile(r"^\d{4}-\d{2}-\d{2}-smoke\d+-")                # check mode smoke: <date>-smoke<hhmm>-...
_BACKSTOP_ID = re.compile(r"^\d{4}-\d{2}-\d{2}-[A-Z.]+-W-X\d+$")    # tjl-starter/src/backstop.js


def order_origin(cid):
    """Who sent an order, from its client order id: 'bot', 'smoke', 'backstop' (the Worker's 15:52 close-all) or 'other'."""
    cid = cid or ""
    if _BACKSTOP_ID.match(cid):
        return "backstop"
    if _SMOKE_ID.match(cid):
        return "smoke"
    return "bot" if _BOT_ID.match(cid) else "other"


def _finish(state_dir, kind, now, steps, log, refused=False):
    ok = not steps.failed()
    verdict = "REFUSED (nothing traded)" if refused else ("PASS" if ok else "FAIL")
    out = [f"## tjl-bot {kind}: {now:%Y-%m-%d %H:%M} ET: **{verdict}**", "",
           "| Step | Result | Detail |", "|---|---|---|"]
    out += [f"| {r['step']} | {r['result']} | {r['detail'].replace('|', '/')} |" for r in steps.rows]
    d = os.path.join(state_dir, "runs", "tjl-bot", "checks")
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, f"{now:%Y-%m-%d-%H%M}-{kind}.md")
    with open(path, "w") as f:
        f.write("\n".join(out) + "\n")
    log("\n".join(out))
    return {"kind": kind, "ok": ok and not refused, "refused": refused, "steps": steps.rows, "report": path}


# ---------------------------------------------------------------- preflight
def run_preflight(api, mk, state_dir, clock=None, sleep=time.sleep, log=print, symbol=SMOKE_SYMBOL):
    clock = _clock(clock)
    now = clock()
    day = now.date()
    steps = Steps()
    _daily, live = _bot_state(state_dir, day)
    mine = {t["ticker"] for t in live}
    market_open = False

    def check(name, fn):
        try:
            result, detail = fn()
        except Exception as e:   # noqa: BLE001  a failing call is a finding, not a crash
            result, detail = "FAIL", repr(e)[:300]
        steps.add(name, result, detail)

    def account():
        a = api.account()
        eq = float(a["equity"])
        blocked = [k for k in ("trading_blocked", "account_blocked") if a.get(k)]
        if blocked or a.get("status") != "ACTIVE":
            return "FAIL", f"status {a.get('status')}, blocked: {', '.join(blocked) or 'no'}"
        d = (f"equity ${eq:,.2f}, buying power ${float(a.get('buying_power') or 0):,.0f}, "
             f"day trades in 5 days {a.get('daytrade_count')}, day trader flag {a.get('pattern_day_trader')}")
        if eq + S.TEST_DRAWDOWN_PAUSE < PDT_MIN:
            return "WARN", (d + f"; equity minus the ${-S.TEST_DRAWDOWN_PAUSE:,} test drawdown is under $25,000, so day "
                            "trades can be refused under the pattern day trader rule: reset the paper balance to "
                            "$30,000 or more")
        return "PASS", d

    def market_clock():
        nonlocal market_open
        c = api.clock()
        market_open = bool(c.get("is_open"))
        cal = api.calendar(day, day)
        today = (f"session {cal[0]['open']}-{cal[0]['close']}" if cal and cal[0]["date"] == day.isoformat()
                 else "market closed today")
        return "PASS", f"open now: {market_open}; {today}"

    def positions():
        pos = api.positions()
        if not pos:
            return "PASS", "none"
        unknown = [f"{p['symbol']} {p['qty']}" for p in pos if p["symbol"] not in mine]
        listed = ", ".join(f"{p['symbol']} {p['qty']}" for p in pos)
        if unknown:
            return "WARN", f"{listed}; not the bot's ({', '.join(unknown)}): the bot closes these at its next tick"
        return "PASS", f"{listed} (the bot's open trades)"

    def open_orders():
        orders = api.orders("open")
        if not orders:
            return "PASS", "none"
        listed = ", ".join(f"{o['symbol']} {o['side']} {o['type']} {o['qty']}" for o in orders)
        return ("PASS" if all(o["symbol"] in mine for o in orders) else "WARN"), listed

    def latest_trade():
        last = mk.last([symbol]).get(symbol)
        if not last or not last[0]:
            return "FAIL", f"no latest trade for {symbol} on feed {S.FEED}"
        age = (clock() - last[1]).total_seconds()
        d = f"{symbol} {last[0]} on feed {S.FEED}, {age:.0f} s old"
        return ("WARN" if market_open and age > 300 else "PASS"), d

    def daily_bars():
        n = len(mk.daily([symbol], day).get(symbol, []))
        return ("PASS" if n >= 200 else "FAIL"), f"{n} daily bars for {symbol} (the 200-day average needs 200)"

    def history():
        h = mk.hist5([symbol], day).get(symbol, [])
        n = len({b["date"] for b in h if b["session"] == "RTH"})
        return ("PASS" if n >= C.MIN_RVOL_DAYS else "FAIL"), f"{n} prior sessions of 5m bars (RVOL needs {C.MIN_RVOL_DAYS})"

    def today_bars():
        bars, cutoff, _last = mk.today([symbol], day)
        n = len([b for b in bars.get(symbol, []) if b["date"] == day])
        return ("WARN" if market_open and n == 0 else "PASS"), f"{n} 5m bars today, consolidated volume up to {cutoff} ET"

    def news():
        n = len(mk.news([symbol], now - dt.timedelta(days=3), now))
        return ("PASS" if n else "WARN"), f"{n} headlines for {symbol} in 3 days"

    def fills():
        return "PASS", f"{len(api.fills(after=_iso(now - dt.timedelta(days=7))))} fills in 7 days"

    def order_history():
        """Every order of the last ORDER_HISTORY_DAYS by who sent it, from its client order id (user, 2026-12-10: proof
        of whether the Worker's 15:52 backstop ever sent an order). Read-only; the report is public, so no balances."""
        orders = api.orders("all", after=_iso(now - dt.timedelta(days=ORDER_HISTORY_DAYS)))
        by_id = {o["id"]: o for o in orders}

        def origin(o, depth=0):   # a replaced order gets a new id and no client id: it belongs to what it replaced
            if o.get("replaces") and depth < 20:
                return origin(by_id[o["replaces"]], depth + 1) if o["replaces"] in by_id else "bot"
            return order_origin(o.get("client_order_id"))
        groups = {"bot": [], "smoke": [], "backstop": [], "other": []}
        for o in orders:
            groups[origin(o)].append(o)
        d = (f"{len(orders)} orders in {ORDER_HISTORY_DAYS} days: bot {len(groups['bot'])}, smoke check "
             f"{len(groups['smoke'])}, Worker backstop {len(groups['backstop'])}, other (manual or unknown) "
             f"{len(groups['other'])}")
        flagged = groups["backstop"] + groups["other"]
        if flagged:
            d += "; " + ", ".join(f"{o.get('client_order_id')} {o['symbol']} {o['side']} {o.get('qty')} {o['status']} "
                                  f"{(o.get('submitted_at') or o.get('created_at') or '')[:16]}" for o in flagged[:20])
        return ("WARN" if flagged else "PASS"), d

    def kill_files():
        on = [f for f in ("HALT", "FLATTEN") if os.path.exists(os.path.join(state_dir, f))]
        return ("WARN", f"{', '.join(on)} present on tjl-state") if on else ("PASS", "no HALT or FLATTEN file")

    def reference():
        notes, worst = [], "PASS"
        for name in ("caps.json", "earnings.json"):
            as_of = _load(os.path.join(state_dir, name), {}).get("as_of")
            if not as_of:
                notes.append(f"{name} missing" + (" (no overnight carry without it)" if name == "earnings.json" else ""))
                worst = "WARN"
                continue
            age = (day - dt.date.fromisoformat(as_of[:10])).days
            notes.append(f"{name} as of {as_of} ({age} days)")
            if age > 4:
                worst = "WARN"
        return worst, "; ".join(notes) + " (written by the 16:37 Claude task)"

    for name, fn in (("account", account), ("market clock", market_clock), ("positions", positions),
                     ("open orders", open_orders), ("latest trade", latest_trade), ("daily bars", daily_bars),
                     ("5m history", history), ("today's bars", today_bars), ("news", news), ("fills", fills), ("order history", order_history),
                     ("kill files", kill_files), ("reference data", reference)):
        check(name, fn)
    return _finish(state_dir, "preflight", now, steps, log)


# ---------------------------------------------------------------- smoke
def _refusals(api, mk, state_dir, now, symbol, qty):
    why = []
    if qty < 3:
        why.append(f"qty {qty}: needs 3 or more shares so both partials are tested")
    on = [f for f in ("HALT", "FLATTEN") if os.path.exists(os.path.join(state_dir, f))]
    if on:
        why.append(f"{' and '.join(on)} file present")
    if not api.clock().get("is_open"):
        why.append("the market is closed")
    if not SMOKE_WINDOW[0] <= mins(now) < SMOKE_WINDOW[1]:
        why.append(f"{hhmm(now)} ET is outside 10:00-14:00")
    pos = api.positions()
    if pos:
        why.append("positions open: " + ", ".join(f"{p['symbol']} {p['qty']}" for p in pos))
    orders = api.orders("open")
    if orders:
        why.append("open orders: " + ", ".join(f"{o['symbol']} {o['side']} {o['type']}" for o in orders))
    daily, live = _bot_state(state_dir, now.date())
    if daily.get("final"):
        why.append(f"today's 9:15 plan has names ({', '.join(daily['final'])}): the bot may trade today")
    if live:
        why.append("bot trades open: " + ", ".join(t["id"] for t in live))
    if symbol in C.UNIVERSE:
        why.append(f"{symbol} is in the bot's universe; use another symbol")
    last = mk.last([symbol]).get(symbol)
    if not last or not last[0]:
        why.append(f"no price for {symbol}")
    elif (now - last[1]).total_seconds() > S.STALE_TRADE_SEC:
        why.append(f"{symbol} price is {(now - last[1]).total_seconds():.0f} s old")
    return why


def _qty(api, symbol):
    p = next((p for p in api.positions() if p["symbol"] == symbol), None)
    return int(float(p["qty"])) if p else 0


def _wait(cond, sleep, tries=10):
    for _ in range(tries):
        if cond():
            return True
        sleep(1)
    return cond()


def _mark(bot):
    try:
        with open(os.path.join(bot.dd, "events.jsonl")) as f:
            return sum(1 for _ in f)
    except OSError:
        return 0


def _problems(bot, mark):
    try:
        with open(os.path.join(bot.dd, "events.jsonl")) as f:
            rows = [json.loads(x) for x in f][mark:]
    except OSError:
        return []
    return [f"{r['kind']}: {r.get('error') or r.get('why') or r.get('status') or ''}".strip()
            for r in rows if r["kind"] in PROBLEMS]


def _step(steps, name, ok, detail, bot, mark):
    probs = _problems(bot, mark)
    good = ok and not probs
    steps.add(name, "PASS" if good else "FAIL", "; ".join([detail] + probs))
    return good


def _stop(api, t):
    return api.order(t["stop_id"]) if t.get("stop_id") else None


def _round_trip(bot, api, mk, steps, symbol, qty, px, clock, sleep):
    now = clock()
    stop = cents(px * 0.98)
    target = cents(px * 0.999)    # just under the price: both partials are due at once
    st = {"kind": "smoke", "date": f"{now:%Y-%m-%d}-smoke{now:%H%M}", "time_et": hhmm(now), "ticker": symbol,
          "real": "A", "shadow": None, "grade": "smoke",
          "legs": {"A": {"quantity": qty, "liquid_stop": stop, "risk": round(qty * (px - stop), 2),
                         "liquid_entry_ref": px, "one_r_liquid": round(px - stop, 2),
                         "partials": [{"r": 1.0, "price": target}, {"r": 2.0, "price": target}]}}}

    mark = _mark(bot)
    bot.enter(st, now)
    t = bot.book["trades"][f"{st['date']}-{symbol}-A"]
    _wait(lambda: _qty(api, symbol) == qty, sleep)
    so = _stop(api, t)
    ok = (t["status"] == "open" and _qty(api, symbol) == qty and so is not None and so["status"] not in TERMINAL
          and int(float(so["qty"])) == qty)
    if not _step(steps, "entry + stop", ok, f"bought {_qty(api, symbol)} at {t.get('fill')}; GTC stop "
                 f"{so and so.get('stop_price')} for {so and so.get('qty')} ({so and so.get('status')})", bot, mark):
        return t

    mark = _mark(bot)
    t["hi_seen"] = max(px, mk.last([symbol]).get(symbol, (0, None))[0] or 0)
    bot.take_partials(t)
    left = qty - sum(x["qty"] for x in t["targets"])
    _wait(lambda: _qty(api, symbol) == left, sleep)
    so = _stop(api, t)
    ok = (t["partials_filled"] == len(t["targets"]) and _qty(api, symbol) == left and so is not None
          and so["status"] not in TERMINAL and int(float(so["qty"])) == left)
    if not _step(steps, "partials (shrink stop, sell)", ok, f"{t['partials_filled']} of {len(t['targets'])} sold "
                 f"at {[x.get('fill') for x in t['targets']]}; {_qty(api, symbol)} left, stop for "
                 f"{so and so.get('qty')}", bot, mark):
        return t

    mark = _mark(bot)
    to = cents(stop + (px - stop) * 0.25)
    bot.move_stop(t, to, "smoke: raise the stop")
    so = _stop(api, t)
    ok = (t["stop_now"] == to and so is not None and so["status"] not in TERMINAL
          and abs(float(so["stop_price"]) - to) < 0.005)
    if not _step(steps, "move stop", ok, f"stop {stop} -> {so and so.get('stop_price')}", bot, mark):
        return t

    mark = _mark(bot)
    bot.reconcile(api.positions(), clock())
    if not _step(steps, "reconcile", t["status"] == "open", "the bot still finds its position and stop", bot, mark):
        return t

    mark = _mark(bot)
    bot.close(t, "Manual", "smoke test: close the last share")
    _wait(lambda: _qty(api, symbol) == 0 and not api.orders("open", symbols=[symbol]), sleep)
    bot.reconcile(api.positions(), clock())
    left_orders = api.orders("open", symbols=[symbol])
    ok = _qty(api, symbol) == 0 and not left_orders and t["status"] == "closed"
    if not _step(steps, "close", ok, f"position {_qty(api, symbol)}, open orders {len(left_orders)}, "
                 f"trade {t['status']}", bot, mark):
        return t

    def got_fills():
        fills = [f for f in api.fills(after=t["entry_time"]) if f["symbol"] == symbol]
        report.apply_fills(t, fills)
        return t.get("sold") == qty
    _wait(got_fills, sleep)
    ok = t.get("bought") == qty and t.get("sold") == qty and t.get("pnl") is not None
    _step(steps, "fills", ok, f"bought {t.get('bought')} at {t.get('fill', 0):.2f}, sold {t.get('sold')}, "
          f"P&L ${t.get('pnl') or 0:+.2f}", bot, mark)
    return t


def _cleanup(bot, api, symbol, steps, sleep):
    """End flat no matter what: cancel the symbol's orders, then sell what is left."""
    try:
        acted = bool(api.orders("open", symbols=[symbol])) or _qty(api, symbol) != 0
        if not acted:
            return
        for _ in range(30):   # Alpaca cancels asynchronously ("pending_cancel"), and a pending replace can still land
            if not api.orders("open", symbols=[symbol]):
                break
            bot.cancel_all(symbol)
            sleep(1)
        q = _qty(api, symbol)
        if q:
            api.submit({"symbol": symbol, "qty": str(abs(q)), "side": "sell" if q > 0 else "buy", "type": "market",
                        "time_in_force": "day",   # labelled, so the order history counts it as smoke (12-01 one wasn't)
                        "client_order_id": f"{bot.day.isoformat()}-smoke{dt.datetime.now(ET):%H%M%S}-{symbol}-CLEAN"})
        _wait(lambda: _qty(api, symbol) == 0 and not api.orders("open", symbols=[symbol]), sleep, tries=15)
        q, left = _qty(api, symbol), api.orders("open", symbols=[symbol])
        if q or left:
            steps.add("cleanup", "FAIL", f"still open: {symbol} position {q}, {len(left)} orders. Close them in the "
                      "Alpaca app before the next bot run (it closes positions it didn't open)")
        else:
            steps.add("cleanup", "PASS", f"cancelled {symbol} orders and closed what the failed step left")
    except Exception as e:   # noqa: BLE001
        steps.add("cleanup", "FAIL", f"{e!r}"[:300] + ": close the position in the Alpaca app")


def run_smoke(api, mk, state_dir, clock=None, sleep=time.sleep, log=print, symbol=SMOKE_SYMBOL, qty=SMOKE_QTY):
    clock = _clock(clock)
    now = clock()
    steps = Steps()
    why = _refusals(api, mk, state_dir, now, symbol, qty)
    if why:
        steps.add("preconditions", "REFUSED", "; ".join(why))
        return _finish(state_dir, "smoke", now, steps, log, refused=True)
    px = mk.last([symbol])[symbol][0]
    steps.add("preconditions", "PASS", f"account empty, market open, {hhmm(now)} ET, no plan names today; "
              f"{symbol} last {px}")
    out = os.path.join(state_dir, "runs", "tjl-bot", "checks", f"{now:%Y-%m-%d-%H%M}-smoke")
    bot = Bot(api, mk, out, clock=clock, sleep=sleep, sync=None, log=log)
    bot.root = bot.dd = out          # its own book and event log, apart from the bot's
    try:
        _round_trip(bot, api, mk, steps, symbol, qty, px, clock, sleep)
    except Exception as e:   # noqa: BLE001  report it, then clean up
        steps.add("unexpected error", "FAIL", f"{e!r}"[:300])
    finally:
        _cleanup(bot, api, symbol, steps, sleep)
    return _finish(state_dir, "smoke", now, steps, log)

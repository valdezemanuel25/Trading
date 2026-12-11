"""One past trading day through the bot's own code (read-only: real market data, an in-memory broker, no orders).

    python3 -m tjlbt day --date 2026-12-11 --state DIR --out DIR      (needs the paper keys for market data)

tjlbot.engine.Bot runs the whole day on a simulated clock: the 9:15 scan, the 9:30-12:00 re-check, entries, management
and the end-of-day report. Market data is the real Alpaca data as of the simulated time (complete bars only; the last
price is the close of the last complete 1-minute bar). Orders go to tests/fake_alpaca.FakeAlpaca, which fills market
orders at that price and stops at their stop price when a 1-minute low reaches them. DIR holds caps.json,
earnings.json and runs/tjl-bot/book.json from tjl-state (nothing of the day itself).

A shadow re-check also runs every 5 minutes, 9:30-12:00, without the 2-name cap, so names that qualified but found no
free slot are listed (the bot stops re-checking once its list is full)."""
import copy
import datetime as dt
import json
import os
import sys

from tjl import config as C, morning
from tjl.webull import ET
from tjlbot import market as M, settings as S

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tests"))
from fake_alpaca import FakeAlpaca   # noqa: E402

STEP = {"1Min": dt.timedelta(minutes=1), "5Min": dt.timedelta(minutes=5)}


class SimMarket(M.Market):
    """tjlbot.market.Market on a simulated clock: each series is fetched once and cut at the simulated time."""

    def __init__(self, api, fake, clock, day):
        super().__init__(api, clock=clock)
        self.fake, self.day = fake, day
        self.cache = {}
        # the free plan refuses SIP data from the last 15 minutes, so a same-evening run fetches up to now - 17 min
        self.day_end = min(M.et(day, "20:00"), dt.datetime.now(ET) - dt.timedelta(minutes=17))

    def _get(self, symbols, tf, start, end, feed="sip", daily=False, adjustment="raw"):
        if daily or end < M.et(self.day, "04:00"):
            key = (tuple(symbols), tf, start, end, feed, daily, adjustment)
            if key not in self.cache:
                self.cache[key] = super()._get(symbols, tf, start, end, feed, daily, adjustment)
            return copy.deepcopy(self.cache[key])
        want = [s for s in symbols if (s, tf, start, feed, adjustment) not in self.cache]
        if want:
            got = super()._get(want, tf, start, self.day_end, feed, daily, adjustment)
            for s in want:
                self.cache[(s, tf, start, feed, adjustment)] = got.get(s, [])
        step = STEP.get(tf, dt.timedelta(0))
        cut = min(end, self.clock())
        out = {}
        for s in symbols:
            bars = [dict(b) for b in self.cache[(s, tf, start, feed, adjustment)] if b["t"] + step <= cut]
            if bars:
                out[s] = bars
        return out

    def minute_bars(self, sym):
        return self._get([sym], "1Min", M.et(self.day, "04:00"), self.day_end).get(sym, [])

    def last(self, symbols):
        out = {}
        for s in symbols:
            bars = self.minute_bars(s)
            if bars:
                out[s] = (bars[-1]["close"], bars[-1]["t"] + STEP["1Min"])
                self.fake.px[s] = bars[-1]["close"]
        return out

    def news(self, symbols, start, end):
        return [n for n in super().news(symbols, start, end)
                if M._ts(n.get("created_at") or n.get("updated_at")) <= self.clock()]


def run(api, day, state, out):
    bp = os.path.join(state, "runs", "tjl-bot", "book.json")
    if os.path.exists(bp):   # the replayed day starts from the book as it stood the evening before
        with open(bp) as f:
            book = json.load(f)
        book["trades"] = {k: t for k, t in book["trades"].items() if t["date"] < day.isoformat()}
        with open(bp, "w") as f:
            json.dump(book, f)
    clk = {"t": M.et(day, "09:14")}
    clock = lambda: clk["t"]   # noqa: E731
    fake = FakeAlpaca(clock)
    mk = SimMarket(api, fake, clock, day)
    shadow = {"first": {}, "plan": None}

    def market_moves(t0, t1):
        for sym in {o["symbol"] for o in fake.o.values() if o["status"] in ("new", "held")} | set(fake.pos):
            seg = [b for b in mk.minute_bars(sym) if t0 < b["t"] + STEP["1Min"] <= t1]
            if seg:
                fake.move(sym, seg[-1]["close"], high=max(b["high"] for b in seg), low=min(b["low"] for b in seg))

    def shadow_recheck(bot):
        m = clk["t"].hour * 60 + clk["t"].minute
        if bot.plan is None or not C.RTH_OPEN <= m < C.RECHECK_UNTIL or m % C.RECHECK_EVERY:
            return
        if shadow["plan"] is None:
            shadow["plan"] = copy.deepcopy(bot.plan)
            shadow["plan"]["final"] = list(bot.plan["final"])
        prices = {s: px for s, (px, _ts) in mk.last(list(shadow["plan"]["all_rows"])).items()}
        for t, row in morning.recheck(shadow["plan"], prices, f"{m // 60:02d}:{m % 60:02d}").items():
            shadow["first"].setdefault(t, {"time": row["recheck"]["time"], "price": row["recheck"]["price"],
                                           "gap": round(row["gap"], 4)})

    from tjlbot.engine import Bot

    def make_bot():
        holder = {}

        def sleep(s):
            t0 = clk["t"]
            clk["t"] = t0 + dt.timedelta(seconds=max(s, 1))
            market_moves(t0, clk["t"])
            if holder.get("bot"):
                shadow_recheck(holder["bot"])
        bot = Bot(fake, mk, state, clock=clock, sleep=sleep, log=lambda m: None)
        holder["bot"] = bot
        return bot

    bot = make_bot()
    bot.auto()                                    # morning job (to 14:15, or the end of the day)
    if not bot.daily.get("eod_done"):
        clk["t"] = max(clk["t"], M.et(day, "14:15"))
        make_bot().auto()                         # afternoon job
    return summarize(day, state, shadow, out)


def _r(t):
    return round(t["pnl"] / t["risk_actual"], 2) if t.get("pnl") is not None and t.get("risk_actual") else "?"


def summarize(day, state, shadow, out):
    root = os.path.join(state, "runs", "tjl-bot")
    dd = os.path.join(root, day.isoformat())
    events = [json.loads(x) for x in open(os.path.join(dd, "events.jsonl"))]
    with open(os.path.join(root, "book.json")) as f:
        book = json.load(f)
    trades = [t for t in book["trades"].values() if t["date"] == day.isoformat()]
    with open(os.path.join(dd, "day.json")) as f:
        daily = json.load(f)
    plan = next((e for e in events if e["kind"] == "plan"), {})
    added = {t: e["rows"][t] | {"at": e["ts"][11:16]} for e in events if e["kind"] == "recheck" for t in e["added"]}
    lines = [f"# One-day replay {day}: the bot's code with the 9:30-12:00 re-check", "",
             "Read-only: real Alpaca market data as of each simulated minute, an in-memory broker (market orders fill "
             "at the last 1-minute close, stops at their price). Not the live account.", "",
             f"- 9:15 plan: {plan.get('final') or 'no names'} (SPY {plan.get('spy')}; gappers {plan.get('gappers')})",
             f"- Re-checks run: {daily.get('rechecks', 0)}"]
    lines.append("- Names the re-check added: " + (", ".join(
        f"{t} at {a['time']} ET (price {a['price']}, gap {a['gap_9am'] * 100:+.1f}% at 9:00 -> live; fresh-break level "
        f"{a.get('level')})" for t, a in added.items()) or "none"))
    lines += ["", "## Trades", ""]
    if not trades:
        lines.append("None.")
    for t in trades:
        lines.append(f"- {t['id']}: {t.get('grade')} {t['qty']} sh, entry {t.get('entry_time', '')[11:16]} @ "
                     f"{t.get('fill')}, stop {t.get('stop0')}, exit {t.get('exit_reason')} at "
                     f"{(t.get('exit_time') or t.get('closed_at') or '')[11:16]}, P&L {t.get('pnl')} "
                     f"({_r(t)}R)")
    skipped = daily.get("skipped") or {}
    if skipped:
        lines += ["", "## Not taken", ""] + [f"- {k}: {v.get('why')}" for k, v in skipped.items()]
    lines += ["", "## Shadow re-check without the 2-name cap (first time each name passed)", ""]
    first = shadow["first"]
    if not first:
        lines.append("No name passed the morning rules between 9:30 and 12:00.")
    for t, f in sorted(first.items(), key=lambda kv: kv[1]["time"]):
        tag = "added by the bot" if t in added else ("on the 9:15 list" if t in (plan.get("final") or [])
                                                    else ("skipped: " + skipped[t]["why"] if t in skipped
                                                          else "turned away: no free slot"))
        lines.append(f"- {t}: {f['time']} ET at {f['price']} (gap {f['gap'] * 100:+.1f}%), {tag}")
    os.makedirs(out, exist_ok=True)
    text = "\n".join(lines) + "\n"
    with open(os.path.join(out, f"day-{day}.md"), "w") as f:
        f.write(text)
    with open(os.path.join(out, f"day-{day}.json"), "w") as f:
        json.dump({"events": events, "trades": trades, "shadow": first, "added": added}, f, indent=1, default=str)
    return text

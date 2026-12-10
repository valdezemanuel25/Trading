"""Engine tests for the unattended bot, on the in-memory broker (tests/fake_alpaca.py).
Run: python3 -m pytest tests/ -q"""
import datetime as dt
import json
import os

import pytest

from fake_alpaca import FakeAlpaca, FakeMarket, add_daily_methods
from test_tjl import DAY, _hist, _ms, _today, m5, series
from tjl import sessions
from tjl.webull import ET
from tjlbot import catalyst, risk
from tjlbot.broker import AlpacaError
from tjlbot.engine import Bot, split_legs
from tjlbot.market import _with_current_bar, et


def make(tmp_path, now="10:33", price=105.0, ab_last=None, catalyst_ok=True):
    clk = {"t": et(DAY, now)}
    clock = lambda: clk["t"]   # noqa: E731
    api = FakeAlpaca(clock)
    api.px["MU"] = price
    mk = FakeMarket(api, clock, bars=_today(), hist=_hist())
    bot = Bot(api, mk, str(tmp_path), clock=clock, sleep=lambda s: None, log=lambda m: None)
    bot.load_calendar()
    bot.plan = _ms()
    bot.book["ab_last"] = ab_last
    bot.daily.update(plan_done=True, final=["MU"], catalyst={"MU": {"catalyst": catalyst_ok, "type": "Earnings/guidance",
                                                                  "headline": "Micron raises guidance"}})
    return bot, api, mk, clk


def at(clk, hhmm):
    clk["t"] = et(DAY, hhmm)
    return clk["t"]


def test_split_legs():
    assert split_legs(131, "A", [1, 2]) == [(1, 43, 1), (2, 43, 2), (3, 45, None)]
    assert split_legs(10, "B", [1]) == [(1, 3, 1), (2, 7, None)]
    assert split_legs(2, "A", [1, 2]) == [(3, 2, None)]


def test_entry_a_partials_and_flat_by_1551(tmp_path):
    bot, api, mk, clk = make(tmp_path)
    bot.tick(clk["t"])
    t = bot.book["trades"][f"{DAY}-MU-A"]
    assert t["status"] == "open" and t["grade"] == "A+" and t["shadow"] == "B"
    assert [(o["side"], o["type"]) for o in api.submitted] == [("buy", "market"), ("sell", "stop")]
    assert api.submitted[1]["stop_price"] == f"{t['stop0']:.2f}" and int(api.submitted[1]["qty"]) == t["qty"]
    assert t["risk_actual"] <= 500 and [x["qty"] for x in t["targets"]] == [t["qty"] // 3] * 2
    assert bot.book["ab_last"] == "A"                                   # paired day: alternation advances
    # +1R: the first target fills at the broker; the bot sees it on the next tick
    mk.bars["MU"] += series(DAY, "10:35", [(108, 109.5, 109)] * 63)
    api.move("MU", 109.0, high=109.5)
    bot.tick(at(clk, "10:41"))
    assert t["partials_filled"] == 1 and t["status"] == "open"
    stop = api.o[t["stop_id"]]
    assert int(stop["qty"]) == api.pos["MU"]["qty"] == t["qty"] - t["targets"][0]["qty"]    # stop shrunk with it
    # 15:46: in profit and above the 21 EMA, but 2/3 of an A+ position is over the $5,000 carry cap -> flat
    bot.tick(at(clk, "15:46"))
    assert "MU" not in api.pos
    bot.tick(at(clk, "15:47"))
    assert t["status"] == "closed" and t["exit_reason"] == "Time 3:51"
    assert not [o for o in api.orders("open")]                          # nothing left at the broker


def test_b_breakeven_after_1r(tmp_path):
    bot, api, mk, clk = make(tmp_path, ab_last="A")
    bot.tick(clk["t"])
    t = bot.book["trades"][f"{DAY}-MU-B"]
    assert len(t["targets"]) == 1 and t["targets"][0]["qty"] == t["qty"] // 3
    mk.bars["MU"].append(m5(DAY, "10:35", 105, 110.5, 104.9, 110))
    api.move("MU", 110.0, high=110.5)
    bot.tick(at(clk, "10:41"))
    assert t["stop_now"] >= round(t["fill"], 2)
    stops = [o for o in api.o.values() if o["type"] == "stop" and o["status"] == "new"]
    assert len(stops) == 1 and float(stops[0]["stop_price"]) == t["stop_now"]
    assert t["partials_filled"] == 1                                  # +0.75R target taken on the way


def test_daily_cap_sizes_down(tmp_path):
    bot, api, mk, clk = make(tmp_path)
    api.last_equity = 25_300.0                       # already -$300 today -> $200 of budget left
    bot.tick(clk["t"])
    t = bot.book["trades"][f"{DAY}-MU-A"]
    assert t["risk_actual"] <= 200 + 1e-6


def test_daily_cap_no_trade_when_spent(tmp_path):
    bot, api, mk, clk = make(tmp_path)
    api.last_equity = 25_470.0                       # -$470: $30 left < $50 minimum
    bot.tick(clk["t"])
    assert not bot.book["trades"] and not api.submitted


def test_breaker_flattens_and_halts(tmp_path):
    bot, api, mk, clk = make(tmp_path)
    bot.tick(clk["t"])
    api.last_equity = float(api.account()["equity"]) + 500      # day P&L now -$500
    bot.tick(at(clk, "10:40"))
    assert "MU" not in api.pos and bot.daily["halted"]
    api.last_equity = float(api.account()["equity"])
    bot.daily["final"] = ["MU", "NVDA"]
    bot.tick(at(clk, "10:45"))
    assert len([o for o in api.submitted if o["side"] == "buy"]) == 1     # no new entries after the halt


def test_kill_files(tmp_path):
    bot, api, mk, clk = make(tmp_path)
    open(os.path.join(tmp_path, "HALT"), "w").close()
    bot.tick(clk["t"])
    assert not api.submitted
    os.remove(os.path.join(tmp_path, "HALT"))
    bot.tick(at(clk, "10:34"))
    assert "MU" in api.pos
    open(os.path.join(tmp_path, "FLATTEN"), "w").close()
    bot.tick(at(clk, "10:36"))
    assert "MU" not in api.pos


def test_unknown_position_is_closed(tmp_path):
    bot, api, mk, clk = make(tmp_path, now="09:45")
    api.px["TSLA"] = 300.0
    api.pos["TSLA"] = {"qty": 5, "avg": 300.0}
    bot.tick(clk["t"])
    assert "TSLA" not in api.pos


def test_restart_rebuilds_a_half_saved_entry(tmp_path):
    bot, api, mk, clk = make(tmp_path)
    bot.tick(clk["t"])
    tid = f"{DAY}-MU-A"
    stop_id = bot.book["trades"][tid]["stop_id"]
    bot.book["trades"][tid].update(status="pending", stop_id=None, order_ids=[])   # the job died mid-entry
    bot.save()
    bot2 = Bot(api, mk, str(tmp_path), clock=lambda: clk["t"], sleep=lambda s: None, log=lambda m: None)
    bot2.plan = bot.plan
    bot2.reconcile(api.positions(), at(clk, "10:36"))
    t = bot2.book["trades"][tid]
    assert t["status"] == "open" and t["qty"] == api.pos["MU"]["qty"] and t["stop_id"] == stop_id


def test_lost_stop_is_replaced(tmp_path):
    bot, api, mk, clk = make(tmp_path)
    bot.tick(clk["t"])
    t = bot.book["trades"][f"{DAY}-MU-A"]
    api.o[t["stop_id"]]["status"] = "canceled"                         # e.g. cancelled at the broker
    bot.tick(at(clk, "10:36"))
    assert api.o[t["stop_id"]]["status"] == "new" and int(api.o[t["stop_id"]]["qty"]) == t["qty"]


def test_stop_hit_at_broker(tmp_path):
    bot, api, mk, clk = make(tmp_path)
    bot.tick(clk["t"])
    t = bot.book["trades"][f"{DAY}-MU-A"]
    api.move("MU", 100.0, low=100.0)
    bot.tick(at(clk, "10:40"))
    assert t["status"] == "closed" and t["exit_reason"] == "Stop" and not api.pos


def test_eod_rows(tmp_path):
    bot, api, mk, clk = make(tmp_path)
    bot.tick(clk["t"])
    mk.bars["MU"] += series(DAY, "10:35", [(108, 109.5, 109)] * 63) + series(DAY, "15:50", [(108, 109, 108.5)] * 2)
    api.move("MU", 109.0, high=109.5)
    bot.tick(at(clk, "10:41"))
    bot.tick(at(clk, "15:46"))
    bot.tick(at(clk, "15:47"))
    at(clk, "16:12")
    bot.eod()
    rows = json.load(open(os.path.join(bot.dd, "notion_rows.json")))
    real = [r for r in rows if r["properties"]["Status"] == "Closed"][0]["properties"]
    shadow = [r for r in rows if r["properties"]["Status"] == "Shadow"][0]["properties"]
    assert real["P&L $"] > 0 and real["Risk $"] > 0 and "sim_r=" in real["Notes"] and "Leverage" not in real
    assert shadow["Version"] == "B: TJL-bot" and "sim_r=" in shadow["Notes"]
    assert os.path.exists(os.path.join(bot.dd, "report.md"))


def test_half_day_no_plan(tmp_path):
    clk = {"t": dt.datetime(2026, 11, 27, 9, 15, tzinfo=ET)}
    api = FakeAlpaca(lambda: clk["t"])
    bot = Bot(api, FakeMarket(api, lambda: clk["t"]), str(tmp_path), clock=lambda: clk["t"], sleep=lambda s: None,
              log=lambda m: None)
    assert bot.load_calendar() and bot.half
    assert bot.premarket() == []


def test_risk_budget():
    acct = {"equity": "24800", "last_equity": "25000"}
    pos = [{"symbol": "MU", "qty": "10", "current_price": "105"}]
    assert risk.budget(acct, pos, {"MU": 101}) == pytest.approx(500 - 200 - 40)
    assert risk.budget(acct, pos, {}) == pytest.approx(500 - 200 - 1050)        # unknown stop counts in full
    assert risk.breached({"equity": "24500", "last_equity": "25000"})


def test_catalyst_classes():
    assert catalyst.classify([{"headline": "Micron beats, raises guidance"}])["type"] == "Earnings/guidance"
    assert catalyst.classify([{"headline": "Company prices $500M stock offering"}])["trap"]
    assert catalyst.classify([])["type"] == "None"


# 12-03 audit B3: the two live names that day. Headlines as Alpaca tagged them (NET's is the real one).
NET_1203 = {"headline": "Cloudflare and Major Tech Companies Issue Joint Call for Post-Quantum Cryptography Migration",
            "summary": "The companies say quantum computers threaten revenue and data across every quarter of the industry.",
            "symbols": ["NET", "MSFT", "IBM"]}


def test_catalyst_net_1203_sector_letter_is_not_earnings():
    # was "Earnings/guidance" because the summary said "revenue"/"quarter"; only the headline counts now
    r = catalyst.classify([NET_1203], "NET")
    assert not r["catalyst"] and r["type"] == "Other news" and not r["trap"]


def test_catalyst_panw_1203():
    assert catalyst.classify([], "PANW") == {"catalyst": False, "type": "None", "trap": False, "headline": ""}
    # a sector story tagged PANW that names only a peer is not PANW's catalyst (nor its trap)
    sector = [{"headline": "CrowdStrike beats earnings, raises guidance; cybersecurity stocks rally", "symbols": ["CRWD", "PANW"]},
              {"headline": "Zscaler faces SEC probe over disclosures", "symbols": ["ZS", "PANW"]}]
    r = catalyst.classify(sector, "PANW")
    assert not r["catalyst"] and not r["trap"] and r["type"] == "Other news"
    assert catalyst.classify(sector[:1], "CRWD")["type"] == "Earnings/guidance"
    assert catalyst.classify([{"headline": "Palo Alto Networks raises full-year guidance"}], "PANW")["type"] == "Earnings/guidance"
    assert catalyst.classify([{"headline": "PANW to acquire identity startup"}], "PANW")["type"] == "M&A"


def test_catalyst_headline_names_company():
    n = catalyst.names_company
    assert n("Cloudflare beats on revenue", "NET") and n("Earnings: (NYSE: NET) tops estimates", "NET")
    assert n("$NET jumps after earnings", "NET")
    assert not n("NET revenue rises at peer", "NET")            # ambiguous ticker as a plain word
    assert not n("Cloudflared tool update", "NET")              # whole words only
    assert n("Hims & Hers raises outlook", "HIMS") and n("Take-Two raises outlook", "TTWO")
    assert n("MU jumps on results", "MU") and not n("Mutual funds rise", "MU")
    assert n("Anything", None)                                  # no ticker: every headline counts
    # a trap must name the company too, and still drops it when it does
    assert catalyst.classify([{"headline": "Cloudflare prices $1B convertible offering"}], "NET")["trap"]


def test_company_names_cover_universe():
    from tjl import config as C
    assert set(C.COMPANY_NAMES) == set(C.UNIVERSE)


def test_current_bar_uses_last_trade():
    bars = [m5(DAY, "10:25", 1, 2, 1, 1.5)]
    _with_current_bar(bars, et(DAY, "10:32"), 2.5)
    assert bars[-1]["t"] == et(DAY, "10:30") and bars[-1]["close"] == 2.5


# ---------- premarket pipeline on a small synthetic universe ----------
def _weekdays_back(end, n):
    out, d = [], end
    while len(out) < n:
        if d.weekday() < 5 and (d.year != 2026 or sessions.is_trading_day(d)):
            out.append(d)
        d -= dt.timedelta(days=1)
    return out[::-1]


def _daily(days, start, step, rng=0.05, vol=5e6):
    out = []
    for i, d in enumerate(days):
        c = start + i * step
        out.append({"t": dt.datetime(d.year, d.month, d.day, tzinfo=ET), "date": d, "open": c, "high": c * (1 + rng / 2),
                     "low": c * (1 - rng / 2), "close": c, "volume": vol, "session": ""})
    return out


def _premarket_bot(tmp_path, mu_pre=(103, 104.6, 104.5), down=(), pre_over=None):
    day = DAY
    prior = sessions.prev_trading_day(day)
    days = _weekdays_back(prior, 260)
    names = ["MU", "NVDA", "AMD", "AVGO", "MRVL"]
    daily = {t: _daily(days, 50, 50 / 259) for t in names}          # ends at 100, steady uptrend, ADR ~5%
    for t in down:                                                    # ends at 100 from 200: below its 200d
        daily[t] = _daily(days, 200, -100 / 259)
    daily["SPY"] = _daily(days, 500, 1.0, rng=0.01, vol=8e7)
    hist, pre_today = {}, {}
    for d in _weekdays_back(prior, 15):
        for t in names:
            hist.setdefault(t, []).extend(series(d, "04:00", [99.5] * 66, "PRE", v=100))
            hist[t] += series(d, "09:30", [(99, 100.5, 100)] * 78, v=50_000)
    pre_today["MU"] = series(day, "04:00", [mu_pre] * 60, "PRE", v=400)
    for t in names[1:]:
        pre_today[t] = series(day, "04:00", [100.2] * 60, "PRE", v=100)
    for t, (bar, v) in (pre_over or {}).items():
        pre_today[t] = series(day, "04:00", [bar] * 60, "PRE", v=v)
    clk = {"t": et(day, "09:15")}
    api = FakeAlpaca(lambda: clk["t"])
    mk = add_daily_methods(FakeMarket(api, lambda: clk["t"], hist=hist,
                                      news=[{"headline": "Micron raises guidance", "symbols": ["MU"]}]), daily, pre_today)
    bot = Bot(api, mk, str(tmp_path), clock=lambda: clk["t"], sleep=lambda s: None, log=lambda m: None)
    bot.load_calendar()
    return bot, bot.premarket()


def test_premarket_flags_the_gapper(tmp_path):
    bot, final = _premarket_bot(tmp_path)
    assert final == ["MU"]
    assert bot.daily["catalyst"]["MU"]["type"] == "Earnings/guidance"
    ms = json.load(open(os.path.join(bot.dd, "morning.json")))
    r = ms["final_rows"]["MU"]
    assert r["gap"] > 0.03 and r["pm_rvol"] == pytest.approx(4.0) and r["pdh"] == pytest.approx(100.5)


def test_premarket_uses_the_2pct_fallback_only_when_no_name_gaps_3pct(tmp_path):
    bot, final = _premarket_bot(tmp_path, mu_pre=(102, 102.6, 102.5))     # MU +2.5%, the rest +0.2%
    assert final == ["MU"]
    ms = json.load(open(os.path.join(bot.dd, "morning.json")))
    assert ms["gap_min"] == 0.02 and ms["final_rows"]["MU"]["gap_fallback"]
    plan = [json.loads(x) for x in open(os.path.join(bot.dd, "events.jsonl")) if '"plan"' in x][-1]
    assert plan["gap_min"] == 0.02 and plan["gappers"] == ["MU"]


def test_gap_fallback_trade_is_tagged_in_the_report(tmp_path):
    bot, api, mk, clk = make(tmp_path)
    bot.plan["all_rows"]["MU"].update(gap_fallback=True, lane="gap2", lane_status="trial", lane_factor=0.25,
                                      lane_n=0, lane_avg=None, tradable=True)
    bot.plan["gap_min"] = 0.02
    bot.tick(clk["t"])
    t = bot.book["trades"][f"{DAY}-MU-A"]
    assert t["lane"] == "gap2" and t["grade"] == "Normal" and t["risk_actual"] <= 62.5 * 1.02
    at(clk, "16:12")
    bot.eod()
    assert "Fallback gap2 (2% gap): trial, 0/10 trades" in _real_row(bot)["Notes"]
    md = open(os.path.join(bot.dd, "report.md")).read()
    assert "(2% gap fallback: no name passed at 3%)" in md
    assert any(x.startswith(f"- {DAY}-MU-A (") and ", fallback gap2 (trial))" in x for x in md.splitlines())
    assert "**Fallback lanes:** no closed trades yet" in md                 # the trade is still open


def test_premarket_takes_a_below200_gapper_at_quarter_size(tmp_path):
    bot, final = _premarket_bot(tmp_path, mu_pre=(100.1, 100.3, 100.2), down=("NVDA",),
                                pre_over={"NVDA": ((103, 104.6, 104.5), 600)})    # +4.5%, RVOL 6
    assert final == ["NVDA"]
    ms = json.load(open(os.path.join(bot.dd, "morning.json")))
    r = ms["final_rows"]["NVDA"]
    assert r["lane"] == "below200" and r["lane_factor"] == 0.25 and r["plan"]["risk_planned"] == pytest.approx(62.5)
    plan = [json.loads(x) for x in open(os.path.join(bot.dd, "events.jsonl")) if '"plan"' in x][-1]
    assert plan["lanes"] == {"NVDA": "below200"}


def test_premarket_ignores_a_below200_gapper_without_the_volume(tmp_path):
    bot, final = _premarket_bot(tmp_path, mu_pre=(100.1, 100.3, 100.2), down=("NVDA",),
                                pre_over={"NVDA": ((103, 104.6, 104.5), 300)})    # RVOL 3 < 5
    assert final == []


def test_next_in_line_joins_at_1100_once(tmp_path):
    bot, api, mk, clk = make(tmp_path, now="10:59")
    amd = dict(bot.plan["all_rows"]["MU"], ticker="AMD", lane="core", tradable=True, pml=102.0)   # a real row has pml
    bot.plan["all_rows"]["AMD"] = amd
    bot.plan["ranked"] = ["MU", "AMD"]
    bot.next_in_line(clk["t"])
    assert bot.daily["final"] == ["MU"]                                       # not before 11:00
    bot.next_in_line(at(clk, "11:00"))
    assert bot.daily["final"] == ["MU", "AMD"]
    saved = json.load(open(os.path.join(bot.dd, "morning.json")))["all_rows"]["AMD"]
    assert saved["lane"] == "next" and saved["lane_factor"] == 0.25 and saved["plan"]["risk_planned"] == 62.5
    bot.daily["final"] = ["MU"]
    bot.next_in_line(at(clk, "11:30"))
    assert bot.daily["final"] == ["MU"]                                       # once a day


def test_no_next_in_line_after_a_trade(tmp_path):
    bot, api, mk, clk = make(tmp_path)
    bot.plan["all_rows"]["AMD"] = dict(bot.plan["all_rows"]["MU"], ticker="AMD", lane="core", tradable=True)
    bot.plan["ranked"] = ["MU", "AMD"]
    bot.tick(clk["t"])                                                        # MU trades at 10:33
    bot.next_in_line(at(clk, "11:00"))
    assert bot.daily["final"] == ["MU"]


def test_lane_status_change_is_logged_and_alerted(tmp_path):
    from tjlbot import report
    bot, api, mk, clk = make(tmp_path)
    for i in range(10):
        bot.book["trades"][f"x{i}"] = {"id": f"x{i}", "date": "2026-12-01", "ticker": "IONQ", "lane": "below200",
                                       "status": "closed", "pnl": 30.0, "risk_actual": 100.0, "st": {}}
    st = bot.lane_statuses()
    assert st["below200"]["status"] == "earned" and bot.book["lane_status"]["below200"] == "earned"
    assert bot.daily["lane_changes"][0]["to"] == "earned"
    assert "Fallback lane below200: trial -> earned" in report.summary(bot, [])
    assert bot.lane_statuses() and bot.daily["lane_changes"] == []           # logged once
    table = "\n".join(report.lanes_table(bot))
    assert "| below200 (below 200d, strong gapper) | 10/10 | 100% | +0.30R | $+300.00 | earned (1x) |" in table


def test_full_day_two_jobs(tmp_path):
    """Morning job from 10:30 to the 14:15 hand-over, then the afternoon job: flat by 15:51 and the report."""
    bot, api, mk, clk = make(tmp_path, now="10:30")
    mk.bars["MU"] = _today()["MU"][:12] + series(DAY, "10:30", [(104.6, 105.2, 105)] + [(104.8, 105.1, 104.9)] * 72)

    def sleep(s):
        clk["t"] += dt.timedelta(seconds=max(s, 1))
    bot.sleep = sleep
    bot.save()
    bot.auto()
    assert dt.time(14, 15) <= clk["t"].time() < dt.time(14, 17)
    t = bot.book["trades"][f"{DAY}-MU-A"]
    assert t["status"] == "open"
    at(clk, "14:17")
    bot2 = Bot(api, mk, str(tmp_path), clock=lambda: clk["t"], sleep=sleep, log=lambda m: None)   # fresh job
    bot2.auto()
    t = bot2.book["trades"][f"{DAY}-MU-A"]
    assert t["status"] == "closed" and t["exit_reason"] == "Time 3:51" and not api.pos
    assert bot2.daily["eod_done"] and os.path.exists(os.path.join(bot2.dd, "report.md"))
    assert clk["t"].time() < dt.time(16, 16)


def _webull_files(tmp_path, gaps, prior=None):
    """Webull-format saved results: a snapshot (pre_close) and today's 5m PRE bars, newest first."""
    snap, bars = [], []
    for t, last in gaps.items():
        snap.append({"symbol": t, "pre_close": str((prior or {}).get(t, 100.0)), "close": "101"})
        rows = []
        for i in range(60):   # 04:00-08:55 ET = 09:00-13:55 UTC in December
            utc = dt.datetime(2026, 12, 1, 9, 0, tzinfo=dt.timezone.utc) + dt.timedelta(minutes=5 * i)
            rows.append({"time": utc.strftime("%Y-%m-%dT%H:%M:%S.000+0000"), "open": str(last), "high": str(last + 0.1),
                         "low": str(last - 0.1), "close": str(last), "volume": "400", "trading_session": "PRE"})
        bars.append({"symbol": t, "result": rows[::-1]})
    sp, bp = os.path.join(tmp_path, "snap.json"), os.path.join(tmp_path, "pre.json")
    json.dump(snap, open(sp, "w"))
    json.dump({"result": bars}, open(bp, "w"))
    return sp, bp


def test_crosscheck_agrees_and_finds_misses(tmp_path):
    from tjlbot.__main__ import main
    bot, final = _premarket_bot(tmp_path)
    # Webull agrees on MU; shows NVDA gapping 4% (the bot's feed saw it flat); AMD's prior close differs
    sp, bp = _webull_files(tmp_path, {"MU": 104.5, "NVDA": 104.0, "AMD": 100.2, "AVGO": 100.2, "MRVL": 100.2},
                           prior={"AMD": 101.0})
    main(["crosscheck", "--state", str(tmp_path), "--date", DAY.isoformat(), "--snapshot", sp, "--pre", bp])
    st = json.load(open(os.path.join(bot.dd, "crosscheck.json")))
    assert st["flagged_both"] == ["MU"] and not st["flagged_bot_only"]
    assert [m["ticker"] for m in st["missed"]] == ["NVDA"] and "gap" in st["missed"][0]["why"]
    issues = {d["ticker"]: " ".join(d["issues"]) for d in st["data_issues"]}
    assert "gap" in issues["NVDA"] and "prior close" in issues["AMD"] and "MU" not in issues
    assert os.path.exists(os.path.join(bot.dd, "crosscheck.md"))


# ---------- Alpaca replaces and cancels asynchronously (smoke run 2026-12-01) ----------
def _events(bot):
    with open(os.path.join(bot.dd, "events.jsonl")) as f:
        return [json.loads(x) for x in f]


def _to_1r(bot, api, mk, clk):
    bot.tick(clk["t"])
    t = bot.book["trades"][f"{DAY}-MU-A"]
    mk.bars["MU"] += series(DAY, "10:35", [(108, 109.5, 109)] * 63)
    api.move("MU", 109.0, high=109.5)
    return t


def test_partial_waits_until_alpaca_has_shrunk_the_stop(tmp_path):
    """The old stop keeps holding the shares until it shows "replaced"; selling before that is refused with
    'insufficient qty available' (seen live). The partial must wait for the replace, not fail."""
    bot, api, mk, clk = make(tmp_path)
    api.replace_lag = 2
    t = _to_1r(bot, api, mk, clk)
    bot.tick(at(clk, "10:41"))
    assert t["partials_filled"] == 1
    assert int(api.order(t["stop_id"])["qty"]) == api.pos["MU"]["qty"] == t["qty"] - t["targets"][0]["qty"]
    assert not [e for e in _events(bot) if e["kind"] == "order error"]


def test_partial_that_cannot_sell_puts_the_stop_back_over_the_whole_position(tmp_path):
    bot, api, mk, clk = make(tmp_path)
    real_submit = api.submit

    def refuse_market_sells(order):
        if order["side"] == "sell" and order["type"] == "market":
            raise AlpacaError("POST /v2/orders -> 403: insufficient qty available for order", 403)
        return real_submit(order)
    t = _to_1r(bot, api, mk, clk)
    api.submit = refuse_market_sells
    bot.tick(at(clk, "10:41"))
    assert t["partials_filled"] == 0 and not t["targets"][0]["done"]
    assert int(api.order(t["stop_id"])["qty"]) == api.pos["MU"]["qty"] == t["qty"]     # every share covered again
    assert "stop restored" in [e["kind"] for e in _events(bot)]


def test_no_partial_sale_when_the_stop_filled_during_the_shrink(tmp_path):
    """If the price falls through the stop while Alpaca is replacing it, the position is gone: selling a partial
    then would open a short."""
    bot, api, mk, clk = make(tmp_path)
    t = _to_1r(bot, api, mk, clk)
    real_replace = api.replace

    def replace_then_old_stop_fills(oid, **fields):
        r = real_replace(oid, **fields)
        old = api.o[oid]
        old["status"] = "new"
        api._fill(old, float(old["stop_price"]))
        api.o[r["id"]]["status"] = "canceled"
        return r
    api.replace = replace_then_old_stop_fills
    n = len(api.submitted)
    bot.tick(at(clk, "10:41"))
    assert "MU" not in api.pos and len(api.submitted) == n           # no sell order after the stop filled


# ---------- safety fixes (audit 2026-11-30) ----------
class _Sync:
    def __init__(self):
        self.forced = 0

    def __call__(self, force=False):
        self.forced += bool(force)


DAY2 = dt.date(2026, 12, 2)


def _saved(tmp_path, tid):
    return json.load(open(os.path.join(tmp_path, "runs", "tjl-bot", "book.json")))["trades"][tid]


def test_stop_changes_are_saved_and_pushed_at_once(tmp_path):
    """A runner that dies between 10-minute syncs must not leave a stale stop id in the saved state."""
    bot, api, mk, clk = make(tmp_path, ab_last="A")          # version B: partial, then breakeven
    bot.sync = sync = _Sync()
    bot.tick(clk["t"])
    t = bot.book["trades"][f"{DAY}-MU-B"]
    n = sync.forced
    mk.bars["MU"].append(m5(DAY, "10:35", 105, 110.5, 104.9, 110))
    api.move("MU", 110.0, high=110.5)
    bot.tick(at(clk, "10:41"))
    assert t["partials_filled"] == 1 and t["stop_now"] >= round(t["fill"], 2)
    assert sync.forced >= n + 2                               # the partial and the stop move each pushed
    saved = _saved(tmp_path, t["id"])
    assert saved["stop_id"] == t["stop_id"] and saved["stop_now"] == t["stop_now"] and saved["partials_filled"] == 1


def _stale_state(tmp_path):
    """Entry, a partial and a stop move happened, but the saved state is from before them (lost sync)."""
    bot, api, mk, clk = make(tmp_path)
    api.cancel_lag = 1                                        # act like Alpaca (async cancels, 403 on oversell)
    bot.tick(clk["t"])
    t = bot.book["trades"][f"{DAY}-MU-A"]
    stale = json.loads(json.dumps(t))
    mk.bars["MU"] += series(DAY, "10:35", [(108, 109.5, 109)] * 63)
    api.move("MU", 109.0, high=109.5)
    bot.tick(at(clk, "10:41"))                                # partial 1 sold, stop shrunk (new id)
    bot.move_stop(t, t["stop_now"] + 0.5, "test")            # and moved (another new id)
    live = (t["stop_id"], t["stop_now"])
    t.clear()
    t.update(stale)                                           # the job restarts on the old state
    return bot, api, mk, clk, t, live


def test_reconcile_adopts_the_live_stop_after_a_lost_sync(tmp_path):
    bot, api, mk, clk, t, live = _stale_state(tmp_path)
    bot.reconcile(api.positions(), at(clk, "10:45"))
    assert (t["stop_id"], t["stop_now"]) == live and t["status"] == "open" and "MU" in api.pos
    assert t["targets"][0]["done"] and t["partials_filled"] == 1     # the sold third is not sold again
    kinds = [e["kind"] for e in _events(bot)]
    assert "stop adopted" in kinds and "stop missing" not in kinds


def test_close_cancels_every_order_for_the_ticker(tmp_path):
    """close() used to cancel only the remembered stop; a live stop with another id kept the shares, so the sale was
    refused and the position stayed open."""
    bot, api, mk, clk, t, live = _stale_state(tmp_path)
    bot.close(t, "Manual", "test")
    assert "MU" not in api.pos and not api.orders("open")


def _day2(tmp_path, api, mk, now, carry_date):
    """The next session with the A trade from DAY still open (carried, or left open by a missed afternoon job)."""
    clk = {"t": et(DAY2, now)}
    api.now = lambda: clk["t"]
    mk.clock = lambda: clk["t"]
    tid = f"{DAY}-MU-A"
    book = json.load(open(os.path.join(tmp_path, "runs", "tjl-bot", "book.json")))
    book["trades"][tid].update(carry_date=carry_date, carried=bool(carry_date))
    json.dump(book, open(os.path.join(tmp_path, "runs", "tjl-bot", "book.json"), "w"))
    bot = Bot(api, mk, str(tmp_path), clock=lambda: clk["t"], sleep=lambda s: None, log=lambda m: None)
    bot.load_calendar()
    return bot, clk, bot.book["trades"][tid]


def test_carried_position_is_not_managed_before_the_open(tmp_path):
    """At 9:16 a premarket 5m close below the 21 EMA used to cancel the stop and queue a sale for the open."""
    bot, api, mk, clk = make(tmp_path)
    bot.tick(clk["t"])
    bot.save()
    mk.bars["MU"] = series(DAY2, "08:00", [110] * 12 + [104], "PRE")         # premarket drop below the EMA
    api.px["MU"] = 104.0
    bot2, clk2, t = _day2(tmp_path, api, mk, "09:16", DAY.isoformat())
    n = len(api.submitted)
    bot2.tick(clk2["t"])
    assert len(api.submitted) == n and "MU" in api.pos
    assert api.order(t["stop_id"])["status"] == "new"                        # the stop still protects it


def test_unplanned_carry_is_closed_at_the_open(tmp_path):
    """No 15:45 decision ran (no afternoon job), so the position was held overnight by accident: close it at 9:30."""
    bot, api, mk, clk = make(tmp_path)
    bot.tick(clk["t"])
    bot.save()
    mk.bars["MU"] = series(DAY2, "09:00", [105] * 7, "PRE") + series(DAY2, "09:30", [105])
    api.px["MU"] = 105.0
    bot2, clk2, t = _day2(tmp_path, api, mk, "09:16", None)
    bot2.tick(clk2["t"])
    assert "MU" in api.pos                                                    # nothing before the open
    clk2["t"] = et(DAY2, "09:31")
    bot2.tick(clk2["t"])
    bot2.tick(clk2["t"])
    assert "MU" not in api.pos and t["status"] == "closed" and t["exit_reason"] == "Overnight exit"
    assert "unplanned carry" in [e["kind"] for e in _events(bot2)]


def _earnings(tmp_path, as_of, names=None):
    json.dump({"as_of": as_of, "earnings": names or {}}, open(os.path.join(tmp_path, "earnings.json"), "w"))


def test_carry_cap_counts_every_position_carried_tonight(tmp_path):
    bot, api, mk, clk = make(tmp_path, now="15:46")
    _earnings(tmp_path, DAY.isoformat())                      # fresh, and no earnings coming: carry allowed
    mu = {"id": "Y", "ticker": "MU"}
    assert bot.carry_policy(mu, 100.0, 30) == (True, "")     # $3,000 alone fits the $5,000 cap
    api.px["NVDA"] = 150.0
    api.pos["NVDA"] = {"qty": 20, "avg": 150.0}
    bot.book["trades"]["X"] = {"id": "X", "ticker": "NVDA", "status": "open", "date": DAY.isoformat(),
                               "carry_date": DAY.isoformat()}
    ok, why = bot.carry_policy(mu, 100.0, 30)                # + $3,000 NVDA already carried tonight
    assert not ok and "5,000" in why


def test_no_carry_on_a_stale_earnings_calendar(tmp_path):
    bot, api, mk, clk = make(tmp_path, now="15:46")
    _earnings(tmp_path, "2026-11-20", {"AAPL": "2027-01-28"})
    ok, why = bot.carry_policy({"id": "Y", "ticker": "MU"}, 100.0, 30)
    assert not ok and "old" in why


def test_report_lists_problems_and_a_missing_plan(tmp_path):
    """A crashed scan used to read exactly like a quiet day."""
    bot, api, mk, clk = make(tmp_path)
    bot.event("error", where="premarket", error="ConnectionError('data API down')")
    at(clk, "16:12")
    bot.eod()
    md = open(os.path.join(bot.dd, "report.md")).read()
    assert "data API down" in md and "no 9:15 plan" in md.lower()


def test_report_tells_an_unplanned_overnight_hold_from_a_carry(tmp_path):
    """A job that only writes the report after a missed afternoon run used to print 'OPEN (carried)'."""
    bot, api, mk, clk = make(tmp_path)
    bot.tick(clk["t"])
    bot.event("closed", trade="some-other-trade", reason="Stop")     # a trade close is not a 9:15 plan
    at(clk, "16:40")
    bot.eod()
    md = open(os.path.join(bot.dd, "report.md")).read()
    assert "NOT a planned carry" in md and "OPEN (carried)" not in md and "no 9:15 plan" in md.lower()


def test_outside_spy_rule_trade_is_sized_down_and_tagged(tmp_path):
    bot, api, mk, clk = make(tmp_path, catalyst_ok=False)
    bot.plan["spy"] = {"state": "Trend down", "above200": False}
    bot.tick(clk["t"])
    t = bot.book["trades"][f"{DAY}-MU-A"]
    assert t["grade"] == "Normal" and t["risk_actual"] <= 125 * 1.01
    at(clk, "16:12")
    bot.eod()
    rows = json.load(open(os.path.join(bot.dd, "notion_rows.json")))
    real = [r["properties"] for r in rows if r["properties"]["Status"] in ("Open", "Closed")][0]
    assert real["Notes"].startswith("Outside SPY rule")
    assert "outside SPY rule" in open(os.path.join(bot.dd, "report.md")).read()


# ---------- "Rule followed" from the log (go/no-go criterion 4) ----------
def _real_row(bot):
    rows = json.load(open(os.path.join(bot.dd, "notion_rows.json")))
    return [r["properties"] for r in rows if r["properties"]["Status"] in ("Open", "Closed")][0]


def test_rule_followed_yes_on_a_clean_trade(tmp_path):
    bot, api, mk, clk = make(tmp_path)
    bot.tick(clk["t"])
    at(clk, "16:12")
    bot.eod()
    assert _real_row(bot)["Rule followed"] == "__YES__"


def test_rule_followed_no_when_execution_went_off_plan(tmp_path):
    bot, api, mk, clk = make(tmp_path)
    real_submit = api.submit

    def refuse_market_sells(order):
        if order["side"] == "sell" and order["type"] == "market":
            raise AlpacaError("POST /v2/orders -> 403: insufficient qty available for order", 403)
        return real_submit(order)
    t = _to_1r(bot, api, mk, clk)
    api.submit = refuse_market_sells
    bot.tick(at(clk, "10:41"))                                # the partial is refused: stop restored
    api.submit = real_submit
    at(clk, "16:12")
    bot.eod()
    row = _real_row(bot)
    assert row["Rule followed"] == "__NO__" and "stop restored" in row["Notes"]
    assert "rule deviation" in open(os.path.join(bot.dd, "report.md")).read()


def test_a_position_closed_outside_the_bot_is_not_called_a_stop_out(tmp_path):
    bot, api, mk, clk = make(tmp_path)
    bot.tick(clk["t"])
    t = bot.book["trades"][f"{DAY}-MU-A"]
    api.cancel(t["stop_id"])                                  # closed by hand in the Alpaca app
    api.submit({"symbol": "MU", "qty": str(api.pos["MU"]["qty"]), "side": "sell", "type": "market",
                "time_in_force": "day"})
    bot.tick(at(clk, "10:40"))
    assert t["status"] == "closed" and t["exit_reason"] == "Manual" and "outside" in t["exit_why"]
    at(clk, "16:12")
    bot.eod()
    assert _real_row(bot)["Rule followed"] == "__NO__"


# ---------- audit 2026-12-03 ----------
def test_shadow_row_counts_as_rule_followed_and_keeps_the_spy_tag(tmp_path):
    bot, api, mk, clk = make(tmp_path, catalyst_ok=False)
    bot.plan["spy"] = {"state": "Sideways", "above200": True}
    bot.tick(clk["t"])
    at(clk, "16:12")
    bot.eod()
    rows = [r["properties"] for r in json.load(open(os.path.join(bot.dd, "notion_rows.json")))]
    shadow = [r for r in rows if r["Status"] == "Shadow"]
    assert shadow and all(r["Rule followed"] == "__YES__" for r in shadow)
    assert all(r["Notes"].startswith("Outside SPY rule") for r in shadow)


def test_no_account_balance_in_the_book(tmp_path):
    root = os.path.join(tmp_path, "runs", "tjl-bot")
    os.makedirs(root)
    json.dump({"trades": {}, "ab_last": None, "start_equity": 99999.0}, open(os.path.join(root, "book.json"), "w"))
    bot, api, mk, clk = make(tmp_path)
    bot.tick(clk["t"])
    bot.save()
    assert "start_equity" not in json.load(open(os.path.join(root, "book.json")))


def test_test_drawdown_pause_uses_trade_pnl_not_a_stored_balance(tmp_path):
    bot, api, mk, clk = make(tmp_path)
    bot.book["trades"]["old"] = {"id": "old", "date": "2026-11-01", "ticker": "NVDA", "status": "closed",
                                 "pnl": -2600.0}
    assert bot.entry_allowed(clk["t"], api.account(), bot.flags())       # -$2,600 so far: still trading
    api.last_equity = float(api.account()["equity"]) + 400                # today -$400: -$3,000 in all
    assert not bot.entry_allowed(clk["t"], api.account(), bot.flags())
    assert "drawdown" in bot.daily["halted"]


def test_order_trail_is_in_the_event_log(tmp_path):
    bot, api, mk, clk = make(tmp_path)
    bot.tick(clk["t"])
    t = bot.book["trades"][f"{DAY}-MU-A"]
    ev = {e["kind"]: e for e in _events(bot)}
    assert ev["entry"]["client_order_id"] == f"{t['id']}-E1" and ev["entry"]["order_id"] == t["entry_id"]
    assert ev["stop placed"]["order_id"] == t["stop_id"] and ev["stop placed"]["client_order_id"].endswith("-S2")
    assert ev["stop placed"]["qty"] == t["qty"] and ev["stop placed"]["stop"] == t["stop0"]
    bot.tick(at(clk, "15:46"))                                            # not in profit: closed at the carry check
    ev = {e["kind"]: e for e in _events(bot)}
    assert ev["carry check"]["carry"] is False and ev["carry check"]["trade"] == t["id"]
    assert ev["close"]["fill"] and ev["close"]["client_order_id"].startswith(t["id"] + "-X")


def test_heartbeat_marks_the_loop_alive(tmp_path):
    bot, api, mk, clk = make(tmp_path, now="11:00")
    bot.daily["final"] = []
    def five_minutes(_s):
        clk["t"] += dt.timedelta(minutes=5)
    bot.sleep = five_minutes
    bot.run_until(11 * 60 + 30)                                           # ticks at 11:00, :05, ... :25
    beats = [e for e in _events(bot) if e["kind"] == "heartbeat"]
    assert [b["ts"][11:16] for b in beats] == ["11:00", "11:15"] and beats[-1]["ticks"] == 4
    assert beats[0]["halt"] is False and bot.daily["last_tick"].startswith(f"{DAY}T11:25")


# ---------- watch-only study (user 2026-12-03) ----------
def test_breakout_replay_matches_the_trigger_rule():
    from tjl import shadow
    bars = _today()["MU"]                                   # PM high 104; RTH highs 103.5, 103.8, then 105 at 10:30
    a = shadow.breakout(bars, DAY, "A")
    # the 10:30 bar opened above the 104 level (the fixture opens each bar at its close), so entry is that open
    assert a["time"] == "10:30" and a["level"] == 104.0 and a["entry"] == 104.8
    assert a["stop"] == pytest.approx(101.0)                                           # min(PMH 104 x 0.99, LOD 101)
    b = shadow.breakout(bars, DAY, "B")
    assert b["time"] == "10:30" and b["stop"] == pytest.approx(99.99)
    assert shadow.breakout([x for x in bars if x["high"] < 104], DAY, "A") is None


def _watch_bot(tmp_path):
    bot, api, mk, clk = make(tmp_path, now="16:12")
    mu = bot.plan["all_rows"]["MU"]
    nvda = dict(mu, ticker="NVDA", gap=0.035)
    amd = dict(mu, ticker="AMD", core=False, gap=0.05, checks={"gap >= 3%": True, "above prior-day high": False})
    bot.plan.update(rows=[mu, nvda, amd], final=["MU"], all_rows={"MU": mu, "NVDA": nvda, "AMD": amd})
    for t in ("NVDA", "AMD", "IONQ"):
        mk.bars[t] = list(mk.bars["MU"])
    mk.h["NVDA"] = _hist()["MU"]
    ionq_pre = series(DAY, "08:30", [(102, 104, 103)] * 6, "PRE")          # 103 at 9:00 vs prior close 100: +3%
    aapl_pre = series(DAY, "08:30", [(100, 101, 100.5)] * 6, "PRE")        # +0.5%: not a gapper
    mk.premarket = lambda symbols, day, upto="09:00": {"IONQ": ionq_pre, "AAPL": aapl_pre}
    os.makedirs(bot.dd, exist_ok=True)
    json.dump({"all": {"IONQ": {"close": 50.0, "sma200": 70.0, "adr20": 0.08, "step1_fails": ["below 200d"],
                                "levels": {"prior_close": 100.0}, "group": "Space"},
                       "AAPL": {"close": 100.0, "sma200": 90.0, "adr20": 0.02, "step1_fails": ["ADR20 < 3%"],
                                "levels": {"prior_close": 100.0}, "group": "Mega"}}},
              open(os.path.join(bot.dd, "after_close.json"), "w"))
    return bot, api, mk, clk


def test_watch_only_names_are_simulated_and_reported_without_orders(tmp_path):
    bot, api, mk, clk = _watch_bot(tmp_path)
    bot.eod()
    assert not api.submitted                                               # a study, never an order
    w = bot.daily["watch"]
    assert set(w) == {"NVDA", "AMD", "IONQ"}
    assert w["NVDA"]["kind"] == "unranked" and "ranked 2 of 2" in w["NVDA"]["why"]
    assert w["AMD"]["kind"] == "filtered" and "above prior-day high" in w["AMD"]["why"]
    assert "below 200d" in w["IONQ"]["why"] and "200d 70.00" in w["IONQ"]["why"]
    assert w["NVDA"]["A"]["time"] == "10:30" and w["NVDA"]["A"]["volume_ok"]          # PM RVOL 2.0 > 1.5
    assert w["IONQ"]["A"]["volume_ok"] is False                             # no premarket history: RVOL unknown
    rows = [r["properties"] for r in json.load(open(os.path.join(bot.dd, "notion_rows.json")))]
    watch = [r for r in rows if "(watch:" in r["Trade"]]
    assert len(watch) == 3 and all(r["Status"] == "Skipped" and "P&L $" not in r for r in watch)
    assert all("watch-only, no order" in r["Notes"] for r in watch)
    md = open(os.path.join(bot.dd, "report.md")).read()
    assert "Watch-only" in md and "| IONQ | filtered: daily screen: below 200d" in md
    assert any(e["kind"] == "watch" for e in _events(bot))


def test_a_failing_watch_study_does_not_cost_the_report(tmp_path):
    bot, api, mk, clk = _watch_bot(tmp_path)

    def broken(*a, **k):
        raise RuntimeError("data down")
    mk.premarket = broken
    bot.eod()
    assert os.path.exists(os.path.join(bot.dd, "report.md")) and bot.daily["eod_done"]
    assert any(e["kind"] == "error" and e["where"] == "eod watch" for e in _events(bot))


# ---------- daily missed-trades log (docs/missed-trades-routine.md) ----------
def _missed_state(tmp_path):
    from test_tjl import _ms as ms_row
    root = os.path.join(tmp_path, "runs", "tjl-bot")
    dd = os.path.join(root, DAY.isoformat())
    os.makedirs(dd)
    mu = ms_row()["all_rows"]["MU"]
    nvda = dict(mu, ticker="NVDA")
    ms = {"date": DAY.isoformat(), "spy": {"state": "Sideways", "above200": True}, "final": ["MU"],
          "rows": [mu, nvda], "all_rows": {"MU": mu, "NVDA": nvda}}
    ac = {"all": {"MU": {"step1": True, "close": 99, "levels": {"prior_close": 99}},
                  "NVDA": {"step1": True, "close": 99, "levels": {"prior_close": 99}},
                  "IONQ": {"step1": False, "step1_fails": ["below 200d"], "close": 99.0, "sma200": 140.0, "adr20": 0.09,
                           "levels": {"prior_close": 99.0}}}}
    for name, obj in (("morning.json", ms), ("after_close.json", ac), ("day.json", {"final": ["MU"], "skipped": {}})):
        json.dump(obj, open(os.path.join(dd, name), "w"))
    json.dump({"trades": {f"{DAY}-MU-A": {"id": f"{DAY}-MU-A", "date": DAY.isoformat(), "ticker": "MU",
                                          "status": "closed"}}}, open(os.path.join(root, "book.json"), "w"))
    bars = {t: _today()["MU"] for t in ("MU", "NVDA", "IONQ")}
    return root, dd, bars


def test_missed_log_places_every_name_in_the_funnel_and_simulates_it(tmp_path):
    from tjlbot import missed
    root, dd, bars = _missed_state(tmp_path)
    st = missed.run(dd, bars, DAY.isoformat())
    n = st["names"]
    assert n["MU"]["stage"] == "traded" and n["NVDA"]["stage"] == "unranked" and "ranked 2 of 2" in n["NVDA"]["why"]
    assert n["IONQ"]["bucket"] == "screen: below 200d" and "200d 140.00" in n["IONQ"]["why"]
    assert n["IONQ"]["A"]["time"] == "10:30" and n["NVDA"]["A"]["volume_ok"] is True        # bot's PM RVOL 2.0
    assert n["AAPL"].get("no_bars")
    assert st["risk"] == 125                                                                 # SPY sideways: half risk
    assert "Breakouts under the bot's rule: 3 of 75" in missed.report(st)   # the fixture's breakouts don't pay


def test_missed_log_is_one_entry_per_name_and_day_and_says_no_rule_change_yet(tmp_path):
    from tjlbot import missed
    root, dd, bars = _missed_state(tmp_path)
    st = missed.run(dd, bars, DAY.isoformat())
    missed.update_log(root, st)
    lines = missed.update_log(root, st)                                  # a re-run replaces the day, never doubles it
    assert sorted(x["ticker"] for x in lines) == ["IONQ", "MU", "NVDA"]
    s = open(os.path.join(root, "missed-summary.md")).read()
    assert "Trading days logged: 1" in s and "20-30 trading days" in s and "no rule changes" in s
    assert "| screen: below 200d | 1 | 1 |" in s


# ---------- marketable limit entry (TJL_ENTRY=limit) ----------
def test_entry_limit_price():
    from tjlbot.engine import entry_limit
    assert entry_limit(468.70, 23.79) == 470.11          # PANW 12-03: 0.3% ($1.41) < 0.1R ($2.38)
    assert entry_limit(50.0, 1.0) == 50.10               # 0.1R ($0.10) < 0.3% ($0.15)
    assert entry_limit(5.0, 0.01) == 5.01                # never less than a cent


def _limit_mode(monkeypatch):
    from tjlbot import settings as S
    monkeypatch.setattr(S, "ENTRY_TYPE", "limit")


def test_market_entry_logs_slippage(tmp_path):
    bot, api, mk, clk = make(tmp_path)
    bot.tick(clk["t"])
    t = bot.book["trades"][f"{DAY}-MU-A"]
    assert t["entry_ref"] == 105.0 and "entry_limit" not in t
    ev = [json.loads(x) for x in open(os.path.join(bot.dd, "events.jsonl"))]
    e = [x for x in ev if x["kind"] == "entry"][0]
    assert e["order_type"] == "market" and e["last"] == 105.0 and e["slip"] == round(t["fill"] - 105.0, 4)


def test_limit_entry_fills_when_marketable(tmp_path, monkeypatch):
    _limit_mode(monkeypatch)
    bot, api, mk, clk = make(tmp_path)
    bot.tick(clk["t"])
    t = bot.book["trades"][f"{DAY}-MU-A"]
    buy = api.submitted[0]
    assert buy["type"] == "limit" and float(buy["limit_price"]) == t["entry_limit"] > 105.0
    assert t["status"] == "open" and t["fill"] <= t["entry_limit"] and api.submitted[1]["type"] == "stop"


def test_limit_entry_missed_then_retried_then_given_up(tmp_path, monkeypatch):
    _limit_mode(monkeypatch)
    bot, api, mk, clk = make(tmp_path)
    real_today = mk.today

    def today_seen_late(symbols, day):                   # the bot sees 105, the broker is already at 110
        bars, cut, last = real_today(symbols, day)
        return bars, cut, {s: (105.0, p[1]) for s, p in last.items()}
    mk.today = today_seen_late
    api.px["MU"] = 110.0
    api.cancel_lag = 2                                   # Alpaca cancels asynchronously
    bot.tick(clk["t"])
    tid = f"{DAY}-MU-A"
    t = bot.book["trades"][tid]
    assert t["status"] == "failed" and "MU" not in api.pos
    assert api.o[t["entry_id"]]["status"] == "canceled"
    assert bot.daily["entry_misses"] == {"MU": 1} and not bot.trades_today()
    bot.tick(at(clk, "10:34"))                           # second try, new client id
    ids = [o["client_order_id"] for o in api.submitted if o["side"] == "buy"]
    assert ids == [f"{tid}-E1", f"{tid}-E2"]
    assert bot.daily["entry_misses"] == {"MU": 2}
    bot.tick(at(clk, "10:35"))                           # ENTRY_TRIES reached: no third buy
    assert len([o for o in api.submitted if o["side"] == "buy"]) == 2
    assert not [o for o in api.orders("open")]


def test_restart_cancels_a_resting_limit_entry(tmp_path, monkeypatch):
    _limit_mode(monkeypatch)
    bot, api, mk, clk = make(tmp_path)
    tid = f"{DAY}-MU-A"
    # the job died right after submitting a limit buy that did not fill
    bot.book["trades"][tid] = {"id": tid, "date": DAY.isoformat(), "ticker": "MU", "version": "A", "status": "pending",
                               "entry_time": clk["t"].isoformat(), "order_ids": [], "n": 1}
    api.submit({"symbol": "MU", "qty": "10", "side": "buy", "type": "limit", "limit_price": "100.00",
                "time_in_force": "day", "client_order_id": f"{tid}-E1"})
    bot.reconcile(api.positions(), at(clk, "10:36"))
    assert bot.book["trades"][tid]["status"] == "failed"
    assert not [o for o in api.orders("open")]
    api.move("MU", 99.0, low=99.0)                       # the price comes back: nothing fills
    assert "MU" not in api.pos


def test_report_shows_spy_beside_the_bot_info_only(tmp_path):
    bot, api, mk, clk = make(tmp_path)
    bot.tick(clk["t"])
    mk.bars["MU"] += series(DAY, "10:35", [(108, 109.5, 109)] * 63) + series(DAY, "15:50", [(108, 109, 108.5)] * 2)
    api.move("MU", 109.0, high=109.5)
    bot.tick(at(clk, "10:41"))
    bot.tick(at(clk, "15:46"))
    bot.tick(at(clk, "15:47"))
    at(clk, "16:12")
    prev = DAY - dt.timedelta(days=1)
    mk.daily = lambda symbols, day: {"SPY": [{"date": prev, "close": 600.0}]}
    api.px["SPY"] = 606.0
    bot.eod()
    v = bot.daily["spy_vs"]
    assert v["spy_pct"] == 1.0 and v["spy_usd"] == 250.0 and v["since"] == DAY.isoformat()
    md = open(os.path.join(bot.dd, "report.md")).read()
    assert "SPY since" in md and "Info only" in md


def test_spy_line_failure_does_not_cost_the_report(tmp_path):
    bot, api, mk, clk = make(tmp_path)
    at(clk, "16:12")
    prev = (DAY - dt.timedelta(days=1)).isoformat()
    bot.book["trades"]["x"] = {"date": prev, "closed_at": prev, "status": "closed", "pnl": 10.0}
    mk.daily = lambda symbols, day: (_ for _ in ()).throw(RuntimeError("no data"))
    bot.eod()
    assert "spy_vs" not in bot.daily and os.path.exists(os.path.join(bot.dd, "report.md"))

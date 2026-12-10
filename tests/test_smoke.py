"""Check modes (tjlbot/smoke.py) on the in-memory broker: preflight (read-only) and smoke (a tiny paper round trip
through the engine's own order code: entry, stop, partials, stop move, reconcile, close, fills).
Run: python3 -m pytest tests/ -q"""
import datetime as dt
import json
import os

import pytest

from fake_alpaca import FakeAlpaca, FakeMarket, add_daily_methods
from test_tjl import DAY, daily, series
from tjlbot import smoke
from tjlbot.broker import AlpacaError
from tjlbot.market import et


def make(tmp_path, now="11:00", equity=30_000.0):
    clk = {"t": et(DAY, now)}
    clock = lambda: clk["t"]   # noqa: E731
    api = FakeAlpaca(clock, equity=equity)
    api.px["SPY"] = 700.0
    hist = []
    for d in range(10, 25):
        hist += series(dt.date(2026, 11, d), "09:30", [700] * 78)
    mk = FakeMarket(api, clock, bars={"SPY": series(DAY, "09:30", [700] * 12)}, hist={"SPY": hist},
                    news=[{"headline": "S&P 500 edges higher", "symbols": ["SPY"]}])
    add_daily_methods(mk, {"SPY": daily([700.0] * 260)}, {})
    return api, mk, clk


def run(kind, api, mk, clk, tmp_path):
    fn = smoke.run_smoke if kind == "smoke" else smoke.run_preflight
    return fn(api, mk, str(tmp_path), clock=lambda: clk["t"], sleep=lambda s: None, log=lambda m: None)


def test_smoke_round_trip_ends_flat(tmp_path):
    api, mk, clk = make(tmp_path)
    res = run("smoke", api, mk, clk, tmp_path)
    assert res["ok"] and not res["refused"], res["steps"]
    assert [s["step"] for s in res["steps"]] == [
        "preconditions", "entry + stop", "partials (shrink stop, sell)", "move stop", "reconcile", "close", "fills"]
    assert all(s["result"] == "PASS" for s in res["steps"])
    assert [(o["side"], o["type"]) for o in api.submitted] == [
        ("buy", "market"), ("sell", "stop"), ("sell", "market"), ("sell", "market"), ("sell", "market")]
    assert not api.pos and not api.orders("open")                       # nothing left behind
    assert "PASS" in open(res["report"]).read()


def test_smoke_refuses_when_the_account_is_not_empty(tmp_path):
    api, mk, clk = make(tmp_path)
    api.px["MU"] = 100.0
    api.pos["MU"] = {"qty": 5, "avg": 100.0}
    res = run("smoke", api, mk, clk, tmp_path)
    assert res["refused"] and not res["ok"] and not api.submitted
    assert "MU" in res["steps"][0]["detail"]


def test_smoke_refuses_on_a_bot_trading_day(tmp_path):
    api, mk, clk = make(tmp_path)
    day_dir = os.path.join(tmp_path, "runs", "tjl-bot", DAY.isoformat())
    os.makedirs(day_dir)
    json.dump({"final": ["MU"]}, open(os.path.join(day_dir, "day.json"), "w"))
    res = run("smoke", api, mk, clk, tmp_path)
    assert res["refused"] and not api.submitted and "MU" in res["steps"][0]["detail"]


@pytest.mark.parametrize("now", ["09:45", "14:05", "16:30"])
def test_smoke_refuses_outside_its_window(tmp_path, now):
    api, mk, clk = make(tmp_path, now=now)
    res = run("smoke", api, mk, clk, tmp_path)
    assert res["refused"] and not api.submitted


def test_smoke_refuses_while_halted(tmp_path):
    api, mk, clk = make(tmp_path)
    open(os.path.join(tmp_path, "HALT"), "w").close()
    res = run("smoke", api, mk, clk, tmp_path)
    assert res["refused"] and not api.submitted and "HALT" in res["steps"][0]["detail"]


def test_smoke_failure_still_ends_flat(tmp_path):
    api, mk, clk = make(tmp_path)

    def broken_replace(oid, **fields):
        raise AlpacaError("PATCH /v2/orders -> 403: insufficient qty available for order", 403)
    api.replace = broken_replace
    res = run("smoke", api, mk, clk, tmp_path)
    assert not res["ok"] and not res["refused"]
    failed = [s for s in res["steps"] if s["result"] == "FAIL"]
    assert failed[0]["step"] == "partials (shrink stop, sell)" and "insufficient qty" in failed[0]["detail"]
    assert not api.pos and not api.orders("open")                       # cleaned up anyway
    assert "FAIL" in open(res["report"]).read()


def test_preflight_is_read_only(tmp_path):
    api, mk, clk = make(tmp_path)
    res = run("preflight", api, mk, clk, tmp_path)
    assert res["ok"], res["steps"]
    assert not api.submitted
    checks = {c["step"]: c["result"] for c in res["steps"]}
    for name in ("account", "market clock", "positions", "open orders", "latest trade", "daily bars",
                 "5m history", "today's bars", "news", "fills"):
        assert checks[name] == "PASS", name
    assert os.path.exists(res["report"])


def test_preflight_warns_on_day_trade_rule_and_fails_on_missing_data(tmp_path):
    api, mk, clk = make(tmp_path, equity=25_000.0)
    mk.daily = lambda symbols, day: {}
    res = run("preflight", api, mk, clk, tmp_path)
    checks = {c["step"]: c for c in res["steps"]}
    assert checks["account"]["result"] == "WARN" and "25,000" in checks["account"]["detail"]
    assert checks["daily bars"]["result"] == "FAIL" and not res["ok"]


def test_cli_exit_code_follows_the_result(tmp_path, monkeypatch):
    """`python -m tjlbot preflight|smoke` exits 1 on FAIL or REFUSED, so the GitHub run turns red."""
    import tjlbot.broker
    import tjlbot.market
    from tjlbot.__main__ import main
    api, mk, clk = make(tmp_path, now="09:45")       # inside market hours, outside the smoke window
    monkeypatch.setattr(tjlbot.broker, "Alpaca", lambda: api)
    monkeypatch.setattr(tjlbot.market, "Market", lambda a: mk)
    monkeypatch.setattr("tjlbot.smoke._clock", lambda clock: lambda: clk["t"])
    with pytest.raises(SystemExit) as e:
        main(["preflight", "--state", str(tmp_path)])
    assert e.value.code == 0
    with pytest.raises(SystemExit) as e:
        main(["smoke", "--state", str(tmp_path)])
    assert e.value.code == 1 and not api.submitted


def test_smoke_needs_three_shares_to_test_the_partials(tmp_path):
    api, mk, clk = make(tmp_path)
    res = smoke.run_smoke(api, mk, str(tmp_path), clock=lambda: clk["t"], sleep=lambda s: None, log=lambda m: None, qty=2)
    assert res["refused"] and not api.submitted and "3" in res["steps"][0]["detail"]


def test_smoke_passes_when_alpaca_replaces_and_cancels_asynchronously(tmp_path):
    api, mk, clk = make(tmp_path)
    api.replace_lag = api.cancel_lag = 2
    res = run("smoke", api, mk, clk, tmp_path)
    assert res["ok"], res["steps"]
    assert not api.pos and not api.orders("open")


def test_smoke_cleanup_waits_for_slow_cancels(tmp_path):
    """Seen live: the cleanup sold everything but reported an order 'still open' that was only a cancel Alpaca had
    not finished. The cleanup has to wait for cancels to settle before it judges."""
    api, mk, clk = make(tmp_path)
    api.cancel_lag = 25

    def broken_replace(oid, **fields):
        raise AlpacaError("PATCH /v2/orders -> 403: insufficient qty available for order", 403)
    api.replace = broken_replace
    res = run("smoke", api, mk, clk, tmp_path)
    cleanup = [s for s in res["steps"] if s["step"] == "cleanup"]
    assert cleanup and cleanup[0]["result"] == "PASS", res["steps"]
    assert not api.pos and not api.orders("open")


def test_order_origin_from_client_ids():
    assert smoke.order_origin("2026-12-03-PANW-A-E1") == "bot"
    assert smoke.order_origin("2026-12-03-NET-B-S2") == "bot"
    assert smoke.order_origin("2026-12-09-BRK.B-W-X952") == "backstop"
    assert smoke.order_origin("a1e6bc2e-1234") == "other"
    assert smoke.order_origin(None) == "other"
    assert smoke.order_origin("2026-12-01-smoke1015-SPY-A-E1") == "smoke"
    assert smoke.order_origin("2026-12-01-smoke101532-SPY-CLEAN") == "smoke"
    assert smoke.order_origin("2026-12-01-MU-U-X12345678") == "bot"


def test_preflight_order_history_flags_backstop_and_manual_orders(tmp_path):
    api, mk, clk = make(tmp_path)
    res = run("preflight", api, mk, clk, tmp_path)
    row = next(s for s in res["steps"] if s["step"] == "order history")
    assert row["result"] == "PASS" and "Worker backstop 0" in row["detail"]
    api.px["MU"] = 100.0
    api.submit({"symbol": "MU", "qty": "1", "side": "buy", "type": "market", "time_in_force": "day",
                "client_order_id": "2026-12-01-MU-A-E1"})
    api.submit({"symbol": "MU", "qty": "1", "side": "sell", "type": "market", "time_in_force": "day",
                "client_order_id": f"{DAY.isoformat()}-MU-W-X952"})
    res = run("preflight", api, mk, clk, tmp_path)
    row = next(s for s in res["steps"] if s["step"] == "order history")
    assert row["result"] == "WARN" and "bot 1" in row["detail"] and "Worker backstop 1" in row["detail"]
    assert "MU-W-X952" in row["detail"]


def test_preflight_order_history_counts_a_smoke_run_and_its_replacements_as_smoke(tmp_path):
    api, mk, clk = make(tmp_path)
    assert run("smoke", api, mk, clk, tmp_path)["ok"]
    row = next(s for s in run("preflight", api, mk, clk, tmp_path)["steps"] if s["step"] == "order history")
    assert row["result"] == "PASS" and "other (manual or unknown) 0" in row["detail"], row

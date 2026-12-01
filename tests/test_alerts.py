"""Telegram push alerts (tjlbot/alerts.py) and the engine's use of them. Run: python3 -m pytest tests/ -q"""
import os

from fake_alpaca import FakeAlpaca
from test_tjl import DAY
from test_tjlbot import at, make
from tjlbot import alerts


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def tg(sent, **kw):
    return alerts.Telegram(token="123:SECRET", chat_id="42", send=sent.append, **kw)


def test_disabled_without_token_or_chat(monkeypatch):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    sent = []
    t = alerts.Telegram(send=sent.append)
    assert not t.enabled and t("hello") is False and not sent


def test_same_text_is_sent_once_per_10_minutes():
    sent, clk = [], Clock()
    t = tg(sent, clock=clk)
    assert t("stop missing MU") and not t("stop missing MU")
    clk.t += 601
    assert t("stop missing MU") and len(sent) == 2


def test_a_failed_send_never_raises_or_logs_the_token():
    logged = []

    def boom(text):
        raise OSError("POST https://api.telegram.org/bot123:SECRET/sendMessage failed")
    t = alerts.Telegram(token="123:SECRET", chat_id="42", send=boom, log=logged.append)
    assert t("hello") is False
    assert logged and "SECRET" not in logged[0]


def test_messages_for_trading_events():
    m = alerts.message
    assert "MU" in m("plan", {"final": ["MU", "NVDA"], "spy": "Trend down"}) and "NVDA" in m(
        "plan", {"final": ["MU", "NVDA"], "spy": "Trend down"})
    assert "no names" in m("plan", {"final": [], "spy": "Sideways"}).lower()
    e = m("entry", {"trade": f"{DAY}-MU-A", "grade": "Normal", "qty": 40, "fill": 105.2, "stop": 102.1, "risk": 124.0,
                    "outside_spy_rule": True})
    assert e.startswith("🟢 BUY MU") and "40 @ 105.2" in e and "outside SPY rule" in e
    assert "PARTIAL MU" in m("partial", {"trade": f"{DAY}-MU-A", "target": 1, "qty": 13, "fill": "108.4"})
    assert "102.1 → 105.2" in m("move stop", {"trade": f"{DAY}-MU-B", "frm": 102.1, "to": 105.2, "why": "breakeven"})
    assert "STOPPED OUT MU" in m("closed", {"trade": f"{DAY}-MU-A", "reason": "Stop", "by": "broker"})
    assert m("closed", {"trade": f"{DAY}-MU-A", "reason": "Time 3:51", "by": "bot"}) is None    # 'close' said it
    assert "CLOSE MU" in m("close", {"trade": f"{DAY}-MU-A", "reason": "Time 3:51", "why": "flat by 15:51"})
    assert m("order error", {"trade": f"{DAY}-MU-A", "error": "403 insufficient qty"}).startswith("⚠️")
    assert "NVDA" in m("setup not taken", {"ticker": "NVDA", "why": "A: PM RVOL > 1.5"})
    assert m("trigger skipped", {"ticker": "MU", "why": "no RTH bars"}) is None                # routine noise


def test_engine_pushes_entries_stop_outs_and_the_day_summary(tmp_path):
    sent = []
    bot, api, mk, clk = make(tmp_path)
    bot.notify = tg(sent)
    bot.tick(clk["t"])
    assert any(s.startswith("🟢 BUY MU") for s in sent)
    api.move("MU", 100.0, low=100.0)                          # the stop fills at the broker
    bot.tick(at(clk, "10:40"))
    assert any("STOPPED OUT MU" in s for s in sent)
    at(clk, "16:12")
    bot.eod()
    assert any(s.startswith("📊") and "MU" in s for s in sent)


def test_cli_check_modes_push_their_result(tmp_path, monkeypatch):
    import pytest
    import tjlbot.broker
    import tjlbot.market
    from test_smoke import make as smoke_make
    from tjlbot.__main__ import main
    sent = []
    api, mk, clk = smoke_make(tmp_path)
    monkeypatch.setattr(tjlbot.broker, "Alpaca", lambda: api)
    monkeypatch.setattr(tjlbot.market, "Market", lambda a: mk)
    monkeypatch.setattr("tjlbot.smoke._clock", lambda clock: lambda: clk["t"])
    real = alerts.Telegram
    monkeypatch.setattr(alerts, "Telegram", lambda: real(token="123:SECRET", chat_id="42", send=sent.append))
    with pytest.raises(SystemExit):
        main(["preflight", "--state", str(tmp_path)])
    assert sent and "preflight" in sent[-1] and "PASS" in sent[-1]


def test_tests_never_see_real_credentials():
    """The workflow runs the tests with its secrets in the environment. A test that built alerts.Telegram() or
    broker.Alpaca() from it sent fake messages to the user's phone (2026-12-01). tests/conftest.py removes them."""
    for name in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "ALPACA_KEY_ID", "ALPACA_SECRET_KEY", "ALPACA_TRADE_URL",
                 "TJL_LIVE"):
        assert name not in os.environ, name
    assert not alerts.Telegram().enabled

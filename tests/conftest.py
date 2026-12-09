"""Shared test setup. The workflow runs the tests with its secrets in the environment (Alpaca paper keys, Telegram).
No test may reach a real service: on 2026-12-01 a CLI test built alerts.Telegram() from them and sent fake
"preflight"/"smoke" results to the user's phone. Every test runs with these variables removed."""
import pytest

REAL_CREDENTIALS = ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "ALPACA_KEY_ID", "ALPACA_SECRET_KEY", "ALPACA_TRADE_URL",
                    "TJL_LIVE")


@pytest.fixture(autouse=True)
def _no_real_credentials(monkeypatch):
    for name in REAL_CREDENTIALS:
        monkeypatch.delenv(name, raising=False)


@pytest.fixture(autouse=True)
def _market_entries_by_default(monkeypatch):
    """The workflow runs the tests with its TJL_ENTRY variable set; tests expect the default (market) unless they
    switch to limit entries themselves."""
    from tjlbot import settings
    monkeypatch.setattr(settings, "ENTRY_TYPE", "market")

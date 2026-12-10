# Trading

**Trend Join Long paper bot.** It scans large-cap stocks each morning, flags breakouts by fixed rules and trades them
on an Alpaca paper account, unattended. Start with `CLAUDE.md`, then `docs/tjl-bot.md` (how it runs) and
`docs/audit-2026-12-03.md` (latest audit: status and open items).

Older research (ES-futures backtests, the Journal Triggers TradingView/thinkorswim indicators) was removed from `main`
on 2026-12-10; it is still in the git history. `liquid/rsi2_signal.py` is a leftover RSI(2) signal for manual trading.

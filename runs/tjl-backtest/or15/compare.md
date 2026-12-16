# 15-minute opening range trigger vs the bot's rules (replay, 2024-02-01 to 2026-12-08)

One comparison, asked for on 2026-12-15. Same names, sizing, exits and costs; only the trigger differs.
- **Bot's rules (pmh):** break of max(premarket high, earlier high of day); A from 10:00, B from 10:05.
- **or15:** the 9:30-9:45 ET high replaces the premarket high (trigger and A's stop); A may enter from 9:45; B unchanged.

| | Bot's rules | 15-min OR |
|---|---:|---:|
| Trades | 167 | 239 |
| Win rate | 49.7% | 46.0% |
| Expectancy | 0.00R | -0.07R |
| Net P&L | +$101 | -$2,699 |
| Profit factor | 1.01 | 0.83 |
| Max drawdown | $2,333 | $5,044 |
| 2024 / 2025 / 2026 | +$511 / -$1,167 / +$758 | +$456 / -$2,475 / -$680 |

Where the difference comes from: the 167 name-days both versions traded made +$6,780 with the OR trigger (cheaper,
earlier entries), but the 72 extra name-days (the OR broke, the premarket high never did) lost $9,479 (10% winners).
That split uses hindsight (whether the premarket high broke later in the day), so only the totals are a fair
comparison. Entries before 10:00 (128 OR trades) were -7.9R.

The baseline here is today's rules (fallback lanes cut 2026-12-10), so it replaces the 2026-12-09 report's 228 trades.

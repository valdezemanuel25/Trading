# VIX skip-day rule vs the bot's rules (replay, 2024-02-01 to 2026-12-08)

One comparison, asked for on 2026-12-16. Rule: no trades on a day when the VIX closed above 25 the day before. Threshold chosen up front; no other values were tried. Everything else is the bot's rules.

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Bot's rules | 167 | 50% | $+86 / $-84 | +0.000R | 1.01 | $+101 | $2,333 |
| Skip if VIX > 25 | 159 | 50% | $+85 / $-86 | +0.002R | 1.01 | $+43 | $2,217 |

Base trades on days the rule skips: 8, net $+54 (-0.2R). Trades on other days can differ a little too, because the A/B alternation carries across days.

Verdict: no help. The rule removes only 8 trades in almost 3 years (VIX closed above 25 on few days), they made
money on net, and the result is $58 worse with a slightly smaller drawdown. The bot stays as it is.

The 20-25 band below looks weak (23 trades, -$992), but picking a threshold after seeing this table would be a
parameter search on hindsight, and 23 trades is too few to tell a real effect from chance.

## Bot's rules, by the prior day's VIX close

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| VIX under 15 | 38 | 53% | $+124 / $-120 | +0.049R | 1.14 | $+310 | $1,095 |
| VIX 15-20 | 98 | 52% | $+77 / $-68 | +0.038R | 1.23 | $+730 | $930 |
| VIX 20-25 | 23 | 39% | $+42 / $-98 | -0.234R | 0.28 | $-992 | $1,027 |
| VIX 25-30 | 4 | 50% | $+151 / $-55 | +0.227R | 2.73 | $+191 | $69 |
| VIX 30+ | 4 | 25% | $+62 / $-66 | -0.277R | 0.31 | $-138 | $192 |

## By year

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| 2024 bot's rules | 54 | 56% | $+112 / $-118 | +0.060R | 1.18 | $+511 | $788 |
| 2024 skip rule | 54 | 56% | $+112 / $-118 | +0.060R | 1.18 | $+511 | $788 |
| 2025 bot's rules | 52 | 42% | $+62 / $-85 | -0.134R | 0.54 | $-1,167 | $1,514 |
| 2025 skip rule | 49 | 43% | $+64 / $-86 | -0.121R | 0.56 | $-1,063 | $1,430 |
| 2026 bot's rules | 61 | 51% | $+78 / $-55 | +0.062R | 1.46 | $+758 | $597 |
| 2026 skip rule | 56 | 52% | $+73 / $-57 | +0.054R | 1.39 | $+595 | $587 |

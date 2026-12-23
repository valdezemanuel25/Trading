# Old highs above the buy line, 2024-02-01 to 2026-12-08

One fixed check (2026-12-22, user's question): do sellers sit at old highs above the bot's buy line, and does a stock
that comes back to the line and turns away keep falling? No orders, no rule change, no other settings tried.

| | all | old high just above | none just above |
|---|---|---|---|
| Broke the buy line | 41% of 2183 | 45% of 481 | 40% of 1702 |
| Break then ended below the line | 50% of 897 | 45% of 217 | 52% of 680 |
| Line to 15:50 after a break | -0.01% (n 897, +/- 0.25%) | +0.41% (n 217, +/- 0.49%) | -0.15% (n 680, +/- 0.30%) |
| Never broke: day's high was before 10:00 | 87% of 1286 | 87% of 264 | 87% of 1022 |
| Never broke: day's high to 15:50 | -4.56% (n 1286, +/- 0.20%) | -4.53% (n 264, +/- 0.42%) | -4.57% (n 1022, +/- 0.22%) |
| Turned away: move from there to 15:50 | -0.19% (n 360, +/- 0.39%) | -0.01% (n 90, +/- 0.79%) | -0.25% (n 270, +/- 0.45%) |
| Turned away: broke the line later anyway | 53% of 360 | 57% of 90 | 51% of 270 |

+/- is two standard errors: a move smaller than that is not distinguishable from zero.

# Wait for the old high, vs the bot's rules (replay, 2024-02-01 to 2026-12-08)

One comparison, no other settings tried. When an old daily high sits up to 1.5% above the buy line, the buy waits until price breaks that old high too. Everything else is the bot's rules.

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Bot's rules | 217 | 47% | $+99 / $-90 | -0.020R | 0.97 | $-262 | $2,923 |
| Wait for the old high | 207 | 46% | $+94 / $-87 | -0.036R | 0.92 | $-802 | $2,732 |

## The bot's own trades, by what was above the buy line

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Old high just above (a skip rule drops these) | 52 | 63% | $+108 / $-82 | +0.174R | 2.30 | $+2,022 | $429 |
| None just above | 165 | 42% | $+95 / $-92 | -0.081R | 0.74 | $-2,284 | $3,162 |

## What waiting changed

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Dropped | 10 | 10% | $+23 / $-76 | -0.372R | 0.03 | $-660 | $660 |
| Added | 0 | | | | | | |
| Other entry, bot's rules | 42 | 76% | $+111 / $-87 | +0.304R | 4.08 | $+2,682 | $318 |
| Other entry, waiting | 42 | 62% | $+91 / $-60 | +0.131R | 2.46 | $+1,404 | $294 |

## By year

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| 2024 bot's rules | 72 | 56% | $+127 / $-113 | +0.103R | 1.41 | $+1,467 | $670 |
| 2024 waiting | 69 | 57% | $+119 / $-121 | +0.075R | 1.28 | $+1,018 | $658 |
| 2025 bot's rules | 75 | 40% | $+80 / $-101 | -0.167R | 0.53 | $-2,148 | $2,615 |
| 2025 waiting | 71 | 35% | $+82 / $-89 | -0.166R | 0.50 | $-2,030 | $2,402 |
| 2026 bot's rules | 70 | 46% | $+81 / $-58 | +0.011R | 1.19 | $+418 | $529 |
| 2026 waiting | 67 | 46% | $+70 / $-55 | -0.014R | 1.11 | $+210 | $514 |

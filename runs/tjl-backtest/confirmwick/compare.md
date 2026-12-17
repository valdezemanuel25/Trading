# Confirm-or-reverse, short stop at the next candle's high, vs the bot's rules (replay, 2024-02-01 to 2026-12-08)

One comparison, asked for on 2026-12-16. Every break of the bot's level (the higher of the premarket high and the earlier high of day) on the morning scan's final names, 10:00 to 15:30 ET, with no volume condition. When the next 5-minute candle closes above the breakout candle's close: long; below it: short. Entry at that close. Long stop: the bot's A stop; short stop: the breakout candle's high. Exits: 1/3 at +1R, 1/3 at +2R, last third on a 5-minute close through the 21 EMA, flat at 15:50. Same sizing, daily budget and 2-trade cap as the bot. No other settings were tried.

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Bot's rules | 167 | 50% | $+86 / $-84 | +0.000R | 1.01 | $+101 | $2,333 |
| Confirm-or-reverse, all | 269 | 35% | $+109 / $-113 | -0.344R | 0.51 | $-9,764 | $9,843 |
|   longs | 136 | 42% | $+67 / $-77 | -0.079R | 0.63 | $-2,234 | $2,666 |
|   shorts | 133 | 27% | $+175 / $-142 | -0.616R | 0.45 | $-7,530 | $7,530 |

Variant run 2026-12-17 at the user's request: the same rule, but the short's stop is the high (wick) of the candle
after the breakout candle, not the breakout candle's high. Longs are unchanged (identical to runs/tjl-backtest/confirm/).

Verdict: the shorts get worse, -$7,530 against -$5,589 with the breakout-high stop. Of the 133 shorts, 83 got a
tighter stop (the next candle's high was below the breakout high): those went from -$4,251 to -$5,190. The 47 that got
a wider stop went from -$1,133 to -$2,135: a wider stop meant fewer shares, but when it was hit the loss was still a
full 1R. On PANW 2026-12-16 this stop would have held and won, but across the sample it did not help.

## By the bot's volume conditions at the breakout candle

Pass = version A's premarket RVOL or version B's intraday RVOL would have passed.

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Volume pass, all | 167 | 35% | $+113 / $-115 | -0.307R | 0.54 | $-5,717 | $5,840 |
| Volume fail, all | 102 | 33% | $+102 / $-111 | -0.406R | 0.46 | $-4,047 | $4,047 |
| Volume pass, longs | 94 | 44% | $+68 / $-76 | -0.061R | 0.70 | $-1,213 | $2,017 |
| Volume pass, shorts | 73 | 25% | $+215 / $-152 | -0.623R | 0.46 | $-4,504 | $4,504 |
| Volume fail, longs | 42 | 38% | $+66 / $-80 | -0.119R | 0.51 | $-1,021 | $1,021 |
| Volume fail, shorts | 60 | 30% | $+134 / $-130 | -0.607R | 0.44 | $-3,026 | $3,187 |

## By year

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| 2024 bot's rules | 54 | 56% | $+112 / $-118 | +0.060R | 1.18 | $+511 | $788 |
| 2024 confirm longs | 35 | 43% | $+95 / $-94 | -0.045R | 0.76 | $-459 | $870 |
| 2024 confirm shorts | 36 | 19% | $+214 / $-151 | -0.735R | 0.34 | $-2,870 | $3,597 |
| 2025 bot's rules | 52 | 42% | $+62 / $-85 | -0.134R | 0.54 | $-1,167 | $1,514 |
| 2025 confirm longs | 47 | 34% | $+75 / $-84 | -0.131R | 0.46 | $-1,404 | $1,585 |
| 2025 confirm shorts | 39 | 26% | $+160 / $-148 | -0.740R | 0.37 | $-2,684 | $2,980 |
| 2026 bot's rules | 61 | 51% | $+78 / $-55 | +0.062R | 1.46 | $+758 | $597 |
| 2026 confirm longs | 54 | 48% | $+47 / $-57 | -0.055R | 0.77 | $-372 | $441 |
| 2026 confirm shorts | 58 | 33% | $+168 / $-132 | -0.459R | 0.62 | $-1,976 | $2,065 |

## Exits

| Side | Exit | Trades | Net $ |
|---|---|---|---|
| long | Carry (marked 15:50) | 34 | $+2,799 |
| long | Stop | 11 | $-2,087 |
| long | Time 3:51 | 91 | $-2,947 |
| short | Carry (marked 15:50) | 4 | $+524 |
| short | Partial +1.0R | 7 | $+731 |
| short | Partial +2.0R | 7 | $+1,287 |
| short | Stop | 96 | $-13,812 |
| short | Trail | 19 | $+3,740 |

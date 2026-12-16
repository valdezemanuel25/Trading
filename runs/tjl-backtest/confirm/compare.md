# Confirm-or-reverse rule vs the bot's rules (replay, 2024-02-01 to 2026-12-08)

One comparison, asked for on 2026-12-16. Every break of the bot's level (the higher of the premarket high and the earlier high of day) on the morning scan's final names, 10:00 to 15:30 ET, with no volume condition. When the next 5-minute candle closes above the breakout candle's close: long; below it: short. Entry at that close. Long stop: the bot's A stop; short stop: the breakout candle's high. Exits: 1/3 at +1R, 1/3 at +2R, last third on a 5-minute close through the 21 EMA, flat at 15:50. Same sizing, daily budget and 2-trade cap as the bot. No other settings were tried.

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Bot's rules | 167 | 50% | $+86 / $-84 | +0.000R | 1.01 | $+101 | $2,333 |
| Confirm-or-reverse, all | 269 | 36% | $+113 / $-111 | -0.284R | 0.59 | $-7,823 | $7,902 |
|   longs | 136 | 42% | $+67 / $-77 | -0.079R | 0.63 | $-2,234 | $2,666 |
|   shorts | 133 | 31% | $+177 / $-140 | -0.493R | 0.57 | $-5,589 | $5,589 |

Verdict: worse on both sides. Combined it loses $7,823 against the bot's +$101, with a $7,902 drawdown. Longs lose
$2,234: waiting one candle buys higher than the bot's entry at the level, with the same wide stop, and most longs end
at the 15:50 time exit without reaching +1R. Shorts lose $5,589: 89 of 133 were stopped at the breakout candle's
high, so a failed confirmation candle did not mean the breakout had failed. Volume made no difference: trades that
would have passed the bot's volume test lost about as much per trade as the ones that would have failed. Every year
loses on both sides. The bot stays as it is.

Sizing for shorts: the bot's formula (risk / per-share risk, $25k notional cap) works the same way for a short and
is what this replay used. The live bot cannot short today: it is long only by rule, places only sell stops, and its
reconcile, carry and 15:52 backstop code assume long positions. Shorting on Alpaca paper also needs an easy-to-borrow
stock.

## By the bot's volume conditions at the breakout candle

Pass = version A's premarket RVOL or version B's intraday RVOL would have passed.

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Volume pass, all | 167 | 38% | $+116 / $-110 | -0.245R | 0.65 | $-3,943 | $4,128 |
| Volume fail, all | 102 | 33% | $+109 / $-112 | -0.347R | 0.49 | $-3,881 | $3,881 |
| Volume pass, longs | 94 | 44% | $+68 / $-76 | -0.061R | 0.70 | $-1,213 | $2,017 |
| Volume pass, shorts | 73 | 32% | $+200 / $-147 | -0.482R | 0.63 | $-2,729 | $2,729 |
| Volume fail, longs | 42 | 38% | $+66 / $-80 | -0.119R | 0.51 | $-1,021 | $1,021 |
| Volume fail, shorts | 60 | 30% | $+148 / $-131 | -0.506R | 0.48 | $-2,860 | $3,017 |

## By year

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| 2024 bot's rules | 54 | 56% | $+112 / $-118 | +0.060R | 1.18 | $+511 | $788 |
| 2024 confirm longs | 35 | 43% | $+95 / $-94 | -0.045R | 0.76 | $-459 | $870 |
| 2024 confirm shorts | 36 | 31% | $+220 / $-152 | -0.612R | 0.64 | $-1,370 | $2,028 |
| 2025 bot's rules | 52 | 42% | $+62 / $-85 | -0.134R | 0.54 | $-1,167 | $1,514 |
| 2025 confirm longs | 47 | 34% | $+75 / $-84 | -0.131R | 0.46 | $-1,404 | $1,585 |
| 2025 confirm shorts | 39 | 23% | $+161 / $-141 | -0.702R | 0.34 | $-2,788 | $3,037 |
| 2026 bot's rules | 61 | 51% | $+78 / $-55 | +0.062R | 1.46 | $+758 | $597 |
| 2026 confirm longs | 54 | 48% | $+47 / $-57 | -0.055R | 0.77 | $-372 | $441 |
| 2026 confirm shorts | 58 | 36% | $+162 / $-130 | -0.278R | 0.70 | $-1,431 | $1,799 |

## Exits

| Side | Exit | Trades | Net $ |
|---|---|---|---|
| long | Carry (marked 15:50) | 34 | $+2,799 |
| long | Stop | 11 | $-2,087 |
| long | Time 3:51 | 91 | $-2,947 |
| short | Carry (marked 15:50) | 8 | $+1,313 |
| short | Partial +1.0R | 9 | $+1,025 |
| short | Partial +2.0R | 7 | $+1,283 |
| short | Stop | 89 | $-12,834 |
| short | Time 3:51 | 1 | $+4 |
| short | Trail | 19 | $+3,620 |

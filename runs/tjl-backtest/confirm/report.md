# Trend Join Long: replay of the bot's current rules, 2024-02-01 to 2026-12-08

**269 trades on 215 of 716 trading days.** Win rate 36%. Average win $+113 (+0.75R), average loss $-111 (-0.88R). Expectancy -0.284R a trade (median -0.27R), profit factor 0.59. Net $-7,823 (-76.3R). Max drawdown $7,902 (2024-02-06 to 2026-12-03); longest losing streak 10 trades.

The bot's -$3,000 pause would have stopped new trades on 2025-02-26 (the replay keeps going so the whole period is measured).

## Slices

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Year: 2024 | 71 | 37% | $+148 / $-126 | -0.333R | 0.68 | $-1,829 | $2,309 |
| Year: 2025 | 86 | 29% | $+106 / $-112 | -0.390R | 0.39 | $-4,192 | $4,519 |
| Year: 2026 | 112 | 42% | $+98 / $-99 | -0.171R | 0.72 | $-1,803 | $2,120 |
| Version: A | 269 | 36% | $+113 / $-111 | -0.284R | 0.59 | $-7,823 | $7,902 |
| SPY: full risk | 126 | 38% | $+149 / $-148 | -0.251R | 0.62 | $-4,346 | $4,715 |
| SPY: half risk (outside SPY rule) | 143 | 35% | $+79 / $-80 | -0.312R | 0.53 | $-3,477 | $3,544 |
| Entry window: 10-11 | 171 | 40% | $+117 / $-119 | -0.248R | 0.65 | $-4,303 | $4,779 |
| Entry window: 11-14 | 74 | 30% | $+118 / $-108 | -0.347R | 0.46 | $-3,022 | $3,450 |
| Entry window: 14-15:30 | 24 | 33% | $+72 / $-67 | -0.344R | 0.54 | $-498 | $714 |

Exits: Stop 100, Time 3:51 92, Carry (marked 15:50) 42, Trail 19, Partial +1.0R 9, Partial +2.0R 7.
Days with at least one final name: 384 of 716; days with a trade: 215.

## Bot paper trades vs replay on the same days

| Date | Bot (paper) | Replay | Replay final list |
|---|---|---|---|
| 2026-12-03 | PANW A $-28.85 (-0.24R, Time 3:51), NET B $-23.10 (-0.19R, Time 3:51) | PANW A $-38.29 (-0.36R, Time 3:51), NET A $-102.33 (-1.57R, Stop) | PANW, NET |
| 2026-12-04 | - | - | - |
| 2026-12-07 | - | - | - |
| 2026-12-08 | - | - | - |
| 2026-12-15 | NET A $+43.15 (+0.37R, Time 3:51) | - | - |

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Bot paper | 3 | 33% | $+43 / $-26 | -0.022R | 0.83 | $-9 | $52 |
| Replay, same days | 2 | 0% | $+0 / $-70 | -0.964R | 0.00 | $-141 | $141 |

## How this was run

Bars: Alpaca consolidated (SIP) 5-minute and daily bars, split-adjusted, pulled with the paper keys (free plan). Intraday data for 75 of 75 universe names (the rest listed later or had no bars).
Rules: the bot's own code (tjl.after_close, tjl.morning, tjl.trigger.intraday_rvol, tjl.shadow.simulate) at today's settings, the $500 daily budget, max 2 trades a day and the alternation of A and B. Entry at the break level (or the bar's open above it), 0.15% round-trip cost for slippage.
Not replayed: catalysts (so no catalyst trap and no A+ trades: everything is Normal risk), overnight carries (marked at the 15:50 open), the -$3,000 pause. Market caps are today's.
Biases to keep in mind: the 75 names were picked in November 2026, many because they had run hard (survivorship and hindsight), so earlier years look at stocks already known to have become leaders. Exits on 5-minute bars check the stop before targets inside a bar (conservative).

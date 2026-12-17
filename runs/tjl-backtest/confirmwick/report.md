# Trend Join Long: replay of the bot's current rules, 2024-02-01 to 2026-12-08

**269 trades on 215 of 716 trading days.** Win rate 35%. Average win $+109 (+0.71R), average loss $-113 (-0.90R). Expectancy -0.344R a trade (median -0.36R), profit factor 0.51. Net $-9,764 (-92.6R). Max drawdown $9,843 (2024-02-06 to 2026-12-03); longest losing streak 10 trades.

The bot's -$3,000 pause would have stopped new trades on 2024-11-08 (the replay keeps going so the whole period is measured).

## Slices

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Year: 2024 | 71 | 31% | $+133 / $-128 | -0.395R | 0.47 | $-3,329 | $3,878 |
| Year: 2025 | 86 | 30% | $+107 / $-115 | -0.407R | 0.41 | $-4,088 | $4,307 |
| Year: 2026 | 112 | 40% | $+98 / $-101 | -0.264R | 0.65 | $-2,348 | $2,478 |
| Version: A | 269 | 35% | $+109 / $-113 | -0.344R | 0.51 | $-9,764 | $9,843 |
| SPY: full risk | 126 | 34% | $+144 / $-148 | -0.294R | 0.50 | $-6,084 | $6,482 |
| SPY: half risk (outside SPY rule) | 143 | 35% | $+79 / $-82 | -0.389R | 0.52 | $-3,680 | $3,747 |
| Entry window: 10-11 | 171 | 39% | $+115 / $-122 | -0.262R | 0.61 | $-4,936 | $5,364 |
| Entry window: 11-14 | 74 | 26% | $+105 / $-111 | -0.483R | 0.33 | $-4,131 | $4,266 |
| Entry window: 14-15:30 | 24 | 29% | $+57 / $-64 | -0.502R | 0.36 | $-697 | $819 |

Exits: Stop 107, Time 3:51 91, Carry (marked 15:50) 38, Trail 19, Partial +2.0R 7, Partial +1.0R 7.
Days with at least one final name: 384 of 716; days with a trade: 215.

## Bot paper trades vs replay on the same days

| Date | Bot (paper) | Replay | Replay final list |
|---|---|---|---|
| 2026-12-03 | PANW A $-28.85 (-0.24R, Time 3:51), NET B $-23.10 (-0.19R, Time 3:51) | PANW A $-38.29 (-0.36R, Time 3:51), NET A $-107.21 (-1.53R, Stop) | PANW, NET |
| 2026-12-04 | - | - | - |
| 2026-12-07 | - | - | - |
| 2026-12-08 | - | - | - |
| 2026-12-15 | NET A $+43.15 (+0.37R, Time 3:51) | - | - |

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Bot paper | 3 | 33% | $+43 / $-26 | -0.022R | 0.83 | $-9 | $52 |
| Replay, same days | 2 | 0% | $+0 / $-73 | -0.944R | 0.00 | $-146 | $146 |

## How this was run

Bars: Alpaca consolidated (SIP) 5-minute and daily bars, split-adjusted, pulled with the paper keys (free plan). Intraday data for 75 of 75 universe names (the rest listed later or had no bars).
Rules: the bot's own code (tjl.after_close, tjl.morning, tjl.trigger.intraday_rvol, tjl.shadow.simulate) at today's settings, the $500 daily budget, max 2 trades a day and the alternation of A and B. Entry at the break level (or the bar's open above it), 0.15% round-trip cost for slippage.
Not replayed: catalysts (so no catalyst trap and no A+ trades: everything is Normal risk), overnight carries (marked at the 15:50 open), the -$3,000 pause. Market caps are today's.
Biases to keep in mind: the 75 names were picked in November 2026, many because they had run hard (survivorship and hindsight), so earlier years look at stocks already known to have become leaders. Exits on 5-minute bars check the stop before targets inside a bar (conservative).

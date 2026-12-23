# Trend Join Long: replay of the bot's current rules, 2024-02-01 to 2026-12-08

**320 trades on 255 of 716 trading days.** Win rate 47%. Average win $+91 (+0.49R), average loss $-93 (-0.50R). Expectancy -0.041R a trade (median -0.05R), profit factor 0.86. Net $-2,146 (-13.0R). Max drawdown $4,247 (2024-11-27 to 2026-03-23); longest losing streak 9 trades.


## Slices

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Year: 2024 | 88 | 52% | $+127 / $-113 | +0.060R | 1.23 | $+1,105 | $765 |
| Year: 2025 | 115 | 43% | $+71 / $-97 | -0.133R | 0.54 | $-2,933 | $3,268 |
| Year: 2026 | 117 | 47% | $+78 / $-74 | -0.025R | 0.93 | $-318 | $913 |
| Version: A | 265 | 46% | $+94 / $-94 | -0.044R | 0.84 | $-2,116 | $4,388 |
| Version: B | 55 | 53% | $+77 / $-87 | -0.023R | 0.99 | $-30 | $937 |
| SPY: full risk | 156 | 46% | $+132 / $-123 | -0.027R | 0.90 | $-1,040 | $3,365 |
| SPY: half risk (outside SPY rule) | 164 | 48% | $+53 / $-63 | -0.053R | 0.79 | $-1,106 | $1,751 |
| Entry window: 10-11 | 217 | 48% | $+101 / $-104 | -0.034R | 0.90 | $-1,196 | $3,561 |
| Entry window: 11-14 | 84 | 48% | $+69 / $-77 | -0.047R | 0.81 | $-646 | $1,308 |
| Entry window: 14-15:30 | 19 | 32% | $+61 / $-52 | -0.087R | 0.55 | $-305 | $454 |

Exits: Time 3:51 173, Carry (marked 15:50) 104, Stop 41, Trail 2.
Days with at least one final name: 480 of 716; days with a trade: 255.
The other version on the same entries (simulated): average -0.028R vs -0.041R for the version taken (320 trades).

## Bot paper trades vs replay on the same days

| Date | Bot (paper) | Replay | Replay final list |
|---|---|---|---|
| 2026-12-03 | PANW A $-28.85 (-0.24R, Time 3:51), NET B $-23.10 (-0.19R, Time 3:51) | PANW B $-26.19 (-0.23R, Time 3:51), NET A $-37.02 (-0.31R, Time 3:51) | PANW, NET |
| 2026-12-04 | - | S B $+4.63 (+0.04R, Carry (marked 15:50)) | S |
| 2026-12-07 | - | - | SHOP, RBLX |
| 2026-12-08 | - | - | - |
| 2026-12-15 | NET A $+43.15 (+0.37R, Time 3:51) | - | - |
| 2026-12-21 | U B $-15.39 (-0.12R, Time 3:51) | - | - |

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Bot paper | 4 | 25% | $+43 / $-22 | -0.047R | 0.64 | $-24 | $52 |
| Replay, same days | 3 | 33% | $+5 / $-32 | -0.169R | 0.07 | $-59 | $63 |

## How this was run

Bars: Alpaca consolidated (SIP) 5-minute and daily bars, split-adjusted, pulled with the paper keys (free plan). Intraday data for 311 of 311 universe names (the rest listed later or had no bars).
Rules: the bot's own code (tjl.after_close, tjl.morning, tjl.trigger.intraday_rvol, tjl.shadow.simulate) at today's settings, the $500 daily budget, max 2 trades a day and the alternation of A and B. Entry at the break level (or the bar's open above it), 0.15% round-trip cost for slippage.
Not replayed: catalysts (so no catalyst trap and no A+ trades: everything is Normal risk), overnight carries (marked at the 15:50 open), the -$3,000 pause. Market caps are today's.
Biases to keep in mind: the original 75 names were picked in November 2026, many because they had run hard, and the names added on 2026-12-18 are today's top 300 by dollar volume (survivorship and hindsight), so earlier years look at stocks already known to have become leaders. Exits on 5-minute bars check the stop before targets inside a bar (conservative).

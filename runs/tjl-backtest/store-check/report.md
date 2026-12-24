# Trend Join Long: replay of the bot's current rules, 2024-02-01 to 2026-12-19

**218 trades on 189 of 724 trading days.** Win rate 47%. Average win $+99 (+0.49R), average loss $-90 (-0.46R). Expectancy -0.021R a trade (median -0.05R), profit factor 0.97. Net $-292 (-4.5R). Max drawdown $2,923 (2025-02-07 to 2026-03-23); longest losing streak 9 trades.


## Slices

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Year: 2024 | 72 | 56% | $+127 / $-113 | +0.103R | 1.41 | $+1,467 | $670 |
| Year: 2025 | 75 | 40% | $+80 / $-101 | -0.167R | 0.53 | $-2,148 | $2,615 |
| Year: 2026 | 71 | 45% | $+81 / $-57 | +0.008R | 1.17 | $+388 | $529 |
| Version: A | 162 | 45% | $+108 / $-91 | -0.019R | 0.97 | $-251 | $3,164 |
| Version: B | 56 | 52% | $+77 / $-84 | -0.025R | 0.98 | $-41 | $937 |
| SPY: full risk | 125 | 48% | $+134 / $-115 | +0.018R | 1.07 | $+560 | $2,080 |
| SPY: half risk (outside SPY rule) | 93 | 45% | $+49 / $-57 | -0.073R | 0.71 | $-852 | $1,328 |
| Entry window: 10-11 | 149 | 48% | $+107 / $-97 | -0.013R | 1.00 | $+31 | $2,573 |
| Entry window: 11-14 | 57 | 47% | $+81 / $-80 | -0.033R | 0.91 | $-217 | $795 |
| Entry window: 14-15:30 | 12 | 33% | $+79 / $-53 | -0.057R | 0.75 | $-106 | $266 |

Exits: Time 3:51 129, Carry (marked 15:50) 64, Stop 23, Trail 2.
Days with at least one final name: 484 of 724; days with a trade: 189.
The other version on the same entries (simulated): average -0.007R vs -0.021R for the version taken (218 trades).

## Bot paper trades vs replay on the same days

| Date | Bot (paper) | Replay | Replay final list |
|---|---|---|---|
| 2026-12-03 | PANW A $-28.85 (-0.24R, Time 3:51), NET B $-23.10 (-0.19R, Time 3:51) | PANW B $-26.19 (-0.23R, Time 3:51), NET A $-37.02 (-0.31R, Time 3:51) | PANW, NET |
| 2026-12-04 | - | S B $+4.63 (+0.04R, Carry (marked 15:50)) | S |
| 2026-12-07 | - | - | SHOP, RBLX |
| 2026-12-08 | - | - | - |
| 2026-12-09 | - | - | - |
| 2026-12-10 | - | - | - |
| 2026-12-11 | - | - | APP, RCL |
| 2026-12-14 | - | LSCC A $-30.26 (-0.25R, Time 3:51) | LSCC |
| 2026-12-15 | NET A $+43.15 (+0.37R, Time 3:51) | - | - |
| 2026-12-16 | - | - | ANET, APP |
| 2026-12-17 | - | - | AMD, MRNA |
| 2026-12-18 | - | - | - |
| 2026-12-21 | U B $-15.39 (-0.12R, Time 3:51) | - | - |

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Bot paper | 4 | 25% | $+43 / $-22 | -0.047R | 0.64 | $-24 | $52 |
| Replay, same days | 4 | 25% | $+5 / $-31 | -0.189R | 0.05 | $-89 | $89 |

## How this was run

Bars: Alpaca consolidated (SIP) 5-minute and daily bars, split-adjusted, pulled with the paper keys (free plan). Intraday data for 311 of 311 universe names (the rest listed later or had no bars).
Rules: the bot's own code (tjl.after_close, tjl.morning, tjl.trigger.intraday_rvol, tjl.shadow.simulate) at today's settings, the $500 daily budget, max 2 trades a day and the alternation of A and B. Entry at the break level (or the bar's open above it), 0.15% round-trip cost for slippage.
Not replayed: catalysts (so no catalyst trap and no A+ trades: everything is Normal risk), overnight carries (marked at the 15:50 open), the -$3,000 pause. Market caps are today's.
Biases to keep in mind: the original 75 names were picked in November 2026, many because they had run hard, and the names added on 2026-12-18 are today's top 300 by dollar volume (survivorship and hindsight), so earlier years look at stocks already known to have become leaders. Exits on 5-minute bars check the stop before targets inside a bar (conservative).

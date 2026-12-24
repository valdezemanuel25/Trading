# Trend Join Long: replay of the bot's current rules, 2024-02-01 to 2026-12-08

**319 trades on 260 of 716 trading days.** Win rate 40%. Average win $+110 (+0.56R), average loss $-70 (-0.36R). Expectancy +0.006R a trade (median -0.05R), profit factor 1.06. Net $+868 (+1.9R). Max drawdown $2,738 (2025-01-21 to 2025-09-11); longest losing streak 11 trades.


## Slices

| Slice | Trades | Win % | Avg win / avg loss | Expectancy (95% range) | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Year: 2024 | 101 | 47% | $+133 / $-79 | +0.117R (-0.02 to +0.25) | 1.46 | $+1,986 | $993 |
| Year: 2025 | 125 | 36% | $+99 / $-77 | -0.077R (-0.17 to +0.02) | 0.72 | $-1,688 | $2,738 |
| Year: 2026 | 93 | 40% | $+95 / $-53 | -0.003R (-0.12 to +0.12) | 1.19 | $+570 | $671 |
| Version: A | 230 | 43% | $+112 / $-78 | +0.016R (-0.07 to +0.10) | 1.08 | $+851 | $1,810 |
| Version: B | 89 | 34% | $+105 / $-53 | -0.020R (-0.11 to +0.07) | 1.01 | $+17 | $1,410 |
| SPY: full risk | 183 | 44% | $+134 / $-96 | +0.020R (-0.07 to +0.11) | 1.11 | $+1,036 | $2,569 |
| SPY: half risk (outside SPY rule) | 136 | 35% | $+71 / $-40 | -0.014R (-0.12 to +0.09) | 0.95 | $-168 | $1,264 |
| Entry window: 10-11 | 230 | 42% | $+108 / $-81 | -0.010R (-0.09 to +0.07) | 0.96 | $-463 | $2,165 |
| Entry window: 11-14 | 73 | 41% | $+128 / $-54 | +0.071R (-0.07 to +0.21) | 1.64 | $+1,495 | $506 |
| Entry window: 14-15:30 | 16 | 19% | $+24 / $-18 | -0.059R (-0.16 to +0.04) | 0.31 | $-163 | $166 |
| Flagged: 9:15 scan | 218 | 40% | $+118 / $-71 | +0.003R (-0.08 to +0.09) | 1.12 | $+1,109 | $2,192 |
| Flagged: re-check 9:30-12:00 | 101 | 41% | $+94 / $-68 | +0.013R (-0.10 to +0.13) | 0.94 | $-241 | $827 |
| Held overnight: no | 258 | 36% | $+103 / $-76 | -0.086R (-0.16 to -0.02) | 0.75 | $-3,134 | $3,775 |
| Held overnight: yes | 61 | 61% | $+128 / $-30 | +0.394R (+0.23 to +0.56) | 6.53 | $+4,002 | $216 |
| Grade: Normal | 319 | 40% | $+110 / $-70 | +0.006R (-0.06 to +0.07) | 1.06 | $+868 | $2,738 |

Exits: Time 3:51 225, Overnight exit 51, Stop 25, Breakeven 10, Trail 8.
Days with at least one final name: 676 of 716; days with a trade: 260.
The other version on the same entries (simulated): average +0.009R vs +0.006R for the version taken (319 trades).

## Bot paper trades vs replay on the same days

| Date | Bot (paper) | Replay | Replay final list |
|---|---|---|---|
| 2026-12-03 | PANW A $-28.85 (-0.24R, Time 3:51), NET B $-23.10 (-0.19R, Time 3:51) | PANW A $-33.73 (-0.28R, Time 3:51), NET B $-14.81 (-0.13R, Time 3:51) | PANW, NET |
| 2026-12-04 | - | - | FTNT, MRNA |
| 2026-12-07 | - | - | SHOP, RBLX |
| 2026-12-08 | - | - | HPE, NTAP |
| 2026-12-15 | NET A $+43.15 (+0.37R, Time 3:51) | - | - |
| 2026-12-21 | U B $-15.39 (-0.12R, Time 3:51) | - | - |

| Slice | Trades | Win % | Avg win / avg loss | Expectancy (95% range) | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Bot paper | 4 | 25% | $+43 / $-22 | -0.047R | 0.64 | $-24 | $52 |
| Replay, same days | 2 | 0% | $+0 / $-24 | -0.203R | 0.00 | $-49 | $49 |

## How this was run

Bars: Alpaca consolidated (SIP) 5-minute and daily bars, split-adjusted, pulled with the paper keys (free plan). Intraday data for 741 of 742 universe names (the rest listed later or had no bars).
Rules: the bot's own code for the scan, the re-check, the trigger, sizing, exits and the 15:45 overnight decision, at today's settings (tjlbt/livesim.py), with the $500 daily budget and loss limit, max 2 trades a day and 2 open.
Fills, from the bot's own paper fills: a buy 0.20% above the break level (at most the bar's high), every sale 0.05% below its price.
Headlines: Alpaca's past news through the bot's classifier, available from 2026-04-29 on; 1126 of 1460 checks are before that or had no data and count as no headline (no trap, no A+). Names dropped by a trap: 3.
Still different from live: 5-minute bars instead of a look every 30 seconds; no earnings dates (live never holds a stock overnight into earnings); today's market caps; the -$3,000 pause is reported, not applied.
Biases to keep in mind: the original 75 names were picked in November 2026, many because they had run hard, and the names added on 2026-12-18 are today's top 300 by dollar volume (survivorship and hindsight), so earlier years look at stocks already known to have become leaders. Exits on 5-minute bars check the stop before targets inside a bar (conservative).

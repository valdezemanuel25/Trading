# Trend Join Long: replay of the bot's current rules, 2024-02-01 to 2026-12-08

**342 trades on 285 of 716 trading days.** Win rate 39%. Average win $+115 (+0.58R), average loss $-71 (-0.36R). Expectancy -0.001R a trade (median -0.06R), profit factor 1.01. Net $+198 (-0.3R). Max drawdown $2,537 (2025-06-18 to 2025-09-17); longest losing streak 7 trades.


## Slices

| Slice | Trades | Win % | Avg win / avg loss | Expectancy (95% range) | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Year: 2024 | 120 | 45% | $+128 / $-80 | +0.088R (-0.03 to +0.20) | 1.31 | $+1,621 | $747 |
| Year: 2025 | 129 | 33% | $+118 / $-77 | -0.080R (-0.19 to +0.03) | 0.77 | $-1,537 | $2,537 |
| Year: 2026 | 93 | 38% | $+90 / $-52 | -0.006R (-0.12 to +0.11) | 1.04 | $+114 | $883 |
| Version: A | 239 | 42% | $+109 / $-79 | +0.001R (-0.08 to +0.08) | 0.99 | $-67 | $2,036 |
| Version: B | 103 | 31% | $+132 / $-56 | -0.006R (-0.11 to +0.09) | 1.07 | $+265 | $847 |
| SPY: full risk | 200 | 42% | $+139 / $-96 | +0.006R (-0.08 to +0.10) | 1.03 | $+330 | $2,192 |
| SPY: half risk (outside SPY rule) | 142 | 35% | $+72 / $-40 | -0.011R (-0.11 to +0.09) | 0.96 | $-132 | $1,304 |
| Entry window: 10-11 | 233 | 42% | $+120 / $-76 | +0.029R (-0.06 to +0.11) | 1.12 | $+1,253 | $1,610 |
| Entry window: 11-14 | 92 | 36% | $+95 / $-67 | -0.060R (-0.17 to +0.05) | 0.80 | $-793 | $1,556 |
| Entry window: 14-15:30 | 17 | 12% | $+166 / $-40 | -0.097R (-0.30 to +0.11) | 0.56 | $-262 | $401 |
| Flagged: 9:15 scan | 216 | 38% | $+115 / $-78 | -0.039R (-0.12 to +0.05) | 0.88 | $-1,255 | $3,296 |
| Flagged: re-check 9:30-12:00 | 126 | 40% | $+113 / $-58 | +0.065R (-0.04 to +0.17) | 1.34 | $+1,453 | $744 |
| Held overnight: no | 272 | 33% | $+92 / $-79 | -0.116R (-0.18 to -0.05) | 0.59 | $-5,816 | $6,366 |
| Held overnight: yes | 70 | 59% | $+164 / $-24 | +0.446R (+0.29 to +0.60) | 9.64 | $+6,014 | $317 |
| Grade: Normal | 342 | 39% | $+115 / $-71 | -0.001R (-0.07 to +0.07) | 1.01 | $+198 | $2,537 |

Exits: Time 3:51 239, Overnight exit 61, Stop 26, Trail 8, Breakeven 8.
Days with at least one final name: 676 of 716; days with a trade: 285.
The other version on the same entries (simulated): average +0.010R vs -0.001R for the version taken (342 trades).

## Bot paper trades vs replay on the same days

| Date | Bot (paper) | Replay | Replay final list |
|---|---|---|---|
| 2026-12-03 | PANW A $-28.85 (-0.24R, Time 3:51), NET B $-23.10 (-0.19R, Time 3:51) | PANW A $-33.73 (-0.28R, Time 3:51), NET B $-14.81 (-0.13R, Time 3:51) | PANW, NET |
| 2026-12-04 | - | S A $+5.14 (+0.04R, Time 3:51) | S, FTNT |
| 2026-12-07 | - | - | SHOP, RBLX |
| 2026-12-08 | - | CSCO B $-24.06 (-0.20R, Time 3:51) | HPE, CSCO |
| 2026-12-15 | NET A $+43.15 (+0.37R, Time 3:51) | - | - |
| 2026-12-21 | U B $-15.39 (-0.12R, Time 3:51) | - | - |

| Slice | Trades | Win % | Avg win / avg loss | Expectancy (95% range) | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Bot paper | 4 | 25% | $+43 / $-22 | -0.047R | 0.64 | $-24 | $52 |
| Replay, same days | 4 | 25% | $+5 / $-24 | -0.140R | 0.07 | $-67 | $67 |

## How this was run

Bars: Alpaca consolidated (SIP) 5-minute and daily bars, split-adjusted, pulled with the paper keys (free plan). Intraday data for 311 of 311 universe names (the rest listed later or had no bars).
Rules: the bot's own code for the scan, the re-check, the trigger, sizing, exits and the 15:45 overnight decision, at today's settings (tjlbt/livesim.py), with the $500 daily budget and loss limit, max 2 trades a day and 2 open.
Fills, from the bot's own paper fills: a buy 0.20% above the break level (at most the bar's high), every sale 0.05% below its price.
Headlines: Alpaca's past news through the bot's classifier, available from 2026-04-29 on; 1109 of 1433 checks are before that or had no data and count as no headline (no trap, no A+). Names dropped by a trap: 2.
Still different from live: 5-minute bars instead of a look every 30 seconds; no earnings dates (live never holds a stock overnight into earnings); today's market caps; the -$3,000 pause is reported, not applied.
Breakouts of a stock already held overnight, not bought a second time: 6.
Biases to keep in mind: the original 75 names were picked in November 2026, many because they had run hard, and the names added on 2026-12-18 are today's top 300 by dollar volume (survivorship and hindsight), so earlier years look at stocks already known to have become leaders. Exits on 5-minute bars check the stop before targets inside a bar (conservative).

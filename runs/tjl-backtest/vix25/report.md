# Trend Join Long: replay of the bot's current rules, 2024-02-01 to 2026-12-08

**159 trades on 137 of 716 trading days.** Win rate 50%. Average win $+85 (+0.43R), average loss $-86 (-0.43R). Expectancy +0.002R a trade (median +0.01R), profit factor 1.01. Net $+43 (+0.3R). Max drawdown $2,217 (2024-11-11 to 2026-04-09); longest losing streak 9 trades.


## Slices

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Year: 2024 | 54 | 56% | $+112 / $-118 | +0.060R | 1.18 | $+511 | $788 |
| Year: 2025 | 49 | 43% | $+64 / $-86 | -0.121R | 0.56 | $-1,063 | $1,430 |
| Year: 2026 | 56 | 52% | $+73 / $-57 | +0.054R | 1.39 | $+595 | $587 |
| Version: A | 122 | 51% | $+91 / $-92 | +0.006R | 1.02 | $+86 | $1,752 |
| Version: B | 37 | 49% | $+67 / $-65 | -0.010R | 0.97 | $-42 | $518 |
| SPY: full risk | 91 | 48% | $+119 / $-111 | -0.000R | 1.00 | $+15 | $1,874 |
| SPY: half risk (outside SPY rule) | 68 | 53% | $+45 / $-49 | +0.005R | 1.02 | $+29 | $682 |
| Entry window: 10-11 | 101 | 53% | $+94 / $-99 | +0.021R | 1.09 | $+419 | $1,456 |
| Entry window: 11-14 | 42 | 45% | $+72 / $-73 | -0.030R | 0.82 | $-305 | $961 |
| Entry window: 14-15:30 | 16 | 44% | $+55 / $-50 | -0.030R | 0.85 | $-70 | $257 |

Exits: Time 3:51 98, Carry (marked 15:50) 47, Stop 12, Trail 1, Breakeven 1.
Days with at least one final name: 363 of 716; days with a trade: 137.
The other version on the same entries (simulated): average -0.008R vs +0.002R for the version taken (159 trades).

## Bot paper trades vs replay on the same days

| Date | Bot (paper) | Replay | Replay final list |
|---|---|---|---|
| 2026-12-03 | PANW A $-28.85 (-0.24R, Time 3:51), NET B $-23.10 (-0.19R, Time 3:51) | PANW A $-32.74 (-0.28R, Time 3:51), NET B $-27.76 (-0.25R, Time 3:51) | PANW, NET |
| 2026-12-04 | - | - | - |
| 2026-12-07 | - | - | - |
| 2026-12-08 | - | - | - |
| 2026-12-15 | NET A $+43.15 (+0.37R, Time 3:51) | - | - |

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Bot paper | 3 | 33% | $+43 / $-26 | -0.022R | 0.83 | $-9 | $52 |
| Replay, same days | 2 | 0% | $+0 / $-30 | -0.265R | 0.00 | $-60 | $60 |

## How this was run

Bars: Alpaca consolidated (SIP) 5-minute and daily bars, split-adjusted, pulled with the paper keys (free plan). Intraday data for 75 of 75 universe names (the rest listed later or had no bars).
Rules: the bot's own code (tjl.after_close, tjl.morning, tjl.trigger.intraday_rvol, tjl.shadow.simulate) at today's settings, the $500 daily budget, max 2 trades a day and the alternation of A and B. Entry at the break level (or the bar's open above it), 0.15% round-trip cost for slippage.
Not replayed: catalysts (so no catalyst trap and no A+ trades: everything is Normal risk), overnight carries (marked at the 15:50 open), the -$3,000 pause. Market caps are today's.
Biases to keep in mind: the 75 names were picked in November 2026, many because they had run hard (survivorship and hindsight), so earlier years look at stocks already known to have become leaders. Exits on 5-minute bars check the stop before targets inside a bar (conservative).

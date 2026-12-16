# Trend Join Long: replay of the bot's current rules, 2024-02-01 to 2026-12-08

**167 trades on 145 of 716 trading days.** Win rate 50%. Average win $+86 (+0.44R), average loss $-84 (-0.43R). Expectancy +0.000R a trade (median -0.02R), profit factor 1.01. Net $+101 (+0.0R). Max drawdown $2,333 (2024-11-11 to 2026-03-23); longest losing streak 9 trades.


## Slices

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Year: 2024 | 54 | 56% | $+112 / $-118 | +0.060R | 1.18 | $+511 | $788 |
| Year: 2025 | 52 | 42% | $+62 / $-85 | -0.134R | 0.54 | $-1,167 | $1,514 |
| Year: 2026 | 61 | 51% | $+78 / $-55 | +0.062R | 1.46 | $+758 | $597 |
| Version: A | 130 | 45% | $+93 / $-82 | -0.016R | 0.94 | $-332 | $2,154 |
| Version: B | 37 | 65% | $+69 / $-94 | +0.058R | 1.35 | $+434 | $383 |
| SPY: full risk | 93 | 48% | $+120 / $-108 | +0.008R | 1.04 | $+201 | $1,826 |
| SPY: half risk (outside SPY rule) | 74 | 51% | $+46 / $-51 | -0.010R | 0.95 | $-100 | $781 |
| Entry window: 10-11 | 106 | 53% | $+95 / $-97 | +0.017R | 1.10 | $+480 | $1,632 |
| Entry window: 11-14 | 45 | 44% | $+72 / $-69 | -0.029R | 0.82 | $-305 | $895 |
| Entry window: 14-15:30 | 16 | 44% | $+55 / $-51 | -0.030R | 0.84 | $-74 | $257 |

Exits: Time 3:51 103, Carry (marked 15:50) 50, Stop 12, Trail 1, Breakeven 1.
Days with at least one final name: 384 of 716; days with a trade: 145.
The other version on the same entries (simulated): average -0.011R vs +0.000R for the version taken (167 trades).

## Bot paper trades vs replay on the same days

| Date | Bot (paper) | Replay | Replay final list |
|---|---|---|---|
| 2026-12-03 | PANW A $-28.85 (-0.24R, Time 3:51), NET B $-23.10 (-0.19R, Time 3:51) | PANW B $-26.19 (-0.23R, Time 3:51), NET A $-37.02 (-0.31R, Time 3:51) | PANW, NET |
| 2026-12-04 | - | - | - |
| 2026-12-07 | - | - | - |
| 2026-12-08 | - | - | - |
| 2026-12-15 | NET A $+43.15 (+0.37R, Time 3:51) | - | - |

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Bot paper | 3 | 33% | $+43 / $-26 | -0.022R | 0.83 | $-9 | $52 |
| Replay, same days | 2 | 0% | $+0 / $-32 | -0.272R | 0.00 | $-63 | $63 |

## How this was run

Bars: Alpaca consolidated (SIP) 5-minute and daily bars, split-adjusted, pulled with the paper keys (free plan). Intraday data for 75 of 75 universe names (the rest listed later or had no bars).
Rules: the bot's own code (tjl.after_close, tjl.morning, tjl.trigger.intraday_rvol, tjl.shadow.simulate) at today's settings, the $500 daily budget, max 2 trades a day and the alternation of A and B. Entry at the break level (or the bar's open above it), 0.15% round-trip cost for slippage.
Not replayed: catalysts (so no catalyst trap and no A+ trades: everything is Normal risk), overnight carries (marked at the 15:50 open), the -$3,000 pause. Market caps are today's.
Biases to keep in mind: the 75 names were picked in November 2026, many because they had run hard (survivorship and hindsight), so earlier years look at stocks already known to have become leaders. Exits on 5-minute bars check the stop before targets inside a bar (conservative).

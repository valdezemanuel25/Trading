# Trend Join Long: replay of the bot's current rules, 2024-02-01 to 2026-12-08

**228 trades on 195 of 716 trading days.** Win rate 46%. Average win $+71 (+0.42R), average loss $-63 (-0.40R). Expectancy -0.018R a trade (median -0.05R), profit factor 0.99. Net $-100 (-4.1R). Max drawdown $2,284 (2024-11-11 to 2026-03-23); longest losing streak 9 trades.


## Slices

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Year: 2024 | 78 | 46% | $+96 / $-75 | -0.015R | 1.10 | $+305 | $819 |
| Year: 2025 | 65 | 46% | $+53 / $-77 | -0.084R | 0.59 | $-1,116 | $1,515 |
| Year: 2026 | 85 | 47% | $+63 / $-40 | +0.030R | 1.40 | $+712 | $561 |
| Version: A | 173 | 45% | $+80 / $-69 | -0.037R | 0.93 | $-435 | $2,133 |
| Version: B | 55 | 53% | $+48 / $-40 | +0.041R | 1.32 | $+336 | $286 |
| Lane: adr25 | 5 | 20% | $+22 / $-39 | -0.448R | 0.14 | $-135 | $135 |
| Lane: below200 | 24 | 46% | $+16 / $-7 | +0.052R | 1.85 | $+81 | $51 |
| Lane: core | 167 | 50% | $+87 / $-85 | +0.001R | 1.02 | $+122 | $2,371 |
| Lane: gap2 | 13 | 8% | $+21 / $-17 | -0.314R | 0.10 | $-183 | $204 |
| Lane: next | 19 | 53% | $+11 / $-11 | +0.043R | 1.15 | $+15 | $52 |
| SPY: full risk | 117 | 45% | $+107 / $-88 | -0.021R | 1.01 | $+32 | $1,840 |
| SPY: half risk (outside SPY rule) | 111 | 48% | $+36 / $-35 | -0.015R | 0.93 | $-132 | $776 |
| Entry window: 10-11 | 131 | 49% | $+88 / $-77 | -0.009R | 1.09 | $+451 | $1,644 |
| Entry window: 11-14 | 73 | 44% | $+49 / $-49 | -0.021R | 0.79 | $-427 | $956 |
| Entry window: 14-15:30 | 24 | 42% | $+39 / $-37 | -0.060R | 0.76 | $-124 | $277 |

Exits: Time 3:51 141, Carry (marked 15:50) 70, Stop 16, Breakeven 1.
Days with at least one final name: 466 of 716; days with a trade: 195.
The other version on the same entries (simulated): average -0.018R vs -0.018R for the version taken (228 trades).

## Bot paper trades vs replay on the same days

| Date | Bot (paper) | Replay | Replay final list |
|---|---|---|---|
| 2026-12-03 | PANW A $-28.85 (-0.24R, Time 3:51), NET B $-23.10 (-0.19R, Time 3:51) | PANW A $-32.74 (-0.28R, Time 3:51), NET B $-27.76 (-0.25R, Time 3:51) | PANW, NET |
| 2026-12-04 | - | - | - |
| 2026-12-07 | - | - | - |
| 2026-12-08 | - | - | - |

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Bot paper | 2 | 0% | $+0 / $-26 | -0.218R | 0.00 | $-52 | $52 |
| Replay, same days | 2 | 0% | $+0 / $-30 | -0.265R | 0.00 | $-60 | $60 |

## How this was run

Bars: Alpaca consolidated (SIP) 5-minute and daily bars, split-adjusted, pulled with the paper keys (free plan). Intraday data for 75 of 75 universe names (the rest listed later or had no bars).
Rules: the bot's own code (tjl.after_close, tjl.morning, tjl.lanes, tjl.trigger.intraday_rvol, tjl.shadow.simulate) at today's settings, including the fallback lanes, the $500 daily budget, max 2 trades a day and the alternation of A and B. Entry at the break level (or the bar's open above it), 0.15% round-trip cost for slippage.
Not replayed: catalysts (so no catalyst trap and no A+ trades: everything is Normal risk), overnight carries (marked at the 15:50 open), the -$3,000 pause. Market caps are today's.
Biases to keep in mind: the 75 names were picked in November 2026, many because they had run hard (survivorship and hindsight), so earlier years look at stocks already known to have become leaders. Exits on 5-minute bars check the stop before targets inside a bar (conservative).

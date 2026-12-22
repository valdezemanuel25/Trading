# Trend Join Long: replay of the bot's current rules, 2024-02-01 to 2026-12-08

**218 trades on 189 of 716 trading days.** Win rate 48%. Average win $+97 (+0.48R), average loss $-88 (-0.46R). Expectancy -0.015R a trade (median -0.05R), profit factor 1.00. Net $+46 (-3.3R). Max drawdown $2,543 (2025-02-07 to 2026-03-23); longest losing streak 9 trades.


## Slices

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Year: 2024 | 72 | 56% | $+125 / $-112 | +0.099R | 1.40 | $+1,424 | $705 |
| Year: 2025 | 76 | 42% | $+78 / $-98 | -0.147R | 0.58 | $-1,807 | $2,234 |
| Year: 2026 | 70 | 46% | $+82 / $-57 | +0.012R | 1.20 | $+430 | $529 |
| Version: A | 164 | 46% | $+102 / $-86 | -0.015R | 1.03 | $+194 | $2,333 |
| Version: B | 54 | 52% | $+83 / $-95 | -0.016R | 0.94 | $-148 | $828 |
| SPY: full risk | 125 | 49% | $+132 / $-112 | +0.029R | 1.13 | $+902 | $1,691 |
| SPY: half risk (outside SPY rule) | 93 | 46% | $+47 / $-58 | -0.074R | 0.70 | $-856 | $1,299 |
| Entry window: 10-11 | 149 | 48% | $+105 / $-97 | -0.011R | 1.01 | $+99 | $2,482 |
| Entry window: 11-14 | 57 | 49% | $+79 / $-75 | -0.016R | 1.02 | $+53 | $498 |
| Entry window: 14-15:30 | 12 | 33% | $+79 / $-53 | -0.057R | 0.75 | $-106 | $266 |

Exits: Time 3:51 129, Carry (marked 15:50) 64, Stop 21, Trail 3, Breakeven 1.
Days with at least one final name: 480 of 716; days with a trade: 189.
The other version on the same entries (simulated): average -0.010R vs -0.015R for the version taken (218 trades).

## Bot paper trades vs replay on the same days

| Date | Bot (paper) | Replay | Replay final list |
|---|---|---|---|
| 2026-12-03 | PANW A $-28.85 (-0.24R, Time 3:51), NET B $-23.10 (-0.19R, Time 3:51) | PANW A $-32.74 (-0.28R, Time 3:51), NET B $-27.76 (-0.25R, Time 3:51) | PANW, NET |
| 2026-12-04 | - | S A $+5.02 (+0.04R, Carry (marked 15:50)) | S |
| 2026-12-07 | - | - | SHOP, RBLX |
| 2026-12-08 | - | - | - |
| 2026-12-15 | NET A $+43.15 (+0.37R, Time 3:51) | - | - |
| 2026-12-21 | U B $-15.39 (-0.12R, Time 3:51) | - | - |

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Bot paper | 4 | 25% | $+43 / $-22 | -0.047R | 0.64 | $-24 | $52 |
| Replay, same days | 3 | 33% | $+5 / $-30 | -0.163R | 0.08 | $-55 | $60 |

## How this was run

Bars: Alpaca consolidated (SIP) 5-minute and daily bars, split-adjusted, pulled with the paper keys (free plan). Intraday data for 311 of 311 universe names (the rest listed later or had no bars).
Rules: the bot's own code (tjl.after_close, tjl.morning, tjl.trigger.intraday_rvol, tjl.shadow.simulate) at today's settings, the $500 daily budget, max 2 trades a day and the alternation of A and B. Entry at the break level (or the bar's open above it), 0.15% round-trip cost for slippage.
Not replayed: catalysts (so no catalyst trap and no A+ trades: everything is Normal risk), overnight carries (marked at the 15:50 open), the -$3,000 pause. Market caps are today's.
Biases to keep in mind: the original 75 names were picked in November 2026, many because they had run hard, and the names added on 2026-12-18 are today's top 300 by dollar volume (survivorship and hindsight), so earlier years look at stocks already known to have become leaders. Exits on 5-minute bars check the stop before targets inside a bar (conservative).

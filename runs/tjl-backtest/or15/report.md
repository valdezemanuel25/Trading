# Trend Join Long: replay of the bot's current rules, 2024-02-01 to 2026-12-08

**239 trades on 196 of 716 trading days.** Win rate 46%. Average win $+120 (+0.61R), average loss $-124 (-0.66R). Expectancy -0.072R a trade (median -0.07R), profit factor 0.83. Net $-2,699 (-17.2R). Max drawdown $5,044 (2024-05-15 to 2026-09-02); longest losing streak 10 trades.

The bot's -$3,000 pause would have stopped new trades on 2026-03-19 (the replay keeps going so the whole period is measured).

## Slices

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Year: 2024 | 74 | 54% | $+143 / $-155 | +0.029R | 1.09 | $+456 | $1,325 |
| Year: 2025 | 80 | 36% | $+114 / $-113 | -0.198R | 0.57 | $-2,475 | $2,865 |
| Year: 2026 | 85 | 48% | $+103 / $-111 | -0.042R | 0.86 | $-680 | $1,839 |
| Version: A | 216 | 47% | $+128 / $-128 | -0.059R | 0.88 | $-1,836 | $4,327 |
| Version: B | 23 | 39% | $+35 / $-84 | -0.192R | 0.27 | $-863 | $863 |
| SPY: full risk | 133 | 47% | $+156 / $-160 | -0.043R | 0.88 | $-1,349 | $3,361 |
| SPY: half risk (outside SPY rule) | 106 | 44% | $+72 / $-80 | -0.109R | 0.72 | $-1,350 | $2,308 |
| Entry window: 10-11 | 182 | 49% | $+132 / $-137 | -0.049R | 0.92 | $-998 | $3,489 |
| Entry window: 11-14 | 44 | 36% | $+88 / $-100 | -0.155R | 0.50 | $-1,394 | $1,863 |
| Entry window: 14-15:30 | 13 | 38% | $+21 / $-52 | -0.108R | 0.26 | $-307 | $310 |

Exits: Time 3:51 113, Stop 60, Carry (marked 15:50) 59, Trail 7.
Days with at least one final name: 384 of 716; days with a trade: 196.
The other version on the same entries (simulated): average -0.077R vs -0.072R for the version taken (239 trades).

## Bot paper trades vs replay on the same days

| Date | Bot (paper) | Replay | Replay final list |
|---|---|---|---|
| 2026-12-03 | PANW A $-28.85 (-0.24R, Time 3:51), NET B $-23.10 (-0.19R, Time 3:51) | PANW A $-21.07 (-0.20R, Time 3:51), NET B $-27.76 (-0.25R, Time 3:51) | PANW, NET |
| 2026-12-04 | - | - | - |
| 2026-12-07 | - | - | - |
| 2026-12-08 | - | - | - |
| 2026-12-15 | NET A $+43.15 (+0.37R, Time 3:51) | - | - |

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Bot paper | 3 | 33% | $+43 / $-26 | -0.022R | 0.83 | $-9 | $52 |
| Replay, same days | 2 | 0% | $+0 / $-24 | -0.225R | 0.00 | $-49 | $49 |

## How this was run

Bars: Alpaca consolidated (SIP) 5-minute and daily bars, split-adjusted, pulled with the paper keys (free plan). Intraday data for 75 of 75 universe names (the rest listed later or had no bars).
Rules: the bot's own code (tjl.after_close, tjl.morning, tjl.trigger.intraday_rvol, tjl.shadow.simulate) at today's settings, the $500 daily budget, max 2 trades a day and the alternation of A and B. Entry at the break level (or the bar's open above it), 0.15% round-trip cost for slippage.
Not replayed: catalysts (so no catalyst trap and no A+ trades: everything is Normal risk), overnight carries (marked at the 15:50 open), the -$3,000 pause. Market caps are today's.
Biases to keep in mind: the 75 names were picked in November 2026, many because they had run hard (survivorship and hindsight), so earlier years look at stocks already known to have become leaders. Exits on 5-minute bars check the stop before targets inside a bar (conservative).

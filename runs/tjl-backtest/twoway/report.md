# Short comparison twoway (tjlbt/shortside.py), not the bot's rules, 2024-02-01 to 2026-12-08

**753 trades on 465 of 716 trading days.** Win rate 47%. Average win $+124 (+0.66R), average loss $-113 (-0.63R). Expectancy -0.019R a trade (median -0.05R), profit factor 0.99. Net $-480 (-14.3R). Max drawdown $5,228 (2026-04-17 to 2026-11-09); longest losing streak 12 trades.


## Slices

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Year: 2024 | 206 | 53% | $+141 / $-139 | +0.046R | 1.14 | $+1,879 | $2,048 |
| Year: 2025 | 279 | 47% | $+127 / $-106 | -0.003R | 1.07 | $+1,112 | $1,402 |
| Year: 2026 | 268 | 43% | $+105 / $-103 | -0.086R | 0.78 | $-3,471 | $5,228 |
| Version: A | 723 | 47% | $+127 / $-114 | -0.018R | 0.99 | $-331 | $4,898 |
| Version: B | 30 | 57% | $+68 / $-101 | -0.042R | 0.89 | $-149 | $473 |
| SPY: full risk | 382 | 50% | $+163 / $-150 | +0.023R | 1.08 | $+2,172 | $3,768 |
| SPY: half risk (outside SPY rule) | 371 | 45% | $+80 / $-79 | -0.062R | 0.84 | $-2,653 | $3,996 |
| Entry window: 10-11 | 720 | 47% | $+125 / $-115 | -0.023R | 0.98 | $-833 | $5,137 |
| Entry window: 11-14 | 31 | 48% | $+102 / $-74 | +0.067R | 1.30 | $+352 | $318 |
| Entry window: 14-15:30 | 2 | 50% | $+9 / $-8 | +0.006R | 1.23 | $+2 | $8 |

Exits: Time 3:51 357, Carry (marked 15:50) 197, Stop 165, Trail 34.
Days with at least one final name: 480 of 716; days with a trade: 465.
The other version on the same entries (simulated): average -0.029R vs -0.050R for the version taken (116 trades).

## How this was run

Bars: Alpaca consolidated (SIP) 5-minute and daily bars, split-adjusted, pulled with the paper keys (free plan). Intraday data for 311 of 311 universe names (the rest listed later or had no bars).
Rules: the bot's own code (tjl.after_close, tjl.morning, tjl.trigger.intraday_rvol, tjl.shadow.simulate) at today's settings, the $500 daily budget, max 2 trades a day and the alternation of A and B. Entry at the break level (or the bar's open above it), 0.15% round-trip cost for slippage.
Not replayed: catalysts (so no catalyst trap and no A+ trades: everything is Normal risk), overnight carries (marked at the 15:50 open), the -$3,000 pause. Market caps are today's.
Biases to keep in mind: the original 75 names were picked in November 2026, many because they had run hard, and the names added on 2026-12-18 are today's top 300 by dollar volume (survivorship and hindsight), so earlier years look at stocks already known to have become leaders. Exits on 5-minute bars check the stop before targets inside a bar (conservative).

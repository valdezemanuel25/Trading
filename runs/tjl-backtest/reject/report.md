# Short comparison reject (tjlbt/shortside.py), not the bot's rules, 2024-02-01 to 2026-12-08

**637 trades on 428 of 716 trading days.** Win rate 48%. Average win $+130 (+0.69R), average loss $-117 (-0.65R). Expectancy -0.013R a trade (median -0.04R), profit factor 1.01. Net $+255 (-8.6R). Max drawdown $5,619 (2026-04-17 to 2026-11-13); longest losing streak 15 trades.


## Slices

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Year: 2024 | 170 | 52% | $+150 / $-143 | +0.048R | 1.15 | $+1,776 | $1,530 |
| Year: 2025 | 234 | 49% | $+134 / $-108 | +0.027R | 1.17 | $+2,250 | $1,316 |
| Year: 2026 | 233 | 43% | $+106 / $-108 | -0.099R | 0.74 | $-3,771 | $5,619 |
| Version: A | 637 | 48% | $+130 / $-117 | -0.013R | 1.01 | $+255 | $5,619 |
| SPY: full risk | 311 | 50% | $+174 / $-159 | +0.029R | 1.09 | $+2,217 | $4,389 |
| SPY: half risk (outside SPY rule) | 326 | 45% | $+83 / $-80 | -0.054R | 0.86 | $-1,962 | $3,074 |
| Entry window: 10-11 | 617 | 47% | $+130 / $-118 | -0.018R | 1.00 | $-108 | $5,741 |
| Entry window: 11-14 | 18 | 50% | $+132 / $-92 | +0.140R | 1.44 | $+361 | $360 |
| Entry window: 14-15:30 | 2 | 50% | $+9 / $-8 | +0.006R | 1.23 | $+2 | $8 |

Exits: Time 3:51 288, Carry (marked 15:50) 166, Stop 152, Trail 31.
Days with at least one final name: 480 of 716; days with a trade: 428.

## How this was run

Bars: Alpaca consolidated (SIP) 5-minute and daily bars, split-adjusted, pulled with the paper keys (free plan). Intraday data for 311 of 311 universe names (the rest listed later or had no bars).
Rules: the bot's own code (tjl.after_close, tjl.morning, tjl.trigger.intraday_rvol, tjl.shadow.simulate) at today's settings, the $500 daily budget, max 2 trades a day and the alternation of A and B. Entry at the break level (or the bar's open above it), 0.15% round-trip cost for slippage.
Not replayed: catalysts (so no catalyst trap and no A+ trades: everything is Normal risk), overnight carries (marked at the 15:50 open), the -$3,000 pause. Market caps are today's.
Biases to keep in mind: the original 75 names were picked in November 2026, many because they had run hard, and the names added on 2026-12-18 are today's top 300 by dollar volume (survivorship and hindsight), so earlier years look at stocks already known to have become leaders. Exits on 5-minute bars check the stop before targets inside a bar (conservative).

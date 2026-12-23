# Short comparison reject (tjlbt/shortside.py), not the bot's rules, 2026-12-09 to 2026-12-22

**7 trades on 4 of 10 trading days.** Win rate 29%. Average win $+71 (+0.63R), average loss $-73 (-0.60R). Expectancy -0.252R a trade (median -0.28R), profit factor 0.39. Net $-221 (-1.8R). Max drawdown $296 (2026-12-11 to 2026-12-21); longest losing streak 2 trades.


## Slices

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Year: 2026 | 7 | 29% | $+71 / $-73 | -0.252R | 0.39 | $-221 | $296 |
| Version: A | 7 | 29% | $+71 / $-73 | -0.252R | 0.39 | $-221 | $296 |
| SPY: half risk (outside SPY rule) | 7 | 29% | $+71 / $-73 | -0.252R | 0.39 | $-221 | $296 |
| Entry window: 10-11 | 6 | 17% | $+103 / $-73 | -0.360R | 0.28 | $-261 | $336 |
| Entry window: 11-14 | 1 | 100% | $+40 / $+0 | +0.397R | - | $+40 | $0 |

Exits: Time 3:51 4, Stop 2, Carry (marked 15:50) 1.
Days with at least one final name: 5 of 10; days with a trade: 4.

## How this was run

Bars: Alpaca consolidated (SIP) 5-minute and daily bars, split-adjusted, pulled with the paper keys (free plan). Intraday data for 311 of 311 universe names (the rest listed later or had no bars).
Rules: the bot's own code (tjl.after_close, tjl.morning, tjl.trigger.intraday_rvol, tjl.shadow.simulate) at today's settings, the $500 daily budget, max 2 trades a day and the alternation of A and B. Entry at the break level (or the bar's open above it), 0.15% round-trip cost for slippage.
Not replayed: catalysts (so no catalyst trap and no A+ trades: everything is Normal risk), overnight carries (marked at the 15:50 open), the -$3,000 pause. Market caps are today's.
Biases to keep in mind: the original 75 names were picked in November 2026, many because they had run hard, and the names added on 2026-12-18 are today's top 300 by dollar volume (survivorship and hindsight), so earlier years look at stocks already known to have become leaders. Exits on 5-minute bars check the stop before targets inside a bar (conservative).

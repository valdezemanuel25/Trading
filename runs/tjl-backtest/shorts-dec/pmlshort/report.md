# Short comparison pmlshort (tjlbt/shortside.py), not the bot's rules, 2026-12-09 to 2026-12-22

**2 trades on 2 of 10 trading days.** Win rate 50%. Average win $+60 (+0.48R), average loss $-132 (-1.07R). Expectancy -0.291R a trade (median -0.29R), profit factor 0.45. Net $-72 (-0.6R). Max drawdown $132 (2026-12-10 to 2026-12-22); longest losing streak 1 trades.


## Slices

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Year: 2026 | 2 | 50% | $+60 / $-132 | -0.291R | 0.45 | $-72 | $132 |
| Version: A | 2 | 50% | $+60 / $-132 | -0.291R | 0.45 | $-72 | $132 |
| SPY: half risk (outside SPY rule) | 2 | 50% | $+60 / $-132 | -0.291R | 0.45 | $-72 | $132 |
| Entry window: 10-11 | 1 | 100% | $+60 / $+0 | +0.484R | - | $+60 | $0 |
| Entry window: 11-14 | 1 | 0% | $+0 / $-132 | -1.066R | 0.00 | $-132 | $132 |

Exits: Time 3:51 1, Stop 1.
Days with at least one final name: 7 of 10; days with a trade: 2.
The other version on the same entries (simulated): average -0.115R vs -0.291R for the version taken (2 trades).

## How this was run

Bars: Alpaca consolidated (SIP) 5-minute and daily bars, split-adjusted, pulled with the paper keys (free plan). Intraday data for 311 of 311 universe names (the rest listed later or had no bars).
Rules: the bot's own code (tjl.after_close, tjl.morning, tjl.trigger.intraday_rvol, tjl.shadow.simulate) at today's settings, the $500 daily budget, max 2 trades a day and the alternation of A and B. Entry at the break level (or the bar's open above it), 0.15% round-trip cost for slippage.
Not replayed: catalysts (so no catalyst trap and no A+ trades: everything is Normal risk), overnight carries (marked at the 15:50 open), the -$3,000 pause. Market caps are today's.
Biases to keep in mind: the original 75 names were picked in November 2026, many because they had run hard, and the names added on 2026-12-18 are today's top 300 by dollar volume (survivorship and hindsight), so earlier years look at stocks already known to have become leaders. Exits on 5-minute bars check the stop before targets inside a bar (conservative).

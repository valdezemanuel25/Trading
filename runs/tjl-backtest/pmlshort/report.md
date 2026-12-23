# Short comparison pmlshort (tjlbt/shortside.py), not the bot's rules, 2024-02-01 to 2026-12-08

**110 trades on 90 of 716 trading days.** Win rate 53%. Average win $+61 (+0.44R), average loss $-71 (-0.50R). Expectancy -0.003R a trade (median +0.02R), profit factor 0.96. Net $-161 (-0.4R). Max drawdown $643 (2025-04-04 to 2026-08-25); longest losing streak 5 trades.


## Slices

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Year: 2024 | 15 | 40% | $+17 / $-64 | -0.252R | 0.18 | $-471 | $471 |
| Year: 2025 | 32 | 62% | $+73 / $-84 | +0.123R | 1.46 | $+458 | $513 |
| Year: 2026 | 63 | 51% | $+61 / $-68 | -0.009R | 0.93 | $-148 | $590 |
| Version: A | 83 | 54% | $+71 / $-77 | +0.035R | 1.09 | $+253 | $749 |
| Version: B | 27 | 48% | $+26 / $-54 | -0.122R | 0.45 | $-415 | $461 |
| SPY: full risk | 12 | 42% | $+154 / $-143 | -0.079R | 0.77 | $-230 | $513 |
| SPY: half risk (outside SPY rule) | 98 | 54% | $+52 / $-60 | +0.006R | 1.03 | $+68 | $507 |
| Entry window: 10-11 | 82 | 52% | $+66 / $-83 | -0.019R | 0.87 | $-407 | $948 |
| Entry window: 11-14 | 24 | 58% | $+49 / $-36 | +0.075R | 1.91 | $+324 | $116 |
| Entry window: 14-15:30 | 4 | 25% | $+8 / $-29 | -0.158R | 0.10 | $-79 | $79 |

Exits: Time 3:51 60, Carry (marked 15:50) 35, Stop 14, Trail 1.
Days with at least one final name: 256 of 716; days with a trade: 90.
The other version on the same entries (simulated): average -0.001R vs -0.003R for the version taken (110 trades).

## How this was run

Bars: Alpaca consolidated (SIP) 5-minute and daily bars, split-adjusted, pulled with the paper keys (free plan). Intraday data for 311 of 311 universe names (the rest listed later or had no bars).
Rules: the bot's own code (tjl.after_close, tjl.morning, tjl.trigger.intraday_rvol, tjl.shadow.simulate) at today's settings, the $500 daily budget, max 2 trades a day and the alternation of A and B. Entry at the break level (or the bar's open above it), 0.15% round-trip cost for slippage.
Not replayed: catalysts (so no catalyst trap and no A+ trades: everything is Normal risk), overnight carries (marked at the 15:50 open), the -$3,000 pause. Market caps are today's.
Biases to keep in mind: the original 75 names were picked in November 2026, many because they had run hard, and the names added on 2026-12-18 are today's top 300 by dollar volume (survivorship and hindsight), so earlier years look at stocks already known to have become leaders. Exits on 5-minute bars check the stop before targets inside a bar (conservative).

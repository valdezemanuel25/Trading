# Mirrored short (break below the premarket low) vs the bot's rules, replay 2024-02-01 to 2026-12-08

One comparison, asked for on 2026-12-22. The bot's own rules upside down: stocks below their 200-day average, down 3%+ before the open and below the prior-day low, shorted on a break below the premarket low (or the earlier low of day) from 10:00 to 15:30 ET with the bot's volume rules; stops and exits mirrored; 0.15% round-trip cost, no borrow fee. Full risk only when SPY is below its 200-day and not sideways. Details in tjlbt/shortside.py. No other settings were tried.

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Bot's rules (long) | 217 | 47% | $+99 / $-90 | -0.020R | 0.97 | $-262 | $2,923 |
| Mirrored short | 110 | 53% | $+61 / $-71 | -0.003R | 0.96 | $-161 | $643 |
| Both added together* | 327 | 49% | $+85 / $-84 | -0.014R | 0.97 | $-424 | $2,925 |

*Simple sum: the shared 2-trade cap and $500 daily budget are not applied across the two.

## By year

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| 2024 long | 72 | 56% | $+127 / $-113 | +0.103R | 1.41 | $+1,467 | $670 |
| 2024 short | 15 | 40% | $+17 / $-64 | -0.252R | 0.18 | $-471 | $471 |
| 2025 long | 75 | 40% | $+80 / $-101 | -0.167R | 0.53 | $-2,148 | $2,615 |
| 2025 short | 32 | 62% | $+73 / $-84 | +0.123R | 1.46 | $+458 | $513 |
| 2026 long | 70 | 46% | $+81 / $-58 | +0.011R | 1.19 | $+418 | $529 |
| 2026 short | 63 | 51% | $+61 / $-68 | -0.009R | 0.93 | $-148 | $590 |

## Shorts by SPY risk and version

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Full risk (SPY weak) | 12 | 42% | $+154 / $-143 | -0.079R | 0.77 | $-230 | $513 |
| Half risk | 98 | 54% | $+52 / $-60 | +0.006R | 1.03 | $+68 | $507 |
| Version A | 83 | 54% | $+71 / $-77 | +0.035R | 1.09 | $+253 | $749 |
| Version B | 27 | 48% | $+26 / $-54 | -0.122R | 0.45 | $-415 | $461 |

## Could the short have been filled?

SEC Rule 201: after a 10% drop, shorts that day and the next may only fill above the best bid.

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Rule off at entry | 57 | 49% | $+55 / $-76 | -0.049R | 0.70 | $-659 | $1,033 |
| Rule on at entry | 53 | 57% | $+66 / $-64 | +0.046R | 1.34 | $+497 | $271 |
| Easy to borrow at Alpaca today | 109 | 52% | $+62 / $-71 | -0.004R | 0.96 | $-165 | $643 |
| Not easy to borrow today | 1 | 100% | $+3 / $+0 | +0.026R | - | $+3 | $0 |

## Short exits

| Exit | Trades | Net $ |
|---|---|---|
| Carry (marked 15:50) | 35 | $+2,530 |
| Stop | 14 | $-2,181 |
| Time 3:51 | 60 | $-679 |
| Trail | 1 | $+169 |

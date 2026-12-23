# Two-way plan (buy the breakout, short the rejection) vs the bot's rules, replay 2024-02-01 to 2026-12-08

One comparison, asked for on 2026-12-22. Same watched stocks as the bot. Rejection = from 10:00 ET, the first 5-minute candle that closes below the day's VWAP while the buy line has not been broken since 10:00. Short at that close, stop at the buy line, version A's exits mirrored, flat at 15:50. The two-way row shares the bot's 2 trades a day, one trade per stock a day and $500 daily budget. 0.15% round-trip cost. Details in tjlbt/shortside.py. No other settings were tried.

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Bot's rules (buys only) | 217 | 47% | $+99 / $-90 | -0.020R | 0.97 | $-262 | $2,923 |
| Rejection shorts only | 637 | 48% | $+130 / $-117 | -0.013R | 1.01 | $+255 | $5,619 |
| Two-way plan | 753 | 47% | $+124 / $-113 | -0.019R | 0.99 | $-480 | $5,228 |
|   its buys | 116 | 47% | $+93 / $-93 | -0.050R | 0.87 | $-735 | $1,950 |
|   its shorts | 637 | 48% | $+130 / $-117 | -0.013R | 1.01 | $+255 | $5,619 |

## By year

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| 2024 bot's rules | 72 | 56% | $+127 / $-113 | +0.103R | 1.41 | $+1,467 | $670 |
| 2024 shorts only | 170 | 52% | $+150 / $-143 | +0.048R | 1.15 | $+1,776 | $1,530 |
| 2024 two-way | 206 | 53% | $+141 / $-139 | +0.046R | 1.14 | $+1,879 | $2,048 |
| 2025 bot's rules | 75 | 40% | $+80 / $-101 | -0.167R | 0.53 | $-2,148 | $2,615 |
| 2025 shorts only | 234 | 49% | $+134 / $-108 | +0.027R | 1.17 | $+2,250 | $1,316 |
| 2025 two-way | 279 | 47% | $+127 / $-106 | -0.003R | 1.07 | $+1,112 | $1,402 |
| 2026 bot's rules | 70 | 46% | $+81 / $-58 | +0.011R | 1.19 | $+418 | $529 |
| 2026 shorts only | 233 | 43% | $+106 / $-108 | -0.099R | 0.74 | $-3,771 | $5,619 |
| 2026 two-way | 268 | 43% | $+105 / $-103 | -0.086R | 0.78 | $-3,471 | $5,228 |

## Rejection shorts by entry time

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| 10:00 | 426 | 45% | $+112 / $-115 | -0.073R | 0.81 | $-5,133 | $6,748 |
| 10:05-11:00 | 195 | 53% | $+163 / $-126 | +0.108R | 1.44 | $+5,147 | $1,842 |
| After 11:00 | 16 | 44% | $+134 / $-77 | +0.096R | 1.35 | $+241 | $252 |

## Rejection short exits

| Exit | Trades | Net $ |
|---|---|---|
| Carry (marked 15:50) | 166 | $+20,115 |
| Stop | 152 | $-27,824 |
| Time 3:51 | 288 | $-1,183 |
| Trail | 31 | $+9,148 |

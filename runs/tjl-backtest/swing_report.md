# Swing-strategy study: different strategy families on daily bars

Daily bars 2016-01-04 to 2026-12-08; 4154 symbols ever liquid enough (incl. delisted). In sample (IS, used to pick) = 2017-01-03 to 2025-06-30; out of sample (OOS, only looked at) = 2025-07-01 on. Entry at the next open after a signal; costs 0.15% a round trip.

**Excess** = the trade's return minus the average stock of the same list and volatility fifth over the same days, so it is what the rule adds beyond 'be in the market'. t is on monthly averages; about 2 or more is what a real effect tends to show, but with hundreds of variants several will clear 2 in sample by luck. The random rows show what chance does.

## 1. Each family: share of variants with positive excess, and the median variant

| Family | Variants | IS excess > 0 | IS t >= 2 | of those, OOS excess > 0 | Median IS excess | Median OOS excess |
|---|---|---|---|---|---|---|
| pullback | 72 | 11 | 0 | 0 | -0.06% | -0.05% |
| drop | 72 | 17 | 0 | 0 | -0.12% | -0.12% |
| breakout | 144 | 21 | 0 | 0 | -0.27% | +0.85% |
| gapup | 96 | 1 | 0 | 0 | -2.74% | -1.94% |
| gapdown | 48 | 0 | 0 | 0 | -0.66% | -0.60% |
| monthly | 72 | 36 | 2 | 2 | -0.00% | +0.27% |
| random | 57 | 4 | 0 | 0 | -0.16% | -0.17% |

## 2. Best 20 in-sample picks (IS t on excess; at least 300 IS trades; at most 3 per family), then out of sample

| # | Family | Variant | List | Exit | IS trades | IS win | IS avg | IS excess | IS t | IS hold (days) | OOS trades | OOS win | OOS avg | OOS excess | OOS t | OOS hold (days) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | monthly | top 30 12-1 momentum | top 500 | month | 3056 | 51% | +1.74% | +1.00% | +2.2 | 22 | 480 | 48% | +2.20% | +1.26% | +0.7 | 22 |
| 2 | monthly | top 30 6-1 momentum | top 500 | month | 3057 | 53% | +1.65% | +0.93% | +2.1 | 22 | 480 | 49% | +1.88% | +1.34% | +0.7 | 22 |
| 3 | monthly | top 10 12-1 momentum | top 500 | month | 1020 | 49% | +2.15% | +1.38% | +1.8 | 22 | 160 | 47% | +2.12% | +1.09% | +0.3 | 22 |
| 4 | pullback | RSI2<5 above 200d | top 500 | rsi70 | 27935 | 65% | +0.34% | +0.05% | +1.2 | 6 | 4815 | 64% | +0.46% | -0.08% | -0.4 | 6 |
| 5 | drop | 5-day drop 15%+ above 200d | top 100 | t3 | 905 | 49% | +0.18% | -0.16% | +1.1 | 3 | 528 | 57% | +2.35% | +0.59% | +0.3 | 3 |
| 6 | drop | 5-day drop 15%+ above 200d | top 100 | sma5 | 905 | 61% | +0.83% | +0.14% | +1.0 | 5 | 528 | 68% | +2.94% | +0.59% | -0.0 | 4 |
| 7 | pullback | RSI2<10 above 200d | top 500 | rsi70 | 58261 | 65% | +0.31% | +0.04% | +1.0 | 6 | 10445 | 64% | +0.48% | -0.04% | +0.1 | 6 |
| 8 | pullback | RSI2<5 above 200d | top 1000 | rsi70 | 54924 | 64% | +0.28% | +0.01% | +1.0 | 6 | 9383 | 63% | +0.33% | -0.13% | -0.1 | 6 |
| 9 | drop | 5-day drop 5%+ above 200d | top 500 | t10 | 44935 | 53% | +0.39% | +0.06% | +0.8 | 10 | 12502 | 49% | +0.37% | +0.19% | +1.0 | 10 |
| 10 | breakout | new 20-day high above 200d | top 500 | t60 | 69348 | 55% | +1.74% | +0.29% | +0.7 | 60 | 9729 | 50% | +2.45% | +1.28% | +0.8 | 60 |
| 11 | breakout | new 20-day high above 200d | top 100 | t60 | 14578 | 56% | +2.46% | +0.34% | +0.6 | 60 | 2155 | 55% | +5.99% | +3.26% | +2.4 | 60 |
| 12 | breakout | new 252-day high above 200d | top 500 | t60 | 33442 | 54% | +1.41% | +0.40% | +0.4 | 60 | 5033 | 51% | +3.83% | +2.44% | +1.4 | 60 |
| 13 | gapup | gap up 4%+ vol 2x | top 100 | trail3 | 1313 | 46% | +4.63% | +0.13% | -0.3 | 45 | 271 | 38% | -1.05% | -1.42% | -0.7 | 31 |
| 14 | gapup | gap up 8%+ vol 2x | top 100 | t5 | 550 | 47% | -1.14% | -1.05% | -0.5 | 5 | 133 | 47% | -0.60% | -1.08% | -2.6 | 5 |
| 15 | gapup | gap up 4%+ vol 2x strong close | top 100 | trail3 | 594 | 45% | +4.06% | -0.79% | -0.8 | 44 | 136 | 42% | +2.62% | +1.69% | +0.4 | 30 |
| 16 | gapdown | gap down 4%+ green day | top 100 | t5 | 1471 | 46% | -0.82% | -0.60% | -1.1 | 5 | 540 | 45% | -0.65% | -0.51% | -1.9 | 5 |
| 17 | gapdown | gap down 4%+ | top 100 | t20 | 3003 | 53% | +2.52% | -0.13% | -1.2 | 20 | 1003 | 45% | -1.11% | -0.83% | -0.7 | 20 |
| 18 | gapdown | gap down 4%+ green day | top 100 | t20 | 1470 | 51% | +0.88% | -0.78% | -1.2 | 20 | 457 | 45% | +0.14% | -0.51% | +0.3 | 20 |

## 3. Chance: real rules vs random picks

| Group | Variants (300+ IS trades) | IS excess > 0 | IS t >= 2 | of those, OOS excess > 0 | of those, OOS t >= 2 |
|---|---|---|---|---|---|
| Real rules | 488 | 86 | 2 | 2 | 0 |
| Random picks | 57 | 4 | 0 | 0 | 0 |

Real variants with IS t >= 2 and positive OOS excess: 2.

| Family | Variant | List | Exit | IS trades | IS win | IS avg | IS excess | IS t | IS hold (days) | OOS trades | OOS win | OOS avg | OOS excess | OOS t | OOS hold (days) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| monthly | top 30 6-1 momentum | top 500 | month | 3057 | 53% | +1.65% | +0.93% | +2.1 | 22 | 480 | 49% | +1.88% | +1.34% | +0.7 | 22 |
| monthly | top 30 12-1 momentum | top 500 | month | 3056 | 51% | +1.74% | +1.00% | +2.2 | 22 | 480 | 48% | +2.20% | +1.26% | +0.7 | 22 |

## 4. The top 5 picks as a real account: 5 equal slots, best signal first, vs SPY and vs random picks with the same exits

Random = the same list, the same exit rule and slots, but random stocks (20 tries; the median, and how many of the 20 the rule beat). Best 10 days = share of the period's profit made on its 10 best days.

| # | Variant | Period | Return | CAGR | Max drawdown | Sharpe | Best 10 days | SPY CAGR | SPY max DD | SPY Sharpe | Random CAGR (median) | Beat random |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | monthly: top 30 12-1 momentum, top 500, month | IS | +83% | +7.4% | -73% | 0.40 | +397% | +12.7% | -34% | 0.73 | +3.4% | 16/20 |
| 1 | monthly: top 30 12-1 momentum, top 500, month | OOS | +49% | +31.7% | -62% | 0.75 | +478% | +11.8% | -11% | 0.87 | +2.7% | 17/20 |
| 2 | monthly: top 30 6-1 momentum, top 500, month | IS | -19% | -2.5% | -87% | 0.24 |  | +12.7% | -34% | 0.73 | +3.4% | 0/20 |
| 2 | monthly: top 30 6-1 momentum, top 500, month | OOS | +32% | +20.9% | -53% | 0.63 | +478% | +11.8% | -11% | 0.87 | +2.7% | 17/20 |
| 3 | monthly: top 10 12-1 momentum, top 500, month | IS | +83% | +7.4% | -73% | 0.40 | +397% | +12.7% | -34% | 0.73 | +3.4% | 16/20 |
| 3 | monthly: top 10 12-1 momentum, top 500, month | OOS | +49% | +31.7% | -62% | 0.75 | +478% | +11.8% | -11% | 0.87 | +2.7% | 17/20 |
| 4 | pullback: RSI2<5 above 200d, top 500, rsi70 | IS | +36% | +3.7% | -63% | 0.27 | +196% | +12.7% | -34% | 0.73 | -0.3% | 15/20 |
| 4 | pullback: RSI2<5 above 200d, top 500, rsi70 | OOS | -33% | -24.2% | -42% | -0.90 |  | +11.8% | -11% | 0.87 | -1.1% | 1/20 |
| 5 | drop: 5-day drop 15%+ above 200d, top 100, t3 | IS | +13% | +1.4% | -39% | 0.18 | +839% | +12.7% | -34% | 0.73 | -0.7% | 17/20 |
| 5 | drop: 5-day drop 15%+ above 200d, top 100, t3 | OOS | +53% | +34.2% | -25% | 0.91 | +224% | +11.8% | -11% | 0.87 | +1.9% | 20/20 |

Average excess per trade by year (all trades of the rule, before slot limits):

| # | Variant | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | monthly: top 30 12-1 momentum, top 500, month | +0.03% | -0.33% | +0.07% | +3.17% | -0.89% | +1.54% | +0.80% | +2.45% | +2.79% | +0.60% |
| 2 | monthly: top 30 6-1 momentum, top 500, month | +0.92% | +0.42% | +0.22% | +3.17% | -0.47% | +1.89% | +0.81% | +1.20% | +1.90% | -0.43% |
| 3 | monthly: top 10 12-1 momentum, top 500, month | -0.13% | -1.19% | -0.49% | +6.16% | -0.48% | +1.66% | +0.60% | +3.06% | +3.98% | +0.07% |
| 4 | pullback: RSI2<5 above 200d, top 500, rsi70 | +0.09% | +0.01% | -0.01% | +0.52% | +0.20% | -0.45% | +0.15% | -0.12% | -0.17% | -0.01% |
| 5 | drop: 5-day drop 15%+ above 200d, top 100, t3 | +0.76% | -0.79% | +1.35% | -0.26% | -0.95% | -2.34% | -0.22% | +1.19% | +0.51% | +0.92% |

## 5. Index ETF timing (100% in or out, open to open, same costs) vs buy and hold

t compares the average day held with the average of all days.

| ETF | Rule | Period | Time in market | CAGR | Max DD | Sharpe | Buy & hold CAGR | B&H max DD | B&H Sharpe | Avg day held | Avg day | t |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SPY | RSI2<10 above 200d, out when above 5-day | IS | 11% | +1.6% | -18% | 0.28 | +12.6% | -32% | 0.75 | +0.110% | +0.054% | +0.7 |
| SPY | RSI2<10 above 200d, out when above 5-day | OOS | 15% | +2.0% | -4% | 0.35 | +11.7% | -10% | 0.91 | +0.110% | +0.047% | +0.4 |
| SPY | RSI2<10, out when above 5-day | IS | 16% | +0.4% | -34% | 0.09 | +12.6% | -32% | 0.75 | +0.070% | +0.054% | +0.2 |
| SPY | RSI2<10, out when above 5-day | OOS | 17% | +2.7% | -4% | 0.42 | +11.7% | -10% | 0.91 | +0.121% | +0.047% | +0.5 |
| SPY | turn of month (last day to 3rd day) | IS | 19% | +1.9% | -12% | 0.28 | +12.6% | -32% | 0.75 | +0.084% | +0.054% | +0.5 |
| SPY | turn of month (last day to 3rd day) | OOS | 20% | +6.3% | -4% | 1.11 | +11.7% | -10% | 0.91 | +0.164% | +0.047% | +1.2 |
| SPY | above 200-day average | IS | 80% | +7.7% | -23% | 0.66 | +12.6% | -32% | 0.75 | +0.043% | +0.054% | -0.5 |
| SPY | above 200-day average | OOS | 94% | +9.5% | -7% | 0.83 | +11.7% | -10% | 0.91 | +0.042% | +0.047% | -0.1 |
| QQQ | RSI2<10 above 200d, out when above 5-day | IS | 12% | +2.7% | -15% | 0.38 | +19.8% | -37% | 0.91 | +0.142% | +0.082% | +0.7 |
| QQQ | RSI2<10 above 200d, out when above 5-day | OOS | 16% | +0.1% | -7% | 0.05 | +11.9% | -19% | 0.67 | +0.052% | +0.052% | -0.0 |
| QQQ | RSI2<10, out when above 5-day | IS | 16% | +2.8% | -21% | 0.28 | +19.8% | -37% | 0.91 | +0.129% | +0.082% | +0.4 |
| QQQ | RSI2<10, out when above 5-day | OOS | 19% | -1.7% | -9% | -0.11 | +11.9% | -19% | 0.67 | +0.017% | +0.052% | -0.2 |
| QQQ | turn of month (last day to 3rd day) | IS | 19% | +2.8% | -15% | 0.32 | +19.8% | -37% | 0.91 | +0.106% | +0.082% | +0.3 |
| QQQ | turn of month (last day to 3rd day) | OOS | 20% | +3.5% | -6% | 0.44 | +11.9% | -19% | 0.67 | +0.114% | +0.052% | +0.4 |
| QQQ | above 200-day average | IS | 81% | +17.5% | -23% | 1.03 | +19.8% | -37% | 0.91 | +0.088% | +0.082% | +0.2 |
| QQQ | above 200-day average | OOS | 91% | +10.0% | -15% | 0.64 | +11.9% | -19% | 0.67 | +0.049% | +0.052% | -0.1 |
| IWM | RSI2<10 above 200d, out when above 5-day | IS | 10% | -0.5% | -25% | -0.03 | +5.5% | -42% | 0.34 | +0.029% | +0.032% | -0.0 |
| IWM | RSI2<10 above 200d, out when above 5-day | OOS | 13% | +11.7% | -3% | 1.63 | +17.9% | -13% | 0.96 | +0.404% | +0.073% | +1.9 |
| IWM | RSI2<10, out when above 5-day | IS | 18% | -1.6% | -40% | -0.05 | +5.5% | -42% | 0.34 | +0.021% | +0.032% | -0.1 |
| IWM | RSI2<10, out when above 5-day | OOS | 16% | +12.7% | -3% | 1.50 | +17.9% | -13% | 0.96 | +0.367% | +0.073% | +1.7 |
| IWM | turn of month (last day to 3rd day) | IS | 19% | -1.7% | -26% | -0.10 | +5.5% | -42% | 0.34 | +0.014% | +0.032% | -0.2 |
| IWM | turn of month (last day to 3rd day) | OOS | 20% | +11.9% | -4% | 1.40 | +17.9% | -13% | 0.96 | +0.272% | +0.073% | +1.5 |
| IWM | above 200-day average | IS | 64% | +2.5% | -31% | 0.24 | +5.5% | -42% | 0.34 | +0.026% | +0.032% | -0.2 |
| IWM | above 200-day average | OOS | 92% | +11.3% | -13% | 0.69 | +17.9% | -13% | 0.96 | +0.056% | +0.073% | -0.3 |
| DIA | RSI2<10 above 200d, out when above 5-day | IS | 13% | +1.6% | -15% | 0.27 | +9.8% | -36% | 0.62 | +0.097% | +0.043% | +0.8 |
| DIA | RSI2<10 above 200d, out when above 5-day | OOS | 15% | +3.9% | -4% | 0.69 | +10.1% | -10% | 0.79 | +0.152% | +0.042% | +0.9 |
| DIA | RSI2<10, out when above 5-day | IS | 17% | -0.0% | -32% | 0.05 | +9.8% | -36% | 0.62 | +0.054% | +0.043% | +0.1 |
| DIA | RSI2<10, out when above 5-day | OOS | 17% | +4.5% | -4% | 0.70 | +10.1% | -10% | 0.79 | +0.154% | +0.042% | +0.9 |
| DIA | turn of month (last day to 3rd day) | IS | 19% | +1.4% | -14% | 0.22 | +9.8% | -36% | 0.62 | +0.072% | +0.043% | +0.5 |
| DIA | turn of month (last day to 3rd day) | OOS | 20% | +11.4% | -2% | 1.91 | +10.1% | -10% | 0.79 | +0.259% | +0.042% | +2.3 |
| DIA | above 200-day average | IS | 80% | +4.6% | -19% | 0.44 | +9.8% | -36% | 0.62 | +0.029% | +0.043% | -0.7 |
| DIA | above 200-day average | OOS | 93% | +6.7% | -9% | 0.59 | +10.1% | -10% | 0.79 | +0.032% | +0.042% | -0.2 |

## 6. The earlier studies' split (pick on 2024-02 to 2025-06), for comparison

| Family | Variant | List | Exit | 2024-02..2025-06 trades | excess | t | OOS trades | OOS excess | OOS t |
|---|---|---|---|---|---|---|---|---|---|
| drop | 5-day drop 15%+ above 200d | top 100 | sma5 | 228 | +2.14% | +3.1 | 528 | +0.59% | -0.0 |
| drop | 5-day drop 10%+ above 200d | top 100 | sma5 | 672 | +1.02% | +2.7 | 1282 | +0.62% | +1.0 |
| drop | 5-day drop 10%+ above 200d | top 100 | t3 | 672 | +0.76% | +2.3 | 1282 | +0.67% | +1.5 |
| drop | 5-day drop 10%+ above 200d | top 100 | t5 | 672 | +0.95% | +2.2 | 1282 | +0.98% | +2.0 |
| monthly | top 30 12-1 momentum | top 500 | month | 510 | +2.09% | +2.0 | 480 | +1.26% | +0.7 |
| drop | 5-day drop 10%+ above 200d | top 500 | sma5 | 2229 | +0.43% | +1.9 | 4141 | -0.06% | +1.0 |
| pullback | RSI2<5 above 200d | top 100 | t5 | 993 | +0.12% | +1.9 | 1010 | +0.28% | +0.7 |
| drop | 5-day drop 5%+ above 200d | top 100 | sma5 | 2222 | +0.25% | +1.8 | 3448 | +0.17% | +0.2 |
| drop | 5-day drop 10%+ | top 100 | sma5 | 1485 | +0.49% | +1.8 | 2518 | +0.13% | +0.3 |
| drop | 5-day drop 15%+ | top 100 | sma5 | 539 | +0.89% | +1.7 | 1055 | +0.25% | +0.0 |

## Limits

- Prices are split-adjusted but not dividend-adjusted (holding stocks and SPY both miss dividends).
- Delisted names come from Alpaca's inactive asset list; some old delistings have no bars, so a little survivorship is left.
- Days where a close jumps x3 or /3 are treated as bad data; trades through them are dropped.
- Fills are at the official open or close; real fills, mostly for top-1000 names, can be a bit worse than the 0.15% cost.
- Long only, as the project requires.

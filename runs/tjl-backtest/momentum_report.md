# Momentum as a 30-stock account vs SPY

Daily bars 2016-01-04 to 2026-12-08. At each month's last close, rank that day's most liquid stocks (top 500 or 1000 by 20-day dollar volume, close >= $10) by their return from 12 (or 6) months ago to 1 month ago; at the next open hold the best N in equal parts, selling what dropped out. Costs 0.15% a round trip on each change (a stock kept costs nothing). Prices are not dividend-adjusted, for SPY either (SPY's ~1.5% a year in dividends is missing on both sides, a little more than momentum stocks pay). Random = N random stocks of the same list each month, same rules but with no costs at all (they would otherwise lose on turnover alone; median of 20 tries, and how many of them momentum beat).

## 1. Results by period

| Rule | Period | Return | CAGR | Max drawdown | Sharpe | Worst month | SPY CAGR | SPY max DD | SPY Sharpe | Random CAGR (median) | Beat random |
|---|---|---|---|---|---|---|---|---|---|---|---|
| top 30 by 12-1 momentum, top-500 list | 2017-01 to 2025-06 (picked on) | +277% | +17.0% | -59% | 0.61 | -18% | +12.7% | -34% | 0.73 | +8.8% | 20/20 |
| top 30 by 12-1 momentum, top-500 list | 2025-07 on (not seen) | +25% | +16.9% | -53% | 0.56 | -24% | +11.8% | -11% | 0.87 | +8.9% | 16/20 |
| top 30 by 12-1 momentum, top-500 list | Whole 2017 on | +372% | +17.0% | -59% | 0.59 | -24% | +12.5% | -34% | 0.75 | +8.7% | 20/20 |
| top 30 by 12-1 momentum, top-500 list, only when SPY above 200-day | 2017-01 to 2025-06 (picked on) | +59% | +5.6% | -63% | 0.33 | -18% | +12.7% | -34% | 0.73 | +4.0% | 18/20 |
| top 30 by 12-1 momentum, top-500 list, only when SPY above 200-day | 2025-07 on (not seen) | -2% | -1.3% | -53% | 0.28 | -24% | +11.8% | -11% | 0.87 | +1.8% | 6/20 |
| top 30 by 12-1 momentum, top-500 list, only when SPY above 200-day | Whole 2017 on | +56% | +4.6% | -63% | 0.31 | -24% | +12.5% | -34% | 0.75 | +3.7% | 13/20 |
| top 50 by 12-1 momentum, top-500 list | 2017-01 to 2025-06 (picked on) | +295% | +17.6% | -50% | 0.67 | -17% | +12.7% | -34% | 0.73 | +9.3% | 20/20 |
| top 50 by 12-1 momentum, top-500 list | 2025-07 on (not seen) | +12% | +8.2% | -51% | 0.42 | -27% | +11.8% | -11% | 0.87 | +7.6% | 11/20 |
| top 50 by 12-1 momentum, top-500 list | Whole 2017 on | +343% | +16.2% | -51% | 0.60 | -27% | +12.5% | -34% | 0.75 | +9.1% | 20/20 |
| top 50 by 12-1 momentum, top-500 list, only when SPY above 200-day | 2017-01 to 2025-06 (picked on) | +80% | +7.2% | -55% | 0.39 | -15% | +12.7% | -34% | 0.73 | +4.0% | 20/20 |
| top 50 by 12-1 momentum, top-500 list, only when SPY above 200-day | 2025-07 on (not seen) | -9% | -6.1% | -51% | 0.16 | -27% | +11.8% | -11% | 0.87 | +2.6% | 2/20 |
| top 50 by 12-1 momentum, top-500 list, only when SPY above 200-day | Whole 2017 on | +64% | +5.1% | -55% | 0.32 | -27% | +12.5% | -34% | 0.75 | +4.3% | 15/20 |
| top 30 by 6-1 momentum, top-500 list | 2017-01 to 2025-06 (picked on) | +246% | +15.8% | -57% | 0.59 | -18% | +12.7% | -34% | 0.73 | +8.8% | 20/20 |
| top 30 by 6-1 momentum, top-500 list | 2025-07 on (not seen) | +19% | +12.7% | -49% | 0.50 | -31% | +11.8% | -11% | 0.87 | +8.9% | 14/20 |
| top 30 by 6-1 momentum, top-500 list | Whole 2017 on | +312% | +15.4% | -57% | 0.56 | -31% | +12.5% | -34% | 0.75 | +8.7% | 20/20 |
| top 30 by 6-1 momentum, top-500 list, only when SPY above 200-day | 2017-01 to 2025-06 (picked on) | +33% | +3.4% | -61% | 0.26 | -18% | +12.7% | -34% | 0.73 | +4.0% | 7/20 |
| top 30 by 6-1 momentum, top-500 list, only when SPY above 200-day | 2025-07 on (not seen) | -0% | -0.2% | -49% | 0.27 | -31% | +11.8% | -11% | 0.87 | +1.8% | 7/20 |
| top 30 by 6-1 momentum, top-500 list, only when SPY above 200-day | Whole 2017 on | +32% | +2.9% | -63% | 0.26 | -31% | +12.5% | -34% | 0.75 | +3.7% | 6/20 |
| top 50 by 6-1 momentum, top-500 list | 2017-01 to 2025-06 (picked on) | +212% | +14.4% | -47% | 0.59 | -18% | +12.7% | -34% | 0.73 | +9.3% | 20/20 |
| top 50 by 6-1 momentum, top-500 list | 2025-07 on (not seen) | +10% | +6.7% | -46% | 0.38 | -30% | +11.8% | -11% | 0.87 | +7.6% | 8/20 |
| top 50 by 6-1 momentum, top-500 list | Whole 2017 on | +242% | +13.2% | -47% | 0.54 | -30% | +12.5% | -34% | 0.75 | +9.1% | 20/20 |
| top 50 by 6-1 momentum, top-500 list, only when SPY above 200-day | 2017-01 to 2025-06 (picked on) | +48% | +4.7% | -50% | 0.31 | -16% | +12.7% | -34% | 0.73 | +4.0% | 13/20 |
| top 50 by 6-1 momentum, top-500 list, only when SPY above 200-day | 2025-07 on (not seen) | -5% | -3.4% | -46% | 0.17 | -30% | +11.8% | -11% | 0.87 | +2.6% | 2/20 |
| top 50 by 6-1 momentum, top-500 list, only when SPY above 200-day | Whole 2017 on | +41% | +3.5% | -53% | 0.27 | -30% | +12.5% | -34% | 0.75 | +4.3% | 8/20 |
| top 30 by 12-1 momentum, top-1000 list | 2017-01 to 2025-06 (picked on) | +154% | +11.6% | -64% | 0.48 | -21% | +12.7% | -34% | 0.73 | +7.3% | 19/20 |
| top 30 by 12-1 momentum, top-1000 list | 2025-07 on (not seen) | +24% | +16.0% | -45% | 0.55 | -22% | +11.8% | -11% | 0.87 | +11.0% | 14/20 |
| top 30 by 12-1 momentum, top-1000 list | Whole 2017 on | +215% | +12.3% | -64% | 0.49 | -22% | +12.5% | -34% | 0.75 | +7.9% | 19/20 |
| top 30 by 12-1 momentum, top-1000 list, only when SPY above 200-day | 2017-01 to 2025-06 (picked on) | +30% | +3.1% | -68% | 0.26 | -20% | +12.7% | -34% | 0.73 | +3.0% | 11/20 |
| top 30 by 12-1 momentum, top-1000 list, only when SPY above 200-day | 2025-07 on (not seen) | -6% | -3.9% | -46% | 0.23 | -22% | +11.8% | -11% | 0.87 | +3.9% | 3/20 |
| top 30 by 12-1 momentum, top-1000 list, only when SPY above 200-day | Whole 2017 on | +22% | +2.1% | -68% | 0.24 | -22% | +12.5% | -34% | 0.75 | +3.5% | 6/20 |
| top 50 by 12-1 momentum, top-1000 list | 2017-01 to 2025-06 (picked on) | +199% | +13.8% | -61% | 0.54 | -18% | +12.7% | -34% | 0.73 | +7.6% | 20/20 |
| top 50 by 12-1 momentum, top-1000 list | 2025-07 on (not seen) | +35% | +23.0% | -44% | 0.66 | -21% | +11.8% | -11% | 0.87 | +11.1% | 20/20 |
| top 50 by 12-1 momentum, top-1000 list | Whole 2017 on | +303% | +15.1% | -61% | 0.56 | -21% | +12.5% | -34% | 0.75 | +8.1% | 20/20 |
| top 50 by 12-1 momentum, top-1000 list, only when SPY above 200-day | 2017-01 to 2025-06 (picked on) | +49% | +4.8% | -64% | 0.31 | -17% | +12.7% | -34% | 0.73 | +3.4% | 19/20 |
| top 50 by 12-1 momentum, top-1000 list, only when SPY above 200-day | 2025-07 on (not seen) | +8% | +5.4% | -44% | 0.37 | -21% | +11.8% | -11% | 0.87 | +5.4% | 10/20 |
| top 50 by 12-1 momentum, top-1000 list, only when SPY above 200-day | Whole 2017 on | +60% | +4.9% | -64% | 0.31 | -21% | +12.5% | -34% | 0.75 | +3.7% | 19/20 |
| top 30 by 6-1 momentum, top-1000 list | 2017-01 to 2025-06 (picked on) | +69% | +6.4% | -71% | 0.35 | -22% | +12.7% | -34% | 0.73 | +7.3% | 7/20 |
| top 30 by 6-1 momentum, top-1000 list | 2025-07 on (not seen) | +32% | +21.3% | -43% | 0.63 | -30% | +11.8% | -11% | 0.87 | +11.0% | 19/20 |
| top 30 by 6-1 momentum, top-1000 list | Whole 2017 on | +123% | +8.4% | -71% | 0.40 | -30% | +12.5% | -34% | 0.75 | +7.9% | 12/20 |
| top 30 by 6-1 momentum, top-1000 list, only when SPY above 200-day | 2017-01 to 2025-06 (picked on) | -10% | -1.3% | -75% | 0.13 | -22% | +12.7% | -34% | 0.73 | +3.0% | 1/20 |
| top 30 by 6-1 momentum, top-1000 list, only when SPY above 200-day | 2025-07 on (not seen) | +6% | +3.8% | -43% | 0.34 | -30% | +11.8% | -11% | 0.87 | +3.9% | 10/20 |
| top 30 by 6-1 momentum, top-1000 list, only when SPY above 200-day | Whole 2017 on | -5% | -0.6% | -76% | 0.17 | -30% | +12.5% | -34% | 0.75 | +3.5% | 1/20 |
| top 50 by 6-1 momentum, top-1000 list | 2017-01 to 2025-06 (picked on) | +88% | +7.7% | -62% | 0.39 | -21% | +12.7% | -34% | 0.73 | +7.6% | 11/20 |
| top 50 by 6-1 momentum, top-1000 list | 2025-07 on (not seen) | +20% | +13.7% | -43% | 0.51 | -28% | +11.8% | -11% | 0.87 | +11.1% | 15/20 |
| top 50 by 6-1 momentum, top-1000 list | Whole 2017 on | +126% | +8.6% | -62% | 0.41 | -28% | +12.5% | -34% | 0.75 | +8.1% | 15/20 |
| top 50 by 6-1 momentum, top-1000 list, only when SPY above 200-day | 2017-01 to 2025-06 (picked on) | +6% | +0.6% | -66% | 0.17 | -18% | +12.7% | -34% | 0.73 | +3.4% | 1/20 |
| top 50 by 6-1 momentum, top-1000 list, only when SPY above 200-day | 2025-07 on (not seen) | +1% | +0.5% | -43% | 0.25 | -28% | +11.8% | -11% | 0.87 | +5.4% | 3/20 |
| top 50 by 6-1 momentum, top-1000 list, only when SPY above 200-day | Whole 2017 on | +6% | +0.6% | -66% | 0.18 | -28% | +12.5% | -34% | 0.75 | +3.7% | 0/20 |

## 2. Calendar-year returns

| Rule | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|
| SPY | +19% | -6% | +29% | +16% | +27% | -19% | +24% | +23% | +16% | +6% |
| top 30 by 12-1 momentum, top-500 list | +10% | -16% | +30% | +89% | -10% | -15% | +22% | +46% | +45% | +6% |
| top 30 by 12-1 momentum, top-500 list, only when SPY above 200-day | +10% | -5% | -3% | +71% | -10% | -26% | +1% | +46% | +12% | -17% |
| top 50 by 12-1 momentum, top-500 list | +8% | -12% | +25% | +91% | -5% | -9% | +21% | +39% | +41% | -5% |
| top 50 by 12-1 momentum, top-500 list, only when SPY above 200-day | +8% | -2% | -1% | +70% | -5% | -22% | -0% | +39% | +16% | -22% |
| top 30 by 6-1 momentum, top-500 list | +27% | -9% | +32% | +102% | -14% | -11% | +26% | +21% | +26% | -9% |
| top 30 by 6-1 momentum, top-500 list, only when SPY above 200-day | +27% | +1% | -0% | +67% | -14% | -22% | -3% | +21% | +2% | -24% |
| top 50 by 6-1 momentum, top-500 list | +22% | -9% | +24% | +83% | -2% | -16% | +26% | +18% | +25% | -11% |
| top 50 by 6-1 momentum, top-500 list, only when SPY above 200-day | +22% | -2% | -1% | +66% | -2% | -23% | -0% | +18% | +5% | -23% |
| top 30 by 12-1 momentum, top-1000 list | +11% | -20% | +34% | +90% | -22% | -10% | +15% | +36% | +11% | +14% |
| top 30 by 12-1 momentum, top-1000 list, only when SPY above 200-day | +11% | -3% | -2% | +69% | -22% | -19% | -2% | +36% | -6% | -13% |
| top 50 by 12-1 momentum, top-1000 list | +18% | -17% | +34% | +79% | -16% | -10% | +16% | +38% | +23% | +16% |
| top 50 by 12-1 momentum, top-1000 list, only when SPY above 200-day | +18% | -4% | -1% | +67% | -16% | -23% | -3% | +38% | +6% | -7% |
| top 30 by 6-1 momentum, top-1000 list | +18% | -7% | +34% | +87% | -24% | -18% | +17% | +12% | -11% | +12% |
| top 30 by 6-1 momentum, top-1000 list, only when SPY above 200-day | +18% | +6% | +3% | +68% | -24% | -24% | -6% | +12% | -20% | -11% |
| top 50 by 6-1 momentum, top-1000 list | +15% | -9% | +30% | +64% | -17% | -18% | +14% | +21% | +11% | -3% |
| top 50 by 6-1 momentum, top-1000 list, only when SPY above 200-day | +15% | +5% | +2% | +56% | -17% | -26% | -6% | +21% | -3% | -19% |


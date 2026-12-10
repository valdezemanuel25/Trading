# Earnings-drift study: buying after strong earnings reports

Daily bars 2016-01-04 to 2026-12-08. Earnings dates from SEC 8-K item 2.02 filings, surprise (SUE) from the SEC's XBRL EPS, both free (see tjlbt/earnings.py). In sample (IS, used to pick) = 2017-01-03 to 2025-06-30; out of sample (OOS, only looked at) = 2025-07-01 on. Entry at the next open after the report day's close (or 3 days later for 'wait'); costs 0.15% a round trip. 780 variants tried, all of them in the CSV.

**Excess** = the trade's return minus the average stock of the same list and volatility fifth over the same days: what the rule adds beyond 'be in the market and take this much risk'. t is on monthly averages; with hundreds of variants several clear 2 in sample by luck. 'losers (check)' buys the worst reports: if the drift is real they should trail, so a negative excess there is expected.

## 0. Data coverage

2015 symbols linked to an EDGAR company (of 3136 with a candidate link; the rest failed the volume check), 72081 reports. Median volume on the report day: 2.2x normal.

| Year | Reports | Top-1000 stocks with 3+ reports that year | Reports with a SUE | Median volume x |
|---|---|---|---|---|
| 2016 | 5299 | 69% | 84% | 2.3 |
| 2017 | 5560 | 66% | 83% | 2.4 |
| 2018 | 5842 | 66% | 82% | 2.4 |
| 2019 | 6100 | 67% | 82% | 2.3 |
| 2020 | 6430 | 64% | 81% | 1.8 |
| 2021 | 6760 | 64% | 77% | 1.7 |
| 2022 | 6903 | 68% | 80% | 1.9 |
| 2023 | 7037 | 72% | 89% | 2.3 |
| 2024 | 7187 | 70% | 93% | 2.5 |
| 2025 | 7405 | 67% | 93% | 2.4 |
| 2026 | 7558 | 70% | 92% | 2.3 |

## 1. Each family

| Family | Variants | IS excess > 0 | IS t >= 2 | of those, OOS excess > 0 | Median IS excess | Median OOS excess |
|---|---|---|---|---|---|---|
| all reports | 10 | 2 | 0 | 0 | -0.10% | -0.12% |
| reaction | 320 | 192 | 2 | 1 | +0.06% | -0.07% |
| gap | 240 | 189 | 8 | 6 | +0.18% | +0.27% |
| SUE | 120 | 114 | 8 | 4 | +0.46% | -0.40% |
| combo | 40 | 37 | 1 | 0 | +0.60% | -0.57% |
| losers (check) | 20 | 0 | 0 | 0 | -0.33% | +0.24% |
| random | 30 | 1 | 0 | 0 | -0.15% | -0.08% |

## 2. The drift itself: average excess by hold, top-1000 list

| Group | IS 5d | IS 10d | IS 20d | IS 40d | IS 60d | OOS 5d | OOS 10d | OOS 20d | OOS 40d | OOS 60d |
|---|---|---|---|---|---|---|---|---|---|---|
| all reports: every report | -0.10% (t -1.2) | -0.13% (t -1.5) | -0.14% (t -1.7) | -0.12% (t -0.6) | +0.05% (t +1.1) | -0.00% (t +1.0) | -0.07% (t -0.7) | -0.19% (t -0.5) | -0.48% (t +0.2) | -0.29% (t +0.3) |
| reaction: day 4%+ over SPY | -0.05% (t -0.4) | +0.16% (t +1.2) | +0.14% (t +0.3) | +0.09% (t -0.1) | +0.39% (t +1.1) | -0.18% (t -0.8) | -0.37% (t -1.5) | -0.60% (t -1.9) | -0.46% (t +0.3) | -0.60% (t +0.1) |
| reaction: day 10%+ over SPY | +0.09% (t +0.1) | +0.33% (t +0.3) | +0.23% (t +0.0) | +0.19% (t +0.3) | +0.64% (t +1.0) | -0.36% (t -0.8) | -0.12% (t -0.1) | +0.14% (t -0.6) | +0.71% (t +0.5) | +1.07% (t +1.2) |
| SUE: SUE 2+ | +0.01% (t -0.6) | +0.15% (t -0.1) | +0.57% (t -0.0) | +0.49% (t +0.3) | +0.63% (t +1.4) | -0.60% (t -1.8) | -0.62% (t -0.8) | -0.77% (t -0.4) | -0.43% (t +0.4) | -0.30% (t +0.8) |
| SUE: SUE 3+ | -0.02% (t -0.3) | +0.12% (t +0.9) | +0.58% (t +1.2) | +0.66% (t +1.9) | +1.03% (t +2.1) | -1.02% (t -2.3) | -1.39% (t -1.8) | -1.33% (t -1.3) | -0.78% (t -0.7) | -1.14% (t -0.0) |
| losers (check): day 4%+ under SPY | -0.13% (t -0.7) | -0.35% (t -2.0) | -0.43% (t -2.2) | -0.43% (t -0.7) | -0.14% (t +0.8) | +0.25% (t +1.3) | +0.32% (t +0.4) | +0.15% (t +0.1) | -0.57% (t +0.2) | -0.34% (t +0.1) |
| losers (check): SUE -2 or worse | -0.28% (t -1.5) | -0.45% (t -1.4) | -0.40% (t -1.2) | -0.55% (t -1.0) | -0.76% (t -0.7) | +0.43% (t -0.0) | +0.45% (t +0.0) | +0.05% (t -0.5) | +0.79% (t -0.5) | -1.14% (t -1.0) |
| random: random stocks, as many as reports, seed 1 | -0.17% (t -4.5) | -0.16% (t -3.6) | -0.22% (t -2.9) | -0.23% (t -1.9) | -0.27% (t -2.4) | -0.19% (t -2.1) | -0.03% (t -0.4) | -0.19% (t -0.7) | -0.49% (t -0.2) | -0.21% (t -0.2) |

## 3. Best 20 in-sample picks (IS t on excess; 300+ IS trades; at most 4 per family), then out of sample

| # | Family | Variant | List | Exit | IS trades | IS win | IS avg | IS excess | IS t | IS hold (days) | OOS trades | OOS win | OOS avg | OOS excess | OOS t | OOS hold (days) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | SUE | SUE 1+ and day up vs SPY | top 1000 | t60 | 2975 | 59% | +2.94% | +0.97% | +3.1 | 60 | 510 | 50% | +1.60% | -0.45% | -0.2 | 60 |
| 2 | gap | gap 8%+ held vol 2x | top 500 | t60 | 512 | 57% | +4.72% | +2.37% | +2.7 | 60 | 125 | 58% | +7.78% | +4.93% | +0.6 | 60 |
| 3 | gap | gap 8%+ held | top 500 | t60 | 535 | 58% | +4.84% | +2.27% | +2.6 | 60 | 134 | 54% | +6.24% | +3.77% | +0.4 | 60 |
| 4 | SUE | SUE 3+ above 200d | top 1000 | t60 | 820 | 57% | +2.68% | +1.22% | +2.4 | 60 | 149 | 44% | +1.42% | +0.69% | +1.2 | 60 |
| 5 | SUE | SUE 1+ | top 500 | t60 | 2969 | 58% | +3.44% | +1.10% | +2.4 | 60 | 564 | 48% | +2.16% | +0.36% | +1.3 | 60 |
| 6 | gap | gap 8%+ held | top 500 | t10 | 535 | 53% | +0.83% | +0.98% | +2.3 | 10 | 148 | 42% | -0.26% | -0.52% | +0.2 | 10 |
| 7 | gap | gap 8%+ held above 200d | top 500 | t60 | 433 | 58% | +5.00% | +2.47% | +2.3 | 60 | 111 | 56% | +7.39% | +5.30% | +0.8 | 60 |
| 8 | SUE | SUE 3+ and day up vs SPY above 200d | top 1000 | t60 | 543 | 59% | +2.68% | +1.21% | +2.3 | 60 | 89 | 44% | +1.23% | +0.02% | +0.3 | 60 |
| 9 | reaction | day 6%+ over SPY | top 500 | t60 | 2026 | 58% | +3.64% | +0.94% | +2.3 | 60 | 408 | 49% | +2.82% | +0.14% | +0.8 | 60 |
| 10 | reaction | day 2%+ over SPY | top 500 | t60 | 4877 | 58% | +2.92% | +0.57% | +2.0 | 60 | 790 | 49% | +1.67% | -0.94% | -0.5 | 60 |
| 11 | reaction | day 6%+ over SPY | top 1000 | t10 | 4086 | 53% | +0.56% | +0.31% | +1.8 | 10 | 970 | 45% | -0.50% | -0.21% | -0.5 | 10 |
| 12 | reaction | day 6%+ over SPY above 200d | top 500 | t60 | 1544 | 58% | +3.43% | +1.11% | +1.7 | 60 | 333 | 50% | +3.07% | +0.95% | +1.2 | 60 |
| 13 | combo | SUE 2+ and day 4%+ over SPY, vol 2x | top 1000 | t10 | 539 | 57% | +1.10% | +0.77% | +1.6 | 10 | 156 | 36% | -2.11% | -1.70% | -0.6 | 10 |
| 14 | combo | SUE 2+ and day 4%+ over SPY, vol 2x wait 2 days | top 1000 | t5 | 557 | 52% | +0.37% | +0.34% | +1.5 | 5 | 161 | 36% | -1.37% | -0.74% | -0.7 | 5 |
| 15 | combo | SUE 2+ and day 4%+ over SPY, vol 2x wait 2 days | top 1000 | t10 | 557 | 58% | +0.96% | +0.56% | +1.5 | 10 | 160 | 37% | -1.84% | -1.14% | -0.2 | 10 |
| 16 | combo | SUE 2+ and day 4%+ over SPY, vol 2x wait 2 days | top 1000 | t20 | 557 | 61% | +1.54% | +1.19% | +1.3 | 20 | 159 | 43% | -1.13% | -1.41% | -0.3 | 20 |
| 17 | all reports | every report | top 1000 | t60 | 25637 | 56% | +2.23% | +0.05% | +1.1 | 60 | 3849 | 51% | +2.33% | -0.29% | +0.3 | 60 |
| 18 | all reports | every report | top 500 | t60 | 13632 | 57% | +2.56% | +0.05% | +1.0 | 60 | 2081 | 50% | +2.39% | -0.12% | +0.5 | 60 |
| 19 | all reports | every report | top 500 | t5 | 13635 | 51% | +0.15% | -0.07% | -0.3 | 5 | 2462 | 50% | +0.24% | -0.00% | +1.0 | 5 |
| 20 | all reports | every report | top 500 | t40 | 13634 | 54% | +0.86% | -0.10% | -0.3 | 40 | 2105 | 49% | +1.39% | -0.44% | +0.0 | 40 |

## 4. Chance: real rules vs random picks

| Group | Variants (300+ IS trades) | IS excess > 0 | IS t >= 2 | of those, OOS excess > 0 | of those, OOS t >= 2 |
|---|---|---|---|---|---|
| Real rules | 715 | 519 | 18 | 11 | 0 |
| Random picks | 30 | 1 | 0 | 0 | 0 |

## 5. The top 5 picks as a real account: 10 equal slots, best signal first, vs SPY and random picks

Random = the same list, exit and slots, but random stocks on the same days (20 tries; median, and how many of the 20 the rule beat). Best 10 days = share of the period's profit made on its 10 best days.

| # | Variant | Period | Return | CAGR | Max drawdown | Sharpe | Best 10 days | SPY CAGR | SPY max DD | SPY Sharpe | Random CAGR (median) | Beat random |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | SUE: SUE 1+ and day up vs SPY, top 1000, t60 | IS | +81% | +7.3% | -43% | 0.44 | +82% | +12.7% | -34% | 0.73 | +2.6% | 19/20 |
| 1 | SUE: SUE 1+ and day up vs SPY, top 1000, t60 | OOS | -5% | -3.6% | -13% | -0.20 |  | +11.8% | -11% | 0.87 | +13.4% | 3/20 |
| 2 | gap: gap 8%+ held vol 2x, top 500, t60 | IS | +285% | +17.2% | -56% | 0.73 | +76% | +12.7% | -34% | 0.73 | +3.8% | 20/20 |
| 2 | gap: gap 8%+ held vol 2x, top 500, t60 | OOS | +30% | +19.7% | -21% | 0.87 | +164% | +11.8% | -11% | 0.87 | +10.4% | 19/20 |
| 3 | gap: gap 8%+ held, top 500, t60 | IS | +258% | +16.3% | -56% | 0.69 | +81% | +12.7% | -34% | 0.73 | +3.6% | 20/20 |
| 3 | gap: gap 8%+ held, top 500, t60 | OOS | +25% | +16.8% | -21% | 0.77 | +184% | +11.8% | -11% | 0.87 | +9.8% | 17/20 |
| 4 | SUE: SUE 3+ above 200d, top 1000, t60 | IS | +83% | +7.4% | -41% | 0.46 | +78% | +12.7% | -34% | 0.73 | +5.4% | 14/20 |
| 4 | SUE: SUE 3+ above 200d, top 1000, t60 | OOS | +17% | +11.2% | -21% | 0.64 | +252% | +11.8% | -11% | 0.87 | +10.8% | 10/20 |
| 5 | SUE: SUE 1+, top 500, t60 | IS | +204% | +14.0% | -35% | 0.74 | +54% | +12.7% | -34% | 0.73 | +4.9% | 20/20 |
| 5 | SUE: SUE 1+, top 500, t60 | OOS | +9% | +6.1% | -17% | 0.50 | +268% | +11.8% | -11% | 0.87 | +5.1% | 11/20 |

Average excess per trade by year (all trades of the rule, before slot limits):

| # | Variant | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | SUE: SUE 1+ and day up vs SPY, top 1000, t60 | +1.38% | -0.03% | +0.26% | -1.20% | +0.76% | +1.29% | +1.83% | +3.15% | -0.93% | +0.24% |
| 2 | gap: gap 8%+ held vol 2x, top 500, t60 | +8.05% | +6.58% | +3.61% | +3.98% | +1.44% | -2.89% | +1.96% | +3.23% | -1.13% | +5.38% |
| 3 | gap: gap 8%+ held, top 500, t60 | +8.05% | +6.58% | +3.63% | +3.38% | +1.09% | -3.46% | +2.55% | +3.44% | -1.14% | +3.67% |
| 4 | SUE: SUE 3+ above 200d, top 1000, t60 | +2.69% | -1.19% | +1.60% | -1.05% | +3.67% | +0.44% | +2.18% | +1.44% | +0.33% | +0.99% |
| 5 | SUE: SUE 1+, top 500, t60 | +1.76% | +0.41% | +0.10% | +0.38% | +1.59% | +1.42% | +0.87% | +1.72% | -0.30% | +1.33% |

## Limits

- No analyst estimates (not free): the surprise is EPS vs the same quarter a year earlier (SUE), plus the market's reaction. 'Beat the consensus' and SUE overlap but are not the same.
- EDGAR-to-symbol links: by ticker or exact company name, then a volume check. Companies whose name changed in ways the two sources spell differently are missed; the coverage table shows how many.
- Prices are split-adjusted, not dividend-adjusted; some old delistings have no bars (a little survivorship left).
- Fills at the official open/close with 0.15% round-trip costs; real fills right after earnings can be a bit worse.
- Long only, as the project requires (the 'losers' rows are a check of the effect, not a trade).

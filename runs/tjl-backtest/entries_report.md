# Entry-signal study: other entries, broad point-in-time stock list

716 trading days 2024-02-01 to 2026-12-08; 40138 candidate stock-days (56 a day on average, 1624 different stocks); 204796 trade rows over 11 entry families.

In-sample (IS) = before 2025-07-01, used to pick. Out-of-sample (OOS) = 2025-07-01 on, only looked at. R = net $ / $250 risk after 0.15% costs. t = t-stat on daily totals; about 2 or more is what a real effect tends to show, but with thousands of variants tried, several will clear 2 in-sample by luck.

## 1. Each entry family on its own (no filters, gap up and gap down separately, exit at close)

| Family | Gap | IS trades | IS win | IS avg | IS t | OOS trades | OOS win | OOS avg | OOS t | Median best run (OOS) |
|---|---|---|---|---|---|---|---|---|---|---|
| orb5 | up | 5370 | 35% | -0.169R | -1.8 | 7776 | 40% | -0.054R | -1.3 | +0.65R |
| orb5 | down | 5961 | 44% | +0.049R | +0.4 | 7720 | 42% | -0.001R | -0.0 | +0.73R |
| orb15 | up | 4504 | 40% | -0.146R | -1.6 | 6649 | 43% | -0.056R | -1.7 | +0.51R |
| orb15 | down | 5119 | 50% | +0.067R | +0.7 | 6635 | 45% | +0.014R | +0.2 | +0.55R |
| orb30 | up | 3719 | 43% | -0.081R | -1.2 | 5782 | 45% | -0.047R | -1.7 | +0.42R |
| orb30 | down | 4664 | 47% | -0.018R | -0.4 | 5814 | 46% | -0.008R | -0.1 | +0.42R |
| pmh10 | up | 3175 | 44% | -0.065R | -1.2 | 5086 | 45% | -0.035R | -1.4 | +0.38R |
| pmh10 | down | 2573 | 45% | -0.029R | -0.8 | 3019 | 48% | +0.003R | +0.1 | +0.34R |
| pmh935 | up | 4486 | 39% | -0.137R | -1.6 | 6669 | 43% | -0.032R | -0.8 | +0.54R |
| pmh935 | down | 2956 | 47% | +0.020R | +0.3 | 3611 | 47% | -0.004R | -0.1 | +0.43R |
| hod13 | up | 1548 | 38% | -0.137R | -2.4 | 2378 | 37% | -0.155R | -4.4 | +0.65R |
| hod13 | down | 1497 | 33% | -0.168R | -1.9 | 2376 | 44% | -0.002R | -0.0 | +0.85R |
| vwap_reclaim | up | 7390 | 36% | -0.178R | -2.0 | 10542 | 41% | -0.092R | -2.5 | +0.62R |
| vwap_reclaim | down | 7733 | 42% | -0.047R | -0.4 | 9756 | 40% | +0.003R | +0.0 | +0.66R |
| vwap_pullback | up | 872 | 20% | -0.205R | -1.7 | 1375 | 24% | -0.113R | -1.9 | +0.86R |
| vwap_pullback | down | 1054 | 28% | -0.046R | -0.5 | 1504 | 23% | -0.153R | -2.4 | +0.99R |
| first_bar | up | 2259 | 31% | -0.218R | -2.0 | 3335 | 37% | -0.075R | -1.2 | +0.71R |
| first_bar | down | 2781 | 41% | +0.002R | +0.0 | 3083 | 39% | -0.052R | -0.7 | +0.79R |
| gap_fill | up | 0 | | | | 1 | 0% | -0.295R | +0.0 | +1.28R |
| gap_fill | down | 1918 | 39% | -0.031R | -0.5 | 2637 | 44% | -0.025R | -0.8 | +0.34R |
| random | up | 8406 | 34% | -0.164R | -2.5 | 11767 | 37% | -0.096R | -3.8 | +0.40R |
| random | down | 8537 | 34% | -0.124R | -2.8 | 10759 | 37% | -0.058R | -1.3 | +0.38R |

## 2. Is the stock list the problem? Bot-like entry (pmh10, gap up, exit at close): the 75 names vs the rest

| Names | IS trades | IS win | IS avg | IS t | OOS trades | OOS win | OOS avg | OOS t |
|---|---|---|---|---|---|---|---|---|
| bot's 75 | 581 | 43% | -0.080R | -1.2 | 1041 | 47% | -0.015R | -0.4 |
| everything else | 2594 | 45% | -0.062R | -1.1 | 4045 | 45% | -0.041R | -1.6 |

## 3. The search, and what chance alone does

16896 variants built; 7344 have at least 200 in-sample trades (6549 real entries, 795 random-entry yardsticks). Many overlap (a filter that removes nothing gives the same trades), so they are not independent tries.

| Group | Variants | IS avg > 0 | IS t >= 2 | of those, OOS avg > 0 | of those, OOS t >= 2 |
|---|---|---|---|---|---|
| Real entries | 6549 | 2109 (32%) | 424 | 61 | 5 |
| Random entries (chance) | 795 | 40 (5%) | 0 | 0 | 0 |

(t in this table is per trade, for speed; the tables below use daily totals.)

## 4. Best 20 in-sample picks (at most 3 per family and direction), then out of sample

| # | Variant | IS trades | IS win | IS avg | IS t | OOS trades | OOS win | OOS avg | OOS t | OOS avg, double costs |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | orb15 | gap down | entry before 11:00 | exit 2R | 4202 | 53% | +0.189R | +1.0 | 5432 | 45% | -0.006R | -0.1 | -0.059R |
| 2 | orb15 | gap down | entry before 11:00 | exit 1R | 4202 | 58% | +0.147R | +1.1 | 5432 | 49% | -0.012R | -0.3 | -0.066R |
| 3 | orb15 | gap down | stronger than SPY, entry before 11:00 | exit 2R | 3838 | 53% | +0.179R | +1.0 | 5209 | 45% | -0.010R | -0.2 | -0.063R |
| 4 | orb30 | gap down | entry before 11:00 | exit 1R | 3493 | 56% | +0.114R | +1.0 | 4282 | 48% | -0.017R | -0.3 | -0.063R |
| 5 | orb5 | gap down | entry before 11:00 | exit 2R | 5317 | 48% | +0.142R | +0.9 | 6882 | 43% | -0.018R | -0.3 | -0.086R |
| 6 | orb30 | gap down 3-6% | entry before 11:00 | exit 1R | 2656 | 56% | +0.118R | +0.9 | 3387 | 50% | +0.010R | +0.2 | -0.040R |
| 7 | pmh935 | gap down 6-10% | entry before 11:00 | exit 1R | 399 | 64% | +0.287R | +1.3 | 347 | 44% | -0.098R | -1.1 | -0.128R |
| 8 | pmh935 | gap down 6-10% | stronger than SPY, entry before 11:00 | exit 1R | 397 | 64% | +0.288R | +1.3 | 347 | 44% | -0.098R | -1.1 | -0.128R |
| 9 | orb5 | gap down | no filter | exit 2R | 5961 | 47% | +0.109R | +0.7 | 7720 | 43% | -0.010R | -0.2 | -0.077R |
| 10 | orb5 | gap down | stronger than SPY, entry before 11:00 | exit 2R | 4809 | 48% | +0.121R | +0.8 | 6560 | 42% | -0.026R | -0.4 | -0.093R |
| 11 | orb30 | gap down | stronger than SPY, entry before 11:00 | exit 1R | 3195 | 55% | +0.088R | +0.9 | 4140 | 48% | -0.024R | -0.5 | -0.070R |
| 12 | pmh935 | gap down | entry before 11:00 | exit 1R | 2352 | 55% | +0.114R | +0.9 | 2685 | 49% | -0.014R | -0.2 | -0.054R |
| 13 | pmh10 | gap down | entry before 11:00 | exit 1R | 1809 | 53% | +0.107R | +1.0 | 1883 | 48% | -0.001R | -0.0 | -0.035R |
| 14 | pmh10 | gap down | stronger than SPY, entry before 11:00 | exit 1R | 1733 | 53% | +0.102R | +0.9 | 1875 | 48% | -0.002R | -0.0 | -0.036R |
| 15 | pmh10 | gap down 6-10% | entry before 11:00 | exit 1R | 313 | 61% | +0.200R | +1.5 | 226 | 44% | -0.061R | -0.9 | -0.085R |
| 16 | vwap_reclaim | gap down | stronger than SPY, entry before 11:00 | exit 2R | 3457 | 48% | +0.097R | +0.6 | 4396 | 41% | -0.048R | -0.7 | -0.116R |
| 17 | vwap_reclaim | gap down 6-10% | stronger than SPY, entry before 11:00 | exit 2R | 617 | 52% | +0.203R | +0.9 | 727 | 37% | -0.161R | -1.8 | -0.215R |
| 18 | vwap_reclaim | gap down | stronger than SPY | exit 2R | 4000 | 47% | +0.075R | +0.5 | 5128 | 41% | -0.053R | -0.9 | -0.119R |
| 19 | first_bar | gap down 6-10% | SPY above 200-day | exit close | 399 | 50% | +0.242R | +0.7 | 454 | 37% | -0.127R | -1.1 | -0.182R |
| 20 | first_bar | gap down 6-10% | SPY above 200-day, entry before 11:00 | exit close | 399 | 50% | +0.242R | +0.7 | 454 | 37% | -0.127R | -1.1 | -0.182R |

## 5. The top 5 picks traded the bot's way (max 2 a day, first come first served, $250 risk)

| # | Variant | IS trades/yr | IS net $ | IS max drawdown | OOS trades/yr | OOS net $ | OOS max drawdown |
|---|---|---|---|---|---|---|---|
| 1 | orb15 | gap down | entry before 11:00 | exit 2R | 435 | $-15,604 | $18,796 | 447 | $-12,762 | $13,837 |
| 2 | orb15 | gap down | entry before 11:00 | exit 1R | 435 | $-11,594 | $15,849 | 447 | $-13,425 | $14,120 |
| 3 | orb15 | gap down | stronger than SPY, entry before 11:00 | exit 2R | 433 | $-16,223 | $19,115 | 445 | $-14,156 | $14,696 |
| 4 | orb30 | gap down | entry before 11:00 | exit 1R | 399 | $-3,256 | $9,156 | 412 | $-8,833 | $9,961 |
| 5 | orb5 | gap down | entry before 11:00 | exit 2R | 467 | $-21,015 | $25,045 | 475 | $-13,162 | $13,503 |

Where the #1 in-sample pick lands out of sample: rank 1271 of 6549 by OOS average.
Variants with t >= 2 in both halves: 5 real, 0 random.

## 6. Closer look at the variants positive in both halves

Daily-total t, the bot's way of trading them (max 2 a day), each year, and how much of the total comes from the 10 best days.

| Variant | IS (n, win, avg, t) | OOS (n, win, avg, t) | Book IS $ / OOS $ (2 a day) | OOS avg, double costs | By year avg R | Share of total R from 10 best days | Total R without 10 best days |
|---|---|---|---|---|---|---|---|
| orb15 | gap down 3-6% | no filter | exit close | 3912, 49%, +0.049R, +0.6 | 5200, 47%, +0.043R, +0.6 | $-14,399 / $-12,055 | -0.014R | 2024: -0.035, 2025: +0.068, 2026: +0.060 | 303% | -849.0R |
| orb15 | gap down 3-6% | entry before 11:00 | exit close | 3165, 51%, +0.085R, +0.8 | 4259, 46%, +0.045R, +0.5 | $-14,037 / $-11,580 | -0.013R | 2024: -0.003, 2025: +0.092, 2026: +0.063 | 255% | -710.5R |
| orb15 | gap down 3-6% | stronger than SPY | exit close | 3485, 48%, +0.036R, +0.4 | 4867, 46%, +0.035R, +0.5 | $-14,135 / $-13,610 | -0.021R | 2024: -0.068, 2025: +0.068, 2026: +0.048 | 375% | -819.2R |
| orb15 | gap down 3-6% | stronger than SPY, entry before 11:00 | exit close | 2842, 50%, +0.073R, +0.7 | 4063, 46%, +0.037R, +0.4 | $-13,820 / $-13,065 | -0.020R | 2024: -0.048, 2025: +0.100, 2026: +0.051 | 291% | -684.5R |
| orb15 | gap down 3-6% | no filter | exit 2R | 3912, 50%, +0.120R, +0.8 | 5200, 47%, +0.025R, +0.4 | $-12,822 / $-10,442 | -0.032R | 2024: -0.025, 2025: +0.142, 2026: +0.039 | 240% | -842.4R |


# Exit-rule study on the replay's entries

In-sample: entries before 2025-07-01 (104 trades). Out-of-sample: 2025-07-01 on (124 trades). 560 exit variants x 4 entry windows = 2240 combinations tested. Trades without 1m bars: 0.

Replay on 5m bars (current rules, for reference): 228 trades, 46% wins, -0.018R a trade, net $-100.

## Current rules on 1m bars (the baseline every variant is compared with)

| Variant | Entries | IS n | IS win | IS exp | IS PF | IS $ | OOS n | OOS win | OOS exp | OOS PF | OOS $ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| current stop | current | out by 15:50 | all | 104 | 47% | -0.011R | 1.07 | $+260 | 124 | 46% | -0.024R | 0.90 | $-361 |

## The 20 best in-sample, and what they did out-of-sample

Picked only on in-sample expectancy (at least 30 trades in each half). If the edge is real, the out-of-sample column holds up; if it is curve-fit, it falls back toward the baseline or below.

| Variant | Entries | IS n | IS win | IS exp | IS PF | IS $ | OOS n | OOS win | OOS exp | OOS PF | OOS $ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| stop 1 ATR | trail 4 ATR from high | out by 14:00 | 11:00 on | 46 | 33% | +0.146R | 1.77 | $+2,619 | 51 | 25% | -0.117R | 0.36 | $-2,445 |
| stop 1 ATR | trail 4 ATR from high | out by 14:00 | 10:00-12:00 | 81 | 33% | +0.133R | 1.61 | $+5,155 | 98 | 37% | -0.066R | 0.79 | $-2,058 |
| stop 1% | trail 4 ATR from high | out by 14:00 | 11:00 on | 46 | 35% | +0.124R | 1.63 | $+2,150 | 51 | 35% | +0.080R | 0.59 | $-1,424 |
| stop 2 ATR | all at +2.0R | out by 15:50 | 11:00 on | 46 | 43% | +0.110R | 1.42 | $+1,319 | 51 | 47% | +0.082R | 0.74 | $-1,110 |
| stop 1% | trail 4 ATR from high | out by 14:00 | 10:00-12:00 | 81 | 33% | +0.096R | 1.50 | $+4,767 | 98 | 35% | +0.078R | 0.99 | $-73 |
| stop 1 ATR | trail 4 ATR from high | out by 14:00 | all | 104 | 33% | +0.084R | 1.57 | $+5,462 | 124 | 35% | -0.029R | 0.79 | $-2,255 |
| stop 1 ATR | trail 3 ATR from high | out by 14:00 | 11:00 on | 46 | 33% | +0.082R | 1.51 | $+1,718 | 51 | 25% | -0.087R | 0.39 | $-2,303 |
| stop 0.75% | trail 4 ATR from high | out by 14:00 | 11:00 on | 46 | 33% | +0.082R | 1.92 | $+2,788 | 51 | 31% | +0.029R | 0.63 | $-1,246 |
| stop 0.75% | trail 4 ATR from high | out by 14:00 | 10:00-12:00 | 81 | 30% | +0.081R | 1.64 | $+5,475 | 98 | 27% | -0.050R | 0.89 | $-1,248 |
| stop 1% | all at +2.0R | out by 12:30 | 11:00 on | 46 | 39% | +0.074R | 1.58 | $+1,240 | 51 | 39% | -0.008R | 0.39 | $-1,409 |
| stop 1.5 ATR | trail 4 ATR from high | out by 14:00 | 11:00 on | 46 | 37% | +0.073R | 1.61 | $+1,856 | 51 | 33% | -0.026R | 0.55 | $-1,452 |
| stop 1 ATR | trail 3 ATR from high | out by 14:00 | 10:00-12:00 | 81 | 33% | +0.071R | 1.44 | $+3,773 | 98 | 38% | -0.030R | 0.84 | $-1,542 |
| stop 1.5 ATR | trail 3 ATR from high | out by 15:50 | 11:00 on | 46 | 39% | +0.066R | 1.56 | $+1,906 | 51 | 35% | +0.114R | 0.91 | $-441 |
| stop 1.5 ATR | all at +3.0R | out by 14:00 | 10:00-12:00 | 81 | 41% | +0.061R | 1.37 | $+2,716 | 98 | 46% | +0.014R | 0.96 | $-319 |
| stop 3 ATR | all at +1.5R | out by 14:00 | 10:00-11:00 | 58 | 55% | +0.060R | 1.39 | $+1,075 | 73 | 49% | -0.021R | 0.96 | $-128 |
| stop 1 ATR | trail 3 ATR from high | out by 15:50 | 11:00 on | 46 | 33% | +0.059R | 1.56 | $+2,177 | 51 | 27% | +0.152R | 0.94 | $-308 |
| stop 1% | trail 3 ATR from high | out by 14:00 | 11:00 on | 46 | 35% | +0.058R | 1.38 | $+1,300 | 51 | 33% | +0.137R | 0.68 | $-1,036 |
| current stop | all at +2.0R | out by 14:00 | 10:00-11:00 | 58 | 57% | +0.056R | 1.52 | $+1,045 | 73 | 49% | -0.031R | 0.87 | $-329 |
| current stop | all at +3.0R | out by 14:00 | 10:00-11:00 | 58 | 57% | +0.056R | 1.52 | $+1,045 | 73 | 49% | -0.031R | 0.87 | $-329 |
| current stop | current | out by 14:00 | 10:00-11:00 | 58 | 57% | +0.056R | 1.51 | $+1,027 | 73 | 51% | -0.022R | 0.92 | $-191 |

Best in-sample pick: **stop 1 ATR | trail 4 ATR from high | out by 14:00**, entries 11:00 on. Out-of-sample -0.117R a trade over 51 trades (t = -0.67, bootstrap 95% range -0.412R to +0.257R).

Its out-of-sample rank among the 2240 combinations: 2221.

## Positive in both halves (PF > 1.1 in each): 10 of 2240

Sorted by the weaker half. Many close cousins of one idea in this list are one finding, not many.

| Variant | Entries | IS n | IS win | IS exp | IS PF | IS $ | OOS n | OOS win | OOS exp | OOS PF | OOS $ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| stop 3% | BE at +0.5R, then 21 EMA exit | out by 12:30 | 10:00-11:00 | 58 | 34% | +0.033R | 1.34 | $+952 | 73 | 41% | +0.055R | 1.20 | $+506 |
| stop 3% | BE at +0.5R, then 21 EMA exit | out by 14:00 | 10:00-11:00 | 58 | 33% | +0.014R | 1.28 | $+811 | 73 | 38% | +0.025R | 1.15 | $+421 |
| stop 3 ATR | all at +0.5R | out by 15:50 | 10:00-11:00 | 58 | 67% | +0.030R | 1.14 | $+355 | 73 | 59% | +0.008R | 1.10 | $+267 |
| current stop | all at +0.75R | out by 15:50 | 10:00-11:00 | 58 | 53% | +0.006R | 1.16 | $+396 | 73 | 52% | +0.028R | 1.20 | $+495 |
| stop 3 ATR | all at +2.0R | out by 12:30 | 10:00-11:00 | 58 | 50% | +0.003R | 1.11 | $+300 | 73 | 55% | +0.041R | 1.18 | $+438 |
| stop 3 ATR | all at +3.0R | out by 12:30 | 10:00-11:00 | 58 | 50% | +0.003R | 1.11 | $+300 | 73 | 55% | +0.033R | 1.14 | $+359 |
| stop 3 ATR | trail 3 ATR from high | out by 12:30 | 10:00-11:00 | 58 | 50% | +0.002R | 1.16 | $+400 | 73 | 55% | +0.039R | 1.19 | $+444 |
| stop 3 ATR | all at +1.5R | out by 12:30 | 10:00-11:00 | 58 | 50% | +0.002R | 1.11 | $+280 | 73 | 55% | +0.031R | 1.14 | $+346 |
| stop 3% | BE at +0.5R, then 21 EMA exit | out by 15:50 | 10:00-11:00 | 58 | 31% | +0.001R | 1.22 | $+633 | 73 | 40% | +0.047R | 1.34 | $+1,004 |
| stop 1% | trail 4 ATR from high | out by 14:00 | 10:00-11:00 | 58 | 31% | +0.001R | 1.37 | $+2,738 | 73 | 34% | +0.113R | 1.15 | $+1,258 |

## One change at a time: exit style (current stop, out by 15:50, all entries)

| Variant | Entries | IS n | IS win | IS exp | IS PF | IS $ | OOS n | OOS win | OOS exp | OOS PF | OOS $ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| current stop | current | out by 15:50 | all | 104 | 47% | -0.011R | 1.07 | $+260 | 124 | 46% | -0.024R | 0.90 | $-361 |
| current stop | all at +0.5R | out by 15:50 | all | 104 | 54% | -0.007R | 1.02 | $+70 | 124 | 53% | -0.007R | 0.98 | $-74 |
| current stop | all at +0.75R | out by 15:50 | all | 104 | 49% | -0.008R | 1.07 | $+240 | 124 | 49% | +0.006R | 1.01 | $+50 |
| current stop | all at +1.0R | out by 15:50 | all | 104 | 47% | -0.009R | 1.07 | $+292 | 124 | 46% | -0.010R | 0.99 | $-39 |
| current stop | all at +1.5R | out by 15:50 | all | 104 | 46% | -0.032R | 0.93 | $-296 | 124 | 45% | -0.023R | 0.90 | $-401 |
| current stop | all at +2.0R | out by 15:50 | all | 104 | 46% | -0.023R | 1.00 | $-8 | 124 | 45% | -0.028R | 0.87 | $-488 |
| current stop | all at +3.0R | out by 15:50 | all | 104 | 46% | -0.006R | 1.11 | $+437 | 124 | 45% | -0.028R | 0.87 | $-488 |
| current stop | half +1R, BE, 21 EMA runner | out by 15:50 | all | 104 | 47% | -0.016R | 1.04 | $+162 | 124 | 46% | -0.015R | 0.96 | $-153 |
| current stop | half +1R, BE, swing-low runner | out by 15:50 | all | 104 | 47% | -0.019R | 1.02 | $+71 | 124 | 46% | -0.016R | 0.95 | $-189 |
| current stop | BE at +0.5R, then 21 EMA exit | out by 15:50 | all | 104 | 48% | -0.039R | 0.87 | $-465 | 124 | 50% | -0.006R | 1.01 | $+39 |
| current stop | BE at +1R, then 21 EMA exit | out by 15:50 | all | 104 | 46% | -0.023R | 1.01 | $+32 | 124 | 46% | -0.019R | 0.93 | $-266 |
| current stop | trail 2 ATR from high | out by 15:50 | all | 104 | 38% | -0.009R | 1.20 | $+520 | 124 | 46% | +0.004R | 0.95 | $-154 |
| current stop | trail 3 ATR from high | out by 15:50 | all | 104 | 42% | -0.002R | 1.17 | $+614 | 124 | 43% | -0.009R | 0.99 | $-42 |
| current stop | trail 4 ATR from high | out by 15:50 | all | 104 | 43% | -0.019R | 1.15 | $+593 | 124 | 45% | -0.017R | 0.96 | $-153 |

## One change at a time: stop (current exits, out by 15:50, all entries)

| Variant | Entries | IS n | IS win | IS exp | IS PF | IS $ | OOS n | OOS win | OOS exp | OOS PF | OOS $ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| current stop | current | out by 15:50 | all | 104 | 47% | -0.011R | 1.07 | $+260 | 124 | 46% | -0.024R | 0.90 | $-361 |
| stop 0.75% | current | out by 15:50 | all | 104 | 42% | -0.191R | 0.89 | $-895 | 124 | 46% | +0.015R | 0.94 | $-541 |
| stop 1% | current | out by 15:50 | all | 104 | 40% | -0.194R | 0.88 | $-1,070 | 124 | 47% | +0.019R | 0.91 | $-982 |
| stop 1.5% | current | out by 15:50 | all | 104 | 38% | -0.139R | 0.83 | $-1,375 | 124 | 51% | +0.036R | 1.02 | $+187 |
| stop 2% | current | out by 15:50 | all | 104 | 40% | -0.129R | 0.84 | $-1,267 | 124 | 47% | +0.011R | 0.98 | $-118 |
| stop 3% | current | out by 15:50 | all | 104 | 40% | -0.085R | 0.88 | $-834 | 124 | 46% | -0.007R | 1.07 | $+392 |
| stop 1 ATR | current | out by 15:50 | all | 104 | 39% | -0.151R | 0.90 | $-830 | 124 | 44% | +0.004R | 0.89 | $-1,126 |
| stop 1.5 ATR | current | out by 15:50 | all | 104 | 41% | -0.126R | 0.95 | $-411 | 124 | 49% | +0.018R | 1.02 | $+171 |
| stop 2 ATR | current | out by 15:50 | all | 104 | 45% | -0.054R | 1.01 | $+74 | 124 | 50% | +0.001R | 0.88 | $-962 |
| stop 3 ATR | current | out by 15:50 | all | 104 | 45% | -0.063R | 1.01 | $+73 | 124 | 50% | +0.022R | 1.11 | $+539 |

## One change at a time: time exit (current stop and exits, all entries)

| Variant | Entries | IS n | IS win | IS exp | IS PF | IS $ | OOS n | OOS win | OOS exp | OOS PF | OOS $ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| current stop | current | out by 15:50 | all | 104 | 47% | -0.011R | 1.07 | $+260 | 124 | 46% | -0.024R | 0.90 | $-361 |
| current stop | current | out by 14:00 | all | 104 | 49% | +0.012R | 1.31 | $+950 | 124 | 45% | -0.023R | 0.83 | $-561 |
| current stop | current | out by 12:30 | all | 104 | 44% | -0.017R | 1.05 | $+131 | 124 | 48% | +0.004R | 0.99 | $-32 |
| current stop | current | out by 11:30 | all | 104 | 34% | -0.044R | 0.89 | $-232 | 124 | 44% | -0.007R | 0.89 | $-214 |

## One change at a time: entry window (current stop and exits, out by 15:50)

| Variant | Entries | IS n | IS win | IS exp | IS PF | IS $ | OOS n | OOS win | OOS exp | OOS PF | OOS $ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| current stop | current | out by 15:50 | all | 104 | 47% | -0.011R | 1.07 | $+260 | 124 | 46% | -0.024R | 0.90 | $-361 |
| current stop | current | out by 15:50 | 10:00-11:00 | 58 | 50% | +0.005R | 1.12 | $+315 | 73 | 48% | -0.015R | 1.05 | $+134 |
| current stop | current | out by 15:50 | 10:00-12:00 | 81 | 49% | +0.009R | 1.15 | $+512 | 98 | 46% | -0.033R | 0.90 | $-328 |
| current stop | current | out by 15:50 | 11:00 on | 46 | 43% | -0.032R | 0.95 | $-55 | 51 | 43% | -0.036R | 0.62 | $-495 |

## How far trades ran (best price before 15:50, in R of the current stop)

Median +0.36R, 75th percentile +0.63R, 90th +1.04R. Reached +1R: 12%; +2R: 1%.

## How to read this

- 2240 combinations on ~228 trades: the best of that many will look good in-sample by luck alone. Only the out-of-sample column is evidence, and even it is a small sample.
- The 75 names were picked in November 2026, many after big runs: every year here is flattered by hindsight, the earlier years most.
- Entries are the replay's (the bot's rules); the $500 day budget and lane sizing stay as the replay set them, not recomputed for each variant.
- 1m bars still hide the order of high and low inside a minute; the stop is assumed first.
- Overnight carries are not simulated (marked at 15:50).

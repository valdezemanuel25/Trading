## Every breakout on its own

| Signals | Number | Average R (95% range) |
|---|---|---|
| today | 1,592 | -0.025 (-0.062 to +0.012) |
| then | 1,560 | -0.031 (-0.067 to +0.005) |
| both | 1,336 | -0.034 (-0.073 to +0.004) |
| today only | 256 | +0.021 (-0.061 to +0.112) |
| today only, hand-picked | 130 | +0.032 (-0.070 to +0.144) |
| today only, added | 126 | +0.010 (-0.114 to +0.145) |
| then only | 224 | -0.016 (-0.101 to +0.073) |
| future winner | 526 | -0.023 (-0.079 to +0.032) |
| not a future winner | 714 | -0.037 (-0.087 to +0.016) |
| future loser | 364 | -0.069 (-0.134 to -0.007) |
| not a future loser | 876 | -0.015 (-0.064 to +0.034) |

| Difference in average R | |
|---|---|
| today minus then | +0.006 (-0.013 to +0.026) |
| today only minus then only | +0.037 (-0.089 to +0.162) |
| today only, added minus then only | +0.026 (-0.132 to +0.185) |
| today only, added minus then | +0.042 (-0.087 to +0.180) |
| today only, hand-picked minus then only | +0.047 (-0.085 to +0.186) |
| today only, hand-picked minus today only, added | +0.022 (-0.137 to +0.175) |
| future winner minus not a future winner | +0.014 (-0.052 to +0.082) |
| future winner minus future loser | +0.046 (-0.033 to +0.124) |
| 2024: today minus then | -0.001 (-0.048 to +0.046) |
| 2024: today only, added, minus then only | +0.045 (-0.250 to +0.337) |
| 2025: today minus then | +0.009 (-0.028 to +0.044) |
| 2025: today only, added, minus then only | +0.042 (-0.228 to +0.317) |
| 2026: today minus then | +0.004 (-0.016 to +0.024) |
| 2026: today only, added, minus then only | +0.008 (-0.240 to +0.265) |

## The replay as the bot trades (2 a day)

| Run | Trades | $ | R |
|---|---|---|---|
| asof-groups1 | 321 | +844 | +1.2 |
| asof-half | 323 | +1,076 | +1.0 |
| base | 343 | +74 | -1.3 |
| asof | 320 | +744 | +0.8 |
| asof-A | 320 | +1,294 | +2.6 |
| asof-B | 320 | +703 | +0.5 |
| base-300 | 328 | -45 | -2.0 |
| base-A | 343 | +734 | +1.5 |
| base-B | 343 | +698 | +0.9 |
| asof-250 | 310 | +1,130 | +2.6 |
| asof-groups2 | 327 | +771 | +0.1 |
| asof-200 | 291 | +1,923 | +7.5 |

| Today's list minus the other, R in total | |
|---|---|
| base minus asof | -2.1 (-20.1 to +15.6) |
| base-A minus asof-A | -1.1 (-19.4 to +17.2) |
| base-B minus asof-B | +0.4 (-16.7 to +18.0) |
| base-300 minus asof | -2.9 (-19.9 to +14.2) |
| base minus asof-groups1 | -2.5 (-20.6 to +15.5) |
| base minus asof-half | -2.3 (-20.5 to +16.5) |
| base minus asof-250 | -3.9 (-20.4 to +13.0) |
| base minus asof-groups2 | -1.4 (-18.5 to +17.0) |
| base minus asof-200 | -8.8 (-26.1 to +9.2) |

## Do the two committed runs repeat?

- baseline: 342 trades then, 343 now; 0 only then, 1 only now. [] [('2026-10-21', 'SPCX', 'A', '10:00', 165.02, -124.18)]
- asof: 319 trades then, 320 now; 0 only then, 1 only now. [] [('2026-10-21', 'SPCX', 'A', '10:00', 165.02, -124.18)]

## Were the bars of dead companies there?

{"ticker still trades": {"stock_days": 207195, "no_premarket": 15954, "no_regular": 21}, "ticker gone since": {"stock_days": 5479, "no_premarket": 982, "no_regular": 25}, "gone that morning": {"stock_days": 26, "no_premarket": 26, "no_regular": 26}, "without_regular_bars": {"INHD": 20, "SATS~2": 16, "GOLD~2": 7, "SWAV": 1, "CLSK": 1, "BPMC": 1}}

## Owning each list, 2024-01-31 to 2026-12-08, price only

- As known then: 300 stocks, average +45%, median +28%
- Today's list: 296 stocks trading then, average +106%, median +52%; 15 not trading yet
- SPY: +50%

Errors: {}

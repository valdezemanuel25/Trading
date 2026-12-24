## Every breakout on its own

| Signals | Number | Average R (95% range) |
|---|---|---|
| today | 1,588 | -0.025 (-0.062 to +0.012) |
| then | 1,557 | -0.032 (-0.068 to +0.003) |
| both | 1,333 | -0.034 (-0.073 to +0.002) |
| today only | 255 | +0.023 (-0.062 to +0.111) |
| today only, hand-picked | 130 | +0.032 (-0.072 to +0.137) |
| today only, added | 125 | +0.014 (-0.109 to +0.142) |
| then only | 224 | -0.016 (-0.100 to +0.075) |
| future winner | 526 | -0.023 (-0.076 to +0.031) |
| not a future winner | 714 | -0.037 (-0.088 to +0.014) |
| future loser | 364 | -0.069 (-0.133 to -0.006) |
| not a future loser | 876 | -0.015 (-0.063 to +0.032) |

| Difference in average R | |
|---|---|
| today minus then | +0.007 (-0.012 to +0.025) |
| today only minus then only | +0.039 (-0.086 to +0.160) |
| today only, added minus then only | +0.029 (-0.125 to +0.183) |
| today only, added minus then | +0.045 (-0.080 to +0.176) |
| today only, hand-picked minus then only | +0.047 (-0.088 to +0.181) |
| today only, hand-picked minus today only, added | +0.018 (-0.139 to +0.172) |
| future winner minus not a future winner | +0.014 (-0.049 to +0.080) |
| future winner minus future loser | +0.046 (-0.030 to +0.126) |
| 2024: today minus then | -0.001 (-0.048 to +0.046) |
| 2024: today only, added, minus then only | +0.045 (-0.250 to +0.337) |
| 2025: today minus then | +0.009 (-0.028 to +0.044) |
| 2025: today only, added, minus then only | +0.042 (-0.228 to +0.317) |
| 2026: today minus then | +0.004 (-0.015 to +0.024) |
| 2026: today only, added, minus then only | +0.016 (-0.228 to +0.271) |

## The replay as the bot trades (2 a day)

| Run | Trades | $ | R |
|---|---|---|---|
| asof-groups1 | 320 | +969 | +2.2 |
| asof-half | 322 | +1,201 | +2.0 |
| base | 342 | +198 | -0.3 |
| asof | 319 | +868 | +1.9 |
| asof-A | 319 | +1,418 | +3.7 |
| asof-B | 319 | +827 | +1.5 |
| base-300 | 327 | +79 | -1.0 |
| base-A | 342 | +858 | +2.5 |
| base-B | 342 | +822 | +1.9 |
| asof-250 | 309 | +1,254 | +3.6 |
| asof-groups2 | 326 | +895 | +1.1 |
| asof-200 | 290 | +2,047 | +8.5 |

| Today's list minus the other, R in total | |
|---|---|
| base minus asof | -2.1 (-19.8 to +15.9) |
| base-A minus asof-A | -1.1 (-19.1 to +17.4) |
| base-B minus asof-B | +0.4 (-16.4 to +17.9) |
| base-300 minus asof | -2.9 (-19.3 to +13.9) |
| base minus asof-groups1 | -2.5 (-20.8 to +16.3) |
| base minus asof-half | -2.3 (-20.8 to +16.2) |
| base minus asof-250 | -3.9 (-20.2 to +13.0) |
| base minus asof-groups2 | -1.4 (-18.3 to +16.2) |
| base minus asof-200 | -8.8 (-26.0 to +8.9) |

## Do the two committed runs repeat?

- baseline: 342 trades then, 342 now; 0 only then, 0 only now. [] []
- asof: 319 trades then, 319 now; 0 only then, 0 only now. [] []

## Were the bars of dead companies there?

{"ticker still trades": {"stock_days": 207195, "no_premarket": 15954, "no_regular": 21}, "ticker gone since": {"stock_days": 5479, "no_premarket": 982, "no_regular": 25}, "gone that morning": {"stock_days": 26, "no_premarket": 26, "no_regular": 26}, "without_regular_bars": {"INHD": 20, "SATS~2": 16, "GOLD~2": 7, "SWAV": 1, "CLSK": 1, "BPMC": 1}}

## Owning each list, 2024-01-31 to 2026-12-08, price only

- As known then: 300 stocks, average +45%, median +28%
- Today's list: 296 stocks trading then, average +106%, median +52%; 15 not trading yet
- SPY: +50%

Errors: {}

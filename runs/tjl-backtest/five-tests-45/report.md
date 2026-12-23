# Five breakout tests, 2024-02-01 through 2026-12-08

311 stocks. Each row changes one rule. Estimated round-trip cost 0.15%.
volume15 lowers B to 1.5x. partial05 and partial10 sell the first third at +0.5% or +1%.
breakeven10 raises the stop to at least entry after +1%, effective next bar.
close5 requires the breakout bar to close above the line and buys at the next open.
Other entries use the original intrabar fill and begin monitoring exits on the next bar.
The original replay omits morning re-checks and marks carries at 15:50 ET.
2026 is a later-period check. Prior results and today's stock selection limit independence.

## Full

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| baseline | 217 | 47% | $+99 / $-90 | -0.020R | 0.97 | $-262 | $2,923 |
| volume15 | 229 | 49% | $+88 / $-85 | -0.013R | 0.99 | $-101 | $2,488 |
| partial05 | 217 | 48% | $+70 / $-71 | -0.025R | 0.91 | $-722 | $2,583 |
| partial10 | 217 | 51% | $+72 / $-79 | -0.017R | 0.96 | $-370 | $2,548 |
| breakeven10 | 217 | 28% | $+112 / $-41 | +0.005R | 1.06 | $+409 | $1,989 |
| close5 | 188 | 48% | $+84 / $-74 | -0.020R | 1.03 | $+248 | $2,355 |

## 2024-25

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| baseline | 147 | 48% | $+107 / $-106 | -0.034R | 0.92 | $-680 | $2,615 |
| volume15 | 156 | 49% | $+95 / $-100 | -0.026R | 0.93 | $-559 | $2,261 |
| partial05 | 147 | 48% | $+77 / $-85 | -0.040R | 0.84 | $-1,000 | $2,263 |
| partial10 | 147 | 49% | $+82 / $-89 | -0.030R | 0.89 | $-723 | $2,286 |
| breakeven10 | 147 | 29% | $+118 / $-46 | +0.009R | 1.07 | $+331 | $1,586 |
| close5 | 122 | 50% | $+93 / $-87 | -0.009R | 1.06 | $+338 | $2,013 |

## 2026

| Slice | Trades | Win % | Avg win / avg loss | Expectancy | Profit factor | Net $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| baseline | 70 | 46% | $+81 / $-58 | +0.011R | 1.19 | $+418 | $529 |
| volume15 | 73 | 48% | $+73 / $-55 | +0.016R | 1.22 | $+458 | $493 |
| partial05 | 70 | 47% | $+56 / $-42 | +0.007R | 1.18 | $+278 | $439 |
| partial10 | 70 | 56% | $+52 / $-54 | +0.008R | 1.21 | $+354 | $446 |
| breakeven10 | 70 | 26% | $+97 / $-32 | -0.005R | 1.05 | $+79 | $476 |
| close5 | 66 | 44% | $+65 / $-53 | -0.040R | 0.95 | $-91 | $519 |

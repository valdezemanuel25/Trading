# Missed-trades log: summary across days
Trading days logged: 14 (2026-12-03 to 2026-12-23). Decision point: the user reviews after 20-30 trading days. Until then this is data only: no rule changes, and no change is called validated.

By the rule that excluded the name (every breakout under the bot's rule, version A, R net of the 0.15% cost estimate; 'volume rule met' = premarket RVOL > 1.5, unknown counts as not met):

| Excluded by | Days | Breakouts | Win % | Mean R | Sum R | Volume rule met: n / mean R |
|---|---|---|---|---|---|---|
| screen: no 200d SMA (149 bars) | 1 | 1 | 100% | +1.22 | +1.22 | 0 / +0.00 |
| screen: no 200d SMA (140 bars) | 1 | 1 | 100% | +0.79 | +0.79 | 0 / +0.00 |
| screen: no 200d SMA (144 bars) | 1 | 1 | 100% | +0.31 | +0.31 | 0 / +0.00 |
| screen: no 200d SMA (146 bars) | 1 | 1 | 100% | +0.21 | +0.21 | 0 / +0.00 |
| screen: no 200d SMA (150 bars) | 1 | 1 | 100% | +0.19 | +0.19 | 0 / +0.00 |
| screen: price < $5 | 1 | 1 | 0% | -0.10 | -0.10 | 0 / +0.00 |
| unranked | 1 | 1 | 0% | -0.16 | -0.16 | 1 / -0.16 |
| traded | 2 | 3 | 33% | -0.08 | -0.23 | 3 / -0.08 |
| screen: no 200d SMA (151 bars) | 1 | 1 | 0% | -0.25 | -0.25 | 0 / +0.00 |
| screen: no 200d SMA (148 bars) | 1 | 1 | 0% | -0.35 | -0.35 | 0 / +0.00 |
| setup not taken | 4 | 5 | 40% | -0.16 | -0.82 | 0 / +0.00 |
| screen: ADR20 < 3% | 10 | 23 | 30% | -0.16 | -3.72 | 4 / -0.00 |
| morning: gap >= 3% | 13 | 65 | 37% | -0.17 | -10.84 | 8 / -0.25 |
| screen: below 200d | 14 | 339 | 47% | -0.07 | -22.11 | 36 / +0.07 |

Sim conventions: tjl/shadow.py (entry at the break level, stop checked before targets inside a bar, marked at the 15:50 open). Real fills were above the level on 2026-12-03; treat small edges as noise.

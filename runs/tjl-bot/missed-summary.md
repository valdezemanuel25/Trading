# Missed-trades log: summary across days
Trading days logged: 3 (2026-12-03 to 2026-12-07). Decision point: the user reviews after 20-30 trading days. Until then this is data only: no rule changes, and no change is called validated.

By the rule that excluded the name (every breakout under the bot's rule, version A, R net of the 0.15% cost estimate; 'volume rule met' = premarket RVOL > 1.5, unknown counts as not met):

| Excluded by | Days | Breakouts | Win % | Mean R | Sum R | Volume rule met: n / mean R |
|---|---|---|---|---|---|---|
| screen: no 200d SMA (140 bars) | 1 | 1 | 100% | +0.79 | +0.79 | 0 / +0.00 |
| unranked | 1 | 1 | 0% | -0.16 | -0.16 | 1 / -0.16 |
| traded | 1 | 2 | 0% | -0.29 | -0.59 | 2 / -0.29 |
| morning: gap >= 3% | 3 | 12 | 42% | -0.13 | -1.51 | 1 / +0.22 |
| screen: ADR20 < 3% | 2 | 5 | 20% | -0.37 | -1.85 | 2 / -0.09 |
| screen: below 200d | 3 | 58 | 33% | -0.18 | -10.31 | 4 / -0.05 |

Sim conventions: tjl/shadow.py (entry at the break level, stop checked before targets inside a bar, marked at the 15:50 open). Real fills were above the level on 2026-12-03; treat small edges as noise.

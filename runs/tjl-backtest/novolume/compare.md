# Volume rule off vs the bot's rules (replay, 2024-02-01 to 2026-12-08)

One comparison, asked for on 2026-12-22 ("is weak volume a restraint?"). Same rules, 311-stock list, sizing and caps; a
breakout that fails both volume conditions (premarket RVOL > 1.5, intraday RVOL >= 2) is bought too, as version A.
Baseline: `../list311/`. No other settings were tried.

| Slice | Trades | Win % | Expectancy | Net $ | Max drawdown |
|---|---|---|---|---|---|
| Bot's rules | 217 | 47% | -0.020R | $-262 | $2,923 |
| Volume rule off | 320 | 47% | -0.041R | $-2,146 | $4,247 |
|   of which weak-volume trades | 104 | 46% | -0.085R | $-1,895 | $2,264 |
|     2024 | 16 | 38% | -0.134R | $-362 | $523 |
|     2025 | 40 | 48% | -0.071R | $-785 | $934 |
|     2026 | 48 | 48% | -0.080R | $-747 | $1,045 |

Verdict: the volume rule is not holding back good trades. The ones it blocks lost money in every year. The gap per trade
is small next to its noise (standard error 0.063R), so this shows no gain from dropping the rule, not proof that the rule
adds an edge. Not covered: names added by the 9:30-12:00 re-check, which the replay does not simulate.
`report.md` here is the volume-off run, although its title says "the bot's current rules".

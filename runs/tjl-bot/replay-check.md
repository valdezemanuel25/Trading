# Live trades next to the replay, 2026-12-14 to 2026-12-31

Does the replay on past prices trade like the live bot? Added every Saturday (tjlbt/livecheck.py). A trade matches when stock, version and exit are the same, the entry is within 0.3% and 10 minutes, and the result within 0.10R.

**3 of 4 live trades match.** 3 of the 30 matches wanted before the replay is trusted much.

- Traded only by the live bot: 0; only by the replay: 0.
- This says whether the bot does what its rules say, not whether it makes money: a profit of 0.10R a trade needs about 320 live trades to show, and there are 4.
- On the 4 trades both took, the replay's result is 0.040R a trade worse than the live one. Better means it exaggerates.
- Stocks flagged by the live bot: 19; the replay flagged 18 of them and 1 others.

## Every trade

| Date | Stock | Live | Replay | Live R | Replay R | Same? |
|---|---|---|---|---|---|---|
| 2026-12-15 | NET | NET A 10:31 5 @ 336.65, stop 313.37, Time 3:51 +43.15 | NET A 10:30 5 @ 336.66, stop 313.37, Time 3:51 +41.64 | +0.37 | +0.36 | yes |
| 2026-12-21 | U | U B 11:32 27 @ 54.57, stop 49.94, Time 3:51 -15.39 | U B 11:30 26 @ 54.61, stop 49.94, Time 3:51 -15.91 | -0.12 | -0.13 | yes |
| 2026-12-29 | RBRK | RBRK A 10:43 56 @ 148.87, stop 144.21, Time 3:51 +4.48 | RBRK A 10:40 55 @ 148.70, stop 144.21, Time 3:51 +13.50 | +0.02 | +0.06 | yes |
| 2026-12-30 | BB | BB B 10:23 132 @ 14.34, stop 13.39, Time 3:51 +12.08 | BB B 10:20 131 @ 14.34, stop 13.39, Overnight exit -10.10 | +0.10 | -0.08 | NO: exit Time 3:51 vs Overnight exit, result |

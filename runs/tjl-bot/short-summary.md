# Rejection shorts: tracked on new days, no orders
Names watched: 5 on 3 days from 2026-12-28. Shorts: 3; the user reviews at about 30. Simulated on 5m bars, net of the 0.15% cost estimate, at the day's normal risk. Each short stands alone: the bot's 2-trade cap and daily budget are not applied. Rule: tjl/rejection.py; past-days test: docs/shorts.md.

| Shorts | Trades | Win % | Per trade | +/- (2 std. errors) | Net $ |
|---|---|---|---|---|---|
| All | 3 | 0% | -0.736R | 0.719R | $-412 |
| Entered at 10:00 ET | 0 | - | - | - | - |
| Entered later | 3 | 0% | -0.736R | 0.719R | $-412 |

| Date | Ticker | Short at (ET) | Entry | Stop | Result | Exit |
|---|---|---|---|---|---|---|
| 2026-12-31 | RBRK | 10:10 | 167.69 | 177.77 | -0.02R ($-2) | Time 3:50 15:50 |
| 2026-12-30 | CRWD | 10:10 | 275.71 | 279.50 | -1.11R ($-139) | Stop 10:35 |
| 2026-12-30 | BB | no rejection | - | - | - | - |
| 2026-12-29 | RBRK | no rejection | - | - | - | - |
| 2026-12-29 | MRNA | 10:05 | 240.97 | 245.32 | -1.08R ($-271) | Stop 10:35 |

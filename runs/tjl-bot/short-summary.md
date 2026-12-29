# Rejection shorts: tracked on new days, no orders
Names watched: 2 on 1 days from 2026-12-28. Shorts: 1; the user reviews at about 30. Simulated on 5m bars, net of the 0.15% cost estimate, at the day's normal risk. Each short stands alone: the bot's 2-trade cap and daily budget are not applied. Rule: tjl/rejection.py; past-days test: docs/shorts.md.

| Shorts | Trades | Win % | Per trade | +/- (2 std. errors) | Net $ |
|---|---|---|---|---|---|
| All | 1 | 0% | -1.083R | - | $-271 |
| Entered at 10:00 ET | 0 | - | - | - | - |
| Entered later | 1 | 0% | -1.083R | - | $-271 |

| Date | Ticker | Short at (ET) | Entry | Stop | Result | Exit |
|---|---|---|---|---|---|---|
| 2026-12-29 | RBRK | no rejection | - | - | - | - |
| 2026-12-29 | MRNA | 10:05 | 240.97 | 245.32 | -1.08R ($-271) | Stop 10:35 |

### Missed trades (2026-12-28)
SPY Trend up; normal risk $250. Breakouts under the bot's rule: 47 of 75 names; profitable and not traded: 17. All breakouts together: -5.48R (A).
One day proves nothing: the log adds up across days (missed-summary.md). No rule change before the user decides.

| Ticker | Day / open-close / open-high | A | B | Excluded by | PM RVOL |
|---|---|---|---|---|---|
| NVDA | +0.0% / +2.3% / +2.6% | 10:00 +1.12R ($+281) vol no | 10:10 +0.52R ($+129) vol ? | daily screen: below 200d (close 141.83 vs 200d 198.07, ADR20 4.2%) | 0.4 |
| CIFR | +5.7% / +10.1% / +10.6% | 10:10 +0.81R ($+201) vol no | 10:10 +0.69R ($+172) vol ? | daily screen: below 200d (close 6.89 vs 200d 15.96, ADR20 11.6%) | 0.5 |
| INTC | +2.4% / +4.2% / +4.8% | 10:10 +0.55R ($+137) vol no | 10:10 +0.50R ($+124) vol ? | daily screen: below 200d (close 57.07 vs 200d 88.81, ADR20 5.1%) | 0.7 |
| AMD | +0.6% / +2.2% / +2.8% | 10:10 +0.51R ($+126) vol no | 10:10 +0.32R ($+79) vol ? | morning rules: fails gap >= 3%, above prior-day high (gap -2.2%) | 0.5 |
| ASML | +4.3% / +3.6% / +4.0% | 10:00 +0.49R ($+123) vol no | 10:05 +0.36R ($+89) vol ? | daily screen: below 200d, ADR20 < 3% (close 1344.54 vs 200d 1591.43, ADR20 3.0%) | 1.0 |
| SNDK | +0.3% / +5.0% / +5.7% | 10:00 +0.46R ($+115) vol no | 10:10 +0.10R ($+24) vol ? | daily screen: below 200d (close 87.46 vs 200d 162.22, ADR20 7.9%) | 1.0 |
| LRCX | +3.8% / +5.1% / +5.5% | 10:00 +0.39R ($+97) vol no | 10:05 +0.07R ($+18) vol ? | daily screen: below 200d (close 179.05 vs 200d 278.85, ADR20 4.7%) | 0.5 |
| CVX | +1.7% / +1.1% / +1.2% | 11:10 +0.32R ($+80) vol no | 11:10 +0.18R ($+45) vol ? | daily screen: ADR20 < 3% (close 209.73 vs 200d 199.07, ADR20 1.6%) | 0.7 |
| AMAT | +2.2% / +3.0% / +3.8% | 10:00 +0.31R ($+79) vol no | 13:45 +0.08R ($+20) vol ? | daily screen: below 200d (close 297.52 vs 200d 442.86, ADR20 4.6%) | 1.1 |
| BE | +0.8% / +3.0% / +3.1% | 13:35 +0.29R ($+73) vol no | 13:35 +0.21R ($+51) vol ? | daily screen: below 200d (close 212.42 vs 200d 228.50, ADR20 6.9%) | 0.6 |
| TSM | -0.0% / +0.9% / +1.2% | 13:40 +0.28R ($+70) vol no | 13:40 +0.15R ($+38) vol ? | daily screen: below 200d, ADR20 < 3% (close 348.11 vs 200d 401.92, ADR20 2.9%) | 0.6 |
| IREN | +1.7% / +7.1% / +7.9% | 10:05 +0.26R ($+65) vol no | 10:05 +0.22R ($+55) vol ? | daily screen: below 200d (close 13.74 vs 200d 38.50, ADR20 9.9%) | 1.0 |
| AVGO | +1.4% / +1.4% / +1.5% | 13:30 +0.21R ($+53) vol no | 13:30 +0.13R ($+34) vol ? | morning rules: fails gap >= 3%, above prior-day high (gap -0.4%) | 0.5 |
| ARM | +1.3% / +4.0% / +4.4% | 10:10 +0.14R ($+36) vol no | 10:10 +0.13R ($+32) vol ? | daily screen: below 200d (close 184.79 vs 200d 239.91, ADR20 5.3%) | 0.8 |
| MU | -1.8% / +2.8% / +3.7% | 10:00 +0.13R ($+31) vol no | 10:05 -0.05R ($-12) vol ? | daily screen: below 200d (close 760.19 vs 200d 810.04, ADR20 6.0%) | 1.0 |
| MRVL | +0.8% / +3.4% / +4.0% | 10:10 +0.07R ($+17) vol no | 10:10 +0.05R ($+13) vol ? | daily screen: below 200d (close 160.61 vs 200d 196.84, ADR20 5.7%) | 0.6 |
| CRWV | +1.3% / +5.2% / +5.5% | 10:05 +0.04R ($+11) vol no | 10:05 +0.04R ($+9) vol ? | daily screen: below 200d (close 57.05 vs 200d 83.45, ADR20 8.6%) | 0.4 |

## Review (Claude, 2026-12-28; backfilled 2026-12-30 after Webull was reconnected)
The bot's files were all there (report.md, and day.json with eod_done true). It flagged no names. 47 of 75 names broke out, only 17 were profitable, and all breakouts together made -5.48R. Sims use $250 risk (SPY Trend up).

> **Missed +2.3% (open to close) on NVDA.** Sim A +1.12R (+$281), B +0.52R; volume rule not met (PM RVOL 0.4).
> **Why it was missed:** below 200d: close 141.83 vs 200d 198.07.
> **What would pick up trades like it:** only dropping the 200-day screen, the gap rule and the volume rule together.
> **What that change also lets in today:** all 38 below-200d breakouts (37 besides NVDA); net today: -4.15R.

> **Missed +10.1% (open to close) on CIFR.** Sim A +0.81R (+$201, carry marked 15:50), B +0.69R; volume rule not met (PM RVOL 0.45).
> **Why it was missed:** below 200d: close 6.89 vs 200d 15.96. It gapped down (-4.2%).
> **What would pick up trades like it:** the same three-rule change as above.
> **What that change also lets in today:** all 38 below-200d breakouts (37 besides CIFR); net today: -4.15R.

> **Missed +4.2% (open to close) on INTC.** Sim A +0.55R (+$137), B +0.50R; volume rule not met (PM RVOL 0.7).
> **Why it was missed:** below 200d: close 57.07 vs 200d 88.81.
> **What would pick up trades like it:** the same three-rule change as above.
> **What that change also lets in today:** all 38 below-200d breakouts (37 besides INTC); net today: -4.15R.

> **Missed +2.2% (open to close) on AMD.** Sim A +0.51R (+$126), B +0.32R; volume rule not met (PM RVOL 0.5).
> **Why it was missed:** gap -2.2% vs the 3% minimum, and not above the prior-day high.
> **What would pick up trades like it:** dropping the gap, prior-day-high and volume rules together.
> **What that change also lets in today:** all 7 breakouts stopped by the morning rules (AVGO +0.21R; IBM -1.15R, META -0.54R, BB -0.38R, PLTR -0.17R, CRWD -0.12R); net today: -1.64R.

> **Missed +7.1% (open to close) on IREN.** Sim A +0.26R (+$65, carry marked 15:50), B +0.22R; volume rule not met (PM RVOL 1.0).
> **Why it was missed:** below 200d: close 13.74 vs 200d 38.50. It gapped down (-4.7%).
> **What would pick up trades like it:** the same three-rule change as above.
> **What that change also lets in today:** all 38 below-200d breakouts (37 besides IREN); net today: -4.15R.

**Other names that moved 5% or more open to close:** CRWV +5.2% (A +0.04R), LRCX +5.1% (+0.39R), SNDK +5.0% (+0.46R). All were below their 200-day, gapped down, and did not meet the volume rule.

**Bot's watch-only rows:** USAR (gap +9.9%, PM RVOL 7.26) was filtered as below its 200-day. The log has it breaking out at 14:25 for A -0.30R and B -0.28R; the bot's row has no breakout. It is the only name candidate 4 would have admitted, and it lost.

**Today's trades vs the alternatives:** no trades and no names flagged, so there were no unranked names and version A vs B did not matter.

**Trend so far:** 18 days in the log after the Dec 21, 28, 29 and 30 backfill; decision after 20-30 days. Of the buckets with 10 or more breakouts, the best mean R is screen: below 200d at -0.08R (396 breakouts; its volume-rule-met subset is 42 at -0.01R). screen: ADR20 < 3% (32) and morning: gap >= 3% (80) are both at -0.19R. Every other bucket is too few to read.

**Candidate changes to keep tracking:**
1. First-to-trigger (the first 2 names to break out take the 2 slots).
2. Rank by premarket RVOL.
3. ADR20 floor 2.5% for gappers.
4. A 200-day exception for strong gappers.
5. Recent listings (fewer than 200 daily bars) graded on the 50-day instead (all cases are CBRS; tracking only).

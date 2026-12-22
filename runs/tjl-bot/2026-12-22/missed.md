### Missed trades (2026-12-22)
SPY Sideways; normal risk $125. Breakouts under the bot's rule: 27 of 75 names; profitable and not traded: 8. All breakouts together: -6.48R (A).
One day proves nothing: the log adds up across days (missed-summary.md). No rule change before the user decides.

| Ticker | Day / open-close / open-high | A | B | Excluded by | PM RVOL |
|---|---|---|---|---|---|
| BABA | -0.1% / +2.0% / +2.0% | 10:00 +0.77R ($+96) vol no | 10:05 +0.33R ($+42) vol ? | daily screen: below 200d, ADR20 < 3% (close 84.72 vs 200d 114.37, ADR20 2.3%) | 0.9 |
| USAR | +7.3% / +6.5% / +13.4% | 10:00 +0.73R ($+92) | 10:05 +0.37R ($+47) vol no | daily screen: below 200d (close 5.20 vs 200d 16.47, ADR20 10.2%) | 4.6 |
| RDDT | +0.7% / +2.5% / +4.6% | 10:00 +0.32R ($+39) | 10:05 -0.17R ($-22) vol ? | daily screen: below 200d (close 113.44 vs 200d 147.11, ADR20 5.0%) | 1.6 |
| DELL | -2.0% / +2.1% / +2.4% | 13:25 +0.17R ($+22) vol no | 13:25 +0.13R ($+16) vol ? | daily screen: below 200d (close 355.68 vs 200d 368.63, ADR20 6.6%) | 0.6 |
| BE | -1.8% / +3.0% / +3.1% | 10:45 +0.16R ($+20) vol no | 10:45 +0.13R ($+16) vol ? | daily screen: below 200d (close 210.72 vs 200d 227.64, ADR20 7.5%) | 0.5 |
| AMZN | +1.2% / +0.8% / +0.9% | 10:15 +0.11R ($+14) vol no | 10:15 +0.09R ($+11) vol ? | daily screen: ADR20 < 3% (close 269.62 vs 200d 249.99, ADR20 2.8%) | 0.4 |
| SMCI | -1.8% / +2.0% / +2.6% | 10:50 +0.10R ($+12) vol no | 10:50 +0.07R ($+8) vol ? | daily screen: below 200d (close 26.45 vs 200d 31.56, ADR20 6.4%) | 0.8 |
| AVGO | -2.7% / +1.1% / +1.3% | 14:30 +0.01R ($+1) vol no | 14:30 +0.01R ($+1) vol ? | morning rules: fails gap >= 3%, above prior-day high (gap -3.8%) | 0.7 |

## Review (Claude, 2026-12-22)
The bot's files were all there (report.md, and day.json with eod_done true). It was a mixed day (160 of the 311 names closed up): 27 of 75 names broke out, only 8 were profitable, and all breakouts together lost -6.48R. All sims use $125 risk (SPY Sideways). The log has no entry for 2026-12-21 because that day's 16:37 task did not save anything.

> **Missed +2.0% (open to close) on BABA.** Sim A +0.77R (+$96), B +0.33R; volume rule not met (PM RVOL 0.92).
> **Why it was missed:** below 200d and ADR20 < 3%: close 84.72 vs 200d 114.37, ADR20 2.3%. It also gapped down (-2.2%).
> **What would pick up trades like it:** none that stays simple: it fails two screen rules, the gap rule and the volume rule.
> **What that change also lets in today:** n/a.

> **Missed +6.5% (open to close) on USAR.** Sim A +0.73R (+$92, carry marked 15:50), B +0.37R; volume rule met for A (PM RVOL 4.57), not met for B (intraday RVOL 1.62).
> **Why it was missed:** below 200d: close 5.20 vs 200d 16.47. It gapped +3.1%.
> **What would pick up trades like it:** a 200-day exception for gaps >= 3% (candidate 4). A PM RVOL >= 5 condition would have kept it out.
> **What that change also lets in today:** nothing else in the 75; net today: +0.73R from 1 breakout.

> **Missed +2.5% (open to close) on RDDT.** Sim A +0.32R (+$39, carry marked 15:50), B -0.17R; volume rule met (PM RVOL 1.56).
> **Why it was missed:** below 200d: close 113.44 vs 200d 147.11. It also gapped down (-3.0%).
> **What would pick up trades like it:** a 200-day exception when PM RVOL > 1.5 (no gap condition).
> **What that change also lets in today:** USAR +0.73, QCOM -0.19, SOFI -1.12; net today with RDDT: -0.26R from 4 breakouts.

> **Missed +2.1% (open to close) on DELL.** Sim A +0.17R (+$22, carry marked 15:50), B +0.13R; volume rule not met (PM RVOL 0.64).
> **Why it was missed:** below 200d: close 355.68 vs 200d 368.63. It also gapped down (-5.1%).
> **What would pick up trades like it:** only dropping the 200-day screen entirely.
> **What that change also lets in today:** all 16 below-200d breakouts; net today: -3.31R.

> **Missed +5.8% (open to close) on MSTR.** Sim A -1.06R (stopped out), B -1.04R; volume rule not met (PM RVOL 0.26).
> **Why it was missed:** below 200d: close 57.98 vs 200d 125.44. The skip was right: the sim lost although the stock closed well up.
> **What would pick up trades like it:** nothing to track; the rule's own entry lost.
> **What that change also lets in today:** n/a.

**Bot's watch-only rows:** USAR A +0.70R and B +0.37R (the log has +0.73R and +0.37R, a small price-feed difference). GILD gapped +3.4% with PM RVOL 40.7 but failed ADR20 (2.4%) and never broke out; it is outside this log's 75 names.

**Today's trades vs the alternatives:** no trades. HPQ and MRNA were flagged at the 9:35 re-check, but from 10:00 on neither got back above its early high (Webull: HPQ 32.02 vs 32.43, MRNA 252.64 vs 257.61), so there was no breakout to buy. No names were unranked, and version A vs B did not matter for the bot.

**Trend so far:** Day 13 of the log; decision after 20-30 days. Of the buckets with 10 or more breakouts, the best mean R is screen: below 200d at -0.09R (306 breakouts; its volume-rule-met subset is 34 at +0.06R), and the worst is morning: gap >= 3% at -0.16R (57). screen: ADR20 < 3% has 19 at -0.14R. Every other bucket is too few to read.

**Candidate changes to keep tracking:**
1. First-to-trigger (the first 2 names to break out take the 2 slots).
2. Rank by premarket RVOL.
3. ADR20 floor 2.5% for gappers.
4. A 200-day exception for strong gappers.
5. Recent listings (fewer than 200 daily bars) graded on the 50-day instead (all cases are CBRS; tracking only).

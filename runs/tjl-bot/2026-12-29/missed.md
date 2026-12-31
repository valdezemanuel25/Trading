### Missed trades (2026-12-29)
SPY Trend up; normal risk $250. Breakouts under the bot's rule: 10 of 75 names; profitable and not traded: 1. All breakouts together: -4.77R (A).
One day proves nothing: the log adds up across days (missed-summary.md). No rule change before the user decides.

| Ticker | Day / open-close / open-high | A | B | Excluded by | PM RVOL |
|---|---|---|---|---|---|
| MRNA | +6.9% / +6.8% / +7.8% | 10:35 +0.49R ($+123) vol no | 10:35 +0.44R ($+110) vol ? | A: PM RVOL > 1.5; B: RVOL >= 2.0 (14d, same time) | 0.1 |

## Review (Claude, 2026-12-29; backfilled 2026-12-30 after Webull was reconnected)
The bot's files were all there (report.md, and day.json with eod_done true). A weak day for breakouts: 10 of 75 names broke out, 1 was profitable, and all breakouts together made -4.77R. Sims use $250 risk (SPY Trend up).

> **Missed +6.8% (open to close) on MRNA.** Sim A +0.49R (+$123, carry marked 15:50), B +0.44R; volume rule not met (PM RVOL 0.09).
> **Why it was missed:** volume: the bot flagged it, then skipped it at 10:41. Premarket RVOL 0.09 vs more than 1.5 for version A; version B's RVOL was under 2.0.
> **What would pick up trades like it:** dropping the volume rule for flagged names.
> **What that change also lets in today:** no other name of the 75 was stopped by the volume rule alone; net today: +0.49R from 1 breakout. One case proves nothing.

**Other names that moved 5% or more open to close:** CIFR -5.9%, down, no breakout.

**Bot's watch-only rows:** IONQ (gap +7.5%, PM RVOL 3.51), filtered as below its 200-day, lost 1.02R in both the bot's row and the log. MRSH (ADR20 1.8%) never broke out.

**Today's trades vs the alternatives:** the bot traded RBRK (version A, +$4.48, +0.02R); RBRK is outside the 75 names of this log. The skipped MRNA did better in the simulation. No name was ranked out.

**Trend so far:** 18 days in the log after the Dec 21, 28, 29 and 30 backfill; decision after 20-30 days. Of the buckets with 10 or more breakouts, the best mean R is screen: below 200d at -0.08R (396 breakouts; its volume-rule-met subset is 42 at -0.01R). screen: ADR20 < 3% (32) and morning: gap >= 3% (80) are both at -0.19R. Every other bucket is too few to read.

**Candidate changes to keep tracking:**
1. First-to-trigger (the first 2 names to break out take the 2 slots).
2. Rank by premarket RVOL.
3. ADR20 floor 2.5% for gappers.
4. A 200-day exception for strong gappers.
5. Recent listings (fewer than 200 daily bars) graded on the 50-day instead (all cases are CBRS; tracking only).

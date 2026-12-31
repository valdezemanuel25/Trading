### Missed trades (2026-12-31)
SPY Sideways; normal risk $125. Breakouts under the bot's rule: 9 of 75 names; profitable and not traded: 0. All breakouts together: -6.20R (A).
One day proves nothing: the log adds up across days (missed-summary.md). No rule change before the user decides.

No profitable breakout outside the bot's trades.

## Review (Claude, 2026-12-31)
The bot's end-of-day files are complete (report.md, and day.json with eod_done true), but its 9:15 scan only ran at 10:34 ET because the morning job started late. 9 of 75 names broke out and all 9 lost in the simulation: -6.20R in all (version A, $125 risk).

> **Best of the names not traded: RIVN, +0.2% open to close.** Sim A -0.06R (-$7), B -0.04R; volume rule not met for A (PM RVOL 0.22), unknown for B.
> **Why it was missed:** below 200d: close 12.73 vs 200d 14.84. It also did not gap (+0.2%).
> **What would pick up trades like it:** dropping the 200-day rule and the 3% gap rule together, which is not one of the tracked candidates.
> **What that change also lets in today:** the other 8 breakouts, GME -0.15R, NFLX -0.20R, TSLA -0.23R, DELL -1.07R, SNDK -1.07R, QCOM -1.11R, TTWO -1.14R, AVGO -1.15R; net today with RIVN: -6.20R.

No name in the 75 moved 5% or more open to close. The four that gapped 3% or more (MSTR +6.4%, BMNR +5.7%, CRCL +4.2%, COIN +3.7%) are all below their 200-day, had no breakout, and closed 2.3% to 4.1% below their open. A 200-day exception for strong gappers would have made no trade among the 75 today.

**Bot's watch-only rows:** seven filtered names. Only HL (outside the 75) broke out: A -1.08R (volume rule met, PM RVOL 3.30), B -0.60R (intraday RVOL 1.19, not met). FCX gapped +11.1% on PM RVOL 35.6 but never broke out.

**Today's trades vs the alternatives:** no trades. RBRK, the only pick, peaked at 170.59 in regular hours against a premarket high of 177.77, so it never triggered and an on-time scan would not have bought it. No name was ranked out. A vs B did not matter.

**Trend so far:** Day 19 of the log; decision after 20-30 days. Of the buckets with 10 or more breakouts, the best mean R is screen: below 200d at -0.09R (403 breakouts; its volume-rule-met subset is 42 at -0.01R). screen: ADR20 < 3% is at -0.19R (32) and morning: gap >= 3% is the worst at -0.20R (82). Every other bucket is too few to read.

**Candidate changes to keep tracking:**
1. First-to-trigger (the first 2 names to break out take the 2 slots).
2. Rank by premarket RVOL.
3. ADR20 floor 2.5% for gappers.
4. A 200-day exception for strong gappers.
5. Recent listings (fewer than 200 daily bars) graded on the 50-day instead (all cases are CBRS; tracking only).

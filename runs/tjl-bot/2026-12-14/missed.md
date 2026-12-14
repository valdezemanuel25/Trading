### Missed trades (2026-12-14)
SPY Trend down; normal risk $125. Breakouts under the bot's rule: 15 of 75 names; profitable and not traded: 0. All breakouts together: -11.60R (A).
One day proves nothing: the log adds up across days (missed-summary.md). No rule change before the user decides.

No profitable breakout outside the bot's trades.

## Review (Claude, 2026-12-14)
No profitable breakout today: 15 names broke out under the bot's rule and every one lost in the simulation (-11.60R in all, version A). Below are the least-bad breakout and the one name that moved 5%+ open to close.

> **Missed +2.2% (open to close) on NOW.** Sim A -0.15R (-$19), B -0.11R; volume rule not met (PM RVOL 0.73).
> **Why it was missed:** below 200d: close 75.55 vs 200d 112.03 (gap +1.6%, also under the 3% gap rule).
> **What would pick up trades like it:** none worth tracking: it lost even if taken.
> **What that change also lets in today:** n/a.

> **Missed +5.3% (open to close) on CIEN.** Sim A -0.37R (-$46), B -0.35R; volume rule not met (PM RVOL 0.53).
> **Why it was missed:** below 200d: close 243.01 vs 200d 403.11; no gap (-0.2%), so it also fails gap >= 3%.
> **What would pick up trades like it:** dropping the 200-day screen (and the gap rule) for non-gappers; it still lost because the 10:00 entry (259.94) was near the day's high and the stop (236.00) was far below.
> **What that change also lets in today:** the other 12 below-200d breakouts (STX -0.33, WDC -0.32, NOW -0.15, VST -0.34, SNDK -0.90, DELL -0.90, TER -1.04, BMNR -1.06, AMD -1.03, GME -1.05, LRCX -1.05, MU -0.95); net today for the bucket: -9.48R.

**Today's trades vs the alternatives:** no trades; the final names BB and CRWD (both added by the 9:35/9:40 recheck) never broke out, and no name was ranked out (`unranked` empty). Every alternative that did break out lost, so standing aside was the better result today. A vs B did not matter (both negative on every name).

**Trend so far:** Day 8 of the log; decision after 20-30 days. Largest buckets: `screen: below 200d` 148 breakouts, mean -0.22R; `morning: gap >= 3%` 31, mean -0.28R (worst mean of the readable buckets); `screen: ADR20 < 3%` 11, mean -0.27R. The positive buckets (`no 200d SMA`, 1 each) and `unranked` (1) and `traded` (2) are too few to read.

**Candidate changes to keep tracking (unchanged):**
1. First-to-trigger (the first 2 names to break out take the 2 slots).
2. Rank by premarket RVOL.
3. ADR20 floor 2.5% for gappers.
4. A 200-day exception for strong gappers.

Today: RKLB was the only 3%+ gapper the 200-day screen removed (+3.1% gap on a $591M Viasat satellite-bus contract, PM RVOL 0.7 per the bot's watch row); it never broke out under the rule and closed -1.9% from the open, so candidate 4 would not have changed today.

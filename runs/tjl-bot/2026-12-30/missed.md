### Missed trades (2026-12-30)
SPY Trend up; normal risk $125. Breakouts under the bot's rule: 8 of 75 names; profitable and not traded: 1. All breakouts together: -4.54R (A).
One day proves nothing: the log adds up across days (missed-summary.md). No rule change before the user decides.

| Ticker | Day / open-close / open-high | A | B | Excluded by | PM RVOL |
|---|---|---|---|---|---|
| IONQ | +5.8% / +2.8% / +4.6% | 11:25 +0.21R ($+26) | 11:25 +0.18R ($+23) | daily screen: below 200d (close 32.05 vs 200d 40.31, ADR20 9.2%) | 3.0 |

## Review (Claude, 2026-12-30; backfilled 2026-12-30 after Webull was reconnected)
The bot's files were all there (report.md, and day.json with eod_done true). 8 of 75 names broke out, 2 were profitable (BB, which the bot traded, and IONQ), and all breakouts together made -4.54R. Sims use $125 risk (outside the SPY rule).

> **Missed +2.8% (open to close) on IONQ.** Sim A +0.21R (+$26), B +0.18R; volume rule met (PM RVOL 3.04; intraday RVOL 2.24).
> **Why it was missed:** below 200d: close 32.05 vs 200d 40.31. It gapped +4.1%.
> **What would pick up trades like it:** a 200-day exception for gaps >= 3% (candidate 4 as tracked needs PM RVOL >= 5 and would not admit it).
> **What that change also lets in today:** nothing else in the 75 broke out (BMNR gapped 3%+ but had no breakout); net today: +0.21R from 1 breakout. The same change would have lost 1.02R on IONQ the day before.

**Other names that moved 5% or more open to close:** BB +5.8% (traded). IREN -9.8%, CIFR -7.0%, USAR -6.8%, CRCL -5.3% and BMNR -5.1% were down and did not break out.

**Bot's watch-only rows:** five names outside the 75 were ranked out. Version A: NTSK +0.16R, RBRK +0.06R, S -0.14R, OKTA -0.58R, AKAM -1.05R; together -1.55R. ZS, filtered, lost 1.04R.

**Today's trades vs the alternatives:** BB (version B, +$12.08, +0.10R) beat four of the five names ranked out, and all five together. Skipping CRWD on volume saved 0.68R (A) or 0.53R (B). Version A would have done slightly better on BB (+0.22R vs +0.18R simulated). The bot closed BB at 15:51 only because earnings.json was 6 days old, so its overnight result is unknown.

**Trend so far:** 18 days in the log after the Dec 21, 28, 29 and 30 backfill; decision after 20-30 days. Of the buckets with 10 or more breakouts, the best mean R is screen: below 200d at -0.08R (396 breakouts; its volume-rule-met subset is 42 at -0.01R). screen: ADR20 < 3% (32) and morning: gap >= 3% (80) are both at -0.19R. Every other bucket is too few to read.

**Candidate changes to keep tracking:**
1. First-to-trigger (the first 2 names to break out take the 2 slots).
2. Rank by premarket RVOL.
3. ADR20 floor 2.5% for gappers.
4. A 200-day exception for strong gappers.
5. Recent listings (fewer than 200 daily bars) graded on the 50-day instead (all cases are CBRS; tracking only).

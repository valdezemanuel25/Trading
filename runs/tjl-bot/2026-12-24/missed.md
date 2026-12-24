### Missed trades (2026-12-24)
SPY ?; normal risk $125. Breakouts under the bot's rule: 0 of 75 names; profitable and not traded: 0. All breakouts together: +0.00R (A).
One day proves nothing: the log adds up across days (missed-summary.md). No rule change before the user decides.

No profitable breakout outside the bot's trades.

## Review (Claude, 2026-12-24)
**Half day (13:00 close): the bot takes no new trades and wrote no morning scan, so every name reads "no data" and the table above shows 0 breakouts. That is a gap in the log's inputs, not a quiet market.** `missed.json` and `missed-log.jsonl` hold nothing for today.

The numbers below are a **side calculation, not in the log**: the same `tjl.shadow` breakout and exit code on today's Webull bars, with Webull's prior close, and the daily screen from the bot's 2026-12-23 scan (one session old). Trades still open are marked at the last bar (12:55), not 15:50, so they don't compare with other days. $ at the $125 half risk. Result: 34 of the 75 names broke out, 11 were profitable, sum A -5.27R.

> **Missed +14.6% (open to close) on USAR.** Sim A +0.95R (+$119), B +0.79R; volume rule met (PM RVOL 3.0).
> **Why it was missed:** half day, no trades. On a normal day also below 200d: close 5.58 vs 200d 16.40, and it gapped down (-8.1%).
> **What would pick up trades like it:** only dropping the 200-day screen and the gap rule together.
> **What that change also lets in today:** with the volume rule kept, BX +0.35R and CIFR -0.45R; net today: +0.85R from 3.

> **Missed +4.2% (open to close) on GME.** Sim A +0.84R (+$105), B +0.53R; volume rule not met (PM RVOL 0.15).
> **Why it was missed:** half day. Also below 200d: close 20.54 vs 200d 22.84; no gap (+0.5%).
> **What would pick up trades like it:** only dropping the 200-day screen, the gap rule and the volume rule together.
> **What that change also lets in today:** all 24 below-200d breakouts (23 besides GME); net today: -4.18R.

> **Missed +9.6% (open to close) on IREN.** Sim A +0.49R (+$61), B +0.22R; volume rule not met (PM RVOL 0.44).
> **Why it was missed:** half day. Also below 200d: close 12.34 vs 200d 38.77; no gap (-0.3%).
> **What would pick up trades like it:** the same three-rule change as GME.
> **What that change also lets in today:** the same 24 breakouts, -4.18R.

> **Missed +3.2% (open to close) on MSTR.** Sim A +0.49R (+$61), B +0.20R; volume rule not met (PM RVOL 0.73).
> **Why it was missed:** half day. Also below 200d: close 61.51 vs 200d 125.05. It gapped +4.4%.
> **What would pick up trades like it:** a 200-day exception for gaps >= 3% without a volume rule (candidate 4 as tracked, PM RVOL >= 5, would not admit it).
> **What that change also lets in today:** COIN -0.18R, BMNR -0.22R (HOOD and CRCL gapped 3%+ but never broke out); net today: +0.09R from 3.

> **Missed +2.9% (open to close) on DKNG.** Sim A +0.38R (+$48), B +0.20R; volume rule not met (PM RVOL 0.06).
> **Why it was missed:** half day. Also below 200d: close 17.25 vs 200d 22.71; no gap (+0.2%).
> **What would pick up trades like it:** the same three-rule change as GME.
> **What that change also lets in today:** the same 24 breakouts, -4.18R.

**Today's trades vs the alternatives:** no trades and no ranking, so nothing to compare. No name that passed the 2026-12-23 daily screen gapped 3%+ at 9:00.

**Trend so far:** Day 14 of the log (today adds no rows); decision after 20-30 days. Of the buckets with 10 or more breakouts, the best mean R is screen: below 200d at -0.07R (339 breakouts; volume-rule-met subset 36 at +0.07R), and the worst is morning: gap >= 3% at -0.17R (65). screen: ADR20 < 3% has 23 at -0.16R. Every other bucket is too few to read. 2026-12-21 also has no log: no daily report was saved that day.

**Candidate changes to keep tracking:**
1. First-to-trigger (the first 2 names to break out take the 2 slots).
2. Rank by premarket RVOL.
3. ADR20 floor 2.5% for gappers.
4. A 200-day exception for strong gappers.
5. Recent listings (fewer than 200 daily bars) graded on the 50-day instead (all cases are CBRS; tracking only).

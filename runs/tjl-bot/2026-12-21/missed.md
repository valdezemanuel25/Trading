### Missed trades (2026-12-21)
SPY Sideways; normal risk $125. Breakouts under the bot's rule: 19 of 75 names; profitable and not traded: 10. All breakouts together: -1.03R (A).
One day proves nothing: the log adds up across days (missed-summary.md). No rule change before the user decides.

| Ticker | Day / open-close / open-high | A | B | Excluded by | PM RVOL |
|---|---|---|---|---|---|
| RIVN | +10.3% / +8.8% / +9.5% | 10:00 +0.81R ($+102) vol no | 10:05 +0.69R ($+87) vol ? | daily screen: below 200d (close 12.57 vs 200d 14.93, ADR20 5.7%) | 0.7 |
| NET | +6.2% / +4.8% / +4.8% | 10:10 +0.81R ($+101) vol no | 10:10 +0.59R ($+74) vol ? | morning rules: fails gap >= 3%, above prior-day high (gap +1.8%) | 0.5 |
| CVX | +1.8% / +1.4% / +1.4% | 10:00 +0.73R ($+91) vol no | 10:05 +0.31R ($+39) vol ? | daily screen: ADR20 < 3% (close 200.57 vs 200d 198.71, ADR20 1.7%) | 0.1 |
| COIN | +3.4% / +3.0% / +4.8% | 10:00 +0.59R ($+74) vol no | 10:05 +0.27R ($+33) vol ? | daily screen: below 200d (close 93.67 vs 200d 165.58, ADR20 6.2%) | 0.3 |
| BB | +5.3% / +3.3% / +3.7% | 12:45 +0.18R ($+23) | 12:45 +0.15R ($+18) vol ? | morning rules: fails gap >= 3%, above prior-day high (gap +1.3%) | 1.6 |
| BX | +1.7% / +1.3% / +1.7% | 12:50 +0.16R ($+20) vol no | 12:50 +0.09R ($+12) vol ? | daily screen: below 200d (close 113.67 vs 200d 121.49, ADR20 3.2%) | 0.1 |
| HOOD | +2.6% / +0.7% / +1.8% | 10:55 +0.09R ($+11) vol no | 10:55 +0.07R ($+8) vol ? | daily screen: below 200d (close 73.14 vs 200d 90.16, ADR20 5.6%) | 0.3 |
| MELI | +2.2% / +1.7% / +2.0% | 10:00 +0.07R ($+8) vol no | 12:35 +0.02R ($+3) vol ? | daily screen: below 200d, avg vol < 1M (close 1456.64 vs 200d 1725.30, ADR20 3.3%) | 0.7 |
| AAPL | +1.3% / +1.7% / +1.9% | 10:55 +0.04R ($+5) vol no | 10:55 +0.03R ($+3) vol ? | daily screen: ADR20 < 3% (close 337.76 vs 200d 310.65, ADR20 2.1%) | 0.4 |
| NFLX | +2.5% / +1.9% / +2.3% | 10:00 +0.02R ($+2) | 10:45 -0.09R ($-11) vol ? | daily screen: below 200d (close 61.53 vs 200d 77.63, ADR20 3.3%) | 4.8 |

## Review (Claude, 2026-12-21; backfilled 2026-12-30 after Webull was reconnected)
The bot's files were all there (report.md, and day.json with eod_done true). 19 of 75 names broke out, 10 were profitable, and all breakouts together made -1.03R. All sims use $125 risk (SPY Sideways).

> **Missed +8.8% (open to close) on RIVN.** Sim A +0.81R (+$102, carry marked 15:50), B +0.69R; volume rule not met (PM RVOL 0.70).
> **Why it was missed:** below 200d: close 12.57 vs 200d 14.93. No gap (+0.4%).
> **What would pick up trades like it:** only dropping the 200-day screen, the gap rule and the volume rule together.
> **What that change also lets in today:** all 13 below-200d breakouts (12 besides RIVN); net today: -0.84R.

> **Missed +4.8% (open to close) on NET.** Sim A +0.81R (+$101), B +0.59R; volume rule not met (PM RVOL 0.5).
> **Why it was missed:** gap +1.8% vs the 3% minimum, and not above the prior-day high.
> **What would pick up trades like it:** dropping the gap, prior-day-high and volume rules together.
> **What that change also lets in today:** all 3 breakouts stopped by the morning rules: BB +0.18R, META -1.10R; net today: -0.10R from 3.

> **Missed +1.4% (open to close) on CVX.** Sim A +0.73R (+$91), B +0.31R; volume rule not met (PM RVOL 0.1).
> **Why it was missed:** ADR20 1.7% vs the 3% minimum.
> **What would pick up trades like it:** dropping the ADR20 floor, the gap rule and the volume rule together (candidate 3's 2.5% floor would not admit it).
> **What that change also lets in today:** AAPL +0.04R, MSFT -0.86R; net today: -0.09R from 3.

> **Missed +3.0% (open to close) on COIN.** Sim A +0.59R (+$74), B +0.27R; volume rule not met (PM RVOL 0.3).
> **Why it was missed:** below 200d: close 93.67 vs 200d 165.58.
> **What would pick up trades like it:** the same three-rule change as RIVN.
> **What that change also lets in today:** all 13 below-200d breakouts (12 besides COIN); net today: -0.84R.

**Other names that moved 5% or more open to close:** IREN -7.9%, CIFR -7.0% and NBIS -6.5%, all down and none broke out.

**Bot's watch-only rows:** VST (gap +5.4%, PM RVOL 13.66), GOOGL, ORCL and BABA gapped 3%+ but were below their 200-day. None broke out in the log or in the bot's rows, so the filter cost nothing.

**Today's trades vs the alternatives:** the bot traded U (version B, -$15.39, about -0.12R); U is outside the 75 names of this log. TWST, the other pick, never broke out. No name was ranked out, so there is nothing to compare; U was too light in the premarket (RVOL 1.09) for version A.

**Trend so far:** 18 days in the log after the Dec 21, 28, 29 and 30 backfill; decision after 20-30 days. Of the buckets with 10 or more breakouts, the best mean R is screen: below 200d at -0.08R (396 breakouts; its volume-rule-met subset is 42 at -0.01R). screen: ADR20 < 3% (32) and morning: gap >= 3% (80) are both at -0.19R. Every other bucket is too few to read.

**Candidate changes to keep tracking:**
1. First-to-trigger (the first 2 names to break out take the 2 slots).
2. Rank by premarket RVOL.
3. ADR20 floor 2.5% for gappers.
4. A 200-day exception for strong gappers.
5. Recent listings (fewer than 200 daily bars) graded on the 50-day instead (all cases are CBRS; tracking only).

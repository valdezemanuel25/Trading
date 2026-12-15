### Missed trades (2026-12-15)
SPY Trend down; normal risk $125. Breakouts under the bot's rule: 24 of 75 names; profitable and not traded: 7. All breakouts together: -8.02R (A).
One day proves nothing: the log adds up across days (missed-summary.md). No rule change before the user decides.

| Ticker | Day / open-close / open-high | A | B | Excluded by | PM RVOL |
|---|---|---|---|---|---|
| ZM | +2.2% / +2.0% / +2.8% | 10:20 +1.00R ($+125) vol no | 10:20 +0.64R ($+80) vol ? | daily screen: below 200d (close 86.84 vs 200d 92.42, ADR20 4.9%) | 0.0 |
| IONQ | +4.8% / +5.0% / +7.6% | 10:40 +0.35R ($+44) vol no | 10:40 +0.29R ($+37) vol ? | daily screen: below 200d (close 28.40 vs 200d 40.48, ADR20 10.1%) | 0.2 |
| AMD | +1.8% / +1.2% / +3.7% | 13:00 +0.13R ($+16) vol no | 13:00 +0.10R ($+13) vol ? | daily screen: below 200d (close 408.50 vs 200d 446.85, ADR20 7.5%) | 1.4 |
| RDDT | +2.1% / +4.6% / +5.2% | 11:35 +0.10R ($+13) | 11:35 +0.09R ($+12) vol ? | daily screen: below 200d (close 94.11 vs 200d 148.15, ADR20 5.0%) | 2.5 |
| PANW | +2.2% / +0.9% / +2.8% | 10:20 +0.08R ($+10) vol no | 10:20 +0.07R ($+8) vol ? | morning rules: fails gap >= 3%, above prior-day high (gap +1.5%) | 0.3 |
| CRWD | +1.9% / +0.4% / +2.8% | 11:10 +0.05R ($+6) | 11:10 +0.04R ($+5) vol ? | morning rules: fails gap >= 3%, above prior-day high (gap +1.3%) | 2.9 |
| BB | +4.7% / +0.5% / +3.5% | 10:40 +0.04R ($+4) vol no | 10:40 +0.03R ($+3) vol ? | A: PM RVOL > 1.5; B: RVOL >= 2.0 (14d, same time) | 1.1 |

## Review (Claude, 2026-12-15)
24 names broke out under the bot's rule; 7 profitable ones were not traded, and all breakouts together came to -8.02R (version A). The table below is a bar simulation, not fills.

> **Missed +2.0% (open to close) on ZM.** Sim A +1.00R (+$125), B +0.64R; volume rule not met (PM RVOL 0.0).
> **Why it was missed:** below 200d: close 86.84 vs 200d 92.42; no gap (-0.2%), so it also fails gap >= 3%.
> **What would pick up trades like it:** dropping the 200-day screen (and the gap rule) for non-gappers.
> **What that change also lets in today:** the other 17 below-200d breakouts (IONQ +0.35, AMD +0.13, RDDT +0.10, DKNG -0.01, ORCL -0.09, HIMS -0.32, CRWV -0.45, GME -0.50, TWST -0.52, BMNR -0.64, IREN -0.64, CIEN -0.84, RKLB -1.04, WDC -1.05, MU -1.05, RIVN -1.06, ASML -1.11); net today for the bucket: -7.72R.

> **Missed +5.0% (open to close) on IONQ.** Sim A +0.35R (+$44), B +0.29R; volume rule not met (PM RVOL 0.2).
> **Why it was missed:** below 200d: close 28.40 vs 200d 40.48; no gap (-0.3%).
> **What would pick up trades like it:** the same 200-day/gap change as ZM.
> **What that change also lets in today:** same 18-name bucket as above; net -7.72R.

> **Missed +5.2% (open to close) on ORCL.** Sim A -0.09R (-$12), B -0.08R; volume rule met (PM RVOL 6.67, bot's watch row; intraday RVOL 3.87).
> **Why it was missed:** below 200d: close 98.60 vs 200d 149.46 (gap +5.3% on fiscal Q2 earnings beat and "AI build-out fully funded").
> **What would pick up trades like it:** candidate 4, a 200-day exception for strong gappers (gap >= 3% with high PM RVOL).
> **What that change also lets in today:** ORCL was the only 3%+ gapper the 200-day screen removed; net today -0.09R (breakout only at 11:50, faded to the close).

> **Missed +1.2% (open to close) on AMD.** Sim A +0.13R (+$16), B +0.10R; volume rule not met (PM RVOL 1.4).
> **Why it was missed:** below 200d: close 408.50 vs 200d 446.85; gap +0.9%.
> **What would pick up trades like it:** the 200-day/gap change as ZM.
> **What that change also lets in today:** same bucket, net -7.72R.

> **Missed +4.6% (open to close) on RDDT.** Sim A +0.10R (+$13), B +0.09R; volume rule met (PM RVOL 2.5).
> **Why it was missed:** below 200d: close 94.11 vs 200d 148.15; gapped down -2.7%.
> **What would pick up trades like it:** a 200-day exception for names with PM RVOL > 1.5 regardless of gap.
> **What that change also lets in today:** CRWV -0.45, ORCL -0.09 (plus RDDT +0.10); net today -0.44R.

Down-movers of 5%+ open to close (USAR -10.8%, CRCL -5.8%, MRNA -5.5%, SNDK -5.3%) never broke out under the rule.

**Today's trades vs the alternatives:** NET (+0.37R real, sim A +0.32R) was the second-best breakout of the day and the best that passed the screens; no name was ranked out (`unranked` empty). BB was correctly skipped (sim -0.02R). A vs B barely mattered (A +0.32R vs B +0.28R on NET).

**Trend so far:** Day 9 of the log; decision after 20-30 days. Readable buckets: `screen: below 200d` 166 breakouts, mean -0.24R (least bad); `morning: gap >= 3%` 34, mean -0.27R and `screen: ADR20 < 3%` 11, mean -0.27R (worst). `traded` (3), `unranked` (1), `setup not taken` (1) and the `no 200d SMA` rows (1 each) are too few to read.

**Candidate changes to keep tracking (unchanged):**
1. First-to-trigger (the first 2 names to break out take the 2 slots).
2. Rank by premarket RVOL.
3. ADR20 floor 2.5% for gappers.
4. A 200-day exception for strong gappers.

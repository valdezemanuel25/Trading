### Missed trades (2026-12-09)
SPY Trend down; normal risk $125. Breakouts under the bot's rule: 41 of 75 names; profitable and not traded: 8. All breakouts together: -17.89R (A).
One day proves nothing: the log adds up across days (missed-summary.md). No rule change before the user decides.

| Ticker | Day / open-close / open-high | A | B | Excluded by | PM RVOL |
|---|---|---|---|---|---|
| CIFR | +14.7% / +14.1% / +14.5% | 10:05 +0.84R ($+106) vol no | 10:05 +0.71R ($+89) vol ? | daily screen: below 200d (close 6.58 vs 200d 16.46, ADR20 11.9%) | 0.6 |
| VST | +4.6% / +5.0% / +5.1% | 14:55 +0.72R ($+91) vol no | 14:55 +0.58R ($+73) vol ? | daily screen: below 200d (close 131.05 vs 200d 149.23, ADR20 3.9%) | 0.1 |
| CBRS | +10.2% / +10.6% / +10.6% | 10:20 +0.31R ($+39) vol no | 10:20 +0.27R ($+33) vol ? | daily screen: no 200d SMA (144 bars) (ADR20 10.4%) | 0.1 |
| WDC | +5.6% / +7.0% / +7.2% | 10:10 +0.23R ($+28) vol no | 10:10 +0.18R ($+23) vol ? | daily screen: below 200d (close 298.52 vs 200d 423.63, ADR20 6.7%) | 1.4 |
| SNDK | +4.3% / +6.3% / +7.4% | 10:05 -0.09R ($-11) vol no | 10:05 +0.19R ($+23) vol ? | daily screen: below 200d (close 89.60 vs 200d 161.45, ADR20 10.0%) | 0.8 |
| IREN | +7.0% / +7.2% / +7.6% | 10:05 +0.17R ($+22) vol no | 10:05 +0.15R ($+19) vol ? | daily screen: below 200d (close 13.35 vs 200d 40.20, ADR20 11.2%) | 0.4 |
| STX | +4.7% / +5.5% / +5.6% | 10:20 +0.15R ($+19) | 10:20 +0.12R ($+15) vol ? | daily screen: below 200d (close 513.79 vs 200d 709.41, ADR20 6.8%) | 1.6 |
| NBIS | +8.2% / +8.2% / +8.3% | 10:05 +0.14R ($+17) vol no | 10:05 +0.12R ($+14) vol ? | daily screen: below 200d (close 92.53 vs 200d 179.80, ADR20 11.0%) | 0.4 |

## Review (Claude, 2026-12-09)
No trades today: the 9:15 plan had no names (SPY Trend down; the 4 gappers were all crypto names below their 200-day). Crypto and storage/miner names rallied from the open, but almost none of them gapped, so the gap rule would have excluded them even without the 200-day screen.

> **Missed +14.1% (open to close) on CIFR.** Sim A +0.84R (+$106), B +0.71R; volume rule not met (PM RVOL 0.6).
> **Why it was missed:** below 200d: close 6.58 vs 200d 16.46; it also gapped only +1.2% (gap rule needs 3%).
> **What would pick up trades like it:** a 200-day exception plus no gap requirement for high-ADR names (ADR20 >= 8%) on an intraday breakout.
> **What that change also lets in today:** 10 other below-200d breakouts with ADR20 >= 8%: IREN +0.17R, NBIS +0.14R, DELL -0.08R, COHR -0.08R, SNDK -0.09R, AAOI -0.16R, CRWV -0.37R, BE -0.59R, IONQ -1.03R, CRDO -1.03R; net today with CIFR: -2.28R.

> **Missed +5.0% (open to close) on VST.** Sim A +0.72R (+$91), B +0.58R; volume rule not met (PM RVOL 0.1).
> **Why it was missed:** below 200d: close 131.05 vs 200d 149.23; gap -0.4% (needs 3%).
> **What would pick up trades like it:** none that fits the strategy: a late (14:55) breakout with no gap and no premarket volume.
> **What that change also lets in today:** dropping both the 200-day and gap rules admits all 36 below-200d breakouts: -15.92R.

> **Missed +10.6% (open to close) on CBRS.** Sim A +0.31R (+$39), B +0.27R; volume rule not met (PM RVOL 0.1).
> **Why it was missed:** no 200d SMA (144 bars of history); gap -0.4%.
> **What would pick up trades like it:** treat recent listings with < 200 bars by a shorter average (e.g. 100-day).
> **What that change also lets in today:** only CBRS (+0.31R), but it still fails the gap rule; on 2026-12-03 the same bucket had one +0.79R name.

> **Missed +7.0% (open to close) on WDC.** Sim A +0.23R (+$28), B +0.18R; volume rule not met (PM RVOL 1.4).
> **Why it was missed:** below 200d: close 298.52 vs 200d 423.63; gap -0.6%.
> **What would pick up trades like it:** a 200-day exception for names with PM RVOL >= 1.4 (no gap).
> **What that change also lets in today:** STX +0.15R (PM RVOL 1.6, the only name meeting the A volume rule); net today +0.38R.

> **Missed +5.5% (open to close) on STX.** Sim A +0.15R (+$19), B +0.12R; volume rule met (PM RVOL 1.6).
> **Why it was missed:** below 200d: close 513.79 vs 200d 709.41; gap -0.8%.
> **What would pick up trades like it:** same as WDC.
> **What that change also lets in today:** WDC +0.23R; net +0.38R.

Other names up 5%+ open to close that lost under the rule (all below 200d, none gapped 3%): MU +11.3% (-0.12R), USAR +9.6% (no breakout), COHR +6.8% (-0.08R), AAOI +6.6% (-0.16R), SNDK +6.3% (A -0.09R, B +0.19R), ARM +5.7% (-0.13R), AMD +5.4% (-0.19R), LITE +5.3% (-0.39R), INTC +5.2% (-0.47R), SMCI +5.2% (-0.39R), MRVL +5.1% (-0.49R). The 4 gappers the bot filtered all lost: MSTR -0.39R, COIN -0.49R, CRCL -1.03R (stop), BMNR -1.04R (stop): -2.94R together, so the 200-day screen was right on them today.

**Bot's watch rows vs this log:** the bot's watch-only rows say "no breakout" for MSTR, COIN, CRCL and BMNR, but on Webull bars all four broke out at 10:00-10:05 and lost. The bot wrote its report at 9:15 (no names, job ended), before any regular-session bar existed, so its watch simulation had nothing to run on. This log's numbers are the ones to use for these four.

**Today's trades vs the alternatives:** no trades and no ranked-out names; version A vs B didn't matter (B was a bit better on most names, by 0.02-0.07R; SNDK flipped from -0.09R to +0.19R).

**Trend so far:** Day 5 of the log; decision after 20-30 days. Best mean R: "screen: no 200d SMA" (2 breakouts, +0.31 and +0.79R; too few to read). Worst sizable buckets: "screen: ADR20 < 3%" -0.27R mean over 10 (too few to read) and "screen: below 200d" -0.25R mean over 103 breakouts (28% win), the only bucket large enough to read: so far it supports keeping the 200-day screen.

**Candidate changes to keep tracking** (no change adopted; the user decides):
1. First-to-trigger (the first 2 names to break out take the 2 slots).
2. Rank by premarket RVOL.
3. ADR20 floor 2.5% for gappers.
4. A 200-day exception for strong gappers.

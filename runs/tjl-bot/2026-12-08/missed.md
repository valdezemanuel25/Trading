### Missed trades (2026-12-08)
SPY Trend down; normal risk $125. Breakouts under the bot's rule: 20 of 75 names; profitable and not traded: 8. All breakouts together: -1.66R (A).
One day proves nothing: the log adds up across days (missed-summary.md). No rule change before the user decides.

| Ticker | Day / open-close / open-high | A | B | Excluded by | PM RVOL |
|---|---|---|---|---|---|
| SOFI | +3.1% / +2.4% / +2.8% | 13:05 +0.55R ($+69) vol no | 13:05 +0.37R ($+46) vol ? | daily screen: below 200d (close 12.69 vs 200d 16.80, ADR20 4.6%) | 0.4 |
| IBM | +6.8% / +6.5% / +6.7% | 11:30 +0.51R ($+64) vol no | 11:30 +0.42R ($+53) vol ? | daily screen: ADR20 < 3% (close 268.08 vs 200d 243.99, ADR20 3.0%) | 0.4 |
| RKLB | +4.9% / +3.6% / +4.1% | 12:30 +0.32R ($+40) vol no | 12:30 +0.27R ($+34) vol ? | daily screen: below 200d (close 54.49 vs 200d 76.82, ADR20 8.9%) | 0.4 |
| BB | +8.6% / +6.3% / +6.6% | 10:35 +0.30R ($+37) vol no | 10:35 +0.29R ($+37) vol ? | morning rules: fails gap >= 3%, above prior-day high (gap +0.6%) | 0.2 |
| TWST | +5.0% / +3.8% / +6.6% | 10:00 +0.21R ($+26) vol no | 10:05 +0.12R ($+15) vol ? | morning rules: fails gap >= 3%, premarket vol >= 20k (gap +1.1%) | 0.2 |
| ZM | +7.6% / +7.2% / +7.2% | 10:00 +0.09R ($+11) vol no | 10:20 +0.04R ($+5) vol ? | daily screen: below 200d (close 88.97 vs 200d 92.22, ADR20 5.0%) | 0.0 |
| MSFT | +4.0% / +3.3% / +3.5% | 14:15 +0.05R ($+7) vol no | 14:15 +0.05R ($+6) vol ? | daily screen: ADR20 < 3% (close 458.57 vs 200d 447.43, ADR20 2.8%) | 0.1 |
| VST | +1.4% / +1.8% / +1.9% | 14:15 +0.05R ($+7) vol no | 14:15 +0.04R ($+5) vol ? | daily screen: below 200d (close 129.21 vs 200d 149.41, ADR20 4.1%) | 0.2 |

## Review (Claude, 2026-12-08)
No name in the universe gapped 3% or more today (Webull agrees: 0 gappers), so the bot had no final names and the funnel stopped at the gap rule for every name that passed the daily screen. Every breakout below came from a non-gapper; any change that catches them has to drop or loosen the gap rule, and that lets in all of today's breakouts. SPY Trend down, so risk is $125.

> **Missed +2.4% (open to close) on SOFI.** Sim A +0.55R (+$69), B +0.37R; volume rule not met (PM RVOL 0.4).
> **Why it was missed:** below 200d: close 12.69 vs 200d 16.80; also gap +0.3% vs 3%.
> **What would pick up trades like it:** no 200d screen and no gap rule (breakouts of any screened name).
> **What that change also lets in today:** all other 19 breakouts (IBM +0.51, RKLB +0.32, BB +0.30, TWST +0.21, ZM +0.09, MSFT +0.05, VST +0.05, DKNG -0.10, NOK -0.11, CRCL -0.12, TTWO -0.13, AAPL -0.14, ICE -0.17, IONQ -0.29, NOW -0.32, NET -0.36, CRWD -0.44, PANW -0.48, GME -1.08); net today: -1.66R.

> **Missed +6.5% (open to close) on IBM.** Sim A +0.51R (+$64), B +0.42R; volume rule not met (PM RVOL 0.35).
> **Why it was missed:** ADR20 < 3%: ADR20 3.0% (just under, rounds up); also gap +0.4% vs 3%.
> **What would pick up trades like it:** ADR20 floor 2.5% (candidate 3) plus no gap rule; candidate 3 alone admits nothing today, since it only applies to gappers.
> **What that change also lets in today:** MSFT +0.05 (ADR20 2.8%) and every name that failed only the gap rule: BB +0.30, TWST +0.21, TTWO -0.13, NET -0.36, CRWD -0.44, PANW -0.48, GME -1.08; net today: -1.42R.

> **Missed +3.6% (open to close) on RKLB.** Sim A +0.32R (+$40), B +0.27R; volume rule not met (PM RVOL 0.4).
> **Why it was missed:** below 200d: close 54.49 vs 200d 76.82; also gap +1.2% vs 3%.
> **What would pick up trades like it:** a 200-day exception (candidate 4) does not apply: it is for strong gappers and RKLB gapped 1.2%. Only no 200d screen plus no gap rule catches it.
> **What that change also lets in today:** the other below-200d breakouts (SOFI +0.55, ZM +0.09, VST +0.05, DKNG -0.10, NOK -0.11, CRCL -0.12, IONQ -0.29, NOW -0.32) and the gap-rule names (BB +0.30, TWST +0.21, TTWO -0.13, NET -0.36, CRWD -0.44, PANW -0.48, GME -1.08); net today: -1.91R.

> **Missed +6.3% (open to close) on BB.** Sim A +0.30R (+$37), B +0.29R; volume rule not met (PM RVOL 0.19).
> **Why it was missed:** gap +0.6% vs 3%, and premarket not above the prior-day high.
> **What would pick up trades like it:** no gap / prior-day-high requirement for names that pass the daily screen.
> **What that change also lets in today:** TWST +0.21, TTWO -0.13, NET -0.36, CRWD -0.44, PANW -0.48, GME -1.08; net today: -1.98R.

> **Missed +7.2% (open to close) on ZM.** Sim A +0.09R (+$11), B +0.04R; volume rule not met (PM RVOL 0.01).
> **Why it was missed:** below 200d: close 88.97 vs 200d 92.22 (3.5% under); also gap +0.5% vs 3%.
> **What would pick up trades like it:** a 200d tolerance (within 5% of the 200d) plus no gap rule.
> **What that change also lets in today:** no other below-200d name is within 5%; the gap-rule names come with it (BB +0.30, TWST +0.21, TTWO -0.13, NET -0.36, CRWD -0.44, PANW -0.48, GME -1.08); net today: -1.89R.

**Today's trades vs the alternatives:** no trades and nothing unranked; sitting out beat taking breakouts at random (all 20 together -1.66R in A, about -$207 at $125 risk). Version A vs B didn't matter (B was slightly smaller on every name).

**Trend so far:** Day 4 of the log; decision after 20-30 days. Best mean R: "screen: no 200d SMA" +0.79R (1 breakout, too few to read); worst: "traded" -0.29R (2, too few to read). The only buckets with 10+ breakouts are "screen: below 200d" (67, mean -0.15R, 34% win) and "morning: gap >= 3%" (19, mean -0.18R, 37% win): both negative so far.

**Candidate changes to keep tracking:**
1. First-to-trigger (the first 2 names to break out take the 2 slots).
2. Rank by premarket RVOL.
3. ADR20 floor 2.5% for gappers.
4. A 200-day exception for strong gappers.

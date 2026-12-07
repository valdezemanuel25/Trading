### Missed trades (2026-12-07)
SPY Sideways; normal risk $125. Breakouts under the bot's rule: 11 of 75 names; profitable and not traded: 4. All breakouts together: -3.97R (A).
One day proves nothing: the log adds up across days (missed-summary.md). No rule change before the user decides.

| Ticker | Day / open-close / open-high | A | B | Excluded by | PM RVOL |
|---|---|---|---|---|---|
| COIN | +7.9% / +8.6% / +9.5% | 10:00 +0.62R ($+78) vol no | 10:05 +0.35R ($+44) vol ? | daily screen: below 200d (close 91.32 vs 200d 169.86, ADR20 5.7%) | 0.9 |
| GME | +2.0% / +1.8% / +2.6% | 11:50 +0.17R ($+21) vol no | 11:50 +0.13R ($+17) vol ? | morning rules: fails gap >= 3%, above prior-day high (gap -0.5%) | 0.5 |
| NFLX | +1.7% / +1.5% / +2.6% | 10:05 +0.14R ($+17) vol no | 10:05 +0.11R ($+13) vol ? | daily screen: below 200d, ADR20 < 3% (close 57.98 vs 200d 79.08, ADR20 2.9%) | 0.6 |
| MRNA | +2.0% / +3.9% / +4.0% | 10:05 +0.13R ($+17) vol no | 10:05 +0.11R ($+13) vol ? | morning rules: fails gap >= 3%, above prior-day high (gap -1.0%) | 0.5 |

## Review (Claude, 2026-12-07)
Bot ran (report.md present); SPY Sideways, so normal risk $125. No gappers 3%+ in the universe today, no final names, no watch-only rows in day.json.

> **Missed +8.6% (open to close) on COIN.** Sim A +0.62R (+$78), B +0.35R; volume rule not met (PM RVOL 0.9).
> **Why it was missed:** daily screen, below 200d: close 91.32 vs 200d 169.86 (also gap -0.7%, so it would fail gap >= 3% too).
> **What would pick up trades like it:** no 200-day screen for non-gappers that break the premarket high (a 200-day exception for strong gappers would not catch it: no gap).
> **What that change also lets in today:** COHR -0.01R, CRCL -0.46R, DKNG -1.07R, MELI -1.01R, NFLX +0.14R, RDDT -0.94R, ZM -1.05R (all still fail gap >= 3%); net today with COIN: -3.78R.

> **Missed +5.6% (open to close) on COHR.** Sim A -0.01R (-$1), B -0.01R; volume rule not met (PM RVOL 0.5).
> **Why it was missed:** daily screen, below 200d: close 244.30 vs 200d 296.96; gap -6.5%.
> **What would pick up trades like it:** none useful: it broke out at 10:20 and was flat by the 15:50 mark.
> **What that change also lets in today:** n/a.

> **Missed +1.8% (open to close) on GME.** Sim A +0.17R (+$21), B +0.13R; volume rule not met (PM RVOL 0.5).
> **Why it was missed:** morning rules: gap -0.5% vs >= 3%, not above prior-day high.
> **What would pick up trades like it:** drop the gap >= 3% requirement for names that pass the daily screen.
> **What that change also lets in today:** MRNA +0.13R, PLTR -0.50R; net today: -0.20R.

> **Missed +1.5% (open to close) on NFLX.** Sim A +0.14R (+$17), B +0.11R; volume rule not met (PM RVOL 0.6).
> **Why it was missed:** daily screen: below 200d (57.98 vs 79.08) and ADR20 2.9% < 3%.
> **What would pick up trades like it:** no 200d screen plus ADR20 floor 2.5% (candidate 3).
> **What that change also lets in today:** same set as the COIN entry; net -3.78R.

> **Missed +3.9% (open to close) on MRNA.** Sim A +0.13R (+$17), B +0.11R; volume rule not met (PM RVOL 0.5).
> **Why it was missed:** morning rules: gap -1.0% vs >= 3%, not above prior-day high.
> **What would pick up trades like it:** same as GME (drop gap >= 3%).
> **What that change also lets in today:** GME +0.17R, PLTR -0.50R; net today: -0.20R.

**Today's trades vs the alternatives:** no trades and no ranked-out names (nothing gapped 3%+); all 11 breakouts together were -3.97R (A), so standing aside beat taking them. A vs B did not matter (same sign on every name).

**Trend so far:** Day 3 of the log; decision after 20-30 days. Best mean R: "screen: no 200d SMA" +0.79R (1 breakout, too few to read); worst: "screen: ADR20 < 3%" -0.37R (5, too few to read). The two buckets with 10+ breakouts are both negative: below 200d -0.18R (58), gap >= 3% -0.13R (12).

**Candidate changes to keep tracking** (none adopted or dropped; the user's call):
1. First-to-trigger (the first 2 names to break out take the 2 slots).
2. Rank by premarket RVOL.
3. ADR20 floor 2.5% for gappers.
4. A 200-day exception for strong gappers.

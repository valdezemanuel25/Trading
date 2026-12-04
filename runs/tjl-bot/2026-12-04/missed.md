### Missed trades (2026-12-04)
SPY Sideways; normal risk $125. Breakouts under the bot's rule: 19 of 75 names; profitable and not traded: 1. All breakouts together: -8.54R (A).
One day proves nothing: the log adds up across days (missed-summary.md). No rule change before the user decides.

| Ticker | Day / open-close / open-high | A | B | Excluded by | PM RVOL |
|---|---|---|---|---|---|
| NET | +2.8% / +4.1% / +4.4% | 15:20 +0.22R ($+27) | 15:20 +0.18R ($+22) vol ? | morning rules: fails gap >= 3%, above prior-day high (gap -1.7%) | 1.5 |

## Review (Claude, 2026-12-04)
The bot finished normally (report.md and eod_done present). Its 9:15 plan had no names: SPY Sideways (half risk, $125), and no universe name gapped up 3%+ (Webull cross-check agrees: 0 gappers missed). `day.json` `watch` is empty, so there are no bot volume numbers to compare against.

> **Missed +4.1% (open to close) on NET.** Sim A +0.22R (+$27), B +0.18R (+$22); volume rule met for A (PM RVOL 1.51 > 1.5), unknown for B.
> **Why it was missed:** morning rules: gap -1.7% vs the 3% minimum, and not above the prior-day high. The breakout came late (15:20) and the sim is a 15:50 mark, not a closed trade.
> **What would pick up trades like it:** dropping the gap >= 3% requirement for names that pass the daily screen (breakout of PMH/HOD alone).
> **What that change also lets in today:** MRNA -0.23R, BE -0.26R, DELL -0.52R; net today with NET: -0.79R.

> **Missed +6.0% (open to close) on SNDK.** Sim A -0.11R (-$13), B -0.09R; volume rule met for A (PM RVOL 2.13), unknown for B.
> **Why it was missed:** daily screen: below 200d (close 101.12 vs 200d 161.24). It gapped down 5.1% and reversed; the rule's 11:15 breakout still lost (MFE +0.58R, timed out at 15:50).
> **What would pick up trades like it:** a 200-day exception (here it would need to cover gap-downs, unlike candidate 4, which is for strong gappers up).
> **What that change also lets in today:** CIFR -0.18R, DKNG -1.06R, IONQ -1.03R, LITE -0.23R, MRVL -0.44R, MU -0.30R, NOK -0.42R, RDDT -0.29R, RIVN -1.05R, UMC -0.43R, WDC -0.19R; net today with SNDK: -5.71R.

**Today's trades vs the alternatives:** no trades and no ranked-out names (`unranked` empty); all 19 breakouts together were -8.54R (A), so standing aside cost nothing today. A vs B didn't matter (B within ±0.2R of A on every name).

**Trend so far:** Day 2 of the log; decision after 20-30 days. Best mean R: "screen: no 200d SMA" +0.79R (1 breakout, too few to read); worst: "screen: ADR20 < 3%" -0.37R (5, too few to read). The only bucket with 10+ breakouts, "screen: below 200d", is 50 breakouts, 34% win, mean -0.13R.

**Candidate changes to keep tracking:**
1. First-to-trigger (the first 2 names to break out take the 2 slots).
2. Rank by premarket RVOL.
3. ADR20 floor 2.5% for gappers.
4. A 200-day exception for strong gappers.

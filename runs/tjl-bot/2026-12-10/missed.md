### Missed trades (2026-12-10)
SPY Sideways; normal risk $125. Breakouts under the bot's rule: 1 of 75 names; profitable and not traded: 0. All breakouts together: -1.04R (A).
One day proves nothing: the log adds up across days (missed-summary.md). No rule change before the user decides.

No profitable breakout outside the bot's trades.

## Review (Claude, 2026-12-10)
- **No missed winners today.** It was a broad down day: no universe name closed 5% or more above its open (the best was NFLX at +0.7%), and no name the bot would have accepted gapped 3% or more. The bot's 9:15 plan had no names. The Webull cross-check also found no gapper the bot missed.
- **The only breakout under the bot's rule was a loser: RKLB.** Sim A -1.04R (-$130), B -1.03R. It triggered at 10:10 at 59.61 and hit its stop at 10:35 (A) or 13:15 (B), with 0 R of favorable movement. Volume rule not met (PM RVOL 0.28). **Excluded by:** below 200d (close 58.06 vs 200d 76.69). Today the 200-day screen kept the bot out of a losing trade.
- **Today's trades vs the alternatives:** no trades and no unranked names. Version A vs B made no difference (both about -1R on RKLB).
- **Trend so far:** Day 6 of the log; decision after 20-30 days. Best mean R: "screen: no 200d SMA" (2 breakouts, +0.79 / +0.31). Worst: "unranked" (1, -0.16) and "traded" (2, -0.29 mean). Every bucket has too few breakouts to read except "morning: gap >= 3%" (22, mean -0.21R) and "screen: below 200d" (104, mean -0.26R); "screen: ADR20 < 3%" has 10 (mean -0.27R).
- **Candidate changes to keep tracking (unchanged; the user decides):** 1. First-to-trigger. 2. Rank by premarket RVOL. 3. ADR20 floor 2.5% for gappers. 4. A 200-day exception for strong gappers. None of them would have added a winner today.

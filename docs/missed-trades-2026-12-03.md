# Missed trades review: 2026-12-03 (first live day)

Read-only review. Nothing in the repo, on `tjl-state`, or at the broker was changed.

## Before you read: hindsight rules
- This is **one day**. Nothing here is validated. A change that would have caught a winner on a single day is a
  hypothesis. Every candidate below is ranked as "worth tracking", with the evidence over the next 20-30 trading days
  that would confirm or reject it. The repo's go/no-go is about 30 trades.
- For every change, the review also shows what else that change would have let in today, and the net effect (winners
  caught minus extra losers). It does not count only the winner the change catches.
- Changes that conflict with your decisions in CLAUDE.md are flagged and not recommended. Those decisions are: long
  only, paper only, $250/$500 risk (half when SPY is off), max 2 trades a day, -$500 day loss, and SPY as a confidence
  ruler rather than a gate.
- The source trader's numbers are not used as evidence anywhere in this review.

## Summary
I ran the bot's own breakout mechanics on every one of the 75 names with Webull 5-minute bars. The trigger is a break
above max(premarket high, earlier high of day) inside 10:00/10:05-15:30. Stops are the bot's A/B rule stops, and exits
use `tjl/shadow.py`. Results are at today's $125 half-risk tier.

- **49 of 75 names would have triggered.** 22 of them were profitable in the simulation (21 under A, 22 under B).
- **Taken together, the 49 triggers were flat to slightly negative:** -1.1R under A and -0.6R under B. A random
  breakout on this list had no edge today, so the filters are not obviously too tight.
- **Best missed trade: IONQ.** It was +20.3% on the day and +11.8% open to close. A at 10:00 from 32.78 simulates
  **+0.85R / +$107**. IONQ was excluded by step 1 because its close was 29% below its 200-day SMA.
- **Only two names met the bot's own volume conditions and made money: IONQ and IBM** (+0.56R / +$70, excluded by
  ADR20 2.7% < 3%). Under today's ranking (A+ boxes, then gap), neither would have been picked even with its filter
  relaxed. Each would have ranked 4th.
- **Most of the big up-moves were in the overnight gap, not after 10:00.** PANW (+14.2%), CRWD (+13.5%) and NET
  (+13.2%) made most of their day in the gap, then chopped after their 10:30-10:45 triggers. The rest were no-gap
  rebounds in beaten-down semis and AI-cloud names (NBIS, CRWV, TER, LRCX, AMAT, CBRS). Those were below their 200-day
  and on low relative volume, which is a different setup from Trend Join.
- **Today's two picks were not worse than the alternatives.** The 3rd-ranked name, CRWD, would also have lost
  (-0.16R). The 4th, BB, never triggered.

## 1. Funnel (all 75 names)
| Stage | Count | Names / detail |
|---|---|---|
| Universe | 75 | `tjl/config.py` |
| Out at step 1 (daily screen, `2026-12-03/after_close.json`) | 57 | Below 200d SMA: 49, plus MELI (below 200d and avg vol < 1M). ADR20 < 3%: 6 (AAPL 2.2%, COST 1.6%, CVX 2.2%, IBM 2.7%, ICE 2.0%, LLY just under 3%). No 200d SMA (140 bars): CBRS |
| Passed step 1 | 18 | BB, BE, TWST, AMD, DELL, MRNA, NET, CRWD, TTWO, PANW, PLTR, TSLA, GME, AMZN, EBAY, MSFT, META, BX |
| Out at step 2 (gap ≥ 3%, above prior-day high, PM vol ≥ 20k; `morning.json`) | 14 | All 14 failed both the gap and the above-PDH checks. EBAY, TWST and BX also had PM vol < 20k. Largest of these gaps: BE +0.96%, AMD +0.51%, DELL +0.38% |
| Blocked by trap / earnings | 0 | `day.json`: no traps. `earnings.json` lists only AVGO, CIEN, COST (none in play) |
| Passed the morning rules | 4 | PANW, NET, CRWD, BB |
| Ranked below the top 2 | 2 | CRWD (4 boxes, like PANW/NET; gap 7.21% < 8.20%/8.87%): 3rd. BB (3 boxes): 4th |
| Final, triggered and taken | 2 | PANW A 10:33 (-$28.85, -0.24R). NET B 10:49 (-$23.10, -0.19R). Net -$51.95 |
| Hypothetical: bot mechanics applied to all 75 (Webull bars) | 49 trigger, 26 never | Never: AAPL, AMZN, BABA, BB, BE, COIN, CRCL, CRDO, CVX, EBAY, GME, ICE, LLY, MELI, META, MRNA, MSFT, MSTR, NFLX, NOW, PLTR, RDDT, RIVN, SOFI, TTWO, USAR |

Context for the step-1 count: 49 of 75 names were below their 200-day. The 200-day filter alone removes two thirds of
the list. Both "hot" groups from the 12-02 screen were AI cloud (CRWV, NBIS, CBRS) and Space/quantum (RKLB, IONQ, USAR,
BB). Every member of those groups except BB failed step 1. So the hot-sector box (box 5) was out of reach for almost
every name that actually ran in those groups.

## 2. Missed trades (every name the simulation shows profitable; $125 risk)
"% move" columns: day (close vs prior close) / open to close / open to high of day. Trigger = bot mechanics on Webull
5m bars, entry at the break level. R and $ are net of the 0.15% fee estimate. "Carry" means the 15:45 rule would have
held the position overnight; the simulation marks it at the 15:50 open, so the real result depends on 12-04.

| Ticker | % move (day / O→C / O→HOD) | Trigger (A) | Sim A | Sim B | Exit | Excluded by (number vs threshold) | PM RVOL / B RVOL |
|---|---|---|---|---|---|---|---|
| IONQ | +20.3 / +11.8 / +13.5 | 10:00 @ 32.78 | **+0.85R, +$107** | +0.69R, +$86 | partial +1R 13:50, carry | Step 1: below 200d (close 28.79 vs 200d 40.61, -29%). Gap 6.75% passed | 8.32 / 4.06 (both versions eligible) |
| CRWV | +4.8 / +3.7 / +8.1 | 10:15 @ 53.68 | +0.68R, +$85 | +0.88R, +$110 | A 15:50 / B trail 12:55 | Below 200d (-40%); gap -0.7% < 3% | 0.64 / 0.41 (neither eligible) |
| TER | +5.8 / +4.4 / +6.7 | 10:15 @ 247.65 | +0.76R, +$95 | +0.87R, +$108 | A 15:50 / B trail 12:15 | Below 200d (-30%); gap -0.4% < 3% | 1.33 / 0.52 (neither) |
| CBRS | +4.7 / +4.9 / +7.6 | 10:50 @ 124.78 | +0.79R, +$99 | +0.74R, +$93 | A 15:50 / B trail 12:30 | No 200d SMA (140 bars); gap -1.0% < 3% | 0.61 / 0.47 (neither) |
| RKLB | +2.7 / +2.2 / +4.5 | 10:00 @ 59.48 | +0.78R, +$97 | +0.36R, +$45 | 15:50 | Below 200d (-24%); gap -0.7% < 3% | 1.12 / n.a. (A no) |
| LRCX | +5.9 / +4.8 / +6.5 | 10:00 @ 205.30 | +0.77R, +$97 | +0.65R, +$81 | A 15:50 / B trail | Below 200d (-29%); gap 0.0% < 3% | 0.81 / 0.43 (neither) |
| AMAT | +3.9 / +2.8 / +4.5 | 10:05 @ 337.65 | +0.70R, +$87 | +0.71R, +$89 | A 15:50 / B trail | Below 200d (-26%); gap +0.4% < 3% | n.a. |
| IBM | +8.7 / +3.7 / +4.8 | 10:35 @ 270.11 | **+0.56R, +$70** | +0.43R, +$54 | carry | Step 1: ADR20 2.7% < 3%. Gap 4.94% passed | 7.30 / 5.96 (both eligible) |
| ASML | +4.3 / +2.7 / +3.5 | 10:00 @ 1349.48 | +0.55R, +$69 | +0.37R, +$46 | 15:50 | Below 200d (-18%); gap +1.3% < 3% | n.a. |
| COHR | +3.6 / +1.9 / +4.4 | 10:15 @ 267.60 | +0.50R, +$62 | +0.37R, +$46 | 15:50 | Below 200d (-12%); gap +0.5% < 3% | n.a. |
| NBIS | +12.2 / +11.6 / +13.6 | 10:25 @ 110.69 | +0.49R, +$61 | +0.43R, +$54 | 15:50 | Below 200d (-43%); gap -0.9% < 3% | 0.86 / 0.57 (neither) |
| DKNG | +4.4 / +6.0 / +7.7 | 10:55 @ 17.54 | +0.43R, +$54 | +0.35R, +$43 | carry | Below 200d (-26%); gap -0.8% < 3% | n.a. / 0.58 |
| CIFR | +5.0 / +7.4 / +11.5 | 10:55 @ 7.22 | +0.41R, +$51 | +0.48R, +$61 | carry | Below 200d (-58%); gap -4.8% | n.a. / 0.84 |
| ZM | +1.4 / +2.6 / +3.5 | 10:15 @ 89.85 | +0.37R, +$46 | +0.25R, +$32 | carry | Below 200d (-3%); gap -1.6% | n.a. |
| BX | +1.3 / +3.4 / +3.4 | 11:05 @ 122.52 | +0.36R, +$45 | +0.25R, +$32 | carry | Passed step 1; gap -2.4% < 3%, PM vol 3.3k < 20k | 0.29 / 0.68 (neither) |
| HOOD | -2.9 / +3.9 / +5.5 | 10:00 @ 72.22 | +0.36R, +$44 | +0.11R, +$13 | carry | Below 200d (-17%); gap -7.4% | n.a. |
| AMD | +7.1 / +5.3 / +5.8 | 10:50 @ 481.39 | +0.30R, +$37 | +0.29R, +$36 | carry | Passed step 1; gap +0.5% < 3%, not above PDH | 0.57 / 0.60 (neither) |
| HIMS | +1.5 / +2.5 / +3.4 | 15:30 @ 15.34 | +0.12R, +$16 | +0.10R, +$12 | carry | Below 200d (-43%) | n.a. |
| GLW | +3.4 / +1.9 / +4.1 | 10:10 @ 119.44 | +0.09R, +$11 | +0.06R, +$8 | 15:50 | Below 200d (-26%) | n.a. |
| ARM | +3.3 / +2.7 / +6.3 | 10:40 @ 179.71 | +0.07R, +$9 | +0.05R, +$6 | 15:50 | Below 200d (-26%) | n.a. |
| SNDK | +12.3 / +7.8 / +9.8 | 10:15 @ 99.40 | +0.07R, +$8 | +0.06R, +$8 | 15:50 | Below 200d (-44%); PM gap 2.37% < 3% (opened +4.1%) | 1.98 / 2.05 (both eligible) |
| GEV | +2.7 / +1.1 / +4.5 | 10:00 @ 848.67 | -0.32R | +0.05R, +$6 | 15:50 | Below 200d (-14%) | n.a. |

Names that triggered and lost (A; 27 of 49) include the three Software gappers: PANW -0.28R, NET -0.31R, CRWD -0.16R.
They also include DELL -0.30, TSLA -0.27, MU -0.21, TWST -0.60, CIEN -0.89, VST -1.09 (stopped) and SMCI -1.05
(stopped 10:35). 

## 3. Per-name entries

**Missed +11.8% (open to close; +20.3% on the day) on IONQ. Simulated +0.85R / +$107 (A), +0.69R (B).**
- What it did: gapped +6.75% premarket on 4.05M premarket shares (PM RVOL 8.3, the 2nd highest of the day after NET).
  It broke its 9:30-9:55 high of 32.78 in the 10:00 bar, sold 1/3 at +1R (35.15) at 13:50, and closed near the high.
  The rest would have been carried overnight (in profit, above the 21 EMA).
- Why we missed it: step 1, "prior close above the 200-day SMA". Close 28.79 vs 200d 40.61 (-29%), and only 16% of its
  52-week range. It was a rebound in a downtrend, not a trend join. Every other morning check passed: gap 6.75% ≥ 3%,
  above PDH, PM vol, 4 boxes including hot group.
- What you could do: (a) a 200-day exception for strong gappers (for example gap ≥ 3% and PM RVOL ≥ 5), plus
  (b) take the first two names to trigger instead of the 9:15 top two. Both are needed. With (a) alone, IONQ ranks 4th
  (4 boxes, gap 6.75% below CRWD's 7.21%) and is not traded.
- What else it lets in today: (a) adds only IONQ. Every other below-200d name gapped under 3% or gapped down (COIN,
  MSTR, HOOD, CRCL, BMNR). With (a)+(b), the bot takes IONQ A 10:00 (+$107) and PANW B 10:30 (-$29) = +$78, against
  the simulated actual of -$66. That is +$144 better today.
- Caveat: (a) removes the filter that defines "Trend Join" (videos 4 and 6, both versions). It would also admit
  beaten-down gappers on bad days. See change #5 below.

**Missed +3.7% (open to close; +8.7% on the day) on IBM. Simulated +0.56R / +$70 (A), +0.43R (B).**
- What it did: gapped +4.94% (PM RVOL 7.3), broke its premarket high 270.11 at 10:35, and drifted up to close 274.67.
  It never reached +1R, so the result is the carry mark.
- Why we missed it: step 1, ADR20 2.7% < 3% (the "not range-bound" rule). It is above its 200d (252.66 vs 243.80).
- What you could do: an ADR20 floor of 2.5% for names that gap ≥ 3% with PM RVOL ≥ 1.5. On its own that changes
  nothing today: IBM has 3 boxes, so it ranks 4th behind the three 4-box Software names. Combined with first-to-trigger
  (#2 below), IBM and CRWD both trigger in the 10:35 bar after PANW (10:30), so the second slot is a coin flip.
  - If IBM wins the slot: IBM B +$54 instead of NET B -$31, which is +$85 better.
  - If CRWD wins the slot: +$13 better.
- What else it lets in today: nothing. The other ADR fails (AAPL, COST, CVX, ICE, LLY) didn't gap.
- Caveat: the source doc's own data says winners had higher ADR (7.1% vs 5.5%), which argues against loosening.

**Missed +11.6% on NBIS, +3.7% on CRWV, +4.9% on CBRS, +2.2% on RKLB (today's hot groups); +4.8% on LRCX,
+4.4% on TER, +2.8% on AMAT (semis). Simulated +0.5R to +0.9R each.**
- What they did: no gap, or a gap down. They opened, cleared the premarket high around 10:00-10:50, and trended up
  with the semis/AI rebound (SPY itself was +0.04% on the day).
- Why we missed them:
  - All of them failed step 1: below the 200d by 24-43%; CBRS has no 200d.
  - All of them failed the gap rule (-1.0% to +0.4% vs 3%).
  - Most important, **they also failed both volume conditions**: PM RVOL 0.6-1.3 (A needs > 1.5) and intraday RVOL
    0.4-0.6 (B needs ≥ 2.0). So even with the gap and 200d rules removed, the bot's own version rules would not have
    entered them.
- What you could do: nothing within Trend Join. This is a different setup: an intraday momentum breakout on a
  low-volume sector rebound.
- What else such a rule lets in today: every breakout on a name that gapped < 3%. That is 44 triggers, which net
  about **-1.8R (-$223)** under A. The hot-group subset alone (NBIS, CRWV, CBRS, RKLB) was +$342, but that is 4 names
  on one day.
- Recommendation: at most a separate shadow study; not a change to the bot.

**Missed +7.8% (open to close) on SNDK. Simulated only +0.07R.**
- It gapped +2.37% at 9:00 (opened +4.1%) and passed both volume conditions (PM RVOL 1.98, B RVOL 2.05).
- It was below the 200d (-44%), and the gap of 2.37% was under 3%.
- The trade it would have produced was flat. It broke 99.40 at 10:15, dipped 0.6R, and closed 99.95.
- "Gap 2% when the list is empty" (video 7, already in the rules doc) doesn't apply: today's list had 4 names, and
  SNDK fails the 200d anyway. **Nothing to change.**

**AMD +5.3% open to close (passed step 1). Simulated +0.30R.**
- Excluded by gap +0.51% < 3% and not above PDH (premarket last 460.10 vs PDH 469.64 at 9:00).
- It would also have failed both volume conditions: PM RVOL 0.57, B RVOL 0.60.
- Dropping the gap rule for step-1 names would let in AMD (+$37), BX (+$45), DELL (-$37), TSLA (-$34) and TWST (-$75).
  That is -$64 net, and with the volume rules kept, none of them is entered.
- **Nothing to change.**

**CRWD (3rd-ranked; +4.2% open to close). Not a missed winner: simulated -0.16R (A) / -0.14R (B).**
- It ranked 3rd on the tie-break: 4 boxes like PANW and NET, but gap 7.21% < 8.20%.
- It triggered at 10:35 at 273.64 and peaked at only +0.33R.
- Taking it as a 3rd trade would have cost about -$20 and conflicts with your max 2 trades/day. Taking it in place of
  NET (first-to-trigger) would have been +$13 better in the simulation and +$5 better against NET's real -$23.10.
  That is a wash.

**BB (4th-ranked).** It never triggered. Its 9:30 bar made the high of day (11.47); it faded below the premarket high
11.19 and closed -2.65% from the open. Not a missed trade.

## 4. Today's two trades vs the alternatives
- **Ranking (A+ boxes, then gap) vs 3rd/4th: fine.**
  - Real results: PANW -0.24R and NET -0.19R.
  - Simulated alternatives: CRWD -0.16R/-0.14R; BB no trigger.
  - All three Software gappers made their move in the gap (open +9% to +11% vs prior close), triggered between 10:30
    and 10:45 near the day's high, and chopped until 15:45. Maximum favourable move after entry was 0.25R (PANW),
    0.29-0.33R (CRWD) and 0.59-0.73R (NET).
  - No ranking within the 4 qualifiers would have produced a winner today.
  - Re-ranking by PM RVOL gives the same top 2: NET 13.8, PANW 7.7, BB 6.7, CRWD 4.0.
- **Version A vs B: didn't matter.**
  - From report.md: PANW real A -0.24R vs shadow B -0.22R. NET real B -0.19R vs shadow A -0.29R.
  - My re-simulation agrees within 0.04R: PANW A -0.28 / B -0.23; NET A -0.31 / B -0.25.
  - On losing time exits B loses slightly less, because its stop (LOD × 0.99) is wider, so the same $ move is fewer R.
  - Neither version reached a partial: A needs +1R, B needs +0.75R; NET's real high was about +0.56R.

## 5. Candidate rule changes, ranked
Each row shows today's net effect against the simulated actual of -$66. The simulated actual is about $14 worse than
the real -$51.95: the simulation exits at the 15:50 open instead of 15:45 and fills at the break level.

| # | Change | Today: caught / extra / net | Conflicts | What to track (20-30 days) |
|---|---|---|---|---|
| 1 | **No rule change: shadow every qualifying name and every rejected ≥3% gapper.** Shadow-simulate (no orders) the names ranked 3rd and lower, plus the ≥3% gappers that failed step 1 (today IONQ, IBM). Log the binding reason with its number | $0 (logging only) | None | This is the evidence base for #2-#5. Shadow rows already exist for A/B. Extend them to "Shadow (unranked)" and "Shadow (filtered: reason)" rows, so a go/no-go review can compare them to the traded picks |
| 2 | **First-to-trigger:** watch all names that pass the morning rules; the first two to trigger take the 2 slots. Max 2 trades/day stays | Caught CRWD instead of NET: +$13 sim (+$5 vs real). Extra losers: none | None (max 2 unchanged) | On days with ≥3 qualifiers, the mean R of first-to-trigger picks vs 9:15 top-2 picks. Adopt only if ≥10 such days show the difference > +0.2R/trade. Reject if ≤0 |
| 3 | **Rank by premarket RVOL** instead of A+ boxes then gap | $0 today (same top 2) | None | Same comparison as #2, using the shadow rows |
| 4 | **ADR20 floor 2.5% for ≥3% gappers with PM RVOL ≥ 1.5** | Alone $0 (IBM ranks 4th). With #2: +$85 if IBM wins the 10:35 tie, else +$13. Extra losers today: none | None. It touches step 1 of the rules doc; the doc's own data favours higher ADR | Shadow results of ADR 2.5-3% gappers. Need ≥10 such names with mean ≥ the traded names' mean R |
| 5 | **200-day exception for strong gappers** (gap ≥3% and PM RVOL ≥5) | Alone $0 (IONQ ranks 4th). With #2: IONQ +$107 and PANW -$29 instead of PANW/NET, +$144. Extra losers today: none (no other below-200d name gapped ≥3% up) | Not a CLAUDE.md decision, but it removes the core "trend" filter of both versions (videos 4/6). The rules doc must change first | Count and shadow R of below-200d ≥3% gappers with high PM RVOL. Needs ≥15 events, because this changes what the strategy is. Watch for gap-and-fade losers on down days |
| 6 | Not recommended: take a 3rd trade / the 3rd-ranked name | CRWD -$20 | **Conflicts with max 2 trades/day** | Only from the shadow rows of #1 |
| 7 | Not recommended: gap 2% when the list is short (video 7, already allowed "if the list is empty") | $0 (no step-1 name gapped 2-3%; list not empty) | None | Count of empty-list days; shadow 2-3% gappers then |
| 8 | Not recommended: drop the gap rule / trade any breakout | Step-1 names: $0 with the volume rules (none eligible); -$64 without. Whole list: 44 no-gap triggers, about -1.8R (-$223) | Changes the setup itself | Separate shadow study only if the hot-group no-gap pattern (NBIS/CRWV/CBRS/RKLB +$342 today) repeats |

Net read for today: the only changes that would have turned the day positive are #5 + #2 together, or #4 + #2 with a
favourable tie. Each is two rule changes fitted to one day. That is exactly the overfitting the guardrails warn
against. #1 costs nothing, conflicts with nothing, and produces the data that would justify any of the others.

## Data sources and caveats
- **From state files** (`tjl-state`, fetched 2026-12-03):
  - `2026-12-03/after_close.json` (the 12-02 screen used for 12-03): step-1 pass/fail, close, 200d SMA, ADR20, boxes,
    hot groups, SPY regime.
  - `2026-12-03/morning.json`: gaps, PM high, PM vol and PM RVOL for the 18 step-1 names; final picks.
  - `day.json`, `events.jsonl`, `report.md`: real fills and P&L, shadow R for PANW/NET.
  - `crosscheck.json`: Webull prior close, gap and PM high for all 75.
  - `earnings.json`. `caps.json` was not needed.
  - `2026-12-02/after_close.json` is the 12-01 screen and was not used for 12-03.
- **From Webull bars** (read-only `get_stock_bars`, universe plus SPY only):
  - 12-03 5m PRE+RTH bars for all 75 names: triggers, stops, simulated exits, % moves.
  - 30m RTH bars: first screen only.
  - 14 sessions (11-12 to 12-02) of 5m RTH bars for 20 names: intraday RVOL for B (cut 16 min behind the trigger, as
    in the bot).
  - 14 sessions of 5m PRE bars for 11 names: PM RVOL for IONQ, IBM, SNDK, MU, NBIS, CRWV, CBRS, RKLB, TER, LRCX, plus
    CRWD as a check (3.99 vs the bot's 4.01).
  - "n.a." means not computed (names outside those sets).
- **Simulation check:** `tjl/shadow.simulate` was reused unchanged on the Webull bars. Stops match the bot exactly
  (PANW A 444.91, NET B 359.46). Results are within 0.04R of the bot's own shadows. Intraday RVOL is within 0.05 of the
  bot's (3.05 vs 3.07, 3.27 vs 3.22).
- **Caveats:**
  - The bot trades on free IEX last prices with consolidated bars 16 min late; these are Webull consolidated 5m bars.
    Premarket highs differ slightly (PANW 450.31 Webull vs 450.50 bot). The crosscheck lists 19 data disagreements,
    mostly premarket volume.
  - Entry is at the break level with no slippage. The bot's real fills were above the level: PANW +0.45, NET +1.21.
  - Inside a bar, the stop is checked before targets.
  - Exits are marked at the 15:50 open; the real bot closes at 15:45.
  - "Carry" results (IONQ, IBM, AMD, BX, CIFR, DKNG, ZM, HOOD, HIMS) are marks, not exits. The real outcome depends on
    the 12-04 open, the earnings check and the $5,000 total carry cap.
  - $ = R × $125. Real sizing floors shares, so real risk is slightly under $125.
  - Version eligibility is unknown wherever RVOL is "n.a.".
  - IONQ's 10:00 trigger cleared its level by $0.06, so a tick-level replay could differ.
  - This is one day, a broad rebound in names below their 200-day. It says nothing about the strategy's edge.

The working files (simulation script, per-name output, Webull bars) were kept in the review session only and are not in
the repo. Since 2026-12-03 the bot produces the same per-name simulation daily as watch-only rows (`docs/tjl-bot.md`).

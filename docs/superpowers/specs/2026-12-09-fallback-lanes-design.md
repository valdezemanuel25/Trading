# Fallback lanes that earn their size (design, 2026-12-09)
Status: approved by the user 2026-12-09 and built (plan: `docs/superpowers/plans/2026-12-09-fallback-lanes.md`).

## Why
The user wants the bot to **make more profit**, by trading more often while keeping risk under control. In the first
7 sessions (11-30 to 12-08) only one day had names that passed the rules. The missed-trades log shows that loosening
rules across the board loses money: all 99 breakouts it replayed averaged -0.15R. So more trades come only from a few
narrow fallbacks that have at least one profitable example. Each one starts small and grows only when its own trades
make money.

## Goals, non-goals, anti-goals
- Goal: more trades on days the main rules find nothing, with the extra risk capped and each fallback judged on its
  own results.
- Goal: no hand-tuning. A fallback moves up to full size, or switches itself off, by a fixed rule, and the report says so.
- Non-goal: changing the main rules, the exits, the A/B versions or the order code. Exits are a separate lever, for
  later.
- Anti-goal: a fallback that keeps trading at full size while it loses. Anti-goal: fallbacks that push the bot past
  its existing caps (2 trades a day, 2 open positions, -$500 a day, -$3,000 test pause).

## Approaches (picked: A)
- **A. Fallback lanes that earn their size** (picked by the user): narrow fallbacks with some evidence, each trading at
  quarter size until 10 of its trades show whether it makes money. Then it moves to full size or switches off.
- B. Simulate first, trade later: the watch-only rows already simulate these names. No risk, but no extra trades or
  profit for weeks.
- C. A wide net at small size (no gap rule, no 200-day rule): the most trades, but the data says it loses money, so it
  works against the goal. Ruled out.

## The lanes
A name is in a lane when it passes every rule except the one the lane relaxes. Lanes are checked in this order:

| Lane | Relaxes | Extra condition | Evidence so far |
|---|---|---|---|
| `core` | nothing (the main rules) | none | 2 trades, -0.22R average |
| `gap2` | gap >= 3% becomes >= 2% (PR #12) | only when no `core` name exists | TTWO 12-02, META 12-08 (no breakout) |
| `below200` | daily screen "below 200d" or "no 200d SMA" | gap >= 3% and premarket RVOL >= 5 | IONQ 12-03 +0.85R |
| `adr25` | daily screen ADR20 >= 3% becomes >= 2.5% | gap >= 3% and premarket RVOL >= 1.5 | IBM 12-03 +0.56R |
| `next` | the 2-name limit of the 9:15 list | at 11:00, with no trade yet today, the next-ranked name that passed the main rules (core or gap2) takes a slot | CRWD 12-03 -0.16R |

- **Filling the list:** the 9:15 final list is `core` names first (up to 2). Any empty slot goes to fallback names, in
  lane order, then by A+ boxes and then gap (today's ranking). At most 2 names, as now.
- **A name that fits several lanes** takes the first one in the table.
- **`gap2` changes from PR #12:** that PR treats the 2% gap as a main rule at full size. Here it joins the ladder and
  starts at quarter size like the other fallbacks (Claude's call: it has no profitable example yet).
- **Fallback names are graded Normal at most** (no A+ size), so a fallback trade never risks more than a normal trade
  (Claude's call).

## Size and the earn-in rule
- A fallback's risk is its lane factor times what a normal trade would risk that day, after the SPY factor:
  - quarter size: $62.50 with SPY full confidence, $31.25 at half risk;
  - full size: the normal $250 / $125.
- **Status** comes from that lane's closed real trades in `book.json` (R = P&L / risk at the fill). It is recomputed
  each morning at 9:15 and saved in `day.json`:
  - fewer than 10 trades: **trial** (quarter size);
  - 10 or more, average >= +0.2R: **earned** (full size);
  - 10 or more, average <= -0.3R: **off**. The lane takes no trades and stays off, since no new trades come in. The user
    turns it back on in `tjl/config.py`;
  - otherwise: **trial**. Every trade still counts, so an earned lane drops back to trial (or off) if later trades pull
    its average below +0.2R (or to -0.3R).
- The thresholds (10 trades, +0.2R, -0.3R, the 0.25 factor) live in `tjl/config.py`, so the user can change them.
- Shadow rows and watch-only simulations don't count. Only real fills count.
- If quarter size rounds to 0 shares (a high-priced name with a wide stop), the name isn't traded, and the log says why.
- `core` trades are sized exactly as today.

## Where it shows
- `morning.json`: each row gets `lane`; the `plan` event lists names by lane and each lane's status.
- Trades: `lane` and `lane_status` on the trade; the Notion row's Notes and `report.md` say "Fallback: below200
  (trial, 3/10, avg +0.12R)". The Notion database gets no new property (the 16:37 task writes the rows).
- `report.md` gets a "Fallback lanes" table: lane, trades, win %, average R, P&L, status.
- When a lane changes status (trial -> earned, or -> off), the Telegram summary says so that day.
- The missed-trades log keeps its buckets. A traded fallback name shows as `traded` and carries its lane.

## Constraints
- All existing caps hold: 2 trades and 2 open positions, the -$500 day budget (the risk cap a trade gets), and the
  -$3,000 pause. Lanes only add candidates and set size.
- Strategy code stays in `tjl/` (pure functions: lanes, ranking, earn-in status from a list of trades); `tjlbot/` reads
  `book.json` and wires it in.
- A rule change goes into `docs/intraday-stock-research.md` (Decisions) first, then `tjl/config.py`.
- The daily screen must keep the near-misses: names failing only "below 200d", "no 200d SMA" or ADR20 2.5-3% need their
  premarket stats, so the 9:15 scan fetches premarket bars for them too (about 50 more names in one Alpaca call batch).
- No order code changes, so no `smoke` run is needed; the engine tests run on the fake broker with its Alpaca-like lags.

## Left to the builder
- Exact field names, and how the `next` lane is checked at 11:00 inside the tick loop (it must add the name to the
  day's list once, logged as an event).
- Tests: lane assignment for each relaxed rule, list filling order, sizing per status and SPY state, the earn-in status
  from a list of trades (including the drop back), the 11:00 `next` slot, the report table and notes.

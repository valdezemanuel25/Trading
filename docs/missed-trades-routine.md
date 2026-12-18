# Missed-trades routine (after the close, every trading day)

Set up 2026-12-03 at the user's request, after the first live day's review (`docs/missed-trades-2026-12-03.md`).
**Who runs it:** Claude's 16:37 ET scheduled task ("Trend Join bot daily report"), as one of its steps, after the
bot's trading day is complete. Any agent can also run it by hand for a past date.

## The rule for this log: collect now, decide later
- **This is a log, not a decision.** The user's words (2026-12-03): "Just keep that in a log for now. An agent will
  analyze after market hours to see any potential missed trades. We will make the call once we get more data and more
  trading days completed."
- **Never change anything because of it.** Don't change rules, thresholds, code, config or the bot's settings. Don't
  open a PR. Don't present a candidate change as validated or recommended for adoption.
- **Decision point:** the user decides after **20-30 trading days** of this log (`missed-summary.md` counts the days).
  Before that, write "trend so far" and the number of days. Never write "this works".
- **One day proves nothing.** A winner one change would have caught always comes with the other names that change
  lets in. Report both, every time.
- **Not validation.** Every number is a bar simulation (`tjl/shadow.py` conventions, net of the 0.15% cost estimate).
  It is not a fill and not a backtest of the strategy. Don't quote the source trader's numbers as support.

## When it runs
After the bot's end-of-day report exists: `runs/tjl-bot/<TODAY>/report.md` on `tjl-state`, and `day.json` with
`"eod_done": true`. The bot finishes by about 16:15 ET, so the 16:37 task is after it.
- If the bot did not finish (no `report.md`), still run the steps. Then say so on the first line of `missed.md`'s
  review: without the bot's files every name reads "no data".
- Skip it on market holidays.
- On a half day the bot takes no trades. Run it anyway: the names still moved, and that day's log is still data.

## Steps
1. **Bars (Webull, read-only).** Use `get_stock_bars` with category `US_STOCK` and timespan `M5`, for every ticker in
   `CORE` in `tjl/config.py` (the original 75; the log stays on them since the list grew to 311 on 2026-12-18), in batches of at most 20 symbols. Save each raw result as a JSON file outside the
   repo (scratch space; don't commit them).
   - (a) **Today's bars:** `trading_sessions` `PRE,RTH`, `count` 200, `end_time` = TODAY 16:00 New York time in epoch
     ms.
   - (b) **Premarket history**, for the premarket RVOL of names the bot didn't scan: `trading_sessions` `PRE`, `count`
     1000, `end_time` = TODAY 09:30 New York time in epoch ms.
2. **Run the log.** From a checkout of `origin/main`, with STATE = the `tjl-state` checkout:
   `python3 -m tjlbot missed --state STATE --date TODAY --bars <all files from 1a and 1b>`
   - It writes `runs/tjl-bot/TODAY/missed.json` and `missed.md` (the day's table).
   - It updates `runs/tjl-bot/missed-log.jsonl` (one line per name that broke out, per day; a re-run replaces that day).
   - It updates `runs/tjl-bot/missed-summary.md` (totals across days, by the rule that excluded each name).
   - It rewrites the week's summary `runs/tjl-bot/weekly/<Monday>.md` (trades, missed trades, problems).
3. **Read the bot's own watch-only rows.** `day.json` `watch` holds the names it ranked out or filtered out that
   gapped 3% or more. They come with the bot's volume checks (premarket and intraday RVOL), which the log can't
   always compute. Where the two disagree, say so; the bot's volume numbers come first.
4. **Write the review.** Append a section `## Review (Claude, TODAY)` to `runs/tjl-bot/TODAY/missed.md`.
   - **Up to 5 entries**: the not-traded names with the highest simulated R, plus any name that moved 5% or more open
     to close, even if the bot's rule never broke out on it. Use exactly this form:
     > **Missed +X% (open to close) on ABC.** Sim A +0.85R (+$107), B +0.69R; volume rule met / not met / unknown.
     > **Why it was missed:** <the rule and its number vs the threshold, from `why`, e.g. "below 200d: close 28.79
     > vs 200d 40.61">.
     > **What would pick up trades like it:** <one candidate change, e.g. "a 200-day exception for gaps >= 3% with
     > PM RVOL >= 5">.
     > **What that change also lets in today:** <every other name in `missed.json` the change would admit, with its
     > R>; net today: <sum>.
   - **Today's trades vs the alternatives:** one line. Were the bot's picks better or worse than the names it ranked
     out (`unranked` in `missed.json`)? Did version A vs B matter?
   - **Trend so far:** 2-3 lines from `missed-summary.md`.
     - Start with "Day N of the log; decision after 20-30 days".
     - Name the exclusion buckets with the best and worst mean R, with their counts.
     - With fewer than 10 breakouts in a bucket, write "too few to read".
   - **Candidate changes to keep tracking:** carry the list forward. Today's list:
     1. First-to-trigger (the first 2 names to break out take the 2 slots).
     2. Rank by premarket RVOL.
     3. ADR20 floor 2.5% for gappers.
     4. A 200-day exception for strong gappers.

     Add one only if a new pattern shows up on 3 or more days. Never drop or adopt one: that is the user's call.
5. **Save.** Commit everything written in STATE together with the daily report, then push to `tjl-state`.
6. **Summary message:** two lines in the daily report's final message.
   - The best missed trade (ticker, R, why).
   - "Missed-trades log: day N of 20-30; no rule change until the user decides."
   - On the week's last trading day, add the link to `runs/tjl-bot/weekly/<Monday>.md` (step 2 rewrote it with
     today's missed trades; commit it in step 5).

## Files (on `tjl-state`, public: no balances)
| File | What |
|---|---|
| `runs/tjl-bot/<date>/missed.json` | Every universe name: funnel stage, the excluding rule with its numbers, % moves, A/B breakout time, entry, stop, simulated R and $, volume rule met |
| `runs/tjl-bot/<date>/missed.md` | The day's table of profitable names the bot didn't trade, then Claude's review |
| `runs/tjl-bot/missed-log.jsonl` | Across days: one line per name that broke out (date, ticker, bucket, why, gap, PM RVOL, A/B R and $) |
| `runs/tjl-bot/missed-summary.md` | Across days: breakouts, win %, mean and sum R by exclusion bucket, and the volume-rule-met subset |
| `runs/tjl-bot/<date>/day.json` (`watch`) | The bot's own watch-only simulations (`docs/tjl-bot.md`, "Watch-only rows") |

## How the numbers are made (so days stay comparable)
- **Funnel stage:**
  - The stage comes from the bot's `after_close.json` (daily screen), `morning.json` (morning rules and ranking),
    `day.json` (final list, traps, setups not taken) and `book.json` (trades).
  - Bucket names: `screen: below 200d`, `screen: ADR20 < 3%`, `morning: gap >= 3%` (the first failed check), `unranked`,
    `trap`, `final: no breakout`, `traded`.
- **Breakout:** the bot's trigger replayed on Webull 5m bars (`tjl.shadow.breakout`).
  - The trigger is the first bar inside 10:00-15:30 (A) or 10:05-15:30 (B) whose high clears max(premarket high, the
    earlier high of day).
  - Entry is the level, or the bar's open if it opened above it.
  - Stops: A = min(PMH × 0.99, LOD); B = LOD × 0.99.
- **Exits and risk:**
  - Exits come from `tjl.shadow.simulate`: partials, trails, and a mark at the 15:50 open, where a carry is labelled
    as such.
  - R is net of the 0.15% cost estimate.
  - $ = R × the day's normal risk ($250, or $125 when SPY is outside the rule).
- **Volume rule:**
  - A needs premarket RVOL > 1.5: the bot's number when it scanned the name, otherwise computed from the 1b history.
  - B needs intraday RVOL >= 2.0, which only the bot's watch rows have. Without them it is "unknown".
- **Checked against the first review:** on 2026-12-03 the script reproduced it exactly: 49 breakouts, 22
  profitable, -1.12R in all, IONQ +0.86R, IBM +0.56R.

# Trend Join Long paper bot (built 2026-11-26)

Unattended paper trading of the Trend Join Long rules in `docs/intraday-stock-research.md` (source of truth).
The rule decisions are made by the same code as the manual routines (`tjl/`); `tjlbot/` only fetches data,
places orders and keeps state.

## Why not Liquid
Liquid's connector requires an approval in chat for every single order ("saved policy or routine authority never
authorize a trade"), and it has no API outside a Claude chat. So an unattended bot can't trade there. The bot uses
**Alpaca paper** instead: a free paper account for US stocks with an API, bracket orders (stop and target sent with
the entry), and a paper balance that can be set to **$25,000**, the doc's sizing base. RSI(2) stays on Liquid as before.

## What runs, and when (New York time, weekdays)
| Time | What happens |
|---|---|
| 8:38 | The Cloudflare Worker `tjl-starter` starts the job (`.github/workflows/tjl-bot.yml`) on GitHub's servers through the GitHub API; GitHub's own 8:40 cron line is the backup (see "Who starts the job"). No PC needed. The job runs the tests first; a failing test means no trading |
| 8:57 | **Claude's morning check** (scheduled task): pushes "tjl-bot running" if a run started between 8:30 and 9:05, or "did not start" so you can start it by hand before 9:15 |
| 9:15 | **Premarket scan**, using consolidated data up to 9:00 (the doc's 9:00 morning check). Daily bars of the 311-name stock list -> after-close screen (`tjl.after_close`), then gap / prior-day high / premarket volume and RVOL (`tjl.morning`), the 9 A+ boxes, final 1-2 names. Headlines since yesterday's close classify the catalyst (box 6); a trap headline (offering, probe, miss, denied...) drops the name |
| 9:30-12:00 | **Re-check** every 5 min while fewer than 2 names are flagged: the step-1 names are checked again with the morning rules on the live price (up 3%+, above the prior-day high; premarket volume as at 9:00), and a name that passes joins the list (catalyst-trap check too); it is bought only on a fresh break above its high at the time it was added. If still nothing is flagged or carried at 12:00, the report is written and the job ends |
| 10:00-15:30 | Every 30 s: is a flagged name above max(premarket high, high of day so far)? `tjl.trigger` checks windows (A 10:00, B 10:05), RVOL (A premarket > 1.5, B intraday >= 2.0 vs 14 days), SPY regime, grade, and picks the version (alternating on days both qualify; the other is simulated as Shadow). Entry = market buy, then a GTC stop for the whole position at the broker. Profit targets are not resting orders: the bot sells each partial itself when the price reaches it: it shrinks the stop, waits until Alpaca confirms the change (Alpaca replaces orders asynchronously), then sells at market; if the sale is still refused it puts the stop back over the whole position and tries again on the next tick. While no job runs only the stop protects the position |
| all day | Management by `tjl.manage`: A exits the last third on a 5m close below the 21 EMA once both targets filled; B moves the stop to breakeven at +1R, then under 5m swing lows. Stops are always at the broker, so a crashed job leaves no position unprotected |
| 14:15 | The morning job hands over to the afternoon job (GitHub's 6-hour limit), which the Worker starts at 14:15 (10:25 is a backup start for the morning). Positions keep their broker stops during the hand-over |
| 15:45 | Overnight check (doc line 28 rule plus the limits below); otherwise close |
| 15:50 | Everything not carried is closed (flat by 15:51) |
| 15:52 | **Close-all backstop** from the Cloudflare Worker, independent of the GitHub job: anything still open that the 15:45 check did not carry is closed (see "Close-all backstop") |
| 16:12 | Report: P&L from the fills, both versions simulated on the day's 5m bars, rows for Notion, `report.md` |
| 16:37 | **Claude's daily report** (scheduled task): writes the rows to Notion "TJL Trades", runs the **Webull cross-check**, re-reads the catalysts, refreshes market caps and the earnings calendar, runs the **missed-trades log** (`docs/missed-trades-routine.md`: data only, no rule change until you decide after 20-30 trading days; it also refreshes the **weekly summary**), sends you a summary |

Half days: no new trades (doc). Holidays: the job sees the closed market and stops.

## Hard limits (code: `tjlbot/settings.py`, `tjlbot/risk.py`)
- **Daily loss -$500, no matter what** (user, 2026-11-26). Day P&L = account equity vs last close (realized + open, carried positions included). Each new trade's risk is cut to what is left: `500 + day P&L - (loss still possible down to every open stop)`. Below $50 left, no trade. If day P&L reaches -$500 anyway (slippage, a gap through a stop), everything is closed and the day stops.
- Max 2 trades a day (doc), max 2 open positions (carried ones count), one entry per ticker per day, max 40 orders a day.
- Risk $250 normal / $500 A+, notional cap $25,000 per position (same as the Liquid plan).
- **SPY is a confidence ruler, not a gate** (user, 2026-12-01): every name that passes the rules can trade. Full risk
  ($250 normal / $500 A+) only when SPY is above its 200-day and not "Sideways"; otherwise half ($125 / $250), tagged
  "Outside SPY rule" in the plan, the report, the log, Telegram and the Notion Notes (`tjl.config.risk_for`). Before
  that a sideways SPY blocked every trade and below the 200-day only A+ traded.
- Test drawdown -$3,000 -> no new trades (doc's pause rule). Measured as the P&L since the test started: closed trades of
  earlier days (from fills, in `book.json`) plus today's account change. No balance is stored: `tjl-state` is public
  (audit 2026-12-03 removed the `start_equity` field; older commits of the branch still hold it).
- Paper only: the client refuses any non-paper URL.
- Any position in the account that the bot didn't open is closed (the account is the bot's alone).

## Kill switches
- **Stop new trades:** press **Pause new trades** in the live console, or create a file named `HALT` at the top of the `tjl-state` branch (GitHub web: Add file). Remove it (or press Resume) to resume. A running job sees the change within about a minute.
- **Close everything now:** a file named `FLATTEN`, same place. It stays in force until removed.
- **Turn the bot off:** set the repository variable `TJL_BOT_ENABLED` to anything but `true` (Settings > Secrets and variables > Actions > Variables), or disable the workflow in the Actions tab.
- In the Alpaca app you can always close positions by hand; the bot then sees the position gone and records the exit.

## One-time setup (only you can do these)
1. Create a free account at alpaca.markets. In the **Paper** dashboard: reset the paper account with a **$25,000** balance, then generate API keys (paper).
   (As of 2026-12-01 the account actually holds about $100,000. Sizing uses fixed $ risk, so either works.)
2. In GitHub, repo Settings > Secrets and variables > Actions:
   - Secrets: `ALPACA_KEY_ID`, `ALPACA_SECRET_KEY`.
   - Variables: `TJL_BOT_ENABLED` = `true`. Optional: `TJL_FEED` = `sip` if you buy Alpaca's real-time data plan.
3. The workflow file must be on `main` (GitHub runs schedules from the default branch only).
4. Set up the Cloudflare Worker that starts the job on time (next section).
Then it runs by itself from the next weekday. To test right away: Actions tab > tjl-bot > Run workflow (see "Check modes" for a
read-only check and a test trade).

## Who starts the job: Cloudflare Worker `tjl-starter` (set up 2026-11-30)
GitHub's own schedule for this workflow ran hours late on Nov 27-30, 2026 (every scheduled run came after 16:15 ET,
so the bot only ran its end-of-day step). A Cloudflare Worker now starts the workflow instead: its cron fires within
seconds and calls GitHub's API (`workflow_dispatch` on `main`; the run shows as "workflow_dispatch" in the Actions tab).
GitHub's cron lines stay in the workflow as a second backup. Extra or late starts are harmless: the bot decides by the
New York clock, and the workflow's concurrency group runs one job at a time. While the morning job runs, the 10:25
start waits; GitHub keeps only one waiting run, so the 14:15 start replaces it and the replaced run shows as
"cancelled" in the Actions tab. That is expected.

- **Code:** `tjl-starter/` (`src/index.js`, `wrangler.toml`, tests: `node --test tjl-starter/test/*.test.mjs`).
- **Start times (ET, weekdays):** 8:38 main start, 10:25 backup, 14:15 afternoon hand-over. Cloudflare crons are UTC
  only. Since 2026-12-17 one line holds all three slots in both DST offsets: `5,15,25,38,45,55 12-20 * * MON-FRI`
  (`START_CRON` in `src/index.js`; made denser on 2026-12-30 for the quiet-bot text below). It fires 54 times a
  weekday; the Worker starts the workflow only when the fire's scheduled time (`event.scheduledTime`, the planned
  minute, not when it ran) is exactly 8:38, 10:25 or 14:15 on the New York clock, so 3 starts a weekday and the other
  51 fires start nothing; those from 9:45 to 15:55 ET run the quiet check. The Worker routes by `event.cron`: the start line never runs the
  backstop and the backstop line never starts the workflow. Why exact minutes: the old 20-minute tolerance would turn
  this line's 8:25, 10:15, 10:38 and 14:25 fires into extra starts and run the backstop at 15:38 EDT.
  The dashboard shows UTC: in winter 13:38, 15:25 and 19:15 are the real starts. Why one line: Cloudflare Free allows
  5 crons per account, and this Worker now uses 2 (start + backstop), down from 4, leaving room for other Workers.
- **Days are written as names on purpose.** Cloudflare counts weekdays 1 = Sunday ... 7 = Saturday (unlike GitHub, where
  1 = Monday). Until 2026-12-01 the lines said `1-5`, which on Cloudflare is Sunday-Thursday: no Worker start on Fridays.
  A test (`tjl-starter/test/index.test.mjs`) now reads `wrangler.toml` and fails unless every line fires Monday-Friday.
- **Rollback of the one-line start cron:** revert its PR on `main` (the push redeploys the Worker with the old three
  lines and the 20-minute tolerance; that needs 4 cron slots free on the account, so free one first if another Worker
  took it). Fast fallback without a deploy: GitHub's own cron lines in `tjl-bot.yml` still start the job.
  Logs are kept (`[observability]` in `wrangler.toml`): Workers & Pages > `tjl-starter` > Logs.
- **Deploy:** Cloudflare Workers Builds, connected to this repo: Workers & Pages > `tjl-starter` (account subdomain
  `valdezemanuel25-534`). Build settings: branch `main`, root directory `/tjl-starter`, build command none, deploy
  command `npx wrangler deploy`, build token "gameday-hub build token" (Cloudflare's token for deploying Workers).
  Every push to `main` rebuilds and redeploys it (the bot's state commits go to `tjl-state` and don't).
- **Secret:** `GITHUB_TOKEN` on the Worker (Settings > Variables and Secrets, type Secret). It is a GitHub fine-grained
  token named `tjl-starter`: repository access only `valdezemanuel25/Trading`, permission Actions: Read and write
  (Metadata: Read-only is added by GitHub). Secrets survive redeploys. It is not used by the Game Day Hub Worker.
- **Check the token:** https://tjl-starter.valdezemanuel25-534.workers.dev/check asks GitHub to start the workflow on a
  branch that doesn't exist, so it never starts a run. "OK: token is valid..." means it works; "HTTP 401" means a bad
  or expired token; "HTTP 403/404" means the token lacks this repo or Actions: Read and write. `/slot` shows the New
  York time and the slot it is in, and never starts anything. The Worker's main page is the live console (next section).
- **When the token expires:** starts fail and the 8:57 check reports "did not start". Make a new token with the same
  settings in GitHub (Settings > Developer settings > Fine-grained tokens), replace `GITHUB_TOKEN` on the Worker,
  open `/check`, then delete the old token in GitHub.
- **If a start fails:** the Worker's Logs / Observability tab in Cloudflare shows the error line (for example
  `GitHub dispatch failed: HTTP 401`). Start the run by hand (Actions > tjl-bot > Run workflow) before 9:15.

### Close-all backstop (Worker, added 2026-12-09)
If the afternoon job never starts, nothing in the bot flattens at 15:50. The Worker therefore checks the Alpaca
**paper** account itself (`tjl-starter/src/backstop.js`, the console's paper keys; the paper URL is fixed in code):
- **When:** cron line `52 16,17,19,20 * * MON-FRI` = 12:52 and 15:52 ET in both DST lines. It acts only if Alpaca's
  clock says the market is open and closes within 10 minutes: 15:52 on a normal day, 12:52 on a half day (close 13:00).
  Every other fire of that line does nothing. It never starts the workflow.
- **What:** each position except those the bot decided to carry today (`book.json` on `tjl-state`: trade open with
  `carry_date` = today) is closed: cancel the ticker's open orders (the stop holds the shares), wait until Alpaca has
  cancelled them, then sell at market (client order id `<date>-<TICKER>-W-X<minute>`). If the sale is refused, the
  cancelled stop is put back. If `book.json` can't be read, nothing counts as carried and everything is closed (flat
  is the safe side; a missed carry only costs the overnight upside). A flat account means one clock read and one
  positions read, nothing else.
- **Afterwards:** the bot's next run finds the trade gone with its stop cancelled and records it as "closed outside the
  bot" (exit Manual, a deviation, so "Rule followed" is No). That is on purpose: the day did not run as designed.
- **Logs and texts:** every fire writes one line to the Worker's Logs. If it closed or failed to close anything it
  texts you, once `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` are added to the Worker as secrets (same values as the
  GitHub secrets; without them it only logs).
- **Off switch:** Worker variable `BACKSTOP_OFF` = `1` (no deploy needed; delete it to turn the backstop back on).

### Missed-scan text (Worker, added 2026-12-17)
At the 10:25 ET backup start the Worker also reads today's `events.jsonl` on `tjl-state`
(`tjl-starter/src/scancheck.js`). On a trading day (Alpaca clock open) with no 9:15 `plan` event it texts you once:
the bot can't report a run that never started. It needs the same Worker secrets as the backstop's texts
(`TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, Alpaca paper keys); without them it does nothing. It only reads, and a
failed check never stops the 10:25 start.

### Failed-start text (Worker, added 2026-12-31)
If GitHub refuses a start at 8:38, 10:25 or 14:15 ET (expired token, outage), the Worker texts you right away
(`textFailedStart` in `tjl-starter/src/index.js`). Before this, a refused 10:25 start also skipped the missed-scan check.
It can't warn when Cloudflare itself doesn't fire the cron.

### Quiet-bot text (Worker, added 2026-12-30)
From 9:45 to 15:55 ET, at minutes 5, 15, 25, 38, 45 and 55, the Worker reads `last_tick` (the bot's last 30 s round) from
today's `day.json` on `tjl-state` (`tjl-starter/src/quietcheck.js`). If the market is open, the 9:15 scan ran, the day's
report is not written yet and the last round is more than 25 minutes old, it texts you: when the bot last checked in,
what it holds, and the stop it finds at the broker. One text per silence. Why: on 2026-12-30 the 14:15 run waited in
GitHub's queue with a trade open and nothing said so. On the 11 normal days Dec 14-29 the oldest check-in it would have
seen was 10 minutes. It only warns: it restarts nothing and sends no order. Same Worker secrets as the missed-scan
text. A bot that runs but can't push to GitHub looks quiet too.
- **To pause the starts:** set `TJL_BOT_ENABLED` to anything but `true` (the job then skips, see Kill switches).
  Deleting the Worker's cron triggers in the dashboard also works, but the next deploy from `main` puts them back
  from `wrangler.toml`.

## Live console (tjl-starter Worker, built 2026-12-01)
https://tjl-starter.valdezemanuel25-534.workers.dev/ is a status page for the bot, served by the same Worker that starts
the runs (`tjl-starter/src/console.js` for the data and actions, `tjl-starter/src/page.js` for the page). It refreshes
every minute.

- **Shows (redesigned 2026-12-22): one screen, as little as possible** on Home (user: recaps happen in a chat, not on the site).
  One sentence saying what the bot is doing; a price chart for each stock it holds or watches (dotted line = the level it
  must break, green dot = price now, stop and target in a trade); today's result, the result of all trades, and the
  30-trade count. Times are in the reader's own time zone. A problem replaces the sentence: bot or broker unreachable,
  no stop at the broker, no update for 25 minutes, missing scan, paused, stopped. No limits or logs:
  those are in `report.md`, `weekly/`, `events.jsonl` and Notion.
- **Bottom menu (2026-12-22):** **Home** is the screen above. **Trades** lists every filled trade from `book.json`.
  **Monitored** lists every stock that was on the bot's shortlist (`day.json` `final`, at most 2 a day, plus names dropped
  for their news) and never bought, with a few words on why (`whyNot` in `console.js`). The rest of the 311-stock scan is
  not listed. Each stock opens a chart of that day (the latest day starts open), from `/api/charts?date=` (`chartRow` in
  `console.js`). **Watch line** = 3% above yesterday's close, or yesterday's high if that is higher; the other scan rules
  (volume, the daily screen) have no line. **Buy line** = the bot's trigger from 10:00 ET, or from when the stock was added:
  the premarket high or the day's high before that, or the exact level the bot logged when it saw a breakout. Dots mark
  when it was put on watch and where it crossed the buy line or came closest. The red dot is the day's high
  in market hours when the price then fell 2% or more (`sellersTook`). A red **Old high** line appears when an earlier daily
  swing high (last 126 sessions) sits from the buy line to 1.5% above it (`oldHigh`). Both are information only: the bot
  does not use them, and they are not live orders, because the free feeds carry no order book. Prices are Alpaca's full-market bars, 16
  minutes late on the free plan. Both tabs load from `/api/history`, 15 sessions at a time. An amber dot on Home means Home shows a problem.
  The menu's glass is GlassSurface from React Bits, kept in `tjl-starter/public/glass.js` and served as a plain file. If it
  can't load or the browser has no WebGL, the menu keeps a simpler CSS glass. `public/` is served without the Worker's own
  sign-in check, so nothing else goes there.
- **Reads:** `tjl-state` (day.json, events.jsonl, morning.json, book.json, HALT / FLATTEN) from
  GitHub; the market clock (holidays), P&L and positions from the **Alpaca paper** account (fixed URL, read only: the console never sends
  an order). Chart prices are 5-minute bars from Alpaca's free IEX feed (`data.alpaca.markets`), so the drawn level can
  differ by a few cents from the bot's. The account balance is never written to `tjl-state`, which is public.
- **Buttons** (each asks to confirm): **Pause new trades** writes `HALT` on `tjl-state`, **Resume** deletes it, **Start
  the bot** (shown only when the scan is missing or the bot went quiet) starts the workflow like the scheduler does. A running bot sees `HALT` within about a minute: between its
  10-minute state pushes it fetches the branch every `FLAG_CHECK_SECONDS` (60) and copies only `HALT` / `FLATTEN`
  (`tjlbot/sync.py`). Commit messages say "console: pause new trades" / "console: resume new trades", never who.
- **Shadow:** the simulated B, B14 and B18 portfolios from Trading-Research, read only (`tjl-starter/src/shadow.js`,
  setup in `tjl-starter/SHADOW-HANDOFF.md`). It needs its own Worker secret `SHADOW_RESEARCH_TOKEN`.
- **Close all positions:** not in the console yet (decision pending). Use the Alpaca app, or a `FLATTEN` file.
- **Locked by default:** every console route needs Cloudflare Access. Without the Access settings below the page
  answers "Console locked"; a missing or invalid Access token gets 401. Buttons also need the page's own request header
  and same-site origin. `/check` and `/slot` stay open and never start anything.
- **On an iPhone:** open the page in Safari, sign in, then Share > Add to Home Screen. It opens full screen as "TJL Bot"
  and may ask you to sign in once more. The icon is `tjl-starter/icon/apple-touch-icon.png`, loaded from this public repo
  because Access covers the Worker's own paths. The page refreshes when the app is reopened.

### One-time setup (only you can do these)
1. **GitHub token:** edit the fine-grained token `tjl-starter` (GitHub Settings > Developer settings > Fine-grained
   tokens) and add **Contents: Read and write** next to Actions: Read and write. Same repository only.
2. **Alpaca keys on the Worker:** Cloudflare > Workers & Pages > `tjl-starter` > Settings > Variables and Secrets: add
   secrets `ALPACA_KEY_ID` and `ALPACA_SECRET_KEY` (the same **paper** keys as the GitHub secrets).
3. **Cloudflare Access:** Zero Trust > Access > Applications > Add an application > Self-hosted, domain
   `tjl-starter.valdezemanuel25-534.workers.dev`, policy "Allow" with your email only. Copy the application's
   **Audience (AUD) tag**. On the Worker add variables (type Text): `ACCESS_TEAM_DOMAIN` = `<your team>.cloudflareaccess.com`,
   `ACCESS_AUD` = the AUD tag. Optional: `ALLOWED_EMAILS` = your email (a second check inside the Worker).
   `keep_vars = true` in `wrangler.toml` keeps these across deploys.
4. **Deploy:** merging to `main` redeploys the Worker (Workers Builds). Then open the page, sign in, and press
   "Start a run" once after the close to see a run appear under Runs.

## Data: free plan vs paid
Free (default, `TJL_FEED=iex`): prices in real time from IEX; consolidated volume (all exchanges) only 15+ minutes late.
So premarket high, premarket RVOL and the 9:15 scan are on full data (up to 9:00), while version B's intraday RVOL
compares volume up to 16 minutes ago against the same window on the prior 14 days. The high of day for the newest
15 minutes comes from IEX trades, which can miss a print on another exchange. Alpaca's Algo Trader Plus plan
(about $99/month) gives real-time consolidated data: set `TJL_FEED=sip` and the delay goes away.

## Entry order
A market buy (the live rule since 2026-12-03). The optional marketable-limit mode (`TJL_ENTRY=limit`) was never used
and was removed on 2026-12-10 (user-approved cleanup). Every `entry` event records `last`, `trigger_level`, `slip`
(fill - last) and `slip_r`, so slippage can be read from events.jsonl. Paper fills buys at the consolidated ask with no
price improvement, so paper slippage is roughly spread + the seconds between the decision and the fill. A restarted job
cancels any entry order it finds still open.

## Assumptions the doc doesn't settle (each is a setting; tell Claude to change any)
1. **Overnight:** the doc's line-28 rule (carry if in profit and above the 21 EMA, stop to breakeven), plus: no carry into a weekend, holiday, half day or earnings (needs `earnings.json` from the daily report; without it, no carry), and only if everything carried that night together is <= $5,000, so a 10% overnight gap stays within the $500 daily
cap. No carry either if `earnings.json` is more than 3 days old (the 16:37 task refreshes it). A position still open the
next morning without that 15:45 decision (for example because the afternoon job never ran) is an unplanned carry: the
bot closes it at the open and the report flags it. Every grade can carry (user, 2026-12-03: "if in profit then keep").
2. **Catalyst (box 6):** not required to trade (user, 2026-12-03); it only ticks A+ box 6. Mechanical headline classification instead of Claude's judgment at 9:00: only the headline is read (not the summary), and only headlines that name the company or its ticker count, for the classes and for traps (`tjl.config.COMPANY_NAMES`; fix for audit 12-03 B3); Claude re-reads it after the close and notes disagreements in the Notion row.
3. **Universe:** 311 names since 2026-12-18: the original 75 Liquid names (`tjl.config.CORE`) plus the top 300 US stocks by 20-day dollar volume (`tjl/universe.py`, built with `python3 -m tjlbt universe`; refresh it by re-running that and giving any new name a group and headline names). Market caps from Webull: `caps.json` on `tjl-state` (refreshed daily by the report task) wins per ticker, and any name it lacks uses the repo snapshot `tjlbot/caps.json`.
4. **Prior-day high/low** from regular-hours 5m bars (the doc's levels are regular-hours levels).
5. **Main rules only (user, 2026-12-10):** the 2% gap fallback and the four fallback lanes (`gap2`, `below200`,
   `adr25`, 11:00 `next`) were removed; a name trades only if it passes the daily screen and the morning rules at 3%.
   In the replay they made 61 of 228 trades and lost overall (gap2 -0.31R, adr25 -0.45R a trade). See the rules doc,
   Decisions.
6. **Fees:** Alpaca paper charges none; costs show up only as fill slippage. Real money would add tiny SEC/FINRA fees.

## Webull cross-check (daily, automatic)
`python3 -m tjlbot crosscheck` (run by the 16:37 task) rebuilds each of the 75 original names' (`tjl.config.CORE`) 9:00 gap, premarket high and
volume from Webull's own 5m bars and prior close, then lists (1) numbers where Webull and the bot's feed disagree
(gap by more than 0.5 point or on different sides of 3%, premarket high by more than 0.5%, volume by more than 30%,
prior close by more than 0.2%) and (2) any name Webull shows gapping 3%+ above its prior-day high that the bot didn't
flag, with the rule that excluded it. Output: `runs/tjl-bot/<date>/crosscheck.md` on `tjl-state`, plus a line in the
daily summary. It only checks; it never changes what the bot does.

**Premarket volume: Alpaca counts about 1.6x what Webull counts** (checked 2026-12-09; audit 2026-11-30 item 16).
Same window on both sides (5m PRE bars 4:00-9:00 ET; Webull's PLTR bars for 12-08 add up to exactly the 110,319 in
that day's cross-check, vs 214,946 on Alpaca). Over 107 name-days the bot/Webull ratio has a median of 1.59 (10-90%:
1.14-1.99), and it doesn't depend on share price (about 1.6 under $50 and 1.7 over $400), so odd lots alone don't
explain it. Premarket highs agree (median difference 0.0%). Effect on the rules: premarket RVOL compares Alpaca with
Alpaca, so a fixed ratio cancels out; the 20,000-share minimum is easier to pass on Alpaca's count (7 of 107
name-days were on different sides of 20k). Not yet known: which prints Webull leaves out. Finding out needs Alpaca's trade-level data with
its condition codes for one name and morning (needs the paper keys; no run mode for it yet).

## Output and state
Branch `tjl-state` (public, like the repo): `runs/tjl-bot/<date>/` holds `morning.json` (the plan, same format as the
manual routine), `events.jsonl` (every decision and order: `entry` and `close` carry the Alpaca order id, client order id and fill;
`stop placed` records each stop; `carry check` records the 15:45 decision either way; a `heartbeat` line every 15
minutes shows the loop is alive and the HALT/FLATTEN flags it sees; `day.json` keeps `last_tick`), `report.md`, `notion_rows.json`; `runs/tjl-bot/book.json`
holds the trades across days. Notion rows use the existing "TJL Trades" schema; the Notes field says
`Executor: Alpaca paper bot`, the planned risk, `sim_r` (the trade's own simulation, for fair A/B pairs) and the
catalyst read. "Liquid order IDs" holds the Alpaca order ids. **Rule followed** (go/no-go criterion 4) is set from the
bot's own log: NO, with the reasons in Notes, when the trade's execution went off-plan (a refused order, a stop missing,
adopted or restored, a partial skipped or recovered after a restart, an unplanned overnight hold, or a position closed
outside the bot, e.g. by hand in the Alpaca app). Kills and the daily loss limit are rules, so they don't count.
Shadow rows are simulations of the rules, so they are always "Rule followed" YES and keep the "Outside SPY rule" note.

**Watch-only rows** (user, 2026-12-03, after the missed-trades review): after the close the bot replays its own
breakout (`tjl.shadow.breakout`, both versions) and simulates the exits on names it watched but did not trade, and
places no order for them. Two kinds, at most 8 a day (`WATCH_MAX`):
- `unranked`: passed the morning rules but ranked below the final 2.
- `filtered`: gapped >= 3% by 9:00 but a rule dropped it (daily screen, morning rules or a catalyst trap). The rule and
  its numbers are logged.
Results go only to `day.json` (`watch`), where the daily missed-trades log (`tjlbot/missed.py`, 16:37 task) reads
version B's volume rule and the premarket RVOL. Since 2026-12-10 (user-approved cleanup) they no longer appear as
Notion rows, a `report.md` table or a `watch` event: the missed-trades log (`missed.md`, `missed-summary.md`) is the one
place for these results, to be judged after 20-30 trading days, not on one.

**Rejection shorts, log only** (user, 2026-12-23): from 2026-12-28 the end-of-day report also logs the short the bot
would have had on each flagged name that turned away from its buy line. It places no order; see `docs/shorts.md`.

`report.md` starts with **Problems today** when there are any: errors, order errors, stops missing or adopted,
unplanned carries, kills, stops resized, a line saying when no 9:15 plan was made (the morning job didn't run or
crashed) and any heartbeat gap over 20 minutes between the 9:15 scan and noon (a job always runs then), so a broken day
doesn't read like a quiet one. Near the end a **Run check** line gives the scan time, the number of re-checks (up to 30)
and the heartbeats. Every tick `reconcile` also checks that the stop covers exactly the shares held; a resting stop for
a different count is resized ("stop resized"; never while a replace is pending, so it can't race a partial). The state is pushed to `tjl-state` right after every change at the broker
(entry, partial, stop move, carry, close) as well as every 10 minutes. If a job still starts on an older state, it
adopts the stop it finds at Alpaca and counts the partials the position shows as already sold. Before 9:30 the bot
manages nothing (no exits or partials on premarket prices); only the broker stops act.

**Weekly summary** (user, 2026-12-14): `runs/tjl-bot/weekly/<Monday>.md`, one short page per week with the trades taken
(result, exit, rule deviations), the missed trades (top 5 profitable names the bot didn't trade, from
`missed-log.jsonl`) and every day's problems (the same list as `report.md`, plus days with no files or no end-of-day
report). It reads only files already on `tjl-state` and is rewritten week-to-date by the 16:12 report and again by the
16:37 task's `tjlbot missed` run, so Friday's final version includes Friday's missed trades. By hand:
`python3 -m tjlbot weekly --state DIR [--date D]`. Data only, like the missed-trades log: no rule change comes from it.

## Telegram alerts (push to your phone)
The bot pushes to Telegram (`tjlbot/alerts.py`): the 9:15 plan (also "no names yet"), names the 9:30-12:00 re-check adds, breakouts it saw but didn't
take and why, every entry (with "outside SPY rule" when it applies), partial, stop move, overnight carry, close and
stop-out at Alpaca, every problem (errors, refused orders, stops missing or adopted, unplanned carries, kills), the
end-of-day summary, the result of `preflight`/`smoke`, and a message when a GitHub run fails (including a failed
test step, which means no trading that day). The same text is sent at most once per 10 minutes, and a failed send
never stops trading. Without the two secrets nothing is sent. A job that never starts can't alert: the 8:57 Claude
check still covers that.

One-time setup (5 minutes, only you can do it):
1. In Telegram, open **@BotFather**, send `/newbot`, pick a name and a username ending in `bot`. It replies with a
   **token** like `123456789:AA...`. Treat it like a password (anyone with it can post as your bot; `/revoke` in
   BotFather replaces it).
2. Open your new bot's chat and press **Start** (a bot can only message people who wrote to it first).
3. Find your chat id: open `https://api.telegram.org/bot<TOKEN>/getUpdates` in a browser (your token in place of
   `<TOKEN>`) and copy the number after `"chat":{"id":`.
4. GitHub repo > Settings > Secrets and variables > Actions > **New repository secret**: `TELEGRAM_BOT_TOKEN` (the
   token) and `TELEGRAM_CHAT_ID` (the number). Don't paste the token into a chat or a file in the repo.
5. Test: Actions > tjl-bot > Run workflow > mode **preflight**. Your phone gets "✅ tjl-bot preflight: PASS".
Set up 2026-12-01. If no message arrives, open the run's log: the "Run the bot" step must show both
`TELEGRAM_BOT_TOKEN: ***` and `TELEGRAM_CHAT_ID: ***`. An empty value there means that secret is missing or misnamed
(for example, saved as a variable). The bot then sends nothing, and `preflight` doesn't warn about it yet.

## Check modes (Run workflow > mode)
Actions tab > tjl-bot > Run workflow, branch `main`, then pick a **mode**. Each writes a report to
`runs/tjl-bot/checks/<date>-<HHMM>-<mode>.md` on `tjl-state`, and the run turns red if the check fails or refuses.
After the check, the same run also does whatever the bot's normal job is due (usually nothing), because a check run
holds the bot's one concurrency slot and can replace a queued bot start.
- **preflight** (read-only, any time): account status and equity, market clock, positions, open orders, and every data
  call the bot makes (latest trade, daily bars, 5m history, today's bars, news, fills), the kill files and the age of
  `caps.json`/`earnings.json`. It warns if equity minus the -$3,000 test drawdown is under $25,000, because the pattern
  day trader rule can then refuse the bot's same-day exits; reset the paper balance to $30,000+ if it does.
  It also counts every order of the last 30 days by sender, from the client order id: bot (`<date>-<T>-<A|B>-...`,
  `-U-X` = an unknown position it closed), smoke (`<date>-smoke<time>-...`), Worker backstop (`<date>-<T>-W-X<min>`) or
  other (manual or unlabelled), and lists all but the bot's. A replaced order (new id, no client id) counts with the order
  it replaced. "Worker backstop 0" is the proof the 15:52 close-all never sent an order in that window (2026-12-10).
- **smoke** (places real paper orders): buys 3 shares of SPY and runs the bot's own order code on them: GTC stop, both
  partials (shrink the stop, then sell 1 share each), a stop move, reconcile, close, and P&L from the fills (a few cents
  either way, plus one day trade). It refuses (nothing traded) unless: no HALT/FLATTEN file, market open, 10:00-14:00
  ET, no position or open order in the account, no open bot trade, and today's 9:15 plan has no names. Whatever happens
  after the entry, it ends flat; if it can't, the report says so and you close SPY in the Alpaca app.
  **When:** a weekday 12:00-14:00 ET on which the bot found no names (today's `day.json` shows `"final": []`)
  and the Actions tab shows no tjl-bot run queued or in progress. Before 12:00 the bot's job is still re-checking for
  names, so a smoke start just waits in the queue behind it. Run it once after any change to the order code.

## Known limits
- GitHub may start a scheduled run late or drop it (hours late on Nov 27-30, 2026), so the Cloudflare Worker starts
  the job (see "Who starts the job"). If Cloudflare or the GitHub token fails, the 8:57 morning check says so.
  Between 14:15 and the afternoon start nothing is watched except the broker stops; a wait of more than about 25
  minutes brings the quiet-bot text. If the afternoon job never
  starts, nothing in the bot flattens at 15:50; the Worker's 15:52 close-all backstop does (see "Close-all
  backstop"). If Cloudflare also fails, the position is held overnight with its stop and closed at the next open (see
  Assumptions, Overnight).
- GitHub disables schedules in a public repo after 60 days with no commits; the bot's daily state commits count.
- Unverified until the first live run: Alpaca's daily bars vs Webull's. The order path (stop, replace, partial, cancel,
  close) is verified by the **smoke** check mode on the real paper account, not by the tests (the test broker replaces
  and cancels orders instantly; Alpaca does it asynchronously).

## Tests
`python3 -m pytest tests/ -q`: rule tests (`tests/test_tjl.py`) and the engine on an in-memory broker
(`tests/test_tjlbot.py`: entries, partials, breakeven, carry cap, flat by 15:51, daily cap sizing and breaker,
kill files, unknown positions, restart recovery, end-of-day rows, premarket scan), and the check modes
(`tests/test_smoke.py`: preflight is read-only, the smoke round trip ends flat, every refusal, cleanup after a failed
step, exit codes). Worker: `node --test tjl-starter/test/*.test.mjs` (start slots, token check, Monday-Friday crons, console;
`schedule.test.mjs` runs every fire of both cron lines for 2026-2028 and checks exactly 3 starts per weekday).

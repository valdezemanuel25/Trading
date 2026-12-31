# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is
The active project is an unattended **paper-trading bot** for one intraday stock strategy, "Trend Join Long" (rules
taken from a YouTube trader's videos and blogs; source of truth: `docs/intraday-stock-research.md`). It scans 311 liquid
US stocks premarket, flags at most 2 names, buys breakouts on Alpaca **paper**, manages them and reports.

Before changing the bot, read `docs/tjl-bot.md` (how it runs, limits, kill switches, setup, known limits) and
`docs/audit-2026-12-03.md` (latest audit, first live trades: what was fixed, what is still open, the user's decisions).

The user's goal (2026-12-10): a learning project. Success is a simple bot that follows its defined rules and fills
orders reliably, not beating SPY. Keep the design simple with few factors (the user favours support/resistance, VWAP
and volume profile). No more parameter searches: five studies on free data found no edge (results in
`runs/tjl-backtest/`; their code was removed on 2026-12-10 and is in git history). `tjlbt/` keeps only the replay of the
bot's own rules. Older research (ES futures, Journal Triggers indicators, the manual Liquid routines) was removed from
`main` the same day; `liquid/rsi2_signal.py` is the one leftover.

## Commands
- Tests (the code is stdlib only; pytest is the only dependency): `python3 -m pytest tests/ -q`. Use `python3 -m pytest`,
  not bare `pytest`: the tests import `tjl`/`tjlbot` from the repo root, which only `-m` puts on `sys.path`.
- One test: `python3 -m pytest tests/test_tjlbot.py -q -k partial_waits`
- Worker tests: `node --test tjl-starter/test/*.test.mjs` (pass the files: `node --test tjl-starter/test` fails on Node 22).
- Bot CLI, needs paper keys `ALPACA_KEY_ID`/`ALPACA_SECRET_KEY`: `python3 -m tjlbot auto|status|preflight|smoke --state DIR`
  (DIR = a checkout of branch `tjl-state`). `python3 -m tjlbot crosscheck ...` needs no keys.
- Replay of the bot's rules on past bars (read-only, Actions workflow `tjl-backtest.yml`): `python3 -m tjlbt fetch|run`.
  Prices come from one shared store that `tjl-bars.yml` keeps on `main` (Saturday and Wednesday), so a new branch does not
  download them again. Trigger `pmh` writes `runs/tjl-backtest/baseline/`, the result new comparisons use. It follows the live bot's whole
  day (`tjlbt/livesim.py`: re-check, headlines, 15:45 decision, overnight holds, fills like the paper account's).
  `baseline-dayonly/` (trigger `dayonly`) is the first, simpler replay, only for the finished confirm and shorts
  comparisons. Mode `livecheck` with `from`/`to` puts the replay next to what the live bot did
  (`runs/tjl-backtest/livecheck/report.md`): run it after a change to the engine, `tjl/` or the replay.
  `catalysts.json` there keeps the headline verdicts; Alpaca returns no news before late April 2026 ("?"). After a
  change to `tjl/`, the stock list, market caps, dates or cost, run `pmh` again first: comparisons of runs with a different
  setup stop with an error (`tjlbt/runinfo.py`). `runs/tjl-backtest/trades.csv` is the old 75-stock result, kept as history.
  Trigger `asof` (2026-12-24) gives each past day the 300 most traded stocks as known then (`tjlbt/asof.py`, checks in
  `runs/tjl-backtest/asof/`): +$868 against the baseline's +$198, so no sign that today's list flatters the replay
  much (checked on ~1,500 breakouts, `asof-proof/verdict.md`). Only for this day-trading bot: owning today's list since 2024 made +106%,
  the list of the time +45%, so a test that holds stocks for weeks needs `asof`.
  `tjlbt/randomentry.py` (2026-12-24): buying the same watched stocks at random times did about as well as the breakout
  (+0.012R a trade for the breakout, range -0.018 to +0.045, `runs/tjl-backtest/random-entry/results.md`).
  All tests on past prices run here, also ideas from the Trading-Research repo, which only runs forward tests.
- Start a run of the live bot (GitHub Actions; modes `auto`, `preflight` read-only, `smoke` = a 3-share SPY round trip):
  `echo '{"ref":"main","inputs":{"mode":"preflight"}}' | gh api -X POST repos/valdezemanuel25/Trading/actions/workflows/tjl-bot.yml/dispatches --input -`
  Check reports land in `runs/tjl-bot/checks/` on `tjl-state`; `gh api .../actions/runs/<id>/logs` gives the log zip.
- Read the bot's live state: `git fetch origin tjl-state && git show FETCH_HEAD:runs/tjl-bot/<YYYY-MM-DD>/events.jsonl`

## A test on past prices
Every idea is written down before it runs, and its result stays in the log whether it works or not: `runs/tjl-backtest/tests.json`
(`tests.md` is the same as a table). The workflow `tjl-backtest` refuses a run whose test is not there (`tjlbt/plans.py`);
only the bot's own rules (`pmh`, `dayonly`) and `livecheck` run without one.
1. Read `tests.md` first: the idea may have been tried. Ask the user before a new idea; no parameter searches.
2. Add an entry at the end of `tests.json`: `id` (also the result folder), `kind` "test", `written` (date), `question`, `rule`
   (exact, one version), `trigger` (and `vix_max`, or `mode` "levels"), `start`, `end`, `pass_gain_r`: the R it must gain over
   the bot's rules in the whole period, `trades`: how many it expects, and `shared`: the part of the bot's trades it keeps (0-1). A
   test that is too small for its question is refused (`plans.size`; `python3 -m tjlbt plan --effect 0.1` gives the number). If the branch changes `tjl/`, the stock list or the cost, name that in
   `changes` (keys of `tjlbt/runinfo.MUST_MATCH`). Run `python3 -m tjlbt plan --table`, commit and push.
3. Start the workflow with the input `test` = the id. It scores the result against the pass mark and commits it into the log.
- One test at a time, one look per test. A repeat, also after a bug fix, is a new entry. Never edit a plan after its run.
- "worth a forward test" is the best verdict past prices can give: over 20,000 ideas were already tried on these days.
- A new baseline after an adopted rule change or a fix in `tjl/`: `kind` "baseline" with `question` (why) and `rule`; trigger `pmh`.

## Bot architecture
Runtime chain, weekdays: Cloudflare Worker `tjl-starter` (starts 8:38, 10:25, 14:15 ET from one cron line that fires 54
times and starts only on the exact ET slot minute, `START_CRON`; its fires in market hours text the user if the bot
stopped checking in, `src/quietcheck.js`; a second line for the 15:52 ET close-all backstop
on Alpaca paper, `src/backstop.js`, closes anything the bot left open and did not carry) → GitHub `workflow_dispatch` of
`.github/workflows/tjl-bot.yml` (concurrency group `tjl-bot`: one job at a time, a newer start replaces a queued one;
the test suite must pass before the bot runs) → `python -m tjlbot auto --state state` (`state` = clone of `tjl-state`)
→ Alpaca paper REST. A GitHub job lasts at most ~6 h, so a day is a morning job (to 14:15) plus an afternoon job.
`Bot.auto()` decides from the New York clock what is due, so late, duplicate or check-mode starts are harmless. The
Worker also serves a live console (`tjl-starter/src/console.js`, `page.js`; behind Cloudflare Access).

- `tjl/` is the strategy: pure functions on plain bar dicts. `after_close` (daily
  screen, SPY regime, sector heat, A+ boxes) → `morning` (gappers, premarket high/RVOL, final ≤ 2 names) → `trigger`
  (breakout check, version A/B choice, sizing) → `manage` (partials, trails, 15:45 carry) and `shadow` (bar
  simulation). `config.py` holds every threshold, the original 75 names (`CORE`; the 236 added names are in `tjl/universe.py`) and `risk_for()`. A rule change goes into
  `docs/intraday-stock-research.md` first, then `tjl/config.py`.
- `tjlbot/` touches the world. `engine.Bot`: 9:15 premarket scan, then a 30 s `tick()` = reconcile with the broker →
  kill switches (FLATTEN file, −$500 day loss) → manage open trades (only after 9:30) → entries; end-of-day report.
  Also `broker` (stdlib Alpaca client, refuses non-paper URLs unless `TJL_LIVE` is set to its magic value), `market`
  (free IEX prices + consolidated bars 16 min late), `risk` (daily budget), `sync` (git push of state; HALT/FLATTEN
  pulled every 60 s), `report` (fills → P&L, Notion rows, `report.md` with a "Problems today" section), `alerts`
  (Telegram), `smoke` (the preflight/smoke check modes), `catalyst` (regex headline classifier).
- Orders per trade: market buy → one GTC stop for the whole position. Profit targets never rest at the broker: a
  partial shrinks the stop, waits until Alpaca reports the old stop "replaced" (Alpaca replaces and cancels
  asynchronously), then sells at market. `close()` cancels every open order for the ticker and waits before selling.
  Client order ids `<date>-<TICKER>-<A|B>-<E|S|P|X><n>` let a restarted job rebuild a trade; `reconcile` also adopts a
  live stop it finds and marks partials the position shows as sold. State is saved and pushed after every broker change.
- `tjl-live-vs-replay.yml` (Saturday) pairs the week's live trades with the replay's: `runs/tjl-bot/replay-check.md` on
  `tjl-state`, from `replay-log.jsonl` (`tjlbt/livecheck.py`). The user wants 30 matching trades before trusting the replay
  much. Look into every "NO" there: it is a bug in the bot, a bug in the replay, or a difference to write down.
- State on `tjl-state` (a public branch): `runs/tjl-bot/book.json` (all trades across days) and
  `runs/tjl-bot/<date>/{day.json, events.jsonl, morning.json, after_close.json, report.md, notion_rows.json}`.
  `runs/tjl-bot/weekly/<Monday>.md` is the week-to-date summary (`tjlbot/weekly.py`; trades, missed trades, problems).
  `short-log.jsonl` / `short-summary.md` track the rejection short, log only, no orders (`tjlbot/shortwatch.py`, `docs/shorts.md`).
  `caps.json` and `earnings.json` at its root are refreshed by a Claude scheduled task at 16:37 ET, which also writes
  the Notion "TJL Trades" rows from `notion_rows.json` and runs the Webull cross-check.
  It also runs the daily missed-trades log (`docs/missed-trades-routine.md`; `missed-log.jsonl`, `missed-summary.md`):
  data only, the user decides on rule changes after 20-30 trading days of it.

## Decisions the code enforces (user's, unless noted)
- Paper only, long only. Risk $250 normal / $500 A+ (sized for a $25k base; the paper account holds ~$100k). Max 2
  trades a day and 2 open positions, −$500 day loss "no matter what", pause at −$3,000 from the test's start.
- SPY is a confidence ruler, never a gate (2026-12-01): full risk only when SPY is above its 200-day and not "Sideways";
  otherwise half risk ($125 / $250), tagged "Outside SPY rule" (`tjl.config.risk_for`).
- Overnight carry (Claude's default, documented in `docs/tjl-bot.md`): in profit and above the 21 EMA at 15:45; no
  weekend/holiday/half-day/earnings; all carries together ≤ $5,000; an overnight hold without that decision is closed
  at the next open.
- Notion "Rule followed" is computed from execution deviations logged on the trade (go/no-go criterion 4).
- No replay of the rules on stock data has shown an edge (`runs/tjl-backtest/`). The user's test is forward paper
  trading; don't present the source trader's numbers as validation.

## Working here
- Develop on the session's branch and open a PR; the user merges. Every push to `main` redeploys the Worker, so don't
  merge 8:25-9:20 ET. Cloudflare also builds PR branches (`[previews]` in `tjl-starter/wrangler.toml`).
- Engine tests run on `tests/fake_alpaca.py`. Set `replace_lag` / `cancel_lag` to make it act like Alpaca
  (asynchronous replace/cancel, HTTP 403 on an oversized sell): the instant fake once hid a bug that only the real
  account showed. After any change to order code, run `smoke` on the paper account (10:00-14:00 ET, on a day the 9:15
  plan has no names; it refuses otherwise).
- The workflow runs the tests before every bot run, with its secrets around. `tests/conftest.py` strips the Alpaca and
  Telegram credentials so no test reaches a real service (a test once texted fake check results to the user).
- Cloudflare cron weekday numbers start at 1 = Sunday: write day names (`MON-FRI`); a Worker test enforces it.
- The repo and `tjl-state` are public: no account balances or secrets in files. Secrets live in GitHub Actions
  (`ALPACA_*`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`) and on the Worker (`GITHUB_TOKEN`, `ALPACA_*`, Access settings).

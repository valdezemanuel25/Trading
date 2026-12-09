# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is
The active project is an unattended **paper-trading bot** for one intraday stock strategy, "Trend Join Long" (rules
taken from a YouTube trader's videos and blogs; source of truth: `docs/intraday-stock-research.md`). It scans 75 large
caps premarket, flags at most 2 names, buys breakouts on Alpaca **paper**, manages them and reports.

Before changing the bot, read `docs/tjl-bot.md` (how it runs, limits, kill switches, setup, known limits) and
`docs/audit-2026-12-03.md` (latest audit, first live trades: what was fixed, what is still open, the user's decisions; the previous one is `docs/audit-2026-11-30.md`).

Everything else is older research, kept for reference: ES-futures backtests (`backtest/`, `research/`, `data/`,
`docs/strategy-search.md`, `docs/backtest-log.md`), the "Journal Triggers" TradingView/thinkorswim indicators (`pine/`,
`thinkorswim/`, README.md), and an RSI(2) signal for manual trading on Liquid (`liquid/`, `docs/live-setup.md`). The
manual Liquid routines for Trend Join (`docs/tjl-routines.md`, `runs/tjl/`) are superseded by the bot but share its rule
code.

## Commands
- Tests (the code is stdlib only; pytest is the only dependency): `python3 -m pytest tests/ -q`. Use `python3 -m pytest`,
  not bare `pytest`: the tests import `tjl`/`tjlbot` from the repo root, which only `-m` puts on `sys.path`.
- One test: `python3 -m pytest tests/test_tjlbot.py -q -k partial_waits`
- Worker tests: `node --test tjl-starter/test/*.test.mjs` (pass the files: `node --test tjl-starter/test` fails on Node 22).
- Bot CLI, needs paper keys `ALPACA_KEY_ID`/`ALPACA_SECRET_KEY`: `python3 -m tjlbot auto|status|preflight|smoke --state DIR`
  (DIR = a checkout of branch `tjl-state`). `python3 -m tjlbot crosscheck ...` needs no keys.
- Rules CLI used by the manual routines: `python3 -m tjl after-close|morning|trigger|shadow|check|audit` (usage in
  `tjl/__main__.py`).
- Start a run of the live bot (GitHub Actions; modes `auto`, `preflight` read-only, `smoke` = a 3-share SPY round trip):
  `echo '{"ref":"main","inputs":{"mode":"preflight"}}' | gh api -X POST repos/valdezemanuel25/Trading/actions/workflows/tjl-bot.yml/dispatches --input -`
  Check reports land in `runs/tjl-bot/checks/` on `tjl-state`; `gh api .../actions/runs/<id>/logs` gives the log zip.
- Read the bot's live state: `git fetch origin tjl-state && git show FETCH_HEAD:runs/tjl-bot/<YYYY-MM-DD>/events.jsonl`
- thinkorswim: `JournalTriggersStrategy.ts` and `JournalTriggersLite.ts` are generated from `JournalTriggers.ts` by
  `python3 thinkorswim/build_strategy.py` / `build_lite.py`; don't edit the generated files.

## Bot architecture
Runtime chain, weekdays: Cloudflare Worker `tjl-starter` (crons 8:38, 10:25, 14:15 ET; a 15:52 ET close-all backstop
on Alpaca paper, `src/backstop.js`, closes anything the bot left open and did not carry) → GitHub `workflow_dispatch` of
`.github/workflows/tjl-bot.yml` (concurrency group `tjl-bot`: one job at a time, a newer start replaces a queued one;
the test suite must pass before the bot runs) → `python -m tjlbot auto --state state` (`state` = clone of `tjl-state`)
→ Alpaca paper REST. A GitHub job lasts at most ~6 h, so a day is a morning job (to 14:15) plus an afternoon job.
`Bot.auto()` decides from the New York clock what is due, so late, duplicate or check-mode starts are harmless. The
Worker also serves a live console (`tjl-starter/src/console.js`, `page.js`; behind Cloudflare Access).

- `tjl/` is the strategy: pure functions on plain bar dicts, shared with the manual routines. `after_close` (daily
  screen, SPY regime, sector heat, A+ boxes) → `morning` (gappers, premarket high/RVOL, final ≤ 2 names) → `trigger`
  (breakout check, version A/B choice, sizing) → `manage` (partials, trails, 15:45 carry) and `shadow` (bar
  simulation). `config.py` holds every threshold, the 75-name universe and `risk_for()`. A rule change goes into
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
- State on `tjl-state` (a public branch): `runs/tjl-bot/book.json` (all trades across days) and
  `runs/tjl-bot/<date>/{day.json, events.jsonl, morning.json, after_close.json, report.md, notion_rows.json}`.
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
- The rules have never been backtested on stock data (every backtest here is ES futures). The user chose forward paper
  testing and skipped a historical replay for now; don't present the source trader's numbers as validation.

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

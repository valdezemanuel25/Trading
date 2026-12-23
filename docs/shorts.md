# Shorts: what was tested, and what the bot would need

Asked for by the user on 2026-12-22: test a short setup, find out which Alpaca account shorting needs, and tie it into
one two-way plan (buy the breakout, short the rejection). **The bot is still long only.** On 2026-12-23 the user chose
"Track shorts, no orders": the bot logs the rejection short after the close (next section).

## Tracking on new days (no orders)

- **What:** `tjlbot/shortwatch.py`, called by the end-of-day report. For each name on the bot's final list it looks for
  the rejection short (`tjl/rejection.py`, the same code the replay uses) on the day's 5-minute bars and simulates it.
  A name added by the 9:30-12:00 re-check counts from the first full candle after it joined.
- **Where:** on `tjl-state`, `runs/tjl-bot/short-log.jsonl` (one line per watched name) and `short-summary.md` (totals,
  with 10:00 entries apart from later ones), plus a line in `report.md` and in the weekly summary.
- **From:** 2026-12-28. Earlier days were already looked at, so they don't count. Half days are skipped.
- **Missed days:** a day whose report ran early or not at all is filled in by the next report, up to 14 days back.
- **Decision:** the user reviews at about 30 shorts. At the replay's mix only about 10 of those are the later entries
  that looked better, so 30 may not settle that question. No rule changes before then.
- **Limits:** each short stands alone (no 2-trade cap, no daily budget), and Rule 201 is not checked (14 of the replay's
  637 rejection shorts were under it).

## Tests (replay 2024-02-01 to 2026-12-08, one fixed definition each, 0.15% round-trip cost)

| | Trades | Win % | Per trade | Net $ | Max drawdown |
|---|---|---|---|---|---|
| Bot's rules, buys only | 217 | 47% | -0.020R | -$262 | $2,923 |
| 1. Break below the premarket low (rules mirrored) | 110 | 53% | -0.003R | -$161 | $643 |
| 2. Rejection at the buy line, shorts only | 637 | 48% | -0.013R | +$255 | $5,619 |
| 2. Two-way plan: those shorts plus the bot's buys | 753 | 47% | -0.019R | -$480 | $5,228 |

Definitions are in `tjlbt/shortside.py`; tables in `runs/tjl-backtest/pmlshort/compare.md` and `twoway/compare.md`.

- **No edge in either.** Both shorts come out near zero per trade (rejection: -0.013R, +/- 0.065R at two standard errors).
- **The two-way plan has a larger drawdown than the buys alone** ($5,228 against $2,923), on 3.5 times the trades. It
  would have passed the -$3,000 test pause.
- **A rejection does not mean the breakout failed.** 101 of the bot's 217 buys closed below VWAP first and broke out
  later; those 101 averaged +0.016R, about the same as the rest.
- **Seen after the fact, not proven:** 426 shorts entered at exactly 10:00, most of the loss (-$5,133). The 211 later
  ones, a drop through VWAP while the bot was watching, made +$5,388 (+0.107R, +/- 0.126R), but only +$536 of it in
  2026. The split was found by looking at the results, so only new days can test it.
- Half of the premarket-low shorts (53 of 110) came while SEC Rule 201 was on (stock down 10%+), when a short may only
  fill above the best bid, so part of them could not have been filled as simulated.
- Same biases as every replay here: today's stock list (names that did well since, which counts against shorts).

## The seven "never broke out" stocks, 2026-12-14 to 12-22

| Stock | Rejection short, at $125 risk |
|---|---|
| BB 12-14 | +$162 |
| CRWD 12-14 | +$153 |
| NET 12-16 | -$8 |
| MRNA 12-17 | +$40 |
| TWST 12-21 | -$48 |
| HPQ 12-22 | -$53 |
| MRNA 12-22 | -$2 |

Three of seven won, +$243 in total, almost all from BB and CRWD on one day. These seven were picked because they never
broke out, which is only known at the end of the day. MRNA 12-17 and TWST come from the replay; the other five were
run separately through the same rule code on Webull 5-minute bars, because the replay had picked other names on those days
(it does not copy the live 9:30-12:00 re-check). Each is taken alone, without the 2-trade cap or daily budget.

The replay's own rejection shorts for 12-09 to 12-22: 7 trades, 2 won, -$221 (`runs/tjl-backtest/shorts-dec/`).

## Alpaca account

No separate or different account. Read from the paper account on 2026-12-22 (`python -m tjlbt shortcheck`): margin
account, over the $2,000 minimum, shorting on, 310 of the 311 names easy to borrow (not USAR). Paper trading supports
shorts but charges no borrow fee; easy-to-borrow names have none on a live account either.
Sources: https://docs.alpaca.markets/us/docs/margin-and-short-selling and https://docs.alpaca.markets/us/docs/paper-trading

## What the bot would need before it can short

1. **Signal** (`tjl/trigger.py`): the rejection check next to the breakout check, with the stop at the buy line.
2. **Orders** (`tjlbot/engine.py`): entry = sell, stop = buy stop above, partials and close = buy. Alpaca reports a
   short as a negative quantity, and `close()` only acts on a positive one today, so it would leave a short open.
3. **Risk** (`tjlbot/risk.py`): `open_risk` counts a short as no risk, so the $500 daily budget would be wrong.
4. **Management** (`tjl/manage.py`): targets, 21 EMA exit and stop moves mirrored. No overnight shorts (a gap up
   overnight has no limit), so the 15:45 carry check always closes them.
5. **Recovery**: `_live_stop`, partial sync and reconcile look for sell stops only.
6. **15:52 backstop and status page** (`tjl-starter/`): both look for sell stops only; the backstop can close a short
   but could not put its stop back.
7. **Checks before each short**: still easy to borrow, and not under Rule 201 (skip the trade if it is).
8. **Reports**: profit and loss, Notion rows and texts assume buy first, then sell.
9. **Proof**: engine tests on the fake broker with negative positions, then a short smoke test (3 shares of SPY).

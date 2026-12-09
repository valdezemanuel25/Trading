"""Bot settings. Rule numbers live in tjl/config.py (from docs/intraday-stock-research.md); these are the
bot's own operating limits."""
import os

from tjl import config as C

PAPER_URL = "https://paper-api.alpaca.markets"
DATA_URL = "https://data.alpaca.markets"
# "iex": Alpaca's free plan (real-time IEX prices; consolidated SIP volume only 15+ min late).
# "sip": paid Algo Trader Plus plan (real-time consolidated data, no delay).
FEED = os.environ.get("TJL_FEED", "iex")
SIP_DELAY_MIN = 0 if FEED == "sip" else 16

# --- entry order (docs/tjl-bot.md "Entry order") ---
# "market" (default, the live rule since 2026-12-03) or "limit": a marketable limit buy priced a little above the
# last price the trigger saw, so a spike or a stale quote can't fill far above the plan. Off until the user sets the
# GitHub variable TJL_ENTRY=limit.
ENTRY_TYPE = os.environ.get("TJL_ENTRY", "market")
ENTRY_CAP_R = 0.10            # GUESS: limit = last + the smaller of 0.10 R ...
ENTRY_CAP_PCT = 0.003         # GUESS: ... and 0.3% of the price (PANW 12-03: min($2.38, $1.41) = $1.41)
ENTRY_WAIT_SEC = 10           # GUESS: how long an unfilled limit may rest before it is cancelled
ENTRY_TRIES = 2               # GUESS: limit misses allowed per name and day (a miss can retry on a later tick)

# --- hard limits (user 2026-11-26: "Daily loss is max $500 no matter what") ---
DAILY_MAX_LOSS = 500          # day P&L (equity vs last close, realized + open) never planned below -$500
MIN_RISK = 50                 # skip a trade if the remaining daily budget is smaller than this
MAX_OPEN_POSITIONS = 2        # carried positions count
MAX_ORDERS_PER_DAY = 40       # runaway-loop guard
NOTIONAL_CAP = C.MARGIN_CAP * C.LEV_MAX     # $25,000, same cap as the Liquid plan ($2,500 margin at 10x)
TEST_DRAWDOWN_PAUSE = -3000   # go/no-go: pause new trades at -$3,000 P&L since the test started (Bot.test_pnl)
CARRY_MAX_NOTIONAL = 5000     # overnight: everything carried together <= $5,000, so a 10% gap costs <= $500
EARNINGS_MAX_AGE_DAYS = 3     # no carry on an earnings calendar older than this (the 16:37 task refreshes it)

# --- clock (ET minutes after midnight) ---
SCAN_AT = 9 * 60 + 15         # premarket scan; uses consolidated data up to 9:00 (the doc's 9:00 morning check)
PM_DATA_TO = "09:00"
MORNING_END = 14 * 60 + 15    # morning job hands over to the afternoon job (GitHub Actions 6-hour job limit)
FLATTEN_AT = 15 * 60 + 50     # closes go out at 15:50 so the position is flat by 15:51
DAY_END = 16 * 60 + 15
EOD_AT = 16 * 60 + 12         # consolidated 5m bars through 15:55 are available by then on the free plan
LOOP_SECONDS = 30
WATCH_MAX = 8                 # watch-only rows a day (unranked names first, then the largest filtered gaps)
HEARTBEAT_SECONDS = 900       # a "heartbeat" line in events.jsonl every 15 min while a job runs
STALE_TRADE_SEC = 180         # no entry on a price older than this
GIT_SYNC_SECONDS = 600
FLAG_CHECK_SECONDS = 60      # HALT / FLATTEN set from the console reach a running job within about a minute

ETFS = ["SPY", "QQQ", "SMH", "IGV", "XLE", "XBI"]

"""Trend Join Long (TJL) paper test: fixed settings and the screening universe.

Source of truth for every number here: docs/intraday-stock-research.md.
Change a rule there first, then here.
"""

# --- Accounts and sizing ($25k sizing base on the shared $10k Liquid paper account) ---
SIZING_BASE = 25_000
RISK_APLUS = 500          # A+ (all 9 boxes)
RISK_NORMAL = 250         # everything else that passes the core rules
SPY_LOW_CONFIDENCE_FACTOR = 0.5   # SPY is a confidence ruler (user 2026-12-01): see risk_for()
MARGIN_CAP = 2_500        # per position
LEV_MIN, LEV_MAX = 2, 10
MAX_TRADES_PER_DAY = 2
DAILY_LOSS_LIMIT = -500   # realized + open, Trend Join trades only
FEE_ROUND_TRIP_EST = 0.0015   # 0.15% of notional, estimate until the first paper fills confirm it



def risk_for(grade, spy):
    """$ risk for a trade that passes the rules. SPY is a confidence ruler, not a gate (user 2026-12-01): full risk
    only when SPY is above its 200-day and not sideways; otherwise half (A+ $250, normal $125), tagged
    "Outside SPY rule". Before 2026-12-01 a sideways SPY blocked every trade and below the 200-day only A+ traded.
    Returns (risk $, outside_spy_rule)."""
    base = RISK_APLUS if grade == "A+" else RISK_NORMAL
    if spy.get("above200") and spy.get("state") != "Sideways":
        return base, False
    return base * SPY_LOW_CONFIDENCE_FACTOR, True


# --- Rule thresholds ---
MIN_PRICE = 5.0
MIN_MCAP = 1e9
MIN_AVG_VOL = 1_000_000          # shares, 20-day average
MIN_ADR_CORE = 0.03              # step 1: not range-bound
GAP_MIN = 0.03                   # step 2
GAP_FALLBACK = 0.02              # step 2: "2% acceptable per video 7 if the list is empty" (only when no name passes at 3%)
# --- Fallback lanes (user 2026-12-09; docs/superpowers/specs/2026-12-09-fallback-lanes-design.md) ---
# Lanes in order. core = the main rules; the rest only fill a slot the lanes before them left empty.
LANE_ORDER = ("core", "gap2", "below200", "adr25", "next")
FALLBACK_LANES = LANE_ORDER[1:]
LANE_NAMES = {"core": "main rules", "gap2": "2% gap", "below200": "below 200d, strong gapper",
              "adr25": "ADR20 2.5%", "next": "next in line at 11:00"}
LANE_TRIAL_FACTOR = 0.25          # a fallback lane trades at quarter size until it has earned more
LANE_MIN_TRADES = 10              # closed real trades before a lane is judged
LANE_EARN_R = 0.2                 # average R at or above this: full size
LANE_OFF_R = -0.3                 # average R at or below this: the lane stops trading
LANE_SINCE = {}                   # {lane: "YYYY-MM-DD"}: only trades from that date count (turns an off lane back on)
BELOW200_RVOL = 5.0               # below200 lane: premarket RVOL >= 5 (and gap >= 3%)
ADR_FALLBACK = 0.025              # adr25 lane: ADR20 >= 2.5% ...
ADR25_RVOL = 1.5                  # ... with premarket RVOL >= 1.5 (and gap >= 3%)
NEXT_AT = 11 * 60                 # next lane: checked at 11:00 ET
PM_VOL_MIN = 20_000              # premarket shares
RVOL_A = 1.5                     # version A: premarket RVOL > 1.5
RVOL_B = 2.0                     # version B: intraday RVOL >= 2.0 (14-day lookback)
RVOL_LOOKBACK = 14
MIN_RVOL_DAYS = 10                # fewer prior sessions than this -> RVOL unknown (fails)
# A+ boxes
ADR_APLUS = 0.04
DOLLAR_VOL_APLUS = 5e9
MCAP_APLUS = 100e9
EXT_MAX = 0.10                   # <= 10% above the 20-day SMA
POS52_MIN = 0.80                 # >= 80% of the 52-week range ...
FROM_HIGH_MAX = 0.15             # ... or within 15% of the 52-week high
HOT_GROUPS = 2
# SPY regime
REGIME_MIN_DIST = 0.01           # close at least 1% from its 20-day SMA
REGIME_SLOPE_DAYS = 5

# --- Session times (ET, minutes after midnight) ---
WINDOW = {"A": (10 * 60, 15 * 60 + 30), "B": (10 * 60 + 5, 15 * 60 + 30)}
FLAT_BY = 15 * 60 + 51          # close by here unless the overnight rule says carry
CARRY_CHECK = 15 * 60 + 45      # overnight decision time (user allowed overnight holds 2026-11-26)
MORNING_CHECK = 9 * 60          # morning check runs at 9:00 ET (30 min before the open; user 2026-11-26)
RTH_OPEN, RTH_CLOSE = 9 * 60 + 30, 16 * 60

VERSION_NAME = {"A": "A: TJL-report", "B": "B: TJL-bot"}

# --- External ids ---
WEBULL_WATCHLIST_ID = "469684da9c224d59978706608a36c55a"   # "Trend Join"
NOTION_DATA_SOURCE = "collection://424af207-66ae-8152-bcb1-000b322dc897"  # "TJL Trades"

BOX_NAMES = {
    1: "1 Core + morning rules",
    2: "2 ADR20 4%+",
    3: "3 Dollar volume $5B+",
    4: "4 Market cap $100B+",
    5: "5 Hot sector top 2",
    6: "6 Real catalyst",
    7: "7 Not extended (20d SMA 10% or less)",
    8: "8 Upper 52-week range",
    9: "9 SPY trending",
}

# --- Universe: Liquid's US-listed single stocks with market cap >= $1B (checked on Webull 2026-11-26) ---
# ticker -> Liquid symbol. Excluded: ETFs/leveraged ETFs, non-US listings, pre-IPO markets,
# STRC (preferred stock), QNT (Liquid/Webull mapping unverified), names under $1B (GPRO, SHAZ, BOT, ...).
_PARA = {"COHR", "SMCI", "CRDO", "TER", "STX", "SOFI", "MELI", "VST", "CIEN", "CIFR"}
_IO = {"IONQ"}

GROUPS = {
    "Semis": ["NVDA", "AMD", "AVGO", "MRVL", "INTC", "QCOM", "ARM", "TSM", "ASML", "LRCX", "AMAT",
              "TER", "UMC", "CRDO"],
    "Memory/storage": ["MU", "SNDK", "WDC", "STX"],
    "AI hardware/optical": ["LITE", "COHR", "CIEN", "AAOI", "GLW", "DELL", "SMCI", "NOK"],
    "AI cloud": ["CRWV", "NBIS", "CBRS"],
    "Software": ["MSFT", "ORCL", "NOW", "CRWD", "PANW", "NET", "PLTR", "ZM", "IBM"],
    "Internet": ["GOOGL", "META", "AMZN", "NFLX", "RDDT", "BABA", "MELI", "EBAY", "DKNG", "TTWO"],
    "Crypto-linked": ["COIN", "MSTR", "HOOD", "IREN", "CIFR", "CRCL", "BMNR"],
    "Energy/power": ["CVX", "VST", "GEV", "BE"],
    "Health": ["LLY", "MRNA", "HIMS", "TWST"],
    "Consumer/auto": ["AAPL", "TSLA", "COST", "RIVN", "GME"],
    "Financials": ["ICE", "BX", "SOFI"],
    "Space/quantum/other": ["RKLB", "IONQ", "USAR", "BB"],
}
GROUP_ETF = {"Semis": "SMH", "Software": "IGV", "Energy/power": "XLE", "Health": "XBI"}
MIN_GROUP_SIZE = 3   # groups smaller than this can't be "hot"

TICKER_GROUP = {t: g for g, ts in GROUPS.items() for t in ts}

# Company names as headlines write them, for the catalyst read (tjlbot/catalyst.py): a headline counts for a ticker
# only if it names the company (case-sensitive, whole words) or the ticker. Keep one entry per UNIVERSE name.
COMPANY_NAMES = {
    "NVDA": ["Nvidia", "NVIDIA"], "AMD": ["Advanced Micro Devices"], "AVGO": ["Broadcom"], "MRVL": ["Marvell"],
    "INTC": ["Intel"], "QCOM": ["Qualcomm"], "ARM": ["Arm Holdings", "Arm"], "TSM": ["TSMC", "Taiwan Semiconductor"],
    "ASML": ["ASML"], "LRCX": ["Lam Research"], "AMAT": ["Applied Materials"], "TER": ["Teradyne"],
    "UMC": ["United Microelectronics"], "CRDO": ["Credo"],
    "MU": ["Micron"], "SNDK": ["Sandisk", "SanDisk"], "WDC": ["Western Digital"], "STX": ["Seagate"],
    "LITE": ["Lumentum"], "COHR": ["Coherent"], "CIEN": ["Ciena"], "AAOI": ["Applied Optoelectronics"],
    "GLW": ["Corning"], "DELL": ["Dell"], "SMCI": ["Super Micro", "Supermicro"], "NOK": ["Nokia"],
    "CRWV": ["CoreWeave"], "NBIS": ["Nebius"], "CBRS": ["Cerebras"],
    "MSFT": ["Microsoft"], "ORCL": ["Oracle"], "NOW": ["ServiceNow"], "CRWD": ["CrowdStrike"],
    "PANW": ["Palo Alto Networks", "Palo Alto"], "NET": ["Cloudflare"], "PLTR": ["Palantir"], "ZM": ["Zoom"],
    "IBM": ["IBM"],
    "GOOGL": ["Alphabet", "Google"], "META": ["Meta Platforms", "Meta"], "AMZN": ["Amazon"], "NFLX": ["Netflix"],
    "RDDT": ["Reddit"], "BABA": ["Alibaba"], "MELI": ["MercadoLibre", "Mercado Libre"], "EBAY": ["eBay"],
    "DKNG": ["DraftKings"], "TTWO": ["Take-Two"],
    "COIN": ["Coinbase"], "MSTR": ["MicroStrategy", "Strategy Inc"], "HOOD": ["Robinhood"], "IREN": ["IREN"],
    "CIFR": ["Cipher Mining"], "CRCL": ["Circle Internet"], "BMNR": ["BitMine", "Bitmine"],
    "CVX": ["Chevron"], "VST": ["Vistra"], "GEV": ["GE Vernova"], "BE": ["Bloom Energy"],
    "LLY": ["Eli Lilly", "Lilly"], "MRNA": ["Moderna"], "HIMS": ["Hims & Hers", "Hims"], "TWST": ["Twist Bioscience"],
    "AAPL": ["Apple"], "TSLA": ["Tesla"], "COST": ["Costco"], "RIVN": ["Rivian"], "GME": ["GameStop"],
    "ICE": ["Intercontinental Exchange"], "BX": ["Blackstone"], "SOFI": ["SoFi"],
    "RKLB": ["Rocket Lab"], "IONQ": ["IonQ"], "USAR": ["USA Rare Earth"], "BB": ["BlackBerry"],
}
# Tickers that are also everyday words in a capitalised headline: they count only as "$NET" or "(NYSE: NET)".
AMBIGUOUS_TICKERS = {"NOW", "NET", "BE", "ICE", "COST", "ARM", "META", "DELL", "COIN", "HOOD", "LITE", "BB", "ZM"}
UNIVERSE = sorted(TICKER_GROUP)


def liquid_symbol(ticker):
    if ticker in _PARA:
        return f"para:{ticker}"
    if ticker in _IO:
        return f"io:{ticker}"
    return f"xyz:{ticker}"

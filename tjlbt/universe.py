"""Stock-list builder: ranks every US common stock Alpaca lists by its 20-day average dollar volume.

  python3 -m tjlbt universe --out runs/tjl-universe/candidates.csv      (needs the paper keys; read-only)

It only suggests. The list the bot scans is tjl/universe.py, written by hand from this ranking (each name needs a
sector group for the hot-sector box, and company names for the headline read). Filters: listed on NYSE/Nasdaq/NYSE
American, tradable, a plain ticker (no ".", "/", "-": no preferreds, units, warrants), not an ETF/ETN/fund/trust by
name, last close >= $5 and 20-day average volume >= 1M shares (the bot's own step-1 floors, tjl.config).
ADR20 and the 200-day position are printed for information; the bot's daily screen still applies every rule.
"""
import csv
import datetime as dt
import re
import statistics

from tjl import config as C
from tjl.indicators import adr, sma

EXCHANGES = {"NYSE", "NASDAQ", "AMEX"}
NOT_STOCK = re.compile(r"\bETF\b|\bETN\b|\bETP\b|\bFund\b|\bTrust\b|\bTr\b|iShares|SPDR|ProShares|Direxion|"
                       r"Invesco|Vanguard|GraniteShares|Leveraged|\bLev\b|\b[23]X\b|\bBull\b|\bBear\b|Index|"
                       r"Notes due|\bWarrants?\b|\bRights?\b|\bUnits?\b|Preferred|Depositary Shares? .*Series",
                       re.I)


def stock_assets(assets):
    out, dropped = [], []
    for a in assets:
        sym, name = a.get("symbol", ""), a.get("name") or ""
        if a.get("exchange") not in EXCHANGES or not a.get("tradable") or not re.fullmatch(r"[A-Z]{1,5}", sym):
            continue
        if NOT_STOCK.search(name):
            dropped.append(sym)
            continue
        out.append({"symbol": sym, "name": name, "exchange": a["exchange"]})
    return out, dropped


def rank(rows, daily, min_price=C.MIN_PRICE, min_vol=C.MIN_AVG_VOL):
    """rows: stock_assets() output; daily: {sym: tjl daily bar dicts, oldest first}. Returns ranked dicts."""
    out = []
    for r in rows:
        bars = daily.get(r["symbol"]) or []
        if len(bars) < 20:
            continue
        last20 = bars[-20:]
        vol20 = statistics.fmean(b["volume"] for b in last20)
        dvol20 = statistics.fmean(b["volume"] * b["close"] for b in last20)
        close = bars[-1]["close"]
        if close < min_price or vol20 < min_vol:
            continue
        s200 = sma([b["close"] for b in bars], 200)
        out.append({**r, "close": round(close, 2), "avg_vol20": round(vol20), "dollar_vol20": round(dvol20),
                    "adr20": round(adr(bars, 20) or 0, 4), "above200": "" if s200 is None else close > s200,
                    "in_bot": r["symbol"] in C.TICKER_GROUP})
    out.sort(key=lambda r: -r["dollar_vol20"])
    for i, r in enumerate(out):
        r["rank"] = i + 1
    return out


def build(api, out_path, top=800, log=print):
    from tjlbot.market import to_bars
    rows, dropped = stock_assets(api.assets())
    log(f"{len(rows)} plain US stocks listed; {len(dropped)} dropped by name (ETF, fund, trust, ...)")
    end = dt.date.today()
    start = end - dt.timedelta(days=330)
    daily = {}
    syms = [r["symbol"] for r in rows]
    for i in range(0, len(syms), 100):
        chunk = syms[i:i + 100]
        raw = api.bars(chunk, "1Day", f"{start}T00:00:00Z", f"{end}T00:00:00Z", "sip", "split")
        daily.update({s: to_bars(v, daily=True) for s, v in raw.items()})
        if i % 1000 == 0:
            log(f"daily bars: {i + len(chunk)}/{len(syms)}")
    ranked = rank(rows, daily)[:top]
    cols = ["rank", "symbol", "name", "exchange", "close", "avg_vol20", "dollar_vol20", "adr20", "above200", "in_bot"]
    with open(out_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(ranked)
    log(f"wrote {len(ranked)} names to {out_path}; as of {end}")
    return ranked

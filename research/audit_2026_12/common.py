"""Shared data and indicator code for the December 2026 audit (research only, no orders).

Two data sets:
1. LIQUID: the saved Liquid weekday closes in liquid/history/<KEY>.json (from 2026-05-11, what the live check uses)
   plus Liquid's own sma200 per candle (saved from 2026-11-24), plus OHLC pulled with show_chart for candles from
   2026-10-01 (research/audit_2026_12/data/liquid_1d_<KEY>.csv). Used for the exact replay of the live rules.
2. LONG: the repo's Databento daily series (research/strategies2.py load_all: futures chained into a total-return
   index, stocks split-adjusted; 00:00 UTC days; ends 2026-10-28), extended with Liquid weekday OHLC from 2026-10-29
   to 2026-12-11 by scaling Liquid prices to the Databento level on 2026-10-28 (only returns matter after that).
   Used for the variant backtests. 200-day SMA = 200 weekday closes (the backtest reference; the live check switches
   to it about mid-February 2027). The first 200 days of each series have no SMA, so no signal is taken there.

KEY -> Databento name: SP500 -> ES, NQ100 -> NQ, NVDA, GOOGL, CL.
"""
import csv
import datetime as dt
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "research"))
sys.path.insert(0, os.path.join(ROOT, "backtest"))
sys.path.insert(0, os.path.join(ROOT, "liquid"))

KEYS = ["SP500", "NQ100", "NVDA", "GOOGL", "CL"]
DB = {"SP500": "ES", "NQ100": "NQ", "NVDA": "NVDA", "GOOGL": "GOOGL", "CL": "CL"}
SYMBOL = {"SP500": "xyz:SP500", "NQ100": "xyz:XYZ100", "NVDA": "xyz:NVDA", "GOOGL": "xyz:GOOGL", "CL": "xyz:CL"}
GO_LIVE = pd.Timestamp("2026-11-25")
LAST = pd.Timestamp("2026-12-11")          # latest completed weekday candle when the audit ran (2026-12-12, a Saturday)
SPLICE = pd.Timestamp("2026-10-28")        # last Databento day
NOTIONAL, COST_USD = 5000.0, 5.0           # $5 per round trip = 0.10% of $5,000


def ts_day(ms):
    return pd.Timestamp(dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).date())


def liquid_history(key):
    """-> (weekday closes Series, calendar closes Series incl. weekends, Liquid sma200 Series), completed <= LAST."""
    d = json.load(open(os.path.join(ROOT, "liquid", "history", f"{key}.json")))
    cal = pd.Series({ts_day(x["t"]): float(x["c"]) for x in d["candles"]}).sort_index()
    cal = cal[cal.index <= LAST]
    wk = cal[cal.index.dayofweek < 5]
    liq = pd.Series({ts_day(x["t"]): float(x["v"]) for x in d.get("liquid_sma200", [])}).sort_index()
    return wk, cal, liq


def liquid_ohlc(key):
    """Weekday OHLC from the show_chart pull (candles from 2026-10-01), completed candles only."""
    rows = list(csv.DictReader(open(os.path.join(HERE, "data", f"liquid_1d_{key}.csv"))))
    df = pd.DataFrame({ts_day(int(r["timestamp_ms"])): {c: float(r[c]) for c in ("open", "high", "low", "close")}
                       for r in rows}).T.sort_index()
    df = df[(df.index.dayofweek < 5) & (df.index <= LAST)]
    return df


def rsi2_series(c):
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=0.5, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=0.5, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def add_indicators(s):
    c = s["close"]
    s["sma200"] = c.rolling(200).mean()
    s["sma100"] = c.rolling(100).mean()
    s["sma50"] = c.rolling(50).mean()
    s["sma5"] = c.rolling(5).mean()
    s["rsi2"] = rsi2_series(c).fillna(100.0)    # flat stretch (no down move) -> 100, as liquid/rsi2_daily.py
    down = np.zeros(len(c), int)
    cv = c.to_numpy()
    for i in range(1, len(cv)):
        down[i] = down[i - 1] + 1 if cv[i] < cv[i - 1] else 0
    s["down"] = down
    return s


def long_series():
    """Databento series to 2026-10-28 + Liquid weekday OHLC to LAST, per KEY, with indicators."""
    import strategies2 as s2
    base = s2.load_all([DB[k] for k in KEYS])
    out, checks = {}, {}
    for k in KEYS:
        s = base[DB[k]][["open", "high", "low", "close"]].copy()
        liq = liquid_ohlc(k)
        k_scale = s.loc[SPLICE, "close"] / liq.loc[SPLICE, "close"]
        ext = liq[liq.index > SPLICE] * k_scale
        s = pd.concat([s, ext])
        out[k] = add_indicators(s)
        # agreement of daily returns where both exist (saved Liquid closes from 2026-05-11 to 2026-10-28)
        wk, _, _ = liquid_history(k)
        both = pd.DataFrame({"db": base[DB[k]]["close"], "lq": wk}).dropna()
        r = both.pct_change().dropna()
        checks[k] = dict(days=len(r), corr=float(r.db.corr(r.lq)),
                         mean_abs_diff_bp=float((r.db - r.lq).abs().mean() * 1e4),
                         cum_db=float(both.db.iloc[-1] / both.db.iloc[0] - 1),
                         cum_lq=float(both.lq.iloc[-1] / both.lq.iloc[0] - 1),
                         first=str(both.index[0].date()), last=str(both.index[-1].date()))
    return out, checks


def pnl(entry, exit_):
    return NOTIONAL * (exit_ / entry - 1) - COST_USD

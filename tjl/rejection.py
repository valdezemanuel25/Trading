"""The rejection short: a watched name that turns away from its buy line. Research only: the bot places no shorts.

One definition, fixed on 2026-12-22 (docs/shorts.md), shared by the replay (tjlbt/shortside.py) and the forward log
(tjlbot/shortwatch.py):
  signal  from 10:00 (or from when the name joined the list) to 15:30 ET: the first completed 5m candle that closes
          below the day's VWAP while the buy line (premarket high or earlier high of day) has not been broken since
  entry   that close; stop = the buy line
  exits   version A's, mirrored (1/3 at 1R, 1/3 at 2R, the rest on a close above the 21 EMA); flat at 15:50
"""
from . import config as C
from . import shadow
from .indicators import vwap_series
from .webull import minutes_et

START, END = C.WINDOW["A"]


def signal(b5, m, start=START):
    """The last completed bar (start m - 5) of one day's bars is a rejection: {entry, line, before}, else None."""
    pre = [b for b in b5 if b["session"] == "PRE"]
    before = [b for b in b5 if b["session"] == "RTH" and minutes_et(b["t"]) < m]
    if not pre or not before or minutes_et(before[-1]["t"]) != m - 5:
        return None
    line = max(b["high"] for b in pre)
    for b in before:
        if b["high"] > line:
            if minutes_et(b["t"]) >= start:
                return None                    # it did break out while the bot could buy
            line = b["high"]
    entry = before[-1]["close"]
    if entry >= vwap_series(before)[-1] or entry >= line:
        return None
    return {"entry": entry, "line": line, "before": before}


def simulate(b5, day, entry_min, entry, stop, version="A"):
    """(tjl.shadow.simulate's result, cost in R) for a short: a long on -price, since the exit rules only compare
    prices and average them. Exit prices in the result are negative."""
    neg = [{**b, "open": -b["open"], "high": -b["low"], "low": -b["high"], "close": -b["close"]} for b in b5]
    return (shadow.simulate(neg, day, entry_min, -entry, -stop, version),
            C.FEE_ROUND_TRIP_EST / ((stop - entry) / entry))

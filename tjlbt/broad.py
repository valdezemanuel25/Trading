"""A broad, point-in-time stock list for the entry study (tjlbt/entries.py), built from Alpaca's free data.

Research only. Why: the bot's 75 names were picked in November 2026, many because they had already run, so a backtest
on them looks at known winners (survivorship and hindsight). Here every trading day picks its own list from what was
known that morning: the most liquid US stocks by the prior 20 days' dollar volume, including names that were later
delisted (Alpaca lists them as inactive assets; some have no bars, which leaves a little survivorship in).

Files under ROOT (kept in the Actions cache, never in git: the repo is public and the bars are Alpaca's):
  assets.json              symbols: active + inactive US equities on the main exchanges, ETFs/funds dropped by name
  1d/YYYY-MM.csv.gz        sym, epoch, o, h, l, c, v   daily SIP bars, split-adjusted
  candidates.json          {date: [[sym, gap, adv_rank, adv_usd, adv_sh, above50, atr_pct], ...]}
  5m/YYYY-MM-DD.csv.gz     sym, epoch, o, h, l, c, v   5m SIP bars 4:00-16:00 ET of that day's candidates + SPY

Candidate on day D: prior close >= $10, 20-day average dollar volume >= $20M and among the TOP most liquid that
morning (the bot's 75 names always count as liquid enough), and an opening gap (D's official open vs D-1's close) of
at least 3% either way. The open is known at 9:30 and every entry in the study is 9:35 or later, so this looks ahead
at nothing.
"""
import csv
import datetime as dt
import gzip
import json
import os
import re
import time
from array import array

from tjl import config as C
from tjl.webull import ET

EXCHANGES = {"NYSE", "NASDAQ", "AMEX", "ARCA", "BATS", "NYSEARCA"}
FUNDISH = re.compile(r"\b(ETF|ETN|FUND|TRUST|PROSHARES|DIREXION|ISHARES|SPDR|INVESCO|VANGUARD|2X|3X|-1X|"
                     r"LEVERAGED|INVERSE|ULTRA|BULL|BEAR|NOTES?|WARRANTS?|RIGHTS?|UNITS?|PREFERRED|DEPOSITARY SH)\b",
                     re.I)
MIN_PRICE = 10.0
MIN_ADV_USD = 20e6
TOP = 1000
GAP_MIN = 0.03
PACE = 0.32                     # seconds between data requests (free plan: 200 a minute)


# ---------- fetch ----------
def fetch_assets(api, root):
    p = os.path.join(root, "assets.json")
    if os.path.exists(p):
        return json.load(open(p))
    syms = set()
    for status in ("active", "inactive"):
        for a in api._req("GET", f"{api.t}/v2/assets", {"status": status, "asset_class": "us_equity"}) or []:
            s, name = a.get("symbol", ""), a.get("name") or ""
            if a.get("exchange") not in EXCHANGES or not re.fullmatch(r"[A-Z]{1,5}(\.[A-Z])?", s):
                continue
            if FUNDISH.search(name):
                continue
            syms.add(s)
    syms |= set(C.UNIVERSE) | {"SPY"}
    out = sorted(syms)
    os.makedirs(root, exist_ok=True)
    json.dump(out, open(p, "w"))
    print(f"assets: {len(out)} symbols")
    return out


def _write(p, rows):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with gzip.open(tmp, "wt", newline="") as f:
        w = csv.writer(f)
        for r in sorted(rows, key=lambda r: (r[0], r[1])):
            w.writerow(r)
    os.replace(tmp, p)


def _rows(raw):
    for s, bars in raw.items():
        for b in bars:
            ts = int(dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).timestamp())
            yield (s, ts, b["o"], b["h"], b["l"], b["c"], b.get("v") or 0)


def fetch_daily(api, root, syms, start, end, chunk=400):
    """Month files of daily bars; finished months (ending > 3 days ago) are skipped on a rerun."""
    d0, d1 = dt.date.fromisoformat(start), dt.date.fromisoformat(end)
    m = d0.replace(day=1)
    while m <= d1:
        nxt = (m + dt.timedelta(days=32)).replace(day=1)
        p = os.path.join(root, "1d", f"{m:%Y-%m}.csv.gz")
        last = min(nxt - dt.timedelta(days=1), d1)
        if not (os.path.exists(p) and last < dt.date.today() - dt.timedelta(days=3)):
            rows = []
            for i in range(0, len(syms), chunk):
                raw = api.bars(syms[i:i + chunk], "1Day", f"{max(m, d0)}T00:00:00Z", f"{last}T23:59:59Z", "sip",
                               "split")
                rows.extend(_rows(raw))
                time.sleep(PACE)
            _write(p, rows)
            print(f"daily {m:%Y-%m}: {len(rows)} bars")
        m = nxt


def fetch_5m(api, root, cands, chunk=100):
    """One file per day: 5m bars of that day's candidates and SPY (premarket from 4:00 ET)."""
    for i, (day, rows) in enumerate(sorted(cands.items())):
        p = os.path.join(root, "5m", f"{day}.csv.gz")
        if os.path.exists(p):
            continue
        syms = sorted({r[0] for r in rows} | {"SPY"})
        out = []
        for j in range(0, len(syms), chunk):
            raw = api.bars(syms[j:j + chunk], "5Min", f"{day}T08:00:00Z", f"{day}T21:00:00Z", "sip", "split")
            out.extend(_rows(raw))
            time.sleep(PACE)
        _write(p, out)
        if i % 50 == 0:
            print(f"5m {day}: {len(syms)} symbols, {len(out)} bars ({i + 1}/{len(cands)} days)")


# ---------- daily table ----------
class Daily:
    """Per symbol: column arrays (date ordinal, o, h, l, c, v). Symbols never liquid enough are skipped at load."""

    def __init__(self, cols):
        self.cols = cols

    @classmethod
    def load(cls, root, min_month_usd=10e6):
        """Two passes over the month files so memory stays small: first the symbols that ever had a month with an
        average dollar volume >= min_month_usd (plus SPY and the bot's 75), then their bars."""
        files = [os.path.join(root, "1d", fn) for fn in sorted(os.listdir(os.path.join(root, "1d")))]
        keep = {"SPY"} | set(C.TICKER_GROUP)
        for p in files:
            tot = {}
            with gzip.open(p, "rt") as f:
                for r in csv.reader(f):
                    if r:
                        x = tot.setdefault(r[0], [0.0, 0])
                        x[0] += float(r[5]) * float(r[6])
                        x[1] += 1
            keep |= {s for s, (u, n) in tot.items() if u / n >= min_month_usd}
        cols = {}
        for p in files:
            with gzip.open(p, "rt") as f:
                for r in csv.reader(f):
                    if not r or r[0] not in keep:
                        continue
                    c = cols.get(r[0])
                    if c is None:
                        c = cols[r[0]] = {k: array("d") for k in ("d", "o", "h", "l", "c", "v")}
                    c["d"].append(dt.datetime.fromtimestamp(int(r[1]), ET).date().toordinal())
                    for k, x in zip(("o", "h", "l", "c", "v"), r[2:7]):
                        c[k].append(float(x))
        return cls(cols)   # month files are in order and each is sorted by symbol then time, so dates ascend


def candidates(daily, start, end, top=TOP, gap_min=GAP_MIN):
    """{date iso: [[sym, gap, adv_rank, adv_usd, adv_sh, above50, atr_pct], ...]} plus {date iso: spy_above200}."""
    d0, d1 = dt.date.fromisoformat(start).toordinal(), dt.date.fromisoformat(end).toordinal()
    spy = daily.cols["SPY"]
    days = [int(x) for x in spy["d"] if d0 <= x <= d1]
    idx = {s: {int(x): i for i, x in enumerate(c["d"])} for s, c in daily.cols.items()}
    out, spy200 = {}, {}
    for day in days:
        iso = dt.date.fromordinal(day).isoformat()
        si = idx["SPY"][day]
        if si >= 200:
            spy200[iso] = spy["c"][si - 1] > sum(spy["c"][si - 200:si]) / 200
        pool = []
        for s, c in daily.cols.items():
            if s == "SPY":
                continue
            i = idx[s].get(day)
            if i is None or i < 51:
                continue
            pc = c["c"][i - 1]
            if pc < MIN_PRICE or day - int(c["d"][i - 1]) > 5:
                continue
            adv_sh = sum(c["v"][i - 20:i]) / 20
            adv_usd = sum(c["c"][k] * c["v"][k] for k in range(i - 20, i)) / 20
            if adv_usd < MIN_ADV_USD and s not in C.TICKER_GROUP:
                continue
            pool.append((adv_usd, s, i, pc, adv_sh))
        pool.sort(reverse=True)
        rows = []
        for rank, (adv_usd, s, i, pc, adv_sh) in enumerate(pool, 1):
            if rank > top and s not in C.TICKER_GROUP:
                continue
            c = daily.cols[s]
            gap = c["o"][i] / pc - 1
            if abs(gap) < gap_min:
                continue
            sma50 = sum(c["c"][i - 50:i]) / 50
            trs = [max(c["h"][k], c["c"][k - 1]) - min(c["l"][k], c["c"][k - 1]) for k in range(i - 14, i)]
            rows.append([s, round(gap, 5), rank, round(adv_usd), round(adv_sh), pc > sma50,
                         round(sum(trs) / 14 / pc, 5), pc])
        out[iso] = rows
    return out, spy200


def load_5m(root, day):
    """{sym: [bar dicts]} for 4:00-16:00 ET of `day` (iso), oldest first."""
    p = os.path.join(root, "5m", f"{day}.csv.gz")
    out = {}
    if not os.path.exists(p):
        return out
    with gzip.open(p, "rt") as f:
        for r in csv.reader(f):
            if not r:
                continue
            t = dt.datetime.fromtimestamp(int(r[1]), ET)
            m = t.hour * 60 + t.minute
            if not 240 <= m < 960:
                continue
            out.setdefault(r[0], []).append({"m": m, "open": float(r[2]), "high": float(r[3]), "low": float(r[4]),
                                             "close": float(r[5]), "volume": float(r[6])})
    for v in out.values():
        v.sort(key=lambda b: b["m"])
    return out

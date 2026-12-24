"""Bar files for the replay: one gzip CSV per symbol and timeframe (epoch seconds, o, h, l, c, v), split-adjusted.

`fetch` pulls them from Alpaca's market-data API with the paper keys (consolidated SIP bars; free on the basic
plan for anything older than 15 minutes). The files are kept out of git: the repo is public and the bar data is
Alpaca's, so .github/workflows/tjl-bars.yml keeps one shared copy in the main branch's Actions cache.
"""
import csv
import datetime as dt
import gzip
import json
import os
import shutil
import time

from tjl.webull import ET
from tjlbot.broker import AlpacaError
from tjlbot.market import _session

TF_DIR = {"5Min": "5m", "1Day": "1d"}
STARTS = ".starts.json"


def _path(root, tf, sym, month):
    return os.path.join(root, TF_DIR[tf], sym, f"{month}.csv.gz")


def save(root, tf, sym, month, raw):
    """raw: Alpaca bar dicts ({t, o, h, l, c, v}) for one month; replaces that month's file."""
    save_file(_path(root, tf, sym, month), raw)


def save_file(p, raw):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    rows = {}
    for b in raw:
        ts = int(dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).timestamp())
        rows[ts] = (ts, b["o"], b["h"], b["l"], b["c"], b.get("v") or 0)
    with gzip.open(p, "wt", newline="") as f:
        w = csv.writer(f)
        for k in sorted(rows):
            w.writerow(rows[k])


def _rows(p):
    if not os.path.exists(p):
        return []
    with gzip.open(p, "rt") as f:
        return [(int(r[0]), *r[1:]) for r in csv.reader(f) if r]


def load(root, tf, sym):
    """tjl bar dicts (oldest first, ET times, session labels; daily bars have session "")."""
    d = os.path.join(root, TF_DIR[tf], sym)
    files = sorted(os.listdir(d)) if os.path.isdir(d) else []
    return _dicts([r for fn in files for r in _rows(os.path.join(d, fn))], tf)


def load_file(p, tf):
    return _dicts(_rows(p), tf)


def _dicts(rows, tf):
    out = []
    for ts, o, h, lo, c, v in rows:
        t = dt.datetime.fromtimestamp(ts, ET)
        out.append({"t": t, "date": t.date(), "open": float(o), "high": float(h), "low": float(lo),
                    "close": float(c), "volume": float(v), "session": "" if tf == "1Day" else _session(t)})
    return out


def _bars(api, chunk, tf, start, end, log, tries=10):
    """api.bars, waiting a minute when the account's shared 200-calls-a-minute limit is used up (HTTP 429)."""
    for i in range(tries):
        try:
            return api.bars(chunk, tf, start, end, "sip", "split")
        except AlpacaError as e:
            if e.code != 429 or i == tries - 1:
                raise
            log("rate limit: waiting 60 s")
            time.sleep(60)


def drop_split(api, root, symbols, log=print):
    """Delete the stored bars of symbols that split since they were saved, so fetch pulls them again. A split rescales
    every earlier price, so the oldest stored daily bar shows it. Returns the dropped symbols."""
    first = {}
    for s in symbols:
        d = os.path.join(root, TF_DIR["1Day"], s)
        files = sorted(os.listdir(d)) if os.path.isdir(d) else []
        if files:
            first.setdefault(files[0][:7], []).append(s)
    dropped = []
    for month, syms in sorted(first.items()):
        a = dt.date.fromisoformat(month + "-01")
        b = (a + dt.timedelta(days=32)).replace(day=1) - dt.timedelta(days=1)
        for i in range(0, len(syms), 25):
            raw = _bars(api, syms[i:i + 25], "1Day", f"{a}T00:00:00Z", f"{b}T23:59:59Z", log)
            for s in syms[i:i + 25]:
                now = {int(dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")).timestamp()): x["c"]
                       for x in raw.get(s) or []}
                old = next(((float(r[4]), now[r[0]]) for r in _rows(_path(root, "1Day", s, month)) if r[0] in now), None)
                if old and abs(old[0] / old[1] - 1) > 0.005:
                    dropped.append(s)
    for tf in TF_DIR.values():
        for s in dropped:
            shutil.rmtree(os.path.join(root, tf, s), ignore_errors=True)
        p = os.path.join(root, tf, ".done")
        if dropped and os.path.exists(p):
            with open(p) as f:
                keep = [x for x in f.read().splitlines() if x.split(" ")[-1] not in dropped]
            with open(p, "w") as f:
                f.write("\n".join(keep))
    if dropped:
        log(f"split since the last download, fetching again: {', '.join(sorted(dropped))}")
    return dropped


def find_starts(api, root, symbols, start, end, log=print):
    """Note the first day of today's company for each ticker that another one used before (SPCX: a fund until SpaceX
    listed). One request over the whole period, as the live bot makes, returns only today's company; `fetch` asks month
    by month, and for the months before the change Alpaca returns the earlier one, whatever its `asof` date says."""
    out = {}
    for i in range(0, len(symbols), 25):
        raw = _bars(api, symbols[i:i + 25], "1Day", f"{start}T00:00:00Z", f"{end}T23:59:59Z", log)
        for s in symbols[i:i + 25]:
            if raw.get(s):
                first = dt.datetime.fromisoformat(raw[s][0]["t"].replace("Z", "+00:00")).astimezone(ET).date()
                old = load(root, "1Day", s)
                if old and old[0]["date"] < first:
                    out[s] = first.isoformat()
    with open(os.path.join(root, TF_DIR["1Day"], STARTS), "w") as f:
        json.dump(out, f)
    if out:
        log(f"ticker used by another listing before: {out}")


def starts(root):
    """{symbol: first day of today's company}, only for tickers another listing used before (find_starts)."""
    p = os.path.join(root, TF_DIR["1Day"], STARTS)
    if not os.path.exists(p):
        return {}
    with open(p) as f:
        return {s: dt.date.fromisoformat(d) for s, d in json.load(f).items()}


def _covered(done, a, b):
    """The symbols (None = the whole list of the time) whose finished downloads from `a` reach `b` or later."""
    out = set()
    for line in done:
        key, _, sym = line.partition(" ")
        x, y = key.split("_")
        if x == str(a) and str(b) <= y:
            out.add(sym or None)
    return out


def fetch(api, root, symbols, tf, start, end, log=print):
    """Pull bars month by month (keeps each request's pages small and lets a rerun skip finished months).
    `.done` records "<month range> <symbol>" per finished symbol, so a longer stock list fetches only the new names.
    An older line with no symbol (one month for the whole list of the time) counts for every symbol that has a file.
    A month already stored to a later day is kept as it is. Returns the number of symbol-months pulled."""
    d0 = dt.date.fromisoformat(start)
    d1 = dt.date.fromisoformat(end)
    done_path = os.path.join(root, TF_DIR[tf], ".done")
    done = set(open(done_path).read().splitlines()) if os.path.exists(done_path) else set()
    m = d0.replace(day=1)
    n = 0
    while m <= d1:
        nxt = (m + dt.timedelta(days=32)).replace(day=1)
        a, b = max(m, d0), min(nxt - dt.timedelta(days=1), d1)
        key = f"{a}_{b}"
        final = b < dt.date.today() - dt.timedelta(days=3)
        have = _covered(done, a, b)
        todo = [s for s in symbols if not (s in have or
                (None in have and os.path.exists(_path(root, tf, s, f"{m:%Y-%m}"))))]
        n += len(todo)
        for i in range(0, len(todo), 25):
            chunk = todo[i:i + 25]
            raw = _bars(api, chunk, tf, f"{a}T00:00:00Z", f"{b}T23:59:59Z", log)
            for s in chunk:
                if raw.get(s):
                    save(root, tf, s, f"{m:%Y-%m}", raw[s])
            if final:       # the last days can still be corrected: pull them again next time
                done.update(f"{key} {s}" for s in chunk)
        os.makedirs(os.path.dirname(done_path), exist_ok=True)
        with open(done_path, "w") as f:
            f.write("\n".join(sorted(done)))
        log(f"{tf} {key}: {len(todo)} of {len(symbols)} symbols fetched")
        m = nxt
    return n

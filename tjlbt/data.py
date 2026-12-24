"""Bar files for the replay: one gzip CSV per symbol and timeframe (epoch seconds, o, h, l, c, v), split-adjusted.

`fetch` pulls them from Alpaca's market-data API with the paper keys (consolidated SIP bars; free on the basic
plan for anything older than 15 minutes). The files are kept out of git: the repo is public and the bar data is
Alpaca's, so the workflow keeps them in its Actions cache.
"""
import csv
import datetime as dt
import gzip
import os
import time

from tjl.webull import ET
from tjlbot.broker import AlpacaError
from tjlbot.market import _session

TF_DIR = {"5Min": "5m", "1Day": "1d"}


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


def fetch(api, root, symbols, tf, start, end, log=print):
    """Pull bars month by month (keeps each request's pages small and lets a rerun skip finished months).
    `.done` records "<month range> <symbol>" per finished symbol, so a longer stock list fetches only the new names.
    An older line with no symbol (one month for the whole list of the time) counts for every symbol that has a file."""
    d0 = dt.date.fromisoformat(start)
    d1 = dt.date.fromisoformat(end)
    done_path = os.path.join(root, TF_DIR[tf], ".done")
    done = set(open(done_path).read().splitlines()) if os.path.exists(done_path) else set()
    m = d0.replace(day=1)
    while m <= d1:
        nxt = (m + dt.timedelta(days=32)).replace(day=1)
        a, b = max(m, d0), min(nxt - dt.timedelta(days=1), d1)
        key = f"{a}_{b}"
        final = b < dt.date.today() - dt.timedelta(days=3)
        todo = [s for s in symbols if not final or not (f"{key} {s}" in done or
                (key in done and os.path.exists(_path(root, tf, s, f"{m:%Y-%m}"))))]
        for i in range(0, len(todo), 25):
            chunk = todo[i:i + 25]
            raw = _bars(api, chunk, tf, f"{a}T00:00:00Z", f"{b}T23:59:59Z", log)
            for s in chunk:
                if raw.get(s):
                    save(root, tf, s, f"{m:%Y-%m}", raw[s])
            done.update(f"{key} {s}" for s in chunk)
        os.makedirs(os.path.dirname(done_path), exist_ok=True)
        with open(done_path, "w") as f:
            f.write("\n".join(sorted(done)))
        log(f"{tf} {key}: {len(todo)} of {len(symbols)} symbols fetched")
        m = nxt

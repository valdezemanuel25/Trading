"""Temporary: how Alpaca resolves a reused or renamed ticker, against the stored daily bars. Removed after one run."""
import sys, datetime as dt
from tjl import config as C
from tjlbot.broker import Alpaca
from tjlbot import settings as S
from . import data
api, root, out = Alpaca(), sys.argv[1], open(sys.argv[2], "w")
def say(*a): print(*a, file=out, flush=True)
def get(syms, a, b, **kw):
    res, tok = {}, None
    while True:
        p = api._req("GET", f"{api.d}/v2/stocks/bars", {"symbols": ",".join(syms), "timeframe": "1Day", "start": a, "end": b,
            "feed": "sip", "adjustment": "split", "limit": 10000, "sort": "asc", "page_token": tok, **kw})
        for s, x in (p.get("bars") or {}).items(): res.setdefault(s, []).extend(x)
        tok = p.get("next_page_token")
        if not tok: return res
def d(b): return f"{len(b)} bars {b[0]['t'][:10]} c={b[0]['c']} .. {b[-1]['t'][:10]} c={b[-1]['c']}" if b else "none"
st = data.load(root, "1Day", "SPCX")
by = {}
for b in st: by.setdefault(f"{b['date']:%Y-%m}", []).append(b["close"])
say("stored SPCX", {m: (len(v), v[0], v[-1]) for m, v in by.items()})
for a, b in (("2025-11-17", "2026-12-22"), ("2025-12-01", "2025-12-31"), ("2026-05-01", "2026-05-31"), ("2026-06-01", "2026-06-30")):
    for kw in ({}, {"asof": "2026-12-22"}, {"asof": b}, {"asof": "-"}):
        say(a, b, kw, d(get(["SPCX"], a + "T00:00:00Z", b + "T23:59:59Z", **kw).get("SPCX")))
syms = sorted(set(C.UNIVERSE) | set(S.ETFS))
first, last = "2022-11-08", "2026-12-08"
say("all symbols, stored vs one request")
for i in range(0, len(syms), 25):
    now = get(syms[i:i + 25], first + "T00:00:00Z", last + "T23:59:59Z", asof=last)
    for s in syms[i:i + 25]:
        x = {b["t"][:10]: b["c"] for b in now.get(s, [])}
        y = {b["date"].isoformat(): b["close"] for b in data.load(root, "1Day", s) if first <= b["date"].isoformat() <= last}
        extra, missing = sorted(set(y) - set(x)), sorted(set(x) - set(y))
        diff = [k for k in x if k in y and abs(x[k] / y[k] - 1) > .005]
        if extra or missing or diff:
            say(s, "only stored", len(extra), extra[:1], extra[-1:], "only Alpaca now", len(missing), missing[:1], missing[-1:], "price differs", len(diff), diff[:1], diff[-1:])
say("done")

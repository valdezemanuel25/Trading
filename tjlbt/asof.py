"""The stock list as it was known each morning (research plan number 4).

The bot's 311 names were picked in November and December 2026, many because they had done well, and the replay trades them
back to 2024. Here every past day gets the list the same rule would have made that morning (tjlbt/universe.py): the TOP
US stocks by the 20-day dollar volume up to the day before, close >= $5, 1M shares a day, at the prices of that day.

Sources, all free:
  census   Alpaca's consolidated bars asked for every possible ticker of 1-4 letters "as traded" (asof=-), plus the 5-letter
           tickers of Alpaca's asset list and the fund reports. The asset list alone will not do: it no longer names most
           stocks that were bought out or delisted (SPLK, DFS, HES), though their bars are still there.
  listings one ticker can belong to several companies in turn (SPCX, ANSS, PARA). A listing is one company's stretch under
           one ticker, with its history as it looked on its last day (asof), so a renamed company keeps its past.
  funds    quarterly holdings as filed with the SEC then (N-PORT) of IWV, the Russell 3000 fund: the outside check, the
           proof that a ticker was a company's stock, and which tickers are share classes of one company (LEI).

Files in ROOT (Actions cache, never git: the bars are Alpaca's): census.json, funds.json, assets.json, listings.json,
daily/<listing>.csv.gz (epoch-day, o, h, l, c, v split-adjusted, raw close).
"""
import csv
import datetime as dt
import gzip
import itertools
import json
import os
import re
import string
import time
import urllib.request

from tjl import config as C
from tjl.webull import ET
from tjlbot.broker import AlpacaError

from .universe import EXCHANGES, NOT_STOCK

START = "2022-11-01"                 # 400 days and more before the first replayed day
MIN_MONTH_USD = 40e6                 # a listing whose best month trades less a day never comes near the top 300
GAP_SESSIONS = 5                     # no bars for longer than this: another listing
SEC_UA = {"User-Agent": "tjl-backtest research script contact@example.com", "Accept-Encoding": "gzip"}
IWV = ("1100663", "S000004341")
# Names in the lists that neither source says anything about, looked up by hand: a company's stock, or a fund.
BY_HAND = {"CYBR": True, "VRNA": True, "OCTO": True, "MRUS": True, "BITF": True, "DWAC": True, "NUKK": True, "TEVA~2": True,
           "PSKY": True, "SPLG": False, "FNGU~2": False, "FNGA": False, "ARKB": False}


def log(*a):
    print("ASOF", *a, flush=True)


def _json(p, make):
    if not os.path.exists(p):
        x = make()
        with open(p + ".part", "w") as f:
            json.dump(x, f)
        os.replace(p + ".part", p)
    with open(p) as f:
        return json.load(f)


# ---------- downloads ----------
def bars(api, syms, tf, start, end, adjustment, asof):
    """{symbol: Alpaca bars}, as the ticker was understood on `asof` ("-" = whoever traded under it)."""
    out, tok = {}, None
    while True:
        try:
            p = api._req("GET", f"{api.d}/v2/stocks/bars", {
                "symbols": ",".join(syms), "timeframe": tf, "start": start, "end": end, "feed": "sip", "limit": 10000,
                "adjustment": adjustment, "asof": asof, "page_token": tok})
        except AlpacaError as e:
            if e.code != 429:
                raise
            time.sleep(20)
            continue
        for s, x in (p.get("bars") or {}).items():
            out.setdefault(s, []).extend(x)
        tok = p.get("next_page_token")
        time.sleep(0.2)
        if not tok:
            return out


def _day(b):
    return dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(ET).date().isoformat()


def web(url):
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=SEC_UA), timeout=120) as r:
                b = r.read()
            time.sleep(0.2)
            return (gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b).decode("utf-8", "replace")
        except OSError as e:
            log("retry", url, e)
            time.sleep(5 * (k + 1))
    raise RuntimeError(url)


def fetch_funds(cik=IWV[0], series=IWV[1], since="2022-12-01"):
    """[{date, filed, rows: [[ticker, name, lei, shares, usd, pct, country], ...]}] of the fund's filed quarter reports."""
    feed = web(f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={series}&type=NPORT-P&dateb=&owner=include&count=40&output=atom")
    out = []
    for filed, href in zip(re.findall(r"<filing-date>(.*?)</filing-date>", feed), re.findall(r"<filing-href>(.*?)</filing-href>", feed)):
        if filed < since:
            continue
        x = web(href.rsplit("/", 1)[0] + "/primary_doc.xml")
        rows = []
        for h in re.findall(r"<invstOrSec>.*?</invstOrSec>", x, re.S):
            g = lambda tag: (re.search(rf"<{tag}>(.*?)</{tag}>", h) or [None, ""])[1]       # noqa: E731
            t = re.search(r'<ticker value="(.*?)"', h)
            if g("assetCat") == "EC" and g("units") == "NS" and float(g("balance") or 0) > 0:
                rows.append([t[1] if t else "", g("name"), g("lei"), float(g("balance")), float(g("valUSD")), float(g("pctVal")), g("invCountry")])
        out.append({"date": re.search(r"<repPdDate>(.*?)</repPdDate>", x)[1], "filed": filed, "rows": rows})
        log("fund", out[-1]["date"], "filed", filed, len(rows), "stocks,", sum(bool(r[0]) for r in rows), "with ticker")
    return sorted(out, key=lambda r: r["date"])


def fetch_assets(api):
    out = {}
    for st in ("inactive", "active"):
        for a in api._req("GET", f"{api.t}/v2/assets", {"status": st, "asset_class": "us_equity"}):
            if a.get("exchange") != "OTC":
                out[a["symbol"]] = [a.get("name") or "", st, a["exchange"]]
    return out


def census(api, extra, end):
    """{ticker: {month: average dollars a day}} of everything that traded at least MIN_MONTH_USD a day in some month."""
    every = ["".join(x) for n in (1, 2, 3, 4) for x in itertools.product(string.ascii_uppercase, repeat=n)]
    every += sorted(s for s in extra if re.fullmatch(r"[A-Z]{5}", s))
    out, seen = {}, 0
    for i in range(0, len(every), 1000):
        for s, x in bars(api, every[i:i + 1000], "1Month", START, end, "raw", "-").items():
            seen += 1
            m = {_day(b)[:7]: round(b["v"] * (b.get("vw") or b["c"]) / 21) for b in x}
            if max(m.values()) >= MIN_MONTH_USD:
                out[s] = m
        if i % 50000 == 0:
            log("census", i, "of", len(every), "asked;", seen, "traded,", len(out), "large")
    log("census:", seen, "tickers traded,", len(out), "large enough")
    return out


def fetch_listings(api, tickers, sessions_, end):
    """[{id, ticker, first, last}]: `first`/`last` = the days this company traded under this ticker."""
    at, raw = {d: i for i, d in enumerate(sessions_)}, {}
    for i in range(0, len(tickers), 100):
        for s, x in bars(api, tickers[i:i + 100], "1Day", START, end, "raw", "-").items():
            raw[s] = [_day(b) for b in x]
    runs = []
    for s, days in raw.items():
        a = days[0]
        for x, y in zip(days, days[1:]):
            if at[y] - at[x] > GAP_SESSIONS:
                runs.append([s, a, x])
                a = y
        runs.append([s, a, days[-1]])
    log(len(runs), "stretches of", len(raw), "tickers")
    out, todo = [], runs
    while todo:                       # one company per stretch: what Alpaca shows as of its last day may start later
        by, nxt = {}, []
        for r in todo:
            by.setdefault(r[2], []).append(r)
        for last, rs in sorted(by.items()):
            for i in range(0, len(rs), 100):
                part = rs[i:i + 100]
                got = bars(api, [r[0] for r in part], "1Day", START, last, "split", last)
                for s, a, z in part:
                    first = _day(got[s][0]) if got.get(s) else a
                    if first > a:
                        cut = max(d for d in raw[s] if d < first)
                        nxt.append([s, a, cut])
                        a = first
                    out.append({"ticker": s, "first": a, "last": z})
        todo = nxt
    n = {}
    for r in sorted(out, key=lambda r: (r["ticker"], r["last"]), reverse=True):
        k = n[r["ticker"]] = n.get(r["ticker"], 0) + 1
        r["id"] = r["ticker"] if k == 1 else f"{r['ticker']}~{k}"      # the newest user of a ticker keeps the plain name
    log(len(out), "listings;", sum(k > 1 for k in n.values()), "tickers with more than one")
    return out


def fetch_daily(api, root, listings):
    d = os.path.join(root, "daily")
    os.makedirs(d, exist_ok=True)
    by = {}
    for r in listings:
        if not os.path.exists(os.path.join(d, r["id"] + ".csv.gz")):
            by.setdefault(r["last"], []).append(r)
    for last, rs in sorted(by.items()):
        for i in range(0, len(rs), 100):
            part = rs[i:i + 100]
            syms = [r["ticker"] for r in part]
            adj, raw = (bars(api, syms, "1Day", START, last, a, last) for a in ("split", "raw"))
            for r in part:
                rc = {b["t"]: b["c"] for b in raw.get(r["ticker"], [])}
                with gzip.open(os.path.join(d, r["id"] + ".csv.gz"), "wt", newline="") as f:
                    csv.writer(f).writerows([_day(b), b["o"], b["h"], b["l"], b["c"], b["v"], rc[b["t"]]]
                                            for b in adj.get(r["ticker"], []) if b["t"] in rc)
    log("daily files:", len(os.listdir(d)))


def fetch(api, root, end):
    os.makedirs(root, exist_ok=True)
    p = lambda n: os.path.join(root, n)                                                       # noqa: E731
    funds = _json(p("funds.json"), fetch_funds)
    assets = _json(p("assets.json"), lambda: fetch_assets(api))
    cen = _json(p("census.json"), lambda: census(api, set(assets) | {r[0] for f in funds for r in f["rows"]}, end))
    cal = _json(p("sessions.json"), lambda: [_day(b) for b in bars(api, ["SPY"], "1Day", START, end, "raw", "-")["SPY"]])
    lst = _json(p("listings.json"), lambda: fetch_listings(api, sorted(cen), cal, end))
    fetch_daily(api, root, lst)
    return funds, assets, cen, cal, lst


# ---------- the list ----------
def load_daily(root, lid):
    """[(day, o, h, l, c, v, close as traded then)], prices and shares adjusted for splits up to the listing's last day."""
    with gzip.open(os.path.join(root, "daily", lid + ".csv.gz"), "rt") as f:
        return [(r[0], *map(float, r[1:])) for r in csv.reader(f)]


def fund_names(funds, listings):
    """{listing id: [name, LEI]} from the fund reports whose date falls inside the listing's life."""
    at = {}
    for r in listings:
        at.setdefault(r["ticker"], []).append(r)
    out = {}
    for f in funds:
        for t, name, lei, *_ in f["rows"]:
            for r in at.get(t, []):
                if r["first"] <= f["date"] <= r["last"]:
                    out[r["id"]] = [name, lei]
    return out


def describe(funds, assets, listings, end):
    """{listing id: {name, lei, stock: True / False / None = no source says what it was}}"""
    fn, out = fund_names(funds, listings), {}
    for r in listings:
        name, lei = fn.get(r["id"], ["", ""])
        a = assets.get(r["ticker"])
        mine = a and r["id"] == r["ticker"] and ((a[1] == "active") == (r["last"] >= end))   # the ticker's user now
        if mine and a[0]:
            stock = a[2] in EXCHANGES and not NOT_STOCK.search(a[0])
            name = a[0]
        else:
            stock = True if name else None
        out[r["id"]] = {"name": name, "lei": lei, "stock": BY_HAND.get(r["id"], stock)}
    return out


def rankings(root, listings, info, days, keep=500):
    """{day: [[listing id, dollars a day], ...]}: the most traded names after the close of each `days`, best first, by the
    rule of tjlbt/universe.py on the prices and share counts of that time. Listings with stock False are left out."""
    out, want = {d: [] for d in days}, set(days)
    for r in listings:
        if info[r["id"]]["stock"] is False or not re.fullmatch(r"[A-Z]{1,5}", r["ticker"]):
            continue
        b = load_daily(root, r["id"])
        usd, vol = [x[4] * x[5] for x in b], [x[5] * x[4] / x[6] for x in b]
        for i in range(19, len(b)):
            d = b[i][0]
            if d in want and r["first"] <= d and b[i][6] >= C.MIN_PRICE and sum(vol[i - 19:i + 1]) / 20 >= C.MIN_AVG_VOL:
                out[d].append([r["id"], round(sum(usd[i - 19:i + 1]) / 20)])
    for d, x in out.items():
        x.sort(key=lambda y: -y[1])
        seen, one = set(), []
        for lid, u in x:                  # one share class per company
            co = company(info[lid], lid)
            if co not in seen:
                seen.add(co)
                one.append([lid, u])
        out[d] = one[:keep]
    return out


def company(i, lid):
    lei = i["lei"]
    return lei if len(lei) == 20 else re.sub(r"\W+(class|cl|common|ordinary|american|series|capital)\b.*", "", i["name"], flags=re.I).lower() or lid


# ---------- the checks against outside records (runs/tjl-backtest/asof/plan.md) ----------
# Last trading day: the session before the SEC's delisting notice (Form 25) or the merger's closing took effect.
GONE = {"SPLK": "2024-03-15", "DFS": "2025-05-16", "HES": "2025-07-17", "PXD": "2024-05-02", "ANSS": "2025-07-16",
        "JNPR": "2025-07-01", "CTLT": "2024-12-17", "WBA": "2025-08-27", "X": "2025-06-17", "MRO": "2024-11-21",
        "K": "2025-12-10", "SMAR": "2025-01-21"}
MSFT_SHARES = 7.43e9                 # nearly all of them in public hands: the fund's part of a company's tradable shares


def check_saved(rk):
    with open("runs/tjl-universe/candidates.csv") as f:
        saved = [r["symbol"] for r in csv.DictReader(f)][:300]
    mine = [x[0] for x in rk["2026-12-17"][:300]]
    return {"same": len(set(mine) & set(saved)), "only_rebuilt": sorted(set(mine) - set(saved)),
            "only_saved": sorted(set(saved) - set(mine))}


def check_fund(root, funds, listings, rk, cal):
    at, out = {}, []
    for r in listings:
        at.setdefault(r["ticker"], []).append(r)
    for f in funds:
        if not "2023-12-01" <= f["date"] <= "2026-12-08":
            continue
        day = max(d for d in cal if d <= f["date"])
        rows = sorted((r for r in f["rows"] if re.fullmatch(r"[A-Z]{1,5}", r[0])), key=lambda r: -r[4])[:500]
        lost, off, top = [], [], []
        listed = {x[0]: n + 1 for n, x in enumerate(rk[day])}
        for n, (t, name, lei, sh, usd, *_x) in enumerate(rows):
            r = next((r for r in at.get(t, []) if r["first"] <= day <= r["last"]), None)
            b = next((b for b in load_daily(root, r["id"]) if b[0] == day), None) if r else None
            if b is None:
                lost.append([t, name, n + 1])
                continue
            if abs(usd / sh / b[6] - 1) > 0.01:
                off.append([t, name, round(usd / sh, 2), b[6]])
            if n < 100 and listed.get(r["id"], 999) > 300:
                last = [x for x in load_daily(root, r["id"]) if x[0] <= day][-20:]
                top.append([t, listed.get(r["id"]), round(sum(x[5] * x[4] / x[6] for x in last) / 20)])
        out.append({"date": f["date"], "filed": f["filed"], "missing": lost, "price_off": off, "top100_not_listed": top})
    return out


def check_gone(listings, rk):
    out = {}
    for t, last in GONE.items():
        r = next((r for r in listings if r["ticker"] == t and r["last"] <= "2026-01-01"), None)
        on = [d for d, x in rk.items() if r and r["id"] in {y[0] for y in x[:300]}]
        out[t] = {"expected_last": last, "last": r and r["last"], "days_listed": len(on), "last_listed": max(on, default=None)}
    return out


def small(root, funds, rk):
    """Listings whose public shares, by the fund's part of them in its newest filed report, are worth under $1.5 billion on
    a day they are listed, or that the fund did not hold: {id: [days, first, last, smallest value or None, dollars a day]}"""
    out, px, rep = {}, {}, {}
    for f in funds:
        k = next(r[3] for r in f["rows"] if r[0] == "MSFT") / MSFT_SHARES
        rep[f["filed"]] = {r[0]: r[4] / k for r in f["rows"]}
    dates = {f["filed"]: f["date"] for f in funds}
    for d, x in rk.items():
        filed = max((q for q in rep if q < d), default=None)
        for lid, u in x[:300]:
            if lid not in px:
                px[lid] = {b[0]: b[4] for b in load_daily(root, lid)}
            then = max((q for q in px[lid] if q <= dates[filed]), default=None) if filed else None
            v = rep[filed].get(lid.split("~")[0]) if filed and then else None
            v = v and v * px[lid][d] / px[lid][then]
            if v is None or v < 1.5e9:
                o = out.setdefault(lid, [0, d, d, None, u])
                o[0], o[2] = o[0] + 1, d
                o[3] = min(x for x in (o[3], v) if x is not None) if v or o[3] else None
    return out


if __name__ == "__main__":
    import sys
    from tjlbot.broker import Alpaca
    funds, assets, cen, cal, lst = fetch(Alpaca(), sys.argv[1], "2026-12-18")
    end = cal[-1]
    info = describe(funds, assets, lst, end)
    days = [d for d in cal if d >= "2024-01-02"]
    rk = rankings(sys.argv[1], lst, info, days)
    log("saved", json.dumps(check_saved(rk)))
    for r in check_fund(sys.argv[1], funds, lst, rk, cal):
        log("fund", json.dumps(r))
    log("gone", json.dumps(check_gone(lst, rk)))
    for k, v in small(sys.argv[1], funds, rk).items():
        print("LIST", k, info[k]["name"][:50], v)

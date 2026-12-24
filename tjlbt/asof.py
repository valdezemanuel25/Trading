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

Files in ROOT (Actions cache, never git: the bars are Alpaca's): census.json, funds.json, assets.json, listings2.json,
bars/ (5-minute, only what the bot's shared store lacks),
shares.json, daily2/<listing>.csv.gz (epoch-day, o, h, l, c, v split-adjusted, raw close).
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
import urllib.error
import urllib.request

import tjlbot
from tjl import config as C
from tjl.webull import ET
from tjlbot import settings as S
from tjlbot.broker import AlpacaError

from . import data
from .universe import EXCHANGES, NOT_STOCK

TOP = 300
BOT_NAMES = frozenset(C.UNIVERSE)     # today's list, before install() replaces it
START = "2022-11-01"                 # 400 days and more before the first replayed day
MIN_MONTH_USD = 40e6                 # a listing whose best month trades less a day never comes near the top 300
GAP_SESSIONS = 5                     # no bars for longer than this: another listing
SEC_UA = {"User-Agent": "tjl-backtest research script contact@example.com", "Accept-Encoding": "gzip"}
IWV = ("1100663", "S000004341")
# Names in the lists that neither source says anything about, looked up by hand: a company's stock, or a fund.
BY_HAND = {"CYBR": True, "VRNA": True, "OCTO": True, "MRUS": True, "BITF": True, "DWAC": True, "NUKK": True, "TEVA~2": True,
           "PSKY": True, "GOLD~2": True, "SPLG": False, "FNGU~2": False, "FNGA": False, "ARKB": False}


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
        except urllib.error.HTTPError as e:
            if e.code in (403, 404):
                raise RuntimeError(f"{url}: HTTP {e.code}") from e
            log("retry", url, e)
            time.sleep(5 * (k + 1))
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
    """[{id, ticker, first, last}]: `first`/`last` = the days this company traded under this ticker. The newest company's
    history goes back under its older tickers, so its prices are compared with those the ticker really had each day: a
    difference means that another company used the ticker then (B was Barnes before Barrick took it, BNY a bond fund)."""
    at, raw = {d: i for i, d in enumerate(sessions_)}, {}
    for i in range(0, len(tickers), 100):
        for s, x in bars(api, tickers[i:i + 100], "1Day", START, end, "raw", "-").items():
            raw[s] = {_day(b): b["c"] for b in x}
    todo = []
    for s, by in raw.items():
        days = sorted(by)
        a = days[0]
        for x, y in zip(days, days[1:]):
            if at[y] - at[x] > GAP_SESSIONS:
                todo.append([s, a, x])
                a = y
        todo.append([s, a, days[-1]])
    log(len(todo), "stretches of", len(raw), "tickers")
    out = []
    while todo:
        by, nxt = {}, []
        for r in todo:
            by.setdefault(r[2], []).append(r)
        for last, rs in sorted(by.items()):
            for i in range(0, len(rs), 100):
                part = rs[i:i + 100]
                got = bars(api, [r[0] for r in part], "1Day", START, last, "raw", last)
                for s, a, z in part:
                    mine = {_day(b): b["c"] for b in got.get(s, [])}
                    other = [d for d in raw[s] if a <= d <= z and abs(mine.get(d, 0) / raw[s][d] - 1) > 0.001]
                    if other and max(other) < z:
                        nxt.append([s, a, max(other)])
                        a = min(d for d in raw[s] if d > max(other))
                    out.append({"ticker": s, "first": a, "last": z})
        todo = nxt
    n = {}
    for r in sorted(out, key=lambda r: (r["ticker"], r["last"]), reverse=True):
        k = n[r["ticker"]] = n.get(r["ticker"], 0) + 1
        r["id"] = r["ticker"] if k == 1 else f"{r['ticker']}~{k}"      # the newest user of a ticker keeps the plain name
    log(len(out), "listings;", sum(k > 1 for k in n.values()), "tickers with more than one")
    return out


def fetch_daily(api, root, listings):
    d = os.path.join(root, "daily2")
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
    lst = _json(p("listings2.json"), lambda: fetch_listings(api, sorted(cen), cal, end))
    fetch_daily(api, root, lst)
    return funds, assets, cen, cal, lst


# ---------- the list ----------
def load_daily(root, lid):
    """[(day, o, h, l, c, v, close as traded then)], prices and shares adjusted for splits up to the listing's last day."""
    with gzip.open(os.path.join(root, "daily2", lid + ".csv.gz"), "rt") as f:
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


# From the SEC: company number, to compare the last trading day with the delisting notice.
GONE_CIK = {"SPLK": 1353283, "DFS": 1393612, "HES": 4447, "PXD": 1038357, "ANSS": 1013462, "JNPR": 1043604, "CTLT": 1596783,
            "WBA": 1618921, "X": 1163302, "MRO": 101778, "K": 55067, "SMAR": 1366561}


def fetch_notices():
    """{ticker: dates of the exchange's delisting notices (Form 25-NSE)}"""
    out = {}
    for t, cik in GONE_CIK.items():
        r = json.loads(web(f"https://data.sec.gov/submissions/CIK{cik:010d}.json"))
        x = r["filings"]["recent"]
        out[t] = [r["name"], sorted(d for f, d in zip(x["form"], x["filingDate"]) if f == "25-NSE")]
    return out


def twins(root, rk):
    """Pairs of listings that are on the list together with the same closing price and volume: one company twice."""
    out, px = {}, {}
    for d, x in rk.items():
        seen = {}
        for lid, _ in x[:TOP]:
            if lid not in px:
                px[lid] = {b[0]: (b[6], b[5]) for b in load_daily(root, lid)}
            k = px[lid][d]
            if k in seen:
                o = out.setdefault(f"{seen[k]} = {lid}", [d, d])
                o[1] = d
            seen[k] = lid
    return out


# ---------- size ----------
# Small companies with heavy trading, the only ones near the $1 billion floor: their share counts as filed with the SEC, if
# not older than STALE days. Not SBET, OCTO and ORBS: just before they were listed, announced share sales had made them
# many times larger than their last filed count.
STALE = 200
SMALL = "HOLO MLGO SERV DRUG CRNC CGC QUBT LAES INHD CLSK NVAX RDW POET NNE AMC SMR BBAI NVTS QBTS RGTI RIOT CRML LAC DJT FLY " \
        "UUUU ONDS".split()
SMALL_CIK = {"SAVE": 1498710, "NUKK": 1787518, "DWAC": 1849635}


def fetch_shares():
    """{ticker: [name, [[count date, filed, shares], ...]]}"""
    cik = {r["ticker"]: r["cik_str"] for r in json.loads(web("https://www.sec.gov/files/company_tickers.json")).values()}
    out = {}
    for t in SMALL + list(SMALL_CIK):
        c = SMALL_CIK.get(t) or cik.get(t)
        got = []
        name = None
        for tax, tag in (("dei", "EntityCommonStockSharesOutstanding"), ("us-gaap", "CommonStockSharesOutstanding"),
                         ("ifrs-full", "NumberOfSharesOutstanding")):
            if c is None or got:
                break
            try:
                r = json.loads(web(f"https://data.sec.gov/api/xbrl/companyconcept/CIK{c:010d}/{tax}/{tag}.json"))
            except RuntimeError:
                continue
            name, got = r["entityName"], [[v["end"], v["filed"], v["val"]] for u in r["units"].values() for v in u]
        out[t] = [name, sorted(got, key=lambda v: v[1])]
        log("shares", t, name, len(got), got[-1:] )
    return out


def size_on(root, rk, shares, snapshot):
    """{day: {listing: company size in $}} for the listed names, day = the evening before. In this order: the SEC's newest
    share count filed by then; the share count of today's snapshot (tjlbot/caps.json) at the price of then; else a value that
    only says "over $1 billion" (or over $100 billion, asof_groups.OVER_100B)."""
    from . import asof_groups
    out, px, now, caps = {}, {}, {}, snapshot["caps"]
    for d, x in rk.items():
        o = out[d] = {}
        for lid, _ in x[:TOP]:
            t = lid.split("~")[0]
            if lid not in px:
                px[lid] = {b[0]: (b[4], b[6]) for b in load_daily(root, lid)}
                if lid in caps:
                    ref = snapshot["as_of"] if lid in C.CORE else snapshot["added_as_of"]
                    now[lid] = caps[lid] / px[lid][max(q for q in px[lid] if q <= ref)][0]
            f = next((v for v in reversed(shares.get(t, [0, []])[1]) if v[1] <= d), None) if t in SMALL or t in SMALL_CIK else None
            if f and (dt.date.fromisoformat(d) - dt.date.fromisoformat(f[1])).days <= STALE:
                adj, raw = px[lid][min((q for q in px[lid] if q >= f[0]), default=d)]     # count in shares of then
                o[lid] = f[2] * raw / adj * px[lid][d][0]
            elif lid in now:
                o[lid] = now[lid] * px[lid][d][0]
            else:
                o[lid] = 2e11 if lid in asof_groups.OVER_100B else 2e9
    return out


# ---------- the replay's inputs ----------
def short_name(name):
    """The name a headline would use: "Affirm Holdings, Inc. Class A Common Stock" -> "Affirm"."""
    n = re.split(r",| - |\(|\b(?:Inc|Incorporated|Corp|Corporation|Company|Co|Ltd|Limited|plc|PLC|N\.V|S\.A|SE|AG|Holdings?|HOLDINGS|INC|CORP|"
                 r"Class|Common|American Depositary|Ordinary|Group|International|Technologies|Therapeutics|Pharmaceuticals?)\b", name)[0]
    n = n.strip(" .&")
    return n.title() if n.isupper() and len(n) > 5 else n


def install(listed, info):
    """Give the strategy code the names and sector groups of the rebuilt lists instead of today's."""
    from . import asof_groups
    group = {**{t: g for g, ts in asof_groups.GROUPS.items() for t in ts}, **C.TICKER_GROUP}
    C.GROUPS = {}
    for t in sorted(listed):
        C.GROUPS.setdefault(group[t], []).append(t)
        if t not in C.COMPANY_NAMES and len(short_name(info[t]["name"])) > 2:
            C.COMPANY_NAMES[t] = [short_name(info[t]["name"])]
    C.TICKER_GROUP = {t: g for g, ts in C.GROUPS.items() for t in ts}
    C.UNIVERSE = sorted(C.TICKER_GROUP)


def months_needed(rk):
    """{listing: months of 5-minute bars}: those it was listed in, the one before (volume history), the one after (holds)."""
    out = {}
    for d, x in rk.items():
        m = dt.date.fromisoformat(d[:7] + "-15")
        for lid, _ in x[:TOP]:
            out.setdefault(lid, set()).update(f"{m + dt.timedelta(days=k):%Y-%m}" for k in (-31, 0, 31))
    return out


def _own(lid):
    """Bars from the shared store of the bot's names, or fetched for the rebuilt lists only?"""
    return lid not in BOT_NAMES


def fetch_5min(api, root, listings, rk, end):
    d = os.path.join(root, "bars")
    done_p = os.path.join(root, "5min.done")
    done = set(open(done_p).read().split()) if os.path.exists(done_p) else set()
    by, jobs = {r["id"]: r for r in listings}, {}
    for lid, months in months_needed(rk).items():
        for m in months:
            r = by[lid]
            if _own(lid) and f"{lid}/{m}" not in done and "2024-01" <= m <= end[:7] and m <= r["last"][:7]:
                jobs.setdefault((m, r["last"]), []).append(lid)
    log("5-minute bars:", sum(map(len, jobs.values())), "stock-months to fetch")
    for n, ((m, last), ids) in enumerate(sorted(jobs.items())):
        z = (dt.date.fromisoformat(m + "-01") + dt.timedelta(days=32)).replace(day=1) - dt.timedelta(days=1)
        for i in range(0, len(ids), 25):
            part = ids[i:i + 25]
            got = bars(api, [x.split("~")[0] for x in part], "5Min", f"{m}-01", min(str(z), last, end), "split", last)
            for lid in part:
                if got.get(lid.split("~")[0]):
                    data.save(d, "5Min", lid, m, got[lid.split("~")[0]])
        with open(done_p, "a") as f:
            f.write("".join(f"{lid}/{m}\n" for lid in ids))
        if n % 100 == 0:
            log("5-minute bars", m)


def load(root, bot_bars, listed, need):
    """(daily, intraday) for the replay: the bot's names from the shared store, as in the baseline, the rest from `root`."""
    daily = {s: b for s in S.ETFS if (b := data.load(bot_bars, "1Day", s))}
    intra = {}
    for lid in sorted(listed):
        if _own(lid):
            src = os.path.join(root, "bars")
            daily[lid] = [{"t": dt.datetime.fromisoformat(r[0]).replace(tzinfo=ET), "date": dt.date.fromisoformat(r[0]), "open": r[1],
                           "high": r[2], "low": r[3], "close": r[4], "volume": r[5], "session": ""} for r in load_daily(root, lid)]
        else:
            src, daily[lid] = bot_bars, data.load(bot_bars, "1Day", lid)
        b = [x for m in sorted(need[lid]) for x in data.load_file(data._path(src, "5Min", lid, m), "5Min")]
        if b:
            intra[lid] = b
    return daily, intra


def spans(rk):
    """[[listing, first day, last day, days on the list, best rank]] for the committed list file."""
    out = {}
    for d in sorted(rk):
        for n, (lid, _) in enumerate(rk[d][:TOP]):
            o = out.setdefault(lid, [d, d, 0, 999])
            o[1], o[2], o[3] = d, o[2] + 1, min(o[3], n + 1)
    return [[k, *v] for k, v in sorted(out.items())]


def build(root, cal=None):
    """Everything the replay needs, from the files in `root`: (rankings, sizes, info, listings)."""
    def read(n):
        with open(os.path.join(root, n)) as f:
            return json.load(f)
    lst, cal = read("listings2.json"), cal or read("sessions.json")
    info = describe(read("funds.json"), read("assets.json"), lst, cal[-1])
    rk = rankings(root, lst, info, [d for d in cal if d >= "2023-12-01"])
    with open(os.path.join(os.path.dirname(os.path.abspath(tjlbot.__file__)), "caps.json")) as f:
        size = size_on(root, rk, read("shares.json"), json.load(f))
    return rk, size, info, lst


# ---------- what the comparison says ----------
def _same(trades):
    return {(t["date"], t["entry_time"], round(float(t["entry"]), 2)): t for t in trades}


def compare(base, new, root, bot_bars, rk, days):
    """The baseline's profit split by cause. A trade is the same in both runs when day, minute and price are the same."""
    from .plans import gain
    tag = {}
    then, px = sorted(rk), {}
    for t in base:       # was this company on the rebuilt list that morning, under any ticker?
        eve = max(d for d in then if d < t["date"])
        ids = {x[0] for x in rk[eve][:TOP]}
        ok = t["ticker"] in ids
        if not ok:
            if t["ticker"] not in px:
                px[t["ticker"]] = {b["date"].isoformat(): b for b in data.load(bot_bars, "1Day", t["ticker"])}
            b = px[t["ticker"]].get(eve)
            ok = b and any(q and q[4] == b["close"] and q[5] == b["volume"] for q in (_at(root, lid, eve) for lid in ids))
        tag[t["id"]] = "listed" if ok else "hand-picked 75" if t["ticker"] in C.CORE else "added 236"
    b, n = _same(base), _same(new)
    both = [k for k in b if k in n]
    rows = [("In both runs", [b[k] for k in both], [n[k] for k in both]),
            ("Only with today's list: hand-picked stocks the rule did not list that day", [t for k, t in b.items() if k not in n and tag[t["id"]] == "hand-picked 75"], []),
            ("Only with today's list: added stocks the rule did not list that day", [t for k, t in b.items() if k not in n and tag[t["id"]] == "added 236"], []),
            ("Only with today's list: listed too, but another stock took the place", [t for k, t in b.items() if k not in n and tag[t["id"]] == "listed"], []),
            ("Only with the list as known then: stocks today's list does not have", [], [t for k, t in n.items() if k not in b and t["ticker"] not in BOT_NAMES]),
            ("Only with the list as known then: stocks today's list has too", [], [t for k, t in n.items() if k not in b and t["ticker"] in BOT_NAMES])]
    total, low, high = gain(base, [{**t, "r": float(t["r"])} for t in new], days)
    out = ["# Today's stock list against the list as it was known each morning", "",
           f"Today's list: {len(base)} trades, ${sum(t['pnl'] for t in base):+,.0f}. List as known then: {len(new)} trades, "
           f"${sum(t['pnl'] for t in new):+,.0f}. Hindsight, today's list minus the other: "
           f"${sum(t['pnl'] for t in base) - sum(t['pnl'] for t in new):+,.0f}, {-total:+.1f}R (95% range {-high:+.1f} to {-low:+.1f}R).", "",
           "| Trades | Today's list | $ | As known then | $ |", "|---|---|---|---|---|"]
    for name, x, y in rows:
        out.append(f"| {name} | {len(x)} | {sum(t['pnl'] for t in x):+,.0f} | {len(y)} | {sum(t['pnl'] for t in y):+,.0f} |")
    for y in ("2024", "2025", "2026"):
        x, z = [t for t in base if t["date"][:4] == y], [t for t in new if str(t["date"])[:4] == y]
        out.append(f"| {y}, all | {len(x)} | {sum(t['pnl'] for t in x):+,.0f} | {len(z)} | {sum(t['pnl'] for t in z):+,.0f} |")
    for title, ts in (("Stocks behind the first run's extra trades", [t for k, t in b.items() if k not in n]),
                      ("Stocks behind the second run's extra trades", [t for k, t in n.items() if k not in b])):
        by = {}
        for t in ts:
            o = by.setdefault(t["ticker"], [0, 0.0])
            o[0], o[1] = o[0] + 1, o[1] + t["pnl"]
        z = sorted(by.items(), key=lambda q: q[1][1])
        out += ["", f"**{title}.** Most profit: " + ", ".join(f"{k} ${v[1]:+,.0f} ({v[0]})" for k, v in z[::-1][:10])
                + ". Most loss: " + ", ".join(f"{k} ${v[1]:+,.0f} ({v[0]})" for k, v in z[:10]) + "."]
    return "\n".join(out) + "\n"


_DAILY = {}


def _at(root, lid, day):
    if lid not in _DAILY:
        _DAILY[lid] = {r[0]: r for r in load_daily(root, lid)}
    return _DAILY[lid].get(day)


def cmd_fetch(root, out):
    """Download, rebuild the lists, check them against the outside records; stops with an error if a check fails."""
    from tjlbot.broker import Alpaca
    api = Alpaca()
    end = "2026-12-18"
    funds, assets, cen, cal, lst = fetch(api, root, end)
    _json(os.path.join(root, "shares.json"), fetch_shares)
    rk, size, info, lst = build(root, cal)
    listed = {lid for x in rk.values() for lid, _ in x[:TOP]}
    res = {"tickers_that_traded_much": len(cen), "listed_once_or_more": len(listed),
           "unknown": sorted(x for x in listed if info[x]["stock"] is None), "saved_list": check_saved(rk),
           "fund": check_fund(root, funds, lst, rk, cal), "gone": check_gone(lst, rk), "notices": fetch_notices(),
           "twins": twins(root, rk)}
    under = {}
    for d, x in size.items():
        for lid, v in x.items():
            if v < C.MIN_MCAP:
                o = under.setdefault(lid, [d, d, 0])
                o[1], o[2] = d, o[2] + 1
    res["under_1b"] = under
    from . import asof_groups
    known = {t for v in asof_groups.GROUPS.values() for t in v} | set(C.TICKER_GROUP)
    res["no_group"] = sorted(listed - known)
    bad = []
    if res["saved_list"]["same"] < 295:
        bad.append("the bot's own list")
    for f in res["fund"]:
        if len(f["missing"]) > 5 or len(f["price_off"]) > 5:
            bad.append("fund " + f["date"])
        if any(v >= C.MIN_AVG_VOL and r is None and t != "GOOG" for t, r, v in f["top100_not_listed"]):
            bad.append("fund top 100 " + f["date"])
    for t, g in res["gone"].items():
        n = [d for d in res["notices"][t][1] if g["last"] and d >= g["last"]]
        g["notice"] = n[0] if n else None
        if g["last"] != g["expected_last"] or g["last_listed"] and g["last_listed"] > g["last"] \
                or not n or sum(g["last"] < d <= n[0] for d in cal) > 2:
            bad.append("gone " + t)
    bad += [k for k in ("unknown", "twins", "no_group") if res[k]]
    res["failed"] = bad
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "checks.json"), "w") as f:
        json.dump(res, f, indent=1)
    with open(os.path.join(out, "list.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["listing", "first_day", "last_day", "days", "best_rank", "name"])
        w.writerows([*r, info[r[0]]["name"]] for r in spans(rk))
    log("CHECKS", json.dumps(res))
    if bad:
        raise SystemExit(f"Checks failed: {bad}. No replay.")
    fetch_5min(api, root, lst, rk, "2026-12-18")


if __name__ == "__main__":
    import sys
    cmd_fetch(sys.argv[1], sys.argv[2])

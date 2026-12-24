"""Temporary: what the free sources hold for a stock list as of each past day. Removed after use."""
import collections, datetime as dt, json, re, sys, urllib.request, gzip
from tjlbot.broker import Alpaca
api = Alpaca()
UA = {"User-Agent": "tjl-backtest research script contact@example.com", "Accept-Encoding": "gzip"}
def web(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=90) as r:
        b = r.read()
    return gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
def P(*a): print("PROBE", *a, flush=True)
A = {st: api._req("GET", f"{api.t}/v2/assets", {"status": st, "asset_class": "us_equity"}) for st in ("active", "inactive")}
for st, x in A.items():
    P(st, len(x), collections.Counter(a["exchange"] for a in x).most_common(9))
both = collections.defaultdict(list)
for st, x in A.items():
    for a in x: both[a["symbol"]].append((st, a["exchange"], a["name"][:50]))
P("symbols", len(both), "with several assets", sum(len(v) > 1 for v in both.values()))
names = "SPLK DFS HES ANSS PXD SGEN ATVI SIVB SIVBQ FRC FRCB SBNY CTLT WBA X JNPR K VMW TWTR FB META SQ XYZ SPCX TEVA GPS GAP PARA PSKY FISV FI MMC CDAY MRO SWN SAVE FSR FFIE NKLA RIVN BBBY SMAR HA ALTR NVEI WRK CHK EXE SKX".split()
def get(sym, a, b, **kw):
    out, tok = [], None
    while True:
        p = api._req("GET", f"{api.d}/v2/stocks/bars", {"symbols": sym, "timeframe": "1Day", "start": a, "end": b, "feed": "sip", "limit": 10000, "page_token": tok, **kw})
        out += (p.get("bars") or {}).get(sym, []); tok = p.get("next_page_token")
        if not tok: return out
f = lambda b: f"{len(b)} {b[0]['t'][:10]}..{b[-1]['t'][:10]} last {b[-1]['c']}" if b else "none"
for s in names:
    P(s, both.get(s), "| entity:", f(get(s, "2022-11-01", "2026-12-18", adjustment="split")), "| as traded:", f(get(s, "2022-11-01", "2026-12-18", adjustment="raw", asof="-")))
mf = json.loads(web("https://www.sec.gov/files/company_tickers_mf.json"))
fund = {r[3]: r for r in mf["data"] if r[3] in ("IWV", "IWB", "VTI", "ITOT", "SPTM", "SCHB")}
P(mf["fields"], fund)
for t in ("ITOT", "IWV", "VTI"):
    if t not in fund: continue
    x = web(f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={fund[t][1]}&type=NPORT-P&dateb=&owner=include&count=40&output=atom").decode()
    P(t, re.findall(r"<filing-date>(.*?)</filing-date>", x)[:20], re.findall(r"<filing-href>(.*?)</filing-href>", x)[:2])
    h = re.findall(r"<filing-href>(.*?)</filing-href>", x)
    if h:
        x = web(h[0].rsplit("/", 1)[0] + "/primary_doc.xml").decode()
        P(re.findall(r"<repPdDate>.*?</repPdDate>", x), "holdings", x.count("<invstOrSec>"), x[x.index("<invstOrSec>"):][:1500].replace("\n", " "))
cf = json.loads(web("https://data.sec.gov/api/xbrl/companyconcept/CIK0001326801/us-gaap/WeightedAverageNumberOfSharesOutstandingBasic.json"))
P("META shares", [(v["end"], v["val"], v["filed"]) for v in list(cf["units"].values())[0][-3:]])
for c, n in (("0001353283", "SPLK"), ("0001326801", "META"), ("0000004447", "HES")):
    try:
        d = json.loads(web(f"https://data.sec.gov/api/xbrl/companyconcept/CIK{c}/dei/EntityCommonStockSharesOutstanding.json"))
        P(n, "dei", [(v["end"], v["val"], v["filed"]) for v in list(d["units"].values())[0][-3:]])
    except Exception as e: P(n, "dei", e)
    d = json.loads(web(f"https://data.sec.gov/submissions/CIK{c}.json")); r = d["filings"]["recent"]
    P(n, d["name"], d["tickers"], d["sic"], d["sicDescription"], [(a, b) for a, b in zip(r["form"], r["filingDate"]) if a.startswith("25") or a.startswith("15-")][:4])

"""Earnings-drift study (post-earnings-announcement drift, PEAD) on daily bars and free SEC data.

Research only; nothing here touches the bot. The idea: stocks that beat earnings by a lot, or jump hard on the
report, keep drifting up for days to weeks afterwards (Ball & Brown 1968, Bernard & Thomas 1989, and many since). Four
earlier studies (replay, exits, entries, swing/momentum) found no edge in price-only rules; this one adds real news.

Free data only:
  - Earnings dates: SEC EDGAR 8-K filings with item 2.02 ("Results of Operations and Financial Condition"), which
    is how US companies file their earnings press release, with the SEC's acceptance time. Bulk file
    submissions.zip (every company that ever filed, delisted ones included).
  - Surprise: analysts' estimates are not free historically, so the surprise is the classic "SUE" of the academic
    literature instead: this quarter's diluted EPS minus the same quarter a year earlier, divided by how much that
    difference usually moves (standard deviation over the previous 8 quarters, at least 4; floor 1 cent). EPS from the SEC's XBRL
    data (bulk companyfacts.zip), the first value the company reported for each quarter; Q4 = full year minus Q1-Q3.
    Also the market's own verdict on the report day: the gap, the day's return beyond SPY's, the volume.
  - Prices: the swing study's daily Alpaca bars since 2016 (all US stocks incl. delisted; tjlbt/swing.py).

Point in time. The reaction day R of a filing: accepted before 16:00 on a trading day -> that day; at or after 16:00,
or on a non-trading day -> the next trading day. (EDGAR's acceptance time is Eastern time labelled "Z"; read either
way, a premarket or after-close release lands on the same R.) Every signal uses R's close or earlier; every trade
enters at the next open (R+1), or 3 days later for the "wait" variants, through swing.trades (costs 0.15% a round
trip, yardstick = average stock of the same list and volatility fifth). The EPS of the quarter is taken as known on
R: the 10-Q comes weeks later, but the press release filed on R carries the same number.

Linking EDGAR companies to Alpaca symbols: by the company's tickers on EDGAR, else by the company name (incl. former
names) against Alpaca's asset name, unique matches only. A link is kept only if volume really spikes on its report
days (median volume >= 1.5x the 50-day average), which drops wrong links. That check looks at the whole history of
the link but says nothing about returns.

EDGAR files, in their own directory (Actions cache, never git):
  submissions.zip, companyfacts.zip   SEC bulk files (deleted once read)
  events.json                         {cik: {"name", "tickers", "former", "f": [[acceptance, filing_date], ...]}}
  eps.json                            {cik: [[period_end, eps, filed], ...]}
Needs numpy and pandas, like the swing study.
"""
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.request
import zipfile

import numpy as np
import pandas as pd

from . import swing

SEC_UA = os.environ.get("SEC_UA", "tjl-backtest research script contact@example.com")
SUBMISSIONS_URL = "https://www.sec.gov/Archives/edgar/daily-index/bulkdata/submissions.zip"
FACTS_URL = "https://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip"
SINCE = "2015-06-01"                       # filings older than this are not kept
DEDUPE_DAYS = 15                           # a second 2.02 within this many sessions of the first is the same report
MIN_LINK_VOL = 1.5                         # median volume on report days, x the 50-day average
MIN_LINK_EVENTS = 4
HOLDS = (5, 10, 20, 40, 60)
LISTS = (500, 1000)
for _h in HOLDS:
    swing.EXITS.setdefault(f"t{_h}", {"hold": _h})


def log(*a):
    print(*a, file=sys.stderr, flush=True)


# ---------- SEC download ----------
def _download(url, path, tries=5):
    if os.path.exists(path) and os.path.getsize(path) > 1000:
        return path
    tmp = path + ".part"
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": SEC_UA, "Accept-Encoding": "identity"})
            with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as f:
                while True:
                    b = r.read(1 << 22)
                    if not b:
                        break
                    f.write(b)
            os.replace(tmp, path)
            log(f"downloaded {url}: {os.path.getsize(path) / 1e6:.0f} MB")
            return path
        except Exception as e:                                    # noqa: BLE001 - retried, then raised
            log(f"download {url} failed ({type(e).__name__}: {e}), try {k + 1}/{tries}")
            time.sleep(10 * (k + 1))
    raise RuntimeError(f"could not download {url}")


def _cols(block):
    """EDGAR filing arrays -> rows (form, items, acceptance, filing date)."""
    n = len(block.get("form", []))
    get = lambda k: block.get(k) or [""] * n                     # noqa: E731
    return zip(get("form"), get("items"), get("acceptanceDateTime"), get("filingDate"))


def _keep_rows(rows, out):
    for form, items, acc, fdate in rows:
        if form == "8-K" and fdate >= SINCE and "2.02" in [x.strip() for x in (items or "").split(",")]:
            out.append([acc, fdate])


def parse_submissions(zpath):
    """Companies that file 10-Qs/10-Ks, with their 8-K item 2.02 filings since SINCE."""
    ev = {}
    with zipfile.ZipFile(zpath) as z:
        names = z.namelist()
        mains = [n for n in names if re.fullmatch(r"CIK\d{10}\.json", n)]
        pages = [n for n in names if re.fullmatch(r"CIK\d{10}-submissions-\d+\.json", n)]
        log(f"submissions.zip: {len(mains)} companies, {len(pages)} older pages")
        for i, n in enumerate(mains):
            raw = z.read(n)
            if b'"10-Q"' not in raw and b'"10-K"' not in raw:
                continue
            j = json.loads(raw)
            rec = j.get("filings", {}).get("recent", {})
            f = []
            _keep_rows(_cols(rec), f)
            older = [x.get("filingTo", "") for x in j.get("filings", {}).get("files", [])]
            if not f and not any(t >= SINCE for t in older):
                continue
            ev[n[3:13]] = {"name": j.get("name") or "", "tickers": j.get("tickers") or [],
                           "former": [x.get("name", "") for x in j.get("formerNames") or []], "f": f}
            if i % 100000 == 0:
                log(f"  {i}/{len(mains)} read, {len(ev)} kept")
        for n in pages:
            cik = n[3:13]
            if cik in ev:
                _keep_rows(_cols(json.loads(z.read(n))), ev[cik]["f"])
    for v in ev.values():
        v["f"] = sorted({tuple(x) for x in v["f"]})
    return {k: v for k, v in ev.items() if v["f"]}


def _days(a, b):
    return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days


def quarterly_eps(facts):
    """[(period_end, eps, filed)] per fiscal quarter from one companyfacts JSON: diluted EPS (basic if no diluted),
    the first value reported for each period; Q4 = full year minus the year's three quarters."""
    g = facts.get("facts", {}).get("us-gaap", {})
    for tag in ("EarningsPerShareDiluted", "EarningsPerShareBasicAndDiluted", "EarningsPerShareBasic"):
        units = g.get(tag, {}).get("units", {})
        vals = units.get("USD/shares") or next(iter(units.values()), None)
        if vals:
            break
    else:
        return []
    first = {}
    for v in vals:
        s, e, f = v.get("start"), v.get("end"), v.get("filed", "")
        if not s or not e or v.get("val") is None:
            continue
        k = (s, e)
        if k not in first or f < first[k][1]:
            first[k] = (float(v["val"]), f)
    q = {}
    for (s, e), (val, f) in first.items():
        if 75 <= _days(s, e) <= 105:
            if e not in q or f < q[e][1]:
                q[e] = (val, f)
    for (s, e), (val, f) in first.items():
        if 350 <= _days(s, e) <= 380 and e not in q:
            inside = [(qe, qv) for qe, qv in q.items() if _days(s, qe) > 60 and _days(qe, e) > 60]
            if len(inside) == 3:
                q[e] = (val - sum(qv[0] for _, qv in inside), f)
    return sorted((e, round(v, 4), f) for e, (v, f) in q.items())


def parse_facts(zpath, ciks):
    out = {}
    with zipfile.ZipFile(zpath) as z:
        names = set(z.namelist())
        for i, cik in enumerate(sorted(ciks)):
            n = f"CIK{cik}.json"
            if n not in names:
                continue
            try:
                eps = quarterly_eps(json.loads(z.read(n)))
            except Exception as e:                                # noqa: BLE001 - one bad file is skipped
                log(f"companyfacts {n}: {type(e).__name__}: {e}")
                continue
            if eps:
                out[cik] = eps
            if i % 2000 == 0:
                log(f"  facts {i}/{len(ciks)}, {len(out)} with EPS")
    return out


def fetch_edgar(d):
    """SEC bulk files -> events.json and eps.json in d (skipped when they exist)."""
    os.makedirs(d, exist_ok=True)
    pe, pf = os.path.join(d, "events.json"), os.path.join(d, "eps.json")
    if not os.path.exists(pe):
        z = _download(SUBMISSIONS_URL, os.path.join(d, "submissions.zip"))
        ev = parse_submissions(z)
        json.dump(ev, open(pe, "w"))
        os.remove(z)
        log(f"events.json: {len(ev)} companies, {sum(len(v['f']) for v in ev.values())} 2.02 filings")
    if not os.path.exists(pf):
        ev = json.load(open(pe))
        z = _download(FACTS_URL, os.path.join(d, "companyfacts.zip"))
        eps = parse_facts(z, set(ev))
        json.dump(eps, open(pf, "w"))
        os.remove(z)
        log(f"eps.json: {len(eps)} companies")


def fetch_names(api, root):
    """Alpaca asset names (active and inactive), to link delisted symbols to EDGAR companies by name."""
    p = os.path.join(root, "asset_names.json")
    if os.path.exists(p):
        return
    names = {}
    for status in ("active", "inactive"):
        for a in api._req("GET", f"{api.t}/v2/assets", {"status": status, "asset_class": "us_equity"}) or []:
            if a.get("symbol") and a.get("name"):
                names.setdefault(a["symbol"], a["name"])
    json.dump(names, open(p, "w"))
    log(f"asset names: {len(names)}")


# ---------- linking ----------
_DROP = re.compile(r"\b(COMMON STOCK|COMMON SHARES|ORDINARY SHARES|CLASS [A-C]|SERIES [A-C]|NEW|THE|INC|INCORPORATED|"
                   r"CORP|CORPORATION|CO|COMPANY|LTD|LIMITED|PLC|LP|L P|LLC|NV|N V|SA|AG|SE|HOLDINGS?|GROUP|"
                   r"SHARES|STOCK|CAPITAL STOCK|PAR VALUE|ADR|ADS)\b")


def norm_name(s):
    s = (s or "").upper().replace("&", " AND ")
    s = re.sub(r"/[A-Z]{2,3}/?", " ", s)                       # EDGAR state tags like /DE/
    s = re.sub(r"\$?\d+(\.\d+)?", " ", s)
    s = re.sub(r"[^A-Z ]", " ", s)
    s = _DROP.sub(" ", s)
    return " ".join(s.split())


def candidates(events, syms, names):
    """{symbol: [cik, ...]} by EDGAR ticker, else by unique normalised name."""
    by_t, by_n = {}, {}
    for cik, v in events.items():
        for t in v["tickers"]:
            by_t.setdefault(t.upper().replace("-", "."), []).append(cik)
        for nm in [v["name"]] + v["former"]:
            k = norm_name(nm)
            if len(k) >= 4:
                by_n.setdefault(k, set()).add(cik)
    out = {}
    for s in syms:
        if s in by_t:
            out[s] = list(dict.fromkeys(by_t[s]))
            continue
        k = norm_name(names.get(s, ""))
        if len(k) >= 4 and len(by_n.get(k, ())) == 1:
            out[s] = list(by_n[k])
    return out


def reaction_index(ords, acc):
    """Index into ords (trading days as ordinals, ascending) of a filing's reaction day, or None."""
    try:
        day = dt.date.fromisoformat(acc[:10]).toordinal()
        hm = (int(acc[11:13]), int(acc[14:16])) if len(acc) >= 16 else (12, 0)
    except ValueError:
        return None
    i = int(np.searchsorted(ords, day))
    if i < len(ords) and ords[i] == day and hm >= (16, 0):
        i += 1
    return i if i < len(ords) else None


def build_events(I, events, eps, names):
    """One row per report: symbol column, reaction-day row, cik, SUE (nan if unknown). Links checked on volume."""
    D = I.D
    ords = np.array([d.toordinal() for d in D.dates])
    cand = candidates(events, D.syms, names)
    rows, links = [], {}
    for s, ciks in cand.items():
        col = D.col[s]
        best = None
        for cik in ciks:
            idx = []
            for acc, _f in events[cik]["f"]:
                r = reaction_index(ords, acc)
                if r is None or r < 1 or np.isnan(D.c[r, col]) or np.isnan(D.c[r - 1, col]):
                    continue
                if idx and r - idx[-1] < DEDUPE_DAYS:
                    continue
                idx.append(r)
            if len(idx) < MIN_LINK_EVENTS:
                continue
            vr = np.nanmedian(I.volrel[idx, col])
            if np.isfinite(vr) and vr >= MIN_LINK_VOL and (best is None or vr > best[1]):
                best = (cik, vr, idx)
        if best:
            links[s] = (best[0], float(best[1]))
            for r in best[2]:
                rows.append((col, r, best[0]))
    ev = pd.DataFrame(rows, columns=["s", "r", "cik"])
    # the same company under two symbols on the same day (a ticker change): keep the busier one
    ev["dv"] = [D.c[r, s] * D.v[r, s] for s, r in zip(ev.s, ev.r)]
    ev = ev.sort_values("dv", ascending=False).drop_duplicates(["cik", "r"]).sort_values(["r", "s"])
    ev["sue"] = [sue_at(eps.get(c), D.dates[r]) for c, r in zip(ev.cik, ev.r)]
    return ev.reset_index(drop=True), cand, links


def sue_at(q, day):
    """SUE of the latest quarter that ended 10-100 days before day: (EPS - EPS a year earlier) / std of that
    difference over the 8 quarters before (at least 4). nan if unknown."""
    if not q:
        return float("nan")
    ends = [dt.date.fromisoformat(e) for e, _, _ in q]
    k = None
    for i, e in enumerate(ends):
        if 10 <= (day - e).days <= 100:
            k = i
    if k is None:
        return float("nan")

    def yoy(i):
        for j in range(i - 1, -1, -1):
            gap = (ends[i] - ends[j]).days
            if 350 <= gap <= 380:
                return q[i][1] - q[j][1]
            if gap > 380:
                break
        return None

    d0 = yoy(k)
    if d0 is None:
        return float("nan")
    hist = [x for x in (yoy(i) for i in range(max(0, k - 8), k)) if x is not None]
    if len(hist) < 4:
        return float("nan")
    sd = max(float(np.std(hist, ddof=1)), 0.01)                # a cent: steady earners don't blow up
    return float(np.clip(d0 / sd, -20, 20))


# ---------- signals ----------
class Ev:
    """Report-day features as day x symbol arrays (nan where no report)."""

    def __init__(self, I, ev):
        nd, ns = I.nd, I.ns
        self.is_ev = np.zeros((nd, ns), bool)
        self.is_ev[ev.r.to_numpy(), ev.s.to_numpy()] = True
        self.sue = np.full((nd, ns), np.nan)
        self.sue[ev.r.to_numpy(), ev.s.to_numpy()] = ev.sue.to_numpy()
        C = I.C
        prev = np.vstack([np.full((1, ns), np.nan), C[:-1]])
        r1 = C / prev - 1
        spy = r1[:, I.spy][:, None]
        self.ear = np.where(self.is_ev, r1 - spy, np.nan)          # the report day's return beyond SPY's
        rng = I.H - I.L
        with np.errstate(all="ignore"):
            self.closepos = np.where(rng > 0, (C - I.L) / rng, 0.5)
        self.gap = I.gap
        self.volrel = I.volrel
        self.up200 = C > I.sma200


def _shift(m, k):
    if k == 0:
        return m
    out = np.zeros_like(m)
    out[k:] = m[:-k]
    return out


def variants():
    """(family, label, list, exit, builder(I, E) -> (sig, score)). Signals are at the report day's close; 'wait'
    variants signal 2 sessions later (entry R+3's open)."""
    V = []
    T = lambda tr: (lambda I, E: E.up200) if tr else (lambda I, E: True)          # noqa: E731
    for top in LISTS:
        for h in HOLDS:
            x = f"t{h}"
            V.append(("all reports", "every report", top, x, lambda I, E: (E.is_ev, np.nan_to_num(E.ear))))
            for a in (0.02, 0.04, 0.06, 0.10):
                for vf in (False, True):
                    for st in (False, True):
                        for tr in (False, True):
                            lab = (f"day {a:.0%}+ over SPY{' vol 2x' if vf else ''}{' strong close' if st else ''}"
                                   f"{' above 200d' if tr else ''}")
                            V.append(("reaction", lab, top, x, lambda I, E, a=a, vf=vf, st=st, tr=tr: (
                                (E.ear >= a) & ((E.volrel >= 2) if vf else True) & ((E.closepos >= 2 / 3) if st else True)
                                & T(tr)(I, E), np.nan_to_num(E.ear))))
            for g in (0.02, 0.04, 0.08):
                for vf in (False, True):
                    for tr in (False, True):
                        for w in (0, 2):
                            lab = (f"gap {g:.0%}+ held{' vol 2x' if vf else ''}{' above 200d' if tr else ''}"
                                   f"{' wait 2 days' if w else ''}")
                            V.append(("gap", lab, top, x, lambda I, E, g=g, vf=vf, tr=tr, w=w: (
                                _shift(E.is_ev & (E.gap >= g) & (I.C > I.O) & ((E.volrel >= 2) if vf else True)
                                       & T(tr)(I, E), w), _shift(np.nan_to_num(E.gap), w))))
            for sv in (1.0, 2.0, 3.0):
                for up in (False, True):
                    for tr in (False, True):
                        lab = f"SUE {sv:g}+{' and day up vs SPY' if up else ''}{' above 200d' if tr else ''}"
                        V.append(("SUE", lab, top, x, lambda I, E, sv=sv, up=up, tr=tr: (
                            (E.sue >= sv) & ((E.ear > 0) if up else True) & T(tr)(I, E), np.nan_to_num(E.sue))))
            for tr in (False, True):
                for w in (0, 2):
                    lab = f"SUE 2+ and day 4%+ over SPY, vol 2x{' above 200d' if tr else ''}{' wait 2 days' if w else ''}"
                    V.append(("combo", lab, top, x, lambda I, E, tr=tr, w=w: (
                        _shift((E.sue >= 2) & (E.ear >= 0.04) & (E.volrel >= 2) & T(tr)(I, E), w),
                        _shift(np.nan_to_num(E.ear), w))))
            V.append(("losers (check)", "day 4%+ under SPY", top, x, lambda I, E: (E.ear <= -0.04,
                                                                                  -np.nan_to_num(E.ear))))
            V.append(("losers (check)", "SUE -2 or worse", top, x, lambda I, E: (E.sue <= -2, -np.nan_to_num(E.sue))))
            for seed in (1, 2, 3):
                V.append(("random", f"random stocks, as many as reports, seed {seed}", top, x,
                          lambda I, E, seed=seed, top=top: swing._random_like(I, top, E.is_ev, seed)))
    return V


# ---------- run ----------
def run(root, ed, out, k=10, picks=5):
    """root: the swing study's daily bars (and asset_names.json); ed: the EDGAR files from fetch_edgar."""
    D = swing.Data.load(root)
    log(f"data: {len(D.dates)} days {D.dates[0]}..{D.dates[-1]}, {len(D.syms)} symbols")
    events = json.load(open(os.path.join(ed, "events.json")))
    eps = json.load(open(os.path.join(ed, "eps.json")))
    pn = os.path.join(root, "asset_names.json")
    names = json.load(open(pn)) if os.path.exists(pn) else {}
    return study(D, events, eps, names, out, k, picks)


def study(D, events, eps, names, out, k=10, picks=5, only=None):
    I = swing.Ind(D)
    for top in LISTS:
        I.bench(top)
    log("indicators and yardsticks done")
    ev, cand, links = build_events(I, events, eps, names)
    log(f"reports: {len(ev)} on {ev.s.nunique()} symbols; {len(links)} of {len(cand)} candidate links kept")
    E = Ev(I, ev)
    V = variants()
    if only:
        V = [v for v in V if v[0] in only]
    rows = []
    for n, (fam, label, top, x, build) in enumerate(V):
        sig, score = build(I, E)
        sig = np.asarray(np.broadcast_to(sig, (I.nd, I.ns))).copy()
        t = swing.trades(I, sig, np.nan_to_num(np.asarray(score, float), nan=-1e9), top, swing.EXITS[x])
        row = {"family": fam, "variant": label, "top": top, "exit": x}
        for per, m in swing.period_masks(I, t).items():
            for kk, vv in swing.summarize(I, t, m).items():
                row[f"{per}_{kk}"] = vv
        rows.append(row)
        if n % 50 == 0:
            log(f"{n + 1}/{len(V)} {fam} {label} top{top} {x}: IS n={row.get('is_n')} "
                f"exc={row.get('is_exc', 0):+.4f} t={row.get('is_t', 0):+.1f}")
    df = pd.DataFrame(rows)
    md = report(I, E, ev, cand, links, V, df, k, picks)
    os.makedirs(out, exist_ok=True)
    df.to_csv(os.path.join(out, "earnings_variants.csv"), index=False, float_format="%.5f")
    with open(os.path.join(out, "earnings_report.md"), "w") as f:
        f.write(md + "\n")
    return md


_pct, _row = swing._pct, swing._row


def coverage(I, ev):
    """Per year: reports, share of top-1000 stocks with at least 3 reports that year, share with a SUE, median
    volume on the report day."""
    yrs = np.array([I.D.dates[r].year for r in ev.r])
    out = []
    U = I.U[1000]
    year_of = np.array([d.year for d in I.D.dates])
    for y in sorted(set(yrs)):
        m = yrs == y
        rows = np.flatnonzero(year_of == y)
        inlist = np.flatnonzero(U[rows].any(0))
        cnt = ev[m].groupby("s").size()
        cov = float(np.mean([cnt.get(s, 0) >= 3 for s in inlist])) if len(inlist) else 0.0
        vr = np.nanmedian(I.volrel[ev.r.to_numpy()[m], ev.s.to_numpy()[m]])
        out.append((int(y), int(m.sum()), cov, float(ev.sue[m].notna().mean()), float(vr)))
    return out


def report(I, E, ev, cand, links, V, df, k, picks):
    D = I.D
    L = ["# Earnings-drift study: buying after strong earnings reports\n"]
    a = next(d for d in D.dates if d >= swing.STATS_FROM)
    L.append(f"Daily bars {D.dates[0]} to {D.dates[-1]}. Earnings dates from SEC 8-K item 2.02 filings, surprise "
             "(SUE) from the SEC's XBRL EPS, both free (see tjlbt/earnings.py). In sample (IS, used to pick) = "
             f"{a} to {swing.IS_END - dt.timedelta(days=1)}; out of sample (OOS, only looked at) = {swing.IS_END} on. "
             f"Entry at the next open after the report day's close (or 3 days later for 'wait'); costs "
             f"{swing.COST:.2%} a round trip. {len(V)} variants tried, all of them in the CSV.\n")
    L.append("**Excess** = the trade's return minus the average stock of the same list and volatility fifth over the "
             "same days: what the rule adds beyond 'be in the market and take this much risk'. t is on monthly "
             "averages; with hundreds of variants several clear 2 in sample by luck. 'losers (check)' buys the "
             "worst reports: if the drift is real they should trail, so a negative excess there is expected.\n")
    L.append("## 0. Data coverage\n")
    L.append(f"{len(links)} symbols linked to an EDGAR company (of {len(cand)} with a candidate link; the rest failed "
             f"the volume check), {len(ev)} reports. Median volume on the report day: "
             f"{np.nanmedian(I.volrel[ev.r.to_numpy(), ev.s.to_numpy()]):.1f}x normal.\n")
    L.append("| Year | Reports | Top-1000 stocks with 3+ reports that year | Reports with a SUE | Median volume x |")
    L.append("|---|---|---|---|---|")
    for y, n, cov, sh, vr in coverage(I, ev):
        L.append(f"| {y} | {n} | {cov:.0%} | {sh:.0%} | {vr:.1f} |")
    L.append("")
    # 1. families
    L.append("## 1. Each family\n")
    L.append("| Family | Variants | IS excess > 0 | IS t >= 2 | of those, OOS excess > 0 | Median IS excess | "
             "Median OOS excess |")
    L.append("|---|---|---|---|---|---|---|")
    for fam, g in df.groupby("family", sort=False):
        g2 = g[g.is_n >= 100]
        hit = g2[g2.is_t >= 2]
        L.append(f"| {fam} | {len(g)} | {(g2.is_exc > 0).sum()} | {len(hit)} | {(hit.oos_exc > 0).sum()} | "
                 f"{_pct(g2.is_exc.median())} | {_pct(g2.oos_exc.median())} |")
    L.append("")
    # 1b. drift by hold for the plain buckets
    L.append("## 2. The drift itself: average excess by hold, top-1000 list\n")
    L.append("| Group | " + " | ".join(f"IS {h}d" for h in HOLDS) + " | " + " | ".join(f"OOS {h}d" for h in HOLDS) + " |")
    L.append("|---|" + "---|" * (2 * len(HOLDS)))
    for fam, lab in (("all reports", "every report"), ("reaction", "day 4%+ over SPY"),
                     ("reaction", "day 10%+ over SPY"), ("SUE", "SUE 2+"), ("SUE", "SUE 3+"),
                     ("losers (check)", "day 4%+ under SPY"), ("losers (check)", "SUE -2 or worse"),
                     ("random", "random stocks, as many as reports, seed 1")):
        g = df[(df.family == fam) & (df.variant == lab) & (df.top == 1000)].set_index("exit")
        cells = [(_pct(g.loc[f"t{h}", p + "_exc"]) + f" (t {g.loc[f't{h}', p + '_t']:+.1f})")
                 if f"t{h}" in g.index and g.loc[f"t{h}", p + "_n"] > 0 else "" for p in ("is", "oos") for h in HOLDS]
        L.append(f"| {fam}: {lab} | " + " | ".join(cells) + " |")
    L.append("")
    # 3. picks
    real = df[~df.family.isin(["random", "losers (check)"])]
    elig = real[(real.is_n >= 300) & (real.is_months >= 36)]
    L.append("## 3. Best 20 in-sample picks (IS t on excess; 300+ IS trades; at most 4 per family), then out of "
             "sample\n")
    L.append("| # | Family | Variant | List | Exit | IS trades | IS win | IS avg | IS excess | IS t | IS hold (days) | "
             "OOS trades | OOS win | OOS avg | OOS excess | OOS t | OOS hold (days) |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    chosen, per_fam, seen = [], {}, set()
    for _, r in elig.sort_values("is_t", ascending=False).iterrows():
        key = (r.family, r.variant, r.exit, r.is_n)
        if per_fam.get(r.family, 0) >= 4 or key in seen:
            continue
        seen.add(key)
        per_fam[r.family] = per_fam.get(r.family, 0) + 1
        chosen.append(r)
        if len(chosen) >= 20:
            break
    for i, r in enumerate(chosen, 1):
        L.append(f"| {i} | {r.family} | {r.variant} | top {r.top} | {r.exit} | {_row(r, 'is')} | {_row(r, 'oos')} |")
    L.append("")
    # 4. chance
    rnd = df[df.family == "random"]
    L.append("## 4. Chance: real rules vs random picks\n")
    L.append("| Group | Variants (300+ IS trades) | IS excess > 0 | IS t >= 2 | of those, OOS excess > 0 | "
             "of those, OOS t >= 2 |")
    L.append("|---|---|---|---|---|---|")
    for name, g in (("Real rules", elig), ("Random picks", rnd[rnd.is_n >= 300])):
        h = g[g.is_t >= 2]
        L.append(f"| {name} | {len(g)} | {(g.is_exc > 0).sum()} | {len(h)} | {(h.oos_exc > 0).sum()} | "
                 f"{(h.oos_t >= 2).sum()} |")
    L.append("")
    # 5. account
    L.append(f"## 5. The top {picks} picks as a real account: {k} equal slots, best signal first, vs SPY and random "
             "picks\n")
    L.append("Random = the same list, exit and slots, but random stocks on the same days (20 tries; median, and how "
             "many of the 20 the rule beat). Best 10 days = share of the period's profit made on its 10 best days.\n")
    L.append("| # | Variant | Period | Return | CAGR | Max drawdown | Sharpe | Best 10 days | SPY CAGR | SPY max DD | "
             "SPY Sharpe | Random CAGR (median) | Beat random |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    dates = D.dates
    is_a = next(i for i, d in enumerate(dates) if d >= swing.STATS_FROM)
    oos_a = next((i for i, d in enumerate(dates) if d >= swing.IS_END), I.nd)
    lookup = {(v[0], v[1], v[2], v[3]): v for v in V}
    yearly = []
    for i, r in enumerate(chosen[:picks], 1):
        fam, label, tp, x, build = lookup[(r.family, r.variant, r.top, r.exit)]
        sig, score = build(I, E)
        sig = np.asarray(np.broadcast_to(sig, (I.nd, I.ns))).copy()
        score = np.nan_to_num(np.asarray(score, float), nan=-1e9)
        t = swing.trades(I, sig.copy(), score, tp, swing.EXITS[x])
        rand_t = [swing.trades(I, *swing._random_like(I, tp, sig, 100 + sd), tp, swing.EXITS[x]) for sd in range(20)]
        for per, p0, p1 in (("IS", is_a, oos_a), ("OOS", oos_a, I.nd)):
            if p1 - p0 < 20:
                continue
            p = swing.perf(np.r_[1.0, swing.portfolio(I, t, k, p0, p1)])
            q = swing.perf(np.r_[1.0, swing.spy_equity(I, p0, p1)])
            rc = [swing.perf(np.r_[1.0, swing.portfolio(I, rt, k, p0, p1)])["cagr"] for rt in rand_t]
            L.append(f"| {i} | {fam}: {label}, top {tp}, {x} | {per} | {_pct(p['total'], 0)} | {_pct(p['cagr'], 1)} | "
                     f"{_pct(p['maxdd'], 0)} | {p['sharpe']:.2f} | {_pct(p['best10'], 0)} | {_pct(q['cagr'], 1)} | "
                     f"{_pct(q['maxdd'], 0)} | {q['sharpe']:.2f} | {_pct(float(np.median(rc)), 1)} | "
                     f"{sum(p['cagr'] > c for c in rc)}/20 |")
        pm = swing.period_masks(I, t)
        yearly.append((i, f"{fam}: {label}, top {tp}, {x}", swing.by_year(I, t, pm["is"] | pm["oos"])))
    L.append("")
    if yearly:
        yrs = sorted({y for _, _, g in yearly for y in g.index})
        L.append("Average excess per trade by year (all trades of the rule, before slot limits):\n")
        L.append("| # | Variant | " + " | ".join(str(y) for y in yrs) + " |")
        L.append("|---|---|" + "---|" * len(yrs))
        for i, name, g in yearly:
            L.append(f"| {i} | {name} | " + " | ".join(_pct(g["mean"].get(y), 2) if y in g.index else ""
                                                       for y in yrs) + " |")
        L.append("")
    L.append("## Limits\n")
    L.append("- No analyst estimates (not free): the surprise is EPS vs the same quarter a year earlier (SUE), plus the "
             "market's reaction. 'Beat the consensus' and SUE overlap but are not the same.\n"
             "- EDGAR-to-symbol links: by ticker or exact company name, then a volume check. Companies whose name "
             "changed in ways the two sources spell differently are missed; the coverage table shows how many.\n"
             "- Prices are split-adjusted, not dividend-adjusted; some old delistings have no bars (a little "
             "survivorship left).\n"
             "- Fills at the official open/close with 0.15% round-trip costs; real fills right after earnings can be "
             "a bit worse.\n"
             "- Long only, as the project requires (the 'losers' rows are a check of the effect, not a trade).")
    return "\n".join(L)

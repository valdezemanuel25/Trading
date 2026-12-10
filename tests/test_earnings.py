"""Earnings-drift study (tjlbt/earnings.py): SEC parsing, reaction days, SUE, links, and a synthetic end-to-end run."""
import datetime as dt
import json
import zipfile

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("pandas")

from tjlbt import earnings, swing  # noqa: E402


def _sub(form, items, acc, fdate):
    return {"form": form, "items": items, "acceptanceDateTime": acc, "filingDate": fdate}


def _block(rows):
    return {k: [r[k] for r in rows] for k in ("form", "items", "acceptanceDateTime", "filingDate")}


def test_parse_submissions_keeps_operating_companies_and_item_202(tmp_path):
    p = tmp_path / "submissions.zip"
    recent = [_sub("10-Q", "", "2024-05-01T16:05:00.000Z", "2024-05-01"),
              _sub("8-K", "2.02,9.01", "2024-04-25T16:05:00.000Z", "2024-04-25"),
              _sub("8-K", "5.02", "2024-03-01T09:00:00.000Z", "2024-03-01"),
              _sub("8-K/A", "2.02", "2024-04-26T09:00:00.000Z", "2024-04-26"),
              _sub("8-K", "2.02", "2010-01-20T16:05:00.000Z", "2010-01-20")]
    older = [_sub("8-K", "2.02", "2016-01-28T07:00:00.000Z", "2016-01-28")]
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("CIK0000000001.json", json.dumps({
            "name": "ACME CORP /DE/", "tickers": ["ACME"], "formerNames": [{"name": "ACME WIDGETS INC"}],
            "filings": {"recent": _block(recent), "files": [{"name": "CIK0000000001-submissions-001.json",
                                                            "filingTo": "2016-12-31"}]}}))
        z.writestr("CIK0000000001-submissions-001.json", json.dumps(_block(older)))
        z.writestr("CIK0000000002.json", json.dumps({"name": "SOME PERSON", "filings": {"recent": _block(
            [_sub("4", "", "2024-01-01T10:00:00.000Z", "2024-01-01")])}}))
    ev = earnings.parse_submissions(str(p))
    assert list(ev) == ["0000000001"]
    a = ev["0000000001"]
    assert a["tickers"] == ["ACME"] and a["former"] == ["ACME WIDGETS INC"]
    assert [x[1] for x in a["f"]] == ["2016-01-28", "2024-04-25"]


def test_reaction_day_before_and_after_the_close():
    days = [dt.date(2024, 4, 25), dt.date(2024, 4, 26), dt.date(2024, 4, 29)]
    ords = np.array([d.toordinal() for d in days])
    assert earnings.reaction_index(ords, "2024-04-25T07:00:00.000Z") == 0       # premarket: same day
    assert earnings.reaction_index(ords, "2024-04-25T12:30:00.000Z") == 0
    assert earnings.reaction_index(ords, "2024-04-25T16:05:00.000Z") == 1       # after the close: next day
    assert earnings.reaction_index(ords, "2024-04-26T00:30:00.000Z") == 1       # 20:30 ET written as UTC
    assert earnings.reaction_index(ords, "2024-04-27T10:00:00.000Z") == 2       # Saturday: Monday
    assert earnings.reaction_index(ords, "2024-04-29T17:00:00.000Z") is None    # past the data


def test_quarterly_eps_first_report_and_q4_from_the_year():
    def f(s, e, v, filed):
        return {"start": s, "end": e, "val": v, "filed": filed}
    vals = [f("2023-01-01", "2023-03-31", 1.0, "2023-05-01"), f("2023-01-01", "2023-03-31", 1.2, "2024-05-01"),
            f("2023-04-01", "2023-06-30", 1.1, "2023-08-01"), f("2023-07-01", "2023-09-30", 1.3, "2023-11-01"),
            f("2023-01-01", "2023-06-30", 2.1, "2023-08-01"),                       # half year: ignored
            f("2023-01-01", "2023-12-31", 5.0, "2024-02-20")]
    facts = {"facts": {"us-gaap": {"EarningsPerShareDiluted": {"units": {"USD/shares": vals}}}}}
    q = earnings.quarterly_eps(facts)
    assert [(e, v) for e, v, _ in q] == [("2023-03-31", 1.0), ("2023-06-30", 1.1), ("2023-09-30", 1.3),
                                         ("2023-12-31", 1.6)]


def test_sue():
    ends = []
    d = dt.date(2020, 3, 31)
    for i in range(14):
        ends.append(d)
        d = (d + dt.timedelta(days=95)).replace(day=1) - dt.timedelta(days=1)
    eps = [1.0 + 0.1 * i + 0.07 * ((i * 7) % 5 - 2) for i in range(13)] + [3.0]
    q = [(e.isoformat(), v, "") for e, v in zip(ends, eps)]
    day = ends[-1] + dt.timedelta(days=30)
    s = earnings.sue_at(q, day)
    hist = [eps[i] - eps[i - 4] for i in range(5, 13)]
    assert s == pytest.approx((eps[13] - eps[9]) / np.std(hist, ddof=1))
    assert np.isnan(earnings.sue_at(q, ends[-1] + dt.timedelta(days=200)))
    assert np.isnan(earnings.sue_at(q[:6], ends[5] + dt.timedelta(days=20)))  # too little history


def test_names_link_delisted_symbols():
    assert earnings.norm_name("Twitter, Inc. Common Stock") == earnings.norm_name("TWITTER, INC. /DE/") == "TWITTER"
    events = {"1": {"name": "META PLATFORMS, INC.", "tickers": ["META"], "former": ["FACEBOOK INC"], "f": []},
              "2": {"name": "TWITTER, INC.", "tickers": [], "former": [], "f": []},
              "3": {"name": "BERKSHIRE HATHAWAY INC", "tickers": ["BRK-B", "BRK-A"], "former": [], "f": []}}
    names = {"FB": "Facebook, Inc. Class A Common Stock", "TWTR": "Twitter, Inc. Common Stock", "XYZ": "Unknown Co"}
    c = earnings.candidates(events, ["META", "FB", "TWTR", "BRK.B", "XYZ"], names)
    assert c == {"META": ["1"], "FB": ["1"], "TWTR": ["2"], "BRK.B": ["3"]}


# ---------- synthetic end to end ----------
def _market(drift=0.004, seed=5):
    """2016-2026 weekdays, 40 stocks + SPY; each stock reports every ~63 sessions on a volume spike; good reports
    (+6% day) drift up by `drift` a day for 20 sessions afterwards, bad ones (-6%) drift down."""
    rng = np.random.default_rng(seed)
    days, d = [], dt.date(2016, 1, 4)
    while d <= dt.date(2026, 6, 30):
        if d.weekday() < 5:
            days.append(d)
        d += dt.timedelta(days=1)
    nd, ns = len(days), 40
    r = rng.normal(0.0003, 0.015, (nd, ns + 1))
    v = rng.uniform(1e6, 1.4e6, (nd, ns + 1))
    events, sign = {}, {}
    for s in range(ns):
        f = []
        for k, rr in enumerate(range(20 + s, nd - 70, 63)):
            good = (k + s) % 2 == 0
            r[rr, s] += 0.06 if good else -0.06
            r[rr + 1:rr + 21, s] += drift if good else -drift
            v[rr, s] *= 4
            prev = days[rr - 1]
            f.append([f"{prev.isoformat()}T16:10:00.000Z", prev.isoformat()])   # after the close: reacts on rr
            sign[(s, rr)] = good
        events[f"{s:010d}"] = {"name": f"STOCK {s}", "tickers": [f"S{s:02d}"], "former": [], "f": f}
    c = 50 * np.exp(np.cumsum(r, axis=0))
    o = np.vstack([c[:1], c[:-1]]) * np.exp(rng.normal(0, 0.002, c.shape))
    h, lo = np.maximum(o, c) * 1.005, np.minimum(o, c) * 0.995
    syms = [f"S{i:02d}" for i in range(ns)] + ["SPY"]
    return swing.Data(days, syms, o, h, lo, c, v), events, sign


def test_build_events_finds_every_report_and_its_day():
    D, events, sign = _market()
    I = swing.Ind(D)
    ev, cand, links = earnings.build_events(I, events, {}, {})
    assert len(links) == 40
    assert set(zip(ev.s, ev.r)) == set(sign)
    E = earnings.Ev(I, ev)
    good = [(s, r) for (s, r), g in sign.items() if g]
    assert np.nanmedian([E.ear[r, s] for s, r in good]) > 0.04


def test_link_dropped_without_volume_spikes():
    D, events, _ = _market()
    D.v[:, 3] = 1.2e6                                            # S03: no spike on its report days
    I = swing.Ind(D)
    _ev, _cand, links = earnings.build_events(I, events, {}, {})
    assert "S03" not in links and "S04" in links


def test_study_sees_the_planted_drift(tmp_path):
    D, events, _ = _market()
    md = earnings.study(D, events, {}, {}, str(tmp_path), k=5, picks=1,
                        only={"all reports", "reaction", "losers (check)", "random"})
    import pandas as pd
    df = pd.read_csv(tmp_path / "earnings_variants.csv")
    row = lambda fam, lab: df[(df.family == fam) & (df.variant == lab) & (df.top == 1000) & (df.exit == "t20")].iloc[0]  # noqa: E731
    assert row("reaction", "day 4%+ over SPY").is_exc > 0.04
    assert row("losers (check)", "day 4%+ under SPY").is_exc < -0.04
    assert abs(row("random", "random stocks, as many as reports, seed 1").is_exc) < 0.02
    assert "## 5. The top 1 picks" in md and "## 0. Data coverage" in md


def test_variant_count_and_labels_are_unique():
    V = earnings.variants()
    keys = [(f, lab, t, x) for f, lab, t, x, _ in V]
    assert len(keys) == len(set(keys)) == 780

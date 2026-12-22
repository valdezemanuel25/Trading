import datetime as dt

from tjlbt import volcheck as V

DAYS = [dt.date(2026, 11, 2) + dt.timedelta(days=i) for i in range(15)]


def flat(v):
    return {m: (v, 10, 10) for m in range(570, 960, 5)}


def test_readings_flat_day_and_surge():
    sip = {d: flat(100) for d in DAYS}
    iex = {d: flat(3) for d in DAYS}
    today = DAYS[-1]
    assert V.readings(sip, iex, today, DAYS[:-1], 660) == (1, 1, 1, 1)
    # volume triples from 10:45 on: the delayed reading (bars to 10:40) misses it, the blend matches the truth
    for m in range(645, 960, 5):
        sip[today][m], iex[today][m] = (300, 10, 10), (9, 10, 10)
    true, delayed, one, blend = V.readings(sip, iex, today, DAYS[:-1], 660)
    assert delayed == 1 and true > 1.3
    assert abs(one - true) < 1e-9 and abs(blend - true) < 1e-9


def test_collect_keeps_only_gap_days_and_scores():
    sip = {"X": {d: flat(100) for d in DAYS}}
    iex = {"X": {d: flat(3) for d in DAYS}}
    assert V.collect(sip, iex, DAYS[0]) == []
    sip["X"][DAYS[-1]] = {m: (250, 11, 11) for m in range(570, 960, 5)}
    iex["X"][DAYS[-1]] = {m: (3, 11, 11) for m in range(570, 960, 5)}
    rows = V.collect(sip, iex, DAYS[0])
    assert {r["date"] for r in rows} == {DAYS[-1].isoformat()}
    assert V.score(rows, "delayed")["catches_true_2x"] == 1
    assert V.score(rows, "iex")["days_missed"] == 1

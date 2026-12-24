"""tjlbt/plans.py: a test on past prices is written down before it runs. (These tests never read the real tests.json: the
suite must pass before the live bot starts, and a slip in the log must not stop it.)"""
import datetime as dt
import subprocess
import sys

import pytest

from tjl import sessions
from tjlbt import plans, runinfo
from tjlbt.replay import patch_calendar

RUN = {"mode": "replay", "trigger": "novolume", "vix_max": "", "start": "2024-02-01", "end": "2024-06-28"}
OLD = {"id": "old", "kind": "test", "written": "2026-12-09", "planned": False, "question": "q", "rule": "r", "ideas": 500,
       "start": "2024-05-01", "end": "2026-12-08", "result": "no edge"}
PLAN = {"id": "new", "kind": "test", "written": "2026-12-24", "question": "q", "rule": "r", "trigger": "novolume",
        "start": "2024-02-01", "end": "2024-06-28", "pass_gain_r": 5, "trades": 100}


def _stops(match, tests, tid, run=RUN, **kw):
    with pytest.raises(SystemExit, match=match):
        plans.check(tests, tid, run, **kw)


def test_only_the_bots_own_rules_run_without_a_plan():
    for trigger in plans.FREE:
        assert plans.check([OLD], None, {**RUN, "trigger": trigger}) is None
    assert plans.check([OLD], None, {**RUN, "mode": "livecheck", "trigger": "pmh"}) is None
    _stops("no test was named", [OLD], None)
    _stops("no test was named", [OLD], None, {**RUN, "trigger": "pmh", "vix_max": "25"})
    _stops("no test was named", [OLD], None, {**RUN, "trigger": "pmh", "mode": "levels"})
    _stops("0 tests with the id", [OLD], "new")


def test_the_run_must_be_what_was_planned():
    assert plans.check([OLD, PLAN], "new", RUN) is PLAN
    assert plans.check([OLD, PLAN], "new", {**RUN, "mode": ""}) is PLAN
    _stops("trigger: planned novolume, asked or15", [OLD, PLAN], "new", {**RUN, "trigger": "or15"})
    _stops("end: planned", [OLD, PLAN], "new", {**RUN, "end": "2026-12-08"})
    _stops("vix_max", [OLD, PLAN], "new", {**RUN, "vix_max": "20"})
    _stops("lacks: pass_gain_r", [OLD, {**PLAN, "pass_gain_r": None}], "new")
    assert plans.check([OLD, {**PLAN, "pass_gain_r": 0}], "new", RUN)      # zero is a mark


def test_one_look_and_one_open_test():
    _stops("already has its result", [OLD], "old")
    _stops("One test at a time: new", [PLAN, {**PLAN, "id": "next"}], "next")


def test_changed_rules_need_a_plan_too():
    base = runinfo.setup("2024-02-01", "2026-12-08", {"A": 1}, True)
    now = {**base, "rules_id": "other"}
    pmh, plan = {**RUN, "trigger": "pmh"}, {**PLAN, "trigger": "pmh"}
    assert plans.check([], None, pmh, base, base) is None
    _stops("differs from the baseline in: bot rules", [], None, pmh, setup=now, baseline=base)
    _stops("add it to", [plan], "new", pmh, setup=now, baseline=base)
    assert plans.check([{**plan, "changes": ["rules_id"]}], "new", pmh, now, base)
    fresh = {"id": "b", "kind": "baseline", "written": "2026-12-24", "question": "bug fix", "rule": "r"}
    assert plans.check([fresh], "b", pmh, now, base) is fresh
    _stops("new baseline: run it with", [fresh], "b", RUN)


def _trades(n, r, start=dt.date(2024, 2, 1)):
    patch_calendar()
    out, d = [], start
    for i in range(n):
        out.append({"date": d.isoformat(), "r": r + (0.5 if i % 2 else -0.5), "pnl": 100 * r})
        d = sessions.next_trading_day(d)
    return out


def test_score_writes_the_verdict_and_counts_earlier_ideas(tmp_path):
    base = _trades(60, 0.0)
    for r, verdict in ((-0.1, "rejected"), (0.05, "rejected"), (0.5, "worth a forward test on new days")):
        tests = [dict(OLD), dict(PLAN)]
        md = plans.score(tests, "new", base, _trades(60, r))
        assert tests[1]["verdict"] == verdict and verdict in md and "Ideas tried before on these days: 500" in md
        _stops("already has its result", tests, "new")
    assert plans.verdict(6, -1, 5).startswith("unclear")
    plans.save(tests, str(tmp_path))
    assert plans.load(str(tmp_path)) == tests
    assert "| 2026-12-24 | new | q | 2024-02-01 to 2024-06-28 | 500 | - | at least +5R | **worth" in (tmp_path / "tests.md").read_text()


def test_days_of_past_years_need_no_other_module():
    """In a fresh process: in this suite another test has already loaded the past holidays."""
    code = "from tjlbt import plans; assert plans._days('2024-02-01', '2026-12-08') == 716"
    subprocess.run([sys.executable, "-c", code], cwd=runinfo.HERE, check=True)


def test_gain_counts_the_days_without_trades_and_pairs_the_same_day():
    base = _trades(40, 0.1)
    assert plans.gain(base, base, 100) == (0.0, 0.0, 0.0)
    total, low, high = plans.gain(base, base + [{"date": "2024-06-03", "r": 2.0}], 100)
    assert total == 2.0 and low == pytest.approx(2 - 1.96 * 2) and high == pytest.approx(2 + 1.96 * 2)


def test_ideas_only_count_when_the_days_overlap():
    assert plans.ideas_before([{**OLD, "end": "2024-01-31", "start": "2023-01-01"}, PLAN], PLAN) == 0


def test_a_test_too_small_for_its_question_is_refused():
    sd = 0.6
    assert plans.needed(0.10, sd) == 283 and plans.needed(0.05, sd) == 1129
    _stops("lacks: trades", [{**PLAN, "trades": None}], "new", sd=sd)
    _stops("too small for its question: seeing 0.05R a trade takes about 2,258 trades and it expects 100", [PLAN], "new", sd=sd)
    assert plans.check([{**PLAN, "shared": 0.96}], "new", RUN, sd=sd)              # nearly the same trades: a sharp comparison
    assert plans.check([{**PLAN, "effect_r": 0.3}], "new", RUN, sd=sd)
    assert plans.size({**PLAN, "effect_r": 0.1, "against": "zero"}, sd)[1] == 283
    assert plans.size({**PLAN, "effect_r": 0.1, "control": 200}, sd)[1] == 424
    _stops("needs effect_r", [{**PLAN, "pass_gain_r": 0}], "new", sd=sd)


def test_spread_is_that_of_the_single_trades():
    assert plans.spread(_trades(60, 0.0)) == pytest.approx(0.5, rel=0.02)

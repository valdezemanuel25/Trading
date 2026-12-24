import random

import pytest

from tests.test_livesim import _gap_setup, _wide_stop
from tjlbt import randomentry


def _year():
    day, tick, daily, intra = _gap_setup()
    _wide_stop(intra, tick, day)
    rp = randomentry.Watch(daily, intra, {tick: 5e10}, log=lambda *a: None)
    rp.run_day(day)
    rp.finish()
    return randomentry.Year(rp, random.Random(1)), day, tick


def test_it_repeats_the_replays_own_trade_and_never_buys_the_breakout_minute():
    y, day, tick = _year()
    assert len(y.signals) == 1 and y.gap <= 0.002
    s = y.signals[0]
    assert y.draw(day.isoformat(), tick, s["m"], s) is None
    got = y.draw(day.isoformat(), tick, s["m"] + 30, s)
    assert set(got["by"]) == set(s["by"])
    y.watched[day.isoformat(), tick] = 900
    assert y.draw(day.isoformat(), tick, 890, s) is None          # not watched yet
    y.watched[day.isoformat(), tick] = 600
    assert y.run()["any minute"]           # "random" stays empty: the only breakout time is the breakout itself


@pytest.mark.parametrize("low,high,text", [
    (0.01, 0.09, "the breakout adds something"), (0.01, 0.04, "the breakout adds something; the breakout adds nothing that matters"),
    (-0.03, 0.04, "the breakout adds nothing that matters"), (-0.03, 0.06, "not settled"),
    (-0.09, -0.01, "waiting for the breakout costs money; the breakout adds nothing that matters")])
def test_the_reading_fixed_before_the_run(low, high, text):
    assert randomentry.verdict(low, high) == text

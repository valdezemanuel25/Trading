"""tjlbt/livecheck.py: the live bot's trades next to the replay's."""
import datetime as dt
import json
from types import SimpleNamespace

from tjlbt import livecheck as L

LIVE = {"id": "x", "date": "2026-12-15", "ticker": "NET", "version": "A", "status": "closed", "qty": 5, "fill": 336.65,
        "stop0": 313.37, "pnl": 43.15, "risk_actual": 116.4, "entry_time": "2026-12-15T10:31:14-05:00", "exit_reason": "Time 3:51"}
SIM = {"date": "2026-12-15", "ticker": "NET", "version": "A", "qty": 5, "entry": 336.66, "stop": 313.37, "pnl": 41.64, "r": 0.357,
       "entry_time": "10:30", "exit_reason": "Time 3:51"}


def test_a_pair_matches_only_when_everything_is_close():
    assert L.pair(LIVE, SIM)["match"]
    for change, why in (({"version": "B"}, "version A vs B"), ({"entry": 340.0}, "entry price +1.00%"),
                        ({"entry_time": "11:00"}, "entry +29 min"), ({"exit_reason": "Stop"}, "exit Time 3:51 vs Stop"),
                        ({"r": 0.6}, "result")):
        got = L.pair(LIVE, {**SIM, **change})
        assert not got["match"] and got["why"] == why
    assert L.pair(LIVE, None)["why"] == "only the live bot traded it"
    assert L.pair(None, SIM)["why"] == "only the replay traded it"


def test_span_goes_on_after_the_last_logged_day():
    sat = dt.date(2026, 12, 26)
    assert L.span([], sat) == ("2026-12-14", "2026-12-24")
    assert L.span([{"date": "2026-12-18"}], sat) == ("2026-12-19", "2026-12-24")
    assert L.span([{"date": "2026-12-24"}], sat) is None


def test_log_keeps_old_days_and_the_report_counts(tmp_path):
    (tmp_path / "runs" / "tjl-bot").mkdir(parents=True)
    book = {"trades": {"x": LIVE, "o": {**LIVE, "ticker": "U", "date": "2026-12-16", "status": "open"}}}
    live = {"2026-12-15": {"NET": "10:30"}, "2026-12-16": {"U": "9:15"}}
    rp = SimpleNamespace(days=[{"date": "2026-12-15", "final": ["NET", "BB"]}],
                         trades=[SIM, {**SIM, "ticker": "BB"}])
    rows = L.day_rows(rp, book, live, "2026-12-15", "2026-12-16")
    old = [{"date": "2026-12-14", "live_names": [], "replay_names": [], "trades": []}]
    md = L.write_log(str(tmp_path), old, rows)
    assert [r["date"] for r in L.read_log(str(tmp_path))] == ["2026-12-14", "2026-12-15", "2026-12-16"]
    assert "**1 of 1 live trades match.** 1 of the 30" in md and "only by the replay: 1" in md
    assert "worse than the live one" in md and "NO: only the replay traded it" in md
    assert "2026-12-16: the replay failed (not replayed)" in md and "U was still open" in md
    json.dumps(rows)


def test_a_week_without_trades():
    assert L.trade_lines([]) == ["No trades."] and L.summary_lines([])[0].startswith("**0 of 0")

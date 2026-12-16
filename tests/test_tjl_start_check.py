from datetime import datetime
from zoneinfo import ZoneInfo

from tools.tjl_start_check import verdict

NY = ZoneInfo("America/New_York")
NOW = datetime(2026, 12, 16, 8, 57, tzinfo=NY)


def run(created, status="in_progress", conclusion=None, updated=None):
    return {"created_at": created, "updated_at": updated or created, "status": status,
            "conclusion": conclusion, "event": "workflow_dispatch"}


def test_running_morning_run_is_healthy():
    ok, msg = verdict([run("2026-12-16T13:38:05Z")], NOW)   # 8:38 ET
    assert ok and "running" in msg


def test_finished_morning_run_is_not_healthy():
    ok, msg = verdict([run("2026-12-16T13:38:05Z", "completed", "failure", "2026-12-16T13:40:05Z")], NOW)
    assert not ok and "ended failure after 2 min" in msg


def test_no_morning_run():
    ok, msg = verdict([run("2026-12-15T19:17:00Z", "completed", "success")], NOW)
    assert not ok and "did not start" in msg


def test_later_run_does_not_count():
    ok, _ = verdict([run("2026-12-16T14:30:00Z")], NOW)   # 9:30 ET, outside 08:30-09:05
    assert not ok

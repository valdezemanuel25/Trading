"""Morning start check for the tjl-bot workflow (runs in GitHub Actions, workflow tjl-start-check.yml).

Replaces the Claude scheduled task "tjl-bot morning start check". Read-only: it only lists runs of tjl-bot.yml.
Healthy = a tjl-bot run created today between 08:30 and 09:05 ET that is still queued or running.
Not healthy = a Telegram alert (when TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID are set) and a failed job,
so GitHub also sends its usual "workflow run failed" notification.
"""
import json
import os
import sys
import urllib.request
from datetime import datetime, time, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tjl.sessions import is_trading_day  # noqa: E402
from tjlbot.alerts import Telegram  # noqa: E402

NY = ZoneInfo("America/New_York")
LIVE = {"queued", "requested", "waiting", "in_progress", "pending"}


def gh(path):
    req = urllib.request.Request(
        f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/{path}",
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def ny(ts):
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(NY)


def verdict(runs, now):
    """Returns (ok, message) for the runs of tjl-bot.yml (newest first) at New York time `now`."""
    today = now.date()
    morning = [r for r in runs if ny(r["created_at"]).date() == today
               and time(8, 30) <= ny(r["created_at"]).time() <= time(9, 5)]
    stamp = f"{today}, checked {now:%H:%M} ET"
    live = [r for r in morning if r["status"] in LIVE]
    if live:
        r = live[0]
        return True, f"tjl-bot running ({stamp}, run created {ny(r['created_at']):%H:%M}, status {r['status']})."
    if morning:
        r = morning[0]
        mins = int((ny(r["updated_at"]) - ny(r["created_at"])).total_seconds() // 60)
        msg = (f"tjl-bot started but already ended {r['conclusion']} after {mins} min "
               f"({today}, created {ny(r['created_at']):%H:%M} ET, checked {now:%H:%M} ET). "
               "Check the log: GitHub > Actions > tjl-bot. Fix, then Run workflow.")
        if r["conclusion"] == "success":
            msg += " It exited early; the bot should still be running."
        if r["conclusion"] == "skipped":
            msg += " Skipped usually means TJL_BOT_ENABLED is not true."
        return False, msg
    last = runs[0] if runs else None
    lastdesc = (f"{ny(last['created_at']):%Y-%m-%d %H:%M} ET, {last['event']}, {last['conclusion'] or last['status']}"
                if last else "none")
    return False, (f"tjl-bot did not start this morning ({stamp}). Last run: {lastdesc}. "
                   "Fix: GitHub > Actions > tjl-bot > Run workflow.")


def main():
    now = datetime.now(timezone.utc).astimezone(NY)
    if not is_trading_day(now.date()):
        print(f"{now.date()} is not a trading day; nothing to check.")
        return 0
    # The cron fires at two UTC hours (summer and winter time); only the one that lands near 8:57 ET checks.
    if not (time(8, 50) <= now.time() <= time(9, 45)) and os.environ.get("GITHUB_EVENT_NAME") != "workflow_dispatch":
        print(f"{now:%H:%M} ET is outside the check window; skipping.")
        return 0
    runs = gh("actions/workflows/tjl-bot.yml/runs?per_page=20")["workflow_runs"]
    ok, msg = verdict(runs, now)
    print(msg)
    if not ok:
        Telegram()(msg)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""GitSync: the quick flag check picks up HALT / FLATTEN from the remote within a minute, and the next full sync
still pushes cleanly. Uses real git on temporary repositories (no network)."""
import os
import subprocess

from tjlbot.sync import GitSync


def git(path, *args):
    return subprocess.run(["git", "-C", str(path), *args], check=True, capture_output=True, text=True).stdout


def setup(tmp_path):
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "tjl-state", str(remote)], check=True)
    clones = []
    for name in ("bot", "console"):
        p = tmp_path / name
        subprocess.run(["git", "clone", "-q", str(remote), str(p)], check=True, capture_output=True)
        git(p, "config", "user.email", f"{name}@example.invalid")
        git(p, "config", "user.name", name)
        git(p, "checkout", "-q", "-B", "tjl-state")
        clones.append(p)
    bot, console = clones
    (bot / "README.md").write_text("state\n")
    git(bot, "add", "-A")
    git(bot, "commit", "-qm", "start")
    git(bot, "push", "-q", "origin", "HEAD:tjl-state")
    git(console, "pull", "-q", "origin", "tjl-state")
    return bot, console


def console_commit(console, add=None, remove=None):
    git(console, "pull", "-q", "--rebase", "origin", "tjl-state")
    if add:
        (console / add).write_text("set from the console\n")
    if remove:
        git(console, "rm", "-q", remove)
    git(console, "add", "-A")
    git(console, "commit", "-qm", "console")
    git(console, "push", "-q", "origin", "HEAD:tjl-state")


def test_flags_arrive_within_a_minute_and_full_sync_still_pushes(tmp_path):
    bot, console = setup(tmp_path)
    t = [1000.0]
    sync = GitSync(str(bot), clock=lambda: t[0])
    sync(force=True)                                   # job start: full sync

    console_commit(console, add="HALT")
    t[0] += 30
    sync()
    assert not (bot / "HALT").exists()                 # not checked yet (30 s)
    t[0] += 31
    sync()
    assert (bot / "HALT").exists()                     # picked up at the 1-minute check

    (bot / "day.json").write_text('{"orders": 0}\n')   # the bot keeps writing its own files meanwhile
    console_commit(console, remove="HALT")
    t[0] += 61
    sync()
    assert not (bot / "HALT").exists()                 # resume reaches the job the same way

    t[0] += 600
    sync()                                             # full sync: commit, rebase, push
    git(console, "pull", "-q", "--rebase", "origin", "tjl-state")
    assert (console / "day.json").exists()
    assert not (console / "HALT").exists()
    assert git(bot, "status", "--porcelain") == ""


def test_flag_check_survives_a_fetch_failure(tmp_path):
    bot, _ = setup(tmp_path)
    git(bot, "remote", "set-url", "origin", str(tmp_path / "missing.git"))
    t = [0.0]
    sync = GitSync(str(bot), clock=lambda: t[0], every=10**9)
    sync.last = 0.0
    t[0] = 61
    sync()                                             # no exception, nothing changed
    assert not (bot / "HALT").exists()


def test_full_sync_after_a_flag_pickup_rebases_cleanly(tmp_path):
    bot, console = setup(tmp_path)
    t = [0.0]
    sync = GitSync(str(bot), clock=lambda: t[0])
    sync(force=True)
    console_commit(console, add="HALT")
    t[0] += 61
    sync()
    (bot / "events.jsonl").write_text('{"kind": "plan"}\n')
    sync(force=True)                                   # local commit also adds HALT; remote already has it
    assert git(bot, "status", "--porcelain") == ""
    git(console, "pull", "-q", "--rebase", "origin", "tjl-state")
    assert (console / "HALT").exists() and (console / "events.jsonl").exists()

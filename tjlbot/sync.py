"""Push the bot's state to a git branch (default "tjl-state") so the next job, a restarted job and Claude's daily
report all read the same files. The state checkout lives in its own directory (a clone of that branch)."""
import os
import subprocess
import time

from . import settings as S


class GitSync:
    """Commit and push the state every `every` seconds (or on force). In between, every `flags_every` seconds, fetch
    the branch and copy only the kill files (HALT, FLATTEN) from it, so a pause set from the console or GitHub's web
    page reaches a running job within about a minute. Nothing but those two files is touched by the quick check."""
    FLAGS = ("HALT", "FLATTEN")

    def __init__(self, path, branch="tjl-state", every=S.GIT_SYNC_SECONDS, flags_every=S.FLAG_CHECK_SECONDS,
                 clock=time.monotonic):
        self.path, self.branch, self.every, self.flags_every, self.clock = path, branch, every, flags_every, clock
        self.last = self.last_flags = 0.0

    def _git(self, *args, check=True):
        return subprocess.run(["git", "-C", self.path, *args], check=check, capture_output=True, text=True)

    def __call__(self, force=False):
        now = self.clock()
        if force or now - self.last >= self.every:
            self.last = self.last_flags = now
            self._git("add", "-A")
            if self._git("diff", "--cached", "--quiet", check=False).returncode != 0:
                self._git("commit", "-q", "-m", f"tjl-bot state {time.strftime('%Y-%m-%d %H:%M:%S')}")
            self._git("pull", "-q", "--rebase", "origin", self.branch, check=False)   # picks up HALT / FLATTEN too
            self._git("push", "-q", "origin", f"HEAD:{self.branch}")
        elif now - self.last_flags >= self.flags_every:
            self.last_flags = now
            self.pull_flags()

    def pull_flags(self):
        """Make the local HALT / FLATTEN match the remote branch. The next full sync commits the same change, which
        rebases cleanly onto the remote commit that made it."""
        if self._git("fetch", "-q", "origin", self.branch, check=False).returncode != 0:
            return
        remote = set(self._git("ls-tree", "--name-only", "FETCH_HEAD", "--", *self.FLAGS).stdout.split())
        for name in self.FLAGS:
            local = os.path.join(self.path, name)
            if name in remote:
                self._git("checkout", "FETCH_HEAD", "--", name)
            elif os.path.exists(local):
                os.remove(local)

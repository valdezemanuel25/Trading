"""What a replay was run with, saved as "setup" in its summary.json, and the check that two results may be compared."""
import ast
import glob
import hashlib
import json
import os
import subprocess
import sys

from tjl import config as C
from tjlbot import settings as S

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# "code" (the commit) is saved for reference only: a variant always runs on a newer commit than the baseline.
MUST_MATCH = {"names": "number of stocks", "names_id": "stock list", "start": "first day", "end": "last day",
              "cost": "trading cost", "volume_delay_min": "volume delay", "caps_id": "market caps", "rules_id": "bot rules (tjl/)",
              "replay": "replay version"}


def _id(text):
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def _rules():
    """The strategy code without its comments and layout, so only a real change counts."""
    out = []
    same = {"show_empty": True} if sys.version_info >= (3, 13) else {}    # 3.13 leaves empty fields out; the runs use 3.12
    for p in sorted(glob.glob(os.path.join(HERE, "tjl", "*.py"))):
        with open(p, encoding="utf-8") as f:
            out.append(os.path.basename(p) + ast.dump(ast.parse(f.read()), **same))
    return _id("\n".join(out))


def _commit():
    try:
        return subprocess.run(["git", "rev-parse", "--short=10", "HEAD"], cwd=HERE, capture_output=True, text=True,
                              check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def setup(start, end, caps, live=False):
    """live: the replay follows the live bot's whole day (tjlbt/livesim.py), else the first replay (version 1)."""
    from . import livesim
    return {"replay": livesim.VERSION if live else 1,
            "names": len(C.UNIVERSE), "names_id": _id(" ".join(sorted(C.UNIVERSE))), "start": start, "end": end,
            "cost": round(livesim.ENTRY_SLIP + livesim.EXIT_SLIP, 6) if live else C.FEE_ROUND_TRIP_EST,
            "volume_delay_min": S.SIP_DELAY_MIN,
            "caps_id": _id(json.dumps(caps, sort_keys=True)), "rules_id": _rules(), "code": _commit()}


def check(base_csv, *test_csvs, allow=()):
    """Stop unless the results next to these trades.csv files were run with the same setup.
    allow: keys of MUST_MATCH that may differ, because they are what the test changes."""
    def read(p):
        with open(os.path.join(os.path.dirname(p), "summary.json")) as f:
            got = json.load(f).get("setup")
        if not got:
            raise SystemExit(f"{p}: this result does not say what it was run with. Run it again before comparing.")
        return got

    base = {"replay": 1, **read(base_csv)}      # results from before the version was recorded are the first replay
    for p in test_csvs:
        test = {"replay": 1, **read(p)}
        bad = [f"{label}: {base.get(k)} vs {test.get(k)}" for k, label in MUST_MATCH.items()
               if k not in allow and base.get(k) != test.get(k)]
        if bad:
            raise SystemExit(f"Not comparable, {base_csv} and {p} differ in " + "; ".join(bad)
                             + ". Run the baseline again first (workflow tjl-backtest, trigger pmh; the first"
                             " replay's comparisons need trigger dayonly).")

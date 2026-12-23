"""Five independent experiments sharing the baseline's bars and morning scan."""
import csv
import json
from pathlib import Path

from . import stats
from .replay import Replay


class Suite(Replay):
    def __init__(self, *args, **kwargs):
        kwargs["trigger_mode"] = "pmh"
        super().__init__(*args, **kwargs)
        self.cases = {"baseline": self}
        for name in ("volume15", "partial05", "partial10", "breakeven10", "close5"):
            case = Replay({}, {}, {})
            case.intra = self.intra
            self.cases[name] = case
        self.cases["volume15"].min_rvol_b = 1.5
        self.cases["partial05"].exit_options = {"first_pct": .005}
        self.cases["partial10"].exit_options = {"first_pct": .01}
        self.cases["breakeven10"].exit_options = {"breakeven_pct": .01}
        self.cases["close5"].wait_close = True

    def _intraday(self, day, ms, final, hist, rec):
        for case in self.cases.values():
            record = rec if case is self else dict(rec, notes=[], trades=[])
            Replay._intraday(case, day, ms, final, hist, record)


def run(a, replay):
    suite, intra = replay(a, cls=Suite)
    errors = [r for r in suite.days if "error" in r]
    if errors or not intra or not suite.trades:
        raise RuntimeError(f"Replay incomplete, {len(intra)} stocks, errors {errors[:3]}")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    lines = [f"# Five breakout tests, {a.start} through {a.end}", "",
             f"{len(intra)} stocks. Each row changes one rule. Estimated round-trip cost 0.15%.",
             "volume15 lowers B to 1.5x. partial05 and partial10 sell the first third at +0.5% or +1%.",
             "breakeven10 raises the stop to at least entry after +1%, effective next bar.",
             "close5 requires the breakout bar to close above the line and buys at the next open.",
             "Other entries use the original intrabar fill and begin monitoring exits on the next bar.",
             "The original replay omits morning re-checks and marks carries at 15:50 ET.",
             "2026 is a later-period check. Prior results and today's stock selection limit independence."]
    results = {}
    for period, select in [("Full", lambda d: True), ("2024-25", lambda d: d < "2026"),
                           ("2026", lambda d: d >= "2026")]:
        lines.extend(["", "## " + period, "", *stats.HEAD])
        results[period] = {}
        for name, case in suite.cases.items():
            s = stats.summary([t for t in case.trades if select(t["date"])])
            results[period][name] = s
            lines.append(stats._row(name, s))
    with (out / "trades.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, ["scenario", *stats.FIELDS], extrasaction="ignore")
        w.writeheader()
        for name, case in suite.cases.items():
            for trade in case.trades:
                w.writerow(dict(trade, scenario=name))
    (out / "summary.json").write_text(json.dumps(results, indent=2))
    (out / "report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

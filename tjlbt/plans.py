"""The log of every test on past prices (runs/tjl-backtest/tests.json; tests.md is the same as a table).

A test is written down before it runs: the question, the exact rule, the dates and the pass mark. `check` is the first step
of the workflow tjl-backtest and stops a run that has no open plan or differs from it. `score` compares the result with the
baseline, gives the verdict by the pass mark and writes it into the log, so failures are kept too.

The dates since 2017 were already used to try thousands of ideas. A good result on them can only earn a forward test on
new days; it proves nothing.

A plan also says how many trades it expects, and `check` refuses a test that is too small for its question (`needed`).
"""
import csv
import datetime as dt
import json
import math
import os

from tjl import sessions

from . import runinfo
from .replay import patch_calendar
from .stats import r_range, range_text, summary

DIR = os.path.join(runinfo.HERE, "runs", "tjl-backtest")
FREE = ("pmh", "dayonly")            # the baselines: the bot's own rules
NEEDED = {"test": ("question", "rule", "trigger", "start", "end", "pass_gain_r"), "baseline": ("question", "rule")}
SEEN = 1.96 + 0.84      # a real gain of this many standard errors shows up as "more than zero" (95% range) in 4 of 5 tests
SMALLEST = 0.10         # R a trade: the smallest profit the live test looks for
SPREAD = 0.64           # spread() of the baseline of 2026-12-24, for the live report
RUN_MUST_MATCH = ("mode", "trigger", "vix_max", "start", "end")


def load(root=DIR):
    with open(os.path.join(root, "tests.json"), encoding="utf-8") as f:
        return json.load(f)


def save(tests, root=DIR):
    with open(os.path.join(root, "tests.json"), "w", encoding="utf-8") as f:
        json.dump(tests, f, indent=1, ensure_ascii=False)
        f.write("\n")
    with open(os.path.join(root, "tests.md"), "w", encoding="utf-8") as f:
        f.write(table(tests))


def ideas_before(tests, test):
    """How many ideas earlier entries of the log tried on days that this test uses."""
    earlier = tests[:next(i for i, t in enumerate(tests) if t["id"] == test["id"])]
    return sum(t.get("ideas", 1) for t in earlier if t["kind"] == "test"
               and t["start"] <= test["end"] and t["end"] >= test["start"])


def _cell(x):
    return str(x).replace("|", "/").replace("\n", " ")


def table(tests):
    out = ["# Tests on past prices", "",
           "Every idea tried on past prices, failures included. Made from tests.json by `python3 -m tjlbt plan --table`; "
           "how to add a test: CLAUDE.md, \"A test on past prices\".", "",
           "Past prices can reject an idea, not prove one. \"Tried before\" is the number of ideas already tried on the same "
           "days: the more there are, the easier it is to find a good result by luck.", "",
           "| Written | Test | Question | Days | Tried before | Pass mark | Result |", "|---|---|---|---|---|---|---|"]
    for t in reversed(tests):
        if t["kind"] == "baseline":
            days, before, mark = "-", "-", "new baseline, not a test"
        else:
            days, before = f"{t['start']} to {t['end']}", f"{ideas_before(tests, t):,}"
            mark = t.get("pass_mark") or (f"at least {t['pass_gain_r']:+g}R" if "pass_gain_r" in t else "none was written down")
        trades = f"{t['needed']:,} / {t['trades']:,}" if t.get("needed") else "-"
        out.append("| " + " | ".join(_cell(x) for x in (t["written"], t["id"], t["question"], days, before, trades, mark,
                                                        t.get("result") or "**not run yet**")) + " |")
    return "\n".join(out) + "\n"


def spread(trades):
    """How far single trades scatter, in R (standard deviation), counted per day because trades of one day move together."""
    low, high = r_range(trades)
    return (high - low) / 2 / 1.96 * math.sqrt(len(trades))


def needed(effect_r, sd, factor=1.0):
    """Trades it takes to see a gain of effect_r a trade in 4 of 5 tests. factor: 1 = the trades alone, against zero."""
    return math.ceil(factor * (SEEN * sd / effect_r) ** 2)


def size(t, sd):
    """(gain to be seen in R a trade, trades needed, trades expected) of a plan. Fields: trades = expected number;
    effect_r = the gain, else pass_gain_r / trades. Compared with: the bot's own run, of which the share `shared` stays the
    same trades (default 0) and cancels out; or `control` other trades; or nothing (`against` "zero")."""
    n = t["trades"]
    effect = t.get("effect_r") or t.get("pass_gain_r", 0) / n
    if effect <= 0:
        _stop(f"The plan of \"{t['id']}\" needs effect_r: the smallest gain a trade it should be able to see.")
    if t.get("against") == "zero":
        factor = 1.0
    else:
        factor = 1 + n / t["control"] if t.get("control") else 2 * (1 - t.get("shared", 0))
    return effect, needed(effect, sd, factor), n


def _stop(msg):
    raise SystemExit(f"{msg} See CLAUDE.md, \"A test on past prices\".")


def find(tests, tid):
    hit = [t for t in tests if t["id"] == tid]
    if len(hit) != 1:
        _stop(f"tests.json has {len(hit)} tests with the id \"{tid}\".")
    return hit[0]


def check(tests, tid, run, setup=None, baseline=None, sd=None):
    """May this run start? run: {mode, trigger, vix_max, start, end}. setup / baseline: runinfo.setup of this code and of the
    committed baseline; the bot's own rules need a plan too once they differ. sd: spread() of the bot's trades. Returns the test, or None for a free run."""
    run = {k: str(v or "") for k, v in run.items()}
    run["mode"] = run["mode"] or "replay"
    changed = [k for k in runinfo.MUST_MATCH if k not in ("start", "end", "replay")
               and setup and baseline and setup.get(k) != baseline.get(k)]
    differs = ", ".join(runinfo.MUST_MATCH[k] for k in changed if tid is None or k not in find(tests, tid).get("changes", []))
    if tid is None:
        if run["mode"] == "livecheck":
            return None
        if run["mode"] != "levels" and run["trigger"] in FREE and not run["vix_max"]:
            if differs:
                _stop(f"This code differs from the baseline in: {differs}. Write down first whether it is a test "
                      "or a new baseline.")
            return None
        _stop("This run tries an idea, and no test was named. Write it down in runs/tjl-backtest/tests.json first.")
    t = find(tests, tid)
    if t.get("result"):
        _stop(f"\"{tid}\" already has its result. A second look at the same days is a new test with its own id.")
    missing = [k for k in NEEDED.get(t["kind"], ("kind",)) if t.get(k) in (None, "")]
    missing += ["trades"] if t["kind"] == "test" and not t.get("trades") else []
    if missing:
        _stop(f"The plan of \"{tid}\" lacks: {', '.join(missing)}.")
    waiting = [x["id"] for x in tests if not x.get("result") and x["id"] != tid]
    if waiting:
        _stop(f"One test at a time: {', '.join(waiting)} has no result yet.")
    if t["kind"] == "baseline":
        if run["mode"] == "levels" or run["trigger"] not in FREE or run["vix_max"]:
            _stop(f"\"{tid}\" is a new baseline: run it with trigger pmh or dayonly.")
        return t
    bad = [f"{k}: planned {t.get(k) or '-'}, asked {run[k] or '-'}" for k in RUN_MUST_MATCH
           if str(t.get(k) or ("replay" if k == "mode" else "")) != run[k]]
    if bad:
        _stop(f"This run is not what \"{tid}\" planned ({'; '.join(bad)}).")
    if sd:
        effect, need, n = size(t, sd)
        if n < need:
            _stop(f"\"{tid}\" is too small for its question: seeing {effect:.2f}R a trade takes about {need:,} trades and it "
                  f"expects {n:,}. Ask for a bigger gain, use more days, or do not run it.")
    if differs:
        _stop(f"This code differs from the baseline in: {differs}. If that is the test, add it to \"changes\" in the plan.")
    return t


def base_dir(test, live_modes):
    return test.get("base") or ("baseline" if test["trigger"] in live_modes else "baseline-dayonly")


def read_trades(path):
    with open(path, newline="") as f:
        return [{**r, "r": float(r["r"]), "pnl": float(r["pnl"])} for r in csv.DictReader(f)]


def _days(start, end):
    patch_calendar()        # tjl/sessions.py only knows the live bot's years
    d, last, n = dt.date.fromisoformat(start), dt.date.fromisoformat(end), 0
    while d <= last:
        n += sessions.is_trading_day(d)
        d += dt.timedelta(days=1)
    return n


def gain(base, new, days):
    """(R gained over the whole period, low and high end of its 95% range), from the daily difference of the two runs."""
    by = {}
    for sign, trades in ((-1, base), (1, new)):
        for t in trades:
            by[t["date"]] = by.get(t["date"], 0.0) + sign * t["r"]
    total = sum(by.values())
    var = (sum(x * x for x in by.values()) - total * total / days) / (days - 1)
    half = 1.96 * math.sqrt(max(var, 0.0) * days)
    return tuple(round(x, 6) + 0.0 for x in (total, total - half, total + half))     # + 0.0: no "-0.0"


def verdict(total, low, mark):
    if total < mark:
        return "rejected"
    return "worth a forward test on new days" if low > 0 else "unclear, treat as rejected: could be luck"


def _run_text(s):
    return f"{s['n']} trades, {range_text(s)} a trade, ${s['total']:+,.0f}" if s["n"] else "no trades"


def score(tests, tid, base, new):
    """Write the result into the test's entry. Returns the report."""
    t = find(tests, tid)
    b, n = summary(base), summary(new)
    lines = [f"# {tid}", "", f"**Question:** {t['question']}", "", f"**Rule, written {t['written']} before the run:** {t['rule']}", ""]
    if t["kind"] == "baseline":
        t["result"] = f"{_run_text(n)} (before: {_run_text(b)})"
        return "\n".join(lines + [t["result"], ""])
    total, low, high = gain(base, new, _days(t["start"], t["end"]))
    t["verdict"] = verdict(total, low, t["pass_gain_r"])
    t["result"] = (f"**{t['verdict']}**: {total:+.1f}R vs the bot's rules (95% range {low:+.1f} to {high:+.1f}R); "
                   f"{_run_text(n)}")
    lines += [f"**Verdict: {t['verdict']}.** The test made {total:+.1f}R more than the bot's rules over the period (95% range "
              f"{low:+.1f} to {high:+.1f}R). The pass mark was {t['pass_gain_r']:+g}R with the whole range above zero.", "",
              f"- Bot's rules: {_run_text(b)}, max drawdown ${b.get('max_dd', 0):,.0f}",
              f"- Test: {_run_text(n)}, max drawdown ${n.get('max_dd', 0):,.0f}",
              f"- Smallest gain this test could see in 4 of 5 tries: {(high - low) / 2 / 1.96 * SEEN:.0f}R over the period. "
              "A smaller one, real or not, would have looked the same as none.",
              f"- Ideas tried before on these days: {ideas_before(tests, t):,}. With that many, a good result here can be luck: "
              "only new days can confirm it.", ""]
    return "\n".join(lines)

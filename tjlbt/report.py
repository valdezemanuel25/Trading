"""Markdown report of a replay."""
from collections import Counter

from tjl import config as C
from tjlbot import settings as S

from . import livesim
from .stats import HEAD, _row, by, summary


def _window(t):
    h = int(t["entry_time"][:2])
    return "10-11" if h < 11 else "11-14" if h < 14 else "14-15:30"


def paper_vs_replay(rp, book):
    """The bot's real paper trades next to what the replay took on the same days (a fidelity check)."""
    real = [t for t in (book.get("trades") or {}).values() if t.get("status") == "closed"]
    if not real:
        return []
    dates = sorted({t["date"] for t in real} | {d["date"] for d in rp.days if d["date"] >= min(t["date"] for t in real)})
    rep = {}
    for t in rp.trades:
        rep.setdefault(t["date"], []).append(t)
    days = {d["date"]: d for d in rp.days}
    out = ["| Date | Bot (paper) | Replay | Replay final list |", "|---|---|---|---|"]
    for d in dates:
        bot = [t for t in real if t["date"] == d]
        b = ", ".join(f"{t['ticker']} {t['version']} ${t['pnl']:+.2f} ({t['pnl'] / t['risk_actual']:+.2f}R, "
                      f"{t.get('exit_reason')})" for t in bot) or "-"
        r = ", ".join(f"{t['ticker']} {t['version']} ${t['pnl']:+.2f} ({t['r']:+.2f}R, {t['exit_reason']})"
                      for t in rep.get(d, [])) or "-"
        fl = ", ".join((days.get(d) or {}).get("final") or []) or "-"
        out.append(f"| {d} | {b} | {r} | {fl} |")
    bs = summary([{"pnl": t["pnl"], "r": t["pnl"] / t["risk_actual"], "date": t["date"]} for t in real])
    rs = summary([t for t in rp.trades if t["date"] in dates])
    out += ["", HEAD[0], HEAD[1], _row("Bot paper", bs), _row("Replay, same days", rs)]
    return out


def _how_first():
    return ["Rules: the bot's own code (tjl.after_close, tjl.morning, tjl.trigger.intraday_rvol, "
            "tjl.shadow.simulate) at today's settings, the $500 daily budget, max 2 "
            "trades a day and the alternation of A and B. Entry at the break level (or the bar's open above it), "
            "0.15% round-trip cost for slippage.",
            "Not replayed: the 9:30-12:00 re-check, catalysts (so no catalyst trap and no A+ trades: everything is Normal "
            "risk), overnight carries (marked at the 15:50 open), the -$3,000 pause. Market caps are today's."]


def _how_live(rp):
    notes = [n for d in rp.days for n in d.get("notes", [])]
    c = rp.catalysts
    twice = sum("already held overnight" in n for n in notes)
    out = ["Rules: the bot's own code for the scan, the re-check, the trigger, sizing, exits and the 15:45 overnight decision, "
           "at today's settings (tjlbt/livesim.py), with the $500 daily budget and loss limit, max 2 trades a day and 2 open.",
           f"Fills, from the bot's own paper fills: a buy {livesim.ENTRY_SLIP * 100:.2f}% above the break level (at most the "
           f"bar's high), every sale {livesim.EXIT_SLIP * 100:.2f}% below its price.",
           f"Headlines: Alpaca's past news through the bot's classifier, available from {c.first or 'no day'} on; {c.unknown} of "
           f"{c.checks} checks are before that or had no data and count as no headline (no trap, no A+). Names dropped by a "
           f"trap: {sum('catalyst trap' in n for n in notes)}.",
           "Still different from live: 5-minute bars instead of a look every 30 seconds; no earnings dates (live never holds "
           "a stock overnight into earnings); today's market caps; the -$3,000 pause is reported, not applied."]
    if twice:
        out.append(f"Breakouts of a stock already held overnight, not bought a second time: {twice}.")
    return out


_BIAS = ("Biases to keep in mind: the original 75 names were picked in November 2026, many because they had run hard, "
         "and the names added on 2026-12-18 are today's top 300 by dollar volume "
         "(survivorship and hindsight), so earlier years look at stocks already known to have become leaders. ")
_BIAS_ASOF = ("Stock list: the 300 most traded as known each morning, bought-out and delisted companies included, with company "
              "sizes of that time (asof/plan.md). The rules themselves were still chosen after these years. ")


def report(rp, start, end, intra, book=None):
    tr = rp.trades
    s = summary(tr)
    days = [d for d in rp.days if "error" not in d]
    errs = [d for d in rp.days if "error" in d]
    with_names = [d for d in days if d.get("final")]
    short = rp.trigger_mode in ("pmlshort", "reject", "twoway")
    title = (f"Short comparison {rp.trigger_mode} (tjlbt/shortside.py), not the bot's rules" if short
             else "Trend Join Long: replay of the bot's current rules" if rp.live
             else f"First replay ({rp.trigger_mode}), kept for the finished comparisons")
    out = [f"# {title}, {start} to {end}", ""]
    if not s["n"]:
        out.append(f"No trades in {len(days)} replayed days.")
        return "\n".join(out), {"summary": s}
    pf = "-" if s["profit_factor"] is None else f"{s['profit_factor']:.2f}"
    out += [f"**{s['n']} trades on {s['days_traded']} of {len(days)} trading days.** Win rate {s['win_rate'] * 100:.0f}%. "
            f"Average win ${s['avg_win']:+.0f} ({s['avg_win_r']:+.2f}R), average loss ${s['avg_loss']:+.0f} "
            f"({s['avg_loss_r']:+.2f}R). Expectancy {s['expectancy_r']:+.3f}R a trade (median {s['median_r']:+.2f}R), "
            f"profit factor {pf}. Net ${s['total']:+,.0f} ({s['total_r']:+.1f}R). "
            f"Max drawdown ${s['max_dd']:,.0f} ({s['dd_from']} to {s['dd_to']}); longest losing streak "
            f"{s['max_losing_streak']} trades.", ""]
    eq = 0.0
    pause = None
    for t in tr:
        eq += t["pnl"]
        if pause is None and eq <= S.TEST_DRAWDOWN_PAUSE:
            pause = t["date"]
    if pause:
        out.append(f"The bot's -$3,000 pause would have stopped new trades on {pause} (the replay keeps going so "
                   "the whole period is measured).")
    out += ["", "## Slices", "", *HEAD]
    for name, key in (("Year", lambda t: t["date"][:4]), ("Version", lambda t: t["version"]),
                      ("SPY", lambda t: "half risk (outside SPY rule)" if t["outside_spy_rule"] else "full risk"),
                      ("Entry window", _window),
                      *([("Flagged", lambda t: "re-check 9:30-12:00" if t["recheck"] else "9:15 scan"),
                         ("Held overnight", lambda t: "yes" if t["nights"] else "no"),
                         ("Grade", lambda t: t["grade"])] if rp.live else [])):
        for k, v in by(tr, key):
            out.append(_row(f"{name}: {k}", v))
    ex = Counter(t["exit_reason"] for t in tr)
    out += ["", "Exits: " + ", ".join(f"{k} {v}" for k, v in ex.most_common()) + ".",
            f"Days with at least one final name: {len(with_names)} of {len(days)}; days with a trade: {s['days_traded']}."]
    pairs = [(t["r"], t["other_version_r"]) for t in tr if t["other_version_r"]]
    if pairs:
        diff = sum(o.get("B" if t["version"] == "A" else "A", 0) for t in tr for o in [t["other_version_r"]] if o) / len(pairs)
        out.append(f"The other version on the same entries (simulated): average {diff:+.3f}R vs {sum(r for r, _ in pairs) / len(pairs):+.3f}R "
                   f"for the version taken ({len(pairs)} trades).")
    if errs:
        out.append(f"Days that failed to replay: {len(errs)} (first: {errs[0]['date']}: {errs[0]['error']}).")
    if book and not short:
        cmp_ = paper_vs_replay(rp, book)
        if cmp_:
            out += ["", "## Bot paper trades vs replay on the same days", "", *cmp_]
    have = sorted(intra)
    out += ["", "## How this was run", "",
            "Bars: Alpaca consolidated (SIP) 5-minute and daily bars, split-adjusted, pulled with the paper keys "
            f"(free plan). Intraday data for {len(have)} of {len(C.UNIVERSE)} universe names (the rest listed later or had no bars).",
            *(_how_live(rp) if rp.live else _how_first()),
            _BIAS_ASOF if rp.trigger_mode == "asof" else _BIAS,
            "Exits on 5-minute bars check the stop before targets inside a bar (conservative)."]
    return "\n".join(out), {"summary": s, "days": len(days), "errors": len(errs)}

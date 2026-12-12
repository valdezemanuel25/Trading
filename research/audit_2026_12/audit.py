#!/usr/bin/env python3
"""Part 1: missed-trade audit, go-live (candle 2026-11-25) to the latest completed candle (2026-12-11).

Replays the live rules day by day with the live code's own functions (liquid/rsi2_daily.py: rsi2, sma200_at) on the
saved Liquid weekday closes and Liquid's saved sma200 per candle, i.e. exactly what the daily check saw. Then lists
near misses and what each would have made, net of $5 per round trip, marked to the 2026-12-11 close if still open.

  python3 research/audit_2026_12/audit.py        # prints markdown, writes out/audit.md and out/audit.json
Research only: reads files, places nothing.
"""
import json
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import GO_LIVE, KEYS, LAST, ROOT, pnl, liquid_history  # noqa: E402
from rsi2_daily import RSI2_ORDER, TR_ORDER, TR_MAX_DAYS, load_history, rsi2, sma200_at  # noqa: E402

OUT = os.path.join(HERE, "out")
DAY = 86_400_000


def ms(d):
    return int(pd.Timestamp(d).tz_localize("UTC").timestamp() * 1000)


def replay(key):
    """Per weekday candle from 11-25: the live check's view of that market."""
    hist, liq = load_history(os.path.join(ROOT, "liquid", "history", f"{key}.json"))
    wk = [t for t in sorted(hist) if pd.Timestamp(t, unit="ms").dayofweek < 5 and t <= ms(LAST)]
    rows = []
    for i, t in enumerate(wk):
        d = pd.Timestamp(t, unit="ms")
        if d < GO_LIVE - pd.Timedelta(days=7):
            continue
        h = {k: v for k, v in hist.items() if k <= t}          # what was saved by that day
        closes = [hist[x] for x in wk[max(0, i - 29):i + 1]]
        sma_t, src = sma200_at(h, t, liq.get(t))
        sma_y, _ = sma200_at(h, wk[i - 1], liq.get(wk[i - 1]))
        cal = [hist[x] for x in sorted(h)][-200:]
        rows.append(dict(date=d, close=hist[t], prev=hist[wk[i - 1]], rsi2=rsi2(closes), sma5=sum(closes[-5:]) / 5,
                         sma200=sma_t, sma200_prev=sma_y, src=src, liquid=liq.get(t),
                         cal200=sum(cal) / len(cal) if len(cal) == 200 else None))
    return pd.DataFrame(rows).set_index("date")


def hypo(df, i, exit_fn, max_days=None):
    """Enter at the close of row i; exit at the first later row where exit_fn(row) is true (or max_days)."""
    e = df.iloc[i]
    for j in range(i + 1, len(df)):
        r = df.iloc[j]
        if exit_fn(r) or (max_days and j - i >= max_days):
            return dict(exit_date=df.index[j].date(), exit_px=r.close, days=j - i, status="closed",
                        pnl=pnl(e.close, r.close))
    r = df.iloc[-1]
    return dict(exit_date=df.index[-1].date(), exit_px=r.close, days=len(df) - 1 - i, status="OPEN (marked 12-11)",
                pnl=pnl(e.close, r.close))


def main():
    os.makedirs(OUT, exist_ok=True)
    R = {k: replay(k) for k in KEYS}
    md, js = [], {}

    # --- sanity: Liquid sma200 = mean of last 200 calendar candles
    md.append("### Check: Liquid's saved sma200 vs the mean of the last 200 calendar candles (saved history)\n")
    md.append("| Market | days compared | max abs diff | max diff % |\n|---|---|---|---|")
    for k, df in R.items():
        x = df.dropna(subset=["liquid", "cal200"])
        dif = (x.liquid - x.cal200).abs()
        md.append(f"| {k} | {len(x)} | {dif.max():.4g} | {100 * (dif / x.liquid).max():.3f}% |")

    # --- exact replay, all signals assumed approved, slots and one-per-market as live
    md.append("\n### Day-by-day replay of the live rules (Liquid closes, Liquid sma200; all signals assumed approved)\n")
    md.append("| Candle | " + " | ".join(f"{k} close / SMA200 / RSI(2)" for k in KEYS) + " | Signals |")
    md.append("|---|" + "---|" * len(KEYS) + "---|")
    days = [d for d in R["SP500"].index if d >= GO_LIVE]
    open_, signals, done = {}, [], []
    for d in days:
        sig = []
        for k in list(open_):
            p, r = open_[k], R[k].loc[d]
            held = sum(1 for x in R[k].index if p["entry"] < x <= d)
            ex = (r.close > r.sma5) if p["rule"] == "RSI2" else (r.close < r.sma200 or held >= TR_MAX_DAYS)
            if ex:
                done.append(dict(p, exit=d.date(), exit_px=r.close, pnl=pnl(p["px"], r.close), days=held))
                sig.append(f"{k} {p['rule']} EXIT {r.close:g}")
                del open_[k]
        q = []
        for k in RSI2_ORDER:
            r = R[k].loc[d]
            if r.close > r.sma200 and r.rsi2 < 10:
                q.append((k, "RSI2"))
        for k in TR_ORDER:
            r = R[k].loc[d]
            if r.close > r.sma200 and r.prev <= r.sma200_prev and (k, "RSI2") not in q:
                q.append((k, "TR"))
        for k, rule in q:
            signals.append(dict(date=d.date(), market=k, rule=rule))
            if k not in open_ and len(open_) < 2:
                open_[k] = dict(market=k, rule=rule, entry=d, px=R[k].loc[d].close)
                sig.append(f"**{k} {rule} BUY {R[k].loc[d].close:g}**")
            else:
                sig.append(f"{k} {rule} setup skipped (slot)")
        cells = []
        for k in KEYS:
            r = R[k].loc[d]
            cells.append(f"{r.close:g} / {r.sma200:.5g} ({100 * (r.close / r.sma200 - 1):+.1f}%) / {r.rsi2:.1f}")
        md.append(f"| {d.date()} | " + " | ".join(cells) + f" | {'; '.join(sig) or 'none'} |")
    for k, p in open_.items():
        r = R[k].iloc[-1]
        done.append(dict(p, exit="open", exit_px=r.close, pnl=pnl(p["px"], r.close), days=None))
    md.append(f"\nSignals produced: {', '.join(f'{s['date']} {s['market']} {s['rule']}' for s in signals) or 'none'}.")
    for t in done:
        md.append(f"If approved: {t['market']} {t['rule']} bought {t['entry'].date()} at {t['px']:g}, sold "
                  f"{t['exit']} at {t['exit_px']:g} -> **${t['pnl']:+,.2f}** net.")
    js["signals"] = [dict(s, date=str(s["date"])) for s in signals]
    js["if_approved"] = [dict(t, entry=str(t["entry"].date()), exit=str(t["exit"])) for t in done]

    # --- near misses
    md.append("\n### Near misses (go-live to 2026-12-11)\n")
    md.append("| # | Candle | Market | What fired | What blocked it | Close | vs SMA200 | RSI(2) | Hypothetical rule and "
              "exit | Exit | Days | Net P&L |\n|---|---|---|---|---|---|---|---|---|---|---|---|")
    nm, n = [], 0
    for k in KEYS:
        df = R[k][R[k].index >= GO_LIVE - pd.Timedelta(days=10)]
        busy_until = None
        for i, d in enumerate(df.index):
            if d < GO_LIVE:
                continue
            r = df.iloc[i]
            gap = r.close / r.sma200 - 1
            rows = []
            if r.rsi2 < 10 and r.close <= r.sma200:
                rows.append(("RSI(2) < 10", "close below 200-day SMA", "RSI(2) buy, exit first close > 5-day SMA",
                             lambda x: x.close > x.sma5, None))
            elif 10 <= r.rsi2 < 20 and r.close > r.sma200:
                rows.append(("close above SMA200", f"RSI(2) {r.rsi2:.1f} not < 10",
                             "RSI(2) buy, exit first close > 5-day SMA", lambda x: x.close > x.sma5, None))
            for b in (0.99, 0.98):
                if (k in TR_ORDER and r.close > b * r.sma200 and r.prev <= b * r.sma200_prev
                        and r.close <= r.sma200):
                    rows.append((f"close crossed {b:.2f}x SMA200", "not above SMA200 itself",
                                 f"TR with {b:.2f}x SMA200 line (exit close < {b:.2f}x SMA or 20 days)",
                                 lambda x, b=b: x.close < b * x.sma200, TR_MAX_DAYS))
            for what, block, rule, exf, mx in rows:
                h = hypo(df, i, exf, mx)
                overlap = busy_until is not None and d <= busy_until and what == "RSI(2) < 10"
                n += 1
                note = " (already in the day-earlier trade: one per market)" if overlap else ""
                nm.append(dict(n=n, date=str(d.date()), market=k, fired=what, blocked=block, close=r.close,
                               gap_pct=round(100 * gap, 2), rsi2=round(r.rsi2, 1), rule=rule, overlap=overlap, **h,
                               exit_date_s=str(h["exit_date"])))
                md.append(f"| {n} | {d.date()} | {k} | {what} | {block} | {r.close:g} | {100 * gap:+.1f}% | "
                          f"{r.rsi2:.2f} | {rule}{note} | {h['exit_date']} at {h['exit_px']:g} ({h['status']}) | "
                          f"{h['days']} | ${h['pnl']:+,.2f} |")
                if what == "RSI(2) < 10" and not overlap:
                    busy_until = pd.Timestamp(h["exit_date"])
    first = [x for x in nm if x["fired"] == "RSI(2) < 10" and not x["overlap"]]
    md.append(f"\nRSI(2) < 10 below the SMA, one per market: {len(first)} trades, net "
              f"${sum(x['pnl'] for x in first):+,.2f} "
              f"({sum(1 for x in first if x['pnl'] > 0)} winners; open ones marked at the 12-11 close).")
    # closest approach to the SMA per market
    md.append("\nClosest close to the 200-day SMA since go-live (Liquid SMA): " + "; ".join(
        f"{k} {((R[k].close / R[k].sma200 - 1)[R[k].index >= GO_LIVE]).max() * 100:+.1f}% on "
        f"{(R[k].close / R[k].sma200 - 1)[R[k].index >= GO_LIVE].idxmax().date()}" for k in KEYS) + ".")
    # RSI readings < 20 any side (for the record)
    lows = []
    for k in KEYS:
        x = R[k][(R[k].index >= GO_LIVE) & (R[k].rsi2 < 20)]
        lows += [f"{k} {d.date()} {v:.1f}" for d, v in x.rsi2.items()]
    md.append("\nAll RSI(2) < 20 readings since go-live: " + "; ".join(lows) + ".")
    js["near_misses"] = [{k: (str(v) if k == "exit_date" else v) for k, v in x.items()} for x in nm]
    js["replay"] = {k: R[k].reset_index().assign(date=lambda x: x.date.astype(str)).to_dict("records") for k in KEYS}

    text = "\n".join(md)
    print(text)
    open(os.path.join(OUT, "audit.md"), "w").write(text + "\n")
    json.dump(js, open(os.path.join(OUT, "audit.json"), "w"), indent=1, default=str)


if __name__ == "__main__":
    main()

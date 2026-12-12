# Audit of the live RSI(2) + trend-reclaim rules, December 2026 (research only)

Written 2026-12-12. No Liquid order was placed, previewed or changed. No live rule, `docs/live-setup.md`, scheduled task or dashboard data was touched, and no data was bought. The only Liquid calls were read-only `show_chart` pulls of daily candles.

Scripts (python3 with pandas/numpy, as the repo already uses):
- `python3 research/audit_2026_12/audit.py`: exact replay since go-live, and the near misses → `out/audit.md`, `out/audit.json`
- `python3 research/audit_2026_12/variants.py`: the variant grid on the long history → `out/variants.md` (full tables), `out/variant_summary.csv`, `out/variant_trades.csv`
- `common.py`: data loading. Raw Liquid pulls: `data/liquid_1d_<KEY>.csv` (see `data/README.txt`).

## Summary

- **The live rules did what they should.** Replaying them day by day on the saved Liquid closes and Liquid's own sma200 (candles 2026-11-25 to 2026-12-11) gives exactly one signal: the **CL trend-reclaim buy on 12-02** at 87.104, 0.1% above its SMA. Had it been approved, it would have sold the next day at 84.372 for **-$161.82**. Letting it lapse saved that.
- **The near misses were mixed and small.** Four RSI(2) < 10 readings were blocked by the 200-day filter, one per market:
  - SP500 12-07: **+$51.83**
  - NVDA 12-04: **+$104.30**
  - GOOGL 12-10: **-$6.85** (open)
  - CL 12-07 (RSI 9.97): **-$283.91** (open)

  Together that is **-$134.63**. With the live two-slot cap it is **-$186.46**, because CL comes first in priority and takes the slot SP500 needed. A looser trend reclaim at 0.98x the SMA would have bought CL on 12-01 for **-$107.34**. Nothing was "missed" that would have made money in total.
- **The long test.** The repo's Databento data (2019/2020 to 2026-10-28), extended with Liquid candles to 2026-12-11, covers about 6.2 years. It starts on 2020-10-07, the first day all five markets have a 200-day SMA. On that data the live portfolio made **238 trades, 65% winners, +$12,900, worst trade -$526, max drawdown -$1,247**. In-sample (to 2024) it made +$8,725 and out-of-sample (2025-26) +$4,176.
- **I tested 29 variants, declared in advance.** They cover looser or shorter trend filters, other RSI thresholds, other exits, stops, time caps, and confirmation or a buffer for the trend reclaim. **25 fail** the declared screen. RSI thresholds of 5, 15 and 20, the prior-high exit, the -8% stop, and both trend-reclaim tweaks each lose to live in at least one half.
- **The four that pass the screen don't hold up on closer inspection:**
  - **No trend filter (A1):** only +$72 better out of sample, which is noise. It loses **-$3,305** in the Feb-Oct 2020 window the main test leaves out (NVDA, GOOGL, CL), including a **-$1,909** CL trade in April 2020.
  - **Exit at RSI(2) > 70:** only +$23 better in sample, and it was the best of 17 exit variants, so it is likely chance. In early 2020 it turns live's -$351 GOOGL loser into -$1,259.
  - **DEEP and DOWN4-B200:** both are already on the watch list. DEEP gained +$2,450 in Mar-May 2025, more than its whole out-of-sample gain of +$2,245, and 80% of its profit is NVDA. DOWN4-B200 loses -$328 on its own out of sample.
- **Recommendation: keep the live rules as they are and add nothing to the watch list.** Leave DEEP and DOWN4-B200 to the adoption rule at the review (2027-05-31, or earlier at 8 closed shadow trades). No exception to the two-setup cap is requested.
- **Caveats:**
  - The post-go-live window is only 13 trading days.
  - The long test uses CME futures and Nasdaq stock prices, not the Liquid perps, and models no funding.
  - For CL, the 200-day line on the long data is not the one Liquid shows (see "Data"), so CL's long-test signals don't line up with the live ones.

## Data, and how the 200-day SMA was handled

| Source | What | Span | Used for |
|---|---|---|---|
| `liquid/history/<KEY>.json` | Saved Liquid closes (all candles) and Liquid's sma200 per candle | Closes 2026-05-10 to 12-11 (155 weekday closes); sma200 from 11-24 | Exact replay (part 1) |
| Liquid `show_chart` 1d (this audit) | OHLC, weekends included; weekend candles and the still-forming 12-12 candle dropped | 200 candles reach back only to 2026-05-27; rows from 2026-10-01 saved | Highs and lows after 10-28; cross-check |
| `data/daily` and the ES 1-minute files (Databento, already in the repo) | Daily OHLC. Futures chained into a total-return index; stocks split-adjusted | Stocks from 2019-01, futures from 2020-01, to 2026-10-28 | Long test (parts 2-3) |

**Cross-checks**
- The 72 overlapping `show_chart` closes match the saved history exactly.
- On every day since go-live, Liquid's saved sma200 equals the mean of the last 200 *calendar* candles in the saved history, within 0.002%. So the replay reproduces the live filter.
- Databento and Liquid daily returns agree closely from 2026-05-11 to 10-28 for SP500, NQ100, NVDA and GOOGL: correlation 0.99 to 1.00, and a mean daily difference of 4 to 7 basis points.
- **CL is the exception.** Its correlation is 0.988 with a 28 basis-point mean daily difference, and its cumulative return is **+19.5% on the Databento total-return index vs +6.2% on Liquid**.
  - The gap is roll yield from a backwardated futures curve, so CL's 200-day line on the long series sits somewhere else.
  - On the long data CL was **above** its SMA at go-live (+3.6%, reclaimed on 11-24), while on Liquid it was 4% below.
  - So CL's long-test signals describe the futures, not the Liquid perp.

**The 200-day SMA**
- Until about February 2027, the live check uses Liquid's 200-calendar-candle SMA, which is about 143 trading days.
- The Liquid history alone has only 155 weekday closes. That is too few for a 200-weekday SMA, so a long test on Liquid data alone isn't possible.
- The long test uses the 200-weekday SMA on the Databento series. That is the backtest reference, and the one the live check switches to.
- The long test starts only once all five markets have that SMA (2020-10-07). Shorter windows were not used to fake it.
- The part-1 replay uses Liquid's own sma200 values.

**P&L:** $5,000 notional, entry and exit at the 00:00 UTC daily close, minus $5 per round trip. Trades still open are marked at the 12-11 close and flagged. Max drawdown is measured on closed-trade equity, ordered by exit date.

## 1. Missed-trade audit (candles 2026-11-25 to 2026-12-11)

**Replay of the live rules** (Liquid closes and sma200; the full day-by-day table is in `out/audit.md`):

| Candle | Signal (rules as written, every signal assumed approved) | Outcome if approved |
|---|---|---|
| 2026-12-02 | **CL TR BUY** at 87.104 (SMA 87.031, +0.1%; prior close 86.135, below its SMA) | Sold 12-03 at 84.372 (close below SMA): **-$161.82** |
| All other days | None. Every market was below its SMA: SP500 -2.2% to -7.0%, NQ100 -5.5% to -11.3%, NVDA -25% to -39%, GOOGL -13% to -20%, CL -11.5% to +0.1% | - |

**Near misses** (one condition met, another blocked it):

| # | Candle | Market | Fired | Blocked by | Close | vs SMA200 | RSI(2) | Hypothetical exit rule | Exit | Days | Net |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 12-04 | NVDA | RSI(2) < 10 | Close below SMA | 134.04 | -34.9% | 4.0 | RSI(2) exit (close above 5-day SMA) | 12-09 at 136.97 | 3 | **+$104.30** |
| 2 | 12-07 | NVDA | RSI(2) < 10 | Below SMA, and already in #1 | 130.20 | -36.4% | 2.8 | Same | 12-09 at 136.97 | 2 | (+$254.98 if entered here instead) |
| 3 | 12-08 | NVDA | RSI(2) < 10 | Below SMA, and already in #1 | 129.83 | -36.4% | 2.6 | Same | 12-09 at 136.97 | 1 | (+$269.97 if entered here instead) |
| 4 | 12-07 | SP500 | RSI(2) < 10 | Close below SMA | 7,205.8 | -4.6% | 9.4 | Same | 12-09 at 7,287.7 | 2 | **+$51.83** |
| 5 | 12-07 | CL | RSI(2) < 10 (9.97) | Close below SMA | 80.923 | -6.5% | 9.97 | Same | Open, 76.409 on 12-11 | 4 | **-$283.91** (open) |
| 6 | 12-11 | CL | RSI(2) < 10 | Below SMA, and already in #5 | 76.409 | -11.5% | 2.5 | Same | Open | 0 | (-$5.00) |
| 7 | 12-10 | GOOGL | RSI(2) < 10 | Close below SMA | 270.00 | -19.5% | 8.2 | Same | Open, 269.90 on 12-11 | 1 | **-$6.85** (open) |
| 8 | 12-11 | GOOGL | RSI(2) < 10 | Below SMA, and already in #7 | 269.90 | -19.4% | 8.1 | Same | Open | 0 | (-$5.00) |
| 9 | 12-01 | CL | Close crossed 0.98x SMA | Not above the SMA itself | 86.135 | -1.1% | 80.8 | Trend reclaim at a 0.98x line (exit on a close below 0.98x SMA, or after 20 days) | 12-03 at 84.372 | 2 | **-$107.34** |

**Totals**
- With no filter and one trade per market (#1, 4, 5, 7): -$134.63, with two winners.
- With the live two-slot cap:
  - NVDA takes a slot on 12-04.
  - On 12-07, CL outranks SP500 for the last slot.
  - GOOGL takes the slot NVDA frees, on 12-10.
  - The total is **-$186.46**, or -$348.28 including the CL trend-reclaim trade.

**Readings the daily reports rounded or didn't flag:** NVDA 4.0 on 12-04 (the DEEP shadow entry) and CL 9.97 on 12-07, which shows as "10.0" when rounded.

**Other near-miss checks**
- No RSI(2) reading between 10 and 20 came with the close above the SMA, because every market was below it.
- The only close within 2% of the SMA that didn't cross it was CL on 12-01, at -1.1%.
- SP500 got no closer than -2.2% (12-01), and SP500 is not a trend-reclaim market anyway.

**Watch-list cross-check.** These entries match `liquid/watch/`:
- DEEP NVDA 12-04: +$104.30
- DOWN4-B200 NVDA 11-27: +$118.83
- DOWN4-B200 NVDA 12-07: +$254.98
- DEEP GOOGL, open since 12-10 at 270: -$6.85 on 12-11

## 2. Variant comparison

**The grid** was declared in the `variants.py` docstring before any result was seen. Each variant changes one thing.

| Family | Variants |
|---|---|
| A. RSI(2) trend filter (threshold 10, exit above the 5-day SMA) | No filter; above 0.95x SMA200; above 0.90x SMA200; above SMA100; above SMA50 |
| B. RSI(2) entry threshold | 5, 15, 20 |
| C. RSI(2) exit | Three exits (close above the 5-day SMA, close above the prior day's high, RSI(2) above 70) × three caps (none, 5 days, 10 days) × two stops (none, -8% on the daily low): 17 combinations besides live |
| D. Trend reclaim | Two closes above (enter on the second); first close above 1.01x SMA200 |
| E. Watch-list setups added to the live portfolio | DEEP, DOWN4-B200 |

**How the portfolio and periods work**
- The portfolio has 2 slots and one position per market. Same-day entries follow the live priority: RSI(2) first, then trend reclaim, then watch-list setups. A market isn't bought again on the day it's sold.
- A, B and C replace the live RSI(2) rule. D replaces the live trend reclaim. E adds a setup on top of both.
- The periods are:
  - **IS:** entries from 2020-10-07 to 2024-12-31, about 69% of the span.
  - **OOS:** 2025-01-01 to 2026-12-11.
  - **POST:** entries from 2026-11-25, on the long data.

**The screen, declared before running.** A variant passes only if all of these hold:
- It beats live in IS.
- It beats live in OOS.
- It still beats live with NVDA removed.
- It still beats live after removing each side's 3 best trades.
- Its worst trade and drawdown are no more than 1.5x live's.

Portfolio results at $5,000 a trade, net of $5. The full tables, with per-market nets, are in `out/variants.md`.

| Variant | Trades | Win | Net | Avg | Worst | Max DD | Avg days | IS / OOS net | Δ IS | Δ OOS | POST | Standalone (trades, net, worst, DD) | Screen |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Live (RSI2 + TR)** | 238 | 65% | **+$12,900** | +$54 | -$526 | -$1,247 | 5.2 | +8,725 / +4,176 | - | - | 0 | RSI2: 255, +10,672, -977, -1,728; TR: 88, +3,494, -377, -1,950 | - |
| A1 No filter | 317 | 66% | +15,181 | +48 | -526 | -1,739 | 4.6 | +10,934 / +4,248 | +2,209 | **+72** | 4 / +$144 | 396, +19,180, -977, -2,164 | Pass* |
| A2 Above 0.95x SMA200 | 263 | 66% | +12,705 | +48 | -526 | -1,280 | 4.7 | +8,938 / +3,766 | +214 | -409 | 1 / +$52 | 300, +12,926, -977, -1,872 | Fail |
| A3 Above 0.90x SMA200 | 282 | 66% | +13,422 | +48 | -526 | -1,611 | 4.7 | +9,957 / +3,465 | +1,233 | -711 | 2 / +$47 | 331, +13,570, -977, -2,343 | Fail |
| A4 Above SMA100 | 225 | 64% | +12,080 | +54 | -465 | -1,416 | 5.2 | +9,017 / +3,063 | +292 | -1,113 | 0 | 209, +12,540, -573, -945 | Fail |
| A5 Above SMA50 | 190 | 60% | +9,845 | +52 | -459 | -1,167 | 5.6 | +7,372 / +2,473 | -1,353 | -1,702 | 0 | 157, +8,727, -866, -1,241 | Fail |
| B5 RSI below 5 | 171 | 61% | +9,758 | +57 | -339 | -1,803 | 6.1 | +6,128 / +3,630 | -2,597 | -545 | 0 | 127, +6,318, -465, -1,331 | Fail |
| B15 RSI below 15 | 292 | 63% | +10,144 | +35 | -1,071 | -1,831 | 4.8 | +7,224 / +2,920 | -1,501 | -1,256 | 0 | 362, +11,560, -1,071, -2,497 | Fail |
| B20 RSI below 20 | 332 | 61% | +6,915 | +21 | -1,071 | -2,279 | 4.7 | +5,423 / +1,492 | -3,302 | -2,683 | 0 | 465, +13,271, -1,071, -3,033 | Fail |
| C Prior-high exit | 224 | 61% | +11,334 | +51 | -383 | -1,454 | 5.6 | +6,978 / +4,356 | -1,747 | +181 | 0 | 243, +10,538, -1,400, -1,922 | Fail |
| C RSI(2) above 70 exit | 212 | 65% | +13,540 | +64 | -526 | -1,232 | 6.5 | +8,748 / +4,792 | **+23** | +616 | 0 | 238, +11,905, -1,339, -1,809 | Pass* |
| C 5-day SMA exit + 5-day cap | 252 | 65% | +13,462 | +53 | -458 | -1,234 | 5.0 | +9,507 / +3,955 | +782 | -221 | 0 | 264, +10,854, -683, -1,467 | Fail |
| C 5-day SMA exit + 10-day cap | 238 | 65% | +12,970 | +54 | -666 | -1,232 | 5.2 | +8,554 / +4,416 | -171 | +241 | 0 | 255, +10,026, -1,082, -1,957 | Fail |
| C 5-day SMA exit + -8% stop | 243 | 64% | +11,740 | +48 | -405 | -1,596 | 5.1 | +7,815 / +3,925 | -910 | -250 | 0 | 258, +10,325, -405, -1,631 | Fail |
| C Other 12 exit combinations | | | +9,323 to +13,236 | | | | | | All negative in IS or OOS | | 0 | See `out/variants.md` | Fail |
| D1 Trend reclaim, 2 closes above | 229 | 67% | +11,508 | +50 | -526 | -2,119 | 5.5 | +7,957 / +3,551 | -767 | -625 | 1 / -$187 | 66, +2,931, -522, -2,037 | Fail |
| D2 Trend reclaim, 1.01x buffer | 233 | 66% | +12,991 | +56 | -526 | -1,668 | 5.6 | +9,513 / +3,478 | +788 | -697 | 1 / -$187 | 79, +2,525, -522, -2,597 | Fail |
| E1 Live + DEEP (watch) | 275 | 66% | +18,018 | +66 | -526 | -1,233 | 5.0 | +11,359 / +6,659 | +2,635 | +2,484 | 2 / +$97 | 42, +5,318, -433, -552 | Pass* |
| E2 Live + DOWN4-B200 (watch) | 276 | 68% | +16,172 | +59 | -526 | -1,355 | 4.8 | +11,653 / +4,519 | +2,928 | +344 | 2 / +$374 | 68, +3,743, -949, -1,536 | Pass* |

\* Passing the screen is necessary, not sufficient. See section 3.

**The post-go-live window on the long data**
- The live portfolio takes no trade in this window. On the futures series, CL's reclaim falls on 11-24 (before go-live) instead of 12-02, because of the SMA difference described above.
- The variants' POST trades are the same near misses as in part 1: NVDA 12-04 +$104, SP500 12-07 +$52, CL 12-07 -$284 (open), GOOGL 12-10 -$7 (open).
- The watch setups make the same entries as the live shadow log.
- 13 trading days say nothing about any variant.

**Per market** (each rule on its own, no slot cap, all periods)
- Live RSI(2): CL +2,105, SP500 +1,578, GOOGL +2,274, NQ100 +780, NVDA +3,935.
- Live trend reclaim: CL **-615**, GOOGL +554, NQ100 +1,350, NVDA +2,204. The trend reclaim loses money on CL in this sample, but see the CL data caveat.

## 3. Overfitting and tail risk

**The grid and the screen were both fixed before running.** With 29 tries, a few marginal passes are expected by chance. 17 of the 29 are exit variants. The one that passed, the RSI(2) > 70 exit, beat live by **+$23 in sample** over about 140 trades. That is noise.

**Removing the trend filter means buying dips inside downtrends.** The trades it adds below the SMA (141 since 2020-10) made +$8,508 on their own, but:
- The main window starts after the COVID crash. On the only markets with earlier data (NVDA, GOOGL and CL, 2019-10-15 to 2020-10-06), the unfiltered rule lost **-$3,305** on 25 trades. Its max drawdown there was **-$4,822**, with single trades of **-$1,909** and **-$1,044** (CL, March-April 2020). Live made +$849 over the same window and markets.
- Earlier research (`docs/backtest-log.md`, "DIP") found that buying CL dips below the 200-day lost -$3,397 in 2020-23.
- CL's below-SMA trades lose -$568 out of sample, and the open CL near miss is -$284 now.
- In the portfolio, its out-of-sample gain is only +$72.
- Its worst drawdown grows from -$1,247 to -$1,739, even without 2020.

The filter is doing its job: it keeps out the crash tail.

**NVDA dominates.**
- NVDA is 37% of live RSI(2)'s standalone profit, 44% of the no-filter version's, and **80% of DEEP's**.
- Every list of worst trades is NVDA-heavy. The live rule's worst trade, -$977, is NVDA on 2026-10-30.
- DEEP's portfolio gain survives without NVDA (+$1,327), but that leaves GOOGL alone.
- DEEP's out-of-sample gain comes from one episode: 7 trades in Mar-May 2025 made +$2,450. Its 5 trades in 2026 made -$206.

**DOWN4-B200** is positive in sample but **-$328 on its own out of sample**. In 2026 it made 10 trades for -$487. Its portfolio out-of-sample gain is +$344.

**By entry year (portfolio):** DEEP adds the most in 2022 (+$2,526) and 2025 (+$2,596), and is slightly below live in 2026. DOWN4-B200 adds in 2022-23. No variant beats live in every year.

**The sample is short.**
- The post-go-live window is 13 trading days, and the Liquid history is 155 weekday closes, under a year. Part 1 checks that the code did what the rules say. It is not evidence about edge.
- The 6-year long test uses CME futures and Nasdaq prices, not the Liquid perps. It models no funding, and CL's trend reference differs from Liquid's. Treat it as an indication, not proof.

## 4. Recommendation

**Keep the live rules as they are, and propose no new watch-list setup.**

**No tweak is robust enough to shadow.**
- The two RSI(2) changes that passed the screen (no filter, and the RSI(2) > 70 exit) both fail on tail risk, and each rests on a gain of only +$72 or +$23 in one half of the data.
- An RSI(2) exit tweak would also log nothing while every market is below its 200-day SMA, so it would waste a watch slot.

**Keep the existing watch setups as they are.**
- DEEP and DOWN4-B200 both pass the screen on the long data, and DEEP looks the stronger of the two.
- But DEEP is mostly NVDA and one 2025 episode, and DOWN4-B200 loses money on its own out of sample.
- Neither should be promoted before the adoption rule in `docs/live-setup.md` is applied at the review (2027-05-31, or earlier at 8 closed shadow trades).
- This audit doesn't change that plan, replace either setup, or ask for an exception to the two-setup cap.

**For the review**
- When RSI(2) trades resume, the dashboard could record what an RSI(2) > 70 exit would have done on each live trade. That is measurement only, not a setup.
- Re-check CL. The trend reclaim on CL is -$615 on its own here, and the gap between the futures and the perp's 200-day lines makes its long backtest unreliable for the Liquid perp.

# Verdict: the finding holds for this bot, with two corrections (2026-12-24)

Plan written before the runs: `plan.md`. All tables: `results.md`. Code: `tjlbt/hindsight.py`, `tjlbt/hindsight_report.py`.

| Claim | Mark written down before | Result | Verdict |
|---|---|---|---|
| Today's list does not flatter the replay in a way that matters | range of the difference stays below +0.05R a trade | +0.015R (-0.007 to +0.038), 1,458 breakouts on today's list against 1,486 on the list of the time | holds |
| No edge | range on the list of the time stays below +0.10R | -0.030R (-0.066 to +0.006) | holds |

**Not shown: that hindsight is zero.** The bigger test leans the other way from the first one. Breakouts in stocks only today's list
has made +0.065R more than those only the list of the time has (-0.032 to +0.164). The replay took 84 such trades, so the best guess
is that today's list flatters it by about +5R (-3 to +14R), not that it costs 2R. Even +14R would only make the bot's
rules look worse than the +$198, so "no edge" does not depend on it.

## Counterexamples, strongest first

1. **It fails for anything that holds stocks.** Bought on 2024-01-31 and kept: today's list +106% on average, the list of the time
   +45%, SPY +50%. The hindsight in the list is large; this bot misses it because it holds for hours and mostly sells at 15:45. No
   test of holding for weeks may use today's list.
2. **The hand-picked stocks were not worse.** The first report put the gap on 47 trades in them (-$1,879). All 163 such breakouts
   average +0.012R (-0.083 to +0.106). The 44 the bot took made -0.185R, the 119 it had no place for +0.085R: which ones it took was
   luck. (This split was made after seeing the data.)
3. **The $670 gap is mostly order luck.** With every two-way breakout given to version B, the gap is $5; with version A, $560. In the
   two runs' 206 common trades, 31 only changed version.
4. **The method hardly sees hindsight at all.** Breakouts in stocks that turned out to be in the best quarter over the next half year
   made only +0.015R more than the others (-0.049 to +0.080). So the clean result says the bot is deaf to this kind of
   hindsight, not that the list is free of it.
5. **The size of the result depends on an arbitrary cut.** With the 200 most traded stocks instead of 300 the list of the time makes
   +$2,047 instead of +$868. That is no reason to use 200: the gap's range still includes zero (-26 to +9R).

## Attacks that failed

- Built again from nothing: the same 746 listings, the same check results, the same 342 and 319 trades.
- Hand-made sector groups dealt out at random (twice), company sizes halved, 250 names, today's list without the names the rule would not
  pick today: the gap stays between -1.4 and -3.9R, always with zero in its range.
- By year: +0.013, +0.021 and +0.005R, each with zero in its range.
- Holes in dead companies' prices: they are 2.6% of the stock-days. 18% of theirs have no premarket trades against 8% for the others,
  about 1,000 stock-days, on which the average stock would have given about 7 breakouts.

## What would still break it

- On new or paid data, breakouts only today's list has beating those only the list of the time has by 0.20R or more. Over the
  replay's 84 trades that is 17R, the limit set in the plan. The highest value this data allows is 0.164R.
- Headlines before 2026-04-29, which Alpaca does not have. They could not be tested.
- Hindsight in the rules themselves: they were chosen after these years. No stock list can test that, only new days can.

## Limits

- The bigger test takes every breakout; the bot takes the two best ranked. A flaw only in that ranking would show in the capped runs alone, whose
  range is about 18R either way.
- The runs were made three times. The first pass skipped a data step and let in SPCX trades built on an earlier company's prices; the second
  mistook some companies for others when sorting trades by list (equal dollars traded that day). Both were fixed for
  technical reasons, and the plan's marks were not changed. The two claims came out the same in all three.

# Does the breakout beat buying the same stocks at random times? (written 2026-12-24, before any run)

**Why.** The bot picks stocks in the morning, then waits for a breakout. The replay makes about zero either way, so the
question is whether the wait adds anything to the morning pick.

**The breakouts.** Every breakout the bot's rules buy (price and volume conditions, versions A and B) in every stock it was
watching, February 2024 to 2026-12-08, on the stock list as it was known each morning, each on its own: no 2-a-day limit, no
shared budget, no headlines. These are the 1,490 or so trades of `asof-proof`.

**The random entries.** All stock-days on which the bot was watching a stock, whether a breakout came or not: leaving out the
days without one would be looking ahead. On each, 10 purchases. Every one copies the time of day, the version (its exits), the
stop distance (measured in the stock's average daily range) and the risk of a breakout trade drawn at random from the same year.
It buys at that minute's price and pays the same cost. A draw is thrown away if the stock was not watched yet, had no price, or
made its own breakout in that same minute. Exits, overnight rule and costs are the bot's. A
random purchase is made at the first price of a 5-minute bar, so a stop touched anywhere in that bar counts. For a breakout
the bar's low may be from before the buy, so the replay counts only its close; the report says how often that matters.

**What is compared.** Average R of the breakouts minus average R of the random entries. Where both versions could trade, their average
counts. 95% range from drawing whole days with replacement (4,000 draws).

| Result | Reading, fixed now |
|---|---|
| range wholly above zero | the breakout adds something |
| range wholly below zero | waiting for the breakout costs money |
| range stays between -0.05R and +0.05R, or its top is below +0.05R | the breakout adds nothing that matters |
| anything else | not settled |

More than one line can apply, for example "adds something, but nothing that matters".

**Size.** Seeing 0.10R a trade takes about 350 breakouts against this many random entries (`tjlbt/plans.py`); there are about
1,490, enough to see roughly 0.05R.

**Checks that the tool works. If one fails, the result does not count.**
1. The tool computes the breakout trades itself; each must equal the replay's own result to 0.002R.
2. It must see an advantage where there is one: random purchases before the breakout, on days that broke out later, know the future.
   Their range minus the ordinary random entries must be wholly above zero.

**Also reported, no verdict on them:** random entries at any minute from 10:00 to 15:25 with equal chance; other watched stocks
bought in the same minute as each breakout (takes the market's mood of the moment out); the comparison by year and by version.

Nothing here can be adopted, and no rule changes whatever comes out. It runs once.

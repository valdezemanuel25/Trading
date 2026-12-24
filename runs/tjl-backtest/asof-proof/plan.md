# Trying to break "hindsight in the stock list did not inflate the replay" (written 2026-12-24, before any run)

**Claims under attack** (from `asof/compare.md`): (1) no sign that today's list flatters the replay; (2) still no edge.

The committed comparison cannot settle (1): two runs of ~330 trades, range -20 to +16R. Known before writing this, from
the committed trade files only: in 206 trades both runs share, the P&L differs by $439 of the $670 gap, because the A/B
alternation gave 31 of them to the other version. That part has nothing to do with the stock list.

**Main test: `signals`.** Every breakout of every stock on either list, each on its own (no 2-a-day limit, no shared
budget, no headlines). A trade's result is the average of versions A and B when both were allowed. One stock under two
tickers counts once. Ranges are 95%, from drawing whole days with replacement.
- H = average R of the signals on today's list minus average R of the signals on the list as known that morning.
- Claim 1 is **broken** if H's range is wholly above zero. It is **proven** (no hindsight that matters) if the range stays
  below +0.05R a trade (about 17R over the replay's 342 trades). Otherwise it is **not settled**.
- The sharper form: signals only today's list has, minus signals only the list of the time has. Same reading of zero.
- Claim 2 is **broken** if the list of the time has an average R with a range wholly above zero; **proven** if the range stays
  below +0.10R (the pass mark used for tests here).

**Counterexamples looked for** (each reported, whatever it shows):
1. The hand-picked names hide the hindsight of the added names: today-only signals, hand-picked and added apart.
2. The gap is order luck: both runs with the version fixed to A, then to B.
3. The hindsight sits in the early years: H by year.
4. The gap depends on arbitrary choices: 200 or 250 names, hand-made sector groups dealt out at random (twice), sizes halved,
   today's list without the names the volume rule would not pick today.
5. The bars of dead companies have holes, so their trades are missing.
6. The method is blind: signals of stocks in the best quarter of the list over the next half year against the rest. If
   knowing the future winners does not show up here either, finding nothing for the list says little about hindsight in general.
7. The lists do not differ in hindsight at all: what owning each list from 2024-01-31 made.
8. The first result does not repeat: both runs again from bars downloaded a second time must give the same trades.

No rule of the bot is tried or chosen here, and nothing in it can be adopted.

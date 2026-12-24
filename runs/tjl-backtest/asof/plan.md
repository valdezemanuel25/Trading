# The stock list as it was known each morning: the plan (written 2026-12-24, before any list or replay was made)

**Question.** The replay trades the bot's 311 stocks back to February 2024, but they were picked in November and December
2026: 75 by hand, 236 as the most traded on 2026-12-17. How much of the replay's +$198 comes from knowing which stocks
would become popular?

**The list rule.** The rule that made the 236 names (`tjlbt/universe.py`), applied each morning to what was known the
evening before, with no hand-picked names: US-listed common stocks and ADRs with a plain ticker, no funds; close at least $5
and 1 million shares a day over 20 days, both as they stood then; one share class per company, the more traded one; the 300
with the most dollars traded a day over 20 days. The $1 billion floor uses the company's size at that time instead of
December 2026's. Everything else is the bot's rules as they are. A stock's sector group (used for the "hot sector" ranking)
is assigned by what the company does.

**Checks against outside records, before the replay. If one fails, stop and tell Manny.**
1. *The live bot's own list.* Its 236 names came from the ranking saved on 2026-12-17 (`runs/tjl-universe/candidates.csv`).
   The list rebuilt for that day must share at least 295 of the 300 names.
2. *A fund's holdings as filed with the SEC at the time* (iShares Russell 3000, every quarter end from December 2023 to
   September 2026). Of its 500 largest holdings with a plain ticker, at least 99% must be in the price data under the ticker
   they had then, and at least 99% of those must have the fund's own price on that day within 1%. This also catches tickers
   that later went to another company. Of its 100 largest, each one that is not on the list must be missing because of
   the rule (under 1 million shares a day, or not in the top 300).
3. *Companies that are gone.* Splunk, Discover, Hess, Pioneer, Ansys, Juniper, Catalent, Walgreens, U.S. Steel, Marathon
   Oil, Kellanova and Smartsheet: prices must end on the last trading day before the SEC's delisting notice, and the
   list must not hold any of them after it.

**The replay runs once,** February 2024 to 2026-12-08, against the committed baseline (342 trades, +$198).

**What the result will mean.**
- Hindsight = the baseline's profit minus the honest list's. Reported with its 95% range; if the range includes zero, the
  size of the hindsight is not known, whatever the number says.
- The gap is split by cause: trades in stocks the rule would not have listed that day (hand-picked 75 and the 236 apart)
  and trades only the honest list has.
- Whatever comes out, the live bot and its list stay as they are. A better result with the honest list would not be an
  edge; pass mark for a forward test: +30R over the bot's rules, about 0.1R a trade.

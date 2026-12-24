# asof

**Question:** How much of the baseline's +$198 comes from trading today's stock list in the past?

**Rule, written 2026-12-24 before the run:** the bot's rules, but each day on the 300 most traded US stocks as known the evening before (no hand-picked names, bought-out and delisted companies included), with company sizes of that time; details, checks and what each result means: asof/plan.md

**Verdict: rejected.** The test made +2.1R more than the bot's rules over the period (95% range -15.7 to +20.0R). The pass mark was +30R with the whole range above zero.

- Bot's rules: 342 trades, -0.001R (-0.07 to +0.07) a trade, $+198, max drawdown $2,537
- Test: 319 trades, +0.006R (-0.06 to +0.07) a trade, $+868, max drawdown $2,738
- Ideas tried before on these days: 20,512. With that many, a good result here can be luck: only new days can confirm it.

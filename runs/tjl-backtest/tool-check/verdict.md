# tool-check

**Question:** Does the scoring work? The bot's rules against themselves must gain exactly 0

**Rule, written 2026-12-24 before the run:** the bot's rules, unchanged

**Verdict: rejected.** The test made -0.0R more than the bot's rules over the period (95% range -0.0 to +0.0R). The pass mark was +5R with the whole range above zero.

- Bot's rules: 342 trades, -0.001R (-0.07 to +0.07) a trade, $+198, max drawdown $2,537
- Test: 342 trades, -0.001R (-0.07 to +0.07) a trade, $+198, max drawdown $2,537
- Ideas tried before on these days: 20,512. With that many, a good result here can be luck: only new days can confirm it.

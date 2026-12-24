# Tests on past prices

Every idea tried on past prices, failures included. Made from tests.json by `python3 -m tjlbt plan --table`; how to add a test: CLAUDE.md, "A test on past prices".

Past prices can reject an idea, not prove one. "Tried before" is the number of ideas already tried on the same days: the more there are, the easier it is to find a good result by luck.

| Written | Test | Question | Days | Tried before | Pass mark | Result |
|---|---|---|---|---|---|---|
| 2026-12-24 | random-entry | Does the breakout beat buying the same watched stocks at random times? | 2024-02-01 to 2026-12-08 | 20,513 | 349 / 1,490 | 95% range wholly above zero | **the breakout adds nothing that matters**: +0.012R a trade against random entries in the same watched stocks (95% range -0.018 to +0.045R) over 1,488 breakouts; the tool repeats the replay's trades and sees an advantage where there is one. random-entry/results.md |
| 2026-12-24 | asof-proof | Can the result of asof (no sign that today's stock list flatters the replay, still no edge) be broken? | 2024-02-01 to 2026-12-08 | 20,513 | - | none was written down | **the finding holds, with corrections**: today's list minus the list of the time +0.015R a breakout (95% range -0.007 to +0.038R, limit +0.05R); no edge, -0.030R (-0.066 to +0.006R) over 1,486 breakouts. Not valid for holding stocks: +106% against +45%. asof-proof/verdict.md |
| 2026-12-24 | asof | How much of the baseline's +$198 comes from trading today's stock list in the past? | 2024-02-01 to 2026-12-08 | 20,512 | - | at least +30R | **rejected**: +2.1R vs the bot's rules (95% range -15.7 to +20.0R); 319 trades, +0.006R (-0.06 to +0.07) a trade, $+868 |
| 2026-12-24 | tool-check | Does the scoring work? The bot's rules against themselves must gain exactly 0 | 2024-02-01 to 2026-12-08 | 20,512 | - | at least +5R | **rejected**: -0.0R vs the bot's rules (95% range -0.0 to +0.0R); 342 trades, -0.001R (-0.07 to +0.07) a trade, $+198 |
| 2026-12-22 | shorts-dec | Can the bot also short? | 2024-02-01 to 2026-12-08 | 20,509 | - | none was written down | no edge: $-161, $+255, $-480 against $-262 |
| 2026-12-22 | novolume | Does the volume rule block good trades? | 2024-02-01 to 2026-12-08 | 20,508 | - | none was written down | no, keep the rule: 320 trades, $-2,146 against $-262 |
| 2026-12-22 | levels | Should a buy wait until an old high just above breaks too? | 2024-02-01 to 2026-12-08 | 20,506 | - | none was written down | worse: waiting $-802, skipping $-2,284, against $-262 |
| 2026-12-22 | realtimevol | Does volume without the 16-minute delay buy earlier? | 2024-02-01 to 2026-12-08 | 20,505 | - | none was written down | no: no entry was earlier; bot left as is |
| 2026-12-22 | research-b-variants | Can version B be improved? | 2022-01-01 to 2026-12-08 | 20,481 | - | none was written down | moved to a forward test on new days |
| 2026-12-17 | confirmwick | Does a stop at the next candle's high help those shorts? | 2024-02-01 to 2026-12-08 | 20,480 | - | none was written down | worse: 269 trades, $-9,764 |
| 2026-12-16 | confirm | Does the candle after the breakout tell long from short? | 2024-02-01 to 2026-12-08 | 20,479 | - | none was written down | worse: 269 trades, $-7,823 |
| 2026-12-16 | vix25 | Does skipping days after a VIX close above 25 help? | 2024-02-01 to 2026-12-08 | 20,478 | - | none was written down | no help: 159 trades, $+43 against $+101 |
| 2026-12-15 | or15 | Is the 15-minute opening range high a better trigger? | 2024-02-01 to 2026-12-08 | 20,477 | - | none was written down | worse: 239 trades, $-2,699 against $+101 |
| 2026-12-10 | study-earnings | Does buying after strong earnings pay? | 2017-01-03 to 2026-12-08 | 19,697 | - | none was written down | no edge |
| 2026-12-09 | study-swing | Does a multi-day rule have an edge? | 2017-01-03 to 2026-12-08 | 19,136 | - | none was written down | no edge; 30-stock momentum came close, with a 59% drawdown |
| 2026-12-09 | study-entries | Does another entry signal have an edge? | 2024-02-01 to 2026-12-08 | 2,240 | - | none was written down | no edge |
| 2026-12-09 | study-exits | Do other exit rules make the bot's entries pay? | 2024-02-01 to 2026-12-08 | 0 | - | none was written down | no edge |

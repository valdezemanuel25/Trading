# TJL Shadow strategies handoff

This began as branch `feature/tjl-shadow-strategies`. Merging deploys it, so merge only with Manny's go. The change is confined to the console. No new execution bot, scheduled trigger, broker integration or state writer is needed.

## What the main session will pick up

The fourth navigation item, **Shadow**, displays the three independent forward portfolios B, B14 and B18. The page polls the protected GET /api/shadow endpoint only when this view is selected, including on return from the background. Existing status refreshes continue for the Home warning indicator. The paper controls are hidden in the Shadow view.

The Worker reads one fixed GitHub Contents API document as raw JSON. The repository is Trading-Research, the branch is research/shadow-b-b14-b18 and the path is runs/tjl-backtest/summary.json. The existing private research workflow owns all simulation, entries, exits and scoring inputs. It does not depend on the Windows dashboard.

**Today, live test** comes from a second file, `live.json` on branch research/shadow-live, written every five minutes by `shadow_live/` in Trading-Research. Its signals are 17 to 25 minutes behind. Open positions are marked at the current IEX price with the Worker's existing Alpaca keys (one market data read, no orders). It is shown only on its own day, never enters the score, and a missing or broken file leaves the official results untouched.

The forward-b-1 reader excludes the Dec 22, 2026 rehearsal and short days. A final replaces that date's snapshot. Provisional entries have no exit or P&L. The comparison uses closed rows in ledger order, including fees already in pnl and r. It never pools portfolios or adds the historical backtest. A dash indicates a missing or undefined metric. Drawdown is the maximum peak-to-trough decline in trade order. The session selector shows available simulated entries, initial stops, quantities, exit times, reasons and outcomes. The source omits individual exit leg prices, so the tab makes no fill-price inference. Trade times are converted from exchange time to the viewer's local clock.

## Connection needed before activation

- Keep the existing Cloudflare Access policy. Only authorized console users should see the research data. Review the existing allowlist before granting access to the private research ledger.
- A future authorized rollout needs a separate encrypted Worker secret named `SHADOW_RESEARCH_TOKEN`. Use a fine-grained token scoped only to Trading-Research, with repository Contents read-only. Keep it out of source files, logs, client scripts and plain-text Wrangler variables. Do not broaden the bot's GITHUB_TOKEN. No Actions permission is needed for this route.
- This branch does not set any secrets or change Cloudflare. Leave production settings untouched during review. Deploying or updating a production secret is a separate action. A preview without Access settings should remain locked.
- With no binding the tab reports that research is disconnected (503). A failed GitHub read or invalid ledger gives 502 with a generic message. No fallback to paper results. The last loaded comparison stays marked as outdated after a refresh failure. "Not scored yet" names each full or short session missing from the ledger after 19:30 New York time; weekends and holidays are never named (`HOLIDAYS` in `shadow.js` must match `tjl/sessions.py`, a test compares them).

## Review checks

1. Run `node --test tjl-starter/test/*.test.mjs`. Fixtures are synthetic, with no external network calls. Check the access, isolation, score and scheduling tests.
2. In an authorized test environment, confirm that requests without Access are refused, only GET is supported and successful responses specify no-store. Do not trigger a paper test trade.
3. Compare three scores with the private shadow report. Check that provisional trades disappear when replaced by the final for the same day. Verify the empty setup state, zero-trade sessions and failed-refresh warning. Check the menu, history views and hidden paper controls at phone widths.
4. Keep raw ledgers, authenticated screenshots, research artifacts and credentials out of the site repository. Do not modify either bot or merge from this handoff.

// tjl-starter scan check: one Telegram text when the 9:15 premarket scan never happened.
// The bot can't report a run that never started (Worker and GitHub schedule both failed, a failed test, an expired
// token), so at the 10:25 ET backup start the Worker looks at today's events.jsonl on tjl-state. On a trading day with
// no "plan" event (the 9:15 scan) it texts the user. It only reads; it never starts or changes anything itself.
// Needs TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID (without them it does nothing) and the Alpaca paper keys (market open?).
import { REPO, nyClock } from "./index.js";
import { ALPACA_PAPER, STATE_BRANCH } from "./console.js";
import { telegram } from "./backstop.js";

// Returns {status, text}. status: "off" | "market closed" | "ok" | "missing".
export async function scanCheck(env, now = new Date(), f = fetch) {
  const ny = nyClock(now);
  const out = (status, text) => ({ status, text: `${ny.text} scan check: ${text}` });
  if (!env.TELEGRAM_BOT_TOKEN || !env.TELEGRAM_CHAT_ID) return out("off", "no Telegram settings, nothing checked");
  if (!env.ALPACA_KEY_ID || !env.ALPACA_SECRET_KEY) return out("off", "no Alpaca keys, nothing checked");
  const clock = await f(`${ALPACA_PAPER}/v2/clock`, {
    headers: { "APCA-API-KEY-ID": env.ALPACA_KEY_ID, "APCA-API-SECRET-KEY": env.ALPACA_SECRET_KEY, Accept: "application/json" },
  });
  if (!clock.ok) throw new Error(`scan check: Alpaca clock HTTP ${clock.status}`);
  if (!(await clock.json()).is_open) return out("market closed", "market closed today (holiday), nothing expected");
  const r = await f(`https://api.github.com/repos/${REPO}/contents/runs/tjl-bot/${ny.day}/events.jsonl?ref=${STATE_BRANCH}`, {
    headers: { Accept: "application/vnd.github.raw+json", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "tjl-starter",
      ...(env.GITHUB_TOKEN ? { Authorization: `Bearer ${env.GITHUB_TOKEN}` } : {}) },
  });
  if (r.status !== 404 && !r.ok) throw new Error(`scan check: GitHub events.jsonl HTTP ${r.status}`);
  const events = r.status === 404 ? "" : await r.text();
  if (events.split("\n").some((l) => /"kind":\s*"plan"/.test(l))) return out("ok", "the 9:15 scan ran");
  const why = r.status === 404 ? "no bot state for today on tjl-state" : "today's log has no 9:15 scan";
  await telegram(env, `⚠️ TJL ${ny.text}: the 9:15 scan did not run (${why}). The 10:25 backup start was sent; ` +
    "check GitHub Actions (tjl-bot.yml) if no plan follows.", f);
  return out("missing", `${why}: texted`);
}

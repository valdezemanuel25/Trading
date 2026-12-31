// tjl-starter quiet check: one Telegram text when the bot stops checking in during market hours.
// The bot saves the time of its last 30 s round (day.json "last_tick") and pushes it to tjl-state about every 10
// minutes. If its job dies, hangs or never gets a GitHub machine (2026-12-30: the 14:15 run sat in GitHub's queue with a
// trade open), the bot can't say so itself, so this Worker reads that time from outside. It only reads and texts: it
// never starts a run and never sends an order.
// One text per silence without storing anything: last_tick stands still while the bot is silent, so exactly one check
// is the first to see it older than QUIET_AFTER_MIN; the later checks see that the check before them already did.
// Needs TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID (without them it does nothing) and the Alpaca paper keys.
import { REPO, WORKFLOW, nyClock } from "./index.js";
import { ALPACA_PAPER, STATE_BRANCH } from "./console.js";
import { telegram } from "./backstop.js";

export const QUIET_AFTER_MIN = 25;                       // same limit as "The bot went quiet" on the status page
export const CHECK_MINUTES = [5, 15, 25, 38, 45, 55];    // the minutes START_CRON fires on (a test checks they match)
export const FIRST_CHECK = 9 * 60 + 45, LAST_CHECK = 15 * 60 + 55;   // ET; the first is 30 min after the 9:15 scan
const SCAN_AT = 9 * 60 + 15;

export const quietCheckDue = (ny) => ny.weekday !== "Sat" && ny.weekday !== "Sun" && ny.minutes >= FIRST_CHECK && ny.minutes <= LAST_CHECK;

// Minutes since the check before this one, or null if this is the day's first.
export function sincePrevious(minutes) {
  for (let m = minutes - 1; m >= FIRST_CHECK; m--) if (CHECK_MINUTES.includes(m % 60)) return minutes - m;
  return null;
}

const hm = (m) => `${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;

// What is open and which stop protects it, for the text. Never throws: the warning matters more than this line.
async function holdings(alpaca) {
  try {
    const positions = (await alpaca("/v2/positions")).filter((p) => Number(p.qty) !== 0);
    if (!positions.length) return "No open position.";
    const orders = await alpaca("/v2/orders?status=open&nested=true&limit=100").catch(() => null);
    return positions.map((p) => {
      if (!orders) return `You hold ${p.qty} ${p.symbol} (couldn't read its stop).`;
      const stop = orders.find((o) => o.symbol === p.symbol && o.side === "sell" && /stop/.test(o.type) && o.stop_price);
      return stop ? `You hold ${p.qty} ${p.symbol}, with a stop at the broker at $${Number(stop.stop_price)}.`
        : `You hold ${p.qty} ${p.symbol} and I found NO STOP at the broker. Check it in the Alpaca app.`;
    }).join(" ");
  } catch {
    return "Couldn't read your open positions; check the Alpaca app.";
  }
}

// Returns {status, text}. status: "not due" | "off" | "market closed" | "not running" | "ok" | "already texted" | "quiet".
export async function quietCheck(env, now = new Date(), f = fetch, sleep = (ms) => new Promise((r) => setTimeout(r, ms))) {
  const ny = nyClock(now);
  const out = (status, text) => ({ status, text: `${ny.text} quiet check: ${text}` });
  if (!quietCheckDue(ny)) return out("not due", "outside 9:45-15:55 ET");
  if (!env.TELEGRAM_BOT_TOKEN || !env.TELEGRAM_CHAT_ID) return out("off", "no Telegram settings, nothing checked");
  if (!env.ALPACA_KEY_ID || !env.ALPACA_SECRET_KEY) return out("off", "no Alpaca keys, nothing checked");
  const alpaca = async (path) => {
    const r = await f(ALPACA_PAPER + path, {
      headers: { "APCA-API-KEY-ID": env.ALPACA_KEY_ID, "APCA-API-SECRET-KEY": env.ALPACA_SECRET_KEY, Accept: "application/json" },
    });
    if (!r.ok) throw new Error(`quiet check: Alpaca ${path} HTTP ${r.status}`);
    return r.json();
  };
  const read = async () => {
    const r = await f(`https://api.github.com/repos/${REPO}/contents/runs/tjl-bot/${ny.day}/day.json?ref=${STATE_BRANCH}`, {
      headers: { Accept: "application/vnd.github.raw+json", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "tjl-starter",
        ...(env.GITHUB_TOKEN ? { Authorization: `Bearer ${env.GITHUB_TOKEN}` } : {}) },
    });
    if (r.status === 404) return null;
    if (!r.ok) throw new Error(`quiet check: GitHub day.json HTTP ${r.status}`);
    return JSON.parse(await r.text());
  };
  // Only one check sends the text, so a failed read is tried again.
  const twice = async (fn) => { try { return await fn(); } catch { await sleep(3000); return fn(); } };

  if (!(await twice(() => alpaca("/v2/clock"))).is_open) return out("market closed", "market closed, nothing expected");
  const day = await twice(read);
  if (!day || !day.plan_done) return out("not running", "no 9:15 scan today (the 10:25 scan check covers that)");
  if (day.eod_done) return out("not running", "the bot has finished its day");
  // No round saved yet: count from the 9:15 scan.
  const age = day.last_tick ? Math.floor((now.getTime() - new Date(day.last_tick).getTime()) / 60000) : ny.minutes - SCAN_AT;
  if (age <= QUIET_AFTER_MIN) return out("ok", `last check-in ${age} min ago`);
  const gap = sincePrevious(ny.minutes);
  if (gap !== null && age - gap > QUIET_AFTER_MIN) return out("already texted", `still silent, ${age} min`);
  const at = day.last_tick ? nyClock(new Date(day.last_tick)).text.slice(11) : `${hm(SCAN_AT)} ET (the scan)`;
  await telegram(env, `⚠️ TJL ${ny.text}: the bot went quiet. Last check-in ${at}, ${age} minutes ago. ${await holdings(alpaca)} ` +
    `Until it is back, it buys nothing and takes no profits. Runs: https://github.com/${REPO}/actions/workflows/${WORKFLOW}`, f);
  return out("quiet", `silent for ${age} min: texted`);
}

// tjl-starter: a Cloudflare Worker whose cron triggers start the GitHub Actions workflow tjl-bot.yml on time.
// GitHub's own schedule for this repo ran hours late (Nov 27-30, 2026), so the bot missed its 9:15 scan.
// Cloudflare crons are UTC only. One cron line (START_CRON) covers all three start slots in both summer and winter time;
// it fires 54 times a weekday and the Worker starts the workflow only when the fire's scheduled time is exactly a slot
// on the New York clock (3 starts a weekday). The fires in market hours also check that the bot is still alive
// (src/quietcheck.js). The backstop keeps its own cron line (BACKSTOP_CRON).
// A start at the wrong time is harmless anyway: the bot decides by the ET clock, and the workflow's
// concurrency group runs one job at a time.
//
// Secret: GITHUB_TOKEN = fine-grained token, repository valdezemanuel25/Trading only, permissions "Actions: Read and write"
// (starts) and "Contents: Read and write" (the console's pause / resume file on tjl-state).
// The console (src/console.js, src/page.js) also needs ALPACA_KEY_ID / ALPACA_SECRET_KEY (paper, read only use)
// and the Cloudflare Access settings ACCESS_TEAM_DOMAIN / ACCESS_AUD (docs/tjl-bot.md, "Live console").
// The 15:52 ET close-all backstop (src/backstop.js) uses the same Alpaca paper keys to sell; BACKSTOP_OFF=1 disables it.

import { verifyAccess, buildStatus, buildHistory, buildCharts, act } from "./console.js";
import { PAGE } from "./page.js";
import { readShadow } from "./shadow.js";
import { backstop, backstopDue, BACKSTOP_ET, CLOSE_WINDOW_MIN, telegram } from "./backstop.js";
import { scanCheck } from "./scancheck.js";
import { quietCheck } from "./quietcheck.js";

export const REPO = "valdezemanuel25/Trading";
export const WORKFLOW = "tjl-bot.yml";
export const REF = "main";

// ET start slots (minutes after midnight): 8:38 main start (scan at 9:15), 10:25 backup, 14:15 afternoon hand-over.
export const SLOTS = [
  { name: "morning", et: 8 * 60 + 38 },
  { name: "backup", et: 10 * 60 + 25 },
  { name: "afternoon", et: 14 * 60 + 15 },
];

// The two cron lines in wrangler.toml (a test checks they match). Cloudflare's free plan allows 5 crons per account;
// tjl-starter uses 2. START_CRON's UTC minutes x hours hold every slot in EDT (UTC-4) and EST (UTC-5):
// 8:38 = 12:38/13:38, 10:25 = 14:25/15:25, 14:15 = 18:15/19:15 UTC. The other fires start nothing;
// those from 9:45 to 15:55 ET run the quiet check (its CHECK_MINUTES are this line's minutes).
export const START_CRON = "5,15,25,38,45,55 12-20 * * MON-FRI";
export const BACKSTOP_CRON = "52 16,17,19,20 * * MON-FRI";

export function nyClock(date) {
  const parts = Object.fromEntries(
    new Intl.DateTimeFormat("en-US", {
      timeZone: "America/New_York", hourCycle: "h23", weekday: "short",
      year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit",
    }).formatToParts(date).map((p) => [p.type, p.value]),
  );
  return {
    day: `${parts.year}-${parts.month}-${parts.day}`,
    weekday: parts.weekday,
    minutes: Number(parts.hour) * 60 + Number(parts.minute),
    text: `${parts.year}-${parts.month}-${parts.day} ${parts.hour}:${parts.minute} ET`,
  };
}

// The slot this moment is, or null (a non-slot fire of START_CRON, a weekend). Exact minute on the New York clock:
// Cloudflare's scheduledTime is the time the fire was scheduled for, not when it ran, so a late run still matches,
// and the extra fires of the shared cron line (8:25, 8:15, 10:38 ...) can never start a second run.
export function slotFor(date) {
  const ny = nyClock(date);
  if (ny.weekday === "Sat" || ny.weekday === "Sun") return null;
  return SLOTS.find((s) => ny.minutes === s.et) || null;
}

export async function dispatch(token, fetchImpl = fetch) {
  const res = await fetchImpl(`https://api.github.com/repos/${REPO}/actions/workflows/${WORKFLOW}/dispatches`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
      "User-Agent": "tjl-starter",
    },
    body: JSON.stringify({ ref: REF }),
  });
  if (res.status !== 204) {
    const body = (await res.text()).slice(0, 300);
    throw new Error(`GitHub dispatch failed: HTTP ${res.status} ${body}`);
  }
}

// cron = the cron line that fired (event.cron). The start line never runs the backstop (its 15:38 EDT fire is within
// the backstop's 20-minute window) and the backstop line never starts the workflow. Without a cron (tests, manual
// calls) the time alone decides, as before.
async function run(when, env, fetchImpl = fetch, sleep, cron) {
  const ny = nyClock(when);
  if (cron !== START_CRON && (cron === BACKSTOP_CRON || backstopDue(when))) {
    // 12:52 / 15:52 ET line: the close-all backstop (src/backstop.js), never a workflow start
    if (!backstopDue(when)) {
      console.log(`${ny.text}: backstop line, not a backstop time (other DST line or weekend), nothing to do`);
      return "skipped";
    }
    const r = await backstop(env, when, fetchImpl, sleep);
    console.log(r.text);
    return `backstop ${r.status}`;
  }
  const slot = slotFor(when);
  if (!slot) {
    await logQuiet(when, env, fetchImpl, sleep);
    return "skipped";
  }
  try {
    if (!env.GITHUB_TOKEN) throw new Error("GITHUB_TOKEN secret is not set");
    await dispatch(env.GITHUB_TOKEN, fetchImpl);
  } catch (e) {
    await textFailedStart(ny, slot, e, env, fetchImpl);
    await logQuiet(when, env, fetchImpl, sleep);
    throw e;
  }
  console.log(`${ny.text}: started ${WORKFLOW} on ${REF} (${slot.name} slot)`);
  if (slot.name === "backup") {   // 10:25 ET: text the user if the 9:15 scan never happened (src/scancheck.js)
    try {
      console.log((await scanCheck(env, when, fetchImpl)).text);
    } catch (e) {
      console.log(`${ny.text} scan check failed: ${e.message}`);
    }
  }
  await logQuiet(when, env, fetchImpl, sleep);
  return `started ${slot.name}`;
}

// A start GitHub refused (expired token, outage) is texted at once: the bot isn't running, so it can't say so itself,
// and the scan and quiet checks read GitHub with the same token.
async function textFailedStart(ny, slot, e, env, fetchImpl) {
  if (!env.TELEGRAM_BOT_TOKEN || !env.TELEGRAM_CHAT_ID) return;
  const why = /HTTP 401/.test(e.message) ? "GitHub refused the token (expired or wrong)" : e.message.slice(0, 200);
  try {
    await telegram(env, `❌ TJL ${ny.text}: the ${slot.name} start failed, the bot was not started. ${why}. ` +
      "Start it by hand: GitHub > Actions > tjl-bot > Run workflow, mode auto.", fetchImpl);
  } catch (err) {
    console.log(`${ny.text} failed-start text not sent: ${err.message}`);
  }
}

// Text the user if the bot stopped checking in (src/quietcheck.js). A failed check never fails a start.
async function logQuiet(when, env, fetchImpl, sleep) {
  try {
    console.log((await quietCheck(env, when, fetchImpl, sleep)).text);
  } catch (e) {
    console.log(`${nyClock(when).text} quiet check failed: ${e.message}`);
  }
}

// Token check that can never start a run: ask GitHub to dispatch the workflow on a branch that doesn't exist.
// GitHub checks the token before the ref, so 422 "No ref found" means the token is valid and has Actions: write.
export const CHECK_REF = "tjl-starter-token-check-no-such-branch";

export async function checkToken(token, fetchImpl = fetch) {
  if (!token) return { ok: false, text: "FAIL: GITHUB_TOKEN secret is not set on this Worker" };
  const res = await fetchImpl(`https://api.github.com/repos/${REPO}/actions/workflows/${WORKFLOW}/dispatches`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
      "User-Agent": "tjl-starter",
    },
    body: JSON.stringify({ ref: CHECK_REF }),
  });
  const body = (await res.text()).slice(0, 200);
  if (res.status === 422) return { ok: true, text: "OK: token is valid and can start tjl-bot.yml (Actions: write). No run was started." };
  if (res.status === 401) return { ok: false, text: `FAIL: GitHub rejected the token (HTTP 401, bad or expired). ${body}` };
  if (res.status === 403 || res.status === 404)
    return { ok: false, text: `FAIL: token can't start workflows in ${REPO} (HTTP ${res.status}): check repository access and Actions: Read and write. ${body}` };
  if (res.status === 204) return { ok: true, text: `OK, but GitHub accepted a dispatch on ${CHECK_REF}; delete that branch if it exists.` };
  return { ok: false, text: `UNKNOWN: HTTP ${res.status} ${body}` };
}

const json = (data, status = 200) =>
  new Response(JSON.stringify(data), { status, headers: { "content-type": "application/json", "cache-control": "no-store" } });
const text = (body, status = 200) => new Response(body + "\n", { status, headers: { "content-type": "text/plain", "cache-control": "no-store" } });

let statusCache = { at: 0, data: null };
const STATUS_TTL_MS = 30000; // the page polls every minute; GitHub and Alpaca see at most two reads a minute

async function cachedStatus(env, fetchImpl) {
  const now = Date.now();
  if (!statusCache.data || now - statusCache.at > STATUS_TTL_MS) statusCache = { at: now, data: await buildStatus(env, new Date(), fetchImpl) };
  return statusCache.data;
}

// Routes. /check and /slot are open and never start anything. Everything else (the console page, its data and its
// buttons) needs Cloudflare Access; POSTs also need the page's own header, so another site can't press a button.
export async function handle(request, env, fetchImpl = fetch) {
  const url = new URL(request.url);
  if (url.pathname === "/check") {
    const r = await checkToken(env.GITHUB_TOKEN, fetchImpl);
    return text(r.text, r.ok ? 200 : 500);
  }
  if (url.pathname === "/slot") {
    const now = new Date();
    const slot = slotFor(now);
    return text(`tjl-starter: ${nyClock(now).text}; slot now: ${slot ? slot.name : "none"}; ` +
      `slots ET: ${SLOTS.map((s) => `${s.name} ${Math.floor(s.et / 60)}:${String(s.et % 60).padStart(2, "0")}`).join(", ")}; ` +
      `close-all backstop ET: ${BACKSTOP_ET.map((m) => `${Math.floor(m / 60)}:${String(m % 60).padStart(2, "0")}`).join(", ")} (acts only in the last ${CLOSE_WINDOW_MIN} min before the close)`);
  }
  const auth = await verifyAccess(request, env, fetchImpl);
  if (!auth.ok) return text(auth.why, auth.status);
  if (request.method === "GET" && url.pathname === "/") {
    return new Response(PAGE, { headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store" } });
  }
  if (request.method === "GET" && url.pathname === "/api/status") return json(await cachedStatus(env, fetchImpl));
  if (request.method === "GET" && url.pathname === "/api/shadow") {
    if (!env.SHADOW_RESEARCH_TOKEN) return json({ message: "Shadow source not connected" }, 503);
    try {
      return json(await readShadow(env.SHADOW_RESEARCH_TOKEN, fetchImpl, new Date(), { id: env.ALPACA_KEY_ID, secret: env.ALPACA_SECRET_KEY }));
    } catch {
      // Never relay upstream response bodies, errors or credentials to the browser.
      return json({ message: "Shadow results unavailable" }, 502);
    }
  }
  if (request.method === "GET" && url.pathname === "/api/history") {
    const before = url.searchParams.get("before");
    if (before && !/^\d{4}-\d{2}-\d{2}$/.test(before)) return json({ message: "Bad date" }, 400);
    try {
      return json(await buildHistory(env, before, new Date(), fetchImpl));
    } catch (e) {
      return json({ message: e.message }, 502);
    }
  }
  if (request.method === "GET" && url.pathname === "/api/charts") {
    const date = url.searchParams.get("date") || "";
    if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) return json({ message: "Bad date" }, 400);
    try {
      return json(await buildCharts(env, date, new Date(), fetchImpl));
    } catch (e) {
      return json({ message: e.message }, 502);
    }
  }
  const m = url.pathname.match(/^\/api\/(pause|resume|run)$/);
  if (m && request.method === "POST") {
    const origin = request.headers.get("Origin");
    if (request.headers.get("X-Console") !== "1" || (origin && origin !== url.origin)) return json({ ok: false, message: "Refused: request did not come from the console page." }, 403);
    try {
      const message = await act(m[1], env, new Date(), fetchImpl);
      statusCache = { at: 0, data: null };
      console.log(`console ${m[1]} by ${auth.email}: ${message}`);
      return json({ ok: true, message });
    } catch (e) {
      console.log(`console ${m[1]} by ${auth.email} failed: ${e.message}`);
      return json({ ok: false, message: e.message }, 502);
    }
  }
  return text("Not found", 404);
}

export default {
  async scheduled(event, env, ctx) {
    ctx.waitUntil(run(new Date(event.scheduledTime), env, fetch, undefined, event.cron));
  },
  fetch: (request, env) => handle(request, env),
  _run: run,
};

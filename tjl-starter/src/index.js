// tjl-starter: a Cloudflare Worker whose cron triggers start the GitHub Actions workflow tjl-bot.yml on time.
// GitHub's own schedule for this repo ran hours late (Nov 27-30, 2026), so the bot missed its 9:15 scan.
// Cloudflare crons are UTC only, so each slot has two cron lines (summer and winter time, like the workflow);
// the Worker checks the New York clock and starts the workflow only from the line that matches.
// A start at the wrong time is harmless anyway: the bot decides by the ET clock, and the workflow's
// concurrency group runs one job at a time.
//
// Secret: GITHUB_TOKEN = fine-grained token, repository valdezemanuel25/Trading only, permission "Actions: write".

export const REPO = "valdezemanuel25/Trading";
export const WORKFLOW = "tjl-bot.yml";
export const REF = "main";

// ET start slots (minutes after midnight): 8:38 main start (scan at 9:15), 10:25 backup, 14:15 afternoon hand-over.
export const SLOTS = [
  { name: "morning", et: 8 * 60 + 38 },
  { name: "backup", et: 10 * 60 + 25 },
  { name: "afternoon", et: 14 * 60 + 15 },
];
export const TOLERANCE_MIN = 20; // a Cloudflare cron fires within seconds; 20 min still tells EDT from EST (60 min apart)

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

// The slot this moment belongs to, or null (the other DST line, a weekend, or a stray fire).
export function slotFor(date) {
  const ny = nyClock(date);
  if (ny.weekday === "Sat" || ny.weekday === "Sun") return null;
  return SLOTS.find((s) => Math.abs(ny.minutes - s.et) <= TOLERANCE_MIN) || null;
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

async function run(when, env, fetchImpl) {
  const ny = nyClock(when);
  const slot = slotFor(when);
  if (!slot) {
    console.log(`${ny.text}: not a start slot (other DST line or weekend), nothing to do`);
    return "skipped";
  }
  if (!env.GITHUB_TOKEN) throw new Error("GITHUB_TOKEN secret is not set");
  await dispatch(env.GITHUB_TOKEN, fetchImpl);
  console.log(`${ny.text}: started ${WORKFLOW} on ${REF} (${slot.name} slot)`);
  return `started ${slot.name}`;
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

export default {
  async scheduled(event, env, ctx) {
    ctx.waitUntil(run(new Date(event.scheduledTime), env));
  },
  // Status page: says which slot "now" is. /check tests the token without starting a run. Neither starts anything.
  async fetch(request, env) {
    if (new URL(request.url).pathname === "/check") {
      const r = await checkToken(env.GITHUB_TOKEN);
      return new Response(r.text + "\n", { status: r.ok ? 200 : 500, headers: { "content-type": "text/plain" } });
    }
    const now = new Date();
    const slot = slotFor(now);
    return new Response(
      `tjl-starter: ${nyClock(now).text}; slot now: ${slot ? slot.name : "none"}; ` +
        `slots ET: ${SLOTS.map((s) => `${s.name} ${Math.floor(s.et / 60)}:${String(s.et % 60).padStart(2, "0")}`).join(", ")}\n`,
      { headers: { "content-type": "text/plain" } },
    );
  },
  _run: run,
};

// Consolidated start cron (2026-12): one Cloudflare cron line for the three start slots, one for the backstop.
// These tests expand the real wrangler.toml cron lines into every UTC fire from 2026 to 2028 (winter, summer and every
// DST change) and run each fire through the Worker's own scheduled path, counting workflow starts.
import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import worker, { START_CRON, BACKSTOP_CRON, nyClock } from "../src/index.js";

const toml = await readFile(new URL("../wrangler.toml", import.meta.url), "utf8");
const CRONS = JSON.parse(toml.match(/^crons\s*=\s*(\[.*\])\s*$/m)[1]);
const CF_DAYS = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"];

// Minimal expander for the forms used here: lists, ranges, single values; day names (Cloudflare style).
function field(f, lo, hi, names) {
  if (f === "*") return Array.from({ length: hi - lo + 1 }, (_, i) => lo + i);
  const v = (x) => (names && names.includes(x.toUpperCase()) ? names.indexOf(x.toUpperCase()) : Number(x));
  return f.split(",").flatMap((part) => {
    const [a, b] = part.split("-");
    const out = [];
    for (let i = v(a); i <= v(b ?? a); i++) out.push(i);
    return out;
  });
}

// Every fire of `cron` on UTC dates [from, to).
function fires(cron, from, to) {
  const [m, h, dom, mon, dow] = cron.split(/\s+/);
  assert.equal(dom, "*"); assert.equal(mon, "*");
  const mins = field(m, 0, 59), hours = field(h, 0, 23), days = new Set(field(dow, 0, 6, CF_DAYS));
  const out = [];
  for (let d = new Date(from); d < to; d = new Date(d.getTime() + 86400000)) {
    if (!days.has(d.getUTCDay())) continue;
    for (const hh of hours) for (const mm of mins) out.push(new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate(), hh, mm)));
  }
  return out;
}

// Runs fires through the scheduled handler (event.scheduledTime + event.cron), returns the starts it made.
async function simulate(cron, from, to) {
  const starts = [];
  let current;
  const fetchStub = async (url) => {
    if (!String(url).endsWith("/actions/workflows/tjl-bot.yml/dispatches")) throw new Error(`unexpected call ${url}`);
    starts.push(current);
    return new Response(null, { status: 204 });
  };
  const env = { GITHUB_TOKEN: "t", BACKSTOP_OFF: "1" };   // backstop runs, but switched off: it calls nothing
  const results = {};
  for (const when of fires(cron, from, to)) {
    current = when;
    const r = await worker._run(when, env, fetchStub, async () => {}, cron);
    results[r] = (results[r] || 0) + 1;
  }
  return { starts, results };
}

const FROM = new Date("2026-01-01T00:00:00Z"), TO = new Date("2029-01-01T00:00:00Z");

test("wrangler.toml has exactly the two cron lines the Worker routes on", () => {
  assert.deepEqual(CRONS, [START_CRON, BACKSTOP_CRON]);
});

test("start line: exactly 3 starts every weekday (8:38, 10:25, 14:15 ET), none on weekends, 2026-2028", async () => {
  const { starts, results } = await simulate(START_CRON, FROM, TO);
  const byDay = new Map();
  for (const s of starts) {
    const ny = nyClock(s);
    if (!byDay.has(ny.day)) byDay.set(ny.day, []);
    byDay.get(ny.day).push(ny);
  }
  let weekdays = 0;
  for (let d = new Date(FROM); d < TO; d = new Date(d.getTime() + 86400000)) {
    const ny = nyClock(new Date(d.getTime() + 15 * 3600000));      // 15:00 UTC is the same NY date
    const got = (byDay.get(ny.day) || []).map((x) => x.minutes);
    if (ny.weekday === "Sat" || ny.weekday === "Sun") { assert.deepEqual(got, [], `${ny.day} weekend`); continue; }
    weekdays++;
    assert.deepEqual(got, [8 * 60 + 38, 10 * 60 + 25, 14 * 60 + 15], `${ny.day} ${ny.weekday}`);
  }
  assert.equal(starts.length, 3 * weekdays);
  assert.equal(results["started morning"], weekdays);
  assert.equal(results["started backup"], weekdays);
  assert.equal(results["started afternoon"], weekdays);
  assert.equal(results.skipped, 51 * weekdays);               // 54 fires a weekday, 51 start nothing
  assert.equal(Object.keys(results).some((k) => k.startsWith("backstop")), false, "start line ran the backstop");
});

test("DST change weeks: Friday before and Monday after each switch get the same three ET starts", async () => {
  for (const [fri, mon] of [["2026-03-06", "2026-03-09"], ["2026-10-30", "2026-11-02"], ["2027-03-12", "2027-03-15"], ["2027-11-05", "2027-11-08"]]) {
    for (const day of [fri, mon]) {
      const from = new Date(`${day}T00:00:00Z`), to = new Date(from.getTime() + 86400000);
      const { starts } = await simulate(START_CRON, from, to);
      assert.deepEqual(starts.map((s) => nyClock(s).text.slice(11)), ["08:38 ET", "10:25 ET", "14:15 ET"], day);
    }
  }
  // UTC instants differ by one hour across the switch.
  const { starts: w } = await simulate(START_CRON, new Date("2026-03-06T00:00:00Z"), new Date("2026-03-07T00:00:00Z"));
  const { starts: s } = await simulate(START_CRON, new Date("2026-03-09T00:00:00Z"), new Date("2026-03-10T00:00:00Z"));
  assert.deepEqual(w.map((x) => x.toISOString().slice(11, 16)), ["13:38", "15:25", "19:15"]);   // EST
  assert.deepEqual(s.map((x) => x.toISOString().slice(11, 16)), ["12:38", "14:25", "18:15"]);   // EDT
});

test("the nearby fires of the shared line never start: 8:15, 8:25, 10:15, 10:38, 14:25, 14:38 ...", async () => {
  const calls = [];
  const f = async (url) => { calls.push(url); return new Response(null, { status: 204 }); };
  for (const iso of ["2027-06-01T12:15:00Z", "2027-06-01T12:25:00Z", "2027-06-01T14:15:00Z", "2027-06-01T14:38:00Z",
    "2027-06-01T18:25:00Z", "2027-06-01T18:38:00Z", "2027-06-01T19:38:00Z", "2026-12-01T13:15:00Z", "2026-12-01T13:25:00Z",
    "2026-12-01T15:15:00Z", "2026-12-01T15:38:00Z", "2026-12-01T19:25:00Z", "2026-12-01T19:38:00Z"]) {
    assert.equal(await worker._run(new Date(iso), { GITHUB_TOKEN: "t" }, f, async () => {}, START_CRON), "skipped", iso);
  }
  assert.equal(calls.length, 0);
});

test("start line at 15:38 EDT (within the backstop's 20-min window) never runs the backstop", async () => {
  const calls = [];
  const f = async (url) => { calls.push(url); return new Response("{}", { status: 200 }); };
  const r = await worker._run(new Date("2027-06-01T19:38:00Z"), { GITHUB_TOKEN: "t", ALPACA_KEY_ID: "k", ALPACA_SECRET_KEY: "s" }, f, async () => {}, START_CRON);
  assert.equal(r, "skipped");
  assert.equal(calls.length, 0);
});

test("backstop line: never starts the workflow, runs the backstop only at 12:52 / 15:52 ET, 2026-2028", async () => {
  const { starts, results } = await simulate(BACKSTOP_CRON, FROM, TO);
  assert.equal(starts.length, 0);
  const weekdays = fires(BACKSTOP_CRON, FROM, TO).length / 4;
  assert.equal(results["backstop off"], 2 * weekdays);        // 12:52 and 15:52 ET each weekday
  assert.equal(results.skipped, 2 * weekdays);                // the other DST line
});

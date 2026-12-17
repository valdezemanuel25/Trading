// node --test tjl-starter/test/*.test.mjs   (give the files: Node 22 doesn't take the folder)
import test from "node:test";
import assert from "node:assert/strict";
import worker, { slotFor, nyClock, checkToken, CHECK_REF } from "../src/index.js";

test("token check dispatches only on a branch that doesn't exist and reads the answer", async () => {
  let sent;
  const reply = (status, text = "") => async (url, init) => { sent = JSON.parse(init.body); return new Response(text, { status }); };
  const ok = await checkToken("t", reply(422, '{"message":"No ref found"}'));
  assert.equal(ok.ok, true);
  assert.equal(sent.ref, CHECK_REF);
  assert.match((await checkToken("t", reply(401))).text, /HTTP 401/);
  assert.match((await checkToken("t", reply(403))).text, /Actions: Read and write/);
  assert.match((await checkToken("", reply(422))).text, /not set/);
});

test("fetch: /check runs the check, /slot only shows the clock", async () => {
  const realFetch = globalThis.fetch;
  globalThis.fetch = async () => new Response("", { status: 422 });
  try {
    const r = await worker.fetch(new Request("https://x.workers.dev/check"), { GITHUB_TOKEN: "t" });
    assert.equal(r.status, 200);
    assert.match(await r.text(), /^OK/);
    const s = await worker.fetch(new Request("https://x.workers.dev/slot"), {});
    assert.match(await s.text(), /^tjl-starter:/);
  } finally {
    globalThis.fetch = realFetch;
  }
});

const at = (iso) => new Date(iso);

test("winter (EST, UTC-5): only the matching cron line starts", () => {
  assert.equal(slotFor(at("2026-12-01T13:38:00Z")).name, "morning");   // 8:38 ET
  assert.equal(slotFor(at("2026-12-01T12:38:00Z")), null);             // 7:38 ET, summer line
  assert.equal(slotFor(at("2026-12-01T15:25:00Z")).name, "backup");    // 10:25 ET
  assert.equal(slotFor(at("2026-12-01T14:25:00Z")), null);             // 9:25 ET
  assert.equal(slotFor(at("2026-12-01T19:15:00Z")).name, "afternoon"); // 14:15 ET
  assert.equal(slotFor(at("2026-12-01T18:15:00Z")), null);             // 13:15 ET
});

test("summer (EDT, UTC-4): the other line starts", () => {
  assert.equal(slotFor(at("2027-06-01T12:38:00Z")).name, "morning");
  assert.equal(slotFor(at("2027-06-01T13:38:00Z")), null);
  assert.equal(slotFor(at("2027-06-01T18:15:00Z")).name, "afternoon");
});

test("only the exact slot minute counts (scheduledTime is the planned time); weekends never", () => {
  assert.equal(slotFor(at("2026-12-01T13:38:00Z")).name, "morning");
  assert.equal(slotFor(at("2026-12-01T13:38:59Z")).name, "morning"); // seconds don't matter
  assert.equal(slotFor(at("2026-12-01T13:39:00Z")), null);
  assert.equal(slotFor(at("2026-12-01T13:25:00Z")), null);           // 8:25 ET, a fire of the shared cron line
  assert.equal(slotFor(at("2026-12-05T13:38:00Z")), null);           // Saturday
});

test("nyClock", () => {
  assert.equal(nyClock(at("2026-12-01T13:38:00Z")).text, "2026-12-01 08:38 ET");
});

test("dispatch call: POST to the workflow with ref main; errors surface", async () => {
  const calls = [];
  const ok = async (url, init) => { calls.push([url, init]); return new Response(null, { status: 204 }); };
  const r = await worker._run(at("2026-12-01T13:38:00Z"), { GITHUB_TOKEN: "t" }, ok);
  assert.equal(r, "started morning");
  assert.equal(calls[0][0], "https://api.github.com/repos/valdezemanuel25/Trading/actions/workflows/tjl-bot.yml/dispatches");
  assert.equal(calls[0][1].method, "POST");
  assert.deepEqual(JSON.parse(calls[0][1].body), { ref: "main" });
  assert.equal(await worker._run(at("2026-12-01T12:38:00Z"), { GITHUB_TOKEN: "t" }, ok), "skipped");
  assert.equal(calls.length, 1);
  const bad = async () => new Response("Bad credentials", { status: 401 });
  await assert.rejects(worker._run(at("2026-12-01T13:38:00Z"), { GITHUB_TOKEN: "t" }, bad), /HTTP 401/);
  await assert.rejects(worker._run(at("2026-12-01T13:38:00Z"), {}, ok), /GITHUB_TOKEN/);
});

// Cloudflare numbers cron weekdays 1 = Sunday ... 7 = Saturday (Quartz style), unlike GitHub and Unix cron where
// 1 = Monday. "1-5" on Cloudflare is Sunday-Thursday, so Friday would get no start. Read the deployed config.
const CF_DAYS = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"];
function cloudflareDays(field) {
  const idx = (x) => (/^\d+$/.test(x) ? Number(x) - 1 : CF_DAYS.indexOf(x.toUpperCase()));
  if (field === "*") return new Set(CF_DAYS);
  const out = new Set();
  for (const part of field.split(",")) {
    const [a, b] = part.split("-");
    for (let i = idx(a); i <= idx(b ?? a); i++) out.add(CF_DAYS[i]);
  }
  return out;
}

test("wrangler.toml: every start cron fires Monday to Friday (Cloudflare day numbering)", async () => {
  const { readFile } = await import("node:fs/promises");
  const toml = await readFile(new URL("../wrangler.toml", import.meta.url), "utf8");
  const crons = JSON.parse(toml.match(/^crons\s*=\s*(\[.*\])\s*$/m)[1]);
  assert.equal(crons.length, 2);
  for (const c of crons) {
    const days = [...cloudflareDays(c.split(/\s+/)[4])].sort();
    assert.deepEqual(days, ["FRI", "MON", "THU", "TUE", "WED"], `cron "${c}" fires on ${days.join(",")}`);
  }
});

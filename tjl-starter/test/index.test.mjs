// node --test tjl-starter/test
import test from "node:test";
import assert from "node:assert/strict";
import worker, { slotFor, nyClock } from "../src/index.js";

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

test("a fire a few minutes late still counts; weekends never", () => {
  assert.equal(slotFor(at("2026-12-01T13:50:00Z")).name, "morning");
  assert.equal(slotFor(at("2026-12-05T13:38:00Z")), null); // Saturday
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

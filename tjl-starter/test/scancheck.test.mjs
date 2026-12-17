// node --test tjl-starter/test/*.test.mjs
import test from "node:test";
import assert from "node:assert/strict";
import worker from "../src/index.js";
import { scanCheck } from "../src/scancheck.js";

const BACKUP = new Date("2026-12-17T15:25:00Z");   // 10:25 ET (EST)
const ENV = { GITHUB_TOKEN: "t", ALPACA_KEY_ID: "k", ALPACA_SECRET_KEY: "s", TELEGRAM_BOT_TOKEN: "b", TELEGRAM_CHAT_ID: "c" };
const PLAN = '{"ts": "2026-12-17T09:15:11-05:00", "kind": "plan", "final": []}\n{"kind": "heartbeat"}\n';

function world({ open = true, events = PLAN, ghStatus = 200 } = {}) {
  const w = { calls: [], texts: [] };
  w.fetch = async (url, init = {}) => {
    const u = new URL(url);
    w.calls.push(`${init.method || "GET"} ${u.host}${u.pathname}`);
    if (u.host === "paper-api.alpaca.markets") return new Response(JSON.stringify({ is_open: open }), { status: 200 });
    if (u.host === "api.telegram.org") { w.texts.push(JSON.parse(init.body).text); return new Response("{}", { status: 200 }); }
    if (u.pathname.endsWith("/dispatches")) return new Response(null, { status: 204 });
    if (u.pathname.endsWith("/2026-12-17/events.jsonl")) return new Response(ghStatus === 200 ? events : "no", { status: ghStatus });
    throw new Error(`unexpected ${url}`);
  };
  return w;
}

test("scan check: the 9:15 plan is there, no text", async () => {
  const w = world();
  assert.equal((await scanCheck(ENV, BACKUP, w.fetch)).status, "ok");
  assert.equal(w.texts.length, 0);
});

test("scan check: no plan event or no state for today texts the user", async () => {
  for (const w of [world({ events: '{"kind": "heartbeat"}\n' }), world({ ghStatus: 404 })]) {
    assert.equal((await scanCheck(ENV, BACKUP, w.fetch)).status, "missing");
    assert.equal(w.texts.length, 1);
    assert.match(w.texts[0], /9:15 scan did not run/);
  }
});

test("scan check: holiday or no Telegram settings, nothing read or sent", async () => {
  const w = world({ open: false, ghStatus: 404 });
  assert.equal((await scanCheck(ENV, BACKUP, w.fetch)).status, "market closed");
  assert.equal(w.texts.length, 0);
  const w2 = world({ ghStatus: 404 });
  assert.equal((await scanCheck({ ...ENV, TELEGRAM_BOT_TOKEN: "" }, BACKUP, w2.fetch)).status, "off");
  assert.equal(w2.calls.length, 0);
});

test("the 10:25 backup start runs the scan check after the dispatch; other slots don't", async () => {
  const w = world({ ghStatus: 404 });
  assert.equal(await worker._run(BACKUP, ENV, w.fetch), "started backup");
  assert.ok(w.calls[0].endsWith("/dispatches"));
  assert.equal(w.texts.length, 1);
  const w2 = world({ ghStatus: 404 });
  assert.equal(await worker._run(new Date("2026-12-17T13:38:00Z"), ENV, w2.fetch), "started morning");
  assert.equal(w2.texts.length, 0);
  const w3 = world({ ghStatus: 500 });   // a failed check never fails the start
  assert.equal(await worker._run(BACKUP, ENV, w3.fetch), "started backup");
});

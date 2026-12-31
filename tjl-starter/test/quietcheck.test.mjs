// node --test tjl-starter/test/*.test.mjs
import test from "node:test";
import assert from "node:assert/strict";
import worker, { START_CRON } from "../src/index.js";
import { quietCheck, CHECK_MINUTES } from "../src/quietcheck.js";

const ENV = { GITHUB_TOKEN: "t", ALPACA_KEY_ID: "k", ALPACA_SECRET_KEY: "s", TELEGRAM_BOT_TOKEN: "b", TELEGRAM_CHAT_ID: "c" };
const at = (hhmm) => new Date(`2026-12-30T${hhmm}:00-05:00`);
const DAY = { plan_done: true, eod_done: false, last_tick: "2026-12-30T14:14:36-05:00" };
const BB = [{ symbol: "BB", qty: "132" }];
const STOP = [{ symbol: "BB", side: "sell", type: "stop", stop_price: "13.39" }];

function world({ open = true, day = DAY, dayStatus = [], positions = BB, orders = STOP, brokerFails = false } = {}) {
  const w = { calls: [], texts: [] };
  const json = (x, status = 200) => new Response(JSON.stringify(x), { status });
  w.fetch = async (url, init = {}) => {
    const u = new URL(url);
    w.calls.push(`${init.method || "GET"} ${u.host}${u.pathname}`);
    if (u.host === "api.telegram.org") { w.texts.push(JSON.parse(init.body).text); return json({}); }
    if (u.pathname === "/v2/clock") return json({ is_open: open });
    if (u.pathname === "/v2/positions") return brokerFails ? json({}, 500) : json(positions);
    if (u.pathname === "/v2/orders") return json(orders);
    if (u.pathname.endsWith("/dispatches")) return new Response(null, { status: 204 });
    if (u.pathname.endsWith("/2026-12-30/day.json")) {
      const s = dayStatus.shift() || 200;
      return s === 200 ? json(day) : new Response("no", { status: s });
    }
    if (u.pathname.endsWith("/events.jsonl")) return new Response('{"kind": "plan"}');   // the 10:25 scan check is happy
    return new Response("", { status: 404 });
  };
  return w;
}
const check = (w, t, env = ENV) => quietCheck(env, at(t), w.fetch, async () => {});

// Every fire of the start line in market hours, through the Worker's own scheduled path.
async function runDay(w, from = "09:45", to = "15:55") {
  const sent = [];
  for (let t = at(from); t <= at(to); t = new Date(t.getTime() + 60000)) {
    if (!CHECK_MINUTES.includes(t.getUTCMinutes())) continue;
    const n = w.texts.length;
    await worker._run(t, ENV, w.fetch, async () => {}, START_CRON);
    if (w.texts.length > n) sent.push(t.toISOString().slice(11, 16));
  }
  return sent;
}

test("CHECK_MINUTES are the minutes the start line fires on", () => {
  assert.deepEqual(START_CRON.split(" ")[0].split(",").map(Number), CHECK_MINUTES);
});

test("2026-12-30: the afternoon run never started; one text at 14:45 ET, none after", async () => {
  const w = world();
  assert.deepEqual(await runDay(w, "14:15"), ["19:45"]);
  assert.match(w.texts[0], /went quiet. Last check-in 14:14 ET, 30 minutes ago/);
  assert.match(w.texts[0], /You hold 132 BB, with a stop at the broker at \$13.39/);
});

test("whatever minute the bot dies, exactly one text", async () => {
  for (let m = 9 * 60 + 16; m <= 15 * 60 + 28; m++) {   // later deaths meet the 15:52 backstop
    const last_tick = `2026-12-30T${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}:20-05:00`;
    const first = `${last_tick.slice(11, 16)}` < "09:45" ? "09:45" : last_tick.slice(11, 16);
    assert.equal((await runDay(world({ day: { ...DAY, last_tick } }), first)).length, 1, last_tick);
  }
});

test("died right after the scan, before its first round: one text", async () => {
  assert.deepEqual(await runDay(world({ day: { plan_done: true, eod_done: false } })), ["14:45"]);
});

test("a second silence on the same day gets its own text", async () => {
  const w = world({ day: { ...DAY, last_tick: "2026-12-30T10:00:10-05:00" } });
  assert.equal((await runDay(w, "10:05", "11:00")).length, 1);
  const w2 = world({ day: { ...DAY, last_tick: "2026-12-30T13:00:10-05:00" } });
  assert.equal((await runDay(w2, "13:05", "14:00")).length, 1);
});

test("no text: fresh check-in, finished day, no scan, no state, market closed", async () => {
  const cases = [
    [{ day: { ...DAY, last_tick: "2026-12-30T14:30:00-05:00" } }, "ok"],
    [{ day: { ...DAY, eod_done: true } }, "not running"],
    [{ day: { plan_done: false } }, "not running"],
    [{ dayStatus: [404] }, "not running"],
    [{ open: false }, "market closed"],
  ];
  for (const [o, status] of cases) {
    const w = world(o);
    assert.equal((await check(w, "14:45")).status, status);
    assert.equal(w.texts.length, 0, status);
  }
});

test("before 9:45, after 15:55, weekends, no Telegram settings: nothing is read", async () => {
  const w = world();
  for (const t of ["09:38", "16:05"]) assert.equal((await check(w, t)).status, "not due");
  assert.equal((await quietCheck(ENV, new Date("2027-01-02T14:45:00-05:00"), w.fetch)).status, "not due");
  assert.equal((await check(w, "14:45", { ...ENV, TELEGRAM_CHAT_ID: "" })).status, "off");
  assert.equal(w.calls.length, 0);
});

test("one failed GitHub read is tried again; two never fail a start", async () => {
  const w = world({ dayStatus: [502] });
  assert.equal((await check(w, "14:45")).status, "quiet");
  assert.equal(w.texts.length, 1);
  const w2 = world({ dayStatus: [502, 502] });
  assert.equal(await worker._run(at("14:15"), ENV, w2.fetch, async () => {}, START_CRON), "started afternoon");
  assert.equal(w2.texts.length, 0);
});

test("a start GitHub refuses still gets the quiet check", async () => {
  const w = world({ day: { ...DAY, last_tick: "2026-12-30T13:44:00-05:00" } });
  const f = async (url, init) => (String(url).endsWith("/dispatches") ? new Response("no", { status: 500 }) : w.fetch(url, init));
  await assert.rejects(worker._run(at("14:15"), ENV, f, async () => {}, START_CRON), /dispatch failed/);
  assert.equal(w.texts.length, 2);
  assert.match(w.texts[0], /afternoon start failed/);
  assert.doesNotMatch(w.texts[1], /start failed/);
});

test("the text says when a stop is missing, nothing is held, or the broker can't be read", async () => {
  for (const [o, re] of [[{ orders: [] }, /NO STOP/], [{ positions: [] }, /No open position/], [{ brokerFails: true }, /Couldn't read your open positions/]]) {
    const w = world(o);
    await check(w, "14:45");
    assert.match(w.texts[0], re);
  }
});

test("it never sends an order", async () => {
  const w = world();
  await runDay(w);
  assert.deepEqual(w.calls.filter((c) => !c.startsWith("GET") && !c.includes("api.telegram.org") && !c.endsWith("/dispatches")), []);
});

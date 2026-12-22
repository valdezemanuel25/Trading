// node --test tjl-starter/test/*.test.mjs   (console: Access check, status document, actions, routes)
import test from "node:test";
import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import { handle } from "../src/index.js";
import { verifyAccess, buildStatus, act, nextRun, watchRows, ALPACA_PAPER, ALPACA_DATA } from "../src/console.js";

const TEAM = "desk.cloudflareaccess.com";
const AUD = "aud-123";
const b64url = (buf) => Buffer.from(buf).toString("base64").replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");

const keys = await crypto.subtle.generateKey(
  { name: "RSASSA-PKCS1-v1_5", modulusLength: 2048, publicExponent: new Uint8Array([1, 0, 1]), hash: "SHA-256" }, true, ["sign", "verify"]);
const jwk = { ...(await crypto.subtle.exportKey("jwk", keys.publicKey)), kid: "k1", alg: "RS256" };

async function jwt(claims, kid = "k1") {
  const h = b64url(JSON.stringify({ alg: "RS256", kid, typ: "JWT" }));
  const p = b64url(JSON.stringify({ iss: `https://${TEAM}`, aud: [AUD], exp: Math.floor(Date.now() / 1000) + 600, email: "owner@example.com", ...claims }));
  const s = await crypto.subtle.sign("RSASSA-PKCS1-v1_5", keys.privateKey, new TextEncoder().encode(`${h}.${p}`));
  return `${h}.${p}.${b64url(s)}`;
}
const certs = async (url) => {
  assert.equal(url, `https://${TEAM}/cdn-cgi/access/certs`);
  return Response.json({ keys: [jwk] });
};
const ENV = { ACCESS_TEAM_DOMAIN: TEAM, ACCESS_AUD: AUD };
const req = (token, init = {}) => new Request("https://tjl.example.workers.dev/", { ...init, headers: { ...(token ? { "Cf-Access-Jwt-Assertion": token } : {}), ...(init.headers || {}) } });

test("Access: fails closed without settings or token, accepts only a valid token for this app", async () => {
  assert.equal((await verifyAccess(req(await jwt({})), {}, certs)).status, 503);
  assert.equal((await verifyAccess(req(null), ENV, certs)).status, 401);
  const good = await verifyAccess(req(await jwt({})), ENV, certs);
  assert.deepEqual(good, { ok: true, email: "owner@example.com" });
  assert.equal((await verifyAccess(req(await jwt({ aud: ["other"] })), ENV, certs)).ok, false);
  assert.equal((await verifyAccess(req(await jwt({ exp: 1 })), ENV, certs)).ok, false);
  assert.equal((await verifyAccess(req(await jwt({ iss: "https://evil.example" })), ENV, certs)).ok, false);
  const tampered = (await jwt({})).replace(/\.[^.]+\./, "." + b64url(JSON.stringify({ iss: `https://${TEAM}`, aud: [AUD], exp: 9e9, email: "x@y" })) + ".");
  assert.match((await verifyAccess(req(tampered), ENV, certs)).why, /bad signature/);
  const cookieReq = new Request("https://x/", { headers: { Cookie: `a=1; CF_Authorization=${await jwt({})}` } });
  assert.equal((await verifyAccess(cookieReq, ENV, certs)).ok, true);
  const listed = { ...ENV, ALLOWED_EMAILS: "someone@else.com" };
  assert.equal((await verifyAccess(req(await jwt({})), listed, certs)).status, 403);
});

// A fake GitHub + Alpaca for the status document.
function fakeWorld(log = [], opts = {}) {
  const files = {
    "runs/tjl-bot/book.json": JSON.stringify({ trades: { "2026-12-01-NVDA-A": { id: "2026-12-01-NVDA-A", date: "2026-12-01", ticker: "NVDA", version: "A", grade: "Normal", status: "open", fill: 180.5, stop_now: 176, risk_actual: 248 }, "2026-11-30-MU-B": { id: "2026-11-30-MU-B", date: "2026-11-30", ticker: "MU", version: "B", grade: "Normal", status: "closed", pnl: -40 } } }),
    "runs/tjl-bot/2026-12-01/day.json": JSON.stringify({ orders: 2, halted: null, plan_done: true, eod_done: false, final: ["NVDA"], spy: "Trend up" }),
    "runs/tjl-bot/2026-12-01/events.jsonl": [
      { ts: "2026-12-01T09:15:05-05:00", kind: "plan", final: ["NVDA"], spy: "Trend up", step1: 20 },
      { ts: "2026-12-01T10:12:00-05:00", kind: "entry", trade: "2026-12-01-NVDA-A", qty: 55, fill: 180.5, stop: 176, risk: 247.5 },
    ].map((x) => JSON.stringify(x)).join("\n") + "\n",
    "runs/tjl-bot/2026-12-01/morning.json": JSON.stringify({ spy: { date: "2026-11-30", close: 740, sma200: 733, above200: true, state: "Trend up" }, final: ["NVDA"], final_rows: { NVDA: { ticker: "NVDA", group: "Semis", pmh: 180, pm_rvol: 2.2, a_rvol_ok: true, recheck: { time: "09:35", level: 180.2 } } }, watchlist: [], rows: [{ ticker: "NVDA", group: "Semis", gap: 0.041, pm_rvol: 2.2, boxes: { 1: true, 6: null }, box_count: 7, blocked: null, core: true, checks: { "gap >= 3%": true, "above prior-day high": false } }] }),
  };
  return async (url, init = {}) => {
    log.push([init.method || "GET", url]);
    const u = new URL(url);
    if (u.origin === ALPACA_PAPER) {
      assert.equal(init.headers["APCA-API-KEY-ID"], "kid");
      if (u.pathname === "/v2/account") return Response.json({ equity: "25120.40", last_equity: "25000", trading_blocked: false });
      if (u.pathname === "/v2/clock") return opts.clock ? Response.json(opts.clock) : new Response("", { status: 500 });
      if (u.pathname === "/v2/positions") return Response.json([{ symbol: "NVDA", qty: "55", avg_entry_price: "180.5", current_price: "182.7", unrealized_pl: "121" }]);
      if (u.pathname === "/v2/orders") return Response.json([{ symbol: "NVDA", side: "sell", type: "stop", stop_price: "176", legs: [] }]);
    }
    if (u.origin === ALPACA_DATA) {
      assert.equal(u.pathname, "/v2/stocks/bars");        // market data only
      assert.equal(u.searchParams.get("feed"), "iex");    // the free feed
      assert.equal(u.searchParams.get("symbols"), "NVDA");
      assert.equal(u.searchParams.get("end"), "2026-12-01T15:30:00.000Z");   // never past "now"
      if (opts.noPrices) return new Response("", { status: 500 });
      return Response.json({ bars: { NVDA: [{ t: "2026-12-01T14:25:00Z", h: 199, c: 198 }, { t: "2026-12-01T14:30:00Z", h: 181, c: 180.5 }, { t: "2026-12-01T14:35:00Z", h: 183, c: 182.7 }] } });
    }
    assert.equal(u.origin, "https://api.github.com", `unexpected host ${u.origin}`);
    const path = decodeURIComponent(u.pathname.split("/contents/")[1] || "");
    assert.equal(u.searchParams.get("ref"), "tjl-state");
    if (path === "runs/tjl-bot") return Response.json(["2026-11-27", "2026-11-30", "2026-12-01", "2026-12-02"].map((name) => ({ name, type: "dir" })).concat([{ name: "book.json", type: "file" }]));
    if (path === "") return Response.json([{ name: "README.md" }, { name: "HALT" }, { name: "runs" }]);
    if (path in files) return new Response(files[path]);
    return new Response("not found", { status: 404 });
  };
}

test("status: latest session up to today, account from Alpaca paper, stops matched, events described", async () => {
  const now = new Date("2026-12-01T15:30:00Z");   // 10:30 ET
  const s = await buildStatus({ GITHUB_TOKEN: "t", ALPACA_KEY_ID: "kid", ALPACA_SECRET_KEY: "sec" }, now, fakeWorld());
  assert.equal(s.session, "2026-12-01");           // 2026-12-02 is in the future and ignored
  assert.deepEqual(s.flags, { halt: true, flatten: false });
  assert.ok(Math.abs(s.account.day_pnl - 120.4) < 1e-9);
  assert.deepEqual(s.positions, [{ symbol: "NVDA", qty: 55, avg: 180.5, price: 182.7, upl: 121, stop: 176 }]);
  assert.equal(s.trades[0].ticker, "NVDA");
  assert.deepEqual(s.watch.map((w) => [w.ticker, w.level]), [["NVDA", 181]]);   // today's high before the current bar
  assert.deepEqual(s.watch[0].bars, [[570, 180.5], [575, 182.7]]);   // premarket bars are left out
  assert.deepEqual(s.test, { trades: 1, net: -40 });
  assert.equal(s.market_closed, false);
  assert.deepEqual(s.next_start, { day: "2026-12-02", et_minutes: 8 * 60 + 38 });   // no clock: next weekday
  assert.ok(s.sources.broker.ok && s.sources.state.ok && s.sources.prices.ok);
});

test("status: missing Alpaca keys degrade to a source error, not a crash", async () => {
  const s = await buildStatus({ GITHUB_TOKEN: "t" }, new Date("2026-12-01T15:30:00Z"), fakeWorld());
  assert.equal(s.account, null);
  assert.equal(s.sources.broker.ok, false);
  assert.match(s.sources.broker.error, /ALPACA_KEY_ID/);
  assert.equal(s.session, "2026-12-01");
});

test("status: the market clock names the next trading day and spots a holiday", async () => {
  const at = (iso, clock) => buildStatus({ GITHUB_TOKEN: "t", ALPACA_KEY_ID: "kid", ALPACA_SECRET_KEY: "sec" }, new Date(iso), async (url, init) => (url.includes("/bars") ? Response.json({ bars: {} }) : url.includes("/contents/runs/tjl-bot?") ? Response.json([{ name: "2026-12-24", type: "dir" }]) : fakeWorld([], { clock })(url, init)));
  const eve = await at("2026-12-24T18:30:00Z", { is_open: false, next_open: "2026-12-28T09:30:00-05:00" });   // half day, after 1 PM
  assert.equal(eve.market_closed, false);
  assert.equal(eve.next_start.day, "2026-12-28");
  assert.equal((await at("2026-12-25T13:00:00Z", { is_open: false, next_open: "2026-12-28T09:30:00-05:00" })).market_closed, true);
  assert.equal((await at("2026-12-28T13:00:00Z", { is_open: false, next_open: "2026-12-28T09:30:00-05:00" })).market_closed, false);
});

test("status: a failed price feed only costs the charts", async () => {
  const s = await buildStatus({ GITHUB_TOKEN: "t", ALPACA_KEY_ID: "kid", ALPACA_SECRET_KEY: "sec" }, new Date("2026-12-01T15:30:00Z"), fakeWorld([], { noPrices: true }));
  assert.equal(s.sources.prices.ok, false);
  assert.equal(s.sources.broker.ok, true);
  assert.deepEqual(s.watch[0].bars, []);
  assert.equal(s.watch[0].level, 180.2);
});

test("status: a source that never answers, a failed stop read or a half-written log never becomes a false alarm", async (t) => {
  const alive = setInterval(() => {}, 20); t.after(() => clearInterval(alive));   // Node does not wait for AbortSignal.timeout alone
  const env = { GITHUB_TOKEN: "t", ALPACA_KEY_ID: "kid", ALPACA_SECRET_KEY: "sec" }, now = new Date("2026-12-01T15:30:00Z");
  const base = fakeWorld();
  const hang = (part) => (url, init) => (url.includes(part) ? new Promise((_, no) => init.signal.addEventListener("abort", () => no(new Error("timed out")))) : base(url, init));
  const slow = await buildStatus(env, now, hang("/v2/stocks/bars"), 50);
  assert.equal(slow.sources.prices.ok, false);
  assert.equal(slow.positions.length, 1);
  const orders = await buildStatus(env, now, hang("/v2/orders"), 50);
  assert.equal(orders.sources.stops.ok, false);           // the page then doesn't say "no stop"
  assert.equal((await buildStatus(env, now, hang("day.json"), 50)).sources.state.ok, false);
  assert.equal((await buildStatus(env, now, hang("book.json"), 50)).test, null);
  const cut = await buildStatus(env, now, (url, init) => (url.includes("events.jsonl") ? new Response('{"ts":"x","kind":"closed"}\n{"ts":"2026-1') : base(url, init)));
  assert.equal(cut.market_closed, true);
  assert.equal(cut.sources.state.ok, true);
});

test("watched stocks: held and traded names first, no level without scan data", () => {
  const w = watchRows(["A", "B"], [{ ticker: "B" }], {}, { A: { why: "catalyst trap: offering" } }, {}, [{ symbol: "C" }]);
  assert.deepEqual(w.map((x) => x.ticker), ["C", "B", "A"]);
  assert.equal(w[2].level, null);
  assert.equal(w[2].trap, true);
});

test("page script parses", async () => {
  const { PAGE } = await import("../src/page.js");
  new Function(PAGE.match(/<script>([\s\S]*)<\/script>/)[1]);
});

test("next run skips the weekend", () => {
  assert.deepEqual(nextRun(new Date("2026-12-04T21:00:00Z")), { day: "2026-12-07", weekday: "Mon", et_minutes: 8 * 60 + 38, slot: "morning" });
});

test("actions: pause writes HALT, resume deletes it by sha, run dispatches main; messages stay generic", async () => {
  const calls = [];
  let halt = null;
  const f = async (url, init = {}) => {
    const method = init.method || "GET";
    calls.push([method, url, init.body ? JSON.parse(init.body) : null]);
    if (url.includes("/contents/HALT")) {
      if (method === "GET") return halt ? Response.json({ sha: "abc" }) : new Response("", { status: 404 });
      if (method === "PUT") { halt = true; return new Response("{}", { status: 201 }); }
      if (method === "DELETE") { halt = null; return new Response("{}", { status: 200 }); }
    }
    if (url.endsWith("/dispatches")) return new Response(null, { status: 204 });
    throw new Error("unexpected " + url);
  };
  const env = { GITHUB_TOKEN: "t" };
  assert.match(await act("resume", env, new Date(), f), /Not paused/);
  assert.match(await act("pause", env, new Date("2026-12-01T15:30:00Z"), f), /^Paused/);
  const put = calls.find((c) => c[0] === "PUT")[2];
  assert.equal(put.branch, "tjl-state");
  assert.equal(put.message, "console: pause new trades");
  assert.match(atob(put.content), /paused from the console at 2026-12-01 10:30 ET/);
  assert.match(await act("pause", env, new Date(), f), /Already paused/);
  assert.match(await act("resume", env, new Date(), f), /^Resumed/);
  assert.deepEqual(calls.find((c) => c[0] === "DELETE")[2], { branch: "tjl-state", message: "console: resume new trades", sha: "abc" });
  assert.match(await act("run", env, new Date(), f), /Run started/);
  assert.equal(calls.at(-1)[2].ref, "main");
  await assert.rejects(act("flatten", env, new Date(), f), /unknown action/);
});

test("routes: console locked without Access; POST needs the page header; valid request acts", async () => {
  const locked = await handle(new Request("https://x/"), {}, certs);
  assert.equal(locked.status, 503);
  assert.match(await (await handle(new Request("https://x/slot"), {})).text(), /^tjl-starter:/);
  const token = await jwt({});
  const page = await handle(req(token), ENV, certs);
  assert.equal(page.status, 200);
  const html = await page.text();
  assert.match(html, /<title>TJL Bot<\/title>/);
  assert.match(html, /apple-mobile-web-app-capable" content="yes"/);
  const icon = html.match(/rel="apple-touch-icon"[^>]*href="[^"]*\/main\/(tjl-starter\/[^"]+)"/);
  assert.ok(existsSync(new URL("../../" + icon[1], import.meta.url)), "the linked icon file is in the repo");
  const noHeader = await handle(new Request("https://tjl.example.workers.dev/api/run", { method: "POST", headers: { "Cf-Access-Jwt-Assertion": token } }), { ...ENV, GITHUB_TOKEN: "t" }, certs);
  assert.equal(noHeader.status, 403);
  const crossSite = await handle(new Request("https://tjl.example.workers.dev/api/run", { method: "POST", headers: { "Cf-Access-Jwt-Assertion": token, "X-Console": "1", Origin: "https://evil.example" } }), { ...ENV, GITHUB_TOKEN: "t" }, certs);
  assert.equal(crossSite.status, 403);
  let dispatched = false;
  const f = async (url, init) => (url.includes("cloudflareaccess") ? certs(url) : (dispatched = url.endsWith("/dispatches"), new Response(null, { status: 204 })));
  const ok = await handle(new Request("https://tjl.example.workers.dev/api/run", { method: "POST", headers: { "Cf-Access-Jwt-Assertion": token, "X-Console": "1", Origin: "https://tjl.example.workers.dev" } }), { ...ENV, GITHUB_TOKEN: "t" }, f);
  assert.equal(ok.status, 200);
  assert.equal((await ok.json()).ok, true);
  assert.ok(dispatched);
  assert.equal((await handle(new Request("https://x/api/flatten", { method: "POST", headers: { "Cf-Access-Jwt-Assertion": token, "X-Console": "1" } }), ENV, certs)).status, 404);
});

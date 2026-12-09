// node --test tjl-starter/test/*.test.mjs
import test from "node:test";
import assert from "node:assert/strict";
import worker from "../src/index.js";
import { backstop, backstopDue } from "../src/backstop.js";

const at = (iso) => new Date(iso);
const ENV = { GITHUB_TOKEN: "t", ALPACA_KEY_ID: "kid", ALPACA_SECRET_KEY: "sec" };
const noSleep = async () => {};
const res = (status, data) => new Response(data === undefined ? null : typeof data === "string" ? data : JSON.stringify(data), { status });

// A fake Alpaca paper account (cancels take `cancelLag` reads to show, like Alpaca's asynchronous cancel) + book.json.
function fakeWorld({ open = true, nextClose = "2026-12-09T21:00:00Z", positions = {}, orders = [], book = { trades: {} },
  cancelLag = 1, refuseSale = false, bookStatus = 200 } = {}) {
  const w = { calls: [], submitted: [], positions: { ...positions }, orders: orders.map((o) => ({ ...o })), lag: {} };
  w.fetch = async (url, init = {}) => {
    const method = init.method || "GET";
    const u = new URL(url);
    w.calls.push(`${method} ${u.host}${u.pathname}`);
    if (u.host === "api.github.com") return bookStatus === 200 ? res(200, JSON.stringify(book)) : res(bookStatus, "no");
    if (u.host === "api.telegram.org") { w.telegram = JSON.parse(init.body).text; return res(200, { ok: true }); }
    assert.equal(u.host, "paper-api.alpaca.markets");
    assert.equal(init.headers["APCA-API-KEY-ID"], "kid");
    const p = u.pathname;
    if (p === "/v2/clock") return res(200, { is_open: open, next_close: nextClose });
    if (p === "/v2/positions") return res(200, Object.entries(w.positions).map(([symbol, qty]) => ({ symbol, qty: String(qty) })));
    let m = p.match(/^\/v2\/positions\/(\w+)$/);
    if (m) return w.positions[m[1]] ? res(200, { symbol: m[1], qty: String(w.positions[m[1]]) }) : res(404, { message: "position does not exist" });
    if (p === "/v2/orders" && method === "GET") {
      const sym = u.searchParams.get("symbols");
      for (const o of w.orders) if (o.status === "pending_cancel" && --w.lag[o.id] <= 0) o.status = "canceled";
      return res(200, w.orders.filter((o) => o.symbol === sym && !["canceled", "filled"].includes(o.status)));
    }
    m = p.match(/^\/v2\/orders\/(\w+)$/);
    if (m && method === "DELETE") {
      const o = w.orders.find((x) => x.id === m[1]);
      o.status = "pending_cancel";
      w.lag[o.id] = cancelLag;
      return res(204);
    }
    if (m && method === "GET") return res(200, w.submitted.find((o) => o.id === m[1]));
    if (p === "/v2/orders" && method === "POST") {
      const body = JSON.parse(init.body);
      const held = w.orders.some((o) => o.symbol === body.symbol && o.status !== "canceled");
      if (body.type === "market" && (refuseSale || held)) return res(403, { message: "insufficient qty available for order" });
      const o = { id: `o${w.submitted.length + 1}`, ...body, status: body.type === "market" ? "filled" : "accepted", filled_avg_price: body.type === "market" ? "101.5" : null };
      w.submitted.push(o);
      if (body.type === "market") delete w.positions[body.symbol];
      return res(200, o);
    }
    throw new Error(`unexpected ${method} ${url}`);
  };
  return w;
}

const STOP = (sym, id = "s1") => ({ id, symbol: sym, side: "sell", type: "stop", qty: "40", stop_price: "98.10", status: "new" });
const NOW = at("2026-12-09T20:52:00Z"); // Wednesday 15:52 ET, close 16:00 ET

test("backstop times: 15:52 and 12:52 ET on weekdays, both DST lines; never the start slots", () => {
  assert.equal(backstopDue(at("2026-12-09T20:52:00Z")), true);  // 15:52 EST
  assert.equal(backstopDue(at("2026-12-09T19:52:00Z")), false); // 14:52 EST, summer line
  assert.equal(backstopDue(at("2026-12-09T17:52:00Z")), true);  // 12:52 EST (half day close slot)
  assert.equal(backstopDue(at("2027-06-02T19:52:00Z")), true);  // 15:52 EDT
  assert.equal(backstopDue(at("2027-06-02T20:52:00Z")), false); // 16:52 EDT
  assert.equal(backstopDue(at("2026-12-12T20:52:00Z")), false); // Saturday
  assert.equal(backstopDue(at("2026-12-09T19:15:00Z")), false); // 14:15 start slot
});

test("flat account: reads the clock and positions, sends nothing", async () => {
  const w = fakeWorld();
  const r = await backstop(ENV, NOW, w.fetch, noSleep);
  assert.equal(r.status, "flat");
  assert.equal(w.submitted.length, 0);
  assert.ok(!w.calls.some((c) => c.startsWith("POST") || c.startsWith("DELETE")));
});

test("not the close (12:52 on a normal day) or market closed: nothing done, positions untouched", async () => {
  let w = fakeWorld({ positions: { NET: 40 }, orders: [STOP("NET")] });
  assert.equal((await backstop(ENV, at("2026-12-09T17:52:00Z"), w.fetch, noSleep)).status, "not the close");
  w = fakeWorld({ open: false, positions: { NET: 40 }, orders: [STOP("NET")] });
  assert.equal((await backstop(ENV, NOW, w.fetch, noSleep)).status, "market closed");
  assert.equal(w.submitted.length, 0);
  assert.deepEqual(w.calls.filter((c) => !c.startsWith("GET")), []);
});

test("half day: 12:52 with the close at 13:00 acts", async () => {
  const w = fakeWorld({ nextClose: "2026-12-24T18:00:00Z", positions: { NET: 40 }, orders: [STOP("NET")] });
  const r = await backstop(ENV, at("2026-12-24T17:52:00Z"), w.fetch, noSleep);
  assert.equal(r.status, "acted");
  assert.equal(r.closed[0].sym, "NET");
});

test("a leftover position: cancels its stop, waits for Alpaca's cancel, sells at market, texts", async () => {
  const w = fakeWorld({ positions: { NET: 40 }, orders: [STOP("NET")], cancelLag: 3 });
  const r = await backstop({ ...ENV, TELEGRAM_BOT_TOKEN: "x", TELEGRAM_CHAT_ID: "1" }, NOW, w.fetch, noSleep);
  assert.equal(r.status, "acted");
  assert.deepEqual(r.closed.map((c) => [c.sym, c.qty, c.fill]), [["NET", 40, 101.5]]);
  const sale = w.submitted[0];
  assert.deepEqual([sale.side, sale.type, sale.qty, sale.time_in_force], ["sell", "market", "40", "day"]);
  assert.equal(sale.client_order_id, "2026-12-09-NET-W-X952");
  assert.ok(w.calls.indexOf("DELETE paper-api.alpaca.markets/v2/orders/s1") < w.calls.indexOf("POST paper-api.alpaca.markets/v2/orders"));
  assert.match(w.telegram, /closed NET 40 @ 101.5/);
});

test("a position the bot carried today is kept; an older carry is closed", async () => {
  const book = { trades: {
    a: { ticker: "PANW", status: "open", carry_date: "2026-12-09" },
    b: { ticker: "NET", status: "open", carry_date: "2026-12-08" },
  } };
  const w = fakeWorld({ positions: { PANW: 10, NET: 40 }, orders: [STOP("PANW", "s0"), STOP("NET")], book });
  const r = await backstop(ENV, NOW, w.fetch, noSleep);
  assert.deepEqual(r.kept, ["PANW"]);
  assert.deepEqual(r.closed.map((c) => c.sym), ["NET"]);
  assert.equal(w.orders.find((o) => o.id === "s0").status, "new");
  assert.ok(w.positions.PANW);
});

test("book unreadable: nothing counts as carried, everything is closed", async () => {
  const book = { trades: { a: { ticker: "PANW", status: "open", carry_date: "2026-12-09" } } };
  const w = fakeWorld({ positions: { PANW: 10 }, orders: [STOP("PANW")], book, bookStatus: 500 });
  const r = await backstop(ENV, NOW, w.fetch, noSleep);
  assert.deepEqual(r.closed.map((c) => c.sym), ["PANW"]);
  assert.match(r.text, /Could not read the bot's book/);
});

test("sale refused: the stop goes back on and it reports FAILED", async () => {
  const w = fakeWorld({ positions: { NET: 40 }, orders: [STOP("NET")], refuseSale: true });
  const r = await backstop({ ...ENV, TELEGRAM_BOT_TOKEN: "x", TELEGRAM_CHAT_ID: "1" }, NOW, w.fetch, noSleep);
  assert.equal(r.failed.length, 1);
  const stop = w.submitted.find((o) => o.type === "stop");
  assert.deepEqual([stop.symbol, stop.qty, stop.stop_price, stop.time_in_force], ["NET", "40", "98.10", "gtc"]);
  assert.match(r.text, /FAILED NET .*stop 98.10 x40 back on/);
  assert.match(w.telegram, /Close what is left in the Alpaca app/);
});

test("stop filled meanwhile: already flat, no sale", async () => {
  const w = fakeWorld({ positions: { NET: 40 }, orders: [STOP("NET")] });
  const f0 = w.fetch;
  w.fetch = async (url, init) => { if (String(url).includes("/v2/orders/s1") && init?.method === "DELETE") delete w.positions.NET; return f0(url, init); };
  const r = await backstop(ENV, NOW, w.fetch, noSleep);
  assert.equal(r.flat[0].sym, "NET");
  assert.equal(w.submitted.length, 0);
});

test("BACKSTOP_OFF=1 does nothing at all; missing keys is an error", async () => {
  const w = fakeWorld({ positions: { NET: 40 } });
  assert.equal((await backstop({ ...ENV, BACKSTOP_OFF: "1" }, NOW, w.fetch, noSleep)).status, "off");
  assert.equal(w.calls.length, 0);
  await assert.rejects(backstop({ GITHUB_TOKEN: "t" }, NOW, w.fetch, noSleep), /ALPACA_KEY_ID/);
});

test("the cron run routes 15:52 to the backstop and never dispatches the workflow there", async () => {
  const w = fakeWorld({ positions: { NET: 40 }, orders: [STOP("NET")] });
  assert.equal(await worker._run(NOW, ENV, w.fetch, noSleep), "backstop acted");
  assert.ok(!w.calls.some((c) => c.includes("dispatches")));
  assert.equal(await worker._run(at("2026-12-09T19:52:00Z"), ENV, w.fetch, noSleep), "skipped"); // 14:52 EST line
});

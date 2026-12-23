import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { HOLIDAYS, readShadow, summarizeLive, summarizeShadow } from "../src/shadow.js";
import { PAGE } from "../src/page.js";

const start = "2026-12-23";
const entry = { date: start, ticker: "TEST", version: "B", entry_time: "10:05", entry: 42.2,
  qty: 50, stop: 39, pnl: 50, r: 0.3, exit_time: "15:50", exit_reason: "Time 3:51" };
function day(date, trades, closed = true) {
  return { phase: closed ? "final" : "snapshot", observed: date + (closed ? "T16:41-05:00" : "T11:30-05:00"),
    cutoff: closed ? 960 : 670, trades: trades.map(t => ({ ...t, date })) };
}
const empty = () => ({ protocol: "forward-b-1", days: { "2026-12-22": day("2026-12-22", [entry]) }, snapshots: {} });

test("setup, short sessions and unfinished observations never count or expose outcomes", () => {
  const book = empty();
  book.days["2026-12-24"] = { phase: "short", trades: [] };
  book.snapshots[start] = day(start, [entry], false);
  book.observations = { internal: "private" };
  const j = summarizeShadow(book);
  assert.equal(j.completed, 0);
  assert.equal(j.sessions.length, 1);
  assert.equal(j.sessions[0].closed, false);
  assert.equal(j.sessions[0].trades[0].entryTime, "10:05");
  assert.equal(j.sessions[0].trades[0].pnl, undefined);
  assert.equal(j.sessions[0].trades[0].reason, undefined);
  assert.equal(j.scores[0].net, null);
  assert.doesNotMatch(JSON.stringify(j), /private|2026-12-22/);
});

test("final supersedes snapshot, independent scores in chronological order with zero-trade days", () => {
  const book = empty();
  const later = "2026-12-28";
  book.days[later] = day(later, [{ ...entry, pnl: -20, r: -0.5 }]);
  book.days["2026-12-29"] = day("2026-12-29", []);
  book.snapshots[start] = day(start, [{ ...entry, ticker: "OLD" }], false);
  book.days[start] = { ...day(start, [entry, { ...entry, version: "B18" }]), revised: true };
  const j = summarizeShadow(book);
  assert.equal(j.completed, 3);
  assert.equal(j.sessions.length, 3);
  assert.equal(j.sessions[2].trades[0].ticker, "TEST");
  assert.equal(j.sessions[2].revised, true);
  assert.deepEqual(j.scores[0], { version: "B", count: 2, net: 30, winRate: 0.5, meanR: -0.1, profitFactor: 2.5, drawdown: 20 });
  assert.equal(j.scores[1].count, 0);
  assert.equal(j.scores[2].net, 50);
  assert.equal(j.scores[2].profitFactor, null);
});

test("reject malformed reports instead of showing zero or double counting", () => {
  assert.throws(() => summarizeShadow({ ...empty(), protocol: "unknown" }));
  for (const rows of [[entry, entry], [{ ...entry, ticker: "<bad>" }], [{ ...entry, version: "A" }], [{ ...entry, pnl: null }]]) {
    const book = empty();
    book.days[start] = day(start, rows);
    assert.throws(() => summarizeShadow(book));
  }
});

const LEDGER = "/repos/valdezemanuel25/Trading-Research/contents/runs/tjl-backtest/summary.json";
const LIVEFILE = "/repos/valdezemanuel25/Trading-Research/contents/live.json";
const NOW = new Date("2026-12-28T18:30:00Z"); // 13:30 New York
const live = () => ({ protocol: "shadow-live-1", date: "2026-12-28", cutoff: 790, updated: "2026-12-28T13:28:00-05:00", problem: null, checks: [{ date: "2026-12-23", differences: [] }],
  watchlist: [{ ticker: "TEST", last: 43, high: 44, rvol: 2.4 }], secret: "private",
  portfolios: { B: [{ ticker: "TEST", entry_time: "10:05", entry: 42, stop: 40, stop_now: 42, qty: 30, qty_open: 20, last: 43, realized: 15, open_pnl: 20, cost: 1.89, risk: 60,
    events: [{ time: "10:05", what: "Entered", price: 42, qty: 30 }, { time: "10:40", what: "Stop to breakeven", price: 42, qty: null }] }], B14: [], B18: [] },
  decisions: [{ ticker: "TEST", time: "10:05", level: 42, rvol: 2.4, why: { B: "Entered", B14: "SPY not above open", B18: "SPY not above open or VWAP" } }] });

// GitHub and Alpaca, as a Worker sees them: redirect "error" is refused at this Worker's compatibility date.
function world({ book = empty(), today = live(), price = 45, at = "2026-12-28T18:29:30Z", log = [] } = {}) {
  return async (url, opts = {}) => {
    if (!["follow", "manual", undefined].includes(opts.redirect)) throw new TypeError("Invalid redirect value");
    const u = new URL(url);
    log.push([u, opts]);
    if (u.origin === "https://data.alpaca.markets") return price ? Response.json({ trades: { TEST: { p: price, t: at } } }) : new Response("", { status: 500 });
    const j = u.pathname === LEDGER ? book : u.pathname === LIVEFILE ? today : assert.fail(url);
    return j ? Response.json(j) : new Response("", { status: 404 });
  };
}

test("fixed, scoped GETs that work on Cloudflare, never follow redirects and never return upstream errors", async () => {
  const log = [];
  const j = await readShadow("test-only", world({ today: null, log }), NOW, { id: "k", secret: "s" });
  assert.equal(j.completed, 0);
  assert.equal(j.live, null);
  assert.equal(j.liveFailed, false);
  assert.deepEqual(log.map(([u]) => [u.origin, u.pathname, u.searchParams.get("ref")]), [
    ["https://api.github.com", LEDGER, "research/shadow-b-b14-b18"], ["https://api.github.com", LIVEFILE, "research/shadow-live"]]);
  for (const [, o] of log) {
    assert.equal(o.method, "GET");
    assert.equal(o.redirect, "manual");
    assert.equal(o.headers.Authorization, "Bearer test-only");
  }
  for (const status of [403, 302]) await assert.rejects(readShadow("test-only", async () => new Response("private", { status })), /source unavailable/);
});

test("live trades are marked at the IEX price, stay out of the score and fall back to the delayed price", async () => {
  const log = [];
  let j = await readShadow("t", world({ log }), NOW, { id: "k", secret: "s" });
  const t = j.live.portfolios[0].trades[0];
  assert.deepEqual([t.now, t.open, t.realized], [45, 60, 15]);
  assert.equal(j.scores[0].count, 0);
  assert.doesNotMatch(JSON.stringify(j), /private/);
  const [u, o] = log.at(-1);
  assert.equal(u.searchParams.get("symbols") + u.searchParams.get("feed"), "TESTiex");
  assert.equal(o.headers.Authorization, undefined);
  for (const opts of [{ price: 0 }, { at: "2026-12-28T17:00:00Z" }]) {
    j = await readShadow("t", world(opts), NOW, { id: "k", secret: "s" });
    assert.deepEqual([j.live.portfolios[0].trades[0].now, j.live.portfolios[0].trades[0].open], [undefined, 20]);
  }
});

test("a bad or old live file never hides the official results", async () => {
  const bad = live();
  bad.portfolios.B[0].ticker = "<b>";
  assert.throws(() => summarizeLive(bad));
  let j = await readShadow("t", world({ today: bad }), NOW);
  assert.deepEqual([j.live, j.liveFailed, j.scores.length], [null, true, 3]);
  j = await readShadow("t", world(), new Date("2026-12-29T18:30:00Z"));
  assert.deepEqual([j.live, j.liveFailed], [null, false]);
});

test("missing sessions are named once their result is due; weekends, holidays and short days are not", () => {
  const book = empty(), at = (iso) => summarizeShadow(book, new Date(iso)).unscored;
  assert.deepEqual(at("2026-12-23T23:00:00Z"), []);              // 18:00 New York, not due yet
  assert.deepEqual(at("2026-12-24T01:00:00Z"), ["2026-12-23"]);
  book.days["2026-12-23"] = day("2026-12-23", []);
  book.days["2026-12-24"] = { phase: "short", trades: [] };
  assert.deepEqual(at("2026-12-28T15:00:00Z"), []);
  assert.deepEqual(at("2026-12-30T02:00:00Z"), ["2026-12-28", "2026-12-29"]);
});

test("the holiday list matches the bot's calendar", () => {
  const py = readFileSync(new URL("../../tjl/sessions.py", import.meta.url), "utf8").split("HOLIDAYS = {")[1].split("}")[0];
  assert.deepEqual(HOLIDAYS, py.match(/\d{4}-\d\d-\d\d/g));
});

test("the page contains a separate shadow panel and compiles", () => {
  assert.match(PAGE, /data-tab="shadow"/);
  assert.match(PAGE, /get\('\/api\/shadow'\)/);
  assert.doesNotMatch(PAGE, /SHADOW_RESEARCH_TOKEN|Trading-Research/);
  new Function(PAGE.split("<script>")[1].split("</script>")[0]);
});

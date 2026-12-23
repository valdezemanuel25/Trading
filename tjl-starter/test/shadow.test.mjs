import test from "node:test";
import assert from "node:assert/strict";
import { readShadow, summarizeShadow } from "../src/shadow.js";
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

test("one fixed, scoped GET and no following redirects or returning upstream errors", async () => {
  let calls = 0;
  const j = await readShadow("test-only", async (url, opts) => {
    calls++;
    const u = new URL(url);
    assert.equal(u.origin, "https://api.github.com");
    assert.equal(u.pathname, "/repos/valdezemanuel25/Trading-Research/contents/runs/tjl-backtest/summary.json");
    assert.equal(u.searchParams.get("ref"), "research/shadow-b-b14-b18");
    assert.equal(opts.method, "GET");
    assert.equal(opts.redirect, "error");
    assert.equal(opts.headers.Authorization, "Bearer test-only");
    return Response.json(empty());
  });
  assert.equal(j.completed, 0);
  assert.equal(calls, 1);
  await assert.rejects(readShadow("test-only", async () => new Response("private", {status: 403})), /source unavailable/);
});

test("the page contains a separate shadow panel and compiles", () => {
  assert.match(PAGE, /data-tab="shadow"/);
  assert.match(PAGE, /get\('\/api\/shadow'\)/);
  assert.doesNotMatch(PAGE, /SHADOW_RESEARCH_TOKEN|Trading-Research/);
  new Function(PAGE.split("<script>")[1].split("</script>")[0]);
});

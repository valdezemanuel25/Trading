// Private cross-repo read, independent of the paper broker, scheduler and control token.
import { nyClock } from "./index.js";

const REPO = "https://api.github.com/repos/valdezemanuel25/Trading-Research/contents/";
const SOURCE = REPO + "runs/tjl-backtest/summary.json?ref=research%2Fshadow-b-b14-b18";
const LIVE = REPO + "live.json?ref=research%2Fshadow-live"; // shadow_live/ in Trading-Research, about 20 minutes behind
const PRICES = "https://data.alpaca.markets/v2/stocks/trades/latest"; // market data only
const FIRST = "2026-12-23"; // The Dec 22 setup session must never enter the score.
const VERSIONS = ["B", "B14", "B18"];
const DUE = 19 * 60 + 30; // ET: the close is scored at 16:40 with a retry at 18:15
// The same NYSE closures as tjl/sessions.py (a test compares them).
export const HOLIDAYS = ["2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25", "2026-06-19", "2026-07-03",
  "2026-09-07", "2026-11-26", "2026-12-25", "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31",
  "2027-06-18", "2027-07-05", "2027-09-06", "2027-11-25", "2027-12-24"];

// Trading days whose result should be in the ledger by now and isn't. Short days are recorded too, without trades.
function unscored(days, now) {
  const ny = nyClock(now), out = [];
  for (const d = new Date(FIRST); ; d.setUTCDate(d.getUTCDate() + 1)) {
    const day = d.toISOString().slice(0, 10);
    if (day > ny.day || (day === ny.day && ny.minutes < DUE)) return out;
    if (d.getUTCDay() % 6 && !HOLIDAYS.includes(day) && !Object.hasOwn(days, day)) out.push(day);
  }
}

function requireValue(ok) {
  if (!ok) throw new Error("Invalid shadow ledger");
}

function trade(t, date, closed) {
  const time = /^(?:[01]\d|2[0-3]):[0-5]\d$/;
  requireValue(t.date === date && VERSIONS.includes(t.version) && typeof t.ticker === "string" &&
    /^[A-Z][A-Z0-9.-]{0,14}$/.test(t.ticker) && time.test(t.entry_time) &&
    Number.isSafeInteger(t.qty) && t.qty > 0 && Number.isFinite(t.entry) &&
    Number.isFinite(t.stop) && t.entry > t.stop && t.stop > 0);
  const row = { version: t.version, ticker: t.ticker, qty: t.qty, entry: t.entry, stop: t.stop, entryTime: t.entry_time };
  if (closed) {
    requireValue(time.test(t.exit_time) && t.exit_time >= t.entry_time && typeof t.exit_reason === "string" &&
      t.exit_reason.length > 0 && t.exit_reason.length <= 80 && Number.isFinite(t.pnl) && Number.isFinite(t.r));
    Object.assign(row, { exitTime: t.exit_time, reason: t.exit_reason, pnl: t.pnl, r: t.r });
  }
  return row;
}

// Follow forward.score's trade order (including draws between two trades on the same day).
function score(version, entries) {
  const trades = entries.filter(t => t.version === version);
  let wins = 0, totalR = 0, gains = 0, losses = 0, net = 0, peak = 0, drawdown = 0;
  for (const t of trades) {
    const cents = Math.round(t.pnl * 100);
    net += cents;
    if (cents > 0) { wins++; gains += cents; }
    else losses -= cents;
    totalR += t.r;
    peak = Math.max(peak, net);
    drawdown = Math.max(drawdown, peak - net);
  }
  const n = trades.length;
  return { version, count: n, net: n ? net / 100 : null, winRate: n ? wins / n : null,
    meanR: n ? totalR / n : null, profitFactor: losses ? gains / losses : null, drawdown: n ? drawdown / 100 : null };
}

export function summarizeShadow(book, now = new Date()) {
  const map = x => x !== null && typeof x === "object" && !Array.isArray(x);
  requireValue(book?.protocol === "forward-b-1" && map(book.days) && map(book.snapshots) && book.days["2026-12-22"]);
  const dates = [...new Set([...Object.keys(book.days), ...Object.keys(book.snapshots)])].sort();
  const sessions = [], scored = [];
  let completed = 0;
  for (const date of dates) {
    requireValue(/^\d{4}-\d\d-\d\d$/.test(date) && new Date(date).toISOString().slice(0, 10) === date);
    if (date < FIRST) continue;
    const closed = Object.hasOwn(book.days, date);
    const row = closed ? book.days[date] : book.snapshots[date];
    if (closed && row.phase === "short") continue;
    requireValue(row.phase === (closed ? "final" : "snapshot") && Array.isArray(row.trades) &&
      Number.isInteger(row.cutoff) && (closed ? row.cutoff === 960 : row.cutoff >= 570 && row.cutoff < 960) &&
      typeof row.observed === "string" && (row.catchup ? row.observed.slice(0, 10) > date : row.observed.startsWith(date)) &&
      Number.isFinite(Date.parse(row.observed)));
    const trades = row.trades.map(t => trade(t, date, closed));
    for (const v of VERSIONS) {
      const names = trades.filter(t => t.version === v).map(t => t.ticker);
      requireValue(names.length <= 2 && new Set(names).size === names.length);
    }
    if (closed) { completed++; scored.push(...trades); }
    sessions.push({ date, closed, cutoff: row.cutoff, observed: new Date(row.observed).toISOString(),
      revised: row.revised === true, catchup: row.catchup === true, staleNames: Array.isArray(row.stale) ? row.stale.length : 0, trades });
  }
  return { first: FIRST, completed, unscored: unscored(book.days, now), scores: VERSIONS.map(v => score(v, scored)), sessions: sessions.reverse() };
}

const text = (x, max) => typeof x === "string" && x.length > 0 && x.length <= max;
const TIME = /^(?:[01]\d|2[0-3]):[0-5]\d$/, TICKER = /^[A-Z][A-Z0-9.-]{0,14}$/;

// Today's simulated trades as they develop. Checked field by field, like the ledger, and never part of the score.
export function summarizeLive(j) {
  requireValue(j?.protocol === "shadow-live-1" && /^\d{4}-\d\d-\d\d$/.test(j.date) && Number.isInteger(j.cutoff) &&
    j.cutoff >= 570 && j.cutoff <= 960 && Number.isFinite(Date.parse(j.updated)) && Array.isArray(j.watchlist) && Array.isArray(j.decisions));
  const portfolios = VERSIONS.map((v) => {
    requireValue(Array.isArray(j.portfolios?.[v]) && j.portfolios[v].length <= 2);
    return { version: v, trades: j.portfolios[v].map((t) => {
      requireValue(TICKER.test(t.ticker) && TIME.test(t.entry_time) && [t.entry, t.stop, t.qty, t.qty_open, t.last, t.realized, t.open_pnl, t.cost].every(Number.isFinite) &&
        (t.stop_now === null || Number.isFinite(t.stop_now)) && Array.isArray(t.events));
      return { ticker: t.ticker, entryTime: t.entry_time, entry: t.entry, stop: t.stop, stopNow: t.stop_now, qty: t.qty, qtyOpen: t.qty_open,
        last: t.last, realized: t.realized, open: t.open_pnl, cost: t.cost, events: t.events.map((e) => {
          requireValue(TIME.test(e.time) && text(e.what, 60) && Number.isFinite(e.price));
          return { time: e.time, what: e.what, price: e.price };
        }) };
    }) };
  });
  const check = Array.isArray(j.checks) ? j.checks.at(-1) : null;
  return { date: j.date, cutoff: j.cutoff, updated: new Date(j.updated).toISOString(), problem: !!j.problem, portfolios,
    watchlist: j.watchlist.map((w) => {
      requireValue(TICKER.test(w.ticker) && Number.isFinite(w.last) && Number.isFinite(w.high));
      return { ticker: w.ticker, last: w.last, high: w.high, rvol: Number.isFinite(w.rvol) ? w.rvol : null };
    }),
    decisions: j.decisions.map((d) => {
      requireValue(TICKER.test(d.ticker) && TIME.test(d.time) && VERSIONS.every((v) => text(d.why?.[v], 80)));
      return { ticker: d.ticker, time: d.time, why: VERSIONS.map((v) => d.why[v]) };
    }),
    check: check ? { date: String(check.date).slice(0, 10), differences: (check.differences || []).length } : null };
}

async function get(url, token, fetchImpl) {
  // "manual" and not "error": Workers accept "error" only from compatibility date 2026-12-22. A redirect is not ok below.
  const r = await fetchImpl(url, {
    method: "GET", redirect: "manual", cache: "no-store", signal: AbortSignal.timeout(12000),
    headers: { Authorization: "Bearer " + token, Accept: "application/vnd.github.raw+json",
      "User-Agent": "tjl-starter", "X-GitHub-Api-Version": "2022-11-28" },
  });
  if (r.status === 404 && url === LIVE) return null; // the live view has not run yet
  if (!r.ok) throw new Error("Shadow source unavailable");
  return r.json();
}

// Current IEX prices for the open simulated trades. A failed read leaves the delayed price in place.
async function addPrices(live, keys, now, fetchImpl) {
  const ny = nyClock(now), open = live.portfolios.flatMap((p) => p.trades).filter((t) => t.qtyOpen > 0);
  if (!open.length || !keys?.id || !keys.secret || live.date !== ny.day || ny.minutes < 570 || ny.minutes >= 960) return;
  try {
    const q = new URLSearchParams({ symbols: [...new Set(open.map((t) => t.ticker))].join(","), feed: "iex" });
    const r = await fetchImpl(`${PRICES}?${q}`, { redirect: "manual", signal: AbortSignal.timeout(6000),
      headers: { "APCA-API-KEY-ID": keys.id, "APCA-API-SECRET-KEY": keys.secret, Accept: "application/json" } });
    const trades = r.ok ? (await r.json()).trades || {} : {};
    for (const t of open) {
      const x = trades[t.ticker], at = Date.parse(x?.t);
      if (!Number.isFinite(x?.p) || !(now - at < 15 * 60000)) continue;
      Object.assign(t, { now: x.p, nowAt: new Date(at).toISOString(), open: Math.round(t.qtyOpen * (x.p - t.entry) * 100) / 100 });
    }
  } catch { /* the delayed price stays */ }
}

export async function readShadow(token, fetchImpl = fetch, now = new Date(), keys = null) {
  if (!token) throw new Error("Shadow source disabled");
  const [book, today] = await Promise.all([
    get(SOURCE, token, fetchImpl),
    get(LIVE, token, fetchImpl).then((j) => j && summarizeLive(j)).catch(() => "failed"),
  ]);
  const out = { ...summarizeShadow(book, now), live: null, liveFailed: today === "failed" };
  if (today && today !== "failed" && today.date === nyClock(now).day) {
    await addPrices(today, keys, now, fetchImpl);
    out.live = today;
  }
  return out;
}

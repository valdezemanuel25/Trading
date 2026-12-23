// Private cross-repo read, independent of the paper broker, scheduler and control token.
const SOURCE = "https://api.github.com/repos/valdezemanuel25/Trading-Research/contents/runs/tjl-backtest/summary.json?ref=research%2Fshadow-b-b14-b18";
const FIRST = "2026-12-23"; // The Dec 22 setup session must never enter the score.
const VERSIONS = ["B", "B14", "B18"];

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

export function summarizeShadow(book) {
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
  return { first: FIRST, completed, scores: VERSIONS.map(v => score(v, scored)), sessions: sessions.reverse() };
}

export async function readShadow(token, fetchImpl = fetch) {
  if (!token) throw new Error("Shadow source disabled");
  const r = await fetchImpl(SOURCE, {
    method: "GET", redirect: "error", cache: "no-store", signal: AbortSignal.timeout(12000),
    headers: { Authorization: "Bearer " + token, Accept: "application/vnd.github.raw+json",
      "User-Agent": "tjl-starter", "X-GitHub-Api-Version": "2022-11-28" },
  });
  if (!r.ok) throw new Error("Shadow source unavailable");
  return summarizeShadow(await r.json());
}

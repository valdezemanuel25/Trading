// tjl-starter console: the data and actions behind the live status page (docs/tjl-bot.md, "Live console").
// Reads: the bot's state branch (tjl-state) and run history from GitHub, account and positions from Alpaca PAPER, and
// today's 5-minute prices of the watched stocks from Alpaca's free IEX feed (for the page's charts only).
// Writes: only the HALT file on tjl-state (pause / resume) and a workflow start (run now). It never sends an order
// (the 15:52 close-all backstop in backstop.js is the Worker's only order code).
// Every route here sits behind Cloudflare Access; verifyAccess checks the Access token on each request.
import { REPO, WORKFLOW, SLOTS, nyClock, dispatch } from "./index.js";

export const STATE_BRANCH = "tjl-state";
export const ALPACA_PAPER = "https://paper-api.alpaca.markets"; // fixed: the console never talks to a live account
export const ALPACA_DATA = "https://data.alpaca.markets"; // market data only, no account or order routes
const GH = "https://api.github.com";

// Mirrors tjlbot/settings.py and tjl/config.py (the bot enforces them; the page only shows them).
export const LIMITS = {
  daily_max_loss: 500, max_trades_per_day: 2, max_open_positions: 2, max_orders_per_day: 40,
  risk_normal: 250, risk_aplus: 500, notional_cap: 25000, carry_max_notional: 5000, test_drawdown_pause: 3000, test_trades: 30,
};

// ---------- Cloudflare Access ----------
const b64urlBytes = (s) => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/").padEnd(Math.ceil(s.length / 4) * 4, "=")), (c) => c.charCodeAt(0));
const b64urlJson = (s) => JSON.parse(new TextDecoder().decode(b64urlBytes(s)));
let certCache = { team: null, at: 0, keys: [] };

function cookie(request, name) {
  const m = (request.headers.get("Cookie") || "").match(new RegExp(`(?:^|;\\s*)${name}=([^;]+)`));
  return m ? m[1] : null;
}

// Returns {ok, email} or {ok: false, status, why}. Fails closed: no Access settings means no access.
export async function verifyAccess(request, env, fetchImpl = fetch, nowSec = Math.floor(Date.now() / 1000)) {
  const team = (env.ACCESS_TEAM_DOMAIN || "").replace(/^https?:\/\//, "").replace(/\/+$/, "");
  const aud = env.ACCESS_AUD || "";
  if (!team || !aud) return { ok: false, status: 503, why: "Console locked: Cloudflare Access is not set up on this Worker (ACCESS_TEAM_DOMAIN, ACCESS_AUD)." };
  const token = request.headers.get("Cf-Access-Jwt-Assertion") || cookie(request, "CF_Authorization");
  if (!token) return { ok: false, status: 401, why: "Sign in through Cloudflare Access to open the console." };
  try {
    const [h, p, s] = token.split(".");
    const header = b64urlJson(h);
    const payload = b64urlJson(p);
    if (header.alg !== "RS256") throw new Error("unexpected algorithm");
    if (certCache.team !== team || nowSec - certCache.at > 3600 || !certCache.keys.some((k) => k.kid === header.kid)) {
      const r = await fetchImpl(`https://${team}/cdn-cgi/access/certs`);
      if (!r.ok) throw new Error(`certs HTTP ${r.status}`);
      certCache = { team, at: nowSec, keys: (await r.json()).keys || [] };
    }
    const jwk = certCache.keys.find((k) => k.kid === header.kid);
    if (!jwk) throw new Error("unknown signing key");
    const key = await crypto.subtle.importKey("jwk", jwk, { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, false, ["verify"]);
    const good = await crypto.subtle.verify("RSASSA-PKCS1-v1_5", key, b64urlBytes(s), new TextEncoder().encode(`${h}.${p}`));
    if (!good) throw new Error("bad signature");
    const auds = Array.isArray(payload.aud) ? payload.aud : [payload.aud];
    if (!auds.includes(aud)) throw new Error("wrong audience");
    if (payload.iss !== `https://${team}`) throw new Error("wrong issuer");
    if (!payload.exp || payload.exp < nowSec) throw new Error("expired");
    const allowed = (env.ALLOWED_EMAILS || "").split(",").map((x) => x.trim().toLowerCase()).filter(Boolean);
    const email = (payload.email || "").toLowerCase();
    if (allowed.length && !allowed.includes(email)) return { ok: false, status: 403, why: "This account is not allowed to use the console." };
    return { ok: true, email };
  } catch (e) {
    return { ok: false, status: 401, why: `Access token rejected (${e.message}). Sign in again.` };
  }
}

// ---------- sources ----------
const ghHeaders = (token, accept = "application/vnd.github+json") => ({
  Accept: accept, "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "tjl-starter",
  ...(token ? { Authorization: `Bearer ${token}` } : {}),
});

async function ghFile(path, env, f) {
  const r = await f(`${GH}/repos/${REPO}/contents/${path}?ref=${STATE_BRANCH}`, { headers: ghHeaders(env.GITHUB_TOKEN, "application/vnd.github.raw+json") });
  if (r.status === 404) return null;
  if (!r.ok) throw new Error(`GitHub ${path || "/"}: HTTP ${r.status}`);
  return r.text();
}

async function ghList(path, env, f) {
  const r = await f(`${GH}/repos/${REPO}/contents/${path}?ref=${STATE_BRANCH}`, { headers: ghHeaders(env.GITHUB_TOKEN) });
  if (r.status === 404) return [];
  if (!r.ok) throw new Error(`GitHub ${path || "/"}: HTTP ${r.status}`);
  return r.json();
}

async function alpaca(path, env, f, base = ALPACA_PAPER) {
  if (!env.ALPACA_KEY_ID || !env.ALPACA_SECRET_KEY) throw new Error("ALPACA_KEY_ID / ALPACA_SECRET_KEY are not set on the Worker");
  const r = await f(base + path, { headers: { "APCA-API-KEY-ID": env.ALPACA_KEY_ID, "APCA-API-SECRET-KEY": env.ALPACA_SECRET_KEY, Accept: "application/json" } });
  if (!r.ok) throw new Error(`Alpaca ${path.split("?")[0]}: HTTP ${r.status}`);
  return r.json();
}

const settle = async (p) => { try { return { ok: true, v: await p }; } catch (e) { return { ok: false, error: e.message }; } };
const num = (x) => (x === null || x === undefined || x === "" ? null : Number(x));

// Next scheduled start (weekdays; a market holiday still gets a start, and the bot stops itself).
export function nextRun(now) {
  for (let d = 0; d < 8; d++) {
    const ny = nyClock(new Date(now.getTime() + d * 86400000));
    if (ny.weekday === "Sat" || ny.weekday === "Sun") continue;
    const base = d === 0 ? ny.minutes : -1;
    const slot = SLOTS.find((s) => s.et > base);
    if (slot) return { day: ny.day, weekday: ny.weekday, et_minutes: slot.et, slot: slot.name };
  }
  return null;
}

const LABEL = { plan: "Morning scan", recheck: "Stock added", entry: "Bought", partial: "Sold part", close: "Sold", closed: "Closed",
  carry: "Held overnight", "move stop": "Stop moved", kill: "Safety stop", eod: "Day finished", error: "Error",
  "no entries": "Entries blocked", "setup not taken": "Not bought", "trigger skipped": "Not bought",
  "entry failed": "Buy failed", "entry recovered": "Buy recovered", "order error": "Order error", "stop missing": "Stop missing",
  "stop placed": "Stop placed", "carry check": "Overnight check" };

const and = (a) => (a.length < 2 ? a.join("") : `${a.slice(0, -1).join(", ")} and ${a[a.length - 1]}`);
const usd = (x) => (x === null || x === undefined || Number.isNaN(Number(x)) ? "?" : `$${Number(x).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`);
export const tickerOf = (id) => (id ? String(id).split("-")[3] || String(id) : "");

// The bot's own reasons, in words. Anything not listed passes through unchanged, so a new reason is never hidden.
export function plainSkip(why) {
  const w = String(why || "");
  const pm = /PM RVOL > /.test(w), rv = /(^|[^M] )RVOL >= /.test(w);
  if (pm && rv) return "volume was too low, both before the open and at the break";
  if (rv) return "today's volume was too low at the break";
  if (pm) return "premarket volume was too low";
  return w;
}
export function plainExit(reason, why) {
  const w = String(why || "");
  if (/not in profit/.test(w)) return "it was not in profit at the 3:45 PM check, so the bot did not hold it overnight";
  if (/overnight check failed \(below the 21 EMA\)/.test(w)) return "it was below its 21-period average at the 3:45 PM check, so the bot did not hold it overnight";
  if (/^stop/i.test(reason || "") && !w) return "it fell to its stop";
  if (reason === "Breakeven" && !w) return "it came back to the price paid, where the stop had been moved";
  if (reason === "Trail" && !w) return "it fell to its raised stop";
  return w || reason || "no reason recorded";
}

export function describe(e) {
  const tk = tickerOf(e.trade);
  switch (e.kind) {
    case "plan": return (e.final || []).length ? `Picked ${and(e.final)} from ${e.step1 ?? "?"} stocks.` : `None of ${e.step1 ?? "?"} stocks met every rule at 9:15 AM. The bot checks again every 5 minutes until noon.`;
    case "recheck": return (e.added || []).length ? `${and(e.added)} now ${e.added.length > 1 ? "meet" : "meets"} every rule and ${e.added.length > 1 ? "are" : "is"} being watched.` : "Checked again: nothing new.";
    case "setup not taken": return `${e.ticker} broke out, but ${plainSkip(e.why)}.`;
    case "entry": return `Bought ${e.qty} ${tk} at ${usd(e.fill)}. Stop at ${usd(e.stop)}, risking $${Math.round(e.risk || 0)}.`;
    case "partial": return `Sold ${e.qty} ${tk} at ${usd(e.fill ?? e.at)}, target ${usd(e.target)} reached.`;
    case "close": return `Sold ${e.qty ?? "all"} ${tk}${e.fill ? ` at ${usd(e.fill)}` : ""}: ${plainExit(e.reason, e.why)}.`;
    case "closed": return e.trade ? `${tk} is closed${e.by === "bot" ? "" : ` at the broker: ${plainExit(e.reason)}`}.` : "Market closed today.";
    case "stop placed": return `Stop for ${e.qty} ${tk} set at ${usd(e.stop)}.`;
    case "carry check": return `${tk} ${e.carry ? "can be held overnight" : "will not be held overnight"}${e.why ? `: ${e.why}` : ""}.`;
    case "carry": return `Holding ${e.qty} ${tk} overnight. Stop at ${usd(e.stop)}.`;
    case "move stop": return `${tk} stop moved from ${usd(e.frm)} to ${usd(e.to)}${e.why ? `: ${e.why}` : ""}.`;
    case "kill": return e.why;
    case "eod": return `${e.trades ? `${e.trades} trade${e.trades === 1 ? "" : "s"}` : "No trades"} today. Report written.`;
    case "error": return `${e.where || "bot"}: ${String(e.error || "").slice(0, 160)}`;
    default: return Object.entries(e).filter(([k]) => !["ts", "kind", "trace"].includes(k)).map(([k, v]) => `${k} ${typeof v === "object" ? JSON.stringify(v) : v}`).join(", ").slice(0, 200);
  }
}

const etMinutes = (iso) => (iso ? nyClock(new Date(iso)).minutes : null);

// 5-minute IEX bars of one session, 9:30-16:00 New York, as {SYM: [[minute, high, close], ...]}.
async function sessionBars(symbols, day, now, env, f) {
  const close = `${day}T21:05:00Z`, asof = now.toISOString();
  const q = new URLSearchParams({ symbols: symbols.join(","), timeframe: "5Min", start: `${day}T13:30:00Z`, end: asof < close ? asof : close, feed: "iex", limit: "2000" });
  const bars = (await alpaca(`/v2/stocks/bars?${q}`, env, f, ALPACA_DATA)).bars || {};
  const out = {};
  for (const [sym, list] of Object.entries(bars)) out[sym] = (list || []).map((b) => [etMinutes(b.t), num(b.h), num(b.c)]).filter(([m]) => m >= 570 && m < 960);
  return out;
}

// What the page draws for each stock the bot watches, holds or traded this session.
export function watchRows(final, trades, finalRows, skipped, bars, positions) {
  const names = [...new Set([...positions.map((p) => p.symbol), ...trades.map((t) => t.ticker), ...final])].slice(0, 4);
  return names.map((ticker) => {
    const r = finalRows[ticker] || {}, b = bars[ticker] || [];
    // Same level as tjl/trigger.py: the highest of premarket high, re-check level and today's high before the current bar.
    const highs = b.slice(0, -1).map((x) => x[1]);
    const known = [r.pmh, (r.recheck || {}).level, ...highs].filter((x) => x);
    const why = (skipped[ticker] || {}).why || null;
    return { ticker, group: r.group || null, level: r.pmh ? Math.max(...known) : null, pm_rvol: r.pm_rvol ?? null, pm_ok: !!r.a_rvol_ok,
      added: (r.recheck || {}).time || null, skipped: why ? { text: plainSkip(why), time: skipped[ticker].time || null, trap: /^catalyst trap/.test(why) } : null,
      bars: b.map(([m, , c]) => [m, c]) };
  });
}

// One JSON document with everything the page shows, and nothing more.
export async function buildStatus(env, now = new Date(), f = fetch) {
  const ny = nyClock(now);
  const [dirs, root, book, runs, acct, pos, orders] = await Promise.all([
    settle(ghList("runs/tjl-bot", env, f)),
    settle(ghList("", env, f)),
    settle(ghFile("runs/tjl-bot/book.json", env, f).then((t) => (t ? JSON.parse(t) : null))),
    settle((async () => {
      const r = await f(`${GH}/repos/${REPO}/actions/workflows/${WORKFLOW}/runs?per_page=12`, { headers: ghHeaders(env.GITHUB_TOKEN) });
      if (!r.ok) throw new Error(`GitHub runs: HTTP ${r.status}`);
      return (await r.json()).workflow_runs || [];
    })()),
    settle(alpaca("/v2/account", env, f)),
    settle(alpaca("/v2/positions", env, f)),
    settle(alpaca("/v2/orders?status=open&nested=true&limit=100", env, f)),
  ]);
  const days = dirs.ok ? dirs.v.filter((x) => x.type === "dir" && /^\d{4}-\d{2}-\d{2}$/.test(x.name) && x.name <= ny.day).map((x) => x.name).sort() : [];
  const session = days[days.length - 1] || null;
  const dd = `runs/tjl-bot/${session}`;
  const [day, events, morning] = session
    ? await Promise.all([
      settle(ghFile(`${dd}/day.json`, env, f).then((t) => (t ? JSON.parse(t) : null))),
      settle(ghFile(`${dd}/events.jsonl`, env, f).then((t) => (t || "").split("\n").filter(Boolean).map((l) => JSON.parse(l)))),
      settle(ghFile(`${dd}/morning.json`, env, f).then((t) => (t ? JSON.parse(t) : null))),
    ])
    : [{ ok: true, v: null }, { ok: true, v: [] }, { ok: true, v: null }];

  const names = new Set(root.ok ? root.v.map((x) => x.name) : []);
  const stops = {};
  for (const o of orders.ok ? orders.v : []) {
    for (const x of [o, ...(o.legs || [])]) if (x.side === "sell" && /stop/.test(x.type) && x.stop_price) stops[x.symbol] = num(x.stop_price);
  }
  const trades = book.ok && book.v ? Object.values(book.v.trades || {}).filter((t) => t.status !== "failed" && (t.date === session || t.status === "open" || (t.closed_at || "").slice(0, 10) === session)) : [];
  const m = morning.ok ? morning.v : null;
  const held = pos.ok ? pos.v.map((p) => ({ symbol: p.symbol, qty: num(p.qty), avg: num(p.avg_entry_price), price: num(p.current_price), upl: num(p.unrealized_pl), stop: stops[p.symbol] ?? null })) : [];
  const dv = day.ok && day.v ? day.v : {};
  const symbols = watchRows(dv.final || [], trades, {}, {}, {}, held).map((x) => x.ticker);
  const bars = symbols.length ? await settle(sessionBars(symbols, session, now, env, f)) : { ok: true, v: {} };
  const closed = book.ok && book.v ? Object.values(book.v.trades || {}).filter((t) => t.status === "closed" && t.pnl != null) : [];
  const a = acct.ok ? acct.v : null;
  return {
    asof: now.toISOString(),
    now_et: ny.text,
    today: ny.day,
    session,
    flags: { halt: names.has("HALT"), flatten: names.has("FLATTEN") },
    account: a ? { equity: num(a.equity), last_equity: num(a.last_equity), day_pnl: num(a.equity) - num(a.last_equity), trading_blocked: !!a.trading_blocked } : null,
    positions: held,
    watch: watchRows(dv.final || [], trades, (m && m.final_rows) || {}, dv.skipped || {}, bars.ok ? bars.v : {}, held),
    day: day.ok && day.v ? { orders: day.v.orders || 0, halted: day.v.halted || null, plan_done: !!day.v.plan_done, eod_done: !!day.v.eod_done, final: day.v.final || [], spy: day.v.spy || null, last_tick: day.v.last_tick || null } : null,
    trades: trades.map((t) => ({ id: t.id, ticker: t.ticker, version: t.version, grade: t.grade, status: t.status, fill: t.fill ?? null, stop: t.stop_now ?? null, risk: t.risk_actual ?? t.risk_planned ?? null, exit_reason: t.exit_reason || null,
      qty: t.qty ?? null, entry_min: t.date === session ? etMinutes(t.entry_time) : null, exit_px: t.exit_px ?? null, exit_min: t.status === "closed" ? etMinutes(t.exit_time || t.closed_at) : null, pnl: t.pnl ?? null,
      exit_text: t.status === "closed" ? plainExit(t.exit_reason, t.exit_why) : null, target: (t.targets || []).find((x) => !x.done) || null })),
    // Every closed trade of the test, oldest first.
    history: closed.sort((x, y) => String(x.entry_time || x.date).localeCompare(String(y.entry_time || y.date))).map((t) => ({ id: t.id, date: t.date, ticker: t.ticker, qty: t.qty ?? null, fill: t.fill ?? null, exit_px: t.exit_px ?? null,
      pnl: num(t.pnl), risk: t.risk_actual ?? t.risk_planned ?? null, exit_text: plainExit(t.exit_reason, t.exit_why) })),
    // P&L since the test started, as the bot measures it (Bot.test_pnl): earlier days' closed trades + today's account
    // change. No balance is stored on the public state branch (audit 2026-12-03).
    test_pnl: book.ok && book.v && a ? Object.values(book.v.trades || {}).filter((t) => t.status === "closed" && t.pnl != null && t.date < ny.day).reduce((s, t) => s + num(t.pnl), 0) + num(a.equity) - num(a.last_equity) : null,
    scan: m ? {
      spy: m.spy ? { date: m.spy.date, close: m.spy.close, sma200: m.spy.sma200, above200: m.spy.above200, state: m.spy.state } : null,
      final: m.final || [], watchlist: m.watchlist || [],
      rows: (m.rows || []).map((r) => ({ ticker: r.ticker, group: r.group, gap: r.gap, rvol: r.pm_rvol, boxes: r.boxes, count: r.box_count, blocked: r.blocked || null, core: !!r.core,
        fails: Object.entries(r.checks || {}).filter(([, v]) => !v).map(([k]) => k) })),
    } : null,
    events: (events.ok ? events.v : []).filter((e) => e.kind !== "heartbeat").slice(-40).reverse().map((e) => ({ ts: e.ts, kind: e.kind, label: LABEL[e.kind] || e.kind, text: describe(e), by: e.by || null })),
    runs: (runs.ok ? runs.v : []).map((r) => ({ id: r.id, event: r.event, status: r.status, conclusion: r.conclusion, created_at: r.created_at, started_at: r.run_started_at, updated_at: r.updated_at, url: r.html_url })),
    next_run: nextRun(now),
    limits: LIMITS,
    sources: {
      state: dirs.ok && root.ok ? { ok: true } : { ok: false, error: dirs.error || root.error },
      runs: runs.ok ? { ok: true } : { ok: false, error: runs.error },
      broker: acct.ok && pos.ok ? { ok: true } : { ok: false, error: acct.error || pos.error },
      prices: bars.ok ? { ok: true } : { ok: false, error: bars.error },
    },
  };
}

// ---------- actions ----------
async function haltMeta(env, f) {
  const r = await f(`${GH}/repos/${REPO}/contents/HALT?ref=${STATE_BRANCH}`, { headers: ghHeaders(env.GITHUB_TOKEN) });
  if (r.status === 404) return null;
  if (!r.ok) throw new Error(`GitHub HALT: HTTP ${r.status}`);
  return r.json();
}

async function ghWrite(method, body, env, f) {
  const r = await f(`${GH}/repos/${REPO}/contents/HALT`, { method, headers: { ...ghHeaders(env.GITHUB_TOKEN), "Content-Type": "application/json" }, body: JSON.stringify({ branch: STATE_BRANCH, ...body }) });
  if (!r.ok) {
    const hint = r.status === 403 || r.status === 404 ? " (the token needs Contents: Read and write on this repository)" : "";
    throw new Error(`GitHub ${method} HALT failed: HTTP ${r.status}${hint}`);
  }
}

// action: "pause" | "resume" | "run". Returns a short sentence for the page. Commit messages stay generic:
// the state branch is public, so they never carry the user's name or email.
export async function act(action, env, now = new Date(), f = fetch) {
  if (!env.GITHUB_TOKEN) throw new Error("GITHUB_TOKEN secret is not set");
  const ny = nyClock(now);
  if (action === "pause") {
    if (await haltMeta(env, f)) return "Already paused.";
    const text = `New trades paused from the console at ${ny.text}.\nDelete this file, or press Resume in the console, to allow new trades again.\n`;
    await ghWrite("PUT", { message: "console: pause new trades", content: btoa(text) }, env, f);
    return "Paused. A running bot stops new entries within about a minute; open positions keep their stops.";
  }
  if (action === "resume") {
    const meta = await haltMeta(env, f);
    if (!meta) return "Not paused.";
    await ghWrite("DELETE", { message: "console: resume new trades", sha: meta.sha }, env, f);
    return "Resumed. A running bot allows new entries again within about a minute.";
  }
  if (action === "run") {
    await dispatch(env.GITHUB_TOKEN, f);
    return "Run started. It appears under Runs within a minute; it only does what is due by the New York clock.";
  }
  throw new Error(`unknown action ${action}`);
}

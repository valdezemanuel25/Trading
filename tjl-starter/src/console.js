// tjl-starter console: the data and actions behind the live status page (docs/tjl-bot.md, "Live console").
// Reads: the bot's state branch (tjl-state) from GitHub, account and positions from Alpaca PAPER, and
// today's 5-minute prices of the watched stocks from Alpaca's free IEX feed (for the page's charts only).
// Writes: only the HALT file on tjl-state (pause / resume) and a workflow start (run now). It never sends an order
// (the 15:52 close-all backstop in backstop.js is the Worker's only order code).
// Every route here sits behind Cloudflare Access; verifyAccess checks the Access token on each request.
import { REPO, SLOTS, nyClock, dispatch } from "./index.js";

export const STATE_BRANCH = "tjl-state";
export const ALPACA_PAPER = "https://paper-api.alpaca.markets"; // fixed: the console never talks to a live account
export const ALPACA_DATA = "https://data.alpaca.markets"; // market data only, no account or order routes
const GH = "https://api.github.com";

// Mirrors tjlbot/settings.py and the 30-trade test (the bot enforces them; the page only shows them).
export const LIMITS = { max_trades_per_day: 2, test_trades: 30 };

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
const ghJson = async (path, env, f) => JSON.parse((await ghFile(path, env, f)) || "null");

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

// Every read gives up after a few seconds, so one slow service costs its own part of the page, not the whole page.
const READ_TIMEOUT_MS = 6000;
const timed = (f, ms) => (url, init = {}) => f(url, { ...init, signal: AbortSignal.timeout(ms) });
// events.jsonl can be read half-written: skip a broken line, keep the rest.
const jsonLines = (t) => (t || "").split("\n").filter(Boolean).flatMap((l) => { try { return [JSON.parse(l)]; } catch { return []; } });
const settle = async (p) => { try { return { ok: true, v: await p }; } catch (e) { return { ok: false, error: e.message }; } };
// Session folders up to today, oldest first.
const sessionDays = (dirs, today) => dirs.filter((x) => x.type === "dir" && /^\d{4}-\d{2}-\d{2}$/.test(x.name) && x.name <= today).map((x) => x.name).sort();
const isTrap = (sk) => /^catalyst trap/.test((sk && sk.why) || "");   // sk = a day.json "skipped" row, or undefined
const num = (x) => (x === null || x === undefined || x === "" ? null : Number(x));

const etMinutes = (iso) => (iso ? nyClock(new Date(iso)).minutes : null);

// 5-minute bars of one session up to 16:00 New York, as {SYM: [[minute, high, close, low], ...]}. The live charts use the
// free IEX feed from 9:30. full = from 8:00 on the full-market feed the bot's own levels come from; the free plan
// serves that one 15 minutes late.
async function sessionBars(symbols, day, now, env, f, full = false) {
  const from = full ? 480 : 570, start = `${day}T${full ? "12:00" : "13:30"}:00Z`, close = `${day}T21:05:00Z`;
  const asof = new Date(now - (full ? 16.5 * 60000 : 0)).toISOString();
  if (asof <= start) return {};
  const q = new URLSearchParams({ symbols: symbols.join(","), timeframe: "5Min", start, end: asof < close ? asof : close, feed: full ? "sip" : "iex", limit: "2000" });
  const bars = (await alpaca(`/v2/stocks/bars?${q}`, env, f, ALPACA_DATA)).bars || {};
  const out = {};
  for (const [sym, list] of Object.entries(bars)) out[sym] = (list || []).map((b) => [etMinutes(b.t), num(b.h), num(b.c), num(b.l)]).filter(([m]) => m >= from && m < 960);
  return out;
}

// The stocks the page draws: held, traded or watched this session.
export const watchNames = (final, trades, positions) => [...new Set([...positions.map((p) => p.symbol), ...trades.map((t) => t.ticker), ...final])].slice(0, 4);

export function watchRows(names, finalRows, skipped, bars) {
  return names.map((ticker) => {
    const r = finalRows[ticker] || {}, b = bars[ticker] || [];
    // Same level as tjl/trigger.py: the highest of premarket high, re-check level and today's high before the current bar.
    const known = [r.pmh, (r.recheck || {}).level, ...b.slice(0, -1).map((x) => x[1])].filter((x) => x);
    return { ticker, level: r.pmh ? Math.max(...known) : null, trap: isTrap(skipped[ticker]), bars: b.map(([m, , c]) => [m, c]) };
  });
}

// One JSON document with everything the page shows, and nothing more.
export async function buildStatus(env, now = new Date(), fetchImpl = fetch, timeoutMs = READ_TIMEOUT_MS) {
  const f = timed(fetchImpl, timeoutMs);
  const ny = nyClock(now);
  const [dirs, root, book, acct, pos, orders, clock] = await Promise.all([
    settle(ghList("runs/tjl-bot", env, f)),
    settle(ghList("", env, f)),
    settle(ghJson("runs/tjl-bot/book.json", env, f)),
    settle(alpaca("/v2/account", env, f)),
    settle(alpaca("/v2/positions", env, f)),
    settle(alpaca("/v2/orders?status=open&nested=true&limit=100", env, f)),
    settle(alpaca("/v2/clock", env, f)),   // knows holidays
  ]);
  const session = (dirs.ok && sessionDays(dirs.v, ny.day).pop()) || null;
  const dd = `runs/tjl-bot/${session}`;
  const [day, events, morning] = session
    ? await Promise.all([
      settle(ghJson(`${dd}/day.json`, env, f)),
      settle(ghFile(`${dd}/events.jsonl`, env, f).then(jsonLines)),
      settle(ghJson(`${dd}/morning.json`, env, f)),
    ])
    : [{ ok: true, v: null }, { ok: true, v: [] }, { ok: true, v: null }];

  // The next trading day's first start; null when the clock can't be read.
  const opens = clock.ok && clock.v.next_open ? String(clock.v.next_open).slice(0, 10) : null;
  const next = opens ? { day: opens, et_minutes: SLOTS[0].et } : null;
  const holiday = !!opens && !clock.v.is_open && opens > ny.day && ny.minutes < (session === ny.day ? 13 : 16) * 60 && !["Sat", "Sun"].includes(ny.weekday);
  const names = new Set(root.ok ? root.v.map((x) => x.name) : []);
  const stops = {};
  for (const o of orders.ok ? orders.v : []) {
    for (const x of [o, ...(o.legs || [])]) if (x.side === "sell" && /stop/.test(x.type) && x.stop_price) stops[x.symbol] = num(x.stop_price);
  }
  const trades = book.ok && book.v ? Object.values(book.v.trades || {}).filter((t) => t.status !== "failed" && (t.date === session || t.status === "open" || (t.closed_at || "").slice(0, 10) === session)) : [];
  const m = morning.ok ? morning.v : null;
  const held = pos.ok ? pos.v.map((p) => ({ symbol: p.symbol, price: num(p.current_price), upl: num(p.unrealized_pl), stop: stops[p.symbol] ?? null })) : [];
  const dv = day.ok && day.v ? day.v : {};
  const symbols = watchNames(dv.final || [], trades, held);
  const bars = symbols.length ? await settle(sessionBars(symbols, session, now, env, f)) : { ok: true, v: {} };
  const closed = book.ok && book.v ? Object.values(book.v.trades || {}).filter((t) => t.status === "closed" && t.pnl != null) : [];
  const a = acct.ok ? acct.v : null;
  return {
    today: ny.day,
    session,
    flags: { halt: names.has("HALT"), flatten: names.has("FLATTEN") },
    account: a ? { day_pnl: num(a.equity) - num(a.last_equity) } : null,
    positions: held,
    watch: watchRows(symbols, (m && m.final_rows) || {}, dv.skipped || {}, bars.ok ? bars.v : {}),
    day: day.ok && day.v ? { halted: day.v.halted || null, plan_done: !!day.v.plan_done, eod_done: !!day.v.eod_done, final: day.v.final || [], last_tick: day.v.last_tick || null } : null,
    trades: trades.map((t) => ({ id: t.id, ticker: t.ticker, status: t.status, fill: t.fill ?? null, stop: t.stop_now ?? null, target: ((t.targets || []).find((x) => !x.done) || {}).price ?? null,
      entry_min: t.date === session ? etMinutes(t.entry_time) : null, exit_px: t.exit_px ?? null, exit_min: t.status === "closed" ? etMinutes(t.exit_time || t.closed_at) : null, pnl: t.pnl ?? null })),
    test: !book.ok ? null : { trades: closed.length, net: closed.reduce((x, t) => x + num(t.pnl), 0) },
    market_closed: holiday || (events.ok ? events.v : []).some((e) => e.kind === "closed" && !e.trade),
    next_start: next,
    limits: LIMITS,
    sources: {
      state: dirs.ok && root.ok && day.ok && events.ok ? { ok: true } : { ok: false, error: dirs.error || root.error || day.error || events.error },
      stops: orders.ok ? { ok: true } : { ok: false, error: orders.error },   // not read is not the same as missing
      broker: acct.ok && pos.ok ? { ok: true } : { ok: false, error: acct.error || pos.error },
      prices: bars.ok ? { ok: true } : { ok: false, error: bars.error },
    },
  };
}

// ---------- history: the Trades and Monitored tabs ----------
// Sessions per request. A day costs one or two GitHub reads, and a free Worker request may make 50, so older days
// come in pages ("Show older").
const HISTORY_DAYS = 15;
const dayCache = new Map();   // finished sessions never change

// Why a stock the bot watched was never bought, in a few words. sk = day.json "skipped" row, or undefined.
export function whyNot(sk, { failed, halted, paused } = {}) {
  if (failed) return "The buy order did not fill";
  const w = (sk && sk.why) || "";
  if (isTrap(sk)) return "Skipped because of its news";
  if (/after 15:51/.test(w)) return "Broke out too late in the day";
  if (/trades already today/.test(w)) return "The day's 2 trades were used";
  if (/daily loss/.test(w)) return "The daily loss limit was hit";
  if (/buys 0 shares/.test(w)) return "One share was over the risk limit";
  if (/RVOL/.test(w)) {
    const x = sk.st && sk.st.rvol_b;
    return `Broke out on weak volume${x ? ` (${(Math.floor(x * 10) / 10).toFixed(1)}×, needs 2×)` : ""}`;
  }
  if (w) return "Broke out, but a rule blocked it";
  if (halted) return "A safety limit stopped buying";
  if (paused) return "No buy. The bot was paused for part of the day";
  return "Never broke out during buying hours";
}

async function monitoredDay(date, book, ny, env, f) {
  if (dayCache.has(date)) return dayCache.get(date);
  const dd = `runs/tjl-bot/${date}`;
  const d = (await ghJson(`${dd}/day.json`, env, f)) || {};
  const mine = Object.values(book.trades || {}).filter((t) => t.date === date);
  const filled = new Set(mine.filter((t) => t.status !== "failed").map((t) => t.ticker));
  const failed = new Set(mine.filter((t) => t.status === "failed").map((t) => t.ticker));
  const skipped = d.skipped || {};
  const names = [...new Set([...(d.final || []), ...Object.keys(skipped)])].filter((t) => !filled.has(t));
  const live = date === ny.day && !d.eod_done && !d.halted && ny.minutes < 930;   // the bot buys until 15:30
  let paused = false;
  if (!live && names.some((t) => !skipped[t] && !failed.has(t))) {
    const ev = jsonLines(await ghFile(`${dd}/events.jsonl`, env, f));
    paused = ev.some((e) => e.kind === "heartbeat" && e.halt && e.ts.slice(11, 16) >= "10:00" && e.ts.slice(11, 16) < "15:30");
  }
  const out = { date, names: names.map((t) => (live && !isTrap(skipped[t]) ? { ticker: t, why: "Still watching" } : { ticker: t, why: whyNot(skipped[t], { failed: failed.has(t), halted: d.halted, paused }) })) };
  if (date < ny.day && d.eod_done) dayCache.set(date, out);
  return out;
}

// {trades: every filled trade, newest first; days: [{date, names: [{ticker, why}]}] before `before`; next: page key or null}
export async function buildHistory(env, before = null, now = new Date(), fetchImpl = fetch, timeoutMs = READ_TIMEOUT_MS) {
  const f = timed(fetchImpl, timeoutMs), ny = nyClock(now);
  const [dirs, saved] = await Promise.all([ghList("runs/tjl-bot", env, f), ghJson("runs/tjl-bot/book.json", env, f)]);
  const book = saved || {};
  const all = sessionDays(dirs, ny.day).filter((d) => !before || d < before).reverse();
  const page = all.slice(0, HISTORY_DAYS);
  const days = await Promise.all(page.map((d) => settle(monitoredDay(d, book, ny, env, f))));
  return {
    trades: Object.values(book.trades || {}).filter((t) => t.status !== "failed" && t.fill)
      .sort((a, b) => (a.entry_time < b.entry_time ? 1 : -1))
      .map((t) => ({ date: t.date, ticker: t.ticker, open: t.status === "open", qty: t.qty ?? null, fill: t.fill, exit_px: t.exit_px ?? null, pnl: t.pnl ?? null })),
    days: days.filter((d) => d.ok && d.v.names.length).map((d) => d.v),
    unread: days.filter((d) => !d.ok).length,
    next: all.length > page.length ? page[page.length - 1] : null,
  };
}

// ---------- one day's charts on the Monitored tab ----------
const hhmm = (t) => (t ? Number(t.slice(0, 2)) * 60 + Number(t.slice(3, 5)) : null);
const BUY_FROM = 600, BUY_TO = 930;   // tjl/config.py WINDOW: buys 10:00-15:30 ET
const chartCache = new Map();

// Where sellers stopped the stock before: its lowest daily swing high (last 126 sessions) from the buy line to 1.5% above.
// Same rule as tjlbt/levels.py. daily = [[date, high], ...] before the day, oldest first. Information only, the bot
// does not use it. Resting orders themselves are not in the free price feeds, so an old high stands in for them.
export function oldHigh(daily, line) {
  const b = daily.slice(-126);
  const hits = b.filter(([, h], i) => i >= 2 && i < b.length - 2 && h >= line && h <= line * 1.015 &&
    h > b[i - 1][1] && h > b[i - 2][1] && h >= b[i + 1][1] && h >= b[i + 2][1]);
  return hits.length ? hits.reduce((a, x) => (x[1] < a[1] ? x : a)) : null;
}

// The day's high in market hours and the lowest price after it: where buyers gave up and sellers took over. Null for a drop under 2%.
export function sellersTook(bars) {
  const day = bars.filter(([m]) => m >= 570);
  if (!day.length) return null;
  const top = day.reduce((a, b) => (b[1] > a[1] ? b : a)), after = day.filter(([m]) => m > top[0]);
  if (!after.length) return null;
  const low = after.reduce((a, b) => (b[3] < a[3] ? b : a)), fall = low[3] / top[1] - 1;
  return fall > -0.02 ? null : { at: top[0], price: top[1], low_at: low[0], fall };
}

async function dailyHighs(symbols, day, env, f) {
  const start = new Date(Date.parse(`${day}T00:00:00Z`) - 190 * 86400000).toISOString().slice(0, 10);
  const q = new URLSearchParams({ symbols: symbols.join(","), timeframe: "1Day", start, end: `${day}T00:00:00Z`, feed: "sip", adjustment: "split", limit: "10000" });
  const bars = (await alpaca(`/v2/stocks/bars?${q}`, env, f, ALPACA_DATA)).bars || {};
  return Object.fromEntries(Object.entries(bars).map(([s, list]) => [s, (list || []).map((b) => [b.t.slice(0, 10), num(b.h)]).filter(([d]) => d < day)]));
}

// Why the stock was put on watch and what it had to do next. r = its morning.json row, sk = its day.json "skipped" row,
// bars = full-market bars, daily = its earlier daily highs. Minutes are New York minutes of the day.
export function chartRow(r, sk, bars, gapMin = 0.03, daily = []) {
  const rc = r.recheck || {}, at = hhmm(rc.time) ?? 555;   // 9:15 = the morning plan
  const from = Math.max(BUY_FROM, at);
  // Same buy line as tjl/trigger.py: the highest price before buying could start. Without a breakout it stays there
  // all day; at a breakout the bot wrote down the exact line. A stock dropped for its news never had one.
  const broke = sk && sk.st ? sk.st.trigger_level : null;
  const before = bars.filter(([m]) => m >= 570 && m + 5 <= from).map((b) => b[1]);
  const buy = isTrap(sk) || !r.pmh ? null : broke || Math.max(r.pmh, rc.level || 0, ...before);
  const near = buy && !sk ? bars.filter(([m]) => m >= from && m < BUY_TO).reduce((a, b) => (!a || b[1] > a[1] ? b : a), null) : null;
  const old = buy ? oldHigh(daily, buy) : null;
  return {
    old_high: old ? { date: old[0], price: old[1] } : null,
    sellers: sellersTook(bars),
    watch: r.prior_close ? Math.max(r.prior_close * (1 + gapMin), r.pdh || 0) : null,   // up 3% and above yesterday's high
    at, price: rc.price ?? null, gap: r.gap ?? null, buy, from,
    broke_at: broke ? hhmm(sk.time) : null,
    near: near && near[1] <= buy ? { at: near[0], price: near[1] } : null,   // the closest it came to the buy line
    bars,
  };
}

// {TICKER: chartRow} for every stock the bot watched that day.
export async function buildCharts(env, date, now = new Date(), fetchImpl = fetch, timeoutMs = READ_TIMEOUT_MS) {
  if (chartCache.has(date)) return chartCache.get(date);
  const f = timed(fetchImpl, timeoutMs), dd = `runs/tjl-bot/${date}`;
  const [d, m] = await Promise.all([ghJson(`${dd}/day.json`, env, f), ghJson(`${dd}/morning.json`, env, f)]);
  const rows = { ...((m && m.all_rows) || {}), ...((m && m.final_rows) || {}) }, skipped = (d && d.skipped) || {};
  const names = [...new Set([...((d && d.final) || []), ...Object.keys(skipped)])].filter((t) => rows[t]);
  if (!names.length) return {};
  const [bars, daily] = await Promise.all([sessionBars(names, date, now, env, f, true), settle(dailyHighs(names, date, env, f))]);
  const out = Object.fromEntries(names.map((t) => [t, chartRow(rows[t], skipped[t], bars[t] || [], m.gap_min, (daily.v || {})[t])]));
  if (date < nyClock(now).day && daily.ok && names.every((t) => out[t].bars.length)) chartCache.set(date, out);
  return out;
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
    return "Run started. It takes a minute or two to report here, and only does what is due.";
  }
  throw new Error(`unknown action ${action}`);
}

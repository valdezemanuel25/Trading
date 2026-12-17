// tjl-starter backstop: a close-all a few minutes before the bell that doesn't depend on the GitHub job.
// The bot itself closes everything not carried at 15:50 (flat by 15:51). If the afternoon job never starts (GitHub
// late, a failed test, an expired token), nothing would flatten and the position would sit overnight on its stop.
// At 15:52 ET (12:52 on a half day) the Worker checks the Alpaca PAPER account and closes every position the bot did
// not decide to carry: cancel the ticker's orders (the stop holds the shares), wait until Alpaca has cancelled them,
// then sell at market. If the sale is refused, the stop goes back on, so no share is left without one.
// It never buys to open and never talks to a live account (ALPACA_PAPER is fixed). Switch it off without a deploy by
// setting the Worker variable BACKSTOP_OFF = 1. Optional TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID: a text when it acts.
import { REPO, nyClock } from "./index.js";
import { ALPACA_PAPER, STATE_BRANCH } from "./console.js";

// ET minutes the cron line "52 16,17,19,20 * * MON-FRI" lands on: 12:52 (half-day close 13:00) and 15:52.
export const BACKSTOP_ET = [12 * 60 + 52, 15 * 60 + 52];
export const BACKSTOP_TOLERANCE_MIN = 20;
export const CLOSE_WINDOW_MIN = 10; // acts only if the market is open and closes within this many minutes
const TERMINAL = new Set(["filled", "canceled", "expired", "rejected", "replaced", "done_for_day"]);

// True if this moment is one of the backstop's ET times on a weekday (the other DST line is 1 h off: ignored).
export function backstopDue(date) {
  const ny = nyClock(date);
  if (ny.weekday === "Sat" || ny.weekday === "Sun") return false;
  return BACKSTOP_ET.some((m) => Math.abs(ny.minutes - m) <= BACKSTOP_TOLERANCE_MIN);
}

const sleepMs = (ms) => new Promise((r) => setTimeout(r, ms));

function alpacaClient(env, f) {
  const headers = { "APCA-API-KEY-ID": env.ALPACA_KEY_ID, "APCA-API-SECRET-KEY": env.ALPACA_SECRET_KEY, Accept: "application/json" };
  return async (method, path, body) => {
    const init = { method, headers: body ? { ...headers, "Content-Type": "application/json" } : headers };
    if (body) init.body = JSON.stringify(body);
    const r = await f(ALPACA_PAPER + path, init);
    const t = await r.text();
    let data = null;
    try { data = t ? JSON.parse(t) : null; } catch { data = t; }
    return { status: r.status, ok: r.ok, data };
  };
}

// Tickers the bot decided at 15:45 to hold overnight (book.json on tjl-state: open, carry_date = today).
async function carriedToday(env, day, f) {
  const r = await f(`https://api.github.com/repos/${REPO}/contents/runs/tjl-bot/book.json?ref=${STATE_BRANCH}`, {
    headers: { Accept: "application/vnd.github.raw+json", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "tjl-starter",
      ...(env.GITHUB_TOKEN ? { Authorization: `Bearer ${env.GITHUB_TOKEN}` } : {}) },
  });
  if (r.status === 404) return new Set();
  if (!r.ok) throw new Error(`GitHub book.json: HTTP ${r.status}`);
  const book = JSON.parse(await r.text());
  return new Set(Object.values(book.trades || {}).filter((t) => t.status === "open" && t.carry_date === day).map((t) => t.ticker));
}

async function openOrders(api, sym) {
  const r = await api("GET", `/v2/orders?status=open&nested=true&limit=100&symbols=${encodeURIComponent(sym)}`);
  if (!r.ok) throw new Error(`Alpaca orders ${sym}: HTTP ${r.status}`);
  return (r.data || []).flatMap((o) => [o, ...(o.legs || [])]).filter((o) => !TERMINAL.has(o.status));
}

// Close one position. Returns {sym, result: "closed" | "already flat" | "failed", ...}.
async function closeOne(api, p, ny, sleep) {
  const sym = p.symbol;
  const orders = await openOrders(api, sym);
  const stops = orders.filter((o) => o.side === "sell" && /stop/.test(o.type) && o.stop_price)
    .map((o) => ({ qty: o.qty, stop_price: o.stop_price }));
  for (const o of orders) await api("DELETE", `/v2/orders/${o.id}`); // 422/404 = already done: fine
  let clear = orders.length === 0;
  for (let i = 0; i < 6 && !clear; i++) { await sleep(1000); clear = (await openOrders(api, sym)).length === 0; }
  const pr = await api("GET", `/v2/positions/${encodeURIComponent(sym)}`);
  if (pr.status === 404) return { sym, result: "already flat", note: "no position left after cancelling its orders" };
  if (!pr.ok) return { sym, result: "failed", note: `position read HTTP ${pr.status}`, ...(await putStopsBack(api, sym, stops)) };
  const qty = Number(pr.data.qty);
  const sell = await api("POST", "/v2/orders", {
    symbol: sym, qty: String(Math.abs(qty)), side: qty > 0 ? "sell" : "buy", type: "market", time_in_force: "day",
    client_order_id: `${ny.day}-${sym}-W-X${ny.minutes}`, // W = the Worker's backstop; never matches a bot trade id
  });
  if (!sell.ok) {
    const why = typeof sell.data === "object" && sell.data ? sell.data.message : String(sell.data || "").slice(0, 120);
    return { sym, result: "failed", note: `sale refused HTTP ${sell.status} ${why || ""}`.trim(), ...(await putStopsBack(api, sym, stops)) };
  }
  let o = sell.data;
  for (let i = 0; i < 5 && o.status !== "filled"; i++) {
    await sleep(1000);
    const r = await api("GET", `/v2/orders/${sell.data.id}`);
    if (r.ok) o = r.data;
  }
  return { sym, result: "closed", qty, fill: o.filled_avg_price ? Number(o.filled_avg_price) : null, status: o.status, order_id: sell.data.id };
}

async function putStopsBack(api, sym, stops) {
  const back = [];
  for (const s of stops) {
    const r = await api("POST", "/v2/orders", { symbol: sym, qty: s.qty, side: "sell", type: "stop", stop_price: s.stop_price, time_in_force: "gtc" });
    back.push(r.ok ? `stop ${s.stop_price} x${s.qty} back on` : `STOP NOT RESTORED (HTTP ${r.status})`);
  }
  return { stops: back };
}

export async function telegram(env, text, f) {
  if (!env.TELEGRAM_BOT_TOKEN || !env.TELEGRAM_CHAT_ID) return;
  try {
    await f(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendMessage`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ chat_id: env.TELEGRAM_CHAT_ID, text }),
    });
  } catch (e) {
    console.log(`backstop: telegram failed: ${e.message}`);
  }
}

// Returns {status, text, closed, kept, failed}. status: "off" | "market closed" | "not the close" | "flat" | "acted".
export async function backstop(env, now = new Date(), f = fetch, sleep = sleepMs) {
  const ny = nyClock(now);
  const out = (status, text, extra = {}) => ({ status, text: `${ny.text} backstop: ${text}`, closed: [], kept: [], failed: [], ...extra });
  if (String(env.BACKSTOP_OFF || "") === "1") return out("off", "switched off (BACKSTOP_OFF=1), nothing done");
  if (!env.ALPACA_KEY_ID || !env.ALPACA_SECRET_KEY) throw new Error("backstop: ALPACA_KEY_ID / ALPACA_SECRET_KEY are not set on the Worker");
  const api = alpacaClient(env, f);
  const clock = await api("GET", "/v2/clock");
  if (!clock.ok) throw new Error(`backstop: Alpaca clock HTTP ${clock.status}`);
  if (!clock.data.is_open) return out("market closed", "market is closed, nothing done");
  const toClose = (new Date(clock.data.next_close).getTime() - now.getTime()) / 60000;
  if (toClose > CLOSE_WINDOW_MIN) return out("not the close", `market closes in ${Math.round(toClose)} min, not today's close slot`);
  const pr = await api("GET", "/v2/positions");
  if (!pr.ok) throw new Error(`backstop: Alpaca positions HTTP ${pr.status}`);
  const positions = (pr.data || []).filter((p) => Number(p.qty) !== 0);
  if (!positions.length) return out("flat", "account flat, nothing to do");

  let carried = new Set();
  let bookNote = "";
  try {
    carried = await carriedToday(env, ny.day, f);
  } catch (e) {
    bookNote = ` Could not read the bot's book (${e.message}), so no position counts as carried.`;
  }
  const kept = positions.filter((p) => carried.has(p.symbol)).map((p) => p.symbol);
  const results = [];
  for (const p of positions.filter((x) => !carried.has(x.symbol))) {
    try {
      results.push(await closeOne(api, p, ny, sleep));
    } catch (e) {
      results.push({ sym: p.symbol, result: "failed", note: e.message });
    }
  }
  const closed = results.filter((r) => r.result === "closed");
  const failed = results.filter((r) => r.result === "failed");
  const flat = results.filter((r) => r.result === "already flat");
  const parts = [];
  if (closed.length) parts.push(`closed ${closed.map((r) => `${r.sym} ${r.qty} @ ${r.fill ?? r.status}`).join(", ")}`);
  if (flat.length) parts.push(`already flat ${flat.map((r) => r.sym).join(", ")}`);
  if (failed.length) parts.push(`FAILED ${failed.map((r) => `${r.sym} (${r.note}${r.stops ? `; ${r.stops.join(", ")}` : ""})`).join(", ")}`);
  if (kept.length) parts.push(`kept (carried by the bot's 15:45 decision) ${kept.join(", ")}`);
  const text = `${parts.join("; ")}.${bookNote}`;
  if (closed.length || failed.length) {
    await telegram(env, `TJL backstop ${ny.text}: the bot was not flat before the close. ${text}${failed.length ? " Close what is left in the Alpaca app." : ""}`, f);
  }
  return out("acted", text, { closed, kept, failed, flat });
}

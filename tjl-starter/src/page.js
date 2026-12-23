// The console page served at / (behind Cloudflare Access). Only interpolate static source here.
import { SHADOW_CSS, SHADOW_SCRIPT } from "./shadow-view.js";
export const PAGE = String.raw`<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex">
<meta name="theme-color" content="#1d2733">
<title>TJL Bot</title>
<!-- iPhone home-screen app. The icon comes from this public repo because Cloudflare Access covers every path here. -->
<link rel="apple-touch-icon" sizes="180x180" href="https://raw.githubusercontent.com/valdezemanuel25/Trading/main/tjl-starter/icon/apple-touch-icon.png">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="TJL Bot">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@75..125,400..800&display=swap" rel="stylesheet">
<style>
/* One screen, one question: what is the bot doing? The app icon is the design: a white price line, a dotted level it has
   to break, a green dot for "now", on slate. Dark always, like the icon. Colour is only ever state: green up or target,
   red loss or stop, amber needs a look. Home is today only. Trades and Monitored are plain lists, one line of facts per
   stock; logs and longer reasons stay off this page on purpose (user, 2026-12-22). */
:root{color-scheme:dark;--ink:#f2f5f8;--soft:#a9b6c7;--line:#2f3d4d;--up:#4fe0a3;--down:#ff8a83;--warn:#f2b35b;--rim:#151e28}
*{box-sizing:border-box;min-width:0}
[hidden]{display:none!important}
html{background:#0c1117;-webkit-text-size-adjust:100%}
body{margin:0;min-height:100vh;min-height:100dvh;color:var(--ink);background:linear-gradient(#1d2733,#0c1117 90%);font:18px/1.45 Archivo,system-ui,sans-serif;font-variant-numeric:tabular-nums}
h1,h2,p,dl,dd{margin:0}
button{font:inherit;color:inherit}
a{color:inherit;text-underline-offset:3px}
:focus-visible{outline:2px solid var(--up);outline-offset:3px;border-radius:4px}
.up{color:var(--up)}.down{color:var(--down)}.warn{color:var(--warn)}
.wrap{max-width:1040px;margin:0 auto;padding:max(14px,env(safe-area-inset-top,0px)) max(20px,env(safe-area-inset-right,0px)) calc(104px + env(safe-area-inset-bottom,0px)) max(20px,env(safe-area-inset-left,0px))}
.bar{display:flex;align-items:center;justify-content:space-between}
.btn{border:1px solid #5b6c81;background:transparent;border-radius:999px;padding:0 22px;min-height:44px;font-size:17px;font-weight:600;cursor:pointer;white-space:nowrap}
.btn:hover{border-color:var(--ink)}
.btn.solid{background:var(--ink);color:#0c1117;border-color:var(--ink)}
.btn:disabled{opacity:.6;cursor:default}
.say{padding:26px 0 30px}
h1{font-size:clamp(34px,7vw,60px);line-height:1.05;font-weight:700;font-stretch:112%;letter-spacing:-.015em}
.say h1{max-width:18ch;text-wrap:balance}
.say p{margin-top:12px;max-width:44ch;color:var(--soft);font-size:19px;text-wrap:pretty}
.say .btn{margin-top:20px}
.plots{display:grid;grid-template-columns:minmax(0,1fr);gap:26px 56px}
.head{display:flex;justify-content:space-between;align-items:baseline;gap:12px}
.head h2{font-size:26px;font-weight:700;font-stretch:118%;line-height:1.2}
.head b{font-size:19px;font-weight:600;white-space:nowrap}
.plot{position:relative;margin-top:6px;touch-action:pan-y}
.plot svg{display:block;width:100%;overflow:visible}
.plot text{font:500 14px Archivo,system-ui,sans-serif;fill:var(--soft)}
.plot text.v{fill:var(--ink);font-size:16px;font-weight:600}
.pulse{transform-box:fill-box;transform-origin:center;animation:pulse 2.4s ease-out infinite}
@keyframes pulse{from{transform:scale(1);opacity:.5}70%,to{transform:scale(2.6);opacity:0}}
@media(prefers-reduced-motion:reduce){.pulse{animation:none;opacity:0}}
.tip{position:absolute;top:-6px;pointer-events:none;background:var(--ink);color:#0c1117;border-radius:6px;padding:3px 9px;font-size:14px;font-weight:600;white-space:nowrap;transform:translateX(-50%)}
.facts{display:grid;grid-template-columns:repeat(3,auto);justify-content:space-between;gap:14px;margin-top:30px;padding-top:20px;border-top:1px solid var(--line)}
.facts dt{font-size:16px;color:var(--soft)}
.facts dd{font-size:clamp(21px,5.6vw,32px);font-weight:650;line-height:1.3;white-space:nowrap}
@media(min-width:820px){.two{grid-template-columns:repeat(2,minmax(0,1fr))}.say{padding:44px 0 46px}.facts{margin-top:48px;justify-content:start;gap:96px}}
.list h1{padding:26px 0 0}
.list>p{margin:12px 0 26px;color:var(--soft);font-size:19px}
.list h2{margin-top:30px;font-size:16px;font-weight:500;color:var(--soft)}
.list ul{list-style:none;margin:0;padding:0;max-width:680px}
.list li{display:grid;grid-template-columns:1fr auto;gap:2px 16px;align-items:baseline;padding:15px 0;border-bottom:1px solid var(--line)}
.list li:last-child{border:0}
.list li b{font-size:22px;font-weight:700;font-stretch:118%;line-height:1.25}
.list li strong{font-size:20px;font-weight:650;white-space:nowrap}
.list li span{color:var(--soft);font-size:16px}
.list li span+span{text-align:right}
.list li .wide{grid-column:1/-1}
.list .btn{margin-top:24px}
.list details{max-width:680px;border-bottom:1px solid var(--line)}
.list details:last-of-type{border:0}
.list summary{position:relative;list-style:none;cursor:pointer;padding:15px 34px 15px 0;-webkit-tap-highlight-color:transparent}
.list summary::-webkit-details-marker{display:none}
.list summary::after{content:"";position:absolute;right:6px;top:25px;width:9px;height:9px;border:solid var(--soft);border-width:0 2px 2px 0;transform:rotate(45deg)}
.list details[open] summary::after{top:30px;transform:rotate(-135deg)}
.list summary b{display:block;font-size:22px;font-weight:700;font-stretch:118%;line-height:1.25}
.list summary span{color:var(--soft);font-size:16px}
.key{padding:10px 0 22px;color:var(--soft);font-size:16px}
.key p{display:grid;grid-template-columns:14px 1fr;gap:10px;align-items:baseline}
.key svg{align-self:center}
/* Glass menu, a sliding pill (user's picks: Framer's FloatingPillNavigation for the shape, React Bits' GlassSurface for the
   glass). /glass.js draws the real glass and then sets .gl; until then, or if it can't, this CSS is the glass. */
.menu{position:fixed;z-index:2;left:50%;bottom:max(14px,calc(env(safe-area-inset-bottom,0px) - 6px));transform:translateX(-50%);border-radius:999px;background:linear-gradient(#ffffff24,#ffffff0f),#1d2733a6;-webkit-backdrop-filter:blur(9px) saturate(1.6);backdrop-filter:blur(9px) saturate(1.6);box-shadow:inset 0 0 0 1px #ffffff1f,inset 0 1px 0 #ffffff47,0 12px 36px #0009}
.menu>div:last-child{position:relative;display:flex;padding:6px}
.glass-stage{position:absolute;inset:0;contain:layout;pointer-events:none}
.glass-stage canvas{position:absolute;top:0;left:0;max-width:none}
.menu.gl,.menu .gl{background:none!important;box-shadow:none!important;-webkit-backdrop-filter:none;backdrop-filter:none}
.menu button{position:relative;border:0;background:none;border-radius:999px;padding:0 clamp(13px,5.6vw,24px);min-height:46px;font-size:17px;font-weight:600;letter-spacing:-.01em;color:#d3dbe5;cursor:pointer;white-space:nowrap;-webkit-tap-highlight-color:transparent;user-select:none;-webkit-user-select:none;transition:color .25s}
.menu button[aria-current]{color:#fff}
.menu i{position:absolute;display:block;top:6px;left:0;height:46px;border-radius:999px;background:linear-gradient(#ffffff42,#ffffff26);box-shadow:inset 0 1px 0 #ffffff59,0 2px 8px #0005}
.menu.on i{transition:transform .32s cubic-bezier(.2,.9,.25,1),width .32s cubic-bezier(.2,.9,.25,1)}
.menu .alert::after{content:"";position:absolute;top:9px;right:9px;width:8px;height:8px;border-radius:50%;background:var(--warn)}
@media(prefers-reduced-motion:reduce){.menu.on i{transition:none}}
@media(prefers-reduced-transparency:reduce){.menu:not(.gl){background:#2a3746;-webkit-backdrop-filter:none;backdrop-filter:none}}
dialog{border:0;border-radius:16px;background:#1d2733;color:var(--ink);padding:26px;width:min(420px,calc(100vw - 40px));box-shadow:0 24px 80px #0008}
dialog::backdrop{background:#060a0eb3}
dialog h2{font-size:24px;font-weight:700;line-height:1.2}
dialog p{margin-top:8px;color:var(--soft)}
dialog div{display:flex;flex-wrap:wrap;gap:10px;margin-top:22px}
${SHADOW_CSS}
</style>
</head>
<body>
<div class="wrap">
  <header class="bar"><svg width="34" height="28" viewBox="0 0 34 28" role="img" aria-label="TJL Bot"><path d="M2 11h30" stroke="#8494a8" stroke-width="2.4" stroke-dasharray="0 5" stroke-linecap="round"/><path d="M3 25l8-8 6 6L28 6" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/><circle cx="28.5" cy="5" r="4.5" fill="#4fe0a3"/></svg><button class="btn" id="pause" data-do="pause" hidden>Pause</button></header>
  <main id="home">
    <div class="say" role="status"><h1 id="say">Loading</h1><p id="say2"></p><button class="btn solid" id="start" data-do="run" hidden>Start the bot</button></div>
    <div class="plots" id="plots"></div>
    <dl class="facts" id="facts"></dl>
  </main>
  <main class="list" id="trades" hidden></main>
  <main class="list" id="monitored" hidden></main>
  <main id="shadow" hidden>
    <h1>Shadow strategies</h1>
    <p id="shadow-state" role="status">Loading simulations…</p>
    <div id="shadow-body"></div>
  </main>
</div>
<nav class="menu" id="menu" aria-label="Pages"><div><i id="pill"><span></span></i><button data-tab="home" aria-current="page">Home</button><button data-tab="trades">Trades</button><button data-tab="monitored">Monitored</button><button data-tab="shadow" aria-label="Shadow strategies">Shadow</button></div></nav>
<dialog id="dlg" aria-labelledby="dlg-t"><h2 id="dlg-t"></h2><p id="dlg-p"></p><div><button class="btn solid" id="dlg-ok"></button><button class="btn" id="dlg-no">Cancel</button></div></dialog>

<script>
(function () {
  var S = null, lastOk = 0, tab = 'home';
  function $(id) { return document.getElementById(id); }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function set(id, t) { $(id).textContent = t; }

  // The bot runs on New York time; the page shows the reader's own time, one clock only.
  function parts(tz) { var o = {}; new Intl.DateTimeFormat('en-US', { timeZone: tz, hour: 'numeric', minute: 'numeric', weekday: 'short', hourCycle: 'h23' }).formatToParts(new Date()).forEach(function (x) { o[x.type] = x.value; }); return { min: +o.hour * 60 + +o.minute, wd: o.weekday }; }
  function ny() { return parts('America/New_York'); }
  function mine(etMin) { var m = (etMin + parts().min - ny().min + 2880) % 1440, h = Math.floor(m / 60), k = m % 60; return (h % 12 || 12) + ':' + (k < 10 ? '0' : '') + k + (h >= 12 ? ' PM' : ' AM'); }
  function dayName(d) { return new Date(d + 'T12:00:00Z').toLocaleDateString('en-US', { timeZone: 'UTC', weekday: 'long' }); }

  function usd(x) { return x == null || isNaN(x) ? '?' : '$' + Math.abs(x).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }
  function signed(x) { return x == null || isNaN(x) ? '?' : (x < -0.004 ? '\u2212' : x > 0.004 ? '+' : '') + usd(x); }
  function moved(x) { return Math.abs(x) < 0.005 ? 'even' : (x > 0 ? 'up ' : 'down ') + usd(x); }
  function tone(x) { return x > 0.004 ? 'up' : x < -0.004 ? 'down' : ''; }
  function and(a) { return a.length < 2 ? a.join('') : a.slice(0, -1).join(', ') + ' and ' + a[a.length - 1]; }

  function live() { return S.session === S.today; }
  function tradesToday() { return live() ? (S.trades || []).filter(function (t) { return t.id.indexOf(S.today) === 0; }) : []; }
  function symbols(a) { return and(a.map(function (p) { return p.symbol; })); }
  function next() { var r = S.next_start; return r && r.day > S.today ? 'Starts again ' + dayName(r.day) + ' at ' + mine(r.et_minutes) + '.' : 'Starts again next trading day.'; }

  // What is going on: [tone, headline, one line, stocks to draw, offer "Start the bot"]. Problems first.
  function now() {
    var fl = S.flags || {}, d = S.day || {}, pos = S.positions || [], t = ny(), src = S.sources, done = tradesToday();
    var wkday = t.wd !== 'Sat' && t.wd !== 'Sun', open = wkday && t.min >= 570 && t.min < 960;
    var held = pos.map(function (p) { return p.symbol; }), traded = done.map(function (x) { return x.ticker; });
    if (!src.state.ok) return ['warn', 'Can\'t reach the bot', 'Trying again every minute. Your stops still work.', held];
    if (fl.flatten) return ['down', 'Selling everything', 'The close-all switch is on.', held];
    if (live() && d.halted) return ['down', 'Stopped for today', 'A safety limit was hit. ' + next(), held.concat(traded)];
    if (!src.broker.ok) return ['warn', 'Can\'t reach the paper account', 'Trying again every minute. Your stops still work.', []];
    var naked = !src.stops.ok ? [] : pos.filter(function (p) { return p.stop == null; });
    if (naked.length && open) return ['down', symbols(naked) + ' has no stop', 'The bot should fix this within a minute. If not, sell it in the Alpaca app.', held];
    if (fl.halt) return ['warn', 'Paused', pos.length ? 'Still holding ' + symbols(pos) + '. No new buys.' : 'No new buys until you press Resume.', held];
    var left = (d.final || []).filter(function (x) { return traded.indexOf(x) < 0 && !(S.watch || []).some(function (w) { return w.ticker === x && w.trap; }); });
    if (live() && !S.market_closed && d.plan_done && !d.eod_done && d.last_tick && open && (pos.length || t.min < 720 || (left.length && t.min < 930))) {
      var age = Math.round((Date.now() - new Date(d.last_tick)) / 60000);   // it normally reports every 10 minutes
      if (age > 25) return ['warn', 'The bot went quiet', 'No update for ' + age + ' minutes.' + (pos.length ? ' Your stops still work.' : ''), held, 1];
    }
    if (pos.length) return ['', 'Holding ' + symbols(pos) + ', ' + moved(pos.reduce(function (a, p) { return a + (p.upl || 0); }, 0)), 'It sells at the red line' + ((S.trades || []).some(function (x) { return x.status === 'open' && x.target; }) ? ' and takes some profit at the green one.' : '.'), held];
    if (S.market_closed) return ['', 'Market closed today', next(), []];
    if (!live() || !d.plan_done) {
      if (wkday && t.min < 565) return ['', 'Not started yet', 'It picks stocks at ' + mine(555) + '.', []];
      if (open || (live() && wkday && t.min < 960)) return ['warn', 'No stock picks yet today', 'They were due at ' + mine(555) + '.', [], 1];
      return ['', 'Done for ' + (wkday ? 'today' : 'the week'), next(), []];
    }
    if (d.eod_done || t.min >= 960) return ['', done.length ? 'Done for today, ' + moved(S.account.day_pnl) : 'Done for today, no trades', next(), traded];
    if (done.length >= S.limits.max_trades_per_day || (left.length && t.min >= 930)) return ['', 'Done buying for today', done.length ? 'Everything is sold.' : 'Nothing was bought.', traded];
    if (left.length) return ['', 'Watching ' + and(left), 'It buys if ' + (left.length > 1 ? 'one' : 'it') + ' breaks above the dotted line on strong volume' + (t.min < 600 ? ', from ' + mine(600) + '.' : ', until ' + mine(930) + '.'), left];
    if (t.min < 720) return ['', 'Looking for a stock', 'None fits the rules yet. It keeps checking until ' + mine(720) + '.', traded];
    return ['', done.length ? 'Holding nothing' : 'No trades today', done.length ? 'Today\'s trade is sold.' : 'No stock fit the rules.', traded];
  }

  // ---- price chart: white line, dotted level, green dot (the app icon, with real numbers) ----
  var PM = {};
  function model(w) {
    var t = (S.trades || []).filter(function (x) { return x.ticker === w.ticker; }).pop() || null;
    var p = (S.positions || []).filter(function (x) { return x.symbol === w.ticker; })[0] || null, last = w.bars[w.bars.length - 1];
    return { w: w, t: t, p: p, px: p && p.price ? p.price : last ? last[1] : null, bars: w.bars, sold: !!(t && t.status === 'closed' && !p) };
  }
  function drawPlot(m, W, H) {
    var top = 14, bot = 22, right = 88, w = m.w, t = m.t, lines = [], labs = [];
    var X = function (min) { return 6 + (min - 570) / 390 * (W - right - 6); };
    if (m.sold) lines.push({ v: t.fill, k: 'Bought', c: 'var(--soft)', dash: 1 }, { v: t.exit_px, k: 'Sold' });
    else if (m.p || t) {
      if (t && t.target) lines.push({ v: t.target, k: 'Target', c: 'var(--up)' });
      var st = m.p && S.sources.stops.ok ? m.p.stop : t && t.stop;   // the broker's stop: a missing one is never drawn
       if (st) lines.push({ v: st, k: 'Stop', c: 'var(--down)' });
    } else if (w.level) lines.push({ v: w.level, k: 'Buys above', c: 'var(--soft)', dash: 1 });
    lines = lines.filter(function (l) { return l.v; });
    var vals = lines.map(function (l) { return l.v; }).concat(m.bars.map(function (b) { return b[1]; }), m.px ? [m.px] : []);
    if (!vals.length) return '';
    var lo = Math.min.apply(null, vals), hi = Math.max.apply(null, vals), pad = (hi - lo) * 0.06 || hi * 0.01; lo -= pad; hi += pad;
    var Y = function (v) { return top + (hi - v) / (hi - lo) * (H - top - bot); };
    var o = '<svg height="' + H + '" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + esc(w.ticker + ' price today. ' + lines.map(function (l) { return l.k + ' ' + usd(l.v); }).join(', ') + (m.px && !m.sold ? '. Now ' + usd(m.px) : '')) + '">';
    o += '<text x="6" y="' + (H - 2) + '">' + mine(570).replace(/ .M/, '') + '</text><text x="' + (W - right) + '" y="' + (H - 2) + '" text-anchor="end">' + mine(960).replace(/ .M/, '') + '</text>';
    lines.forEach(function (l) {
      if (l.c) o += '<line x1="6" x2="' + (W - right) + '" y1="' + Y(l.v) + '" y2="' + Y(l.v) + '" stroke="' + l.c + '" stroke-width="' + (l.dash ? 3.5 : 2) + '" stroke-linecap="round"' + (l.dash ? ' stroke-dasharray="0 8"' : '') + '/>';
      labs.push({ y: Y(l.v), a: l.k, b: usd(l.v) });
    });
    if (m.bars.length) {
      var pts = m.bars.map(function (b) { return [X(b[0]), Y(b[1])]; }), q = pts[pts.length - 1];
      if (!m.sold) q[1] = Y(m.px);
      o += '<polyline fill="none" stroke="#fff" stroke-width="3" stroke-linejoin="round" stroke-linecap="round" points="' + pts.map(function (z) { return z[0].toFixed(1) + ',' + z[1].toFixed(1); }).join(' ') + '"/>';
      if (m.sold) { if (t.entry_min) o += dot(X(t.entry_min), Y(t.fill), '#fff', 6); if (t.exit_min) o += dot(X(Math.min(t.exit_min, 960)), Y(t.exit_px), t.pnl >= 0 ? 'var(--up)' : 'var(--down)', 7); }
      else { o += '<circle class="pulse" cx="' + q[0] + '" cy="' + q[1] + '" r="7" fill="var(--up)"/>' + dot(q[0], q[1], 'var(--up)', 7); labs.push({ y: q[1], a: 'Now', b: usd(m.px) }); }
    } else o += '<text x="' + ((W - right) / 2) + '" y="' + (H / 2 - 22) + '" text-anchor="middle">' + (S.sources.prices.ok ? 'Prices start at ' + mine(570) : 'Prices unavailable right now') + '</text>';
    o += sideLabels(labs, W - right + 12, H);
    PM[w.ticker] = { bars: m.bars, X: X, Y: Y, end: W - right, H: H };
    return o + '<g class="cross"></g></svg>';
  }
  function sideLabels(labs, x, H) {   // two-line labels on the right, pushed apart so they never overlap
    labs.sort(function (a, b) { return a.y - b.y; });
    labs.forEach(function (l, i) { l.p = Math.max(l.y, i ? labs[i - 1].p + 36 : 12); });
    for (var i = labs.length - 1, lim = H - 18; i >= 0; i--) { if (labs[i].p > lim) labs[i].p = lim; lim = labs[i].p - 36; }
    return labs.map(function (l) { return '<text x="' + x + '" y="' + (l.p - 2) + '">' + l.a + '</text><text class="v" x="' + x + '" y="' + (l.p + 15) + '">' + l.b + '</text>'; }).join('');
  }
  function dot(x, y, f, r) { return '<circle cx="' + x.toFixed(1) + '" cy="' + y.toFixed(1) + '" r="' + r + '" fill="' + f + '" stroke="var(--rim)" stroke-width="3"/>'; }
  function side(m) {   // the one number beside the ticker
    var x = m.p ? m.p.upl : m.sold ? m.t.pnl : null;
    if (x != null) return '<b class="' + tone(x) + '">' + signed(x) + '</b>';
    if (m.w.level && m.px) { var g = m.w.level - m.px; return '<b>' + (g > 0.005 ? usd(g) + ' to go' : 'At the line') + '</b>'; }
    return '';
  }
  function drawPlots(show) {
    var ms = (S.watch || []).filter(function (w) { return show.indexOf(w.ticker) >= 0; }).map(model), box = $('plots');
    box.hidden = !ms.length; box.className = 'plots' + (ms.length > 1 ? ' two' : '');
    box.innerHTML = ms.map(function (m) { return '<article><div class="head"><h2>' + esc(m.w.ticker) + '</h2>' + side(m) + '</div><div class="plot" data-t="' + esc(m.w.ticker) + '"></div></article>'; }).join('');
    var H = ms.length > 1 ? (innerWidth < 820 ? 152 : 230) : innerWidth < 820 ? 230 : 280;
    box.querySelectorAll('.plot').forEach(function (el, i) { el.innerHTML = drawPlot(ms[i], el.clientWidth, H); });
  }
  document.addEventListener('pointermove', function (e) {
    var el = e.target.closest('.plot'); if (!el) return;
    var o = PM[el.dataset.t], x = e.clientX - el.getBoundingClientRect().left; if (!o || !o.bars.length || x > o.end) { untip(el); return; }
    var b = o.bars.reduce(function (a, c) { return Math.abs(o.X(c[0]) - x) < Math.abs(o.X(a[0]) - x) ? c : a; }), bx = o.X(b[0]);
    el.querySelector('.cross').innerHTML = '<line x1="' + bx + '" x2="' + bx + '" y1="22" y2="' + (o.H - 22) + '" stroke="var(--soft)"/>' + dot(bx, o.Y(b[1]), '#fff', 6);
    var t = el.querySelector('.tip'); if (!t) { t = document.createElement('div'); t.className = 'tip'; el.append(t); }
    t.textContent = mine(b[0]) + '  ' + usd(b[1]); t.style.left = Math.max(66, Math.min(el.clientWidth - 66, bx)) + 'px';
  });
  document.addEventListener('pointerout', function (e) { var el = e.target.closest('.plot'); if (el && !el.contains(e.relatedTarget)) untip(el); });
  function untip(el) { var t = el.querySelector('.tip'), c = el.querySelector('.cross'); if (t) t.remove(); if (c) c.innerHTML = ''; }

  function drawFacts() {
    var r = S.account ? (live() ? S.account.day_pnl : 0) : null, T = S.test, k = tradesToday().length;
    function f(l, v, c) { return '<div><dt>' + l + '</dt><dd class="' + (c || '') + '">' + v + '</dd></div>'; }
    $('facts').innerHTML = f('Today', signed(r), tone(r)) + f('All trades', T ? signed(T.net) : '?', T ? tone(T.net) : '') + f('Trades so far', T ? T.trades + ' of ' + Math.max(T.trades, S.limits.test_trades) : '?');
  }

  function render() {
    var x = now(), halt = S.flags.halt, p = $('pause');
    set('say', x[1]); $('say').className = x[0]; set('say2', x[2]); $('start').hidden = !x[4];
    p.hidden = tab === 'shadow' || !S.sources.state.ok; p.textContent = halt ? 'Resume' : 'Pause'; p.dataset.do = halt ? 'resume' : 'pause'; p.className = 'btn' + (halt ? ' solid' : '');
    $('menu').querySelector('[data-tab=home]').className = x[0] ? 'alert' : '';   // a problem on Home shows from the other tabs too
    if (tab === 'home') { drawPlots(x[3]); drawFacts(); }
  }

  // ---- pause / resume / start: always asks first ----
  var ASK = {
    pause: ['Pause new buys?', 'Anything you hold keeps its stop.', 'Pause', 'Paused'],
    resume: ['Let the bot buy again?', 'It takes about a minute.', 'Resume', 'Resumed'],
    run: ['Start the bot now?', 'It only does what is due, so this is always safe.', 'Start', 'Starting'] };
  var dlg = $('dlg'), doing = null;
  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-do]'); if (!b) return;
    doing = b.dataset.do; var q = ASK[doing]; set('dlg-t', q[0]); set('dlg-p', q[1]); set('dlg-ok', q[2]); $('dlg-ok').hidden = false; $('dlg-ok').disabled = false; set('dlg-no', 'Cancel'); dlg.showModal();
  });
  $('dlg-no').addEventListener('click', function () { dlg.close(); });
  $('dlg-ok').addEventListener('click', function () {
    var ok = $('dlg-ok'), id = doing; ok.disabled = true; ok.textContent = 'Sending\u2026';
    fetch('/api/' + id, { method: 'POST', headers: { 'X-Console': '1' }, signal: AbortSignal.timeout(40000) })
      .then(function (r) { return r.json().catch(function () { return { ok: false, message: 'No clear answer (HTTP ' + r.status + '). Reload before trying again.' }; }); })
      .catch(function () { return { ok: false, message: 'No connection. Reload before trying again.' }; })
      .then(function (j) {
        if (doing !== id) return;
        set('dlg-t', j.ok ? ASK[id][3] : 'That did not work'); set('dlg-p', j.ok ? 'The bot picks this up in about a minute.' : j.message); ok.hidden = true; set('dlg-no', 'Done');
        setTimeout(load, 1500);
      });
  });

  // ---- Trades and Monitored ----
  var H = null, older = [], more = null, histBad = false, busy = false;
  function dayText(d) { return new Date(d + 'T12:00:00Z').toLocaleDateString('en-US', { timeZone: 'UTC', weekday: 'short', month: 'short', day: 'numeric' }); }
  function page(id, title, sub, body) { $(id).innerHTML = '<h1>' + title + '</h1><p>' + sub + '</p>' + body; }
  function drawList() {
    if (tab === 'home' || tab === 'shadow') return;
    var name = tab === 'trades' ? 'Trades' : 'Monitored';
    if (!H) { page(tab, name, histBad ? 'Could not load. Trying again every minute.' : 'Loading', ''); return; }
    if (tab === 'trades') {
      var shut = H.trades.filter(function (t) { return !t.open && t.pnl != null; }), net = shut.reduce(function (a, t) { return a + t.pnl; }, 0);
      page(tab, name, H.trades.length ? H.trades.length + ' filled, <span class="' + tone(net) + '">' + signed(net) + '</span> in total' : 'No trades filled yet.', '<ul>' + H.trades.map(function (t) {
        return '<li><b>' + esc(t.ticker) + '</b>' + (t.open ? '<strong>Holding</strong>' : '<strong class="' + tone(t.pnl) + '">' + signed(t.pnl) + '</strong>') +
          '<span>' + (t.qty ? t.qty + (t.qty === 1 ? ' share, ' : ' shares, ') : '') + usd(t.fill) + (t.open || t.exit_px == null ? '' : ' to ' + usd(t.exit_px)) + '</span><span>' + dayText(t.date).replace(/^\w+, /, '') + '</span></li>';
      }).join('') + '</ul>');
      return;
    }
    var days = H.days.concat(older);
    if (days.length && !newest) { newest = days[0].date; days[0].names.forEach(function (n) { shown[newest + n.ticker] = true; }); }   // the latest day starts open
    page(tab, name, days.length ? 'Watched but never bought. Tap a stock for its chart.' : 'Nothing yet.', days.map(function (d) {
      return '<h2>' + (S && d.date === S.today ? 'Today' : dayText(d.date)) + '</h2>' + d.names.map(function (n) {
        var k = d.date + n.ticker;
        return '<details data-k="' + esc(k) + '" data-d="' + d.date + '" data-t="' + esc(n.ticker) + '"' + (shown[k] ? ' open' : '') + '><summary><b>' + esc(n.ticker) + '</b><span>' + esc(n.why) + '</span></summary><div class="plot" data-t="' + esc(k) + '"></div><div class="key"></div></details>';
      }).join('');
    }).join('') + (H.unread ? '<h2>Some days could not be read. Trying again every minute.</h2>' : '') + (more ? '<button class="btn" id="older"' + (busy ? ' disabled' : '') + '>' + (busy ? 'Loading' : 'Show older') + '</button>' : ''));
    $('monitored').querySelectorAll('details[open]').forEach(drawWatched);
  }

  // One watched stock: the line that put it on watch, the line it had to break, and where it broke it or came closest.
  var charts = {}, shown = {}, newest = null;
  function needCharts(d) {
    var c = charts[d], old = c ? Date.now() - c.at : 0;
    if (c && (c.busy || old < 50000 || (c.v && !(S && d === S.today)))) return;   // a finished day never changes
    charts[d] = c = { v: c && c.v, at: Date.now(), busy: true };
    get('/api/charts?date=' + d).then(function (j) { c.v = j; c.bad = false; }).catch(function (e) { console.error(e); c.bad = true; })
      .then(function () { c.busy = false; $('monitored').querySelectorAll('details[open][data-d="' + d + '"]').forEach(drawWatched); });
  }
  function drawWatched(el) {
    var d = el.dataset.d, c, r, box = el.querySelector('.plot'), key = el.querySelector('.key');
    needCharts(d); c = charts[d]; r = c.v && c.v[el.dataset.t];
    if (!r || !r.bars.length) { box.innerHTML = ''; key.textContent = c.busy && !c.v ? 'Loading the chart' : c.bad && !c.v ? 'Could not load the chart. Trying again every minute.' : 'No prices for this chart yet.'; return; }
    var W = box.clientWidth, H = innerWidth < 820 ? 230 : 260, top = 14, bot = 22, end = W - 88, labs = [];
    var X = function (min) { return 6 + (min - 480) / 480 * (end - 6); };
    var old = r.old_high, sold = r.sellers, vals = [r.watch, r.buy, old && old.price].filter(Boolean); r.bars.forEach(function (b) { vals.push(b[1], b[3]); });
    var lo = Math.min.apply(null, vals), hi = Math.max.apply(null, vals), pad = (hi - lo) * 0.06 || hi * 0.01; lo -= pad; hi += pad;
    var Y = function (v) { return top + (hi - v) / (hi - lo) * (H - top - bot); };
    var level = function (v, a, b, name, c) {
      if (!v) return '';
      labs.push({ y: Y(v), a: name, b: usd(v) });
      return '<line x1="' + a + '" x2="' + b + '" y1="' + Y(v) + '" y2="' + Y(v) + '" stroke="' + c + '" stroke-width="3.5" stroke-linecap="round" stroke-dasharray="0 8"/>';
    };
    var first = r.bars.filter(function (b) { return b[0] + 5 <= r.at; }).pop() || r.bars[0];
    var marks = [{ m: r.at, v: r.price || first[2], f: 'var(--soft)', t: 'Put on watch at ' + mine(r.at) + (r.gap ? ', up ' + (r.gap * 100).toFixed(1) + '% from yesterday' : '') }];
    if (r.broke_at) marks.push({ m: r.broke_at, v: r.buy, f: 'var(--warn)', t: 'Crossed the buy line at ' + mine(r.broke_at) });
    else if (r.near && !(sold && sold.at === r.near.at)) marks.push({ m: r.near.at + 2.5, v: r.near.price, f: 'var(--warn)', t: 'Closest once it could buy: ' + mine(r.near.at) + ', ' + usd(r.buy - r.near.price) + ' under the buy line' });
    if (sold) marks.push({ m: sold.at + 2.5, v: sold.price, f: 'var(--down)', t: 'Sellers took over around ' + mine(sold.at) + ' at ' + usd(sold.price) + (r.near && r.near.at === sold.at ? ', ' + usd(r.buy - sold.price) + ' under the buy line' : '') + ', then down ' + (-sold.fall * 100).toFixed(1) + '% by ' + mine(sold.low_at) });
    marks.sort(function (a, b) { return a.m - b.m; });
    if (old) marks.push({ line: 1, f: 'var(--down)', t: 'It also turned down at ' + usd(old.price) + ' on ' + dayText(old.date).replace(/^\w+, /, '') });
    var o = '<svg height="' + H + '" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + esc(el.dataset.t + ' price that day. ' + marks.map(function (k) { return k.t; }).join('. ')) + '">';
    [[480, 'start'], [600, 'middle'], [960, 'end']].forEach(function (t) { o += '<text x="' + X(t[0]) + '" y="' + (H - 2) + '" text-anchor="' + t[1] + '">' + mine(t[0]).replace(/ .M/, '') + '</text>'; });
    // thin strokes are each bar's low to high: the buy line is set by a high, which the line of closes never shows
    o += '<path stroke="#fff" stroke-opacity=".35" stroke-width="1.5" d="' + r.bars.map(function (b) { return 'M' + X(b[0] + 2.5).toFixed(1) + ' ' + Y(b[1]).toFixed(1) + 'V' + Y(b[3]).toFixed(1); }).join('') + '"/>';
    o += '<polyline fill="none" stroke="#fff" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round" points="' + r.bars.map(function (b) { return X(b[0] + 5).toFixed(1) + ',' + Y(b[2]).toFixed(1); }).join(' ') + '"/>';
    o += level(r.watch, X(480), end, 'Watch line', 'var(--soft)') + level(r.buy, X(r.from), X(930), 'Buy line', 'var(--up)') + (old ? level(old.price, X(480), end, 'Old high', 'var(--down)') : '');
    marks.forEach(function (k) { if (!k.line) o += dot(X(k.m), Y(k.v), k.f, 7); });
    PM[el.dataset.k] = { bars: r.bars.map(function (b) { return [b[0] + 5, b[2]]; }), X: X, Y: Y, end: end, H: H };
    box.innerHTML = o + sideLabels(labs, end + 12, H) + '<g class="cross"></g></svg>';
    key.innerHTML = marks.map(function (k) { return '<p><svg width="14" height="14" aria-hidden="true">' + (k.line ? '<path d="M2 7h11" stroke="' + k.f + '" stroke-width="3.5" stroke-linecap="round" stroke-dasharray="0 5"/>' : '<circle cx="7" cy="7" r="6" fill="' + k.f + '"/>') + '</svg>' + k.t + '</p>'; }).join('');
  }
  $('monitored').addEventListener('toggle', function (e) {   // toggle does not bubble, so listen on the way down
    var el = e.target; if (!el.isConnected || !el.dataset.k || !!shown[el.dataset.k] === el.open) return;
    shown[el.dataset.k] = el.open; if (el.open) drawWatched(el);
  }, true);
  function get(url) {
    return fetch(url, { cache: 'no-store', credentials: 'same-origin', signal: AbortSignal.timeout(40000) })
      .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); });
  }
  function loadHist() {
    get('/api/history').then(function (j) { if (!H || !older.length && !busy) more = j.next; H = j; histBad = false; }).catch(function (e) { console.error(e); histBad = true; }).then(drawList);
  }
  function loadOlder() {   // skips over pages where nothing was watched
    busy = true; drawList();
    get('/api/history?before=' + more).then(function (j) { older = older.concat(j.days); more = j.next; if (!j.days.length && more) return loadOlder(); busy = false; drawList(); })
      .catch(function (e) { console.error(e); busy = false; drawList(); });
  }
  $('monitored').addEventListener('click', function (e) { if (e.target.id === 'older') loadOlder(); });

  ${SHADOW_SCRIPT}
  // ---- menu ----
  function slide() { var b = $('menu').querySelector('[aria-current]'), i = $('pill'); i.style.width = b.offsetWidth + 'px'; i.style.transform = 'translateX(' + b.offsetLeft + 'px)'; }
  $('menu').addEventListener('click', function (e) {
    var b = e.target.closest('[data-tab]'); if (!b) return;
    if (b.dataset.tab === tab) { scrollTo({ top: 0, behavior: 'smooth' }); return; }
    tab = b.dataset.tab;
    $('menu').querySelectorAll('button').forEach(function (x) { if (x === b) x.setAttribute('aria-current', 'page'); else x.removeAttribute('aria-current'); });
    ['home', 'trades', 'monitored', 'shadow'].forEach(function (id) { $(id).hidden = id !== tab; });
    $('pause').hidden = tab === 'shadow' || !S || !S.sources.state.ok;
    $('menu').classList.add('on'); slide(); scrollTo(0, 0);
    if (tab === 'shadow') loadShadow();
    else if (tab === 'home') { if (S) render(); } else { drawList(); loadHist(); }
  });
  slide(); if (document.fonts) document.fonts.ready.then(slide);
  import('/glass.js').then(function (g) {
    g.glass($('menu'), $('menu').lastElementChild, { frost: 14, depth: 14, shadow: 0.8, shine: 1.3 }, { borderRadius: 29, tint: '#2a3849', tintOpacity: 0.5, elasticity: 0.6 });
    g.glass($('pill'), $('pill').lastElementChild, { cutout: true, frost: 12, depth: 8, shadow: 0.3, shine: 1.3 }, { borderRadius: 23, tint: '#d5e0ee', tintOpacity: 0.26, interactive: false });
  }).catch(function (e) { console.error(e); });   // the CSS glass stays

  function load() {
    if (tab === 'shadow') loadShadow();
    else if (tab !== 'home') loadHist();
    get('/api/status')
      .then(function (j) { S = j; lastOk = Date.now(); render(); })
      .catch(function (e) {
        console.error(e);
        if (S && Date.now() - lastOk < 150000) return;   // one missed refresh is not worth a warning
        $('say').className = 'warn'; set('say', S ? 'This page is out of date' : 'Could not load');
        $('say2').innerHTML = 'The bot is not affected. <a href="/">Reload to sign in again</a>';
      });
  }
  var rz; addEventListener('resize', function () { clearTimeout(rz); rz = setTimeout(function () { slide(); if (S) render(); drawList(); }, 120); });
  load(); setInterval(load, 60000);
  // iOS freezes timers while the home-screen app is in the background: refresh as soon as it is opened again.
  document.addEventListener('visibilitychange', function () { if (!document.hidden) load(); });
})();
</script>
</body>
</html>
`;

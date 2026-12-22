// The console page served at / (behind Cloudflare Access). Edit here; it reads everything from /api/status.
// Written as String.raw so backslashes stay as they are; the page must not contain backticks or "${".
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
/* The app icon is the design: a white price line, a dotted level it has to break, a green dot for "now", on slate.
   The stage at the top draws exactly that for each stock the bot watches, and stays slate in light and dark mode.
   Everything below it is plain type on a plain ground. Colour is only ever state: green up or done, red loss or stop,
   amber needs a look. */
:root{color-scheme:light dark;
--ground:light-dark(#f2f5f8,#0c1117);--raised:light-dark(#fff,#151d27);--line:light-dark(#d5dde6,#273341);
--ink:light-dark(#101820,#f2f5f8);--soft:light-dark(#526175,#9fadbf);
--up:light-dark(#0b7a50,#4fe0a3);--down:light-dark(#c2303a,#ff8a83);--warn:light-dark(#8a4f00,#f2b35b)}
*{box-sizing:border-box;min-width:0}
[hidden]{display:none!important}
html{background:var(--ground);-webkit-text-size-adjust:100%}
body{margin:0;color:var(--ink);background:var(--ground);font:16px/1.5 Archivo,system-ui,sans-serif;font-variant-numeric:tabular-nums;padding-bottom:calc(76px + env(safe-area-inset-bottom,0px))}
button{font:inherit;color:inherit}
h1,h2,h3,p,ul,ol,dl,dd{margin:0;padding:0}
ul,ol{list-style:none}
a{color:inherit;text-underline-offset:3px}
:focus-visible{outline:2px solid var(--up);outline-offset:3px;border-radius:4px}
.wrap{max-width:1120px;margin:0 auto;padding-left:max(20px,env(safe-area-inset-left,0px));padding-right:max(20px,env(safe-area-inset-right,0px))}
.up{color:var(--up)}.down{color:var(--down)}.warn{color:var(--warn)}.soft{color:var(--soft)}
.nw{white-space:nowrap}

/* stage */
.stage{color-scheme:dark;color:var(--ink);background:linear-gradient(#1d2733,#0c1117)}
.bar{display:flex;align-items:center;gap:12px;padding-top:max(14px,env(safe-area-inset-top,0px));padding-bottom:14px}
.logo{display:flex;align-items:center;gap:10px;font-weight:700;font-stretch:112%;margin-right:auto;white-space:nowrap}
.btn{border:1px solid #46566a;background:transparent;border-radius:999px;padding:0 18px;min-height:44px;font-weight:600;cursor:pointer;white-space:nowrap}
.btn:hover{border-color:var(--ink)}
.btn.solid{background:var(--ink);color:var(--ground);border-color:var(--ink)}
.btn:disabled{opacity:.6;cursor:default}
main .btn,dialog .btn{border-color:var(--soft)}
.clock{color:var(--soft);font-size:14px;text-align:right;line-height:1.3}
.say{padding-top:18px;padding-bottom:26px}
.say h1{font-size:clamp(30px,6.2vw,52px);line-height:1.06;font-weight:700;font-stretch:112%;letter-spacing:-.015em;max-width:20ch;text-wrap:balance}
.say h1.warn,.say h1.down{color:var(--warn)}.say h1.down{color:var(--down)}
.say p{margin-top:12px;max-width:62ch;color:#c3cedb;font-size:17px;text-wrap:pretty}
.plots{display:grid;grid-template-columns:minmax(0,1fr);gap:30px 48px;padding-bottom:10px}
@media(min-width:820px){.plots.two{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:599px){.plot-head small{display:none}}
@media(max-width:359px){.logo{font-size:0}.say h1{font-size:28px}}
.plot-head{display:flex;justify-content:space-between;align-items:baseline;gap:12px}
.plot-head h2{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:24px;font-weight:700;font-stretch:118%;line-height:1.2}
.plot-head h2 small{font-size:14px;font-weight:400;font-stretch:100%;color:var(--soft);margin-left:8px}
.plot-head b{font-size:17px;font-weight:600;white-space:nowrap}
.plot{position:relative;margin-top:8px;touch-action:pan-y}
.plot svg{display:block;width:100%;overflow:visible}
.plot text{font:500 13px Archivo,system-ui,sans-serif;fill:var(--soft)}
.plot text.hi{fill:var(--ink);font-weight:600}
.pulse{transform-box:fill-box;transform-origin:center;animation:pulse 2.4s ease-out infinite}
@keyframes pulse{from{transform:scale(1);opacity:.5}70%,to{transform:scale(2.6);opacity:0}}
@media(prefers-reduced-motion:reduce){.pulse{animation:none;opacity:0}}
.tip{position:absolute;top:-6px;pointer-events:none;background:var(--ink);color:var(--ground);border-radius:6px;padding:3px 9px;font-size:13px;font-weight:600;white-space:nowrap;transform:translateX(-50%)}
.plot-note{margin-top:8px;font-size:15px;color:#c3cedb;max-width:58ch}

/* the day */
.day{display:grid;grid-template-columns:1fr 1fr 2.6fr 1.15fr;gap:4px;padding-top:26px;padding-bottom:28px}
.day li{padding-top:16px;position:relative;font-size:14px;line-height:1.3;color:var(--soft)}
.day li i{position:absolute;left:0;right:0;top:0;height:6px;border-radius:3px;background:#354353;overflow:hidden}
.day li i::after{content:"";position:absolute;inset:0;width:var(--p,0%);background:var(--soft)}
.day li.on{color:var(--ink)}.day li.on i::after{background:#fff}
.day li.on::before{content:"";position:absolute;z-index:1;top:-4px;left:calc(var(--p) - 7px);width:14px;height:14px;border-radius:50%;background:#4fe0a3;box-shadow:0 0 0 3px #111922}
.day b{display:block;font-weight:600}
.day span{white-space:nowrap}

/* page */
main{padding-top:8px;padding-bottom:40px}
.facts{display:grid;grid-template-columns:1fr 1fr;border-bottom:1px solid var(--line)}
@media(min-width:820px){.facts{grid-template-columns:repeat(4,1fr)}}
.facts>div{padding:22px 20px 22px 0}
.facts dt{font-size:15px;color:var(--soft)}
.facts dd{font-size:28px;font-weight:650;line-height:1.25;font-stretch:104%}
.facts dd+dd{font-size:14px;font-weight:400;color:var(--soft);line-height:1.4;font-stretch:100%;margin-top:3px}
.meter{display:block;height:6px;border-radius:3px;background:var(--line);margin:8px 0 7px;overflow:hidden}
.meter i{display:block;height:100%;border-radius:3px;background:var(--up)}
.cols{display:grid;gap:0 72px}
@media(min-width:900px){.cols{grid-template-columns:1.25fr 1fr}}
section>h2,.block>h2{font-size:21px;font-weight:700;font-stretch:106%;line-height:1.25}
.block{padding-top:36px}
.block>h2+p{color:var(--soft);margin-top:4px;max-width:64ch}
.title{padding-top:30px}
.title h1{font-size:clamp(28px,5vw,40px);line-height:1.1;font-weight:700;font-stretch:110%;letter-spacing:-.01em;text-wrap:balance}
.title p{color:var(--soft);margin-top:8px;max-width:66ch}
.log{margin-top:12px}
.log li{display:grid;grid-template-columns:76px 1fr;gap:12px;padding:11px 0;border-top:1px solid var(--line)}
.log li:first-child{border-top:0}
.log time{color:var(--soft);white-space:nowrap}
.log.full li{grid-template-columns:76px 1fr}
.log b{font-weight:600}
.more{margin-top:12px}
.bars{position:relative;margin-top:16px}
.bars svg{display:block;width:100%;overflow:visible}
.bars text{font:500 13px Archivo,system-ui,sans-serif;fill:var(--soft)}
.bars [data-i]{cursor:pointer}
.bars .tip{top:auto;bottom:100%}
.rows{margin-top:14px}
.rows>li{padding:16px 0;border-top:1px solid var(--line);display:grid;grid-template-columns:1fr auto;gap:2px 16px;align-items:baseline}
.rows h3{font-size:18px;font-weight:650;font-stretch:108%}
.rows h3 small{font-size:15px;font-weight:400;font-stretch:100%;color:var(--soft);margin-left:6px}
.rows>li>b{font-size:18px;font-weight:650;white-space:nowrap}
.rows>li>p{grid-column:1/-1;color:var(--soft);max-width:70ch}
.tbl{width:100%;border-collapse:collapse;margin-top:14px}
.tbl th{font-size:14px;font-weight:500;color:var(--soft);text-align:left;padding:8px 14px 8px 0;border-bottom:1px solid var(--line)}
.tbl td{padding:11px 14px 11px 0;border-bottom:1px solid var(--line);vertical-align:baseline}
.tbl .r{text-align:right}
.tbl th:last-child,.tbl td:last-child{padding-right:0}
.tbl .tk{font-weight:650;font-stretch:108%}
.tbl .tk small{display:block;font-size:14px;font-weight:400;font-stretch:100%;color:var(--soft)}
.tbl tr.pick td{background:color-mix(in srgb,var(--up) 10%,transparent)}
.tbl tr.pick td:first-child{padding-left:12px}.tbl tr.pick td:last-child{padding-right:12px}
@media(max-width:699px){.wide{display:none}.tbl{font-size:15px}.tbl td,.tbl th{padding-right:10px}}
details{margin-top:18px}
summary{cursor:pointer;font-weight:600;min-height:44px;display:flex;align-items:center;gap:8px}
summary::before{content:"";width:7px;height:7px;border-right:2px solid;border-bottom:2px solid;transform:rotate(-45deg)}
details[open]>summary::before{transform:rotate(45deg)}
summary::-webkit-details-marker{display:none}
.nine{columns:2 260px;column-gap:48px;color:var(--soft);list-style:decimal inside}
.nine li{padding:3px 0;break-inside:avoid}
.health li{display:grid;grid-template-columns:22px 1fr;gap:10px;padding:12px 0;border-top:1px solid var(--line)}
.health li:first-child{border-top:0}
.health svg{width:20px;height:20px;margin-top:2px}
.health b{font-weight:600}.health p{color:var(--soft)}
.act{display:flex;flex-wrap:wrap;gap:12px 24px;align-items:center;justify-content:space-between;padding:16px 0;border-top:1px solid var(--line)}
.act:first-of-type{border-top:0}
.act div{flex:1 1 260px}.act b{font-weight:600}.act p{color:var(--soft);max-width:56ch}
footer{color:var(--soft);font-size:14px;padding-top:36px}

/* tabs: bottom bar on a phone, under the header on a laptop */
nav{position:fixed;z-index:5;left:0;right:0;bottom:0;background:var(--raised);border-top:1px solid var(--line);padding-bottom:env(safe-area-inset-bottom,0px)}
nav ul{display:grid;grid-template-columns:repeat(4,1fr);max-width:560px;margin:0 auto}
nav a{display:grid;justify-items:center;gap:3px;padding:9px 4px 8px;font-size:13px;font-weight:500;color:var(--soft);text-decoration:none}
nav svg{width:24px;height:24px;fill:none;stroke:currentColor;stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round}
nav a[aria-current]{color:var(--ink);font-weight:700}
@media(min-width:820px){
body{padding-bottom:0}
nav{position:sticky;top:0;bottom:auto;border-top:0;border-bottom:1px solid var(--line);padding-bottom:0}
nav ul{display:flex;gap:34px;max-width:1120px;padding:0 20px}
nav a{display:block;font-size:16px;padding:15px 0 12px;border-bottom:3px solid transparent}
nav a[aria-current]{border-bottom-color:var(--ink)}
nav svg{display:none}}

dialog{border:0;border-radius:16px;background:var(--raised);color:var(--ink);padding:26px;width:min(440px,calc(100vw - 40px));box-shadow:0 24px 80px #0008}
dialog::backdrop{background:#060a0eb3}
dialog h2{font-size:22px;font-weight:700;font-stretch:106%;line-height:1.2}
dialog p{margin-top:8px;color:var(--soft)}
dialog div{display:flex;flex-wrap:wrap;gap:10px;margin-top:22px}
</style>
</head>
<body>
<header class="stage">
  <div class="wrap bar">
    <span class="logo"><svg width="34" height="28" viewBox="0 0 34 28" aria-hidden="true"><path d="M2 11h30" stroke="#8494a8" stroke-width="2.4" stroke-dasharray="0 5" stroke-linecap="round"/><path d="M3 25l8-8 6 6L28 6" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/><circle cx="28.5" cy="5" r="4.5" fill="#4fe0a3"/></svg>TJL Bot</span>
    <span class="clock" id="clock"></span>
    <button class="btn" id="pause" data-do="pause" hidden>Pause</button>
  </div>
  <div class="wrap" id="stage-body">
    <div class="say" role="status"><h1 id="say">Loading</h1><p id="say2">Reading the bot, GitHub and the paper account.</p></div>
    <div class="plots" id="plots"></div>
    <ol class="day" id="day" aria-label="Where the trading day is" hidden></ol>
  </div>
</header>

<nav aria-label="Pages"><ul>
  <li><a href="#today"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 18l6-6 4 4 8-10"/></svg>Today</a></li>
  <li><a href="#trades"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 12h18M6 12V6M11 12v6M16 12V4"/></svg>Trades</a></li>
  <li><a href="#stocks"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M4 12h11M4 18h6"/></svg>Stocks</a></li>
  <li><a href="#system"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="17" r="2"/></svg>System</a></li>
</ul></nav>

<main class="wrap">
<div id="v-today">
  <dl class="facts" id="facts"></dl>
  <div class="cols">
    <section class="block"><h2 id="log-title">What happened today</h2><ol class="log" id="log"></ol></section>
    <section class="block"><h2>The 30-trade test</h2><p id="test-say"></p><div class="bars" id="bars1"></div><p class="more"><a href="#trades">See every trade</a></p></section>
  </div>
</div>

<div id="v-trades" hidden>
  <div class="title"><h1 id="tr-title"></h1><p id="tr-sub"></p></div>
  <div class="bars" id="bars2"></div>
  <ul class="rows" id="trades"></ul>
</div>

<div id="v-stocks" hidden>
  <div class="title"><h1 id="st-title"></h1><p id="st-sub"></p></div>
  <section class="block"><h2 id="mk-title">The market</h2><p id="mk"></p></section>
  <section class="block"><h2>Every stock it checked</h2><p>Biggest gap first. The gap is the price before the open against yesterday's close.</p>
    <table class="tbl"><thead><tr><th>Stock</th><th class="r">Gap</th><th class="r wide">Premarket volume</th><th class="r wide">A+ checks</th><th>Result</th></tr></thead><tbody id="scan"></tbody></table>
    <p class="more"><button class="btn" id="all" hidden></button></p>
    <details><summary>What the nine A+ checks are</summary>
      <ol class="nine"><li>Gap of 3% or more, above yesterday's high, with premarket volume</li><li>Moves 4% or more on a normal day</li><li>$5 billion or more traded a day</li><li>Company worth $100 billion or more</li><li>In one of the two strongest sectors</li><li>Real news behind the move (checked after the close)</li><li>Within 10% of its 20-day average</li><li>In the upper part of its 52-week range</li><li>SPY is trending</li></ol></details>
  </section>
</div>

<div id="v-system" hidden>
  <div class="title"><h1 id="sys-title"></h1></div>
  <div class="cols">
    <section class="block"><h2>Health checks</h2><ul class="health" id="health" style="margin-top:8px"></ul></section>
    <section class="block"><h2>Controls</h2><div id="acts" style="margin-top:4px"></div></section>
  </div>
  <section class="block"><h2>Safety limits</h2><p>The bot checks these before every order. Each open position also has a stop order waiting at the broker.</p>
    <table class="tbl"><thead><tr><th>Limit</th><th class="r">Maximum</th><th class="r">Used</th></tr></thead><tbody id="limits"></tbody></table></section>
  <section class="block"><h2>Recent runs</h2><p>Each run is one job on GitHub. Extra or late runs are harmless: the bot only does what is due.</p>
    <table class="tbl"><thead><tr><th>Started</th><th class="wide">Took</th><th>Result</th><th class="r">Log</th></tr></thead><tbody id="runs"></tbody></table></section>
  <section class="block"><h2 id="full-title">Full log</h2><ol class="log full" id="full"></ol></section>
</div>
<footer id="foot"></footer>
</main>

<dialog id="dlg" aria-labelledby="dlg-t"><h2 id="dlg-t"></h2><p id="dlg-p"></p><div><button class="btn solid" id="dlg-ok"></button><button class="btn" id="dlg-no">Cancel</button></div></dialog>

<script>
(function () {
  var S = null, lastOk = 0, showAll = false;
  // Old addresses keep working (saved links from the previous page).
  var OLD = { overview: 'today', scan: 'stocks', runs: 'system', risk: 'system', activity: 'system', controls: 'system' };
  var views = ['today', 'trades', 'stocks', 'system'];
  function $(id) { return document.getElementById(id); }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function set(id, t) { $(id).textContent = t; }
  var NY = 'America/New_York';
  var tf = new Intl.DateTimeFormat('en-US', { timeZone: NY, hour: 'numeric', minute: '2-digit' });
  var here = new Intl.DateTimeFormat('en-US', { hour: 'numeric', minute: '2-digit' });
  var dayOf = new Intl.DateTimeFormat('en-CA', { timeZone: NY, year: 'numeric', month: '2-digit', day: '2-digit' });
  var hmf = new Intl.DateTimeFormat('en-US', { timeZone: NY, hour: 'numeric', minute: 'numeric', weekday: 'short', hourCycle: 'h23' });
  var dlab = new Intl.DateTimeFormat('en-US', { timeZone: 'UTC', weekday: 'short', month: 'short', day: 'numeric' });
  function time(iso) { return iso ? tf.format(new Date(iso)) : ''; }
  function etDay(iso) { return iso ? dayOf.format(new Date(iso)) : ''; }
  function dayLabel(d) { return d ? dlab.format(new Date(d + 'T12:00:00Z')) : ''; }
  function when(iso) { return etDay(iso) === S.today ? time(iso) : dayLabel(etDay(iso)) + ', ' + time(iso); }
  function hm(min) { var h = Math.floor(min / 60), m = min % 60, ap = h >= 12 ? 'PM' : 'AM'; h = h % 12 || 12; return h + ':' + (m < 10 ? '0' : '') + m + ' ' + ap; }
  function ny(d) { var o = {}; hmf.formatToParts(d || new Date()).forEach(function (x) { o[x.type] = x.value; }); return { min: +o.hour * 60 + +o.minute, wd: o.weekday }; }
  function usd(x) { return x == null || isNaN(x) ? '?' : '$' + Math.abs(x).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }
  function usd0(x) { return '$' + Math.round(x).toLocaleString('en-US'); }
  function signed(x) { return x == null || isNaN(x) ? '?' : (x < -0.004 ? '\u2212' : x > 0.004 ? '+' : '') + usd(x); }
  function tone(x) { return x > 0.004 ? 'up' : x < -0.004 ? 'down' : ''; }
  function and(a) { return a.length < 2 ? a.join('') : a.slice(0, -1).join(', ') + ' and ' + a[a.length - 1]; }
  function n(k, one, many) { return k + ' ' + (k === 1 ? one : many || one + 's'); }

  function live() { return S.session === S.today; }
  function sessionTrades() { return (S.trades || []).filter(function (t) { return t.id.indexOf(S.session) === 0; }); }
  function tradesToday() { return live() ? sessionTrades() : []; }
  function ev(kind) { return (S.events || []).filter(function (e) { return e.kind === kind; }); }
  function holiday() { return live() && ev('closed').some(function (e) { return /^Market closed/.test(e.text); }); }
  function nextStart() { var r = S.next_run; return r ? (r.day === S.today ? 'today' : dayLabel(r.day)) + ' at ' + hm(r.et_minutes) : 'not scheduled'; }
  function halfSize() { var p = S.scan && S.scan.spy; return p ? !(p.above200 && p.state !== 'Sideways') : null; }
  function dayResult() { return live() ? (S.account ? S.account.day_pnl : null) : sessionTrades().reduce(function (a, t) { return a + (t.pnl || 0); }, 0); }

  // The one sentence that answers "what is going on". Problems first, then positions, then the plan.
  function headline() {
    var fl = S.flags || {}, d = S.day || {}, pos = S.positions || [], t = ny(), fin = d.final || [], src = S.sources || {};
    var done = tradesToday(), wkday = t.wd !== 'Sat' && t.wd !== 'Sun';
    if (src.state && !src.state.ok) return ['warn', 'Can\'t read the bot right now', 'GitHub did not answer, so this page can\'t tell what the bot is doing. Open positions still have their stops at the broker. The page tries again every minute.'];
    if (fl.flatten) return ['down', 'Closing everything', 'The close-all switch (FLATTEN) is on. The bot sells every position and buys nothing until that file is removed.'];
    if (live() && d.halted) return ['down', 'Stopped for today', d.halted + '. The bot starts fresh on the next trading day.'];
    var naked = pos.filter(function (p) { return p.stop == null; });
    if (src.broker && src.broker.ok && naked.length && t.min >= 570 && t.min < 960 && wkday) return ['down', and(naked.map(function (p) { return p.symbol; })) + ' has no stop', 'The broker shows no stop order for this position. The bot replaces a missing stop within a minute; if this stays, close it in the Alpaca app.'];
    if (fl.halt) return ['warn', 'New trades are paused', (pos.length ? 'You still hold ' + and(pos.map(function (p) { return p.symbol; })) + ', with stops in place. ' : 'You hold nothing. ') + 'Press Resume to let the bot buy again.'];
    var need = pos.length || t.min < 720 || (fin.length && t.min < 930);
    if (live() && d.plan_done && !d.eod_done && d.last_tick && need && t.min >= 570 && t.min < 960 && !holiday()) {
      var age = Math.round((Date.now() - new Date(d.last_tick)) / 60000);
      if (age > 25) return ['warn', 'The bot has gone quiet', 'Its last update was ' + age + ' minutes ago; normally it is about 10. Check Recent runs under System.' + (pos.length ? ' Your stops are at the broker and still work.' : '')];
    }
    if (pos.length) {
      var u = pos.reduce(function (a, p) { return a + (p.upl || 0); }, 0);
      return ['', 'Holding ' + and(pos.map(function (p) { return p.symbol; })) + ', ' + (Math.abs(u) < 0.005 ? 'even' : (u > 0 ? 'up ' : 'down ') + usd(u)), 'The stop sits at the broker. The bot sells part at the target and decides at 3:45 PM whether to hold overnight.'];
    }
    if (holiday()) return ['', 'The market is closed today', 'Next start ' + nextStart() + '.'];
    if (!live()) {
      if (wkday && t.min >= 565 && t.min < 960) return ['warn', 'No scan yet today', 'The 9:15 AM scan has not reported. On a market holiday that is normal; otherwise check Recent runs under System.'];
      if (wkday && t.min < 565) return ['', 'Waiting for the 9:15 AM scan', 'The bot will check about 300 stocks before the open and pick at most two.'];
      return ['', 'Done until ' + (S.next_run ? dayLabel(S.next_run.day) : 'the next trading day'), 'Next start ' + nextStart() + '.'];
    }
    if (!d.plan_done) return t.min >= 565 ? ['warn', 'The morning scan is late', 'It was due at 9:15 AM. Check Recent runs under System.'] : ['', 'Waiting for the 9:15 AM scan', 'The bot will check about 300 stocks before the open and pick at most two.'];
    if (d.eod_done || t.min >= 960) {
      var r = dayResult();
      return ['', done.length ? 'Done for today, ' + (r == null ? n(done.length, 'trade') : Math.abs(r) < 0.005 ? 'even' : (r > 0 ? 'up ' : 'down ') + usd(r)) : 'Done for today, no trades', (done.length ? n(done.length, 'trade') + ', everything is sold. ' : fin.length ? and(fin) + ' never gave a valid buy, so nothing was bought. ' : 'No stock met every rule, so nothing was bought. ') + 'Next start ' + nextStart() + '.'];
    }
    var left = fin.filter(function (x) { return !done.some(function (y) { return y.ticker === x; }) && !(S.watch || []).some(function (w) { return w.ticker === x && w.skipped && w.skipped.trap; }); });
    if (done.length >= S.limits.max_trades_per_day) return ['', 'Both trades used, holding nothing', 'The bot buys nothing more today.'];
    if (left.length && t.min < 930) return ['', 'Watching ' + and(left), (done.length ? 'Holding nothing after ' + n(done.length, 'trade') + '. ' : 'Nothing bought yet. ') + (t.min < 600 ? 'From 10:00 AM the bot' : 'The bot') + ' buys if a price breaks above its dotted level with enough volume, until 3:30 PM.'];
    if (left.length) return ['', 'No more buying today', 'The buying window closed at 3:30 PM. ' + (done.length ? 'Everything is sold.' : 'Nothing was bought.')];
    if (t.min < 720) return ['', 'No stock qualifies yet', 'The bot checks again every 5 minutes until noon.'];
    return ['', done.length ? 'Holding nothing' : 'No trades today', done.length ? 'Today\'s trade is closed.' : 'No stock met every rule by noon, so there is nothing to buy.'];
  }

  // ---- price chart: white line, dotted level, green dot (the app icon, with real numbers) ----
  var PM = {};
  function plotModel(w) {
    var t = (S.trades || []).filter(function (x) { return x.ticker === w.ticker; }).pop() || null;
    var p = (S.positions || []).filter(function (x) { return x.symbol === w.ticker; })[0] || null;
    var last = w.bars.length ? w.bars[w.bars.length - 1] : null;
    var px = p && live() && p.price ? p.price : last ? last[1] : null;
    return { w: w, t: t, p: p, px: px, bars: w.bars };
  }
  function drawPlot(m, width) {
    var H = 190, top = 14, bot = 24, right = 86, w = m.w, t = m.t, lines = [];
    var X = function (min) { return 6 + (min - 570) / 390 * (width - right - 6); };
    if (t && t.fill) {
      lines.push({ v: t.fill, k: 'Bought', c: 'var(--soft)', dash: '0 7' });
      if (t.status === 'open') {
        var st = m.p && m.p.stop != null ? m.p.stop : t.stop;
        if (st) lines.push({ v: st, k: 'Stop', c: 'var(--down)' });
        if (t.target) lines.push({ v: t.target.price, k: 'Target', c: 'var(--up)' });
      } else if (t.exit_px) lines.push({ v: t.exit_px, k: 'Sold', c: 'none' });
    } else if (w.level) lines.push({ v: w.level, k: 'Buys above', c: 'var(--soft)', dash: '0 7' });
    var vals = lines.map(function (l) { return l.v; }).concat(m.bars.map(function (b) { return b[1]; }));
    if (m.px) vals.push(m.px);
    var lo = Math.min.apply(null, vals), hi = Math.max.apply(null, vals), pad = (hi - lo) * 0.06 || hi * 0.01; lo -= pad; hi += pad;
    var Y = function (v) { return top + (hi - v) / (hi - lo) * (H - top - bot); };
    var o = '<svg height="' + H + '" viewBox="0 0 ' + width + ' ' + H + '" role="img" aria-label="' + esc(w.ticker + ' price today. ' + lines.map(function (l) { return l.k + ' ' + usd(l.v); }).join(', ') + (m.px ? '. Last ' + usd(m.px) : '')) + '">';
    [[570, '9:30'], [720, '12:00'], [840, '2:00'], [960, '4:00']].forEach(function (x, i) { o += '<text x="' + X(x[0]) + '" y="' + (H - 3) + '" text-anchor="' + (i ? i === 3 ? 'end' : 'middle' : 'start') + '">' + x[1] + '</text>'; });
    var labs = [];
    lines.forEach(function (l) {
      if (l.c !== 'none') o += '<line x1="6" x2="' + (width - right) + '" y1="' + Y(l.v) + '" y2="' + Y(l.v) + '" stroke="' + l.c + '" stroke-width="' + (l.dash ? 3 : 1.5) + '" stroke-linecap="round"' + (l.dash ? ' stroke-dasharray="' + l.dash + '"' : '') + '/>';
      labs.push({ y: Y(l.v), a: l.k, b: usd(l.v) });
    });
    if (m.bars.length) {
      var end = m.bars[m.bars.length - 1][0], open = !(t && t.status === 'closed');
      var pts = m.bars.map(function (b) { return [X(b[0]), Y(b[1])]; });
      if (m.px && live()) pts[pts.length - 1][1] = Y(m.px);
      o += '<polyline fill="none" stroke="#fff" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round" points="' + pts.map(function (q) { return q[0].toFixed(1) + ',' + q[1].toFixed(1); }).join(' ') + '"/>';
      if (t && t.entry_min) o += dot(X(t.entry_min), Y(t.fill), '#fff', '#111922', 5);
      if (t && t.status === 'closed' && t.exit_min) o += dot(X(Math.min(t.exit_min, 960)), Y(t.exit_px), t.pnl >= 0 ? '#4fe0a3' : '#ff8a83', '#111922', 6);
      if (open) {
        var q = pts[pts.length - 1], fresh = live() && ny().min < 960;
        if (fresh) o += '<circle class="pulse" cx="' + q[0] + '" cy="' + q[1] + '" r="6" fill="#4fe0a3"/>';
        o += dot(q[0], q[1], '#4fe0a3', '#111922', 6);
        labs.push({ y: q[1], a: fresh ? 'Now' : 'Close', b: usd(m.px), hi: 1 });
      }
    } else o += '<text x="' + ((width - right) / 2) + '" y="' + (H / 2 - 22) + '" text-anchor="middle">' + (S.sources.prices && !S.sources.prices.ok ? 'Prices unavailable right now' : 'Prices appear after 9:30 AM') + '</text>';
    // two-line labels in the right gutter, pushed apart so they never overlap
    labs.sort(function (a, b) { return a.y - b.y; });
    var min = 32, max = H - bot - 4;
    labs.forEach(function (l, i) { l.p = Math.max(l.y, i ? labs[i - 1].p + min : 12); });
    for (var i = labs.length - 1, lim = max; i >= 0; i--) { if (labs[i].p > lim) labs[i].p = lim; lim = labs[i].p - min; }
    labs.forEach(function (l) { o += '<text x="' + (width - right + 12) + '" y="' + (l.p - 2) + '">' + l.a + '</text><text class="hi" x="' + (width - right + 12) + '" y="' + (l.p + 13) + '">' + l.b + '</text>'; });
    PM[w.ticker] = { m: m, X: X, Y: Y, end: width - right };
    return o + '<g class="cross"></g></svg>';
  }
  function dot(x, y, f, s, r) { return '<circle cx="' + x.toFixed(1) + '" cy="' + y.toFixed(1) + '" r="' + r + '" fill="' + f + '" stroke="' + s + '" stroke-width="2.5"/>'; }

  function plotHead(m) {
    var w = m.w, t = m.t;
    if (t && t.status === 'closed') return '<b class="' + tone(t.pnl) + '">' + signed(t.pnl) + '</b>';
    if (m.p) return '<b class="' + tone(m.p.upl) + '">' + signed(m.p.upl) + '</b>';
    if (w.level && m.px) { var g = (w.level / m.px - 1) * 100; return '<b>' + (g > 0.005 ? g.toFixed(1) + '% below its level' : 'at its level') + '</b>'; }
    return '';
  }
  // What the current stop would lock in, on the shares still held (the stop moves up during a trade).
  function atStop(m) {
    var st = m.p && m.p.stop != null ? m.p.stop : m.t.stop, q = m.p ? m.p.qty : m.t.qty; if (!st || !q) return '';
    var x = (st - m.t.fill) * q;
    return Math.abs(x) < 1 ? ', at about the price paid' : x < 0 ? ', a loss of about ' + usd0(-x) : ', a gain of about ' + usd0(x);
  }
  function plotNote(m) {
    var w = m.w, t = m.t;
    if (t && t.status === 'closed') return 'Bought ' + t.qty + ' at ' + usd(t.fill) + ', sold at ' + usd(t.exit_px) + ': ' + t.exit_text + '.';
    if (t) return 'Bought ' + (t.qty || (m.p && m.p.qty) || '') + ' at ' + usd(t.fill) + '. ' + (t.target ? 'At ' + usd(t.target.price) + ' it sells ' + t.target.qty + ' and keeps the rest. ' : '') + 'At the stop it sells everything' + atStop(m) + '.';
    if (m.p) return 'Holding ' + m.p.qty + ' at ' + usd(m.p.avg) + '.';
    if (w.skipped && w.skipped.trap) return 'Not bought: the news behind this move looks like a trap (' + w.skipped.text.replace(/^catalyst trap: /, '') + ').';
    var s = w.skipped ? 'Broke out' + (w.skipped.time ? ' at ' + hm(+w.skipped.time.split(':')[0] * 60 + +w.skipped.time.split(':')[1]) : '') + ', but ' + w.skipped.text + '. ' : '';
    if (!live() || (S.day && S.day.eod_done)) return s || 'Never broke above its level during the buying window with enough volume.';
    return s + (w.pm_rvol == null ? '' : 'Premarket volume was ' + w.pm_rvol.toFixed(1) + '\u00d7 normal' + (w.pm_ok ? ', which is enough. A break above the level is the last thing it needs.' : ', which is low, so the break also needs 2\u00d7 normal volume today.'));
  }
  function drawPlots() {
    var ms = (S.watch || []).map(plotModel), box = $('plots');
    box.hidden = !ms.length; box.className = 'plots' + (ms.length > 1 ? ' two' : '');
    box.innerHTML = ms.map(function (m) { return '<article><div class="plot-head"><h2>' + esc(m.w.ticker) + (m.w.group ? '<small>' + esc(m.w.group) + '</small>' : '') + '</h2>' + plotHead(m) + '</div><div class="plot" data-t="' + esc(m.w.ticker) + '"></div><p class="plot-note">' + esc(plotNote(m)) + '</p></article>'; }).join('');
    box.querySelectorAll('.plot').forEach(function (el, i) { el.innerHTML = drawPlot(ms[i], Math.max(260, el.clientWidth)); });
  }
  $('plots').addEventListener('pointermove', function (e) {
    var el = e.target.closest('.plot'); if (!el) return;
    var o = PM[el.dataset.t], x = e.clientX - el.getBoundingClientRect().left; if (!o || !o.m.bars.length || x > o.end) { untip(el); return; }
    var b = o.m.bars.reduce(function (a, c) { return Math.abs(o.X(c[0]) - x) < Math.abs(o.X(a[0]) - x) ? c : a; });
    el.querySelector('.cross').innerHTML = '<line x1="' + o.X(b[0]) + '" x2="' + o.X(b[0]) + '" y1="22" y2="166" stroke="#9fadbf"/>' + dot(o.X(b[0]), o.Y(b[1]), '#fff', '#111922', 5);
    tip(el, o.X(b[0]), hm(b[0]) + '  ' + usd(b[1]), 62);
  });
  $('plots').addEventListener('pointerout', function (e) { var el = e.target.closest('.plot'); if (el && !el.contains(e.relatedTarget)) untip(el); });
  function tip(el, x, text, half) { var t = el.querySelector('.tip'); if (!t) { t = document.createElement('div'); t.className = 'tip'; el.append(t); } t.textContent = text; t.style.left = Math.max(half, Math.min(el.clientWidth - half, x)) + 'px'; }
  function untip(el) { var t = el.querySelector('.tip'), c = el.querySelector('.cross'); if (t) t.remove(); if (c) c.innerHTML = ''; }

  function drawDay() {
    var el = $('day'), t = ny().min; el.hidden = !live() || holiday(); if (el.hidden) return;
    var seg = [[518, 555, 'Start', '8:38'], [555, 600, 'Pick', '9:15'], [600, 930, 'Can buy', '10:00 to 3:30'], [930, 972, 'Wrap up', '3:30']];
    el.innerHTML = seg.map(function (s) {
      var p = Math.max(0, Math.min(1, (t - s[0]) / (s[1] - s[0]))), on = t >= s[0] && t < s[1];
      return '<li class="' + (on ? 'on' : '') + '"' + (on ? ' aria-current="step"' : '') + ' style="--p:' + (p * 100).toFixed(1) + '%"><i></i><b>' + s[2] + '</b><span>' + s[3] + '</span></li>';
    }).join('');
  }

  function drawFacts() {
    var L = S.limits, r = dayResult(), used = live() && S.account ? Math.max(0, -S.account.day_pnl) : 0, k = tradesToday().length, half = halfSize();
    var pct = Math.min(100, used / L.daily_max_loss * 100), risk = L.risk_normal * (half ? 0.5 : 1), sp = S.scan && S.scan.spy;
    var no = live() && !S.account;
    $('facts').innerHTML =
      '<div><dt>' + (live() ? 'Result today' : 'Result ' + esc(dayLabel(S.session))) + '</dt><dd class="' + tone(r) + '">' + signed(r) + '</dd><dd>' + (no ? 'The broker did not answer' : 'Paper money') + '</dd></div>' +
      '<div><dt>Trades ' + (live() ? 'today' : 'next session') + '</dt><dd>' + k + ' of ' + L.max_trades_per_day + '</dd><dd>' + (k >= L.max_trades_per_day ? 'No more buys today' : 'Used so far') + '</dd></div>' +
      '<div><dt>Loss limit used</dt><dd>' + (no ? '?' : usd0(used)) + ' of $' + L.daily_max_loss + '</dd><dd><span class="meter"><i style="width:' + pct + '%;background:' + (pct >= 80 ? 'var(--down)' : pct >= 50 ? 'var(--warn)' : 'var(--up)') + '"></i></span>At $' + L.daily_max_loss + ' it sells everything</dd></div>' +
      '<div><dt>Risk on a normal trade</dt><dd>' + (half == null ? '$' + L.risk_normal : '$' + risk) + '</dd><dd>' + (half == null ? 'Halved when SPY is weak' : half ? 'Half size: SPY is ' + spyWord(sp) : 'Full size: SPY is trending up') + '</dd></div>';
  }
  function spyWord(sp) { return sp.state === 'Sideways' ? 'moving sideways' : /down/i.test(sp.state || '') ? 'trending down' : !sp.above200 ? 'below its 200-day average' : 'trending up'; }

  var MINOR = ['stop placed', 'carry check'];
  var BAD = ['error', 'kill', 'order error', 'stop missing', 'entry failed'];
  function logRow(e, full) { return '<li><time datetime="' + esc(e.ts) + '">' + esc(time(e.ts)) + '</time><span' + (BAD.indexOf(e.kind) >= 0 ? ' class="down"' : '') + '>' + (full ? '<b>' + esc(e.label) + '.</b> ' : '') + esc(e.text) + '</span></li>'; }
  function drawLog() {
    var all = S.events || [], main = all.filter(function (e) { return MINOR.indexOf(e.kind) < 0 && !(e.kind === 'closed' && e.by === 'bot'); });
    set('log-title', live() ? 'What happened today' : 'What happened ' + dayLabel(S.session));
    $('log').innerHTML = main.length ? main.map(function (e) { return logRow(e); }).join('') : '<li><span></span><span class="soft">Nothing yet. The first entry comes with the 9:15 AM scan.</span></li>';
    set('full-title', 'Full log, ' + dayLabel(S.session));
    $('full').innerHTML = all.length ? all.map(function (e) { return logRow(e, 1); }).join('') : '<li><span></span><span class="soft">Nothing yet.</span></li>';
  }

  // ---- the 30-trade test: one slot per trade, bar up or down from zero ----
  function testNet() { return (S.history || []).reduce(function (a, t) { return a + t.pnl; }, 0); }
  function testSay() {
    var h = S.history || [], x = testNet(), k = h.length, T = S.limits.test_trades;
    return !k ? 'No finished trades yet.' : (Math.abs(x) < 0.005 ? 'Even' : (x > 0 ? 'Up ' : 'Down ') + usd(x)) + ' after ' + k + (k > T ? ' trades' : ' of ' + T + ' trades');
  }
  function drawBars(id, H) {
    var el = $(id), h = S.history || [], N = Math.max(S.limits.test_trades, h.length), W = el.clientWidth; if (!W) return;
    var mx = Math.max.apply(null, h.map(function (t) { return Math.abs(t.pnl); }).concat([1]));
    var up = Math.max.apply(null, h.map(function (t) { return t.pnl; }).concat([0])) / mx, dn = Math.max.apply(null, h.map(function (t) { return -t.pnl; }).concat([0])) / mx;
    var plot = H - 26, z = 4 + (plot - 8) * (up + dn ? up / (up + dn) : 0.5), u = (plot - 8) / (up + dn || 1), sw = W / N, bw = Math.min(22, sw - 2);
    var o = '<svg height="' + H + '" viewBox="0 0 ' + W + ' ' + H + '" role="group" aria-label="Result of each trade">';
    for (var i = 0; i < N; i++) {
      var cx = sw * i + sw / 2, t = h[i];
      if (!t) { o += '<circle cx="' + cx + '" cy="' + z + '" r="1.5" fill="var(--soft)"/>'; continue; }
      var bh = Math.max(3, Math.abs(t.pnl) / mx * u), y = t.pnl >= 0 ? z - bh : z;
      o += '<g data-i="' + i + '" tabindex="0" role="img" aria-label="' + esc(t.ticker + ' ' + dayLabel(t.date) + ' ' + signed(t.pnl)) + '"><rect x="' + (sw * i) + '" y="0" width="' + sw + '" height="' + H + '" fill="transparent"/><rect x="' + (cx - bw / 2) + '" y="' + y + '" width="' + bw + '" height="' + bh + '" rx="2" fill="' + (t.pnl >= 0 ? 'var(--up)' : 'var(--down)') + '"/></g>';
    }
    o += '<line x1="0" x2="' + W + '" y1="' + z + '" y2="' + z + '" stroke="var(--line)"/>';
    o += '<text x="0" y="' + (H - 3) + '">Trade 1</text><text x="' + W + '" y="' + (H - 3) + '" text-anchor="end">Trade ' + N + '</text></svg>';
    el.innerHTML = o;
    function show(e) { var g = e.target.closest('[data-i]'); if (!g) return; var i = +g.dataset.i, t = h[i]; tip(el, sw * i + sw / 2, t.ticker + ', ' + dayLabel(t.date) + ': ' + signed(t.pnl), 95); }
    el.onpointerover = show; el.onclick = show; el.onfocus = null; el.onpointerleave = function () { untip(el); };
    el.querySelectorAll('[data-i]').forEach(function (g) { g.addEventListener('focus', show); g.addEventListener('blur', function () { untip(el); }); });
  }
  function drawTrades() {
    var h = S.history || [], k = h.length, won = h.filter(function (t) { return t.pnl > 0; }).length;
    set('test-say', testSay() + (k ? '. ' + won + ' made money, ' + (k - won) + ' did not.' : ''));
    set('tr-title', testSay());
    set('tr-sub', (k ? won + ' made money, ' + (k - won) + ' did not. ' : '') + 'The test runs for ' + S.limits.test_trades + ' trades to see if the bot follows its rules. It pauses itself if it is ever down ' + usd0(S.limits.test_drawdown_pause) + '.');
    $('trades').innerHTML = h.slice().reverse().map(function (t) {
      return '<li><h3>' + esc(t.ticker) + '<small>' + esc(dayLabel(t.date)) + '</small></h3><b class="' + tone(t.pnl) + '">' + signed(t.pnl) + '</b><p>Bought ' + esc(t.qty) + ' at ' + usd(t.fill) + ' and sold at ' + usd(t.exit_px) + (t.risk ? ', with ' + usd0(t.risk) + ' at risk' : '') + '. Sold because ' + esc(t.exit_text) + '.</p></li>';
    }).join('');
  }

  function why(r, fin) {
    if (fin.indexOf(r.ticker) >= 0) return '<b class="up">' + (live() ? 'Watching' : 'Picked') + '</b>';
    if (r.blocked) return esc(r.blocked);
    var f = r.fails || [], k = f[0] || '';
    if (!f.length) return r.core ? 'Qualified, but two others ranked higher' : 'Did not qualify';
    return /^gap/.test(k) ? (r.gap < 0 ? 'Opening lower' : 'Gap under 3%') : /prior-day high/.test(k) ? 'Not above yesterday\'s high' : /vol/.test(k) ? 'Too little premarket volume' : esc(k);
  }
  function drawStocks() {
    var sc = S.scan;
    if (!sc) { set('st-title', 'No scan yet'); set('st-sub', 'The bot scans about 300 stocks at 9:15 AM New York time.'); set('mk', 'Known after the scan.'); $('scan').innerHTML = ''; $('all').hidden = true; return; }
    var fin = sc.final, late = (S.watch || []).filter(function (w) { return w.added; });
    set('st-title', fin.length ? (live() ? 'Watching ' : 'Picked ') + and(fin) : 'No stock ' + (live() ? 'qualifies' : 'qualified') + (live() && ny().min < 720 ? ' yet' : ''));
    set('st-sub', sc.rows.length + ' stocks passed the daily filter and traded before the open' + (live() ? '' : ' on ' + dayLabel(S.session)) + '. To be picked, a stock must be up 3% or more, above yesterday\'s high, with real premarket volume.' + (late.length ? ' ' + late.map(function (w) { return w.ticker + ' was added at ' + hm(+w.added.split(':')[0] * 60 + +w.added.split(':')[1]); }).join('; ') + '.' : ''));
    var sp = sc.spy;
    if (sp) {
      var pct = (sp.close / sp.sma200 - 1) * 100, half = halfSize();
      set('mk-title', 'The market is ' + spyWord(sp));
      set('mk', 'SPY closed at ' + usd(sp.close) + ' on ' + dayLabel(sp.date) + ', ' + Math.abs(pct).toFixed(1) + '% ' + (pct < 0 ? 'below' : 'above') + ' its 200-day average. ' + (half ? 'The bot still trades, at half size: $' + S.limits.risk_normal / 2 + ' at risk on a normal trade, $' + S.limits.risk_aplus / 2 + ' on an A+ one.' : 'The bot trades at full size: $' + S.limits.risk_normal + ' at risk on a normal trade, $' + S.limits.risk_aplus + ' on an A+ one.'));
    }
    var rows = sc.rows.slice().sort(function (a, b) { return (fin.indexOf(b.ticker) >= 0) - (fin.indexOf(a.ticker) >= 0) || b.gap - a.gap; });
    $('scan').innerHTML = (showAll ? rows : rows.slice(0, 12)).map(function (r) {
      var g = r.gap * 100, met = 0; for (var k = 1; k <= 9; k++) if (r.boxes && r.boxes[k]) met++;
      return '<tr' + (fin.indexOf(r.ticker) >= 0 ? ' class="pick"' : '') + '><td class="tk">' + esc(r.ticker) + '<small>' + esc(r.group) + '</small></td><td class="r nw">' + (g > 0 ? '+' : g < 0 ? '\u2212' : '') + Math.abs(g).toFixed(1) + '%</td><td class="r wide">' + (r.rvol == null ? '?' : (+r.rvol).toFixed(1) + '\u00d7 normal') + '</td><td class="r wide">' + met + ' of 9</td><td>' + why(r, fin) + '</td></tr>';
    }).join('');
    $('all').hidden = rows.length <= 12; set('all', showAll ? 'Show fewer' : 'Show all ' + rows.length);
  }
  $('all').addEventListener('click', function () { showAll = !showAll; drawStocks(); });

  function mark(k) { return k === 'ok' ? '<svg class="up" viewBox="0 0 20 20" role="img" aria-label="Working"><path d="M4 10.5l4 4 8-9" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>' : k === 'bad' ? '<svg class="down" viewBox="0 0 20 20" role="img" aria-label="Problem"><path d="M5 5l10 10M15 5L5 15" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"/></svg>' : '<svg class="soft" viewBox="0 0 20 20" role="img" aria-label="Idle"><path d="M5 10h10" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"/></svg>'; }
  function runWord(r) { return r.status !== 'completed' ? (r.status === 'in_progress' ? ['ok', 'Running now'] : ['idle', 'Waiting to start']) : r.conclusion === 'success' ? ['ok', 'Finished'] : r.conclusion === 'cancelled' ? ['idle', 'Replaced by a newer run'] : ['bad', 'Failed']; }
  function took(a, b) { var m = Math.round((new Date(b) - new Date(a)) / 60000); return m < 1 ? 'under 1 min' : m < 60 ? m + ' min' : Math.floor(m / 60) + ' h ' + (m % 60) + ' min'; }
  function drawSystem() {
    var src = S.sources, runs = S.runs || [], L = S.limits, a = S.account, h = [], bad = 0;
    function add(k, t, p) { if (k === 'bad') bad++; h.push('<li>' + mark(k) + '<div><b>' + esc(t) + '</b><p>' + esc(p) + '</p></div></li>'); }
    if (!src.runs.ok) add('bad', 'Runs', src.runs.error); else if (runs[0]) { var w = runWord(runs[0]); add(w[0], 'Bot', (w[1] === 'Running now' ? 'Running since ' + when(runs[0].created_at) : 'Last run started ' + when(runs[0].created_at) + ': ' + w[1].toLowerCase()) + '.'); } else add('idle', 'Bot', 'No runs yet.');
    add('ok', 'Schedule', 'Starts at 8:38 AM, 10:25 AM and 2:15 PM on weekdays. Next start ' + nextStart() + '.');
    if (src.state.ok) add('ok', 'Bot\'s records', S.day && S.day.last_tick ? 'Last update ' + when(S.day.last_tick) + '.' : 'Connected.'); else add('bad', 'Bot\'s records', src.state.error);
    if (src.broker.ok && a && !a.trading_blocked) add('ok', 'Alpaca paper account', 'Connected, ' + usd(a.equity) + ' in paper money.'); else add('bad', 'Alpaca paper account', src.broker.ok ? 'Alpaca has blocked trading on this account.' : src.broker.error);
    if (src.prices && !src.prices.ok) add('bad', 'Prices for the charts', src.prices.error + '. This only affects the charts on this page.');
    $('health').innerHTML = h.join('');
    set('sys-title', bad ? n(bad, 'thing needs', 'things need') + ' a look' : 'Everything is working');
    var halt = S.flags.halt;
    $('acts').innerHTML = act(halt ? 'resume' : 'pause', halt ? 'New trades are paused' : 'Pause new trades', halt ? 'Let the bot buy again.' : 'The bot stops buying. Positions you hold keep their stops and targets.', halt ? 'Resume' : 'Pause') +
      act('run', 'Start a run now', 'Safe at any time: the bot only does what is due.', 'Start run') +
      '<div class="act"><div><b>Close a position yourself</b><p>Use the Alpaca app. The bot notices and records the sale.</p></div></div>';
    var used = a ? Math.max(0, -a.day_pnl) : null, o = live() && S.day ? S.day.orders : 0;
    $('limits').innerHTML = [
      ['Loss in one day', usd0(L.daily_max_loss), used == null ? '?' : usd0(used)], ['Trades in one day', L.max_trades_per_day, tradesToday().length],
      ['Positions at once', L.max_open_positions, (S.positions || []).length], ['Orders in one day', L.max_orders_per_day, o],
      ['Risk on a normal trade', usd0(L.risk_normal), ''], ['Risk on an A+ trade', usd0(L.risk_aplus), ''], ['Size of one position', usd0(L.notional_cap), ''], ['Held overnight, all together', usd0(L.carry_max_notional), ''],
      ['Loss over the whole test', usd0(L.test_drawdown_pause), S.test_pnl == null ? '?' : usd0(Math.max(0, -S.test_pnl))]
    ].map(function (r) { return '<tr><td>' + r[0] + '</td><td class="r">' + r[1] + '</td><td class="r">' + r[2] + '</td></tr>'; }).join('');
    $('runs').innerHTML = runs.map(function (r) { var w = runWord(r); return '<tr><td>' + esc(when(r.created_at)) + '</td><td class="wide">' + (r.status === 'completed' ? took(r.started_at || r.created_at, r.updated_at) : '') + '</td><td class="' + (w[0] === 'bad' ? 'down' : '') + '">' + w[1] + '</td><td class="r"><a href="' + esc(r.url) + '" target="_blank" rel="noopener">Open</a></td></tr>'; }).join('');
  }
  function act(id, t, p, b) { return '<div class="act"><div><b>' + t + '</b><p>' + p + '</p></div><button class="btn" data-do="' + id + '">' + b + '</button></div>'; }

  // ---- pause / resume / start a run: always asks first ----
  var ASK = {
    pause: ['Pause new trades?', 'The bot stops buying within about a minute. Positions you hold keep their stops and targets.', 'Pause'],
    resume: ['Resume new trades?', 'The bot can buy again within about a minute.', 'Resume'],
    run: ['Start a run now?', 'It shows up under Recent runs within a minute. The bot only does what is due.', 'Start run'] };
  var dlg = $('dlg'), doing = null;
  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-do]'); if (!b) return;
    doing = b.dataset.do; var q = ASK[doing]; set('dlg-t', q[0]); set('dlg-p', q[1]); set('dlg-ok', q[2]); $('dlg-ok').hidden = false; $('dlg-ok').disabled = false; set('dlg-no', 'Cancel'); dlg.showModal();
  });
  $('dlg-no').addEventListener('click', function () { dlg.close(); });
  $('dlg-ok').addEventListener('click', function () {
    var ok = $('dlg-ok'), id = doing; ok.disabled = true; ok.textContent = 'Sending\u2026';
    fetch('/api/' + id, { method: 'POST', headers: { 'X-Console': '1' } })
      .then(function (r) { return r.json().catch(function () { return { ok: false, message: 'The page got no clear answer (HTTP ' + r.status + '). Reload and check before trying again.' }; }); })
      .catch(function () { return { ok: false, message: 'No connection. Nothing was confirmed; reload and check before trying again.' }; })
      .then(function (j) {
        if (doing !== id) return;
        set('dlg-t', j.ok ? { pause: 'Paused', resume: 'Resumed', run: 'Run started' }[id] : 'That did not work'); set('dlg-p', j.message); ok.hidden = true; set('dlg-no', 'Done');
        setTimeout(load, 1500);
      });
  });

  function drawClock() {
    var a = tf.format(new Date()), b = here.format(new Date());
    $('clock').innerHTML = '<span class="nw">' + a + ' New York</span>' + (a !== b ? '<br><span class="nw">' + b + ' your time</span>' : '');
  }
  function render() {
    var h = headline(); set('say', h[1]); $('say').className = h[0]; set('say2', h[2]);
    var p = $('pause'), halt = S.flags.halt; p.hidden = false; p.textContent = halt ? 'Resume' : 'Pause'; p.dataset.do = halt ? 'resume' : 'pause'; p.className = 'btn' + (halt ? ' solid' : ''); p.setAttribute('aria-label', halt ? 'Resume new trades' : 'Pause new trades');
    drawFacts(); drawLog(); drawTrades(); drawStocks(); drawSystem(); draw();
    set('foot', 'All times are New York time. Chart prices come from one exchange (IEX) and can differ by a few cents from the prices the bot trades on. Updated ' + time(S.asof) + ', refreshes every minute.');
  }
  // What depends on width or the clock.
  function draw() { drawClock(); if (!S) return; drawPlots(); drawDay(); drawBars('bars1', 130); drawBars('bars2', 190); }

  function load() {
    fetch('/api/status', { cache: 'no-store', credentials: 'same-origin' })
      .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      .then(function (j) { S = j; lastOk = Date.now(); render(); })
      .catch(function (e) {
        console.error(e);
        if (S && Date.now() - lastOk < 150000) return;   // one missed refresh is not worth a warning
        $('say').className = 'warn'; set('say', S ? 'This page is out of date' : 'The page could not load');
        $('say2').innerHTML = (S ? 'Last updated ' + time(S.asof) + '. ' : '') + 'Your sign-in may have expired. The bot itself is not affected. <a href="/">Reload to sign in</a>';
      });
  }

  function show() {
    var h = location.hash.slice(1); h = OLD[h] || h; var v = views.indexOf(h) >= 0 ? h : 'today';
    views.forEach(function (x) { $('v-' + x).hidden = x !== v; });
    $('stage-body').hidden = v !== 'today';
    document.querySelectorAll('nav a').forEach(function (a) { if (a.getAttribute('href') === '#' + v) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current'); });
    draw();
  }
  addEventListener('hashchange', function () { show(); scrollTo(0, 0); });
  var rz; addEventListener('resize', function () { clearTimeout(rz); rz = setTimeout(draw, 120); });
  show(); load(); setInterval(load, 60000); setInterval(drawClock, 15000);
  // iOS freezes timers while the home-screen app is in the background: refresh as soon as it is opened again.
  document.addEventListener('visibilitychange', function () { if (!document.hidden) load(); });
})();
</script>
</body>
</html>
`;

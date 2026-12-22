// The console page served at / (behind Cloudflare Access). Edit here; it reads everything from /api/status.
// Written as String.raw so backslashes stay as they are; the page must not contain backticks or "${".
export const PAGE = String.raw`<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex">
<title>TJL Bot Live</title>
<!-- iPhone home-screen app. The icon comes from this public repo because Cloudflare Access covers every path here. -->
<link rel="apple-touch-icon" sizes="180x180" href="https://raw.githubusercontent.com/valdezemanuel25/Trading/main/tjl-starter/icon/apple-touch-icon.png">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="TJL Bot">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
/* VOICE work: an operations console any trading desk could run a strategy from; calm, exact, nothing decorative
   IDEA the desk's strategy monitor: status first, one answer per question, detail one click away
   PICTURE the session timeline stepper: every scheduled step of the trading day with its state
   COLOUR white ground, near-black ink, one sober blue for action, green/amber/red only for state
   TYPE Inter throughout, tabular figures in every number column
   LAYOUT laptop: left nav + content (banner, KPIs, timeline, two cards); phone: top bar, scrolling tabs, one column */
:root{color-scheme:light dark;--bg:light-dark(#ffffff,#0f1216);--side:light-dark(#f6f7f9,#14181e);--panel:light-dark(#ffffff,#161a20);--sub:light-dark(#f6f7f9,#1b2027);--line:light-dark(#e3e6ea,#2a3038);--ink:light-dark(#0f1720,#e8ecf1);--soft:light-dark(#5b6573,#9aa4b1);--blue:light-dark(#1f5bd8,#7aa5ff);--blue-bg:light-dark(#eaf1ff,#1a2640);--green:light-dark(#12805c,#4cc795);--green-bg:light-dark(#e7f6ef,#15291f);--amber:light-dark(#a35400,#f0a54a);--amber-bg:light-dark(#fff3e3,#2c2113);--red:light-dark(#c62f3d,#ff7a86);--red-bg:light-dark(#fdecee,#2e171b)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
html,body{background:var(--bg)}
body{margin:0;color:var(--ink);font:15px/1.5 Inter,system-ui,sans-serif;overflow-x:clip}
button{font:inherit;color:inherit}
.num{font-variant-numeric:tabular-nums;white-space:nowrap}
/* top bar */
.topbar{display:flex;flex-wrap:wrap;align-items:center;gap:10px 20px;justify-content:space-between;padding:12px max(24px,env(safe-area-inset-right,0px)) 12px max(24px,env(safe-area-inset-left,0px));border-bottom:1px solid var(--line);background:var(--panel)}
.brand{display:flex;align-items:center;gap:10px;font-weight:600;font-size:16px}
.brand svg{flex:none}
.brand small{font-weight:400;color:var(--soft);font-size:14px;padding-left:12px;border-left:1px solid var(--line)}
.meta{display:flex;flex-wrap:wrap;align-items:center;gap:8px 14px;font-size:13px;color:var(--soft)}
.badge{display:inline-flex;align-items:center;gap:6px;font-size:13px;font-weight:500;border-radius:6px;padding:3px 9px;white-space:nowrap}
.b-blue{background:var(--blue-bg);color:var(--blue)}.b-green{background:var(--green-bg);color:var(--green)}.b-amber{background:var(--amber-bg);color:var(--amber)}.b-red{background:var(--red-bg);color:var(--red)}.b-grey{background:var(--sub);color:var(--soft)}
.dot{width:8px;height:8px;border-radius:50%;background:currentColor;flex:none}
/* shell */
.shell{display:grid}
@media(min-width:900px){.shell{grid-template-columns:232px minmax(0,1fr);min-height:calc(100vh - 57px)}}
nav{background:var(--side);border-right:1px solid var(--line);padding:16px 12px}
nav .label{font-size:13px;color:var(--soft);padding:4px 10px 8px}
nav a{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:9px 10px;border-radius:8px;color:var(--ink);text-decoration:none;font-weight:500;min-height:40px}
nav a:hover{background:var(--line)}
nav a[aria-current=page]{background:var(--blue-bg);color:var(--blue)}
nav a span{font-size:13px;font-weight:400;color:var(--soft)}
@media(max-width:899px){nav{border-right:0;border-bottom:1px solid var(--line);padding:8px max(16px,env(safe-area-inset-left,0px));display:flex;gap:4px;overflow-x:auto;scroll-snap-type:x mandatory}nav .label{display:none}nav a{flex:none;scroll-snap-align:start}nav a span{display:none}}
main{padding:28px max(5vw,16px,env(safe-area-inset-right,0px)) 48px max(5vw,16px,env(safe-area-inset-left,0px))}
@media(min-width:900px){main{padding-left:40px;padding-right:40px}}
.view{max-width:1100px}
h1{font-size:clamp(26px,3vw,32px);line-height:1.15;letter-spacing:-.015em;margin:0 0 4px;font-weight:600}
.sub{color:var(--soft);margin:0 0 22px}
h2{font-size:17px;font-weight:600;margin:0}
.sec{margin-top:28px}
.sec-head{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:baseline;gap:6px 12px;margin-bottom:12px}
.sec-head p{margin:0;color:var(--soft);font-size:14px}
/* status banner */
.banner{display:grid;grid-template-columns:auto minmax(0,1fr);gap:14px;align-items:start;border:1px solid var(--line);border-left:4px solid var(--blue);border-radius:10px;padding:16px 18px;background:var(--panel)}
@media(min-width:760px){.banner{grid-template-columns:auto minmax(0,1fr) auto;align-items:center}}
.banner .ic{width:36px;height:36px;border-radius:50%;display:grid;place-items:center;background:var(--blue-bg);color:var(--blue)}
.banner b{display:block;font-size:18px;font-weight:600}
.banner p{margin:2px 0 0;color:var(--soft)}
.next{grid-column:1/-1;border-top:1px solid var(--line);padding-top:12px;font-size:14px}
@media(min-width:760px){.next{grid-column:auto;border-top:0;padding-top:0;border-left:1px solid var(--line);padding-left:18px;text-align:right}}
.next span{display:block;color:var(--soft);font-size:13px}
.next strong{font-weight:600}
/* KPIs */
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(11em,1fr));gap:12px;margin-top:16px}
.kpi{border:1px solid var(--line);border-radius:10px;padding:14px 16px;background:var(--panel)}
.kpi .l{font-size:13px;color:var(--soft)}
.kpi .v{font-size:26px;font-weight:600;margin-top:2px;letter-spacing:-.01em}
.kpi .v small{font-size:14px;font-weight:400;color:var(--soft);margin-left:4px}
.meter{height:6px;border-radius:3px;background:var(--sub);margin-top:10px;overflow:hidden}
.meter i{display:block;height:100%;background:var(--green);width:0}
/* timeline stepper */
.steps{list-style:none;margin:0;padding:0;display:grid;gap:0}
@media(min-width:760px){.steps{grid-template-columns:repeat(6,minmax(0,1fr))}}
.step{position:relative;padding:0 12px 18px 34px}
@media(min-width:760px){.step{padding:34px 12px 0 0}}
.step::before{content:"";position:absolute;left:11px;top:22px;bottom:0;width:2px;background:var(--line)}
@media(min-width:760px){.step::before{left:24px;right:0;top:11px;bottom:auto;width:auto;height:2px}}
.step:last-child::before{display:none}
.mark{position:absolute;left:0;top:0;width:24px;height:24px;border-radius:50%;display:grid;place-items:center;border:2px solid var(--line);background:var(--panel);color:var(--soft)}
.done .mark{background:var(--green);border-color:var(--green);color:#fff}
.done::before{background:var(--green)}
.skip .mark{border-style:dashed}
.next-s .mark{border-color:var(--blue);color:var(--blue)}
.step .t{font-size:13px;color:var(--soft)}
.step b{display:block;font-weight:600;font-size:15px}
.step p{margin:2px 0 0;font-size:14px;color:var(--soft)}
/* cards */
.grid2{display:grid;gap:16px}
@media(min-width:900px){.grid2{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}}
.card{border:1px solid var(--line);border-radius:10px;background:var(--panel);padding:18px}
.card h2{margin-bottom:12px}
.kv{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:10px 16px;margin:0}
.kv dt{color:var(--soft)}
.kv dd{margin:0;text-align:right;font-weight:500}
.callout{margin-top:14px;padding:10px 12px;border-radius:8px;background:var(--sub);font-size:14px}
.hrow{display:grid;grid-template-columns:auto minmax(0,1fr) auto;gap:10px 12px;align-items:start;padding:10px 0;border-top:1px solid var(--line)}
.hrow:first-of-type{border-top:0;padding-top:0}
.hrow .dot{margin-top:7px}
.hrow b{font-weight:500}
.hrow p{margin:1px 0 0;font-size:14px;color:var(--soft)}
.hrow .when{font-size:13px;color:var(--soft);white-space:nowrap}
.ok{color:var(--green)}.warn{color:var(--amber)}.bad{color:var(--red)}.idle{color:var(--soft)}
/* tables */
.scroll{overflow-x:auto;border:1px solid var(--line);border-radius:10px;background:var(--panel)}
table{width:100%;border-collapse:collapse;font-size:14px}
th{text-align:left;font-weight:500;color:var(--soft);font-size:13px;padding:10px 14px;border-bottom:1px solid var(--line);background:var(--sub);white-space:nowrap}
td{padding:11px 14px;border-bottom:1px solid var(--line);vertical-align:middle}
tr:last-child td{border-bottom:0}
td.r,th.r{text-align:right}
td.tk{font-weight:600}
.boxes{display:inline-flex;gap:3px;vertical-align:middle;margin-right:8px}
.boxes i{width:10px;height:10px;border-radius:2px;background:var(--green)}
.boxes i.n{background:transparent;box-shadow:inset 0 0 0 1.5px var(--line)}
.boxes i.q{background:transparent;box-shadow:inset 0 0 0 1.5px var(--soft)}
.link{color:var(--blue);text-decoration:none;font-weight:500}
.link:hover{text-decoration:underline}
.legend{display:grid;grid-template-columns:repeat(auto-fit,minmax(15em,1fr));gap:6px 18px;margin:14px 0 0;padding:0;list-style:none;font-size:14px;color:var(--soft)}
.legend b{color:var(--ink);font-weight:600;margin-right:6px}
@media(max-width:600px){table{font-size:13px}th,td{padding:8px 8px}.stack thead{display:none}.stack tr{display:grid;padding:8px 12px;border-bottom:1px solid var(--line)}.stack tr:last-child{border-bottom:0}.stack td{display:flex;justify-content:space-between;gap:12px;border:0;padding:4px 0;text-align:right}.stack td::before{content:attr(data-l);color:var(--soft);text-align:left}}
/* controls */
.ctl{display:grid;gap:12px}
.ctl-row{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:12px 18px;align-items:center;border:1px solid var(--line);border-radius:10px;padding:16px 18px;background:var(--panel)}
.ctl-row b{font-weight:600}
.ctl-row p{margin:2px 0 0;color:var(--soft);font-size:14px}
@media(max-width:600px){.ctl-row{grid-template-columns:1fr}}
.btn{border:1px solid var(--line);background:var(--panel);border-radius:8px;padding:10px 16px;min-height:44px;font-weight:500;cursor:pointer;white-space:nowrap}
.btn:hover{border-color:var(--soft)}
.btn:focus-visible{outline:2px solid var(--blue);outline-offset:2px}
.btn.primary{background:var(--blue);border-color:var(--blue);color:#fff}
.btn.danger{color:var(--red);border-color:color-mix(in srgb,var(--red) 45%,var(--line))}
.btn.danger.solid{background:var(--red);border-color:var(--red);color:#fff}
.confirm{grid-column:1/-1;border-top:1px solid var(--line);padding-top:12px;display:flex;flex-wrap:wrap;gap:10px;align-items:center}
.confirm p{flex:1 1 16em;margin:0;font-size:14px}
.result{grid-column:1/-1;font-size:14px;color:var(--soft)}
footer{margin-top:36px;padding-top:14px;border-top:1px solid var(--line);color:var(--soft);font-size:13px;max-width:1100px}
</style>

</head>
<body>
<header class="topbar">
  <div class="brand">
    <svg width="26" height="26" viewBox="0 0 26 26" aria-hidden="true"><rect width="26" height="26" rx="6" fill="var(--blue)"/><path d="M6 17l4.5-4.5 3 3L20 9" stroke="#fff" stroke-width="2.2" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>
    Strategy Monitor <small>Trend Join Long</small>
  </div>
  <div class="meta"><span class="badge b-amber">Paper account</span><span id="statebadge"></span><span class="num" id="updated">Loading…</span></div>
</header>

<div class="shell">
<nav aria-label="Sections">
  <div class="label">Monitor</div>
  <a href="#overview">Overview</a>
  <a href="#scan">Morning scan <span class="num" id="n-scan"></span></a>
  <a href="#runs">Runs <span class="num" id="n-runs"></span></a>
  <a href="#risk">Risk limits</a>
  <a href="#activity">Activity log</a>
  <a href="#controls">Controls</a>
</nav>

<main>
<section class="view" id="v-overview">
  <h1>Overview</h1>
  <p class="sub">Trend Join Long · automated intraday, long only · US stocks · Alpaca paper</p>
  <div id="banner" class="banner" role="status"><span class="ic"></span><div><b>Loading…</b><p>Reading the bot, GitHub and the broker.</p></div></div>
  <div class="kpis" id="kpis"></div>
  <div class="sec" id="posbox" hidden>
    <div class="sec-head"><h2>Open positions</h2><p>Stops sit at the broker</p></div>
    <div class="scroll"><table class="stack"><thead><tr><th>Symbol</th><th class="r">Shares</th><th class="r">Avg cost</th><th class="r">Last</th><th class="r">Unrealized</th><th class="r">Stop</th></tr></thead><tbody id="posrows"></tbody></table></div>
  </div>
  <div class="sec">
    <div class="sec-head"><h2 id="sess-title">Session</h2><p>Times in New York (ET)</p></div>
    <ol class="steps" id="steps"></ol>
  </div>
  <div class="sec grid2">
    <div class="card"><h2>Market regime</h2><div id="regime"></div></div>
    <div class="card"><h2>System health</h2><div id="health"></div></div>
  </div>
</section>

<section class="view" id="v-scan" hidden>
  <h1>Morning scan</h1>
  <p class="sub" id="scan-sub"></p>
  <div class="scroll"><table class="stack"><thead><tr><th>Ticker</th><th>Sector</th><th class="r">Gap</th><th class="r">Premarket volume vs normal</th><th>A+ checks</th><th>Decision</th></tr></thead><tbody id="scanrows"></tbody></table></div>
  <ul class="legend">
    <li><b>1</b>Gap 3%+ above prior-day high, premarket volume</li><li><b>2</b>Daily range 4%+</li><li><b>3</b>Dollar volume $5B+ a day</li>
    <li><b>4</b>Market cap $100B+</li><li><b>5</b>In a top-2 sector</li><li><b>6</b>Real catalyst (checked after the close)</li>
    <li><b>7</b>Not extended (within 10% of 20-day average)</li><li><b>8</b>Upper part of 52-week range</li><li><b>9</b>SPY trending</li>
  </ul>
  <p class="sub" style="margin-top:14px">Green: met. Outlined: not met. Grey outline: not known at scan time.</p>
</section>

<section class="view" id="v-runs" hidden>
  <h1>Runs</h1>
  <p class="sub">Each run is one GitHub Actions job. Extra or late runs are harmless: the bot acts only on what is due by the New York clock.</p>
  <div class="scroll"><table class="stack"><thead><tr><th>Started (ET)</th><th>Started by</th><th class="r">Duration</th><th>Result</th><th>Details</th></tr></thead><tbody id="runrows"></tbody></table></div>
</section>

<section class="view" id="v-risk" hidden>
  <h1>Risk limits</h1>
  <p class="sub">Enforced by the bot before every order. Stops sit at the broker, so a stopped job never leaves a position unprotected.</p>
  <div class="scroll"><table class="stack"><thead><tr><th>Limit</th><th class="r">Setting</th><th class="r">Used today</th><th>Status</th></tr></thead><tbody id="riskrows"></tbody></table></div>
</section>

<section class="view" id="v-activity" hidden>
  <h1>Activity log</h1>
  <p class="sub" id="act-sub">Newest first. Every decision and order the bot makes.</p>
  <div class="scroll"><table class="stack"><thead><tr><th>Time (ET)</th><th>Type</th><th>Event</th></tr></thead><tbody id="logrows"></tbody></table></div>
</section>

<section class="view" id="v-controls" hidden>
  <h1>Controls</h1>
  <p class="sub">Every action asks you to confirm first. Pause and resume reach a running bot within about a minute.</p>
  <div class="ctl" id="ctl"></div>
</section>

<footer>Data: the bot's state branch and run history on GitHub, and the Alpaca paper account. Refreshes every minute.</footer>
</main>
</div>

<script>
(function () {
  var S = null, lastOk = 0;
  var views = ['overview', 'scan', 'runs', 'risk', 'activity', 'controls'];
  function $(id) { return document.getElementById(id); }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  var tf = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit' });
  var tfs = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit', second: '2-digit' });
  var dayOf = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' });
  var dlab = new Intl.DateTimeFormat('en-US', { timeZone: 'UTC', weekday: 'short', month: 'short', day: 'numeric' });
  function time(iso) { return iso ? tf.format(new Date(iso)) : ''; }
  function etDay(iso) { return iso ? dayOf.format(new Date(iso)) : ''; }
  function dayLabel(d) { return d ? dlab.format(new Date(d + 'T12:00:00Z')) : ''; }
  function when(iso) { return etDay(iso) === S.today ? time(iso) : dayLabel(etDay(iso)) + ', ' + time(iso); }
  function hm(min) { var h = Math.floor(min / 60), m = min % 60, ap = h >= 12 ? 'PM' : 'AM'; h = h % 12 || 12; return h + ':' + (m < 10 ? '0' : '') + m + ' ' + ap; }
  function money(x, sign) {
    if (x == null || isNaN(x)) return '–';
    var s = Math.abs(x).toLocaleString('en-US', { style: 'currency', currency: 'USD' });
    return (x < 0 ? '-' : (sign && x > 0 ? '+' : '')) + s;
  }
  function badge(cls, t) { return '<span class="badge ' + cls + '">' + esc(t) + '</span>'; }
  function dur(a, b) { if (!a || !b) return '–'; var s = Math.max(0, Math.round((new Date(b) - new Date(a)) / 1000)); return s < 60 ? s + ' s' : Math.floor(s / 60) + ' min ' + (s % 60) + ' s'; }
  function etMin(iso) { var p = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: 'numeric', hourCycle: 'h23' }).formatToParts(new Date(iso)); var h = 0, m = 0; p.forEach(function (x) { if (x.type === 'hour') h = +x.value; if (x.type === 'minute') m = +x.value; }); return h * 60 + m; }
  function nyMinutes() { var p = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: 'numeric', hourCycle: 'h23' }).formatToParts(new Date()); var h = 0, m = 0; p.forEach(function (x) { if (x.type === 'hour') h = +x.value; if (x.type === 'minute') m = +x.value; }); return h * 60 + m; }

  function nextText() {
    var n = S.next_run; if (!n) return '–';
    return (n.day === S.today ? 'Today' : dayLabel(n.day)) + ', ' + hm(n.et_minutes) + ' ET';
  }
  function tradesToday() { return (S.trades || []).filter(function (t) { return t.id.indexOf(S.today) === 0; }); }
  function ev(kind) { return (S.events || []).filter(function (e) { return e.kind === kind; }); }
  function firstEv(kind) { var a = ev(kind); return a.length ? a[a.length - 1] : null; }

  function renderBanner() {
    var fl = S.flags || {}, d = S.day || {}, pos = S.positions || [], today = S.session === S.today;
    var tone = 'var(--blue)', title, body;
    var tt = tradesToday().length;
    if (fl.flatten) { tone = 'var(--red)'; title = 'Close-all file is set'; body = 'FLATTEN is on the state branch: the bot closes every position and opens none while it is there.'; }
    else if (fl.halt) { tone = 'var(--amber)'; title = 'Paused: no new trades'; body = 'Open positions keep their stops and targets. Resume under Controls to allow new trades.'; }
    else if (today && d.halted) { tone = 'var(--red)'; title = 'Stopped for today'; body = d.halted; }
    else if (pos.length) { title = 'In a trade: ' + pos.map(function (p) { return p.symbol; }).join(', '); body = 'Unrealized ' + money(pos.reduce(function (a, p) { return a + (p.upl || 0); }, 0), true) + '. Stops and targets are managed automatically.'; }
    else if (!today) { tone = 'var(--soft)'; title = S.next_run && S.next_run.day === S.today ? 'Waiting for today\'s run' : 'Market closed'; body = S.session ? 'Last session ' + dayLabel(S.session) + ': ' + (lastSummary() || 'no activity') + '.' : 'No session recorded yet.'; }
    else if (!d.plan_done) { title = 'Waiting for the 9:15 scan'; body = 'The scan uses premarket data up to 9:00 AM and picks at most 2 stocks.'; }
    else if (d.final.length && !d.eod_done) { title = 'Watching ' + d.final.join(', '); body = 'Entries 10:00 AM–3:30 PM, only on a break above the premarket high and the high of day.'; }
    else { title = tt ? 'Flat. ' + tt + ' trade' + (tt > 1 ? 's' : '') + ' today.' : 'Flat. No trade today.'; body = tt ? 'All positions are closed.' : 'The morning scan found no stock that met every rule. No orders were sent.'; }
    var b = $('banner'); b.style.borderLeftColor = tone;
    b.innerHTML = '<span class="ic" style="color:' + tone + '"><svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><circle cx="9" cy="9" r="7.5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M5.5 9h7" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg></span>' +
      '<div><b>' + esc(title) + '</b><p>' + esc(body) + '</p></div>' +
      '<div class="next"><span>Next scheduled start</span><strong class="num">' + esc(nextText()) + '</strong><span>Started by the scheduler</span></div>';
  }
  function lastSummary() { var p = firstEv('plan'), e = firstEv('eod'); if (e) return e.text.replace(/\.$/, ''); if (p) return p.text.replace(/\.$/, ''); return ''; }

  function renderKpis() {
    var a = S.account, L = S.limits, pos = S.positions || [];
    var pnl = a ? a.day_pnl : null, used = pnl == null ? null : Math.max(0, -pnl), pct = used == null ? 0 : Math.min(100, used / L.daily_max_loss * 100);
    var col = pct >= 80 ? 'var(--red)' : pct >= 50 ? 'var(--amber)' : 'var(--green)';
    $('kpis').innerHTML =
      '<div class="kpi"><div class="l">P&amp;L today</div><div class="v num ' + (pnl > 0 ? 'ok' : pnl < 0 ? 'bad' : '') + '">' + money(pnl, true) + '</div></div>' +
      '<div class="kpi"><div class="l">Open positions</div><div class="v num">' + pos.length + '<small>of ' + L.max_open_positions + '</small></div></div>' +
      '<div class="kpi"><div class="l">Trades today</div><div class="v num">' + tradesToday().length + '<small>of ' + L.max_trades_per_day + '</small></div></div>' +
      '<div class="kpi"><div class="l">Daily loss used</div><div class="v num">' + money(used) + '<small>of $' + L.daily_max_loss + '</small></div><div class="meter"><i style="width:' + pct + '%;background:' + col + '"></i></div></div>';
    $('posbox').hidden = !pos.length;
    $('posrows').innerHTML = pos.map(function (p) {
      return '<tr><td class="tk" data-l="Symbol">' + esc(p.symbol) + '</td><td class="r num" data-l="Shares">' + esc(p.qty) + '</td><td class="r num" data-l="Avg cost">' + money(p.avg) + '</td><td class="r num" data-l="Last">' + money(p.price) + '</td><td class="r num ' + (p.upl >= 0 ? 'ok' : 'bad') + '" data-l="Unrealized">' + money(p.upl, true) + '</td><td class="r num" data-l="Stop">' + (p.stop == null ? '<span class="bad">none</span>' : money(p.stop)) + '</td></tr>';
    }).join('');
  }

  function renderSteps() {
    var today = S.session === S.today, d = S.day || {}, m = today ? nyMinutes() : 24 * 60;
    var runs = (S.runs || []).filter(function (r) { return etDay(r.created_at) === S.session && etMin(r.created_at) >= 8 * 60; });
    var first = runs.length ? runs[runs.length - 1] : null;
    var plan = firstEv('plan'), eod = firstEv('eod'), entries = ev('entry'), carry = ev('carry'), exits = ev('close').concat(ev('closed').filter(function (e) { return e.text.indexOf('Market closed') < 0; }));
    var rows = S.scan ? S.scan.rows.length : 0, final = d.final || [];
    var st = [];
    st.push(first ? ['done', time(first.created_at), 'Run started', first.conclusion === 'failure' ? 'Run failed: see Runs' : 'Tests passed'] : [today && m < 9 * 60 + 15 ? 'next' : 'skip', '8:38 AM', 'Run started', today ? 'Scheduled' : 'No run']);
    st.push(plan ? ['done', time(plan.ts), 'Morning scan', final.length ? 'Selected ' + final.join(', ') : '0 of ' + rows + ' names qualified'] : ['next', '9:15 AM', 'Morning scan', 'Premarket data to 9:00']);
    st.push(entries.length ? ['done', '10:00 AM–3:30 PM', 'Entry window', entries.length + ' entr' + (entries.length > 1 ? 'ies' : 'y')] : plan && !final.length ? ['skip', '10:00 AM–3:30 PM', 'Entry window', 'Not needed: nothing to watch'] : m >= 600 && m <= 930 ? ['next', '10:00 AM–3:30 PM', 'Entry window', 'Watching now'] : ['next', '10:00 AM–3:30 PM', 'Entry window', m > 930 ? 'No entry' : 'Opens 10:00 AM']);
    st.push(carry.length ? ['done', '3:45 PM', 'Overnight check', 'Holding ' + carry.length] : eod || (plan && !final.length) ? ['skip', '3:45 PM', 'Overnight check', 'Not needed: nothing open'] : ['next', '3:45 PM', 'Overnight check', 'Pending']);
    st.push(exits.length ? ['done', '3:51 PM', 'Flat by close', exits.length + ' exit' + (exits.length > 1 ? 's' : '')] : eod || (plan && !final.length) ? ['skip', '3:51 PM', 'Flat by close', 'Not needed: nothing open'] : ['next', '3:51 PM', 'Flat by close', 'Pending']);
    st.push(eod ? ['done', time(eod.ts), 'Day closed out', eod.text] : ['next', '4:12 PM', 'Day closed out', 'Pending']);
    $('sess-title').textContent = (today ? 'Today\'s session · ' : 'Last session · ') + dayLabel(S.session);
    $('steps').innerHTML = st.map(function (s) {
      var cls = s[0] === 'done' ? 'done' : s[0] === 'skip' ? 'skip' : 'next-s', mk = s[0] === 'done' ? '✓' : s[0] === 'skip' ? '–' : '';
      return '<li class="step ' + cls + '"><span class="mark">' + mk + '</span><span class="t num">' + esc(s[1]) + '</span><b>' + esc(s[2]) + '</b><p>' + esc(s[3]) + '</p></li>';
    }).join('');
  }

  function renderRegime() {
    var sc = S.scan; if (!sc || !sc.spy) { $('regime').innerHTML = '<p class="sub">No scan for this session yet.</p>'; return; }
    var sp = sc.spy, pct = (sp.close / sp.sma200 - 1) * 100, side = /side/i.test(sp.state || '');
    var allowed = side ? 'None (sideways)' : sp.above200 ? 'All grades' : 'A+ only';
    var top = sc.rows[0];
    var call = sc.final.length ? 'Selected today: <b>' + esc(sc.final.join(', ')) + '</b>.' : top ? 'No stock qualified. Closest: <b>' + esc(top.ticker) + '</b> with ' + esc(top.count) + ' of 9 A+ checks.' : 'No stock passed the daily filter.';
    $('regime').innerHTML = '<dl class="kv"><dt>SPY close (' + esc(dayLabel(sp.date)) + ')</dt><dd class="num">' + esc(sp.close) + '</dd><dt>200-day average</dt><dd class="num">' + esc(sp.sma200) + '</dd>' +
      '<dt>Trend</dt><dd>' + badge(/down/i.test(sp.state) ? 'b-red' : /up/i.test(sp.state) ? 'b-green' : 'b-grey', (sp.state || '?').replace(/^Trend /, '')) + '</dd><dt>Setups allowed</dt><dd>' + allowed + '</dd></dl>' +
      '<div class="callout">SPY is ' + Math.abs(pct).toFixed(1) + '% ' + (pct < 0 ? 'below' : 'above') + ' its 200-day average. ' + call + ' <a class="link" href="#scan">View scan</a></div>';
  }

  function hrow(dot, title, text, right) { return '<div class="hrow"><i class="dot ' + dot + '"></i><div><b>' + esc(title) + '</b><p>' + esc(text) + '</p></div><span class="when">' + esc(right || '') + '</span></div>'; }
  function renderHealth() {
    var src = S.sources || {}, runs = S.runs || [], last = runs[0], h = '';
    var disp = runs.filter(function (r) { return r.event === 'workflow_dispatch'; })[0];
    h += hrow('ok', 'Scheduler', 'Cloudflare Worker starts runs at 8:38 AM, 10:25 AM and 2:15 PM on weekdays.' + (disp ? ' Last start ' + when(disp.created_at) + '.' : ''), 'Next ' + nextText().replace(/ ET$/, ''));
    if (!src.runs || !src.runs.ok) h += hrow('bad', 'Last run', (src.runs && src.runs.error) || 'Run history unavailable', '');
    else if (!last) h += hrow('idle', 'Last run', 'No runs yet.', '');
    else if (last.status !== 'completed') h += hrow('ok', 'Last run', 'Running now.', when(last.created_at));
    else if (last.conclusion === 'success') h += hrow('ok', 'Last run', 'Completed in ' + dur(last.started_at || last.created_at, last.updated_at) + '.', when(last.created_at));
    else if (last.conclusion === 'cancelled') h += hrow('idle', 'Last run', 'Cancelled: replaced by a newer start (normal).', when(last.created_at));
    else h += hrow('bad', 'Last run', 'Ended with: ' + last.conclusion + '. Open it under Runs.', when(last.created_at));
    h += src.broker && src.broker.ok ? hrow('ok', 'Broker (Alpaca paper)', 'Connected. Equity ' + money(S.account.equity) + (S.account.trading_blocked ? '. Trading is blocked on the account.' : '.'), '') : hrow('bad', 'Broker (Alpaca paper)', (src.broker && src.broker.error) || 'Unavailable', '');
    var le = (S.events || [])[0];
    h += src.state && src.state.ok ? hrow('ok', 'Bot state', le ? 'Last event: ' + le.label.toLowerCase() + '.' : 'No events for this session yet.', le ? when(le.ts) : '') : hrow('bad', 'Bot state', (src.state && src.state.error) || 'Unavailable', '');
    $('health').innerHTML = h;
  }

  function renderScan() {
    var sc = S.scan;
    $('n-scan').textContent = sc ? sc.rows.length : '';
    if (!sc) { $('scan-sub').textContent = 'No scan for ' + dayLabel(S.session) + ' yet. It runs at 9:15 AM ET.'; $('scanrows').innerHTML = ''; return; }
    $('scan-sub').textContent = dayLabel(S.session) + ' · ' + sc.rows.length + ' passed the daily filter · ' + sc.final.length + ' selected';
    $('scanrows').innerHTML = sc.rows.map(function (r, i) {
      var met = 0, cells = '';
      for (var k = 1; k <= 9; k++) { var v = r.boxes ? r.boxes[k] : null; if (v) met++; cells += v ? '<i></i>' : v === false ? '<i class="n"></i>' : '<i class="q"></i>'; }
      var dec = sc.final.indexOf(r.ticker) >= 0 ? badge('b-green', 'Selected') : i === 0 && !sc.final.length ? badge('b-amber', 'Closest') : badge('b-grey', 'Not selected');
      var g = r.gap * 100;
      return '<tr><td class="tk" data-l="Ticker">' + esc(r.ticker) + '</td><td data-l="Sector">' + esc(r.group) + '</td><td class="r num" data-l="Gap">' + (g > 0 ? '+' : '') + g.toFixed(1) + '%</td><td class="r num" data-l="Premarket vol vs normal">' + (r.rvol == null ? '–' : (+r.rvol).toFixed(2) + '×') + '</td><td data-l="A+ checks"><span><span class="boxes">' + cells + '</span><span class="num">' + met + ' of 9</span></span></td><td data-l="Decision" title="' + esc(r.blocked || '') + '">' + dec + '</td></tr>';
    }).join('');
  }

  function renderRuns() {
    var runs = S.runs || [];
    $('n-runs').textContent = runs.length || '';
    $('runrows').innerHTML = runs.map(function (r) {
      var by = r.event === 'workflow_dispatch' ? 'Scheduler or manual' : r.event === 'schedule' ? 'Backup schedule' : r.event;
      var res = r.status !== 'completed' ? badge('b-blue', r.status === 'queued' || r.status === 'waiting' ? 'Waiting' : 'Running') : r.conclusion === 'success' ? badge('b-green', 'Succeeded') : r.conclusion === 'cancelled' ? badge('b-grey', 'Cancelled') : badge('b-red', r.conclusion || 'Failed');
      return '<tr><td class="num" data-l="Started">' + esc(dayLabel(etDay(r.created_at)) + ', ' + time(r.created_at)) + '</td><td data-l="Started by">' + esc(by) + '</td><td class="r num" data-l="Duration">' + (r.status === 'completed' ? dur(r.started_at || r.created_at, r.updated_at) : '–') + '</td><td data-l="Result">' + res + '</td><td data-l="Details"><a class="link" href="' + esc(r.url) + '" target="_blank" rel="noopener">Open log</a></td></tr>';
    }).join('');
  }

  function renderRisk() {
    var L = S.limits, a = S.account, d = S.day || {}, pnl = a ? a.day_pnl : null, used = pnl == null ? null : Math.max(0, -pnl);
    function st(u, lim) { if (u == null) return badge('b-grey', 'No data'); var p = u / lim; return p >= 1 ? badge('b-red', 'Reached') : p >= 0.8 ? badge('b-amber', 'Near limit') : badge('b-green', 'Within limit'); }
    var dd = S.test_pnl != null ? S.test_pnl : null;
    var rows = [
      ['Daily loss limit', money(L.daily_max_loss), money(used), st(used, L.daily_max_loss)],
      ['Trades per day', L.max_trades_per_day, tradesToday().length, st(tradesToday().length, L.max_trades_per_day)],
      ['Open positions', L.max_open_positions, (S.positions || []).length, st((S.positions || []).length, L.max_open_positions)],
      ['Orders per day', L.max_orders_per_day, S.session === S.today ? d.orders || 0 : 0, st(S.session === S.today ? d.orders || 0 : 0, L.max_orders_per_day)],
      ['Risk per trade', money(L.risk_normal) + ' · A+ ' + money(L.risk_aplus), '–', badge('b-green', 'Enforced')],
      ['Position size cap', money(L.notional_cap), '–', badge('b-green', 'Enforced')],
      ['Overnight position cap', money(L.carry_max_notional), '–', badge('b-green', 'Enforced')],
      ['Test drawdown pause', money(L.test_drawdown_pause), dd == null ? 'No data' : money(dd, true), dd == null ? badge('b-grey', 'No data') : st(Math.max(0, -dd), L.test_drawdown_pause)],
      ['Account type', 'Paper only', 'Paper', badge('b-green', 'Enforced')]];
    $('riskrows').innerHTML = rows.map(function (r) { return '<tr><td data-l="Limit">' + esc(r[0]) + '</td><td class="r num" data-l="Setting">' + esc(r[1]) + '</td><td class="r num" data-l="Used today">' + esc(r[2]) + '</td><td data-l="Status">' + r[3] + '</td></tr>'; }).join('');
  }

  function renderLog() {
    var e = S.events || [];
    $('act-sub').textContent = 'Session ' + dayLabel(S.session) + ', newest first. Every decision and order the bot makes.';
    $('logrows').innerHTML = e.length ? e.map(function (x) {
      var cls = x.kind === 'error' || x.kind === 'kill' || x.kind === 'order error' || x.kind === 'stop missing' ? 'b-red' : x.kind === 'entry' || x.kind === 'partial' ? 'b-green' : 'b-grey';
      return '<tr><td class="num" data-l="Time">' + esc(when(x.ts)) + '</td><td data-l="Type">' + badge(cls, x.label) + '</td><td data-l="Event">' + esc(x.text) + '</td></tr>';
    }).join('') : '<tr><td colspan="3">No events yet.</td></tr>';
  }

  function renderControls() {
    var halt = S.flags && S.flags.halt, box = $('ctl');
    if (box.querySelector('.confirm')) return;   // don't redraw while a confirmation is open
    box.innerHTML =
      (halt ? ctlRow('resume', 'New trades are paused', 'Allow new entries again. Takes effect at the bot\'s next check (about a minute).', 'btn primary', 'Resume trading')
            : ctlRow('pause', 'Pause new trades', 'Stops new entries. Open positions keep their stops and targets.', 'btn', 'Pause trading')) +
      ctlRow('run', 'Start a run now', 'Starts the bot outside the schedule. Safe at any time: it only does what is due.', 'btn', 'Start run') +
      '<div class="ctl-row"><div><b>Close all positions</b><p>Not enabled yet. To close a position now, use the Alpaca app; the bot records the exit.</p></div></div>';
  }
  function ctlRow(id, t, d, cls, lab) { return '<div class="ctl-row" data-row="' + id + '"><div><b>' + esc(t) + '</b><p>' + esc(d) + '</p></div><button class="' + cls + '" data-id="' + id + '">' + esc(lab) + '</button></div>'; }

  $('ctl').addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (!b) return;
    var row = b.closest('.ctl-row'), id = row.getAttribute('data-row');
    if (b.dataset.id) {
      row.querySelectorAll('.confirm,.result').forEach(function (n) { n.remove(); });
      var c = document.createElement('div'); c.className = 'confirm';
      var p = document.createElement('p'); p.textContent = 'Confirm: ' + row.querySelector('b').textContent.toLowerCase().replace('new trades are paused', 'resume new trades') + '?';
      var ok = document.createElement('button'); ok.className = 'btn primary'; ok.textContent = 'Confirm'; ok.dataset.go = id;
      var no = document.createElement('button'); no.className = 'btn'; no.textContent = 'Cancel'; no.dataset.cancel = '1';
      c.append(p, ok, no); row.append(c); ok.focus();
    } else if (b.dataset.cancel) {
      b.closest('.confirm').remove();
    } else if (b.dataset.go) {
      b.disabled = true; b.textContent = 'Sending…';
      fetch('/api/' + b.dataset.go, { method: 'POST', headers: { 'X-Console': '1' } })
        .then(function (r) { return r.json().catch(function () { return { ok: false, message: 'HTTP ' + r.status }; }); })
        .then(function (j) {
          var c = row.querySelector('.confirm'); if (c) c.remove();
          var r = document.createElement('div'); r.className = 'result ' + (j.ok ? '' : 'bad'); r.textContent = j.message; row.append(r);
          setTimeout(load, 1500);
        });
    }
  });

  function render() {
    var fl = S.flags || {};
    $('statebadge').innerHTML = fl.flatten ? badge('b-red', 'Closing all') : fl.halt ? badge('b-amber', 'Paused') : badge('b-green', 'Automated');
    $('updated').textContent = 'Updated ' + tfs.format(new Date(S.asof)) + ' ET';
    renderBanner(); renderKpis(); renderSteps(); renderRegime(); renderHealth(); renderScan(); renderRuns(); renderRisk(); renderLog(); renderControls();
  }

  function load() {
    fetch('/api/status', { cache: 'no-store', credentials: 'same-origin' })
      .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      .then(function (j) { S = j; lastOk = Date.now(); render(); })
      .catch(function (e) {
        $('updated').innerHTML = '<span class="bad">Connection problem (' + esc(e.message) + '), retrying. <a href="/">Reload</a></span>';
        if (!S) $('banner').innerHTML = '<span class="ic"></span><div><b>Could not load the console data</b><p>' + esc(e.message) + '. Your sign-in may have expired. <a href="/">Reload to sign in</a></p></div>';
      });
  }

  function show() {
    var h = location.hash.slice(1), v = views.indexOf(h) >= 0 ? h : 'overview';
    views.forEach(function (x) { $('v-' + x).hidden = x !== v; });
    document.querySelectorAll('nav a').forEach(function (a) { if (a.getAttribute('href') === '#' + v) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current'); });
  }
  addEventListener('hashchange', function () { show(); scrollTo(0, 0); });
  show(); load(); setInterval(load, 60000);
  // iOS freezes timers while the home-screen app is in the background: refresh as soon as it is opened again.
  document.addEventListener('visibilitychange', function () { if (!document.hidden) load(); });
})();
</script>
</body>
</html>
`;

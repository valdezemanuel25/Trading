// Static fragments share page.js helpers. No URLs or markup from the ledger are inserted unescaped.
export const SHADOW_CSS = String.raw`
.menu{width:max-content;max-width:calc(100vw - 16px)}
@media(max-width:560px){
  .menu{width:min(440px,calc(100vw - 16px))}
  .menu button{flex:1 1 auto;padding:0 4px;font-size:clamp(13px,3.95vw,16px)}
  .menu .alert::after{right:3px;top:5px}
}
#shadow{max-width:850px;padding-top:26px}
#shadow h1{font-size:clamp(30px,7vw,52px)}
#shadow p,#shadow small{color:var(--soft);font-size:16px}
#shadow p{margin:9px 0 18px}
#shadow-state{white-space:pre-line;text-wrap:pretty}
#shadow .warn{color:var(--warn)}
#shadow h2{font-size:21px;letter-spacing:-.01em}
#shadow table{width:100%;border-collapse:collapse;font-size:clamp(14px,3.7vw,18px);text-align:right}
#shadow td,#shadow th{padding:10px 0;border-bottom:1px solid var(--line)}
#shadow th:first-child{width:29%;text-align:left;font-weight:450;color:var(--soft)}
#shadow td,#shadow thead th:not(:first-child){width:23.66%}
#shadow thead th:not(:first-child){font-size:20px}
#shadow tr.net td{font-weight:650;font-size:clamp(14px,4vw,22px)}
#shadow .scroller{overflow-x:auto}
#shadow td{white-space:nowrap;padding-left:6px}
#shadow .session{display:flex;gap:10px;align-items:center;justify-content:space-between;flex-wrap:wrap;margin:30px 0 12px}
#shadow select{font:inherit;font-size:16px;padding:9px 12px;background:#1d2733;color:var(--ink);border:1px solid #516378;border-radius:9px;min-height:44px;max-width:100%}
#shadow article{padding:15px 0;border-top:1px solid var(--line)}
#shadow article h3{font-size:19px;margin:0 0 5px}
#shadow article p{margin:4px 0;font-size:15px}
#shadow article strong{font-size:18px;white-space:nowrap}
#shadow .legs{display:grid;gap:0 26px}
#shadow .leg{margin-top:12px}
#shadow .leg+.leg{padding-top:12px;border-top:1px dashed var(--line)}
#shadow .now{margin-bottom:34px}
#shadow .now .session{margin-top:8px}
#shadow .now ul{list-style:none;margin:8px 0 0;padding:0;font-size:15px;color:var(--soft)}
#shadow .now li{display:flex;justify-content:space-between;gap:12px;padding:4px 0}
#shadow .now li span:last-child{color:var(--ink);white-space:nowrap}
#shadow details{margin-top:18px;color:var(--soft);font-size:16px}
#shadow summary{cursor:pointer;color:var(--ink);padding:9px 0}
#shadow details p{margin:5px 0 12px}
@media(min-width:760px){#shadow .legs{grid-template-columns:repeat(3,minmax(0,1fr))}#shadow{padding-top:42px}}
@media(max-width:380px){#shadow td,#shadow th{font-size:13px}#shadow tr.net td{font-size:13px}}
`;

export const SHADOW_SCRIPT = String.raw`
  var shadowData = null, shadowBusy = false, shadowDate = '';
  function shadowDay(day) {
    return new Date(day + 'T12:00:00Z').toLocaleDateString('en-US', { month:'short', day:'numeric', year:'numeric', timeZone:'UTC' });
  }
  function shadowTime(day, time) {
    // Use the offset on the trading date, even when reviewing a different DST season.
    var d = new Date(day.date + 'T' + time + ':00Z');
    var nyHour = +new Intl.DateTimeFormat('en-US', { timeZone:'America/New_York', hour:'2-digit', hourCycle:'h23' }).format(d);
    d.setUTCHours(d.getUTCHours() + (d.getUTCHours() - nyHour + 24) % 24);
    return d.toLocaleTimeString('en-US', { hour:'numeric', minute:'2-digit' });
  }
  function shadowPnl(value) {
    return value == null ? '—' : '<span class="' + tone(value) + '">' + signed(value) + '</span>';
  }
  function shadowPrice(x) {
    return x.toLocaleString('en-US', { style:'currency', currency:'USD', minimumFractionDigits:2, maximumFractionDigits:4 });
  }
  function shadowTable(j) {
    function row(label, fn, cls) {
      return '<tr class="' + (cls || '') + '"><th scope="row">' + label + '</th>' +
        j.scores.map(function (s) { return '<td>' + fn(s) + '</td>'; }).join('') + '</tr>';
    }
    return '<div class="scroller"><table aria-label="Closed forward results"><thead><tr><th scope="col">All days</th>' +
      j.scores.map(function (s) { return '<th scope="col">' + esc(s.version) + '</th>'; }).join('') +
      '</tr></thead><tbody>' +
      row('Net P&amp;L', function (s) { return shadowPnl(s.net); }, 'net') +
      row('Trades', function (s) { return s.count; }) +
      row('Win rate', function (s) { return s.count ? (s.winRate * 100).toFixed(1) + '%' : '—'; }) +
      row('Avg R', function (s) { return s.count ? s.meanR.toFixed(3) : '—'; }) +
      row('Profit factor', function (s) { return s.profitFactor == null ? '—' : s.profitFactor.toFixed(2); }) +
      row('Max drawdown', function (s) { return s.count ? usd(s.drawdown) : '—'; }) +
      '</tbody></table></div>';
  }
  function shadowLeg(t) {
    var exit = t.exitTime ? '<p>Exit ' + shadowTime(activeShadow(), t.exitTime) + ' · ' +
      esc(t.reason.replace('Carry (marked 15:50)', 'Closing mark').replace('Time 3:51', 'Time exit')) +
      '</p><p>' + t.r.toFixed(2) + ' R</p>' : '<p>Awaiting the close</p>';
    return '<div class="leg"><div class="head"><b>' + esc(t.ticker) + '</b><strong>' + shadowPnl(t.pnl) +
      '</strong></div><p>Entry ' + shadowTime(activeShadow(), t.entryTime) + '</p><p>' +
      t.qty + ' shares at ' + shadowPrice(t.entry) + '</p><p>Initial stop ' + shadowPrice(t.stop) + '</p>' + exit + '</div>';
  }
  function activeShadow() {
    return shadowData.sessions.find(function (s) { return s.date === shadowDate; }) || shadowData.sessions[0];
  }
  function shadowSession() {
    var day = activeShadow();
    if (!day) return;
    var cut = String(Math.floor(day.cutoff / 60)).padStart(2, '0') + ':' + String(day.cutoff % 60).padStart(2, '0');
    var text = day.closed ? 'Final · Included in results' : 'Provisional through ' + shadowTime(day, cut) + ' · Excluded from results';
    var warnings = [day.revised && 'Revised at close', day.catchup && 'Reconstructed later',
      day.staleNames && (day.staleNames + ' stale symbols')].filter(Boolean);
    $('shadow-day').innerHTML = '<p>' + text + ' · Local times</p>' +
      (warnings.length ? '<p class="warn">' + esc(warnings.join(' · ')) + '</p>' : '') +
      '<div class="legs">' + shadowData.scores.map(function (s) {
        var rows = day.trades.filter(function (t) { return t.version === s.version; });
        return '<article><h3>' + esc(s.version) + '</h3>' +
          (rows.length ? rows.map(shadowLeg).join('') : '<p>' + (day.closed ? 'No entry' : 'No entry yet') + '</p>') +
          '</article>';
      }).join('') + '</div>';
  }
  // Today as it develops: signals come from full-market bars about 20 minutes late, open prices from live IEX trades.
  function shadowNow(v) {
    function at(m) { return shadowTime(v, m); }
    function hm(m) { return String(Math.floor(m / 60)).padStart(2, '0') + ':' + String(m % 60).padStart(2, '0'); }
    var late = (Date.now() - Date.parse(v.updated)) / 60000 > 15 && v.cutoff < 960 && v.watchlist.length > 0;
    var html = '<section class="now"><div class="session"><h2>Today, live test</h2></div><p>Signals through ' + at(hm(v.cutoff)) +
      (v.cutoff < 960 ? ' · about 20 minutes behind' : '') + ' · Not in the results</p>' +
      (late ? '<p class="warn">No update since ' + new Date(v.updated).toLocaleTimeString('en-US', { hour:'numeric', minute:'2-digit' }) + '</p>' :
        v.problem ? '<p class="warn">The last look failed. Showing the one before.</p>' : '');
    if (!v.watchlist.length) return html + '<p>No stocks passed the morning screen.</p></section>';
    html += '<p>Watching ' + v.watchlist.map(function (w) {
      return esc(w.ticker) + ' (high ' + shadowPrice(w.high) + (w.rvol == null ? '' : ', volume ' + w.rvol.toFixed(1) + 'x') + ')';
    }).join(' and ') + '</p><div class="legs">' + v.portfolios.map(function (p) {
      return '<article><h3>' + esc(p.version) + '</h3>' + (p.trades.map(function (t) {
        var net = t.realized + t.open - t.cost;
        return '<div class="leg"><div class="head"><b>' + esc(t.ticker) + '</b><strong>' + shadowPnl(net) + '</strong></div>' +
          (t.qtyOpen > 0 ? '<p>' + Math.round(t.qtyOpen) + ' of ' + t.qty + ' shares open · ' + (t.now ? shadowPrice(t.now) + ' live IEX' : shadowPrice(t.last) + ' delayed') +
            '</p><p>Stop ' + shadowPrice(t.stopNow == null ? t.stop : t.stopNow) + '</p><p>Closed ' + signed(t.realized) + ' · Open ' + signed(t.open) + ' · Costs ' + usd(t.cost) + '</p>' : '<p>Closed</p>') +
          '<ul>' + t.events.map(function (e) {
            return '<li><span>' + at(e.time) + ' ' + esc(e.what.replace('Carry (marked 15:50)', 'Closing mark').replace('Time 3:51', 'Time exit')) + '</span><span>' + shadowPrice(e.price) + '</span></li>';
          }).join('') + '</ul></div>';
      }).join('') || '<p>No entry yet</p>') + '</article>';
    }).join('') + '</div>';
    if (v.decisions.length) html += '<details id="shadow-why"' + ($('shadow-why') && $('shadow-why').open ? ' open' : '') + '><summary>Why each breakout was taken or passed</summary>' +
      v.decisions.slice().reverse().map(function (d) {
        return '<p><b>' + at(d.time) + ' ' + esc(d.ticker) + '</b><br>' + d.why.map(function (w, i) { return v.portfolios[i].version + ': ' + esc(w); }).join('<br>') + '</p>';
      }).join('') + '</details>';
    return html + '</section>';
  }
  function drawShadow() {
    var j = shadowData, latest = j.sessions[0], selected = activeShadow();
    var open = $('shadow-rules') && $('shadow-rules').open;
    var html = (j.live ? shadowNow(j.live) : '') + shadowTable(j);
    if (latest) {
      html += '<div class="session"><h2>Session</h2><select id="shadow-picker" aria-label="Shadow session">' +
        j.sessions.map(function (d, i) { return '<option value="' + d.date + '"' + (d === selected ? ' selected' : '') + '>' +
          (i === 0 ? 'Latest · ' : '') + shadowDay(d.date) + '</option>'; }).join('') +
        '</select></div><div id="shadow-day"></div>';
    } else html += '<p>Waiting for the first full session from ' + shadowDay(j.first) + '. Setup trades are excluded.</p>';
    html += '<details id="shadow-rules"' + (open ? ' open' : '') + '><summary>How the strategies differ</summary>' +
      '<p>B takes the original breakout. B14 also requires SPY above its open. B18 requires SPY above both its open and volume-weighted average price.</p>' +
      '<p>Confirmation uses the previous completed five-minute SPY bar. Each strategy has its own simulated portfolio. Results overlap and include a 0.15% round-trip cost estimate.</p>' +
      '<p>R measures return relative to initial risk. Exit times refer to five-minute bars. Remaining positions are marked before the session ends.</p></details>';
    $('shadow-body').innerHTML = html;
    shadowSession();
  }
  $('shadow').addEventListener('change', function (e) {
    if (e.target.id !== 'shadow-picker') return;
    shadowDate = e.target.selectedIndex === 0 ? '' : e.target.value;
    shadowSession();
  });
  function loadShadow() {
    if (shadowBusy) return;
    shadowBusy = true;
    get('/api/shadow').then(function (j) {
      var changed = JSON.stringify(j) !== JSON.stringify(shadowData);
      shadowData = j;
      if (changed || j.live) drawShadow();
      var latest = j.sessions[0];
      var stamp = latest ? '\nLast observation ' + new Date(latest.observed).toLocaleString('en-US',
        { month:'short', day:'numeric', hour:'numeric', minute:'2-digit' }) : '';
      var stale = j.unscored.length > 0;
      $('shadow-state').className = stale ? 'warn' : '';
      set('shadow-state', 'Simulation only · No orders' + (j.completed ? ' · ' + j.completed + ' full session' +
        (j.completed === 1 ? '' : 's') : '') + stamp + (stale ? '\nNot scored yet: ' + j.unscored.map(shadowDay).join(' and ') : '') +
        (j.liveFailed ? '\nThe live test could not be read' : ''));
    }).catch(function (err) {
      $('shadow-state').className = 'warn';
      set('shadow-state', shadowData ? 'Update failed. Showing the last loaded simulation.' :
        err.message === 'HTTP 503' ? 'Shadow research is not connected yet.' : 'Could not load the simulations. Retrying in a minute.');
    }).finally(function () { shadowBusy = false; });
  }
`;

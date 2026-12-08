(function(){
  var cfg = JSON.parse(document.getElementById('ad-config').textContent), P = cfg.params;
  var field = document.getElementById('field'), scoreEl = document.getElementById('score'), hookEl = document.getElementById('hook'), cta = document.getElementById('cta');
  document.getElementById('title').textContent = cfg.texts.title; hookEl.textContent = cfg.texts.hook; cta.textContent = cfg.texts.cta;
  var seed = cfg.seed >>> 0;
  function rnd(){ seed = (seed + 0x6D2B79F5) >>> 0; var t = seed; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }
  var OPS = P.mul ? ['+', 'x', '-', '/'] : ['+', '-'], SIGN = { '+': '+', 'x': '×', '-': '−', '/': '÷' };

  // ---- gates and game arithmetic
  function val(op){ if(op === '+'){ return 2 + Math.floor(rnd() * 19); } if(op === '-'){ return 2 + Math.floor(rnd() * 13); } if(op === 'x'){ return 2 + Math.floor(rnd() * 2); } return 2; }
  function apply(c, g){ if(g.op === '+'){ return c + g.v; } if(g.op === '-'){ return Math.max(0, c - g.v); } if(g.op === 'x'){ return c * g.v; } return Math.floor(c / g.v); }
  function good(g){ return g.op === '+' || g.op === 'x'; }
  function makeRows(){ var rows = []; for(var r = 0; r < P.rows; r++){ var row = []; while(row.length < 2){ var op = OPS[Math.floor(rnd() * OPS.length)], g = { op: op, v: val(op) }; if(!row.some(function(o){ return o.op === g.op && o.v === g.v; })){ row.push(g); } } rows.push(row); } return rows; }
  function bestFrom(rows, i, c){ if(i >= rows.length){ return c; } return Math.max(bestFrom(rows, i + 1, apply(c, rows[i][0])), bestFrom(rows, i + 1, apply(c, rows[i][1]))); }
  function finals(rows){ var out = [[P.start, []]]; rows.forEach(function(row){ var nx = []; out.forEach(function(o){ row.forEach(function(g, k){ nx.push([apply(o[0], g), o[1].concat(k)]); }); }); out = nx; }); return out; }
  // ---- production: difficulty via simulation. Best path beats boss (boss < opt); random path win rate is max 50% and two different gates per row give different results.
  function gen(){
    var best = null;
    for(var a = 0; a < 400; a++){
      var rows = makeRows(), fin = finals(rows), opt = Math.max.apply(null, fin.map(function(f){ return f[0]; }));
      if(opt < 6){ continue; }
      var boss = Math.max(2, Math.min(opt - 1, Math.round(opt * P.boss))), wins = fin.filter(function(f){ return f[0] > boss; }).length, rate = wins / fin.length;
      var matters = rows.every(function(row, i){ return apply(P.start, row[0]) !== apply(P.start, row[1]) || i > 0; });
      var plan = { rows: rows, boss: boss, opt: opt, rate: rate, paths: fin.length };
      if(!best || rate < best.rate){ best = plan; }
      if(rate <= 0.5 && matters){ return plan; }
    }
    return best;
  }
  var PLAN = gen(), ROWS = PLAN.rows, BOSS = PLAN.boss, crowd = P.start, ri = 0, busy = false, over = false, won = false, picked = [];

  // ---- view
  var wrap = document.createElement('div'); wrap.className = 'gr-wrap'; field.appendChild(wrap); var lane = document.createElement('div'); lane.className = 'gr-lane'; wrap.appendChild(lane);
  var bossEl = document.createElement('div'); bossEl.className = 'gr-boss'; var bossIcon = (P.boss_emoji && P.boss_emoji[0]) || '🐻';
  bossEl.innerHTML = '<div class="gr-bi">' + ((window.Assets && Assets.has('obstacle')) ? Assets.img(Assets.pick('obstacle', 0)) : Icons.html(bossIcon, 90)) + '</div><div class="gr-bn">' + BOSS + '</div>'; wrap.appendChild(bossEl);
  var rowEl = document.createElement('div'); rowEl.className = 'gr-row'; wrap.appendChild(rowEl);
  var crowdEl = document.createElement('div'); crowdEl.className = 'gr-crowd'; crowdEl.innerHTML = '<div class="gr-figs"></div><div class="gr-n"></div>'; wrap.appendChild(crowdEl);
  function showCrowd(){ var f = crowdEl.querySelector('.gr-figs'), n = Math.min(crowd, 18), h = ''; for(var i = 0; i < n; i++){ h += '<i>' + ((window.Assets && Assets.has('tile')) ? Assets.img(Assets.pick('tile', 0)) : Icons.html(P.emoji[0], i)) + '</i>'; } f.innerHTML = h; crowdEl.querySelector('.gr-n').textContent = String(crowd); }
  var gates = [];
  function showRow(){
    rowEl.innerHTML = ''; gates = [];
    ROWS[ri].forEach(function(g, k){ var el = document.createElement('div'); el.className = 'gr-g ' + (good(g) ? 'good' : 'bad'); el.textContent = SIGN[g.op] + g.v; el.addEventListener('click', function(){ tap(k); }); rowEl.appendChild(el); gates.push(el); });
  }
  function betterSide(){ var r = ROWS[ri], a = bestFrom(ROWS, ri + 1, apply(crowd, r[0])), b = bestFrom(ROWS, ri + 1, apply(crowd, r[1])); return a >= b ? 0 : 1; }

  function tap(k){
    if(busy || over || !gates[k]){ return; }
    busy = true; var g = ROWS[ri][k], before = crowd, el = gates[k]; crowd = apply(crowd, g); picked.push(k); ri++; el.classList.add('pick');
    var q = Art.at(el); Sound.play(crowd >= before ? 'coin' : 'error'); Art.burst(q.x, q.y, { colors: crowd >= before ? ['#ffffff', '#ffd23f', '#2ecc71'] : ['#ffffff', '#ff6b6b'], count: 10, size: 5, ring: q.w * 0.5 });
    scoreEl.textContent = ri + ' / ' + P.rows; showCrowd();
    if(crowd <= 0){ over = true; setTimeout(function(){ Art.lose('Wiped out!'); }, 500); return; }
    if(ri >= ROWS.length){ setTimeout(fight, 600); return; }
    setTimeout(function(){ showRow(); busy = false; }, 480);
  }
  function fight(){
    rowEl.innerHTML = ''; var q = Art.at(bossEl); Sound.play('whoosh'); Art.shake(bossEl);
    setTimeout(function(){
      if(crowd > BOSS){ won = true; over = true; Art.burst(q.x, q.y, { colors: ['#ffffff', '#ffd23f', '#2ecc71'], count: 18, size: 6, ring: q.w }); hookEl.textContent = cfg.texts.win; cta.classList.add('pulse'); busy = false; }
      else { over = true; Art.lose('Too weak!'); }
    }, 700);
  }

  showRow(); showCrowd(); scoreEl.textContent = '0 / ' + P.rows;
  if(window.Juice){ Juice.hint(function(){ if(over || busy || !gates.length){ return null; } return { from: gates[betterSide()] }; }); }
  function pathBest(){ var c = P.start, out = []; for(var i = 0; i < ROWS.length; i++){ var a = bestFrom(ROWS, i + 1, apply(c, ROWS[i][0])), b = bestFrom(ROWS, i + 1, apply(c, ROWS[i][1])), k = a >= b ? 0 : 1; out.push(k); c = apply(c, ROWS[i][k]); } return out; }
  window.__ad = { rows: P.rows, plan: function(){ return { rows: ROWS.map(function(r){ return r.map(function(g){ return g.op + g.v; }); }), boss: BOSS, opt: PLAN.opt, rate: PLAN.rate, paths: PLAN.paths }; },
    tap: function(k){ tap(k); }, crowd: function(){ return crowd; }, best: pathBest, solved: function(){ return won; }, over: function(){ return over; }, boss: function(){ return BOSS; }, row: function(){ return ri; },
    rect: function(k){ var q = Art.at(gates[k]); return { x: q.x, y: q.y }; } };
})();

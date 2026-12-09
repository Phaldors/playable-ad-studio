(function(){
  var cfg = JSON.parse(document.getElementById('ad-config').textContent), P = cfg.params;
  var field = document.getElementById('field'), scoreEl = document.getElementById('score'), hookEl = document.getElementById('hook'), cta = document.getElementById('cta');
  document.getElementById('title').textContent = cfg.texts.title; hookEl.textContent = cfg.texts.hook; cta.textContent = cfg.texts.cta;
  var seed = cfg.seed >>> 0;
  function rnd(){ seed = (seed + 0x6D2B79F5) >>> 0; var t = seed; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }
  var N = P.size, COLS = ['#ff5d8f', '#3a86ff', '#ffbe0b', '#2ecc71', '#9b5de5', '#ff8a3d', '#06d6a0'];
  var USEP = !!window.Assets && Assets.count('tile') >= COLS.length;   // if package gave 7 blocks, blocks are the package visual
  var SHAPES = [[[0, 0]], [[0, 0], [1, 0]], [[0, 0], [0, 1]], [[0, 0], [1, 0], [2, 0]], [[0, 0], [0, 1], [0, 2]], [[0, 0], [1, 0], [0, 1], [1, 1]], [[0, 0], [1, 0], [0, 1]], [[0, 0], [1, 0], [1, 1]],
    [[0, 0], [1, 0], [2, 0], [0, 1]], [[0, 0], [1, 0], [2, 0], [2, 1]], [[0, 0], [1, 0], [2, 0], [3, 0]], [[0, 0], [0, 1], [0, 2], [0, 3]], [[0, 0], [1, 0], [2, 0], [1, 1]], [[0, 0], [1, 0], [0, 1], [1, 1], [0, 2], [1, 2]]];
  var grid = [], r, c; for(r = 0; r < N; r++){ grid.push([]); for(c = 0; c < N; c++){ grid[r].push(0); } }
  function dims(s){ var w = 0, h = 0; s.forEach(function(p){ if(p[0] + 1 > w){ w = p[0] + 1; } if(p[1] + 1 > h){ h = p[1] + 1; } }); return [w, h]; }
  function fitsG(g, sh, x, y){ for(var i = 0; i < sh.length; i++){ var cx = x + sh[i][0], cy = y + sh[i][1]; if(cx < 0 || cy < 0 || cx >= N || cy >= N || g[cy][cx]){ return false; } } return true; }
  function fits(sh, x, y){ return fitsG(grid, sh, x, y); }
  function anyFitG(g, sh){ for(var y = 0; y < N; y++){ for(var x = 0; x < N; x++){ if(fitsG(g, sh, x, y)){ return [x, y]; } } } return null; }
  function anyFit(sh){ return anyFitG(grid, sh); }
  function fullLines(g){ var rows = [], cols = [], i, j; for(i = 0; i < N; i++){ var rf = true, cf = true; for(j = 0; j < N; j++){ if(!g[i][j]){ rf = false; } if(!g[j][i]){ cf = false; } } if(rf){ rows.push(i); } if(cf){ cols.push(i); } } return { rows: rows, cols: cols }; }
  // ---- start: random fill (no full lines) + one row can be completed as a single piece (guaranteed reward on first move)
  var gapRow = Math.floor(rnd() * N), gapLen = 2 + Math.floor(rnd() * 2), gapAt = Math.floor(rnd() * (N - gapLen + 1)), first = [];
  for(r = 0; r < N; r++){ for(c = 0; c < N; c++){ if(r === gapRow){ grid[r][c] = (c >= gapAt && c < gapAt + gapLen) ? 0 : 1 + Math.floor(rnd() * COLS.length); } else if(rnd() < P.prefill){ grid[r][c] = 1 + Math.floor(rnd() * COLS.length); } } }
  for(r = 0; r < N; r++){ if(r !== gapRow){ var cnt = grid[r].filter(Boolean).length; if(cnt === N){ grid[r][Math.floor(rnd() * N)] = 0; } } }
  for(c = 0; c < N; c++){ var cc = 0; for(r = 0; r < N; r++){ if(grid[r][c]){ cc++; } } if(cc === N){ grid[(gapRow + 2) % N][c] = 0; } }
  for(var k = 0; k < gapLen; k++){ first.push([k, 0]); }
  function trayRoll(){ var t = []; for(var a = 0; a < 30; a++){ t = []; for(var i = 0; i < 3; i++){ t.push({ sh: SHAPES[Math.floor(rnd() * SHAPES.length)], col: 1 + Math.floor(rnd() * COLS.length), used: false }); } if(t.some(function(p){ return anyFit(p.sh); })){ break; } } return t; }
  var tray = trayRoll(); tray[0] = { sh: first, col: tray[0].col, used: false };
  var introRow = -1, introAt = 0, introFill = [];
  if(P.intro){ introRow = (gapRow + 1 + Math.floor(rnd() * (N - 1))) % N; introAt = (gapAt + 2 + Math.floor(rnd() * 2)) % (N - 1);
    for(c = 0; c < N; c++){ grid[introRow][c] = 0; introFill.push(c === introAt || c === introAt + 1 ? 0 : 1 + Math.floor(rnd() * COLS.length)); }
    for(c = 0; c < N; c++){ var below = 0; for(r = 0; r < N; r++){ if(r !== introRow && grid[r][c]){ below++; } } if(below === N - 1){ grid[(introRow + 2) % N === gapRow ? (introRow + 3) % N : (introRow + 2) % N][c] = 0; } } }
  // ---- difficulty: piece (placement) budget = number of pieces the smart bot reaches the target + slack. Random players mostly cannot reach it.
  function cloneG(g){ return g.map(function(row){ return row.slice(); }); }
  function simGame(policy){
    var save = seed, g = cloneG(grid), tr = tray.map(function(p){ return { sh: p.sh, used: false }; }), cl = 0, placed = 0, out = Infinity;
    function roll(){ var t = []; for(var a = 0; a < 30; a++){ t = []; for(var i = 0; i < 3; i++){ t.push({ sh: SHAPES[Math.floor(rnd() * SHAPES.length)], used: false }); } if(t.some(function(p){ return anyFitG(g, p.sh); })){ break; } } return t; }
    while(placed < 80){
      var cands = [];
      tr.forEach(function(p, pi){ if(p.used){ return; } for(var y = 0; y < N; y++){ for(var x = 0; x < N; x++){ if(fitsG(g, p.sh, x, y)){
        var h = cloneG(g); p.sh.forEach(function(q){ h[y + q[1]][x + q[0]] = 1; }); var fl = fullLines(h), n = fl.rows.length + fl.cols.length, adj = 0;
        p.sh.forEach(function(q){ [[1, 0], [-1, 0], [0, 1], [0, -1]].forEach(function(d){ var ax = x + q[0] + d[0], ay = y + q[1] + d[1]; if(ax < 0 || ay < 0 || ax >= N || ay >= N || g[ay][ax]){ adj++; } }); });
        cands.push({ pi: pi, x: x, y: y, n: n, score: n * 100 + adj - p.sh.length * 0.01, h: h, fl: fl }); } } } });
      if(!cands.length){ break; }
      var c = policy === 'smart' ? cands.reduce(function(a, b){ return b.score > a.score ? b : a; }) : cands[Math.floor(rnd() * cands.length)];
      g = c.h; c.fl.rows.forEach(function(r){ for(var k = 0; k < N; k++){ g[r][k] = 0; } }); c.fl.cols.forEach(function(k){ for(var r = 0; r < N; r++){ g[r][k] = 0; } });
      tr[c.pi].used = true; placed++; cl += c.n; if(cl >= P.goal_lines){ out = placed; break; } if(tr.every(function(p){ return p.used; })){ tr = roll(); if(!tr.some(function(p){ return anyFitG(g, p.sh); })){ break; } }
    }
    seed = save; return out;
  }
  var smart = simGame('smart');
  for(var fix = 0; fix < 4 && !isFinite(smart); fix++){ for(r = 0; r < N; r++){ for(c = 0; c < N; c++){ if(r !== gapRow && grid[r][c] && rnd() < 0.4){ grid[r][c] = 0; } } } smart = simGame('smart'); }    // if even the smart bot cannot reach, padding is reduced
  var need = isFinite(smart) ? smart : 12, slack = P.slack, rw = 0;
  function randWin(limit){ var w = 0; for(var t = 0; t < 40; t++){ if(simGame('random') <= limit){ w++; } } return w / 40; }
  rw = randWin(need + slack); while(rw > 0.3 && slack > 1){ slack--; rw = randWin(need + slack); }       // if random player wins most of the time, cut the budget
  var piecesLeft = need + slack;
  var cleared = 0, won = false, over = false, busy = false;

  var fw = field.clientWidth, fh = field.clientHeight, side = fw > fh * 1.1, gap = 3, topPad = side ? 4 : 40;
  var trayH = side ? Math.max(120, fh - 8) : Math.min(fh * 0.24, 124), trayW = side ? Math.min(fw * 0.3, 186) : Math.min(fw - 16, 360);
  if(side && document.getElementById('mascot')){ trayW = Math.min(trayW, 118); }   // landscape: the field already leaves room for the mascot, so the tray is narrower
  var cell = Math.floor(side ? Math.min((fh - 10 - gap * (N + 1)) / N, (fw - trayW - 40 - gap * (N + 1)) / N) : Math.min((fw - 18 - gap * (N + 1)) / N, (fh - trayH - topPad - 22 - gap * (N + 1)) / N)), bw = N * cell + (N + 1) * gap;
  var bLeft = side ? Math.max(6, (fw - bw - trayW - 24) / 2) : (fw - bw) / 2, bTop = side ? Math.max(4, (fh - bw) / 2) : topPad, trayLeft = side ? bLeft + bw + 22 : (fw - trayW) / 2;
  var bd = document.createElement('div'); bd.className = 'bb-board'; bd.style.cssText = 'left:' + (bLeft - 3) + 'px;top:' + (bTop - 3) + 'px;width:' + bw + 'px;height:' + bw + 'px'; field.appendChild(bd);
  var CELL = window.Assets && Assets.byTag('item', 'cell')[0], FRAME = window.Assets && Assets.byTag('item', 'frame')[0];   // package cell and frame visual
  if(CELL){ bd.classList.add('pkb'); bd.style.setProperty('--cell', 'url(' + CELL.src + ')'); }
  if(FRAME){ bd.classList.add('pkf'); bd.style.setProperty('--frame', 'url(' + FRAME.src + ')'); }
  var cells = []; for(r = 0; r < N; r++){ cells.push([]); for(c = 0; c < N; c++){ var d = document.createElement('div'); d.className = 'bb-c' + ((r + c) % 2 ? ' alt' : ''); d.style.cssText = 'width:' + cell + 'px;height:' + cell + 'px;left:' + (gap + c * (cell + gap)) + 'px;top:' + (gap + r * (cell + gap)) + 'px'; bd.appendChild(d); cells[r].push(d); } }
  var infoEl = null, hudMv = null, hudProg = null, hudFill = null, hudTxt = null;
  if(side){
    infoEl = document.createElement('div'); infoEl.className = 'bb-info'; infoEl.style.cssText = 'left:' + bLeft + 'px;top:' + Math.max(0, bTop - 2) + 'px'; field.appendChild(infoEl);
  } else {
    var hudBar = document.createElement('div'); hudBar.className = 'bb-hud';
    hudBar.style.cssText = 'left:' + bLeft + 'px;top:2px;width:' + bw + 'px';
    hudBar.innerHTML = '<div class="bb-mv"></div><div class="bb-prog"><i></i><b></b></div>';
    field.appendChild(hudBar);
    hudMv = hudBar.querySelector('.bb-mv'); hudProg = hudBar.querySelector('.bb-prog'); hudFill = hudProg.querySelector('i'); hudTxt = hudProg.querySelector('b');
  }
  function spawnBeam(dir, idx){
    var el = document.createElement('div'); el.className = 'bb-beam ' + dir;
    if(dir === 'h'){ el.style.cssText = 'left:' + bLeft + 'px;top:' + (bTop + gap + idx * (cell + gap) + cell * 0.25) + 'px;width:' + bw + 'px;height:' + (cell * 0.5) + 'px'; }
    else { el.style.cssText = 'left:' + (bLeft + gap + idx * (cell + gap) + cell * 0.25) + 'px;top:' + bTop + 'px;width:' + (cell * 0.5) + 'px;height:' + bw + 'px'; }
    field.appendChild(el); setTimeout(function(){ if(el.parentNode){ el.parentNode.removeChild(el); } }, 340);
  }
  function flyToHud(sx, sy){
    if(!hudProg){ return; }
    var fr = field.getBoundingClientRect(), tr = hudProg.getBoundingClientRect();
    var p = document.createElement('div'); p.className = 'bb-fly';
    p.style.left = (sx - fr.left) + 'px'; p.style.top = (sy - fr.top) + 'px'; field.appendChild(p); void p.offsetWidth;
    p.style.left = (tr.left - fr.left + tr.width * 0.5) + 'px'; p.style.top = (tr.top - fr.top + tr.height * 0.5) + 'px';
    p.style.transform = 'scale(.45)'; p.style.opacity = '.35';
    setTimeout(function(){ if(p.parentNode){ p.parentNode.removeChild(p); } hudProg.classList.remove('bb-bump'); void hudProg.offsetWidth; hudProg.classList.add('bb-bump'); }, 430);
  }
  var trayEl = document.createElement('div'); trayEl.className = 'bb-tray'; trayEl.style.cssText = side ? ('left:' + trayLeft + 'px;top:4px;width:' + trayW + 'px;height:' + trayH + 'px') : ('left:' + trayLeft + 'px;top:' + (bTop + bw + 14) + 'px;width:' + trayW + 'px;height:' + trayH + 'px'); field.appendChild(trayEl);
  var TRAYIMG = window.Assets && Assets.byTag('item', 'tray')[0]; if(TRAYIMG){ trayEl.classList.add('pkt'); trayEl.style.setProperty('--tray', 'url(' + TRAYIMG.src + ')'); }   // package tray visual
  var mini = side ? Math.max(12, Math.floor(Math.min((trayH / 3 - 10) / 4, (trayW - 14) / 4))) : Math.max(14, Math.floor(Math.min((trayH - 12) / 4.2, (trayW / 3 - 14) / 4)));
  function paint(){ for(var r2 = 0; r2 < N; r2++){ for(var c2 = 0; c2 < N; c2++){ var v = grid[r2][c2], el = cells[r2][c2]; el.className = 'bb-c' + ((r2 + c2) % 2 ? ' alt' : '') + (v ? ' on' : '') + (USEP && v ? ' pk' : ''); if(USEP){ if(v){ if(el.dataset.v !== String(v)){ el.dataset.v = v; el.innerHTML = Assets.img(Assets.pick('tile', v - 1)); } } else if(el.dataset.v){ el.dataset.v = ''; el.innerHTML = ''; } } else if(v){ Art.jelly(el, COLS[(v - 1) % COLS.length]); } if(!v){ el.style.removeProperty('--c'); el.style.background = ''; el.style.boxShadow = ''; } } }
    scoreEl.classList.add('bb-score'); scoreEl.textContent = cleared + ' / ' + P.goal_lines + ' lines';
    if(infoEl){ infoEl.textContent = '▣ ' + piecesLeft; }
    if(hudMv){ hudMv.textContent = '▣ ' + piecesLeft; var low = piecesLeft <= 2 && !won; hudMv.classList.toggle('low', low); if(low && !over && window.Mascot && Mascot.mood){ Mascot.mood('sad'); } }
    if(hudFill && hudTxt){ hudFill.style.width = Math.min(100, Math.round(cleared / Math.max(1, P.goal_lines) * 100)) + '%'; hudTxt.textContent = cleared + ' / ' + P.goal_lines + ' lines'; } }
  function pieceHtml(p, sz){ var dm = dims(p.sh), h = '<div class="bb-pc" style="width:' + (dm[0] * sz) + 'px;height:' + (dm[1] * sz) + 'px">'; p.sh.forEach(function(q){ if(USEP){ h += '<i class="pk" style="left:' + (q[0] * sz) + 'px;top:' + (q[1] * sz) + 'px;width:' + (sz - 2) + 'px;height:' + (sz - 2) + 'px">' + Assets.img(Assets.pick('tile', p.col - 1)) + '</i>'; return; } h += '<i style="left:' + (q[0] * sz) + 'px;top:' + (q[1] * sz) + 'px;width:' + (sz - 2) + 'px;height:' + (sz - 2) + 'px;background:linear-gradient(180deg,' + Art.shade(COLS[(p.col - 1) % COLS.length], 0.18) + ',' + COLS[(p.col - 1) % COLS.length] + ' 60%,' + Art.shade(COLS[(p.col - 1) % COLS.length], -0.16) + ')"></i>'; }); return h + '</div>'; }
  var slots = [];
  function drawTray(){ trayEl.innerHTML = ''; slots = []; tray.forEach(function(p, i){
    var s = document.createElement('div'); s.className = 'bb-slot' + (p.used ? ' used' : ''); s.style.cssText = side ? ('left:4px;width:' + (trayW - 8) + 'px;top:' + (i * trayH / 3 + 2) + 'px;height:' + (trayH / 3 - 4) + 'px') : ('left:' + (i * trayW / 3 + 4) + 'px;width:' + (trayW / 3 - 8) + 'px;height:' + (trayH - 4) + 'px;top:2px'); if(!p.used){ var dm = dims(p.sh), sw = side ? (trayW - 12) : (trayW / 3 - 12), sh2 = side ? (trayH / 3 - 8) : (trayH - 12), sz = Math.max(mini, Math.floor(Math.min((sw - 8) / dm[0], (sh2 - 8) / dm[1], cell))); s.innerHTML = pieceHtml(p, sz); (function(ix){ s.addEventListener('pointerdown', function(e){ startDrag(ix, e); }); })(i); } trayEl.appendChild(s); slots.push(s); }); }
  var drag = null;
  function startDrag(i, e){
    endIntro(); if(busy || over || won || tray[i].used){ return; } e.preventDefault(); Sound.play('tap');
    var p = tray[i], el = document.createElement('div'); el.className = 'bb-drag'; el.innerHTML = pieceHtml(p, cell); document.body.appendChild(el);
    drag = { i: i, el: el, dm: dims(p.sh) }; slots[i].classList.add('lift'); move(e);
    window.addEventListener('pointermove', move); window.addEventListener('pointerup', drop, { once: true }); window.addEventListener('pointercancel', drop, { once: true });
  }
  function target(e){ var br = bd.getBoundingClientRect(), p = tray[drag.i], px = e.clientX - (drag.dm[0] * cell) / 2, py = e.clientY - drag.dm[1] * cell - (side ? 14 : 28);
    return { x: Math.round((px - br.left - gap) / (cell + gap)), y: Math.round((py - br.top - gap) / (cell + gap)), px: px, py: py, p: p }; }
  function ghost(t){ for(var r2 = 0; r2 < N; r2++){ for(var c2 = 0; c2 < N; c2++){ cells[r2][c2].classList.remove('pre', 'will'); } } if(fits(t.p.sh, t.x, t.y)){
    var h = cloneG(grid); t.p.sh.forEach(function(q){ cells[t.y + q[1]][t.x + q[0]].classList.add('pre'); h[t.y + q[1]][t.x + q[0]] = 1; });
    var fl = fullLines(h); for(var i = 0; i < N; i++){ fl.rows.forEach(function(rr){ cells[rr][i].classList.add('will'); }); fl.cols.forEach(function(cc2){ cells[i][cc2].classList.add('will'); }); } } }
  function move(e){ if(!drag){ return; } var t = target(e); drag.el.style.left = t.px + 'px'; drag.el.style.top = t.py + 'px'; ghost(t); }
  function drop(e){
    window.removeEventListener('pointermove', move); if(!drag){ return; } var t = target(e), d = drag; drag = null; document.body.removeChild(d.el); ghost({ p: { sh: [] }, x: 0, y: 0 });
    if(fits(t.p.sh, t.x, t.y)){ place(d.i, t.x, t.y); } else { slots[d.i].classList.remove('lift'); Sound.play('error'); Art.shake(slots[d.i]); }
  }
  function place(i, x, y){
    busy = true; piecesLeft--; var p = tray[i]; p.used = true; p.sh.forEach(function(q){ grid[y + q[1]][x + q[0]] = p.col; }); Sound.play('snap'); paint(); drawTray();
    p.sh.forEach(function(q){ Art.pop(cells[y + q[1]][x + q[0]]); });
    var fl = fullLines(grid), n = fl.rows.length + fl.cols.length;
    if(n){ fl.rows.forEach(function(rr){ spawnBeam('h', rr); for(var cc2 = 0; cc2 < N; cc2++){ grid[rr][cc2] = 0; } }); fl.cols.forEach(function(cc2){ spawnBeam('v', cc2); for(var rr = 0; rr < N; rr++){ grid[rr][cc2] = 0; } });
      var q0 = Art.at(cells[Math.min(N - 1, y)][Math.min(N - 1, x)]); Art.burst(q0.x, q0.y, { colors: ['#ffffff', '#ffd23f', '#ff5d8f'], count: 24, size: 6, ring: cell * 2, flavor: true }); flyToHud(q0.x, q0.y); Sound.play(n > 1 ? 'combo' : 'match'); Art.text(q0.x, q0.y - 12, n > 1 ? 'MEGA BLAST!' : 'Clear!', '#ffe066', n > 1 ? 28 : 24);
      cleared += n; if(n > 1){ Art.shake(bd); if(window.Juice){ Juice.say('MEGA!', 34); Juice.impact(n + 2); } } setTimeout(paint, 120); }
    setTimeout(function(){
      busy = false;
      if(cleared >= P.goal_lines && !won){ won = true; over = true; hookEl.textContent = cfg.texts.win; cta.classList.add('pulse'); return; }
      if(tray.every(function(t){ return t.used; })){ tray = trayRoll(); drawTray(); }
      var nearMsg = (P.goal_lines - cleared) === 1 ? '1 line left — So close!' : null;
      if(!tray.some(function(t){ return !t.used && anyFit(t.sh); })){ over = true; Art.lose(nearMsg || 'No room left!'); }
      else if(piecesLeft <= 0){ over = true; Art.lose(nearMsg || 'Out of pieces!'); }
      paint();
    }, n ? 380 : 120);
  }
  // ---- opening move: a two-block piece drops into the prepared row and clears it. It is a demonstration: no score, no piece used.
  var introEl = null, introDone = !P.intro, introTimers = [];
  function endIntro(){ if(introDone){ return; } introDone = true; introTimers.forEach(clearTimeout); if(introEl && introEl.parentNode){ introEl.parentNode.removeChild(introEl); } for(var i = 0; i < N; i++){ grid[introRow][i] = 0; } paint(); }
  function playIntro(){
    if(introDone){ return; }
    var piece = { sh: [[0, 0], [1, 0]], col: 3 }, to = cells[introRow][introAt].getBoundingClientRect(), from = trayEl.getBoundingClientRect();
    introEl = document.createElement('div'); introEl.className = 'bb-drag bb-demo'; introEl.innerHTML = pieceHtml(piece, cell); introEl.style.left = (from.left + from.width / 2 - cell) + 'px'; introEl.style.top = (from.top + 8) + 'px'; document.body.appendChild(introEl);
    void introEl.offsetWidth; introEl.style.left = to.left + 'px'; introEl.style.top = to.top + 'px';
    introTimers.push(setTimeout(function(){ introEl.parentNode.removeChild(introEl); grid[introRow][introAt] = grid[introRow][introAt + 1] = piece.col; paint(); Sound.play('snap'); spawnBeam('h', introRow);
      var q = Art.at(cells[introRow][Math.floor(N / 2)]); Art.burst(q.x, q.y, { colors: ['#ffffff', '#ffd23f', '#ff5d8f'], count: 24, size: 6, ring: cell * 2, flavor: true }); Sound.play('match'); Art.text(q.x, q.y - 12, 'Clear!', '#ffe066', 24); }, 520));
    introTimers.push(setTimeout(endIntro, 700));
  }
  if(P.intro){ for(c = 0; c < N; c++){ grid[introRow][c] = introFill[c]; } }
  paint(); drawTray();
  if(P.intro){ introTimers.push(setTimeout(playIntro, 700)); }
  if(window.Juice){ Juice.hint(function(){ if(over || busy || won || !introDone){ return null; } for(var i = 0; i < 3; i++){ if(!tray[i].used){ var at = anyFit(tray[i].sh); if(at){ if(i === 0 && cleared === 0){ at = [gapAt, gapRow]; } return { kind: 'drag', from: slots[i], to: cells[at[1]][at[0]] }; } } } return null; }); }
  window.__ad = { stats: function(){ return { smart: smart, slack: slack, randomWin: rw, piecesLeft: piecesLeft }; }, size: N, cell: cell, pitch: cell + gap, setBoard: function(g, shapes){ grid = g.map(function(row){ return row.slice(); }); if(shapes){ tray = shapes.map(function(sh){ return { sh: sh, col: 1, used: false }; }); drawTray(); } paint(); }, grid: function(){ return grid.map(function(row){ return row.slice(); }); }, tray: function(){ return tray.map(function(p){ return { sh: p.sh, used: p.used }; }); }, place: function(i, x, y){ endIntro(); if(tray[i] && !tray[i].used && fits(tray[i].sh, x, y)){ place(i, x, y); return true; } return false; },
    firstMove: function(){ return [gapAt, gapRow]; }, cleared: function(){ return cleared; }, solved: function(){ return won; }, over: function(){ return over; }, slotRect: function(i){ var q = Art.at(slots[i]); return { x: q.x, y: q.y }; }, cellRect: function(x, y){ var q = Art.at(cells[y][x]); return { x: q.x, y: q.y }; } };
})();

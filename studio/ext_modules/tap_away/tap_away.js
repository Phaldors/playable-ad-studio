(function(){
  var cfg = JSON.parse(document.getElementById('ad-config').textContent), P = cfg.params;
  var field = document.getElementById('field'), scoreEl = document.getElementById('score'), hookEl = document.getElementById('hook'), cta = document.getElementById('cta');
  document.getElementById('title').textContent = cfg.texts.title; hookEl.textContent = cfg.texts.hook; cta.textContent = cfg.texts.cta;
  var seed = cfg.seed >>> 0;
  function rnd(){ seed = (seed + 0x6D2B79F5) >>> 0; var t = seed; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }
  var C = P.cols, R = P.rows, DIRS = [[0, -1], [0, 1], [-1, 0], [1, 0]];      // yön: 0 yukarı, 1 aşağı, 2 sol, 3 sağ  ([dx, dy])
  var COLS = [['#ff5d8f', '#c01a50'], ['#3a86ff', '#1b4fc4'], ['#ffbe0b', '#d18700'], ['#2ecc71', '#1a8f4a']];

  // ---- seviye: gerçek park yeri sıkışıklığı. Arabalar 2-3 hücre uzunlukta; yalnızca baktıkları yönde ilerler ve önleri boşsa çıkar.
  function makeOcc(){ var o = []; for(var r = 0; r < R; r++){ o.push([]); for(var c = 0; c < C; c++){ o[r].push(-1); } } return o; }
  function freeCar(occ, car){ var d = DIRS[car.d], x = car.front[1] + d[0], y = car.front[0] + d[1]; while(x >= 0 && x < C && y >= 0 && y < R){ if(occ[y][x] >= 0){ return false; } x += d[0]; y += d[1]; } return true; }
  function removeCar(occ, car){ car.cells.forEach(function(p){ occ[p[0]][p[1]] = -1; }); }
  function solvable(cars0){ var cars = cars0.slice(), occ = makeOcc(); cars.forEach(function(cr){ cr.cells.forEach(function(p){ occ[p[0]][p[1]] = cr.id; }); }); var left = cars.length, prog = true;
    while(left && prog){ prog = false; cars.forEach(function(cr){ if(!cr.gone && freeCar(occ, cr)){ removeCar(occ, cr); cr.gone = true; left--; prog = true; } }); } cars.forEach(function(cr){ cr.gone = false; }); return left === 0; }
  function rounds(cars){ var occ = makeOcc(), n = 0, left = cars.length, gone = {}; cars.forEach(function(cr){ cr.cells.forEach(function(p){ occ[p[0]][p[1]] = cr.id; }); });
    while(left){ var rm = cars.filter(function(cr){ return !gone[cr.id] && freeCar(occ, cr); }); if(!rm.length){ return 99; } rm.forEach(function(cr){ removeCar(occ, cr); gone[cr.id] = 1; left--; }); n++; } return n; }
  function randomWin(cars, lives, runs){
    var won = 0; for(var t = 0; t < runs; t++){ var occ = makeOcc(), list = cars.slice(); list.forEach(function(cr){ cr.cells.forEach(function(p){ occ[p[0]][p[1]] = cr.id; }); }); var L = lives;
      while(list.length && L > 0){ var k = Math.floor(rnd() * list.length), cr = list[k]; if(freeCar(occ, cr)){ removeCar(occ, cr); list.splice(k, 1); } else { L--; } } if(!list.length){ won++; } }
    return won / runs;
  }
  function build(){
    var occ = makeOcc(), cars = [], target = Math.round(P.fill * R * C), used = 0;
    for(var a = 0; a < 500 && used < target; a++){
      var len = rnd() < 0.7 ? 2 : 3, d = Math.floor(rnd() * 4), horiz = d >= 2, r = Math.floor(rnd() * (horiz ? R : R - len + 1)), c = Math.floor(rnd() * (horiz ? C - len + 1 : C)), cells = [], ok = true;
      for(var i = 0; i < len; i++){ var rr = horiz ? r : r + i, cc = horiz ? c + i : c; if(occ[rr][cc] >= 0){ ok = false; break; } cells.push([rr, cc]); }
      if(!ok){ continue; }
      var id = cars.length, front = d === 0 ? cells[0] : d === 1 ? cells[len - 1] : d === 2 ? cells[0] : cells[len - 1];
      cells.forEach(function(p){ occ[p[0]][p[1]] = id; }); cars.push({ id: id, cells: cells, d: d, len: len, k: Math.floor(rnd() * Math.min(P.emojis.length, COLS.length)), front: front }); used += len;
    }
    return cars;
  }
  function gen(){
    var best = null, bestScore = 9;
    for(var a = 0; a < 300; a++){
      var cars = build(); if(cars.length < 5 || !solvable(cars)){ continue; }
      var occ = makeOcc(); cars.forEach(function(cr){ cr.cells.forEach(function(p){ occ[p[0]][p[1]] = cr.id; }); }); var free = cars.filter(function(cr){ return freeCar(occ, cr); }).length;
      if(free < 2){ continue; }
      var rd = rounds(cars), rw = randomWin(cars, P.lives, 60), score = rw + (free > 4 ? 0.15 : 0) + (rd < 3 ? 0.3 : 0) - Math.min(rd, 8) * 0.01;
      if(score < bestScore){ best = cars; bestScore = score; best.__rounds = rd; best.__rw = rw; } if(rw <= 0.08 && rd >= 3 && free <= 5){ cars.__rounds = rd; cars.__rw = rw; return cars; }
    }
    return best;
  }
  var CARS = gen(), OCC = makeOcc(), total = CARS.length, removed = 0, lives = P.lives, busy = false, over = false, won = false;
  CARS.forEach(function(cr){ cr.cells.forEach(function(p){ OCC[p[0]][p[1]] = cr.id; }); });

  var fw = field.clientWidth, fh = field.clientHeight, gap = 4, cell = Math.floor(Math.min((fw - gap * (C + 1)) / C, (fh - gap * (R + 1) - 26) / R)), bw = C * cell + (C + 1) * gap, bh = R * cell + (R + 1) * gap;
  var board = document.createElement('div'); board.className = 'ta-board'; board.style.cssText = 'left:' + ((fw - bw) / 2) + 'px;top:26px;width:' + bw + 'px;height:' + bh + 'px'; field.appendChild(board);
  var lv = document.createElement('div'); lv.className = 'ta-lives'; lv.style.cssText = 'left:' + ((fw - bw) / 2) + 'px;width:' + bw + 'px'; field.appendChild(lv);
  function hearts(){ var h = ''; for(var i = 0; i < P.lives; i++){ h += '<svg viewBox="0 0 24 24" class="ta-h' + (i < lives ? '' : ' off') + '"><path d="M12 21s-7-4.6-9.3-9.1C1.1 8.5 3 5 6.3 5c2 0 3.2 1 3.9 2.2h3.6C14.5 6 15.7 5 17.7 5 21 5 22.9 8.5 21.3 11.9 19 16.4 12 21 12 21z" fill="#ff4b6e" stroke="#7a1030" stroke-width="1.6" stroke-linejoin="round"/></svg>'; } lv.innerHTML = h; }
  // üstten görünüşlü araba (ön = yukarı), yöne göre döndürülür. Gövde, ön/arka cam, tavan, farlar, stoplar, tekerlekler, kaput oku.
  function carSvg(cr){
    var L = cr.len * 100, W = 100, col = COLS[cr.k % COLS.length], id = 'cg' + cr.id, glass = 'url(#' + id + 'g)';
    var bus = cr.len === 3, o = '<defs><linearGradient id="' + id + '" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="' + col[0] + '"/><stop offset="1" stop-color="' + col[1] + '"/></linearGradient><linearGradient id="' + id + 'g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9fd8ff"/><stop offset="1" stop-color="#2a6aa8"/></linearGradient></defs>';
    [[0.14, 0], [0.14, 1], [0.8, 0], [0.8, 1]].forEach(function(w){ o += '<rect x="' + (w[1] ? 88 : 2) + '" y="' + (w[0] * L) + '" width="10" height="' + (bus ? 22 : 24) + '" rx="4" fill="#1b1b2a"/>'; });
    o += '<rect class="o" x="9" y="5" width="82" height="' + (L - 10) + '" rx="22" fill="url(#' + id + ')"/>';
    o += '<rect x="21" y="' + (L * 0.2) + '" width="58" height="' + (L * 0.13) + '" rx="8" fill="' + glass + '"/>';                                   // ön cam
    o += '<rect x="21" y="' + (L - L * 0.3) + '" width="58" height="' + (L * 0.1) + '" rx="8" fill="' + glass + '"/>';                                // arka cam
    o += '<rect x="21" y="' + (L * 0.36) + '" width="58" height="' + (L * (bus ? 0.4 : 0.26)) + '" rx="10" fill="rgba(255,255,255,.26)"/>';           // tavan
    if(bus){ o += '<g fill="' + glass + '" opacity=".85"><rect x="12" y="' + (L * 0.4) + '" width="9" height="' + (L * 0.08) + '" rx="3"/><rect x="79" y="' + (L * 0.4) + '" width="9" height="' + (L * 0.08) + '" rx="3"/><rect x="12" y="' + (L * 0.55) + '" width="9" height="' + (L * 0.08) + '" rx="3"/><rect x="79" y="' + (L * 0.55) + '" width="9" height="' + (L * 0.08) + '" rx="3"/></g>'; }
    o += '<circle cx="24" cy="15" r="7" fill="#fff6a8" stroke="#8a6a00" stroke-width="2"/><circle cx="76" cy="15" r="7" fill="#fff6a8" stroke="#8a6a00" stroke-width="2"/>';        // farlar (ön)
    o += '<rect x="16" y="' + (L - 15) + '" width="16" height="7" rx="3" fill="#ff3b4a"/><rect x="68" y="' + (L - 15) + '" width="16" height="7" rx="3" fill="#ff3b4a"/>';           // stoplar (arka)
    var ay0 = L * (bus ? 0.17 : 0.2), ay1 = L * (bus ? 0.45 : 0.5), ay2 = L * (bus ? 0.83 : 0.8);       // büyük yön oku: tavanın üstünde, tüm gövdeyi boydan boya gösterir
    o += '<path d="M50 ' + ay0 + ' L84 ' + ay1 + ' H62 V' + ay2 + ' H38 V' + ay1 + ' H16z" fill="#fff" stroke="rgba(14,14,40,.9)" stroke-width="7" stroke-linejoin="round"/>';
    o += '<ellipse cx="34" cy="' + (L * 0.12) + '" rx="10" ry="4" fill="#fff" opacity=".4"/>';
    var vb, tf = '';
    if(cr.d === 0){ vb = '0 0 ' + W + ' ' + L; } else if(cr.d === 1){ vb = '0 0 ' + W + ' ' + L; tf = 'matrix(-1 0 0 -1 ' + W + ' ' + L + ')'; }
    else if(cr.d === 3){ vb = '0 0 ' + L + ' ' + W; tf = 'matrix(0 1 -1 0 ' + L + ' 0)'; } else { vb = '0 0 ' + L + ' ' + W; tf = 'matrix(0 -1 1 0 0 ' + W + ')'; }
    return '<svg class="ta-car" viewBox="' + vb + '" preserveAspectRatio="none">' + (tf ? '<g transform="' + tf + '">' : '<g>') + o.replace(/<defs>.*?<\/defs>/, '') + '</g>' + '<defs>' + o.match(/<defs>(.*?)<\/defs>/)[1] + '</defs></svg>';
  }
  var els = {};
  function pos(r, c){ return { x: gap + c * (cell + gap), y: gap + r * (cell + gap) }; }
  CARS.forEach(function(cr){
    var r0 = Math.min.apply(null, cr.cells.map(function(p){ return p[0]; })), c0 = Math.min.apply(null, cr.cells.map(function(p){ return p[1]; })), horiz = cr.d >= 2, p0 = pos(r0, c0);
    var w = horiz ? cr.len * cell + (cr.len - 1) * gap : cell, h = horiz ? cell : cr.len * cell + (cr.len - 1) * gap;
    var el = document.createElement('div'); el.className = 'ta-b'; el.style.cssText = 'width:' + w + 'px;height:' + h + 'px;left:' + p0.x + 'px;top:' + p0.y + 'px'; el.innerHTML = carSvg(cr);
    el.addEventListener('click', function(){ tapCar(cr.id); }); board.appendChild(el); els[cr.id] = el;
  });
  function tapCar(id){
    var cr = CARS[id]; if(!cr || cr.gone || busy || over){ return; }
    var el = els[id];
    if(!freeCar(OCC, cr)){ Sound.play('error'); Art.shake(el); lives--; hearts(); if(lives <= 0){ over = true; Art.lose('Out of lives!'); } return; }
    cr.gone = true; removeCar(OCC, cr); removed++; var d = DIRS[cr.d], q = Art.at(el); Sound.play('whoosh'); el.style.zIndex = 4;
    el.style.transition = 'transform .5s cubic-bezier(.5,0,.9,.5),opacity .5s'; el.style.transform = 'translate(' + (d[0] * (bw + cell * 3)) + 'px,' + (d[1] * (bh + cell * 3)) + 'px)'; el.style.opacity = 0; el.style.pointerEvents = 'none';
    Art.burst(q.x, q.y, { colors: [COLS[cr.k % COLS.length][0], '#ffffff'], count: 8, size: 4, ring: q.w * 0.4 }); Art.text(q.x, q.y - 6, '+1', '#ffffff', 22);
    scoreEl.textContent = removed + ' / ' + total; setTimeout(function(){ if(el.parentNode){ el.parentNode.removeChild(el); } }, 560);
    if(removed >= total && !won){ won = true; over = true; hookEl.textContent = cfg.texts.win; cta.classList.add('pulse'); }
  }
  function carAt(r, c){ return OCC[r][c] >= 0 ? CARS[OCC[r][c]] : null; }
  hearts(); scoreEl.textContent = '0 / ' + total;
  if(window.Juice){ Juice.hint(function(){ if(over){ return null; } for(var i = 0; i < CARS.length; i++){ if(!CARS[i].gone && freeCar(OCC, CARS[i])){ return { from: els[i] }; } } return null; }); }
  window.__ad = { cols: C, rows: R, stats: function(){ return { rounds: CARS.__rounds, randomWin: CARS.__rw, cars: total }; },
    grid: function(){ var g = []; for(var r = 0; r < R; r++){ g.push([]); for(var c = 0; c < C; c++){ var cr = carAt(r, c); g[r].push(cr ? cr.d : -1); } } return g; },
    tap: function(r, c){ var cr = carAt(r, c); if(cr){ tapCar(cr.id); } }, free: function(r, c){ var cr = carAt(r, c); return !!cr && freeCar(OCC, cr); }, solved: function(){ return removed >= total; }, lives: function(){ return lives; },
    rect: function(r, c){ var cr = carAt(r, c), q = Art.at(els[cr.id]); return { x: q.x, y: q.y }; } };
})();

(function(){
  var cfg = JSON.parse(document.getElementById('ad-config').textContent), P = cfg.params;
  var field = document.getElementById('field'), scoreEl = document.getElementById('score'), hookEl = document.getElementById('hook'), cta = document.getElementById('cta');
  document.getElementById('title').textContent = cfg.texts.title; hookEl.textContent = cfg.texts.hook; cta.textContent = cfg.texts.cta;
  var seed = cfg.seed >>> 0;
  function rnd(){ seed = (seed + 0x6D2B79F5) >>> 0; var t = seed; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }
  var C = P.cols, R = P.rows, T = P.target, CELLS = C * R, LCOL = ['#7dd3fc', '#ff8fab', '#ffd23f', '#7ee08a', '#c79bff', '#ff9a4d'];

  // ---- board: fixed number of items; level 1-2 weighted; a new level-1 is born after each merge
  function newBoard(){ var cells = []; for(var i = 0; i < CELLS; i++){ cells.push(i); } for(i = CELLS - 1; i > 0; i--){ var j = Math.floor(rnd() * (i + 1)), t = cells[i]; cells[i] = cells[j]; cells[j] = t; }
    var b = []; for(i = 0; i < CELLS; i++){ b.push(0); } for(i = 0; i < P.items; i++){ b[cells[i]] = rnd() < 0.62 ? 1 : (rnd() < 0.75 ? 2 : 3); } return b; }
  function pairOf(b){ var best = null; for(var i = 0; i < CELLS; i++){ if(!b[i] || b[i] >= T){ continue; } for(var j = i + 1; j < CELLS; j++){ if(b[j] === b[i] && (!best || b[i] > best[2])){ best = [i, j, b[i]]; } } } return best; }
  function empties(b){ var e = []; for(var i = 0; i < CELLS; i++){ if(!b[i]){ e.push(i); } } return e; }
  // BEST solution: board modeled only as level numbers (c[1..T-1]) (merging: c[l]-=2, c[l+1]++, new level-1 is born); how many merges minimum required to target with BFS?
  function counts(b){ var c = []; for(var l = 0; l <= T; l++){ c.push(0); } b.forEach(function(v){ if(v > 0 && v < T){ c[v]++; } }); return c; }
  function optPath(b){
    var c0 = counts(b), key = function(c){ return c.join(','); }, seen = {}, q = [{ c: c0, d: 0, first: -1 }]; seen[key(c0)] = 1;
    for(var h = 0; h < q.length; h++){ var st = q[h];
      for(var l = 1; l < T; l++){ if(st.c[l] < 2){ continue; } var first = st.first < 0 ? l : st.first;
        if(l + 1 >= T){ return { moves: st.d + 1, first: first }; }
        var nc = st.c.slice(); nc[l] -= 2; nc[l + 1]++; nc[1]++; var k = key(nc); if(!seen[k]){ seen[k] = 1; q.push({ c: nc, d: st.d + 1, first: first }); } } }
    return { moves: Infinity, first: -1 };
  }
  function optPair(b){ var o = optPath(b); if(o.first < 0){ return null; } var idx = []; for(var i = 0; i < CELLS; i++){ if(b[i] === o.first){ idx.push(i); } } return idx.length >= 2 ? [idx[0], idx[1], o.first] : null; }
  // bot (merges highest level pairs) reaches target in how many moves? move limit = bot + slack. Since item count >= target+1, a pair always exists.
  function botMoves(b0){ var save = seed, b = b0.slice(), m = 0; while(m < 400){ var mx = 0; for(var i = 0; i < CELLS; i++){ if(b[i] > mx){ mx = b[i]; } } if(mx >= T){ break; } var p = pairOf(b); if(!p){ m = 9999; break; } b[p[0]] = 0; b[p[1]] = p[2] + 1; var e = empties(b); if(e.length){ b[e[Math.floor(rnd() * e.length)]] = 1; } m++; } seed = save; return m; }
  // can random player (randomly combining a valid pair) reach the target within move limit? If too easy, tighten the limit.
  function randomWin(b0, limit, runs){
    var won = 0; for(var t = 0; t < runs; t++){ var b = b0.slice(), m = limit, top0 = 0;
      while(m > 0){ var prs = []; for(var i = 0; i < CELLS; i++){ if(!b[i] || b[i] >= T){ continue; } for(var j = i + 1; j < CELLS; j++){ if(b[j] === b[i]){ prs.push([i, j]); } } }
        if(!prs.length){ break; } var p = prs[Math.floor(rnd() * prs.length)], lv = b[p[0]] + 1; b[p[0]] = 0; b[p[1]] = lv; if(lv > top0){ top0 = lv; } m--; if(lv >= T){ break; }
        var e = empties(b); if(e.length){ b[e[Math.floor(rnd() * e.length)]] = 1; } }
      if(top0 >= T){ won++; } }
    return won / runs;
  }
  var board = newBoard(), need = optPath(board).moves;
  for(var tries = 0; (need > 40 || need < 6) && tries < 60; tries++){ board = newBoard(); need = optPath(board).moves; }     // very short (easy) or impossible boards are discarded
  var slack = P.slack, rw = randomWin(board, need + slack, 60);
  while(rw > 0.2 && slack > 0){ slack--; rw = randomWin(board, need + slack, 60); }                 // if random player wins more than 20%, reduce extra moves
  // move limit = BEST solution + slack: 'merge highest pair' may not be enough, a plan is required
  var movesLeft = need + slack, merges = 0, sel = -1, busy = false, over = false, top = 0;
  board.forEach(function(v){ if(v > top){ top = v; } });

  var fw = field.clientWidth, fh = field.clientHeight, gap = 7, cell = Math.floor(Math.min((fw - gap * (C + 1)) / C, (fh - gap * (R + 1) - 58) / R)), bw = C * cell + (C + 1) * gap, bh = R * cell + (R + 1) * gap;
  var bd = document.createElement('div'); bd.className = 'mu-board'; bd.style.cssText = 'left:' + ((fw - bw) / 2) + 'px;top:58px;width:' + bw + 'px;height:' + bh + 'px'; field.appendChild(bd);
  var CELL = window.Assets && Assets.byTag('item', 'cell')[0], FRAME = window.Assets && Assets.byTag('item', 'frame')[0];   // if package gave pot cell and ivy frame, board is drawn with them
  if(FRAME){ bd.classList.add('pkb'); bd.style.setProperty('--frame', 'url(' + FRAME.src + ')'); }
  var info = document.createElement('div'); info.className = 'mu-info'; info.style.cssText = 'left:' + ((fw - bw) / 2) + 'px;width:' + bw + 'px'; field.appendChild(info);
  var els = [];
  for(var i = 0; i < CELLS; i++){
    var slot = document.createElement('div'); slot.className = 'mu-slot'; slot.style.cssText = 'width:' + cell + 'px;height:' + cell + 'px;left:' + (gap + (i % C) * (cell + gap)) + 'px;top:' + (gap + Math.floor(i / C) * (cell + gap)) + 'px'; bd.appendChild(slot);
    (function(k){ slot.addEventListener('click', function(){ userTap(k); }); })(i); els.push(slot);
  }
  function lvlColor(l){ return LCOL[(l - 1) % LCOL.length]; }
  function icon(l){ return window.Assets && Assets.has('tile') ? Assets.img(Assets.pick('tile', l - 1)) : Icons.html(P.chain[l - 1], l); }
  function chain(){   // the way up, from the first item to the goal: reached steps are lit, the goal always glows
    var h = ''; for(var l = 1; l <= T; l++){ h += '<span class="mu-step' + (l <= top ? ' done' : '') + (l === top ? ' now' : '') + (l === T ? ' end' : '') + '" style="--lvc:' + lvlColor(l) + '">' + icon(l) + '</span>' + (l < T ? '<em></em>' : ''); }
    return h; }
  function spawnShock(x, y, size, col){
    var sh = document.createElement('div'); sh.className = 'mu-shock';
    sh.style.cssText = 'left:' + x + 'px;top:' + y + 'px;width:' + size + 'px;height:' + size + 'px;border-color:' + col + ';box-shadow:0 0 14px ' + col;
    document.body.appendChild(sh);
    setTimeout(function(){ if(sh.parentNode){ sh.parentNode.removeChild(sh); } }, 400);
  }
  function flyToGoal(x, y, lv, col){
    var gr = info.getBoundingClientRect();
    var step = info.querySelectorAll('.mu-step')[lv - 1], sr = step ? step.getBoundingClientRect() : gr, tx = sr.left + sr.width / 2, ty = sr.top + sr.height / 2;
    var fl = document.createElement('div'); fl.className = 'mu-fly'; fl.textContent = lv;
    fl.style.cssText = 'left:' + (x - 11) + 'px;top:' + (y - 11) + 'px;background:' + col;
    document.body.appendChild(fl);
    requestAnimationFrame(function(){
      fl.style.transform = 'translate(' + (tx - x) + 'px,' + (ty - y) + 'px) scale(.55)';
      fl.style.opacity = '0.2';
    });
    setTimeout(function(){ if(fl.parentNode){ fl.parentNode.removeChild(fl); } }, 460);
  }
  function draw(){
    for(var i = 0; i < CELLS; i++){
      var s = els[i], l = board[i]; s.className = 'mu-slot' + (l ? ' has' : '') + (sel === i ? ' sel' : '');
      if(!l){ s.innerHTML = CELL ? '<img class="mu-cell" alt="" draggable="false" src="' + CELL.src + '">' : ''; s.style.background = ''; continue; }
      s.innerHTML = '<span class="mu-ic">' + icon(l) + '</span><span class="mu-lv">' + l + '</span>'; Art.jelly(s, lvlColor(l)); s.style.setProperty('--lvc', lvlColor(l));
    }
    var lowCls = (movesLeft <= 3 && !over) ? ' low' : '';
    info.innerHTML = '<span class="mu-mv' + lowCls + '">' + movesLeft + ' ⟲</span><span class="mu-goal">' + chain() + '</span>';
    scoreEl.textContent = top + ' / ' + T;
    if(movesLeft <= 3 && !over && window.Chars && Chars.mood){ Chars.mood('sad'); }
  }
  function tap(i){
    if(busy || over || !board[i]){ return; }
    if(sel < 0 || sel === i){ sel = (sel === i) ? -1 : i; Sound.play('tap'); draw(); return; }
    if(board[sel] !== board[i] || board[i] >= T){ sel = i; Sound.play('tap'); draw(); return; }
    var a = sel, b = i, lv = board[i] + 1, prevTop = top; sel = -1; busy = true; movesLeft--; merges++;
    var qa = Art.at(els[a]), qb = Art.at(els[b]); board[a] = 0; board[b] = lv; if(lv > top){ top = lv; }
    Sound.play('match');
    spawnShock(qb.x, qb.y, qb.w * 1.15, lvlColor(lv));
    Art.burst(qb.x, qb.y, { colors: [lvlColor(lv), '#ffffff'], count: lv > prevTop ? 20 : 14, size: 5, ring: qb.w * 0.85 });
    Art.text(qb.x, qb.y - 8, I18n.t('Lv {n}', lv), '#ffffff', 22);
    if(lv > prevTop){ flyToGoal(qb.x, qb.y, lv, lvlColor(lv)); if(window.Juice){ Juice.impact(lv); } }
    var e = empties(board); if(lv < T && e.length){ var sp = e[Math.floor(rnd() * e.length)]; board[sp] = 1; setTimeout(function(){ Art.pop(els[sp]); }, 50); }
    draw(); Art.pop(els[b]);
    setTimeout(function(){
      busy = false;
      if(lv >= T){ over = true; finale(b); return; }
      if(movesLeft <= 0){ over = true; Art.lose(top >= T - 1 ? '1 merge away — So close!' : 'Out of moves!'); }
    }, 260);
  }
  // ---- the goal item grows out of its cell into the middle of the screen, then the end card follows
  function finale(i){
    var from = Art.at(els[i]), size = Math.min(window.innerWidth, window.innerHeight) * 0.52, d = document.createElement('div'); d.className = 'mu-final';
    document.body.classList.add('mu-fin'); d.innerHTML = '<i></i><span>' + icon(T) + '</span>'; d.style.cssText = 'width:' + size + 'px;height:' + size + 'px;left:' + (window.innerWidth / 2 - size / 2) + 'px;top:' + (window.innerHeight * 0.44 - size / 2) + 'px;--lvc:' + lvlColor(T);
    d.style.setProperty('--dx', (from.x - window.innerWidth / 2) + 'px'); d.style.setProperty('--dy', (from.y - window.innerHeight * 0.44) + 'px'); document.body.appendChild(d); Sound.play('combo');
    setTimeout(function(){ Art.burst(window.innerWidth / 2, window.innerHeight * 0.44, { colors: [lvlColor(T), '#ffffff', '#ffd23f'], count: 40, size: 7, ring: size * 0.6 }); }, 450);
    setTimeout(function(){ d.classList.add('out'); hookEl.textContent = cfg.texts.win; cta.classList.add('pulse'); }, 1300);
    setTimeout(function(){ if(d.parentNode){ d.parentNode.removeChild(d); } }, 1650);
  }
  // ---- opening merge: the ad merges the first best pair by itself. It uses a move, so the puzzle is no easier; a faster player cancels it
  var opening = null;
  function cancelOpening(){ if(opening){ clearTimeout(opening); opening = null; sel = -1; draw(); } }
  function userTap(i){ cancelOpening(); tap(i); }
  draw();
  if(P.intro){ opening = setTimeout(function(){
    var p = optPair(board) || pairOf(board); if(!p || p[2] + 1 >= T){ opening = null; return; }
    tap(p[0]); opening = setTimeout(function(){ opening = null; tap(p[1]); }, 350);
  }, 700); }
  if(window.Juice){ Juice.hint(function(){ if(over || busy || merges >= 3){ return null; } var p = optPair(board) || pairOf(board); if(!p){ return null; } return sel === p[0] ? { from: els[p[1]] } : { from: els[p[0]], to: null, then: els[p[1]] }; }); }
  window.__ad = { stats: function(){ return { need: need, slack: slack, randomWin: rw }; }, cells: CELLS, cols: C, board: function(){ return board.slice(); }, tap: userTap, movesLeft: function(){ return movesLeft; }, need: need, target: T, solved: function(){ return top >= T; },
    pair: function(){ return optPair(board) || pairOf(board); }, optimal: function(){ return optPath(board).moves; }, rect: function(i){ var q = Art.at(els[i]); return { x: q.x, y: q.y }; } };
})();

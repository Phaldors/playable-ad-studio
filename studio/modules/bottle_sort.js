(function(){
  var cfg = JSON.parse(document.getElementById('ad-config').textContent);
  var P = cfg.params;
  var field = document.getElementById('field'), scoreEl = document.getElementById('score'), hookEl = document.getElementById('hook');
  document.getElementById('title').textContent = cfg.texts.title;
  hookEl.textContent = cfg.texts.hook;
  var cta = document.getElementById('cta'); cta.textContent = cfg.texts.cta;
  var seed = cfg.seed >>> 0;
  function rnd(){ seed = (seed + 0x6D2B79F5) >>> 0; var t = seed; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }

  // Color palettes (config.py: same order as scheme 0-3). Layers are drawn with dark inner lines and distinctive symbols: readable on any background and in color blindness.
  var SCHEMES = [
    ['#e63946', '#2ecc71', '#3a86ff', '#ffbe0b', '#9b5de5'],
    ['#ff5d8f', '#00bbf9', '#fee440', '#00f5d4', '#b388eb'],
    ['#d62828', '#f77f00', '#588157', '#1d7874', '#6d597a'],
    ['#ff006e', '#8338ec', '#3a86ff', '#06d6a0', '#ffbe0b']
  ];
  var GLYPHS = ['●', '▲', '■', '◆', '★'];
  var COLORS = SCHEMES[P.scheme], N = P.colors, CAP = P.capacity, TUBES = N + P.empty;
  var GLASS = window.Assets && Assets.byTag('item', 'bottle')[0], STOP = window.Assets && Assets.byTag('item', 'cap')[0];   // if package gave glass bottle and stopper visual, they are the tube/cap
  if(GLASS){ document.body.classList.add('bs-glass'); }
  var SMOOTH = !!P.liquid;                                      // drawn liquid: one calm colour per layer instead of the package pictures
  if(SMOOTH){ COLORS = ['#e4636f', '#5cbd83', '#5590e0', '#f0bd4f', '#9d7bd3']; document.body.classList.add('bs-smooth'); }
  var USEP = !SMOOTH && !!window.Assets && Assets.count('tile') >= N;   // if package gave a liquid visual for each color, layers are the package visual (shape icon remains for color blindness)

  // the colour a layer is really painted in: pour stream, sparks, dots and caps must all use it, or they disagree with the liquid
  function colorOf(c){ var t = USEP && Assets.pick('tile', c); return (t && t.avg) || COLORS[c]; }

  // ---- rules: pour = carries the same colored block above to the target if space is available
  function top(t){ return t.length ? t[t.length - 1] : -1; }
  function run(t){ var c = top(t), n = 0; for(var i = t.length - 1; i >= 0 && t[i] === c; i--){ n++; } return n; }
  function canPour(ts, i, j){ return i !== j && ts[i].length > 0 && ts[j].length < CAP && (ts[j].length === 0 || top(ts[j]) === top(ts[i])); }
  function amount(ts, i, j){ return Math.min(run(ts[i]), CAP - ts[j].length); }
  function doPour(ts, i, j){ var a = amount(ts, i, j), c = top(ts[i]); for(var k = 0; k < a; k++){ ts[i].pop(); ts[j].push(c); } return a; }
  function complete(t){ return t.length === CAP && run(t) === CAP; }
  function solved(ts){ var n = 0; for(var i = 0; i < ts.length; i++){ if(complete(ts[i])){ n++; } else if(ts[i].length){ return false; } } return n === N; }
  function clone(ts){ return ts.map(function(t){ return t.slice(); }); }
  function key(ts){ return ts.map(function(t){ return t.join(''); }).sort().join('|'); }

  // ---- solver: depth-first, visited set + node budget. Used by the generator and tests.
  function solve(start, budget){
    var seen = {}, nodes = 0, path = [];
    function moves(ts){
      var out = [];
      for(var i = 0; i < ts.length; i++){
        if(!ts[i].length || (complete(ts[i]))){ continue; }
        var uniform = run(ts[i]) === ts[i].length;
        for(var j = 0; j < ts.length; j++){
          if(!canPour(ts, i, j)){ continue; }
          if(uniform && ts[j].length === 0){ continue; }          // moving a single-color tube to an empty tube is meaningless
          out.push([i, j, ts[j].length ? 0 : 1]);
        }
      }
      out.sort(function(a, b){ return a[2] - b[2]; });           // pour into same color first, then into empty tube
      return out;
    }
    function dfs(ts){
      if(solved(ts)){ return true; }
      if(++nodes > budget){ return false; }
      var k = key(ts); if(seen[k]){ return false; } seen[k] = 1;
      var ms = moves(ts);
      for(var m = 0; m < ms.length; m++){
        var nx = clone(ts); doPour(nx, ms[m][0], ms[m][1]); path.push([ms[m][0], ms[m][1]]);
        if(dfs(nx)){ return true; }
        path.pop();
      }
      return false;
    }
    var found = dfs(clone(start));
    solve.exhausted = !found && nodes <= budget;                  // if finished before budget is exhausted: proven unsolvable
    return found ? path.slice() : null;
  }
  function deadlocked(ts){ if(solved(ts)){ return false; } var p = solve(ts, 60000); return p === null && solve.exhausted === true; }

  // ---- production: shuffle from seed, select a solvable (solver solves within budget) and initially unfinished/not easy state
  function generate(){
    var best = null;
    for(var attempt = 0; attempt < 60; attempt++){
      var units = [], i, j;
      for(i = 0; i < N; i++){ for(j = 0; j < CAP; j++){ units.push(i); } }
      for(i = units.length - 1; i > 0; i--){ j = Math.floor(rnd() * (i + 1)); var tmp = units[i]; units[i] = units[j]; units[j] = tmp; }
      var ts = [];
      for(i = 0; i < N; i++){ ts.push(units.slice(i * CAP, (i + 1) * CAP)); }
      for(i = 0; i < P.empty; i++){ ts.push([]); }
      if(ts.some(complete)){ continue; }                            // ready completed tube: too easy
      best = best || ts;
      if(solve(ts, 40000)){ return ts; }
    }
    return best;
  }

  // ---- shortest solution, breadth first. Only used near the end of a puzzle, where the state space is small.
  function shortest(start, maxDepth, budget){
    if(solved(start)){ return []; }
    var seen = {}, level = [{ ts: start, path: [] }], nodes = 0; seen[key(start)] = 1;
    for(var d = 0; d < maxDepth && level.length; d++){
      var next = [];
      for(var n = 0; n < level.length; n++){ var ts = level[n].ts;
        for(var i = 0; i < ts.length; i++){ if(!ts[i].length || complete(ts[i])){ continue; }
          for(var j = 0; j < ts.length; j++){
            if(!canPour(ts, i, j) || (!ts[j].length && run(ts[i]) === ts[i].length)){ continue; }
            var nx = clone(ts); doPour(nx, i, j); var k = key(nx); if(seen[k]){ continue; } seen[k] = 1;
            var path = level[n].path.concat([[i, j]]);
            if(solved(nx)){ return path; }
            if(++nodes > budget){ return null; }
            next.push({ ts: nx, path: path });
          } } }
      level = next;
    }
    return null;
  }
  function best(ts, budget){ return (P.pours && shortest(ts, P.pours + 3, 6000)) || solve(ts, budget); }
  // short ad puzzle: walk the solver's path forward until exactly `pours` pours (plus the free opening one) are left
  function shorten(ts){
    var want = P.pours + (P.intro ? 1 : 0), sol = P.pours ? solve(ts, 40000) : null;
    if(!sol){ return ts; }
    var states = [ts];
    sol.forEach(function(m){ var nx = clone(states[states.length - 1]); doPour(nx, m[0], m[1]); states.push(nx); });
    for(var i = states.length - 2; i >= 0; i--){ var p = shortest(states[i], want, 60000); if(!p){ return states[i + 1]; } if(p.length >= want){ return states[i]; } }
    return ts;
  }

  var tubes = shorten(generate()), sel = -1, moves = 0, won = false, els = [], ls = 0, hist = [], busy = false;
  // ---- layout: 32px visual target HUD on top, 1 or 2 rows of tubes below
  var hudTop = 34, fw = field.clientWidth, fh = field.clientHeight - hudTop, rows = 1, bestLs = 0;
  for(var r = 1; r <= 2; r++){
    var cols = Math.ceil(TUBES / r), l = Math.min(fw / cols * 0.62, fh / r * 0.84 / CAP);
    // a glass picture sets the tube width from its own proportion: fit with that width, or neighbouring bottles overlap
    if(GLASS && GLASS.w && GLASS.h){ l = Math.min((fw / cols * 0.84 * GLASS.h / GLASS.w - 10) / CAP, (fh / r * 0.9 - 10) / CAP); }
    if(l > bestLs * (r === 2 && TUBES > 4 ? 0.92 : 1)){ bestLs = l; rows = r; }       // two roomy rows beat one packed row of nearly the same size
  }
  ls = Math.floor(bestLs);
  var bsHud = document.createElement('div'); bsHud.className = 'bs-hud';
  var bsDots = document.createElement('div'); bsDots.className = 'bs-dots';
  var bsCnt = document.createElement('span'); bsCnt.className = 'bs-cnt';
  bsHud.appendChild(bsDots); bsHud.appendChild(bsCnt); field.appendChild(bsHud);
  var caps = [];
  var cols = Math.ceil(TUBES / rows), th = ls * CAP + 10, tw = (GLASS && GLASS.w && GLASS.h) ? Math.round(th * GLASS.w / GLASS.h) : Math.floor(ls * 1.25);   // if there is a glass visual, the tube is in that proportion (not stretched)
  for(var t = 0; t < TUBES; t++){
    var rr = Math.floor(t / cols), cc = t % cols, inRow = rr === rows - 1 ? TUBES - cols * (rows - 1) : cols;
    var el = document.createElement('div'); el.className = 'btube';
    el.style.width = tw + 'px'; el.style.height = th + 'px'; el.style.borderRadius = '6px 6px ' + Math.round(tw * 0.5) + 'px ' + Math.round(tw * 0.5) + 'px';
    el.style.left = (fw / inRow * cc + (fw / inRow - tw) / 2) + 'px';
    el.style.top = (hudTop + fh / rows * rr + (fh / rows - th) / 2) + 'px';
    (function(idx){ el.addEventListener('click', function(){ touched(); tap(idx); }); })(t);
    field.appendChild(el); els.push(el);
    var cap = document.createElement('div'); cap.className = 'bcap';        // cap/plug falling into the mouth of the completed tube
    var capH = Math.max(10, Math.round(tw * 0.34)), capW = tw + Math.round(tw * 0.14);
    if(GLASS && !STOP){ capW = tw; capH = Math.max(8, Math.round(tw * 0.17)); cap.classList.add('pkcap'); }   // thin lid compatible with glass bottle
    if(STOP){ capW = Math.round(tw * 0.8); capH = Math.round(capW * ((STOP.w && STOP.h) ? STOP.h / STOP.w : 2)); cap.classList.add('pkc'); cap.innerHTML = '<img alt="" draggable="false" src="' + STOP.src + '">'; }
    cap.style.width = capW + 'px'; cap.style.height = capH + 'px';
    cap.style.left = (parseFloat(el.style.left) - (capW - tw) / 2) + 'px'; cap.style.top = (parseFloat(el.style.top) - capH * (STOP ? 0.4 : (GLASS ? 0.25 : 0.62))) + 'px';
    field.appendChild(cap); caps.push(cap);
  }
  (function(){   // stage panel behind the tubes (same panel language as Match-3: gold frame / jelly navy / chunky outline); tubes sit above it
    var x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    els.forEach(function(e){ var l = parseFloat(e.style.left), tp = parseFloat(e.style.top); x0 = Math.min(x0, l); y0 = Math.min(y0, tp); x1 = Math.max(x1, l + tw); y1 = Math.max(y1, tp + th); });
    var pad = Math.round(ls * 0.5), vp = Math.round(ls * 0.28), b = document.createElement('div'); b.className = 'board bstage';
    var px0 = Math.max(4, x0 - pad), px1 = Math.min(fw - 4, x1 + pad), py0 = Math.max(hudTop, y0 - vp), py1 = Math.min(field.clientHeight, y1 + vp);   // never wider or taller than the play field
    b.style.left = px0 + 'px'; b.style.top = py0 + 'px'; b.style.width = (px1 - px0) + 'px'; b.style.height = (py1 - py0) + 'px';
    field.insertBefore(b, field.firstChild);
  })();
  function flyToHud(x, y, col){
    var hr = bsHud.getBoundingClientRect();
    var orb = document.createElement('div'); orb.className = 'bs-fly';
    orb.style.cssText = 'left:' + (x - 9) + 'px;top:' + (y - 9) + 'px;background:' + col;
    document.body.appendChild(orb);
    requestAnimationFrame(function(){
      orb.style.transform = 'translate(' + (hr.left + hr.width / 2 - x) + 'px,' + (hr.top + hr.height / 2 - y) + 'px) scale(.55)';
      orb.style.opacity = '0.2';
    });
    setTimeout(function(){ if(orb.parentNode){ orb.parentNode.removeChild(orb); } }, 460);
  }
  function spawnBeam(x, y, h, col){
    var bm = document.createElement('div'); bm.className = 'bs-beam';
    bm.style.cssText = 'left:' + x + 'px;top:' + (y - h * 0.75) + 'px;width:16px;height:' + (h * 1.4) + 'px;background:linear-gradient(180deg,#fff,' + col + ',transparent)';
    document.body.appendChild(bm);
    setTimeout(function(){ if(bm.parentNode){ bm.parentNode.removeChild(bm); } }, 480);
  }
  function draw(){
    var doneCols = {};
    for(var i = 0; i < TUBES; i++){
      var h = '';
      for(var k = 0; k < tubes[i].length; k++){
        var c = tubes[i][k];
        var col = COLORS[c];
        if(USEP){ h += '<div class="blayer pk" style="height:' + ls + 'px">' + Assets.img(Assets.pick('tile', c)) + '<b class="gl" style="font-size:' + Math.round(ls * 0.4) + 'px">' + GLYPHS[c] + '</b></div>'; continue; }
        if(SMOOTH){
          var lh = GLASS ? th * 0.815 / CAP : ls, fit = '';                       // inside a glass picture the liquid keeps clear of the rim, the walls and the base
          if(GLASS && k === 0){ var rad = Math.round(tw * 0.385); fit = ';margin-bottom:' + Math.round(th * 0.045) + 'px;border-radius:0 0 ' + rad + 'px ' + rad + 'px / 0 0 ' + Math.round(Math.min(rad, lh * 0.8)) + 'px ' + Math.round(Math.min(rad, lh * 0.8)) + 'px'; }
          h += '<div class="blayer sm' + (k === tubes[i].length - 1 ? ' surf' : '') + '" style="height:' + lh.toFixed(1) + 'px;--lq:' + col + ';font-size:' + Math.round(ls * 0.34) + 'px;line-height:' + lh.toFixed(1) + 'px' + fit + '">' + GLYPHS[c] + '</div>'; continue; }
        h += '<div class="blayer" style="height:' + ls + 'px;background:linear-gradient(180deg,' + Art.shade(col, 0.2, -0.05) + ' 0%,' + col + ' 38%,' + Art.shade(col, -0.14) + ' 100%);font-size:' + Math.round(ls * 0.48) + 'px;line-height:' + ls + 'px">' + GLYPHS[c] + '</div>';
      }
      if(GLASS){ h += '<img class="bglass" alt="" draggable="false" src="' + GLASS.src + '">'; }
      els[i].innerHTML = h;
      var isDone = complete(tubes[i]);
      els[i].className = 'btube' + (sel === i ? ' sel' : '') + (isDone ? ' done' : '') + (GLASS ? ' pkg' : '');
      var cp = caps[i];
      if(isDone){ var cc = colorOf(tubes[i][0]); doneCols[tubes[i][0]] = 1; if(!STOP){ cp.style.background = 'linear-gradient(180deg,' + Art.shade(cc, 0.32, -0.05) + ' 0%,' + cc + ' 46%,' + Art.shade(cc, -0.22) + ' 100%)'; } cp.classList.add('on'); }
      else { cp.classList.remove('on'); }
    }
    var d = tubes.filter(complete).length;
    var dotsH = '';
    for(var ci = 0; ci < N; ci++){ dotsH += '<span class="bs-dot' + (doneCols[ci] ? ' done' : '') + '" style="background:' + colorOf(ci) + ';color:' + colorOf(ci) + '"></span>'; }
    bsDots.innerHTML = dotsH;
    bsCnt.textContent = d + ' / ' + N;
    scoreEl.textContent = d + ' / ' + N;
    if(ub){ ub.classList.toggle('off', !hist.length || won || busy); }
  }
  /* undo + unsolvable detection: if solver proves unsolvability, game is lost (sad mascot + CTA) */
  var ub = document.createElement('button'); ub.id = 'undo'; ub.type = 'button'; ub.setAttribute('aria-label', 'undo');
  function undo(){ if(won || busy || !hist.length){ return; } tubes = hist.pop(); moves = Math.max(0, moves - 1); sel = -1; draw(); Sound.play('tap'); }
  ub.innerHTML = '<svg viewBox="0 0 24 24" width="100%" height="100%"><path d="M9 7L4 12l5 5" fill="none" stroke="#fff" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/><path d="M5 12h9a5 5 0 0 1 0 10h-3" transform="translate(0 -5)" fill="none" stroke="#fff" stroke-width="2.6" stroke-linecap="round"/></svg>';
  ['pointerdown', 'touchstart'].forEach(function(ev){ ub.addEventListener(ev, function(e){ e.stopPropagation(); }); });
  ub.addEventListener('click', function(e){ e.stopPropagation(); undo(); }); document.getElementById('hud').appendChild(ub);
  function checkStuck(){
    if(won || !deadlocked(tubes)){ return; }
    var d = tubes.filter(complete).length;
    busy = true; sel = -1; draw();
    Art.lose((N - d) === 1 ? '1 bottle left — So close!' : 'No moves left!');
  }
  function tap(i){
    if(won || busy){ return; }
    if(sel < 0){ if(tubes[i].length){ sel = i; Sound.play('tap'); } draw(); return; }
    if(sel === i){ sel = -1; draw(); return; }
    if(canPour(tubes, sel, i)){
      var from = sel, pc = top(tubes[sel]), pcol = colorOf(pc); Sound.play('pour');
      hist.push(clone(tubes)); doPour(tubes, sel, i); moves++; sel = -1; draw();
      var A = Art.at(els[from]), B = Art.at(els[i]), st = document.createElement('div');
      st.style.cssText = 'position:fixed;z-index:7;pointer-events:none;border-radius:6px;opacity:.95;transition:opacity .35s;background:' + pcol + ';left:' + (B.x - 3) + 'px;top:' + (Math.min(A.y, B.y) - B.h * 0.45) + 'px;width:6px;height:' + (Math.abs(B.y - A.y) + B.h * 0.5) + 'px';
      document.body.appendChild(st); setTimeout(function(){ st.style.opacity = 0; }, 40); setTimeout(function(){ if(st.parentNode){ st.parentNode.removeChild(st); } }, 450);
      Art.burst(B.x, B.y - B.h * 0.2, { colors: [pcol, Art.shade(pcol, 0.25), '#ffffff'], count: 8, size: 3, speed: 110, ring: ls * 0.6, flavor: true });
      if(complete(tubes[i])){
        setTimeout(function(){ Sound.play('match'); }, 250); setTimeout(function(){ Sound.play('snap'); }, 430);
        spawnBeam(B.x, B.y, th, pcol); flyToHud(B.x, B.y - th * 0.3, pcol);
        Art.burst(B.x, B.y, { colors: [pcol, '#ffffff', Art.shade(pcol, 0.25)], count: 20, size: 5, ring: ls * 1.25, flavor: true }); Art.text(B.x, B.y - B.h * 0.55, 'Sorted!', '#ffffff', 22);
        if(window.Juice){ Juice.impact(tubes.filter(complete).length); }
      }
      if(solved(tubes)){ won = true; hookEl.textContent = cfg.texts.win; cta.classList.add('pulse'); } else { checkStuck(); }
    } else {
      Sound.play('error'); var bad = els[i]; bad.classList.add('nope'); setTimeout(function(){ bad.classList.remove('nope'); }, 300);
      sel = tubes[i].length ? i : -1; draw();
    }
  }
  draw();
  // ---- opening pour: the ad plays one move by itself (not counted, no undo); a faster player cancels it
  var intro = null, played = false;
  function touched(){ played = true; if(intro){ clearTimeout(intro); intro = null; sel = -1; } }
  if(P.intro){ intro = setTimeout(function(){
    var m = best(tubes, 20000); if(played || !m || !m.length){ intro = null; return; }
    sel = m[0][0]; draw();
    intro = setTimeout(function(){ intro = null; sel = m[0][0]; tap(m[0][1]); hist = []; moves = 0; draw(); }, 350);
  }, 600); }
  window.__ad = {
    n: TUBES, tubes: function(){ return clone(tubes); }, solved: function(){ return solved(tubes); }, moves: function(){ return moves; },
    solve: function(){ return best(tubes, 200000); }, deadlocked: function(){ return deadlocked(tubes); }, undo: undo, load: function(ts){ tubes = clone(ts); hist = []; sel = -1; busy = false; draw(); }, capOn: function(i){ return caps[i].classList.contains('on'); }, rect: function(i){ var r = els[i].getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; }
  };
  if(window.Juice){ Juice.hint(function(){ if(won || busy){ return null; } var sol = best(tubes, 20000); return (sol && sol.length) ? { from: els[sol[0][0]], then: els[sol[0][1]], glow: true } : null; }); }
})();

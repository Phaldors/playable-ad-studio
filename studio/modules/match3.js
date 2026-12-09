(function(){
  var cfg = JSON.parse(document.getElementById("ad-config").textContent);
  var P = cfg.params, N = P.size || 5, KN = P.kinds.length;
  var field = document.getElementById("field"), scoreEl = document.getElementById("score"), hookEl = document.getElementById("hook"); field.setAttribute("data-praise-top", "58");
  document.getElementById("title").textContent = cfg.texts.title;
  hookEl.textContent = cfg.texts.hook;
  var cta = document.getElementById("cta"); cta.textContent = cfg.texts.cta;
  var seed = cfg.seed >>> 0;
  function rnd(){ seed = (seed + 0x6D2B79F5) >>> 0; var t = seed; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }
  var fw = field.clientWidth, fh = field.clientHeight;
  var hudH = 44;
  var s = Math.floor(Math.min((fw - 24) / N, (fh - hudH - 24) / N));
  var ox = Math.floor((fw - s * N) / 2);
  var oy = hudH + Math.floor((fh - hudH - s * N) / 2);
  var grid = [], sel = null, busy = false, score = 0, moves = P.moves, over = false, chain = 0;
  var drag = null, dragAt = 0;
  field.style.touchAction = "none";
  var ice = {}, iceLeft = 0, cratesLeft = 0;
  var boardEl = null;

  var JEWEL = (Art.chunky || Art.isJelly) ? ['#ff5a7a', '#3ec6f5', '#6edc82', '#ffc93c', '#b48cff'] : ['#e0245e', '#2f7bff', '#1fbf6e', '#ffb81c', '#a855f7'];
  var GEM = JEWEL;
  var USEP = Assets.count('tile') >= KN;
  var GEMS = !USEP && P.kinds.every(function(k){ return /^[\u{1F7E0}-\u{1F7EB}\u{1F534}\u{1F535}\u26AA\u26AB]/u.test(k); });
  var BST = {
    row: '<path d="M4 50 L24 30 V43 H76 V30 L96 50 L76 70 V57 H24 V70Z"/>',
    col: '<path d="M50 4 L70 24 H57 V76 H70 L50 96 L30 76 H43 V24 H30Z"/>',
    bomb: '<circle cx="50" cy="50" r="17"/><path d="M50 8V26M50 74V92M8 50H26M74 50H92M20 20L33 33M67 67L80 80M80 20L67 33M33 67L20 80" stroke-width="9" stroke-linecap="round"/>',
    color: '<path d="M50 6 L61 38 L95 38 L67 58 L78 92 L50 71 L22 92 L33 58 L5 38 L39 38Z"/>'
  };
  function crateSvg(hp){
    var crack = hp === 1 ? '<path d="M26 16 L46 42 L38 56 L62 84 M68 20 L54 46 L74 62" fill="none" stroke="#2c1203" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M26 16 L46 42 L38 56 L62 84" fill="none" stroke="#f7c873" stroke-width="1.4" opacity=".6"/>' : '';
    return '<svg class="cr-svg" viewBox="0 0 100 100">' +
      '<rect x="10" y="10" width="80" height="80" rx="10" fill="none" stroke="#61300b" stroke-width="5"/>' +
      '<path d="M14 36 H86 M14 64 H86" stroke="#6b350d" stroke-width="3.5" opacity=".75"/>' +
      '<path d="M18 18 L82 82 M82 18 L18 82" stroke="#b96d27" stroke-width="10" stroke-linecap="round" opacity="' + (hp === 1 ? '.45' : '.85') + '"/>' +
      '<path d="M18 18 L82 82 M82 18 L18 82" stroke="#5c2d09" stroke-width="3" stroke-linecap="round" opacity=".6"/>' +
      '<circle cx="19" cy="19" r="4.5" fill="#ffd25a" stroke="#5c2d09" stroke-width="2"/><circle cx="81" cy="19" r="4.5" fill="#ffd25a" stroke="#5c2d09" stroke-width="2"/>' +
      '<circle cx="19" cy="81" r="4.5" fill="#ffd25a" stroke="#5c2d09" stroke-width="2"/><circle cx="81" cy="81" r="4.5" fill="#ffd25a" stroke="#5c2d09" stroke-width="2"/>' +
      crack + '</svg>';
  }
  function paintCrate(c){
    c.el.className = "tile crate" + (c.crate === 1 ? " hp1" : "");
    c.el.innerHTML = crateSvg(c.crate);
  }
  function mkCrate(r, col){
    var el = document.createElement("div");
    el.style.width = el.style.height = (s - 4) + "px";
    var c = { k: -2, crate: 2, el: el, r: r, c: col };
    paintCrate(c);
    field.appendChild(el);
    place(c, r, col, false);
    return c;
  }
  function decorate(c){
    if(c.crate){ return; }
    var o = c.el.querySelector(".bst"); if(o){ o.parentNode.removeChild(o); }
    c.el.classList.remove("has-bst");
    if(!c.b){ return; }
    var d = document.createElement("div");
    var bs = window.Assets ? Assets.byTag("booster", c.b) : [];
    if(bs && bs.length){
      d.className = "bst spr " + c.b;
      d.innerHTML = Assets.img(bs[0]);
      c.el.classList.add("has-bst");
    } else {
      d.className = "bst " + c.b;
      d.innerHTML = '<svg viewBox="0 0 100 100" width="100%" height="100%" fill="#fff" stroke="rgba(20,20,40,.55)" stroke-width="5" stroke-linejoin="round">' + BST[c.b] + '</svg>';
    }
    c.el.appendChild(d);
  }
  function paint(c){ if(c.crate){ paintCrate(c); return; } paint0(c); decorate(c); }
  function paint0(c){
    if(GEMS){ c.el.style.setProperty("--gc", JEWEL[c.k % 5]); c.el.innerHTML = Art.gem(c.k, JEWEL[c.k % 5], (s - 4) * 0.96); c.el.style.display = "flex"; c.el.style.alignItems = "center"; c.el.style.justifyContent = "center"; return; }
    if(USEP){ c.el.firstChild.innerHTML = Assets.img(Assets.pick('tile', c.k)); } else { c.el.firstChild.innerHTML = Icons.html(P.kinds[c.k], c.k); } Art.jelly(c.el, USEP ? '#4b3b8c' : GEM[c.k % GEM.length]);
  }
  function mk(k){
    var el = document.createElement("div"); el.className = "tile" + (GEMS ? " gemtile" : "") + (USEP ? " ptile" : ""); el.style.width = el.style.height = (s - 4) + "px";
    if(!GEMS){ var gi = document.createElement("span"); gi.className = "gi"; gi.style.fontSize = s * 0.42 + "px"; el.appendChild(gi); }
    var c = { k: k, el: el, r: 0, c: 0 };
    paint(c);
    el.addEventListener("click", function(){ if(Date.now() - dragAt < 450){ return; } tap(c); });
    el.addEventListener("pointerdown", function(e){ if(busy || over || c.crate || (e.button || 0) > 0){ return; } drag = { c: c, x: e.clientX, y: e.clientY }; try{ el.setPointerCapture(e.pointerId); }catch(_){} });
    el.addEventListener("pointermove", function(e){
      if(!drag || drag.c !== c){ return; }
      var dx = e.clientX - drag.x, dy = e.clientY - drag.y, ax = Math.abs(dx), ay = Math.abs(dy);
      if(Math.max(ax, ay) < s * 0.3){ return; }
      drag = null; dragAt = Date.now();
      if(busy || over){ return; }
      var r2 = c.r + (ay > ax ? (dy > 0 ? 1 : -1) : 0), c2 = c.c + (ay > ax ? 0 : (dx > 0 ? 1 : -1));
      if(r2 < 0 || r2 >= N || c2 < 0 || c2 >= N || !grid[r2][c2] || grid[r2][c2].crate){ return; }
      if(sel){ sel.el.classList.remove("sel"); sel = null; }
      doSwap(c, grid[r2][c2]);
    });
    el.addEventListener("pointerup", function(){ drag = null; });
    el.addEventListener("pointercancel", function(){ drag = null; });
    field.appendChild(el); return c;
  }
  function place(c, r, col, animate, bounce){
    c.r = r; c.c = col;
    if(!animate){ c.el.style.transition = "none"; }
    c.el.style.left = (ox + col * s + 2) + "px"; c.el.style.top = (oy + r * s + 2) + "px";
    if(!animate){ void c.el.offsetWidth; c.el.style.transition = ""; }
    if(bounce){ setTimeout(function(){ if(c.el && c.el.parentNode){ c.el.classList.remove("land"); void c.el.offsetWidth; c.el.classList.add("land"); } }, 210); }
  }
  function kindAt(r, c){ return (grid[r] && grid[r][c] && !grid[r][c].crate) ? grid[r][c].k : -1; }
  function fillInitial(){
    for(var r = 0; r < N; r++){ grid[r] = []; for(var c = 0; c < N; c++){
      var k, tries = 0;
      do { k = Math.floor(rnd() * KN); tries++; }
      while(tries < 30 && ((c >= 2 && kindAt(r, c - 1) === k && kindAt(r, c - 2) === k) || (r >= 2 && kindAt(r - 1, c) === k && kindAt(r - 2, c) === k)));
      var cell = mk(k); grid[r][c] = cell; place(cell, r, c, false);
    } }
  }
  function seedOpeningMove(){
    if(P.boosters === false || KN < 3 || N < 5){ return; }
    var snap = grid.map(function(row){ return row.map(function(c){ return c.k; }); });
    var k0 = Math.floor(rnd() * KN), alt = (k0 + 1) % KN, alt2 = (k0 + 2) % KN;
    var pts = [[2, 0, k0], [2, 1, k0], [2, 2, alt], [2, 3, k0], [1, 2, k0]];
    pts.forEach(function(p){ if(!grid[p[0]][p[1]].crate){ grid[p[0]][p[1]].k = p[2]; } });
    for(var guard = 0; guard < 12 && matches().length > 0; guard++){
      var ms = matches(), locked = { "2,0":1, "2,1":1, "2,2":1, "2,3":1, "1,2":1 };
      ms.forEach(function(cell){
        if(!cell.crate && !locked[cell.r + "," + cell.c]){ cell.k = (cell.k === k0 ? alt2 : (cell.k + 1) % KN); }
      });
    }
    if(matches().length > 0){
      for(var r = 0; r < N; r++){ for(var c = 0; c < N; c++){ if(!grid[r][c].crate){ grid[r][c].k = snap[r][c]; } } }
      return;
    }
    for(var r2 = 0; r2 < N; r2++){ for(var c2 = 0; c2 < N; c2++){ paint(grid[r2][c2]); } }
  }
  function runs(){
    var out = [];
    for(var r = 0; r < N; r++){ var run = 1; for(var c = 1; c <= N; c++){
      if(c < N && !grid[r][c].crate && !grid[r][c - 1].crate && grid[r][c].k === grid[r][c - 1].k){ run++; }
      else { if(run >= 3){ var cs = []; for(var q = c - run; q < c; q++){ cs.push(grid[r][q]); } out.push({ cells: cs, dir: 'h' }); } run = 1; }
    } }
    for(var c2 = 0; c2 < N; c2++){ var run2 = 1; for(var r2 = 1; r2 <= N; r2++){
      if(r2 < N && !grid[r2][c2].crate && !grid[r2 - 1][c2].crate && grid[r2][c2].k === grid[r2 - 1][c2].k){ run2++; }
      else { if(run2 >= 3){ var cs2 = []; for(var q2 = r2 - run2; q2 < r2; q2++){ cs2.push(grid[q2][c2]); } out.push({ cells: cs2, dir: 'v' }); } run2 = 1; }
    } }
    return out;
  }
  function matches(){
    var set = [], seen = {};
    runs().forEach(function(rn){ rn.cells.forEach(function(cell){ if(!seen[cell.r + "," + cell.c]){ seen[cell.r + "," + cell.c] = 1; set.push(cell); } }); });
    return set;
  }

  function spawnBeam(dir, idx){
    var d = document.createElement("div"); d.className = "m3-beam " + dir;
    if(dir === "h"){ d.style.cssText = "left:" + ox + "px;top:" + (oy + idx * s + s * 0.25) + "px;width:" + (s * N) + "px;height:" + (s * 0.5) + "px"; }
    else { d.style.cssText = "left:" + (ox + idx * s + s * 0.25) + "px;top:" + oy + "px;width:" + (s * 0.5) + "px;height:" + (s * N) + "px"; }
    field.appendChild(d);
    setTimeout(function(){ if(d.parentNode){ d.parentNode.removeChild(d); } }, 320);
  }
  function spawnShock(r, c, mult){
    var d = document.createElement("div"); d.className = "m3-shock";
    var sz = s * (mult || 2.4);
    d.style.cssText = "left:" + (ox + (c + 0.5) * s) + "px;top:" + (oy + (r + 0.5) * s) + "px;width:" + sz + "px;height:" + sz + "px";
    field.appendChild(d);
    if(boardEl){ Art.shake(boardEl); }
    setTimeout(function(){ if(d.parentNode){ d.parentNode.removeChild(d); } }, 400);
  }
  function flyToHud(cell, kind){
    var target = (kind === "ice" && hudIce) ? hudIce : ((kind === "crate" && hudCrate) ? hudCrate : hudProg);
    if(!target || !cell || !cell.el){ return; }
    var fr = field.getBoundingClientRect(), tr = target.getBoundingClientRect();
    var sx = ox + (cell.c + 0.5) * s, sy = oy + (cell.r + 0.5) * s;
    var tx = tr.left - fr.left + tr.width * 0.5, ty = tr.top - fr.top + tr.height * 0.5;
    var p = document.createElement("div"); p.className = "m3-fly" + (kind ? (" " + kind) : "");
    p.style.left = sx + "px"; p.style.top = sy + "px";
    field.appendChild(p);
    void p.offsetWidth;
    p.style.left = tx + "px"; p.style.top = ty + "px"; p.style.transform = "scale(.45)"; p.style.opacity = ".35";
    setTimeout(function(){
      if(p.parentNode){ p.parentNode.removeChild(p); }
      target.classList.remove("m3-bump"); void target.offsetWidth; target.classList.add("m3-bump");
    }, 450);
  }

  function isLine(b){ return b === "row" || b === "col"; }
  function expand(set, forced, combo){
    var seen = {}, out = [], q = [];
    function add(c){ if(!c){ return; } var key = c.r + "," + c.c; if(seen[key]){ return; } seen[key] = 1; out.push(c); if(!c.crate){ q.push(c); } }
    set.forEach(add); (forced || []).forEach(add);
    if(combo){
      var ctr = combo.at, cr = ctr.r, cc = ctr.c, i, j;
      if(combo.kind === "line+line"){
        for(i = 0; i < N; i++){ add(grid[cr][i]); add(grid[i][cc]); }
        spawnBeam("h", cr); spawnBeam("v", cc);
      } else if(combo.kind === "line+bomb"){
        for(var dr = -1; dr <= 1; dr++){ var rr = cr + dr; if(rr >= 0 && rr < N){ spawnBeam("h", rr); for(i = 0; i < N; i++){ add(grid[rr][i]); } } }
        for(var dc = -1; dc <= 1; dc++){ var cc2 = cc + dc; if(cc2 >= 0 && cc2 < N){ spawnBeam("v", cc2); for(i = 0; i < N; i++){ add(grid[i][cc2]); } } }
        spawnShock(cr, cc, 3.4);
      } else if(combo.kind === "bomb+bomb"){
        for(i = cr - 2; i <= cr + 2; i++){ for(j = cc - 2; j <= cc + 2; j++){ if(i >= 0 && j >= 0 && i < N && j < N){ add(grid[i][j]); } } }
        spawnShock(cr, cc, 4.4);
      } else if(combo.kind === "color+booster"){
        var tk = combo.targetKind, nb = combo.boost;
        spawnShock(cr, cc, 3.8);
        for(i = 0; i < N; i++){ for(j = 0; j < N; j++){
          var t = grid[i][j];
          if(t && !t.crate && t.k === tk){
            if(!t.b){ t.b = nb === "bomb" ? "bomb" : ((i + j) % 2 ? "row" : "col"); decorate(t); }
            add(t);
          }
        } }
      } else if(combo.kind === "color+color"){
        spawnShock(cr, cc, 5.2);
        for(i = 0; i < N; i++){ for(j = 0; j < N; j++){ add(grid[i][j]); } }
      }
    }
    while(q.length){
      var c = q.shift(); if(!c.b){ continue; }
      var ii, jj;
      if(c.b === "row"){ spawnBeam("h", c.r); for(ii = 0; ii < N; ii++){ add(grid[c.r][ii]); } }
      else if(c.b === "col"){ spawnBeam("v", c.c); for(ii = 0; ii < N; ii++){ add(grid[ii][c.c]); } }
      else if(c.b === "bomb"){ spawnShock(c.r, c.c, 2.8); for(ii = c.r - 1; ii <= c.r + 1; ii++){ for(jj = c.c - 1; jj <= c.c + 1; jj++){ if(ii >= 0 && jj >= 0 && ii < N && jj < N){ add(grid[ii][jj]); } } } }
      else if(c.b === "color"){ spawnShock(c.r, c.c, 3.4); var tk2 = c.target != null ? c.target : c.k; for(ii = 0; ii < N; ii++){ for(jj = 0; jj < N; jj++){ if(grid[ii][jj] && !grid[ii][jj].crate && (tk2 < 0 || grid[ii][jj].k === tk2)){ add(grid[ii][jj]); } } } }
    }
    return out;
  }
  function swapCells(a, b){
    var ar = a.r, ac = a.c, br = b.r, bc = b.c;
    grid[ar][ac] = b; grid[br][bc] = a; place(a, br, bc, true); place(b, ar, ac, true);
  }
  function hasMove(){
    for(var br = 0; br < N; br++){ for(var bc = 0; bc < N; bc++){ if(grid[br][bc] && !grid[br][bc].crate && grid[br][bc].b){ return true; } } }
    for(var r = 0; r < N; r++){ for(var c = 0; c < N; c++){
      if(grid[r][c].crate){ continue; }
      var dirs = [[0, 1], [1, 0]];
      for(var d = 0; d < 2; d++){
        var r2 = r + dirs[d][0], c2 = c + dirs[d][1]; if(r2 >= N || c2 >= N || grid[r2][c2].crate){ continue; }
        var t = grid[r][c].k; grid[r][c].k = grid[r2][c2].k; grid[r2][c2].k = t;
        var ok = matches().length > 0;
        t = grid[r][c].k; grid[r][c].k = grid[r2][c2].k; grid[r2][c2].k = t;
        if(ok){ return true; }
      }
    } }
    return false;
  }
  function recolor(){
    for(var guard = 0; guard < 50; guard++){
      for(var r = 0; r < N; r++){ for(var c = 0; c < N; c++){ if(!grid[r][c].crate){ grid[r][c].k = Math.floor(rnd() * KN); } } }
      if(matches().length === 0 && hasMove()){ break; }
    }
    for(var r3 = 0; r3 < N; r3++){ for(var c3 = 0; c3 < N; c3++){ paint(grid[r3][c3]); } }
  }

  var hudBar = null, hudMv = null, hudProg = null, hudFill = null, hudPct = null, hudIce = null, hudCrate = null;
  function buildHudBar(){
    hudBar = document.createElement("div"); hudBar.className = "m3-hud";
    hudBar.style.left = Math.max(8, ox - 8) + "px";
    hudBar.style.top = Math.max(2, oy - 44) + "px";
    hudBar.style.width = (s * N + 16 - 6) + "px";
    hudBar.innerHTML = '<div class="m3-mv"></div><div class="m3-prog"><i></i><b></b><u class="m3-st" style="left:33%"></u><u class="m3-st" style="left:66%"></u><u class="m3-st" style="left:calc(100% - 13px)"></u></div>' +
      (P.ice > 0 ? '<div class="m3-iceb"></div>' : '') +
      ((P.crates || 0) > 0 ? '<div class="m3-crateb"></div>' : '');
    field.appendChild(hudBar);
    function anchor(){ var r = hudBar.getBoundingClientRect(); document.body.style.setProperty("--m3x", Math.round(r.left) + "px"); document.body.style.setProperty("--m3y", Math.round(r.top) + "px"); document.body.style.setProperty("--m3w", Math.round(r.width) + "px"); }
    document.body.classList.add("m3-top"); anchor(); window.addEventListener("resize", function(){ setTimeout(anchor, 60); });
    hudMv = hudBar.querySelector(".m3-mv");
    hudProg = hudBar.querySelector(".m3-prog");
    hudFill = hudProg.querySelector("i");
    hudPct = hudProg.querySelector("b");
    hudIce = hudBar.querySelector(".m3-iceb");
    hudCrate = hudBar.querySelector(".m3-crateb");
  }
  function hud(){
    scoreEl.textContent = score + " / " + P.goal;
    if(hudMv){
      hudMv.textContent = moves + " ⟲";
      var isLow = moves <= 2 && !won();
      hudMv.classList.toggle("low", isLow);
      if(isLow && !over && window.Mascot && Mascot.mood){ Mascot.mood("sad"); }
    }
    if(hudFill && hudPct){
      var pct = Math.min(100, Math.round(score / Math.max(1, P.goal) * 100));
      hudFill.style.width = pct + "%";
      hudPct.textContent = Math.min(score, P.goal) + " / " + P.goal;
      hudProg.querySelectorAll(".m3-st").forEach(function(st, k){ st.classList.toggle("on", pct >= [33, 66, 100][k]); });
    }
    if(hudIce){
      hudIce.textContent = iceLeft > 0 ? ("◈ " + iceLeft) : "✓";
      hudIce.classList.toggle("done", iceLeft === 0);
    }
    if(hudCrate){
      hudCrate.textContent = cratesLeft > 0 ? ("▣ " + cratesLeft) : "✓";
      hudCrate.classList.toggle("done", cratesLeft === 0);
    }
  }
  function won(){ return score >= P.goal && iceLeft === 0 && cratesLeft === 0; }
  function finish(){
    if(won()){ over = true; hookEl.textContent = cfg.texts.win; cta.classList.add("pulse"); }
    else if(moves <= 0){
      over = true;
      var msg = cratesLeft === 1 ? "1 crate left — So close!" :
        (iceLeft === 1 ? "1 ice left — So close!" :
        (cratesLeft > 1 ? (cratesLeft + " crates left!") :
        (iceLeft > 1 ? (iceLeft + " ice left!") :
        (score >= P.goal * 0.65 ? ("Only " + Math.max(10, P.goal - score) + " pts away!") : "Out of moves!"))));
      Art.lose(msg);
    }
  }
  function shatter(at){   // the ice breaks into flying shards
    for(var i = 0; i < 7; i++){ (function(i){ var d = document.createElement("div"), a = i / 7 * 6.283 + 0.4, w = s * (0.16 + (i % 3) * 0.07); d.className = "m3-shard";
      d.style.cssText = "left:" + (at.x - w / 2) + "px;top:" + (at.y - w / 2) + "px;width:" + w + "px;height:" + w + "px;clip-path:polygon(50% 0,100% " + (55 + i * 6) + "%,8% 100%)";
      document.body.appendChild(d); void d.offsetWidth;
      d.style.transform = "translate(" + Math.cos(a) * s * 0.85 + "px," + (Math.sin(a) * s * 0.7 + s * 0.35) + "px) rotate(" + (i % 2 ? 220 : -190) + "deg)"; d.style.opacity = "0";
      setTimeout(function(){ if(d.parentNode){ d.parentNode.removeChild(d); } }, 520); })(i); }
  }
  function resolve(sw){
    var m = matches(), forced = sw ? sw.forced : [], combo = sw ? sw.combo : null;
    if(!m.length && !forced.length){ busy = false; if(!hasMove() && !over){ recolor(); } finish(); return; }
    chain++;
    var rs = runs(), made = {};
    function key(c){ return c.r + "," + c.c; }
    function pickCell(cells){ if(sw){ if(cells.indexOf(sw.a) >= 0){ return sw.a; } if(cells.indexOf(sw.b) >= 0){ return sw.b; } } return cells[Math.floor(cells.length / 2)]; }
    if(P.boosters !== false && !combo){
      rs.forEach(function(rn){ if(rn.cells.length >= 4){ var c = pickCell(rn.cells); if(!c.b && !made[key(c)]){ made[key(c)] = { c: c, b: rn.cells.length >= 5 ? "color" : (rn.dir === 'h' ? "col" : "row") }; } } });
      rs.forEach(function(h){ if(h.dir !== 'h'){ return; } rs.forEach(function(v){ if(v.dir !== 'v'){ return; } h.cells.forEach(function(c){ if(v.cells.indexOf(c) >= 0 && !c.b && !made[key(c)]){ made[key(c)] = { c: c, b: "bomb" }; } }); }); });
    }
    var rawOut = expand(m, forced, combo);
    var out = rawOut.filter(function(c){ return !c.crate; });
    var gone = out.filter(function(c){ return !made[key(c)]; });

    // P2: Double layer wooden chest (crate) damage — adjacent matches + direct passing boosters
    var hitCrates = {}, brokenCrates = [];
    function hitCrate(cr){
      if(!cr || !cr.crate || hitCrates[key(cr)]){ return; }
      hitCrates[key(cr)] = 1;
      cr.crate--;
      var p = Art.at(cr.el);
      Art.burst(p.x, p.y, { colors: ["#d48c3e", "#713b0f", "#fde68a"], count: cr.crate === 0 ? 14 : 8, size: 4, ring: s * 0.45, speed: 170 });
      if(cr.crate > 0){
        paintCrate(cr); Art.shake(cr.el); Sound.play("snap");
      } else {
        cratesLeft--; score += 30; brokenCrates.push(cr); gone.push(cr); Sound.play("pop");
      }
    }
    rawOut.forEach(function(c){ if(c.crate){ hitCrate(c); } });
    m.forEach(function(c){
      [[-1,0],[1,0],[0,-1],[0,1]].forEach(function(d){
        var rr = c.r + d[0], cc = c.c + d[1];
        if(rr >= 0 && rr < N && cc >= 0 && cc < N && grid[rr][cc] && grid[rr][cc].crate){ hitCrate(grid[rr][cc]); }
      });
    });

    var mult = chain >= 2 ? (1 + (chain - 1) * 0.25) : 1;
    var gained = Math.round(out.length * 10 * mult);
    score += gained;
    var brokenIce = [];
    gone.concat(Object.keys(made).map(function(k){ return made[k].c; })).forEach(function(c){
      if(ice[key(c)]){
        var e = ice[key(c)]; delete ice[key(c)]; iceLeft--; score += 20; brokenIce.push(c);
        e.classList.add("off"); setTimeout(function(){ if(e.parentNode){ e.parentNode.removeChild(e); } }, 350);
        var pi = Art.at(c.el); Art.burst(pi.x, pi.y, { colors: ["#bfe9ff", "#ffffff", "#7fd0ff"], count: 8, size: 3, ring: s * 0.4, speed: 150 }); shatter(pi);
      }
    });
    hud();
    Sound.play((combo || chain >= 2 || out.length >= 6) ? "combo" : (out.length >= 4 ? "match" : "pop"));
    Object.keys(made).forEach(function(k){ var mk_ = made[k]; mk_.c.b = mk_.b; mk_.c.target = null; decorate(mk_.c); mk_.c.el.classList.add("born"); setTimeout(function(){ mk_.c.el.classList.remove("born"); }, 500); });
    gone.forEach(function(cell, idx){
      cell.el.classList.add("pop");
      if(cell.crate === 0){ return; }
      var p = Art.at(cell.el);
      Art.burst(p.x, p.y, { colors: [GEM[cell.k % GEM.length], "#ffffff", Art.shade(GEM[cell.k % GEM.length], 0.2)], count: (cell.b ? 14 : 9) + (out.length >= 5 ? 5 : 0), size: 4, ring: s * 0.5, speed: cell.b ? 240 : 170, flavor: true });
      if(idx < 2){ flyToHud(cell, ""); }
    });
    brokenIce.slice(0, 3).forEach(function(c){ flyToHud(c, "ice"); });
    brokenCrates.slice(0, 3).forEach(function(c){ flyToHud(c, "crate"); });
    if(combo || out.length >= 4 || chain >= 2){
      var q0 = Art.at(gone.length ? gone[0].el : out[0].el);
      var fr = field.getBoundingClientRect();                  // the praise sits in the top band of the field; the "+N" popup is kept below it
      Art.text(q0.x, Math.max(q0.y - 10, fr.top + 112), "+" + gained, "#ffe066", combo ? 26 : 22, "gain");
    }
    if(window.Juice){
      var big = !!combo || Object.keys(made).length > 0 || forced.length > 0;
      if(combo){ Juice.say(combo.kind === "color+color" ? 'ROYAL BLAST!' : 'MEGA COMBO!', 36, 6); Juice.impact(out.length + 4); }
      else if(chain >= 3){ Juice.say(chain + '× COMBO!', 34, 5); Juice.impact(out.length); }
      else if(big){ Juice.say('Amazing!', 34, 4); Juice.impact(out.length); }
      else if(out.length >= 5 || chain === 2){ Juice.say('Awesome!', 32, 2); }
    }
    setTimeout(function(){
      gone.forEach(function(cell){ if(cell.el.parentNode){ cell.el.parentNode.removeChild(cell.el); } grid[cell.r][cell.c] = null; });
      for(var c = 0; c < N; c++){
        var openRows = [], movables = [];
        for(var r = N - 1; r >= 0; r--){
          if(grid[r][c] && grid[r][c].crate){ continue; }
          openRows.push(r);
          if(grid[r][c]){ movables.push(grid[r][c]); }
        }
        for(var idx2 = 0; idx2 < openRows.length; idx2++){
          var rr = openRows[idx2];
          if(idx2 < movables.length){
            var cell2 = movables[idx2], moved = cell2.r !== rr;
            grid[rr][c] = cell2; place(cell2, rr, c, true, moved);
          } else {
            var q = idx2 - movables.length;
            var nc = mk(Math.floor(rnd() * KN)); place(nc, -1 - q, c, false); void nc.el.offsetWidth;
            grid[rr][c] = nc; place(nc, rr, c, true, true);
          }
        }
      }
      setTimeout(resolve, 320);
    }, 230);
  }
  function tap(cell){
    if(busy || over || cell.crate){ return; }
    if(!sel){ sel = cell; cell.el.classList.add("sel"); Sound.play("tap"); return; }
    if(sel === cell){ cell.el.classList.remove("sel"); sel = null; return; }
    var adj = Math.abs(sel.r - cell.r) + Math.abs(sel.c - cell.c) === 1;
    if(!adj){ sel.el.classList.remove("sel"); sel = cell; cell.el.classList.add("sel"); return; }
    var a = sel; sel = null; a.el.classList.remove("sel");
    doSwap(a, cell);
  }
  function detectCombo(a, b){
    if(!a.b || !b.b){ return null; }
    var ba = a.b, bb = b.b;
    if(ba === "color" && bb === "color"){ return { kind: "color+color", at: b }; }
    if(ba === "color" || bb === "color"){
      var other = ba === "color" ? b : a;
      return { kind: "color+booster", at: b, targetKind: other.k, boost: other.b };
    }
    if(isLine(ba) && isLine(bb)){ return { kind: "line+line", at: b }; }
    if((isLine(ba) && bb === "bomb") || (ba === "bomb" && isLine(bb))){ return { kind: "line+bomb", at: b }; }
    if(ba === "bomb" && bb === "bomb"){ return { kind: "bomb+bomb", at: b }; }
    return null;
  }
  function doSwap(a, b, free){
    if(a.crate || b.crate){ return; }
    busy = true; chain = 0; Sound.play("whoosh");
    swapCells(a, b);
    setTimeout(function(){
      var forced = [], combo = null;
      if(P.boosters !== false && (a.b || b.b)){
        combo = detectCombo(a, b);
        if(!combo && (a.b === "color" || b.b === "color")){
          var cb = a.b === "color" ? a : b, ot = cb === a ? b : a;
          cb.target = ot.b === "color" ? -1 : ot.k;
        }
        if(a.b){ forced.push(a); } if(b.b){ forced.push(b); }
      }
      if(matches().length || forced.length){ if(!free){ moves--; } hud(); resolve({ a: a, b: b, forced: forced, combo: combo }); }
      else { Sound.play("error"); swapCells(a, b); setTimeout(function(){ busy = false; }, 230); }
    }, 230);
  }
  (function(){
    if(cfg.scene === "space"){ var neb = document.createElement("div"); neb.className = "m3-nebula"; field.appendChild(neb); }   // night scene only: colour clouds behind the board
    var glow = document.createElement("div"); glow.className = "m3-glow";            // soft light behind the board: separates it from the scene and lights the gems from behind
    function fit(el, l, t, w, h){ var l2 = Math.max(0, l), r2 = Math.min(fw, l + w); el.style.left = l2 + "px"; el.style.width = Math.max(0, r2 - l2) + "px"; el.style.top = t + "px"; el.style.height = h + "px"; }   // stays inside the field: a wider glow made small screens scroll sideways (gate G19)
    fit(glow, ox - s, oy - s, s * N + 2 * s, s * N + 2 * s); field.appendChild(glow);
    var floor = document.createElement("div"); floor.className = "m3-floor"; fit(floor, ox - s * 0.4, oy + s * N + 2, s * N + s * 0.8, Math.round(s * 0.9)); field.appendChild(floor);
    boardEl = document.createElement("div"); boardEl.className = "board m3b";
    var FRM = window.Assets && Assets.byTag("item", "frame")[0]; if(FRM){ boardEl.classList.add("pkb"); boardEl.style.setProperty("--frame", "url(" + FRM.src + ")"); }   // package board frame
    boardEl.style.left = (ox - 8) + "px"; boardEl.style.top = (oy - 8) + "px";
    boardEl.style.width = (s * N + 16 - 6) + "px"; boardEl.style.height = (s * N + 16 - 6) + "px";
    field.appendChild(boardEl);
    for(var r = 0; r < N; r++){ for(var c = 0; c < N; c++){
      var ce = document.createElement("div"); ce.className = "cell" + ((r + c) % 2 ? " alt" : "");
      ce.style.left = (ox + c * s + 3) + "px"; ce.style.top = (oy + r * s + 3) + "px";
      ce.style.width = ce.style.height = (s - 6) + "px";
      field.appendChild(ce);
    } }
    buildHudBar();
  })();
  fillInitial();
  seedOpeningMove();
  // P2: Wooden chest placement (not placed on opening 4-match squares, bottom rows prioritized)
  (function(){
    var want = Math.min(P.crates || 0, N * N - 8), locked = { "2,0":1, "2,1":1, "2,2":1, "2,3":1, "1,2":1 }, pool = [];
    for(var r = N - 1; r >= 0; r--){ for(var c = 0; c < N; c++){ if(!locked[r + "," + c]){ pool.push([r, c]); } } }
    for(var i = 0; i < want && pool.length; i++){
      var span = Math.min(pool.length, Math.max(N * 2, want * 2));
      var j = Math.floor(rnd() * span), rc = pool.splice(j, 1)[0];
      var old = grid[rc[0]][rc[1]];
      if(old && old.el && old.el.parentNode){ old.el.parentNode.removeChild(old.el); }
      grid[rc[0]][rc[1]] = mkCrate(rc[0], rc[1]);
      cratesLeft++;
    }
  })();
  (function(){
    var want = Math.min(P.ice || 0, N * N - cratesLeft), pool = [];
    for(var r = 0; r < N; r++){ for(var c = 0; c < N; c++){ if(!grid[r][c].crate){ pool.push([r, c]); } } }
    for(var i = 0; i < want && pool.length; i++){
      var j = Math.floor(rnd() * pool.length), rc = pool.splice(j, 1)[0], e = document.createElement("div"); e.className = "ice";
      e.style.left = (ox + rc[1] * s + 3) + "px"; e.style.top = (oy + rc[0] * s + 3) + "px"; e.style.width = e.style.height = (s - 6) + "px";
      field.appendChild(e); ice[rc[0] + "," + rc[1]] = e; iceLeft++;
    }
  })();
  for(var g = 0; g < 50 && !hasMove(); g++){ recolor(); }
  hud();

  function bestMove(){
    function K(r, c){ return kindAt(r, c); }
    function runLen(r, c, k){
      var a = 1, i;
      for(i = c - 1; i >= 0 && K(r, i) === k; i--){ a++; }
      for(i = c + 1; i < N && K(r, i) === k; i++){ a++; }
      var b = 1;
      for(i = r - 1; i >= 0 && K(i, c) === k; i--){ b++; }
      for(i = r + 1; i < N && K(i, c) === k; i++){ b++; }
      return Math.max(a, b);
    }
    var best = null;
    for(var r = 0; r < N; r++){ for(var c = 0; c < N; c++){
      if(grid[r][c].crate){ continue; }
      var ds = [[0, 1], [1, 0]];
      for(var q = 0; q < 2; q++){
        var r2 = r + ds[q][0], c2 = c + ds[q][1];
        if(r2 >= N || c2 >= N || !grid[r][c] || !grid[r2][c2] || grid[r2][c2].crate){ continue; }
        var a1 = grid[r][c], b1 = grid[r2][c2];
        var weight = 0;
        if(a1.b && b1.b){ weight = 10; }
        else if(a1.b || b1.b){ weight = 6; }
        else {
          var ka = a1.k, kb = b1.k; a1.k = kb; b1.k = ka;
          var ml = Math.max(runLen(r, c, kb), runLen(r2, c2, ka));
          a1.k = ka; b1.k = kb;
          if(ml >= 3){ weight = ml; }
        }
        if(weight > 0 && (!best || weight > best.w)){ best = { a: a1, b: b1, w: weight }; }
      }
    } }
    return best;
  }

  // ---- opening move: the ad plays the prepared 4-match itself (costs no move); a faster player cancels it
  var opening = null;
  function cancelOpening(){ if(opening){ clearTimeout(opening); opening = null; } }
  if(P.intro){
    field.addEventListener("pointerdown", cancelOpening, true); field.addEventListener("click", cancelOpening, true);
    opening = setTimeout(function(){ opening = null; var m = bestMove(); if(m && !busy && !over){ doSwap(m.a, m.b, true); } }, 700);
  }
  window.__ad = {
    size: N,
    kinds: function(){ return grid.map(function(row){ return row.map(function(c){ return c.k; }); }); },
    boosters: function(){ var o = []; grid.forEach(function(row){ row.forEach(function(c){ if(c && c.b){ o.push({ r: c.r, c: c.c, b: c.b, k: c.k }); } }); }); return o; },
    setKinds: function(m){ for(var r = 0; r < N; r++){ for(var c = 0; c < N; c++){ if(grid[r][c].crate){ continue; } var t = grid[r][c]; t.k = m[r][c] % KN; t.b = null; t.target = null; paint(t); } } },
    setBooster: function(r, c, b){ var t = grid[r] && grid[r][c]; if(t && !t.crate){ t.b = b; paint(t); } },
    bestMove: function(){ var m = bestMove(); return m ? { a: [m.a.r, m.a.c], b: [m.b.r, m.b.c], w: m.w } : null; },
    tap: function(r, c){ grid[r][c].el.click(); },
    iceLeft: function(){ return iceLeft; }, iceAt: function(r, c){ return !!ice[r + "," + c]; },
    cratesLeft: function(){ return cratesLeft; }, crateAt: function(r, c){ return (grid[r] && grid[r][c] && grid[r][c].crate) ? grid[r][c].crate : 0; },
    won: won, score: function(){ return score; }, moves: function(){ return moves; }, busy: function(){ return busy; },
    rect: function(r, c){ var b = grid[r][c].el.getBoundingClientRect(); return { x: b.left + b.width / 2, y: b.top + b.height / 2 }; }
  };
  if(window.Juice){ Juice.hint(function(){
    if(over || busy){ return null; }
    var m = bestMove();
    return m ? { kind: 'drag', from: m.a.el, to: m.b.el, glow: true } : null;
  }); }
})();

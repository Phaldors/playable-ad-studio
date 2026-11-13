(function(){
  var cfg = JSON.parse(document.getElementById("ad-config").textContent);
  var P = cfg.params, N = 5, KN = P.kinds.length;
  var field = document.getElementById("field"), scoreEl = document.getElementById("score"), hookEl = document.getElementById("hook");
  document.getElementById("title").textContent = cfg.texts.title;
  hookEl.textContent = cfg.texts.hook;
  var cta = document.getElementById("cta"); cta.textContent = cfg.texts.cta;
  var seed = cfg.seed >>> 0;
  function rnd(){ seed = (seed + 0x6D2B79F5) >>> 0; var t = seed; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }
  var fw = field.clientWidth, fh = field.clientHeight, s = Math.floor(Math.min((fw - 24) / N, (fh - 24) / N)), ox = (fw - s * N) / 2, oy = (fh - s * N) / 2;
  var grid = [], sel = null, busy = false, score = 0, moves = P.moves, over = false;
  var drag = null, dragAt = 0;   // kaydırarak takas: basılan taş + son kaydırma zamanı
  field.style.touchAction = "none";   // kaydırırken sayfa kaymasın
  var ice = {}, iceLeft = 0;   // buzlu (donmuş) kareler: üstündeki taş eşleşince kırılır; hedef: tüm buz + puan

  var JEWEL = (Art.chunky || Art.isJelly) ? ['#ff5a7a', '#3ec6f5', '#6edc82', '#ffc93c', '#b48cff'] : ['#e0245e', '#2f7bff', '#1fbf6e', '#ffb81c', '#a855f7'];
  var GEM = JEWEL;
  var USEP = Assets.count('tile') >= KN;
  var GEMS = !USEP && P.kinds.every(function(k){ return /^[\u{1F7E0}-\u{1F7EB}\u{1F534}\u{1F535}\u26AA\u26AB]/u.test(k); });  // renk-daire emojileri: çizilmiş mücevher; diğer emojiler: jöle taş + emoji (tema korunur)
  var BST = {
    row: '<path d="M4 50 L24 30 V43 H76 V30 L96 50 L76 70 V57 H24 V70Z"/>',
    col: '<path d="M50 4 L70 24 H57 V76 H70 L50 96 L30 76 H43 V24 H30Z"/>',
    bomb: '<circle cx="50" cy="50" r="17"/><path d="M50 8V26M50 74V92M8 50H26M74 50H92M20 20L33 33M67 67L80 80M80 20L67 33M33 67L20 80" stroke-width="9" stroke-linecap="round"/>',
    color: '<path d="M50 6 L61 38 L95 38 L67 58 L78 92 L50 71 L22 92 L33 58 L5 38 L39 38Z"/>'
  };
  function decorate(c){
    var o = c.el.querySelector(".bst"); if(o){ o.parentNode.removeChild(o); }
    if(!c.b){ return; }
    var d = document.createElement("div"); d.className = "bst " + c.b;
    d.innerHTML = '<svg viewBox="0 0 100 100" width="100%" height="100%" fill="#fff" stroke="rgba(20,20,40,.55)" stroke-width="5" stroke-linejoin="round">' + BST[c.b] + '</svg>';
    c.el.appendChild(d);
  }
  function paint(c){
    paint0(c); decorate(c);
  }
  function paint0(c){
    if(GEMS){ c.el.innerHTML = Art.gem(c.k, JEWEL[c.k % 5], (s - 4) * 0.9); c.el.style.display = "flex"; c.el.style.alignItems = "center"; c.el.style.justifyContent = "center"; return; }
    if(USEP){ c.el.firstChild.innerHTML = Assets.img(Assets.pick('tile', c.k)); } else { c.el.firstChild.innerHTML = Icons.html(P.kinds[c.k], c.k); } Art.jelly(c.el, USEP ? '#f2ead8' : GEM[c.k % GEM.length]);   // paket görseli kendi rengini taşır: nötr krem plaka (renk çatışması olmasın)
  }
  function mk(k){
    var el = document.createElement("div"); el.className = "tile" + (GEMS ? " gemtile" : "") + (USEP ? " ptile" : ""); el.style.width = el.style.height = (s - 4) + "px";
    if(!GEMS){ var gi = document.createElement("span"); gi.className = "gi"; gi.style.fontSize = s * 0.42 + "px"; el.appendChild(gi); }
    var c = { k: k, el: el, r: 0, c: 0 };
    paint(c);
    el.addEventListener("click", function(){ if(Date.now() - dragAt < 450){ return; } tap(c); });   // kaydırma sonrası gelen sahte click'i yut
    el.addEventListener("pointerdown", function(e){ if(busy || over || (e.button || 0) > 0){ return; } drag = { c: c, x: e.clientX, y: e.clientY }; try{ el.setPointerCapture(e.pointerId); }catch(_){} });
    el.addEventListener("pointermove", function(e){
      if(!drag || drag.c !== c){ return; }
      var dx = e.clientX - drag.x, dy = e.clientY - drag.y, ax = Math.abs(dx), ay = Math.abs(dy);
      if(Math.max(ax, ay) < s * 0.3){ return; }   // eşik: taşın ~üçte biri
      drag = null; dragAt = Date.now();
      if(busy || over){ return; }
      var r2 = c.r + (ay > ax ? (dy > 0 ? 1 : -1) : 0), c2 = c.c + (ay > ax ? 0 : (dx > 0 ? 1 : -1));
      if(r2 < 0 || r2 >= N || c2 < 0 || c2 >= N || !grid[r2][c2]){ return; }   // tahta kenarı: hamle yok
      if(sel){ sel.el.classList.remove("sel"); sel = null; }
      doSwap(c, grid[r2][c2]);
    });
    el.addEventListener("pointerup", function(){ drag = null; });
    el.addEventListener("pointercancel", function(){ drag = null; });
    field.appendChild(el); return c;
  }
  function place(c, r, col, animate){
    c.r = r; c.c = col;
    if(!animate){ c.el.style.transition = "none"; }
    c.el.style.left = (ox + col * s + 2) + "px"; c.el.style.top = (oy + r * s + 2) + "px";
    if(!animate){ void c.el.offsetWidth; c.el.style.transition = ""; }
  }
  function kindAt(r, c){ return grid[r] && grid[r][c] ? grid[r][c].k : -1; }
  function fillInitial(){
    for(var r = 0; r < N; r++){ grid[r] = []; for(var c = 0; c < N; c++){
      var k, tries = 0;
      do { k = Math.floor(rnd() * KN); tries++; }
      while(tries < 30 && ((c >= 2 && kindAt(r, c - 1) === k && kindAt(r, c - 2) === k) || (r >= 2 && kindAt(r - 1, c) === k && kindAt(r - 2, c) === k)));
      var cell = mk(k); grid[r][c] = cell; place(cell, r, c, false);
    } }
  }
  function runs(){   // tüm 3+ dizileri: [{cells, dir:'h'|'v'}]
    var out = [];
    for(var r = 0; r < N; r++){ var run = 1; for(var c = 1; c <= N; c++){
      if(c < N && grid[r][c].k === grid[r][c - 1].k){ run++; } else { if(run >= 3){ var cs = []; for(var q = c - run; q < c; q++){ cs.push(grid[r][q]); } out.push({ cells: cs, dir: 'h' }); } run = 1; } } }
    for(var c2 = 0; c2 < N; c2++){ var run2 = 1; for(var r2 = 1; r2 <= N; r2++){
      if(r2 < N && grid[r2][c2].k === grid[r2 - 1][c2].k){ run2++; } else { if(run2 >= 3){ var cs2 = []; for(var q2 = r2 - run2; q2 < r2; q2++){ cs2.push(grid[q2][c2]); } out.push({ cells: cs2, dir: 'v' }); } run2 = 1; } } }
    return out;
  }
  function matches(){
    var set = [], seen = {};
    runs().forEach(function(rn){ rn.cells.forEach(function(cell){ if(!seen[cell.r + "," + cell.c]){ seen[cell.r + "," + cell.c] = 1; set.push(cell); } }); });
    return set;
  }
  function expand(set, forced){   // güçlendirici zincirleri: satır/sütun/3x3/renk patlaması
    var seen = {}, out = [], q = [];
    function add(c){ if(!c){ return; } var key = c.r + "," + c.c; if(seen[key]){ return; } seen[key] = 1; out.push(c); q.push(c); }
    set.forEach(add); (forced || []).forEach(add);
    while(q.length){
      var c = q.shift(); if(!c.b){ continue; }
      var i, j;
      if(c.b === "row"){ for(i = 0; i < N; i++){ add(grid[c.r][i]); } }
      else if(c.b === "col"){ for(i = 0; i < N; i++){ add(grid[i][c.c]); } }
      else if(c.b === "bomb"){ for(i = c.r - 1; i <= c.r + 1; i++){ for(j = c.c - 1; j <= c.c + 1; j++){ if(i >= 0 && j >= 0 && i < N && j < N){ add(grid[i][j]); } } } }
      else if(c.b === "color"){ var tk = c.target != null ? c.target : c.k; for(i = 0; i < N; i++){ for(j = 0; j < N; j++){ if(tk < 0 || (grid[i][j] && grid[i][j].k === tk)){ add(grid[i][j]); } } } }
    }
    return out;
  }
  function swapCells(a, b){
    var ar = a.r, ac = a.c, br = b.r, bc = b.c;
    grid[ar][ac] = b; grid[br][bc] = a; place(a, br, bc, true); place(b, ar, ac, true);
  }
  function hasMove(){
    for(var br = 0; br < N; br++){ for(var bc = 0; bc < N; bc++){ if(grid[br][bc] && grid[br][bc].b){ return true; } } }   // güçlendirici her zaman oynanabilir hamledir
    for(var r = 0; r < N; r++){ for(var c = 0; c < N; c++){
      var dirs = [[0, 1], [1, 0]];
      for(var d = 0; d < 2; d++){
        var r2 = r + dirs[d][0], c2 = c + dirs[d][1]; if(r2 >= N || c2 >= N){ continue; }
        var t = grid[r][c].k; grid[r][c].k = grid[r2][c2].k; grid[r2][c2].k = t;
        var ok = matches().length > 0;
        t = grid[r][c].k; grid[r][c].k = grid[r2][c2].k; grid[r2][c2].k = t;
        if(ok){ return true; }
      }
    } }
    return false;
  }
  function recolor(){  // hamle kalmadıysa tahtayı karıştır (eşleşme olmadan)
    for(var guard = 0; guard < 50; guard++){
      for(var r = 0; r < N; r++){ for(var c = 0; c < N; c++){ grid[r][c].k = Math.floor(rnd() * KN); } }
      if(matches().length === 0 && hasMove()){ break; }
    }
    for(var r3 = 0; r3 < N; r3++){ for(var c3 = 0; c3 < N; c3++){ paint(grid[r3][c3]); } }
  }
  function hud(){ scoreEl.textContent = score + " / " + P.goal + "  ·  " + moves + " ⟲" + (iceLeft ? "  ·  " + I18n.t("ice") + " " + iceLeft : ""); }
  function won(){ return score >= P.goal && iceLeft === 0; }
  function finish(){
    if(won()){ over = true; hookEl.textContent = cfg.texts.win; cta.classList.add("pulse"); }
    else if(moves <= 0){ over = true; Art.lose("Out of moves!"); }
  }
  function resolve(sw){
    var m = matches(), forced = sw ? sw.forced : [];
    if(!m.length && !forced.length){ busy = false; if(!hasMove() && !over){ recolor(); } finish(); return; }
    var rs = runs(), made = {};
    function key(c){ return c.r + "," + c.c; }
    function pickCell(cells){ if(sw){ if(cells.indexOf(sw.a) >= 0){ return sw.a; } if(cells.indexOf(sw.b) >= 0){ return sw.b; } } return cells[Math.floor(cells.length / 2)]; }
    if(P.boosters !== false){
      rs.forEach(function(rn){ if(rn.cells.length >= 4){ var c = pickCell(rn.cells); if(!c.b && !made[key(c)]){ made[key(c)] = { c: c, b: rn.cells.length >= 5 ? "color" : (rn.dir === 'h' ? "col" : "row") }; } } });
      rs.forEach(function(h){ if(h.dir !== 'h'){ return; } rs.forEach(function(v){ if(v.dir !== 'v'){ return; } h.cells.forEach(function(c){ if(v.cells.indexOf(c) >= 0 && !c.b && !made[key(c)]){ made[key(c)] = { c: c, b: "bomb" }; } }); }); });
    }
    var out = expand(m, forced), gone = out.filter(function(c){ return !made[key(c)]; });
    score += out.length * 10;
    gone.concat(Object.keys(made).map(function(k){ return made[k].c; })).forEach(function(c){ if(ice[key(c)]){ var e = ice[key(c)]; delete ice[key(c)]; iceLeft--; score += 20; e.classList.add("off"); setTimeout(function(){ if(e.parentNode){ e.parentNode.removeChild(e); } }, 350); var pi = Art.at(c.el); Art.burst(pi.x, pi.y, { colors: ["#bfe9ff", "#ffffff", "#7fd0ff"], count: 8, size: 3, ring: s * 0.4, speed: 150 }); } });
    hud(); Sound.play(out.length >= 6 ? "combo" : (out.length >= 4 ? "match" : "pop"));
    Object.keys(made).forEach(function(k){ var mk_ = made[k]; mk_.c.b = mk_.b; mk_.c.target = null; decorate(mk_.c); mk_.c.el.classList.add("born"); setTimeout(function(){ mk_.c.el.classList.remove("born"); }, 500); });
    gone.forEach(function(cell){ cell.el.classList.add("pop"); var p = Art.at(cell.el); Art.burst(p.x, p.y, { colors: [GEM[cell.k % GEM.length], "#ffffff", Art.shade(GEM[cell.k % GEM.length], 0.2)], count: (cell.b ? 14 : 9) + (out.length >= 5 ? 5 : 0), size: 4, ring: s * 0.5, speed: cell.b ? 240 : 170, flavor: true }); });
    if(out.length >= 4){ var q0 = Art.at(gone.length ? gone[0].el : out[0].el); Art.text(q0.x, q0.y - 10, "+" + out.length * 10, "#ffffff", 26); }
    if(window.Juice){ var big = Object.keys(made).length > 0 || forced.length > 0; if(big){ Juice.say('Amazing!', 34); Juice.impact(out.length); } else if(out.length >= 5){ Juice.say('Awesome!', 32); } }   // boosters and 5+ matches get their own praise and a short screen shake
    setTimeout(function(){
      gone.forEach(function(cell){ if(cell.el.parentNode){ cell.el.parentNode.removeChild(cell.el); } grid[cell.r][cell.c] = null; });
      for(var c = 0; c < N; c++){
        var stack = []; for(var r = N - 1; r >= 0; r--){ if(grid[r][c]){ stack.push(grid[r][c]); } }
        var missing = N - stack.length, rr = N - 1;
        stack.forEach(function(cell){ grid[rr][c] = cell; place(cell, rr, c, true); rr--; });
        for(var q = 0; q < missing; q++){
          var nc = mk(Math.floor(rnd() * KN)); place(nc, -1 - q, c, false); void nc.el.offsetWidth;
          grid[rr][c] = nc; place(nc, rr, c, true); rr--;
        }
      }
      setTimeout(resolve, 320);
    }, 230);
  }
  function tap(cell){
    if(busy || over){ return; }
    if(!sel){ sel = cell; cell.el.classList.add("sel"); Sound.play("tap"); return; }
    if(sel === cell){ cell.el.classList.remove("sel"); sel = null; return; }
    var adj = Math.abs(sel.r - cell.r) + Math.abs(sel.c - cell.c) === 1;
    if(!adj){ sel.el.classList.remove("sel"); sel = cell; cell.el.classList.add("sel"); return; }
    var a = sel; sel = null; a.el.classList.remove("sel");
    doSwap(a, cell);
  }
  function doSwap(a, b){
    busy = true; Sound.play("whoosh");
    swapCells(a, b);
    setTimeout(function(){
      var forced = [];
      if(P.boosters !== false && (a.b || b.b)){
        if(a.b === "color" || b.b === "color"){ var cb = a.b === "color" ? a : b, ot = cb === a ? b : a; cb.target = ot.b === "color" ? -1 : ot.k; }
        if(a.b){ forced.push(a); } if(b.b){ forced.push(b); }
      }
      if(matches().length || forced.length){ moves--; hud(); resolve({ a: a, b: b, forced: forced }); }
      else { Sound.play("error"); swapCells(a, b); setTimeout(function(){ busy = false; }, 230); }  // geçersiz hamle: geri al, hamle harcanmaz
    }, 230);
  }
  (function(){ var b = document.createElement("div"); b.className = "board"; b.style.left = (ox - 8) + "px"; b.style.top = (oy - 8) + "px"; b.style.width = (s * N + 16 - 6) + "px"; b.style.height = (s * N + 16 - 6) + "px"; field.appendChild(b);
    for(var r = 0; r < N; r++){ for(var c = 0; c < N; c++){ var ce = document.createElement("div"); ce.className = "cell"; ce.style.left = (ox + c * s + 3) + "px"; ce.style.top = (oy + r * s + 3) + "px"; ce.style.width = ce.style.height = (s - 6) + "px"; field.appendChild(ce); } } })();
  fillInitial();
  (function(){   // buz: tohumdan rastgele, dağınık kareler (aynı kare iki kez seçilmez)
    var want = Math.min(P.ice || 0, N * N), pool = [];
    for(var r = 0; r < N; r++){ for(var c = 0; c < N; c++){ pool.push([r, c]); } }
    for(var i = 0; i < want; i++){
      var j = Math.floor(rnd() * pool.length), rc = pool.splice(j, 1)[0], e = document.createElement("div"); e.className = "ice";
      e.style.left = (ox + rc[1] * s + 3) + "px"; e.style.top = (oy + rc[0] * s + 3) + "px"; e.style.width = e.style.height = (s - 6) + "px";
      field.appendChild(e); ice[rc[0] + "," + rc[1]] = e; iceLeft++;
    }
  })();
  for(var g = 0; g < 50 && !hasMove(); g++){ recolor(); }
  hud();
  window.__ad = {
    kinds: function(){ return grid.map(function(row){ return row.map(function(c){ return c.k; }); }); },
    boosters: function(){ var o = []; grid.forEach(function(row){ row.forEach(function(c){ if(c && c.b){ o.push({ r: c.r, c: c.c, b: c.b, k: c.k }); } }); }); return o; },
    setKinds: function(m){ for(var r = 0; r < N; r++){ for(var c = 0; c < N; c++){ var t = grid[r][c]; t.k = m[r][c] % KN; t.b = null; t.target = null; paint(t); } } },
    tap: function(r, c){ grid[r][c].el.click(); },
    iceLeft: function(){ return iceLeft; }, iceAt: function(r, c){ return !!ice[r + "," + c]; }, won: won,
    score: function(){ return score; }, moves: function(){ return moves; }, busy: function(){ return busy; },
    rect: function(r, c){ var b = grid[r][c].el.getBoundingClientRect(); return { x: b.left + b.width / 2, y: b.top + b.height / 2 }; }
  };
  if(window.Juice){ Juice.hint(function(){
    if(over || busy){ return null; }
    for(var br = 0; br < N; br++){ for(var bc = 0; bc < N; bc++){ if(grid[br][bc] && grid[br][bc].b){ var nb = grid[br][bc + 1] || grid[br + 1] && grid[br + 1][bc] || grid[br][bc - 1]; if(nb){ return { kind: 'drag', from: grid[br][bc].el, to: nb.el, glow: true }; } } } }
    function K(r, c){ return kindAt(r, c); }
    function line(r, c, k){ var a = 1, i; for(i = c - 1; i >= 0 && K(r, i) === k; i--){ a++; } for(i = c + 1; i < N && K(r, i) === k; i++){ a++; } var b = 1; for(i = r - 1; i >= 0 && K(i, c) === k; i--){ b++; } for(i = r + 1; i < N && K(i, c) === k; i++){ b++; } return a >= 3 || b >= 3; }
    for(var r = 0; r < N; r++){ for(var c = 0; c < N; c++){ var ds = [[0, 1], [1, 0]]; for(var q = 0; q < 2; q++){ var r2 = r + ds[q][0], c2 = c + ds[q][1]; if(r2 >= N || c2 >= N || !grid[r][c] || !grid[r2][c2]){ continue; }
      var a1 = grid[r][c], b1 = grid[r2][c2], ka = a1.k, kb = b1.k; a1.k = kb; b1.k = ka; var ok = line(r, c, kb) || line(r2, c2, ka); a1.k = ka; b1.k = kb;
      if(ok){ return { kind: 'drag', from: a1.el, to: b1.el, glow: true }; } } } }
    return null;
  }); }
})();

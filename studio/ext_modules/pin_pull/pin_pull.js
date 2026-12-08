(function(){
  var cfg = JSON.parse(document.getElementById('ad-config').textContent), P = cfg.params;
  var field = document.getElementById('field'), scoreEl = document.getElementById('score'), hookEl = document.getElementById('hook'), cta = document.getElementById('cta');
  document.getElementById('title').textContent = cfg.texts.title; hookEl.textContent = cfg.texts.hook; cta.textContent = cfg.texts.cta;
  var seed = cfg.seed >>> 0;
  function rnd(){ seed = (seed + 0x6D2B79F5) >>> 0; var t = seed; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }
  var N = P.chambers;

  // ---- rules: when pin is pulled, room contents (list) pass through OPEN bases and pile up at the first CLOSED base; if all are open, it reaches the hero.
  // c = gold (+1), i = ice (shield +1), f = fire (extinguishes if shield exists, otherwise hero dies). Like a stack: the content that falls into a room LAST reaches the hero FIRST (LIFO).
  function clone(s){ return { piles: s.piles.map(function(p){ return p.slice(); }), pulled: s.pulled.slice(), shield: s.shield, cashed: s.cashed, dead: s.dead }; }
  function pull(s, i){
    var items = s.piles[i]; s.piles[i] = []; s.pulled[i] = true;
    if(!items.length){ return { to: -1, items: [] }; }
    var j = i + 1; while(j < N && s.pulled[j]){ j++; }
    if(j >= N){ for(var k = items.length - 1; k >= 0 && !s.dead; k--){ var it = items[k]; if(it === 'c'){ s.cashed++; } else if(it === 'i'){ s.shield++; } else if(s.shield > 0){ s.shield--; } else { s.dead = true; } } return { to: N, items: items }; }
    s.piles[j] = s.piles[j].concat(items); return { to: j, items: items };
  }
  function countCoins(s){ var n = 0; s.piles.forEach(function(p){ p.forEach(function(x){ if(x === 'c'){ n++; } }); }); return n; }
  function solve(s0, TOT){
    var seen = {};
    function dfs(s){
      if(s.dead){ return null; } if(s.cashed >= TOT){ return []; }
      var k = s.pulled.map(Number).join('') + '|' + s.piles.map(function(p){ return p.join(''); }).join(',') + '|' + s.shield + '|' + s.cashed; if(seen[k]){ return null; } seen[k] = 1;
      for(var i = 0; i < N; i++){ if(s.pulled[i]){ continue; } var t = clone(s); pull(t, i); var r = dfs(t); if(r){ return [i].concat(r); } }
      return null;
    }
    return dfs(clone(s0));
  }
  function wins(s0, order, TOT){ var s = clone(s0); for(var k = 0; k < order.length; k++){ if(!s.pulled[order[k]]){ pull(s, order[k]); } if(s.dead){ return false; } } return !s.dead && s.cashed >= TOT; }
  function randWin(s0, TOT){ var w = 0, R = 90; for(var t = 0; t < R; t++){ var order = [], i; for(i = 0; i < N; i++){ order.push(i); } for(i = N - 1; i > 0; i--){ var j = Math.floor(rnd() * (i + 1)), tmp = order[i]; order[i] = order[j]; order[j] = tmp; } if(wins(s0, order, TOT)){ w++; } } return w / R; }
  function gen(){
    var best = null, bestScore = 9, seq = [], i; for(i = 0; i < N; i++){ seq.push(i); }
    for(var a = 0; a < 500; a++){
      var s = { piles: [], pulled: [], shield: 0, cashed: 0, dead: false }; for(i = 0; i < N; i++){ s.piles.push([]); s.pulled.push(false); }
      var items = []; for(i = 0; i < P.coin_rooms; i++){ items.push('c'); } for(i = 0; i < P.hazards; i++){ items.push('f'); items.push('i'); }
      for(i = items.length - 1; i > 0; i--){ var j = Math.floor(rnd() * (i + 1)), tmp = items[i]; items[i] = items[j]; items[j] = tmp; }
      items.forEach(function(it){ var opts = []; for(var r2 = 0; r2 < N; r2++){ if(s.piles[r2].length < 2){ opts.push(r2); } } s.piles[opts[Math.floor(rnd() * opts.length)]].push(it); });
      var TOT = countCoins(s), sol = solve(s, TOT); if(!sol){ continue; }
      if(wins(s, seq, TOT) || wins(s, seq.slice().reverse(), TOT)){ continue; }          // "top-to-bottom" or "bottom-to-top" dragging should not result in a win
      var w = randWin(s, TOT), score = Math.abs(w - 0.22) + (sol.length < 3 ? 0.2 : 0);     // random player win chance ~22%: real puzzle
      s.TOT = TOT; s.sol = sol; if(score < bestScore){ best = s; bestScore = score; } if(w >= 0.08 && w <= 0.4 && sol.length >= 3){ return s; }
    }
    return best;
  }
  var S = gen(), TOT = S.TOT, busy = false, over = false, forgiven = false;   // first wrong move is forgiven (undone)

  // ---- layout
  var fw = field.clientWidth, fh = field.clientHeight, heroH = Math.min(fh * 0.2, fw * 0.3), tubeH = fh - heroH - 6, rowH = tubeH / N, tubeW = Math.min(fw * 0.7, 300);
  var tube = document.createElement('div'); tube.className = 'pp-tube'; tube.style.cssText = 'left:' + ((fw - tubeW) / 2) + 'px;top:0;width:' + tubeW + 'px;height:' + tubeH + 'px';
  field.appendChild(tube);
  var rows = [], pins = [];
  for(var i = 0; i < N; i++){
    var r = document.createElement('div'); r.className = 'pp-room'; r.style.cssText = 'top:' + (i * rowH) + 'px;height:' + rowH + 'px'; r.innerHTML = '<div class="pp-fill"></div>'; tube.appendChild(r); rows.push(r);
    var pn = document.createElement('div'); pn.className = 'pp-pin'; pn.style.cssText = 'top:' + ((i + 1) * rowH - 7) + 'px;height:14px;width:' + (tubeW + 46) + 'px'; pn.innerHTML = '<span class="pp-bar"></span><span class="pp-ring"></span>';
    (function(k){ pn.addEventListener('click', function(){ tap(k); }); r.addEventListener('click', function(){ tap(k); }); })(i); tube.appendChild(pn); pins.push(pn);
  }
  var hero = document.createElement('div'); hero.className = 'pp-hero'; hero.style.cssText = 'left:' + ((fw - heroH) / 2) + 'px;top:' + (tubeH + 6) + 'px;width:' + heroH + 'px;height:' + heroH + 'px'; field.appendChild(hero);
  var badge = document.createElement('div'); badge.className = 'pp-shield'; badge.style.cssText = 'left:' + ((fw + heroH) / 2 - 6) + 'px;top:' + (tubeH + 10) + 'px'; field.appendChild(badge);
  var heroName = (window.Assets && Assets.has('character')) ? 'pack' : ((cfg.character && cfg.character !== 'none' && cfg.character !== 'pack') ? cfg.character : 'blob');
  function setHero(m){ if(window.Chars){ hero.innerHTML = Chars.svg(heroName, m, '100%', false); } }
  function ico(it, sz){
    var h = '';
    if(window.Assets){
      if(it === 'c' && Assets.has('item')){ h = Assets.img(Assets.pick('item', 0)); }
      else if(it === 'f' && Assets.has('hazard')){ h = Assets.img(Assets.pick('hazard', 0)); }
      else if(it !== 'c' && it !== 'f' && Assets.has('item')){ h = Assets.img(Assets.pick('item', 1)); }
    }
    if(!h){ var e = it === 'c' ? P.coin : (it === 'f' ? P.danger : P.helper); h = Icons.html(e, it === 'c' ? 0 : (it === 'f' ? 1 : 2)); }
    return '<span class="pp-ic" style="width:' + sz + 'px;height:' + sz + 'px">' + h + '</span>';
  }
  function itemsHtml(list, sz){ return list.slice().reverse().map(function(it){ return ico(it, sz); }).join(''); }
  function draw(){
    for(var i = 0; i < N; i++){ var n = S.piles[i].length, sz = Math.min(rowH * 0.62, 38, (tubeW - 20) / Math.max(1, n) * 0.95); rows[i].firstChild.innerHTML = itemsHtml(S.piles[i], sz); rows[i].classList.toggle('open', S.pulled[i]); pins[i].classList.toggle('out', S.pulled[i]); }
    badge.innerHTML = S.shield > 0 ? ico('i', 22) + '<b>' + S.shield + '</b>' : ''; scoreEl.textContent = S.cashed + ' / ' + TOT;
  }
  function tap(i){
    if(busy || over || S.pulled[i]){ return; }
    busy = true; Sound.play('snap'); var before = clone(S), res = pull(S, i), tr = Art.at(rows[i]);
    pins[i].classList.add('out');
    if(res.to === -1){ draw(); busy = false; if(!S.dead && !solve(S, TOT) && S.cashed < TOT){ stuck(before); } return; }
    var gh = document.createElement('div'); gh.className = 'pp-ghost'; var sz = Math.min(rowH * 0.62, 38); gh.innerHTML = itemsHtml(res.items, sz);
    gh.style.left = (tr.x - 20) + 'px'; gh.style.top = (tr.y - 20) + 'px'; document.body.appendChild(gh);
    var targetEl = res.to >= N ? hero : rows[res.to], tq = Art.at(targetEl); void gh.offsetWidth;
    gh.style.transform = 'translate(' + (tq.x - tr.x) + 'px,' + (tq.y - tr.y) + 'px)'; Sound.play('whoosh'); rows[i].firstChild.innerHTML = '';
    setTimeout(function(){
      if(gh.parentNode){ gh.parentNode.removeChild(gh); }
      var q = Art.at(targetEl), doomed = S.dead || (S.cashed < TOT && !solve(S, TOT));
      if(!forgiven && doomed){ forgiven = true; S = before; Sound.play('error'); Art.burst(q.x, q.y, { colors: ['#ff6a2b', '#ffd23f'], count: 10, size: 5, ring: q.w * 0.5 }); Art.text(q.x, q.y - 10, 'Oops! Try another pin', '#ffd0a0', 24); draw(); busy = false; return; }
      if(res.to >= N){
        var hadFire = res.items.indexOf('f') >= 0;
        if(S.dead){ Art.burst(q.x, q.y, { colors: ['#ff6a2b', '#ffd23f', '#ffffff'], count: 20, size: 6, ring: q.w }); Sound.play('bomb'); over = true; setHero('sad'); draw(); Art.lose('The hero got burned!'); busy = false; return; }
        if(res.items.indexOf('c') >= 0){ Art.burst(q.x, q.y, { colors: ['#ffd23f', '#fff3a0', '#ffffff'], count: 16, size: 5, ring: q.w * 0.8 }); Art.text(q.x, q.y - q.h * 0.4, '+' + res.items.filter(function(x){ return x === 'c'; }).length, '#ffe066', 28); Sound.play('coin'); }
        else if(hadFire){ Art.burst(q.x, q.y, { colors: ['#bfe9ff', '#ffffff'], count: 14, size: 5, ring: q.w * 0.7 }); Art.text(q.x, q.y - q.h * 0.4, 'Put out!', '#bfe9ff', 26); Sound.play('pop'); }
        else { Sound.play('match'); Art.text(q.x, q.y - q.h * 0.4, 'Shield!', '#bfe9ff', 24); }
        setHero('happy'); setTimeout(function(){ if(!over){ setHero('idle'); } }, 700);
      } else { Sound.play('tap'); }
      draw();
      if(S.cashed >= TOT){ over = true; hookEl.textContent = cfg.texts.win; setHero('happy'); cta.classList.add('pulse'); }
      else if(doomed){ over = true; setHero('sad'); Art.lose('No way out!'); }
      busy = false;
    }, 460);
  }
  function stuck(before){ if(!forgiven){ forgiven = true; S = before; draw(); Art.text(innerWidth / 2, innerHeight * 0.4, 'Oops! Try another pin', '#ffd0a0', 24); return; } over = true; Art.lose('No way out!'); }
  setHero('idle'); draw();
  if(window.Juice){ Juice.hint(function(){ if(busy || over){ return null; } var sol = solve(clone(S), TOT); if(!sol || !sol.length){ return null; } return { from: pins[sol[0]].querySelector('.pp-ring') }; }); }
  window.__ad = { n: N, tap: tap, state: function(){ return JSON.parse(JSON.stringify(S)); }, solution: function(){ return S.sol.slice(); }, rect: function(i){ var r = pins[i].getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; }, solved: function(){ return S.cashed >= TOT; }, over: function(){ return over; },
    trivial: function(){ var a = []; for(var k = 0; k < N; k++){ a.push(k); } var s0 = { piles: S.piles, pulled: S.pulled, shield: S.shield, cashed: 0, dead: false }; return [wins(s0, a, TOT), wins(s0, a.slice().reverse(), TOT)]; } };
})();

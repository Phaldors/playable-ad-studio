(function(){
  var cfg = JSON.parse(document.getElementById('ad-config').textContent);
  var P = cfg.params, K = cfg.difficulty;
  var field = document.getElementById('field'), scoreEl = document.getElementById('score'), hookEl = document.getElementById('hook');
  document.getElementById('title').textContent = cfg.texts.title;
  hookEl.textContent = cfg.texts.hook;
  var cta = document.getElementById('cta'); cta.textContent = cfg.texts.cta;
  var seed = cfg.seed >>> 0;
  function rnd(){ seed = (seed + 0x6D2B79F5) >>> 0; var t = seed; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }
  var ACC = getComputedStyle(document.documentElement).getPropertyValue('--accent').trim();
  var score = 0, started = false, t0 = 0, lastSpawn = 0, won = false, over = false, targets = [], lives = P.lives || 3, moving = false;
  var vmin0 = Math.min(innerWidth, innerHeight) / 100, DRIFT = (P.drift || 0) * vmin0;   // drift: vmin/s movement speed
  var lv = null;
  if((P.bombs || 0) > 0){ lv = document.createElement('div'); lv.className = 'ts-lives'; document.getElementById('hud').appendChild(lv); }
  function hearts(){ if(!lv){ return; } var h = ''; for(var i = 0; i < (P.lives || 3); i++){ h += '<svg viewBox="0 0 24 24" class="ts-h' + (i < lives ? '' : ' off') + '"><path d="M12 21s-7-4.6-9.3-9.1C1.1 8.5 3 5 6.3 5c2 0 3.2 1 3.9 2.2h3.6C14.5 6 15.7 5 17.7 5 21 5 22.9 8.5 21.3 11.9 19 16.4 12 21 12 21z" fill="#ff4b6e" stroke="#7a1030" stroke-width="1.6" stroke-linejoin="round"/></svg>'; } lv.innerHTML = h; }

  function params(sec){
    var a = K[0], b = K[K.length - 1];
    for(var i = 0; i < K.length - 1; i++){ if(sec >= K[i].t && sec < K[i + 1].t){ a = K[i]; b = K[i + 1]; break; } }
    if(sec >= K[K.length - 1].t){ return K[K.length - 1]; }
    var f = (sec - a.t) / (b.t - a.t);
    return { spawn_ms: a.spawn_ms + (b.spawn_ms - a.spawn_ms) * f, lifetime_ms: a.lifetime_ms + (b.lifetime_ms - a.lifetime_ms) * f,
             size_vmin: a.size_vmin + (b.size_vmin - a.size_vmin) * f };
  }
  function cur(){ return params(started ? (Date.now() - t0) / 1000 : 0); }

  function spawn(plain){
    if(over || targets.length >= 6){ return; }
    var p = cur(), vmin = Math.min(innerWidth, innerHeight) / 100, size = p.size_vmin * vmin;
    var fw = field.clientWidth, fh = field.clientHeight;
    var kind = 'normal';
    if(!plain && ((P.bombs || 0) + (P.golden || 0)) > 0){ var rr = rnd() * 100; kind = rr < (P.bombs || 0) ? 'bomb' : (rr < (P.bombs || 0) + (P.golden || 0) ? 'gold' : 'normal'); }
    var SPR = kind === 'bomb' ? Assets.has('hazard') : Assets.has('item'), el = document.createElement('div'); el.className = 'target spawn' + (SPR ? ' sprite' : '') + (kind !== 'normal' ? ' ' + kind : '');
    if(!SPR){ Art.jelly(el, kind === 'bomb' ? '#3d3d52' : (kind === 'gold' ? '#ffd23c' : ACC)); }
    el.style.width = el.style.height = size + 'px';
    var gi = document.createElement('span'); gi.className = 'gi'; gi.style.fontSize = size * 0.5 + 'px';
    if(kind === 'bomb'){ Assets.set(gi, 'hazard', 0, P.bomb || '\uD83D\uDCA3'); } else if(kind === 'gold'){ Assets.set(gi, 'item', 0, '\u2B50'); } else { var ei = Math.floor(rnd() * P.emojis.length); Assets.set(gi, 'item', ei, P.emojis[ei]); }
    el.appendChild(gi);
    el.style.left = Math.max(0, rnd() * (fw - size)) + 'px'; el.style.top = Math.max(0, rnd() * (fh - size)) + 'px';
    var rec = { el: el, born: Date.now(), life: p.lifetime_ms * (kind === 'gold' ? 0.7 : 1), bomb: kind === 'bomb', gold: kind === 'gold', size: size };
    if(DRIFT > 0){ var ang = rnd() * 6.2832, sp = DRIFT * (0.6 + rnd() * 0.6); rec.vx = Math.cos(ang) * sp; rec.vy = Math.sin(ang) * sp; rec.x = parseFloat(el.style.left); rec.y = parseFloat(el.style.top); }
    el.addEventListener('click', function(){ hit(rec); });
    field.appendChild(el); targets.push(rec); lastSpawn = Date.now();
  }
  function remove(rec){
    var i = targets.indexOf(rec); if(i < 0){ return; } targets.splice(i, 1);
    rec.el.classList.add('pop'); setTimeout(function(){ if(rec.el.parentNode){ rec.el.parentNode.removeChild(rec.el); } }, 220);
  }
  function hit(rec){
    if(over || targets.indexOf(rec) < 0){ return; }
    if(rec.bomb){
      var qb = Art.at(rec.el); Art.burst(qb.x, qb.y, { colors: ['#ff5a3c', '#ffb703', '#444444'], count: 16, size: 5, speed: 260, ring: qb.w * 0.8 }); Sound.play('bomb'); Art.shake(field);
      remove(rec); lives--; hearts();
      if(lives <= 0){ over = true; Art.lose('Boom! Out of lives!'); }
      return;
    }
    var q = Art.at(rec.el); Art.burst(q.x, q.y, { colors: [ACC, Art.shade(ACC, 0.22), '#ffffff'], count: 12, size: 5, ring: q.w * 0.7 }); Art.text(q.x, q.y - 6, rec.gold ? '+3' : '+1', rec.gold ? '#ffd23c' : '#ffffff', rec.gold ? 32 : 24); Sound.play(rec.gold ? 'coin' : 'pop');
    remove(rec); score += rec.gold ? 3 : 1; scoreEl.textContent = score + ' / ' + P.goal;
    if(!started){ started = true; t0 = Date.now(); setInterval(tick, 100);
      targets.forEach(function(r){ r.stay = false; r.born = Date.now(); }); }  // first pending targets are also subject to time (2026-11-04)
    spawn();
    if(!won && score >= P.goal){ won = true; hookEl.textContent = cfg.texts.win; cta.classList.add('pulse'); }
  }
  function tick(){
    var now = Date.now(), p = cur();
    targets.slice().forEach(function(r){ if(!r.stay && now - r.born > r.life){ remove(r); } else if(!r.stay && r.life - (now - r.born) < 420){ r.el.classList.add('warn'); } });
    if(now - lastSpawn >= p.spawn_ms){ spawn(); }
  }
  function drift(now){
    var dt = Math.min((now - (drift.last || now)) / 1000, 0.05); drift.last = now;
    var fw = field.clientWidth, fh = field.clientHeight;
    targets.forEach(function(r){
      if(r.vx === undefined){ return; }
      r.x += r.vx * dt; r.y += r.vy * dt;
      if(r.x < 0){ r.x = 0; r.vx = Math.abs(r.vx); } else if(r.x > fw - r.size){ r.x = fw - r.size; r.vx = -Math.abs(r.vx); }
      if(r.y < 0){ r.y = 0; r.vy = Math.abs(r.vy); } else if(r.y > fh - r.size){ r.y = fh - r.size; r.vy = -Math.abs(r.vy); }
      r.el.style.left = r.x + 'px'; r.el.style.top = r.y + 'px';
    });
    requestAnimationFrame(drift);
  }
  if(DRIFT > 0){ requestAnimationFrame(drift); }
  hearts();
  scoreEl.textContent = '0 / ' + P.goal;
  for(var i = 0; i < 4; i++){ spawn(true); }  // no timer until first touch; waits for targets
  targets.forEach(function(r){ r.stay = true; });
  window.__ad = { lives: function(){ return lives; }, over: function(){ return over; }, score: function(){ return score; }, kinds: function(){ return targets.map(function(r){ return r.bomb ? 'bomb' : (r.gold ? 'gold' : 'normal'); }); },
    tapKind: function(k){ var r = targets.filter(function(t){ return (k === 'bomb' ? t.bomb : (k === 'gold' ? t.gold : (!t.bomb && !t.gold))); })[0]; if(r){ r.el.click(); } return !!r; }, vx: function(){ return targets.map(function(r){ return r.vx || 0; }); } };
  if(window.Juice){ Juice.hint(function(){ var t = targets.filter(function(r){ return !r.bomb; })[0]; return (!won && !over && t) ? { from: t.el } : null; }); }
})();

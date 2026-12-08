(function(){
  var cfg = JSON.parse(document.getElementById('ad-config').textContent);
  var P = cfg.params, K = cfg.difficulty;
  var field = document.getElementById('field'), scoreEl = document.getElementById('score'), hookEl = document.getElementById('hook');
  document.getElementById('title').textContent = cfg.texts.title;
  hookEl.textContent = cfg.texts.hook;
  var cta = document.getElementById('cta'); cta.textContent = cfg.texts.cta;
  var seed = cfg.seed >>> 0;
  function rnd(){ seed = (seed + 0x6D2B79F5) >>> 0; var t = seed; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }
  var vmin = Math.min(innerWidth, innerHeight) / 100;
  var ACC = getComputedStyle(document.documentElement).getPropertyValue('--accent').trim(), CH = cfg.character && cfg.character !== 'none', CHN = (CH && Assets.has('character')) ? 'pack' : cfg.character;
  var bw = P.basket_vmin * vmin, bh = CH ? bw : bw * 0.8;
  var basket = document.createElement('div'); basket.id = 'basket';
  basket.style.width = bw + 'px'; basket.style.height = bh + 'px';
  var bk = document.createElement('div'); bk.className = 'bk'; basket.appendChild(bk);
  function setBk(m, ms){ if(CH){ bk.innerHTML = Chars.svg(CHN, m, '100%', false); if(ms){ setTimeout(function(){ bk.innerHTML = Chars.svg(CHN, 'idle', '100%', false); }, ms); } } }
  if(CH){ setBk('idle'); } else { bk.innerHTML = Icons.html(P.basket, 0); bk.style.fontSize = bw * 0.8 + 'px'; bk.style.lineHeight = bh + 'px'; }
  field.appendChild(basket);
  var bx = field.clientWidth / 2; setBasket(bx);
  function setBasket(x){
    var fw = field.clientWidth; bx = Math.min(Math.max(x, bw / 2), fw - bw / 2);
    basket.style.left = (bx - bw / 2) + 'px';
  }
  var score = 0, started = false, won = false, over = false, items = [], last = 0, t0 = 0, acc = 0, lives = P.lives || 0;
  var lv = null;   // lives > 0: bad object does not reduce score, takes lives; loss when lives run out
  if(lives > 0){ lv = document.createElement('div'); lv.className = 'ct-lives'; document.getElementById('hud').appendChild(lv); }
  function hearts(){ if(!lv){ return; } var h = ''; for(var i = 0; i < (P.lives || 0); i++){ h += '<svg viewBox="0 0 24 24" class="ct-h' + (i < lives ? '' : ' off') + '"><path d="M12 21s-7-4.6-9.3-9.1C1.1 8.5 3 5 6.3 5c2 0 3.2 1 3.9 2.2h3.6C14.5 6 15.7 5 17.7 5 21 5 22.9 8.5 21.3 11.9 19 16.4 12 21 12 21z" fill="#ff4b6e" stroke="#7a1030" stroke-width="1.6" stroke-linejoin="round"/></svg>'; } lv.innerHTML = h; }
  hearts();

  function params(sec){
    for(var i = K.length - 1; i >= 0; i--){
      if(sec >= K[i].t){
        if(i === K.length - 1){ return K[i]; }
        var a = K[i], b = K[i + 1], f = (sec - a.t) / (b.t - a.t);
        return { spawn_ms: a.spawn_ms + (b.spawn_ms - a.spawn_ms) * f, fall_ms: a.fall_ms + (b.fall_ms - a.fall_ms) * f,
                 bad_pct: a.bad_pct + (b.bad_pct - a.bad_pct) * f, size_vmin: a.size_vmin + (b.size_vmin - a.size_vmin) * f };
      }
    }
    return K[0];
  }
  function spawn(p){
    var size = p.size_vmin * vmin, bad = rnd() * 100 < p.bad_pct, list = bad ? P.bad : P.good;
    var gold = !bad && (P.golden || 0) > 0 && rnd() * 100 < P.golden;   // gold star: +3, falls faster
    var el = document.createElement('div'); el.className = 'item' + (gold ? ' gold' : '');
    el.style.width = el.style.height = size + 'px'; el.style.fontSize = size * 0.8 + 'px'; el.style.lineHeight = size + 'px';
    var li = Math.floor(rnd() * list.length); if(gold){ Assets.set(el, 'item', 0, '\u2B50'); } else { Assets.set(el, bad ? 'hazard' : 'item', li, list[li]); }
    var x = rnd() * (field.clientWidth - size); el.style.left = x + 'px';
    var fh = field.clientHeight;
    items.push({ el: el, x: x, y: -size, size: size, bad: bad, gold: gold, vy: (fh + size) / (p.fall_ms / 1000) * (gold ? 1.25 : 1), rot: (rnd() - 0.5) * 40, spin: (rnd() - 0.5) * 180 });
    field.appendChild(el);
  }
  function frame(now){
    if(over){ return; }
    var dt = Math.min((now - last) / 1000, 0.05); last = now;
    var p = params((now - t0) / 1000), fh = field.clientHeight, top = fh - bh;
    acc += dt * 1000; if(acc >= p.spawn_ms){ acc = 0; spawn(p); }
    for(var i = items.length - 1; i >= 0; i--){
      var it = items[i]; it.y += it.vy * dt;
      it.rot += it.spin * dt; it.el.style.transform = 'translateY(' + it.y + 'px) rotate(' + it.rot + 'deg)';
      var overlapX = it.x < bx + bw / 2 && it.x + it.size > bx - bw / 2;
      if(overlapX && it.y + it.size >= top && it.y <= fh){
        var q = Art.at(it.el);
        if(it.bad){ Sound.play('bomb'); Art.shake(field); Art.burst(q.x, q.y, { colors: ['#ff5a3c', '#ffb703', '#444444'], count: 14, size: 5, speed: 260, ring: it.size * 0.9 }); setBk('sad', 600); }
        else { Sound.play('coin'); Art.burst(q.x, q.y, { colors: [ACC, Art.shade(ACC, 0.22), '#ffffff'], count: it.gold ? 16 : 10, size: 4, ring: it.size * 0.7 }); Art.text(q.x, q.y - 8, it.gold ? '+3' : '+1', it.gold ? '#ffd23c' : '#ffffff', it.gold ? 30 : 24); Art.pop(basket); setBk('happy', 450); }
        if(it.bad && lives > 0){ lives--; hearts(); if(lives <= 0){ over = true; field.removeChild(it.el); items.splice(i, 1); Art.lose('Boom! Out of lives!'); return; } }
        else { score = Math.max(0, score + (it.bad ? -1 : (it.gold ? 3 : 1))); }
        scoreEl.textContent = score + ' / ' + P.goal;
        if(!won && score >= P.goal){ won = true; hookEl.textContent = cfg.texts.win; cta.classList.add('pulse'); }
        field.removeChild(it.el); items.splice(i, 1);
      } else if(it.y > fh){ field.removeChild(it.el); items.splice(i, 1); }
    }
    requestAnimationFrame(frame);
  }
  function start(){ if(started){ return; } started = true; t0 = last = performance.now(); requestAnimationFrame(frame); }
  field.addEventListener('pointerdown', function(e){ setBasket(e.clientX - field.getBoundingClientRect().left); start(); });
  field.addEventListener('pointermove', function(e){ if(e.buttons || e.pointerType === 'touch'){ setBasket(e.clientX - field.getBoundingClientRect().left); } });
  scoreEl.textContent = '0 / ' + P.goal;
  window.__ad = { lives: function(){ return lives; }, over: function(){ return over; }, score: function(){ return score; }, basketX: function(){ return bx; },
    items: function(){ return items.map(function(i){ return { x: i.x + i.size / 2, y: i.y, bad: i.bad, gold: i.gold }; }); }, setX: setBasket,
    inject: function(bad, gold){ var it = { el: document.createElement('div'), x: bx - 10, y: field.clientHeight - bh - 5, size: 20, bad: bad, gold: gold, vy: 0, rot: 0, spin: 0 }; it.el.className = 'item'; field.appendChild(it.el); items.push(it); } };
  if(window.Juice){ Juice.hint(function(){ if(won){ return null; } var r = basket.getBoundingClientRect(); return { kind: 'drag', from: basket, to: { x: r.left + r.width / 2 + Math.min(110, field.clientWidth * 0.3), y: r.top + r.height / 2 } }; }); }
})();

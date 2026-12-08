(function(){
  var cfg = JSON.parse(document.getElementById('ad-config').textContent), P = cfg.params;
  var field = document.getElementById('field'), scoreEl = document.getElementById('score'), hookEl = document.getElementById('hook'), cta = document.getElementById('cta');
  document.getElementById('title').textContent = cfg.texts.title; hookEl.textContent = cfg.texts.hook; cta.textContent = cfg.texts.cta;
  var seed = cfg.seed >>> 0;
  function rnd(){ seed = (seed + 0x6D2B79F5) >>> 0; var t = seed; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }
  var W = field.clientWidth, H = field.clientHeight, U = Math.min(W, H);
  var heroR = U * 0.075, hr = U * 0.038, heroX = W / 2, heroY = H - heroR * 1.5 - 6, G = H * 1.0, E = 0.55, DT = 1 / 120, MAXT = 22;

  // ---- hazard plan: all aimed at the hero (losing if played without drawing); pre-generated from seed
  var HZ = [];
  for(var i = 0; i < P.count; i++){
    var t0 = 0.35 + i * P.gap_ms / 1000, x0 = W * (0.1 + 0.8 * rnd()), y0 = -hr, off = (rnd() - 0.5) * heroR * 0.9, tf = Math.sqrt(2 * (heroY - y0) / G);
    HZ.push({ t0: t0, x: x0, y: y0, vx: (heroX + off - x0) / tf, vy: 0, st: 'wait', el: null, rot: i * 1.7 });
  }

  // ---- view
  var ink = document.createElement('canvas'); ink.className = 'ds-ink'; ink.width = W; ink.height = H; ink.style.touchAction = 'none'; field.appendChild(ink);
  var cx = ink.getContext('2d');
  var gr = document.createElement('div'); gr.className = 'ds-ground'; gr.style.cssText = 'width:' + (heroR * 3.2) + 'px;height:' + (heroR * 0.9) + 'px;left:' + (heroX - heroR * 1.6) + 'px;top:' + (heroY + heroR * 0.55) + 'px'; field.appendChild(gr);
  var hero = document.createElement('div'); hero.className = 'ds-hero'; hero.style.cssText = 'width:' + (heroR * 2) + 'px;height:' + (heroR * 2) + 'px;left:' + (heroX - heroR) + 'px;top:' + (heroY - heroR) + 'px';
  function setHero(m){ hero.innerHTML = (window.Assets && Assets.has('character') && window.Chars) ? Chars.svg('pack', m, '100%', false) : Icons.html(P.hero[0], 1); }
  setHero('idle'); field.appendChild(hero);
  HZ.forEach(function(h, k){ var e = document.createElement('div'); e.className = 'ds-hz'; e.style.cssText = 'width:' + (hr * 2) + 'px;height:' + (hr * 2) + 'px;left:0;top:0;visibility:hidden'; e.innerHTML = (window.Assets && Assets.has('hazard')) ? Assets.img(Assets.pick('hazard', k)) : Icons.html(P.hazard[0], 10 + k); field.appendChild(e); h.el = e; });
  var bar = document.createElement('div'); bar.className = 'ds-bar'; bar.innerHTML = '<i></i>'; field.appendChild(bar); var barI = bar.firstChild;
  // invisible endpoints for tutorial hand (roof drawing): only before the first line
  function anchor(x, y){ var a = document.createElement('div'); a.style.cssText = 'position:absolute;width:6px;height:6px;pointer-events:none;left:' + (x - 3) + 'px;top:' + (y - 3) + 'px'; field.appendChild(a); return a; }
  var A1 = anchor(heroX - W * 0.27, heroY - H * 0.2), A2 = anchor(heroX + W * 0.27, heroY - H * 0.2);

  // ---- drawing
  var strokes = [], cur = null, inkLeft = P.ink / 100 * W, started = false, over = false, won = false, simT = 0, safe = 0, raf = 0, acc = 0, last = 0, manual = false;
  function redraw(){
    cx.clearRect(0, 0, W, H); cx.lineCap = 'round'; cx.lineJoin = 'round';
    [[U * 0.05, 'rgba(110,215,255,.55)', U * 0.07], [U * 0.03, '#0e0e28', 0], [U * 0.018, '#ffffff', 0]].forEach(function(s){ cx.lineWidth = s[0]; cx.strokeStyle = s[1]; cx.shadowBlur = s[2]; cx.shadowColor = 'rgba(110,215,255,.95)';
      strokes.forEach(function(st){ if(st.length < 2){ if(st.length === 1){ cx.beginPath(); cx.arc(st[0][0], st[0][1], s[0] / 2, 0, 6.2832); cx.fillStyle = s[1]; cx.fill(); } return; } cx.beginPath(); cx.moveTo(st[0][0], st[0][1]); for(var j = 1; j < st.length; j++){ cx.lineTo(st[j][0], st[j][1]); } cx.stroke(); }); });
    barI.style.width = Math.max(0, inkLeft / (P.ink / 100 * W) * 100) + '%';
  }
  function addPoint(st, x, y){
    if(!st.length){ st.push([x, y]); return true; }
    var p = st[st.length - 1], d = Math.hypot(x - p[0], y - p[1]); if(d < 4){ return true; }
    if(d > inkLeft){ if(inkLeft < 3){ return false; } x = p[0] + (x - p[0]) * inkLeft / d; y = p[1] + (y - p[1]) * inkLeft / d; d = inkLeft; }
    inkLeft -= d; st.push([x, y]); return inkLeft > 0.5;
  }
  function rel(e){ var r = ink.getBoundingClientRect(); return [(e.clientX - r.left) * W / r.width, (e.clientY - r.top) * H / r.height]; }
  ink.addEventListener('pointerdown', function(e){ if(over){ return; } try{ ink.setPointerCapture(e.pointerId); }catch(x){} var p = rel(e); cur = []; strokes.push(cur); addPoint(cur, p[0], p[1]); redraw(); });
  ink.addEventListener('pointermove', function(e){ if(!cur){ return; } var p = rel(e); if(addPoint(cur, p[0], p[1]) === false){ cur = null; } redraw(); });
  function up(){ if(cur === null && !strokes.length){ return; } cur = null; if(!started){ start(); } }
  ink.addEventListener('pointerup', up); ink.addEventListener('pointercancel', up);

  // ---- physics (fixed step, seeded: same config = same game)
  function segs(){ var out = []; strokes.forEach(function(st){ for(var j = 1; j < st.length; j++){ out.push([st[j - 1], st[j]]); } if(st.length === 1){ out.push([st[0], [st[0][0] + 0.01, st[0][1]]]); } }); return out; }
  function closest(a, b, p){ var dx = b[0] - a[0], dy = b[1] - a[1], l2 = dx * dx + dy * dy, t = l2 ? Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2)) : 0; return [a[0] + dx * t, a[1] + dy * t]; }
  function step(){
    simT += DT; var S = segs();
    HZ.forEach(function(h){
      if(h.st === 'wait'){ if(simT >= h.t0){ h.st = 'fall'; } else { return; } }
      if(h.st !== 'fall'){ return; }
      h.vy += G * DT; h.x += h.vx * DT; h.y += h.vy * DT;
      for(var k = 0; k < S.length; k++){
        var c = closest(S[k][0], S[k][1], [h.x, h.y]), dx = h.x - c[0], dy = h.y - c[1], d = Math.hypot(dx, dy);
        if(d < hr){
          var nx = d ? dx / d : 0, ny = d ? dy / d : -1; h.x = c[0] + nx * hr; h.y = c[1] + ny * hr;
          var vn = h.vx * nx + h.vy * ny; if(vn < 0){ h.vx -= (1 + E) * vn * nx; h.vy -= (1 + E) * vn * ny; }
          if(Math.abs(h.vx) < 8){ h.vx += (nx >= 0 ? 1 : -1) * 22; }                        // do not stay balanced on a straight line: slight push
        }
      }
      if(Math.hypot(h.x - heroX, h.y - heroY) < hr + heroR * 0.85){ h.st = 'hit'; lose(); return; }
      if(h.y > heroY + heroR * 1.6 || h.x < -3 * hr || h.x > W + 3 * hr){ h.st = 'safe'; safe++; scoreEl.textContent = safe + ' / ' + P.count; var q = Art.at(h.el); Art.burst(q.x, q.y, { colors: ['#ffffff', '#ffd23f'], count: 6, size: 4, ring: hr }); h.el.style.visibility = 'hidden'; Sound.play('pop'); }
    });
    if(!over && safe >= P.count){ win(); }
    else if(!over && simT > MAXT){ safe = P.count; scoreEl.textContent = safe + ' / ' + P.count; win(); }     // time expired: remaining hazards stuck on line, hero safe
  }
  function lose(){ if(over){ return; } over = true; setHero('sad'); hero.classList.add('hit'); Sound.play('error'); Art.shake(hero); setTimeout(function(){ Art.lose('Hero got hit!'); }, 350); }
  function win(){ if(over){ return; } over = true; won = true; setHero('happy'); hookEl.textContent = cfg.texts.win; cta.classList.add('pulse'); }
  function render(){ HZ.forEach(function(h){ if(h.st === 'fall'){ h.el.style.visibility = 'visible'; h.el.style.transform = 'translate(' + (h.x - hr) + 'px,' + (h.y - hr) + 'px) rotate(' + (h.rot + h.x * 0.02 + h.y * 0.015).toFixed(2) + 'rad)'; } }); }
  function frame(t){
    if(over || manual){ raf = 0; render(); return; }
    var dt = Math.min(0.05, (t - last) / 1000); last = t; acc += dt; while(acc >= DT && !over){ step(); acc -= DT; } render(); raf = requestAnimationFrame(frame);
  }
  function start(){ if(started){ return; } started = true; last = performance.now(); if(!manual){ raf = requestAnimationFrame(frame); } }

  scoreEl.textContent = '0 / ' + P.count; redraw();
  if(window.Juice){ Juice.hint(function(){ if(over || started || strokes.length){ return null; } return { from: A1, to: A2, kind: 'drag' }; }); }
  window.__ad = { count: P.count, hero: function(){ return { x: heroX, y: heroY, r: heroR }; }, W: W, H: H, started: function(){ return started; }, inkLeft: function(){ return inkLeft; }, safe: function(){ return safe; },
    hazards: function(){ return HZ.map(function(h){ return { st: h.st, x: h.x, y: h.y }; }); }, solved: function(){ return won; }, over: function(){ return over; },
    manual: function(on){ manual = !!on; if(manual && raf){ cancelAnimationFrame(raf); raf = 0; } },
    stroke: function(pts){ var st = []; strokes.push(st); for(var j = 0; j < pts.length; j++){ if(addPoint(st, pts[j][0], pts[j][1]) === false){ break; } } redraw(); if(!started){ start(); } },
    sim: function(ms){ if(!started){ start(); } var n = Math.round(ms / 1000 / DT); for(var j = 0; j < n && !over; j++){ step(); } render(); return simT; }, time: function(){ return simT; } };
})();

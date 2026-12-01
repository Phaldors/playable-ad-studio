(function(){
  var cfg = JSON.parse(document.getElementById("ad-config").textContent);
  var P = cfg.params, K = cfg.difficulty;
  var field = document.getElementById("field"), scoreEl = document.getElementById("score"), hookEl = document.getElementById("hook");
  document.getElementById("title").textContent = cfg.texts.title;
  hookEl.textContent = cfg.texts.hook;
  var cta = document.getElementById("cta"); cta.textContent = cfg.texts.cta;
  var seed = cfg.seed >>> 0;
  function rnd(){ seed = (seed + 0x6D2B79F5) >>> 0; var t = seed; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }
  function win(){ hookEl.textContent = cfg.texts.win; cta.classList.add("pulse"); }
  var CH = cfg.character && cfg.character !== 'none', CHN = (CH && Assets.has('character')) ? 'pack' : cfg.character;
  var vmin = Math.min(innerWidth, innerHeight) / 100;
  var fw = field.clientWidth, fh = field.clientHeight, psize = (CH ? 15 : 12) * vmin, groundY = fh * 0.82, px = fw * 0.15;
  // zemin bandı (başlayınca kayar), bulutlar (başlayınca süzülür), oyuncu gölgesi
  var ground = document.createElement('div'); ground.id = 'rground'; ground.style.top = groundY + 'px'; ground.style.height = Math.max(fh - groundY, 18) + 'px'; field.appendChild(ground);
  var clouds = [];
  for(var ci = 0; ci < 3; ci++){ var cl = document.createElement('div'); cl.className = 'rcloud'; var cw = (14 + rnd() * 12) * vmin; cl.style.width = cw + 'px'; cl.style.height = cw * 0.4 + 'px';
    cl.style.top = (fh * (0.06 + rnd() * 0.32)) + 'px'; field.appendChild(cl); clouds.push({ el: cl, x: rnd() * fw, w: cw, v: 6 + rnd() * 10 }); cl.style.transform = 'translateX(' + clouds[ci].x + 'px)'; }
  var shadow = document.createElement('div'); shadow.id = 'rshadow'; shadow.style.width = psize * 0.8 + 'px'; shadow.style.left = (px + psize * 0.1) + 'px'; shadow.style.top = (groundY - 4) + 'px'; field.appendChild(shadow);
  var player = document.createElement('div'); player.id = 'rplayer';
  var pv = document.createElement('div'); pv.className = 'pv'; player.appendChild(pv);
  if(CH){ pv.innerHTML = Chars.svg(CHN, 'idle', '100%', false); } else { pv.innerHTML = Icons.html(P.player, 1); pv.style.fontSize = psize * 0.8 + 'px'; pv.style.lineHeight = psize + 'px'; }
  function mood(m, ms){ if(CH){ pv.innerHTML = Chars.svg(CHN, m, '100%', false); if(ms){ setTimeout(function(){ pv.innerHTML = Chars.svg(CHN, 'idle', '100%', false); }, ms); } } }
  var FLIP = '';   // emoji çoğunlukla sola bakar, oyuncu sağa koşar; çizili karakterler öne bakar
  player.style.width = player.style.height = psize + 'px';
  player.style.left = px + 'px'; player.style.top = (groundY - psize) + 'px'; player.style.transform = FLIP.trim() || 'none'; field.appendChild(player);
  var score = 0, started = false, won = false, obs = [], coins = [], last = 0, t0 = 0, acc = 0, jumpStart = -1, dist = 0, wasAir = false, landT = -1, hits = 0, dblStart = -1, dblBase = 0;
  var jumpH = (function(){ var maxObs = 0; for(var ki = 0; ki < K.length; ki++){ maxObs = Math.max(maxObs, K[ki].size_vmin); } return Math.min(fh * 0.45, Math.max(maxObs * vmin * 2.2, psize * 1.6)); })();
  function params(sec){
    for(var i = K.length - 1; i >= 0; i--){
      if(sec >= K[i].t){
        if(i === K.length - 1){ return K[i]; }
        var a = K[i], b = K[i + 1], f = (sec - a.t) / (b.t - a.t);
        return { cross_ms: a.cross_ms + (b.cross_ms - a.cross_ms) * f, spawn_ms: a.spawn_ms + (b.spawn_ms - a.spawn_ms) * f, size_vmin: a.size_vmin + (b.size_vmin - a.size_vmin) * f };
      }
    }
    return K[0];
  }
  function dust(n){ var r = player.getBoundingClientRect(); Art.burst(r.left + r.width / 2, r.bottom - 4, { colors: ['#e6d6b0', '#ffffff', '#c9b88a'], count: n, size: 3.5, speed: 90, ring: 0 }); }
  function spawn(p){
    var size = p.size_vmin * vmin, fly = (P.flyers || 0) > 0 && rnd() * 100 < P.flyers, el = document.createElement('div'); el.className = 'robs' + (fly ? ' fly' : '');
    if(fly){ Assets.set(el, 'hazard', 0, P.flyer || '\uD83D\uDE81'); } else { var oi = Math.floor(rnd() * P.obstacles.length); Assets.set(el, 'obstacle', oi, P.obstacles[oi]); }
    el.style.width = el.style.height = size + 'px'; el.style.fontSize = size * 0.8 + 'px'; el.style.lineHeight = size + 'px'; el.style.top = (fly ? groundY - psize * 1.25 - size : groundY - size) + 'px';
    var vx = (fw + size) / (p.cross_ms / 1000);
    obs.push({ el: el, x: fw, size: size, vx: vx, passed: false, ph: rnd() * 6, fly: fly }); field.appendChild(el);
    if(!fly && (P.coins || 0) > 0 && rnd() * 100 < P.coins){   // altın: engelin üstünde, doğru zıplamanın tepesinde toplanır
      var cs = 6 * vmin, ce = document.createElement('div'); ce.className = 'rcoin'; ce.style.width = ce.style.height = cs + 'px'; ce.style.fontSize = cs * 0.8 + 'px'; ce.style.lineHeight = cs + 'px';
      Assets.set(ce, 'item', 0, '\uD83E\uDE99'); var hc = Math.min(jumpH * 0.8, Math.max(jumpH * 0.55, size * 1.7));
      ce.style.top = (groundY - hc - cs / 2 - psize * 0.4) + 'px'; field.appendChild(ce);
      coins.push({ el: ce, x: fw + size / 2 - cs / 2, vx: vx, size: cs, h: hc });
    }
  }
  function frame(now){
    var dt = Math.min((now - last) / 1000, 0.05); last = now;
    var tsec = (now - t0) / 1000, p = params(tsec), off = 0, u = -1;
    if(jumpStart >= 0){
      if(dblStart >= 0){   // ikinci zıplama (double_jump): önceki yükseklikten sönümlenen yeni yay
        u = (now - dblStart) / (P.jump_ms * 0.85);
        if(u >= 1){ jumpStart = -1; dblStart = -1; u = -1; } else { off = Math.min(fh * 0.62, dblBase * (1 - u) + 4 * jumpH * 0.75 * u * (1 - u)); }
      } else {
        u = (now - jumpStart) / P.jump_ms;
        if(u >= 1){ jumpStart = -1; u = -1; } else { off = 4 * jumpH * u * (1 - u); }
      }
    }
    var air = off > 0.5;
    if(wasAir && !air){ landT = now; Sound.play('land'); dust(7); }
    wasAir = air;
    player.style.transform = 'translateY(' + (-off) + 'px)' + FLIP;
    // koşu sallanması, zıplamada uzama, inişte ezilme
    var sx = 1, sy = 1, bob = 0, tilt = 0;
    if(air){ var st = Math.sin(Math.PI * u); sx = 1 - 0.12 * st; sy = 1 + 0.18 * st; tilt = (u - 0.5) * -10; }
    else if(landT >= 0 && now - landT < 140){ var k2 = 1 - (now - landT) / 140; sx = 1 + 0.16 * k2; sy = 1 - 0.18 * k2; }
    else { bob = -Math.abs(Math.sin(tsec * 12)) * 3; tilt = Math.sin(tsec * 12) * 3; }
    pv.style.transform = 'translateY(' + bob + 'px) rotate(' + tilt + 'deg) scale(' + sx + ',' + sy + ')';
    shadow.style.transform = 'scale(' + Math.max(0.35, 1 - off / (jumpH * 1.4)) + ',1)'; shadow.style.opacity = Math.max(0.25, 0.5 - off / (jumpH * 2));
    dist += dt * 200; ground.style.backgroundPosition = (-dist % 48) + 'px 0';
    clouds.forEach(function(c){ c.x -= c.v * dt; if(c.x < -c.w){ c.x = fw + 10; } c.el.style.transform = 'translateX(' + c.x + 'px)'; });
    acc += dt * 1000; if(acc >= p.spawn_ms){ acc = 0; spawn(p); }
    for(var i = obs.length - 1; i >= 0; i--){
      var o = obs[i]; o.x -= o.vx * dt; o.el.style.transform = 'translateX(' + (o.x) + 'px) rotate(' + (Math.sin(tsec * 5 + o.ph) * 4) + 'deg)';
      // Çarpışma kutusu görünen emojiye yakın: engelin ve oyuncunun ortadaki %60'ı
      var overlapX = o.x + o.size * 0.2 < px + psize * 0.8 && o.x + o.size * 0.8 > px + psize * 0.2;
      if(overlapX && (o.fly ? (off > psize * 0.18 && off < psize * 2.4) : off < o.size * 0.6)){
        hits++; score = Math.max(0, score - 1); scoreEl.textContent = score + ' / ' + P.goal;
        player.classList.add('hit'); setTimeout(function(){ player.classList.remove('hit'); }, 250);
        Sound.play('error'); Art.shake(field); mood('sad', 600); var pr = player.getBoundingClientRect(); Art.burst(pr.left + pr.width / 2, pr.top + pr.height / 2, { colors: ['#ffb703', '#ff5a3c', '#ffffff'], count: 10, size: 4, speed: 200, ring: psize * 0.7 });
        field.removeChild(o.el); obs.splice(i, 1); continue;
      }
      if(!o.passed && o.x + o.size < px){
        o.passed = true; score++; scoreEl.textContent = score + ' / ' + P.goal; Sound.play('coin'); mood('happy', 400);
        var q = player.getBoundingClientRect(); Art.text(q.left + q.width / 2, q.top - 6, '+1', '#ffffff', 22);
        if(!won && score >= P.goal){ won = true; win(); }
      }
      if(o.x < -o.size){ field.removeChild(o.el); obs.splice(i, 1); }
    }
    for(var ci2 = coins.length - 1; ci2 >= 0; ci2--){
      var cn = coins[ci2]; cn.x -= cn.vx * dt; cn.el.style.transform = 'translateX(' + cn.x + 'px)';
      var cx = cn.x + cn.size / 2, near = cx > px && cx < px + psize, pc = off + psize * 0.4;
      if(near && Math.abs(pc - cn.h) < psize * 0.75){
        score++; scoreEl.textContent = score + ' / ' + P.goal; Sound.play('coin'); var qc = Art.at(cn.el); Art.burst(qc.x, qc.y, { colors: ['#ffd23c', '#fff3b0', '#ffffff'], count: 10, size: 4, ring: cn.size * 0.8 }); Art.text(qc.x, qc.y - 8, '+1', '#ffd23c', 24);
        field.removeChild(cn.el); coins.splice(ci2, 1); if(!won && score >= P.goal){ won = true; win(); } continue;
      }
      if(cn.x < -cn.size){ field.removeChild(cn.el); coins.splice(ci2, 1); }
    }
    requestAnimationFrame(frame);
  }
  function jump(){
    if(jumpStart < 0){ jumpStart = performance.now(); dblStart = -1; Sound.play('jump'); dust(4); }
    else if(P.double_jump && dblStart < 0 && (performance.now() - jumpStart) > P.jump_ms * 0.15){   // havada ikinci dokunuş: çift zıplama
      var u0 = (performance.now() - jumpStart) / P.jump_ms; dblBase = 4 * jumpH * u0 * (1 - u0); dblStart = performance.now(); Sound.play('jump', { step: 4 }); dust(3);
    }
  }
  // Zıplama: ekranın her yerine dokunuş (CTA ve ses düğmesi hariç).
  document.addEventListener('pointerdown', function(e){
    if(e.target && e.target.closest && (e.target.closest('#cta') || e.target.closest('#mute'))){ return; }
    if(!started){ started = true; t0 = last = performance.now(); requestAnimationFrame(frame); }
    jump();
  });
  scoreEl.textContent = '0 / ' + P.goal;
  window.__ad = { score: function(){ return score; }, hits: function(){ return hits; }, offset: function(){ return jumpStart < 0 ? 0 : -1; }, jump: jump, coins: function(){ return coins.length; },
    inject: function(kind){   // test: oyuncunun hemen önüne nesne koy
      var size = 10 * vmin, el = document.createElement('div');
      if(kind === 'coin'){ var cs = 6 * vmin; el.className = 'rcoin'; el.style.width = el.style.height = cs + 'px'; el.style.top = (groundY - 2 * psize) + 'px'; field.appendChild(el); coins.push({ el: el, x: px + psize * 0.4, vx: 0, size: cs, h: psize * 1.6 }); return; }
      el.className = 'robs' + (kind === 'fly' ? ' fly' : ''); el.style.width = el.style.height = size + 'px'; el.style.top = (kind === 'fly' ? groundY - psize * 1.25 - size : groundY - size) + 'px'; field.appendChild(el);
      obs.push({ el: el, x: px + psize * 0.1, size: size, vx: 0, passed: false, ph: 0, fly: kind === 'fly' });
    } };
  if(window.Juice){ Juice.hint(function(){ return { from: player }; }); }
})();

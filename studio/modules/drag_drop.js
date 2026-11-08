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
  var vmin = Math.min(innerWidth, innerHeight) / 100;
  var n = P.count, syms = P.emojis.slice(0, n);
  var extra = P.emojis.filter(function(e, i, a){ return syms.indexOf(e) < 0 && a.indexOf(e) === i; }).slice(0, P.decoys || 0);   // yem parçalar: hiçbir yuvaya uymaz
  var dec = extra.length, m = n + dec, allSyms = syms.concat(extra), fw = field.clientWidth, fh = field.clientHeight;
  var s = Math.min(fw / (m + 1), fh * 0.3, 24 * vmin), gap = (fw - n * s) / (n + 1), tgap = (fw - m * s) / (m + 1);
  var slotY = fh * ((m > 3 ? 0.24 : 0.28) + (fh > fw * 1.2 ? 0.1 : 0)), over = false, timeLeft = P.timer || 0, timing = false;
  if((P.timer || 0) > 0){ var tb = document.createElement('div'); tb.className = 'dtimer'; tb.innerHTML = '<i></i>'; field.appendChild(tb); }
  var tray = document.createElement('div'); tray.className = 'dtray'; tray.style.left = '2%'; tray.style.right = '2%'; tray.style.height = (s * 1.35) + 'px'; tray.style.top = (fh - s * 1.35 - fh * 0.02) + 'px'; field.appendChild(tray);
  var ACC = getComputedStyle(document.documentElement).getPropertyValue('--accent').trim();
  var USEP = Assets.count('tile') >= n;
  var slots = [], pieces = [], placed = 0;
  syms.forEach(function(sym, i){
    var el = document.createElement('div'); el.className = 'dslot'; if(USEP){ el.innerHTML = Assets.img(Assets.pick('tile', i)); el.style.padding = (s * 0.08) + 'px'; } else { el.innerHTML = Icons.html(sym, i); el.style.padding = (s * 0.12) + 'px'; }
    el.style.width = el.style.height = s + 'px'; el.style.fontSize = s * 0.6 + 'px';
    el.style.left = (gap + i * (s + gap)) + 'px'; el.style.top = slotY + 'px';
    field.appendChild(el); slots.push({ el: el, sym: sym, filled: false, bx: gap + i * (s + gap) + s / 2, cx: gap + i * (s + gap) + s / 2, cy: slotY + s / 2, ph: i * 1.7 });
  });
  var order = allSyms.map(function(_, i){ return i; });
  for(var j = order.length - 1; j > 0; j--){ var k = Math.floor(rnd() * (j + 1)); var tmp = order[j]; order[j] = order[k]; order[k] = tmp; }
  order.forEach(function(idx, pos){
    var el = document.createElement('div'); el.className = 'dpiece plate'; if(USEP){ el.innerHTML = Assets.img(Assets.pick('tile', idx)); el.style.padding = (s * 0.08) + 'px'; } else { el.innerHTML = Icons.html(allSyms[idx], idx); el.style.padding = (s * 0.12) + 'px'; }
    el.style.width = el.style.height = s + 'px'; el.style.fontSize = s * 0.6 + 'px';
    var hx = tgap + pos * (s + tgap), hy = fh - s * 1.17 - fh * 0.02;
    el.style.left = hx + 'px'; el.style.top = hy + 'px';
    field.appendChild(el);
    var pc = { el: el, sym: allSyms[idx], decoy: idx >= n, hx: hx, hy: hy, done: false, ox: 0, oy: 0, active: false };
    el.addEventListener('pointerdown', function(e){
      if(pc.done || over){ return; }
      if(!timing && timeLeft > 0){ timing = true; }
      var r = field.getBoundingClientRect();
      pc.active = true; pc.ox = e.clientX - r.left - parseFloat(el.style.left); pc.oy = e.clientY - r.top - parseFloat(el.style.top);
      el.classList.add('drag'); el.classList.remove('back'); Sound.play('tap'); try{ el.setPointerCapture(e.pointerId); }catch(err){}
    });
    el.addEventListener('pointermove', function(e){
      if(!pc.active){ return; }
      var r = field.getBoundingClientRect();
      el.style.left = (e.clientX - r.left - pc.ox) + 'px'; el.style.top = (e.clientY - r.top - pc.oy) + 'px';
    });
    function drop(){
      if(!pc.active){ return; }
      pc.active = false; el.classList.remove('drag');
      var cx = parseFloat(el.style.left) + s / 2, cy = parseFloat(el.style.top) + s / 2, hit = null;
      slots.forEach(function(sl){ if(!sl.filled && sl.sym === pc.sym && Math.hypot(sl.cx - cx, sl.cy - cy) < s * 0.8){ hit = sl; } });
      if(hit){
        hit.filled = true; pc.done = true; el.style.left = (hit.cx - s / 2) + 'px'; el.style.top = (hit.cy - s / 2) + 'px';
        el.classList.add('back', 'done'); hit.el.classList.add('ok'); placed++; scoreEl.textContent = placed + ' / ' + n;
        Sound.play('snap'); setTimeout(function(){ var q = Art.at(hit.el); Art.burst(q.x, q.y, { colors: [ACC, Art.shade(ACC, 0.22), '#ffffff'], count: 12, size: 5, ring: s * 0.7 }); Art.pop(el); }, 180);
        if(placed >= n){ over = true; timing = false; win(); }
      } else {
        el.classList.add('back'); el.style.left = pc.hx + 'px'; el.style.top = pc.hy + 'px'; Sound.play('error'); setTimeout(function(){ Art.shake(el); }, 220);
        if(timeLeft > 0 && !over){ timeLeft = Math.max(0.1, timeLeft - 2); var q2 = Art.at(el); Art.text(q2.x, q2.y - 10, '-2s', '#ff7a7a', 22); }   // yanlış bırakma süre kaybettirir
      }
    }
    el.addEventListener('pointerup', drop); el.addEventListener('pointercancel', drop);
    pieces.push(pc);
  });
  scoreEl.textContent = '0 / ' + n;
  var tbar = tray.parentNode.querySelector('.dtimer i'), t0 = (P.timer || 0), last = performance.now();
  function loop(now){
    var dt = Math.min((now - last) / 1000, 0.1); last = now;
    if(timing && !over && timeLeft > 0){
      timeLeft -= dt; if(tbar){ tbar.style.width = Math.max(0, timeLeft / t0 * 100) + '%'; tbar.parentNode.classList.toggle('low', timeLeft < t0 * 0.25); }
      if(timeLeft <= 0){ over = true; timing = false; Art.lose("Time's up!"); }
    }
    if((P.moving || 0) > 0 && !over){
      var amp = Math.min(gap * 0.45, s * 0.5) * ((P.moving || 0) / 10), sp = 0.8 + (P.moving || 0) * 0.12;
      slots.forEach(function(sl){ if(sl.filled){ return; } var dx = amp * Math.sin(now / 1000 * sp + sl.ph); sl.el.style.transform = 'translateX(' + dx + 'px)'; sl.cx = sl.bx + dx; });
    }
    requestAnimationFrame(loop);
  }
  requestAnimationFrame(loop);
  window.__ad = { total: m, over: function(){ return over; }, timeLeft: function(){ return timeLeft; }, startTimer: function(){ timing = true; }, decoys: dec, tgt: function(){ return slots.map(function(x){ return x.cx; }); }, score: function(){ return placed; }, rect: function(i){ var r = pieces[i].el.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; },
                  slotRect: function(i){ var r = slots[i].el.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; },
                  sym: function(i){ return pieces[i].sym; }, slotSym: function(i){ return slots[i].sym; }, n: n };
  if(window.Juice){ Juice.hint(function(){
    var pc = pieces.filter(function(p){ return !p.done; })[0]; if(!pc){ return null; }
    var sl = slots.filter(function(x){ return !x.filled && x.sym === pc.sym; })[0]; return sl ? { kind: 'drag', from: pc.el, to: sl.el } : null;
  }); }
})();

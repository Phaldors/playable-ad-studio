/* Common "feel" layer (all modules): tutorial hand, combo/praise text, rising pitch, reward on first success.
   Modules only call Juice.hint(fn): fn() -> { from: element, then?: element, to?: element, kind?: 'tap'|'drag' } | null (current correct move). Score badge (#score) is automatically tracked.
   Idle animation rule: hand appears only BEFORE the first touch (after delay) and during long waits; disappears on touch. Turned off/adjusted via cfg.juice. */
var Juice = (function(){
  var cfg = JSON.parse(document.getElementById('ad-config').textContent), J = cfg.juice || {};
  var handOn = J.hand !== false, delay = J.hand_delay_ms || 1400, comboOn = J.combo !== false, win = J.combo_window_ms || 2200, praiseOn = J.praise !== false, impactOn = J.impact !== false, starsOn = J.stars !== false, hapticOn = J.haptics !== false, endcardOn = J.endcard !== false, rewardsOn = J.rewards !== false, coins = 0, halfDone = false, nearDone = false;
  var hintFn = null, hand = null, timer = 0, cycle = 0, touched = false, ended = false, combo = 0, comboT = 0, last = null, firstDone = false;
  function buzz(pat){ if(hapticOn && touched && navigator.vibrate){ try{ navigator.vibrate(pat); }catch(e){} } }   // vibration: only after first touch (before that Chrome writes warning to console, G4 counts as error)
  var PRAISE = [[2, 'Nice!', 1], [3, 'Great!', 2], [4, 'Awesome!', 3], [6, 'Amazing!', 4], [8, 'Unstoppable!', 5]];
  function centre(el){ if(!el){ return null; } if(typeof el.x === 'number'){ return el; } var r = el.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; }
  function makeHand(){
    if(hand){ return hand; } hand = document.createElement('div'); hand.id = 'hand';
    hand.innerHTML = '<span class="hd-ring"></span><svg viewBox="0 0 64 64" width="100%" height="100%"><path d="M22 6c3 0 5 2 5 5v18l3-1c3-1 6 1 6 4l3-1c3-1 6 1 6 4l2-1c3-1 6 1 6 4v12c0 9-7 16-16 16h-8c-6 0-10-3-13-8L8 38c-1-3 1-6 4-6 2 0 3 1 4 2l2 3V11c0-3 2-5 5-5z" fill="#fff" stroke="#1b1b2a" stroke-width="3" stroke-linejoin="round"/></svg>';
    document.body.appendChild(hand); return hand;
  }
  var rings = [];
  function unglow(){ rings.forEach(function(r){ if(r._el){ r._el.classList.remove('jx-glowing'); } if(r.parentNode){ r.parentNode.removeChild(r); } }); rings = []; }
  function glow(el){ var c = centre(el); if(!c || !el.getBoundingClientRect){ return; } var b = el.getBoundingClientRect(), d = document.createElement('div'); d.className = 'jx-hintring'; var w = b.width * 1.1, h = b.height * 1.06; d.style.left = (c.x - w / 2) + 'px'; d.style.top = (c.y - h / 2) + 'px'; d.style.width = w + 'px'; d.style.height = h + 'px'; var br = getComputedStyle(el).borderRadius; d.style.borderRadius = (br && !/^0(px)?( 0(px)?)*$/.test(br)) ? br : Math.round(Math.min(b.width, b.height) * 0.3) + 'px'; document.body.appendChild(d); rings.push(d); d._el = el; el.classList.add('jx-glowing'); }   // the ring follows the element's own box (square gems, tall tubes)
  function hide(){ clearTimeout(timer); cycle++; unglow(); if(hand){ hand.classList.remove('show', 'tap', 'drag'); hand.style.opacity = 0; } }
  function stop(){ hide(); ended = true; }
  function put(p, tx){ var h = makeHand(); h.style.left = (p.x - 10) + 'px'; h.style.top = (p.y - 4) + 'px'; h.style.transform = tx || ''; }
  function play(){
    var my = ++cycle; if(!handOn || !hintFn || ended){ return; }
    var t = null; try{ t = hintFn(); }catch(e){}
    if(!t || !t.from){ timer = setTimeout(play, 1500); return; }
    var a = centre(t.from), b = t.to ? centre(t.to) : (t.then ? centre(t.then) : null), h = makeHand(); h.className = ''; h.style.opacity = 1; put(a); void h.offsetWidth; h.classList.add('show');
    if(t.glow){ glow(t.from); var gt = t.to || t.then; if(gt){ glow(gt); } }   // pulsing rings on the two gems of the hinted swap
    if(t.kind === 'drag' && b){ h.classList.add('drag'); setTimeout(function(){ if(my !== cycle){ return; } h.style.transition = 'left .9s ease-in-out, top .9s ease-in-out'; h.style.left = (b.x - 10) + 'px'; h.style.top = (b.y - 4) + 'px'; }, 450);
      setTimeout(function(){ if(my !== cycle){ return; } h.style.transition = ''; h.classList.remove('drag'); }, 1500); }
    else { h.classList.add('tap'); if(b){ setTimeout(function(){ if(my !== cycle){ return; } h.classList.remove('tap'); put(b); void h.offsetWidth; h.classList.add('tap'); }, 1000); } }
    timer = setTimeout(function(){ if(my !== cycle){ return; } h.style.opacity = 0; h.style.transition = ''; unglow(); timer = setTimeout(play, 500); }, b ? 2300 : 1500);
  }
  function arm(ms){ clearTimeout(timer); if(!handOn || ended){ return; } timer = setTimeout(play, ms); }
  var sayAt = 0, sayN = 0;
  /* One praise at a time, in a fixed band at the top of the field (the game's own "+N" popups stay below it, see match3). A new praise within 0.8 s only replaces the one on screen when it has a higher priority; before, up to four stacked on top of each other and overlapped the score popups. */
  function say(txt, size, prio){ if(!praiseOn || !window.Art){ return; } prio = prio || 1; var now = Date.now(); if(now - sayAt < 800 && prio <= sayN){ return; } sayAt = now; sayN = prio;
    var f = document.getElementById('field'), r = f ? f.getBoundingClientRect() : { left: 0, top: innerHeight * 0.3, width: innerWidth }; var dy = f ? +f.getAttribute('data-praise-top') || 30 : 30; Art.text(r.left + r.width / 2, r.top + dy, txt, '#ffe066', size || 30, 'praise'); }
  function onScore(n){
    if(last == null){ last = n; return; }
    if(n > last){ buzz(10); earn(n - last);
      if(!firstDone){ firstDone = true; say('Nice!', 28); }
      if(comboOn){ combo++; clearTimeout(comboT); comboT = setTimeout(function(){ combo = 0; }, win);
        var p = null, pr = 1; PRAISE.forEach(function(q){ if(combo === q[0]){ p = q[1]; pr = q[2]; } }); if(p && firstDone && combo > 1){ say(I18n.t(p) + (combo > 2 ? '  x' + combo : ''), 30 + Math.min(10, combo), pr); }
        if(window.Sound){ Sound.play('combo', { step: Math.min(12, (combo - 1) * 2) }); }
        if(impactOn && combo >= 4){ impact(combo); } }
    } else if(n < last){ combo = 0; }
    last = n; near(); half();
  }
  /* short screen shake + edge glow (only for combo>=4; no pointer-events, does not affect the gates) */
  function impact(c){ buzz([18, 30, 18]);
    var f = document.getElementById('field'); if(f){ f.classList.remove('jx-shake'); void f.offsetWidth; f.classList.add('jx-shake'); }
    var v = document.getElementById('jx-flash'); if(!v){ v = document.createElement('div'); v.id = 'jx-flash'; document.body.appendChild(v); }
    v.classList.remove('on'); void v.offsetWidth; v.classList.add('on');
  }
  /* when reaching 80% of target, once "Almost there!" + emphasis on score badge (if score is in "n / m" format) */
  function near(){
    if(!impactOn || nearDone || ended){ return; }
    var sc = document.getElementById('score'), m = sc && /(\d+)\s*\/\s*(\d+)/.exec(sc.textContent || ''); if(!m){ return; }
    var a = +m[1], b = +m[2]; if(b > 0 && a < b && a / b >= 0.8 && a / b > 0){ nearDone = true; say('Almost there!', 32, 3); sc.classList.add('jx-near'); }
  }
  /* 3 stars above CTA on win (appear sequentially) */
  function stars(){
    if(!starsOn || document.getElementById('jx-stars')){ return; }
    // curved 3 stars (middle one larger and higher): launch and settle in sequence, sparks burst on each
    var d = document.createElement('div'), st = '', ARC = [{ r: -14, y: 1.6, s: 1 }, { r: 0, y: -2.2, s: 1.28 }, { r: 14, y: 1.6, s: 1 }]; d.id = 'jx-stars';
    for(var i = 0; i < 3; i++){ var a = ARC[i], gid = 'jxg' + i;
      st += '<svg viewBox="0 0 24 24" style="--r:' + a.r + 'deg;--y:' + a.y + 'vmin;--s:' + a.s + ';animation-delay:' + (0.5 + i * 0.32) + 's"><defs><linearGradient id="' + gid + '" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff2a8"/><stop offset=".55" stop-color="#ffd23f"/><stop offset="1" stop-color="#f2a100"/></linearGradient></defs><path d="M12 2l2.9 6.3 6.9.7-5.2 4.6 1.5 6.8L12 17l-6.1 3.4 1.5-6.8L2.2 9l6.9-.7z" fill="url(#' + gid + ')" stroke="#a15c00" stroke-width="1.3" stroke-linejoin="round"/><path d="M9.4 8.2l1.5-3.1" stroke="#fff" stroke-width="1.4" stroke-linecap="round" opacity=".75"/></svg>'; }
    d.innerHTML = st; document.body.appendChild(d);
    Array.prototype.forEach.call(d.querySelectorAll('svg'), function(el, i){
      setTimeout(function(){ if(!window.Art || !Art.burst){ return; } var q = Art.at(el); Art.burst(q.x, q.y, { colors: ['#ffd23f', '#ffffff', '#ffb400'], count: i === 2 ? 18 : 12, size: 4, ring: q.w * 0.9 }); }, (0.5 + i * 0.32) * 1000 + 260);
    });
  }
  /* end card: game's own icon (drawing of first symbol, otherwise initial) + name; under CTA, does not block clicks. Does not replace artist logo if present (assets.js #brandlogo shows it). */
  function endcard(){
    if(!endcardOn || document.getElementById('jx-end') || (window.Assets && Assets.has('logo'))){ return; }
    var g = '', t = (cfg.texts && cfg.texts.title) || '';
    try{ var ic = document.getElementById('ad-icons'), keys = ic ? Object.keys(JSON.parse(ic.textContent)) : []; if(keys.length && window.Icons){ g = Icons.html(keys[0], 0); } }catch(e){}
    var d = document.createElement('div'); d.id = 'jx-end';
    var i = document.createElement('div'); i.className = 'jx-ico'; if(g){ i.innerHTML = g; } else { i.textContent = (t.trim().charAt(0) || '?').toUpperCase(); }
    var n = document.createElement('div'); n.className = 'jx-name'; n.textContent = t;
    d.appendChild(i); d.appendChild(n); document.body.appendChild(d);
  }
  /* reward layer: when score increases, money counter (+10) and halfway "Halfway!" (only at score in "n / m" format, once). Counter appears after the first score: screen does not change when idle. */
  function coinChip(){ var c = document.getElementById('jx-coins'); if(c){ return c; } var h = document.getElementById('hud'); if(!h){ return null; }
    c = document.createElement('div'); c.id = 'jx-coins'; c.innerHTML = '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="10" fill="#ffd23f" stroke="#a15c00" stroke-width="2"/><circle cx="12" cy="12" r="6.2" fill="none" stroke="#e0a100" stroke-width="2"/></svg><b>0</b>'; h.appendChild(c); return c; }
  function earn(d){ if(!rewardsOn){ return; } var c = coinChip(); if(!c){ return; } coins += 10 * Math.min(d, 5); var b = c.querySelector('b'); b.textContent = coins; c.classList.remove('pop'); void c.offsetWidth; c.classList.add('pop'); }
  function half(){ if(!rewardsOn || halfDone || ended){ return; } var sc = document.getElementById('score'), m = sc && /(\d+)\s*\/\s*(\d+)/.exec(sc.textContent || ''); if(!m){ return; } var a = +m[1], b = +m[2]; if(b >= 4 && a / b >= 0.5 && a / b < 0.8){ halfDone = true; say('Halfway!', 28, 3); } }
  function num(t){ var m = /\d+/.exec(t || ''); return m ? parseInt(m[0], 10) : 0; }
  (function(){ var sc = document.getElementById('score'); if(!sc || !window.MutationObserver){ return; } var cur = num(sc.textContent); last = cur; new MutationObserver(function(){ var n = num(sc.textContent); if(n !== last){ onScore(n); } }).observe(sc, { childList: true, characterData: true, subtree: true }); })();
  ['pointerdown', 'touchstart', 'keydown'].forEach(function(ev){ window.addEventListener(ev, function(){ touched = true; if(!document.body.classList.contains('jx-touched')){ document.body.classList.add('jx-touched'); }   /* even re-adding the same class produces DOM mutation: Gp gate thinks the dead game is 'responding' */ hide(); arm(5200); }, { passive: true, capture: true }); });
  new MutationObserver(function(){ if(document.body.classList.contains('ended')){ stop(); endcard(); if(!document.body.classList.contains('lost')){ stars(); buzz([30, 40, 30, 40, 70]); } else { buzz(90); } } }).observe(document.body, { attributes: true, attributeFilter: ['class'] });
  return { hint: function(fn){ hintFn = fn; if(!touched){ arm(delay); } }, stop: stop, combo: function(){ return combo; }, say: say, impact: impact, buzz: buzz };
})();

(function(){
  var cfg = JSON.parse(document.getElementById('ad-config').textContent);
  var P = cfg.params;
  var field = document.getElementById('field'), scoreEl = document.getElementById('score'), hookEl = document.getElementById('hook');
  document.getElementById('title').textContent = cfg.texts.title;
  hookEl.textContent = cfg.texts.hook;
  var cta = document.getElementById('cta'); cta.textContent = cfg.texts.cta;
  var seed = cfg.seed >>> 0;
  function rnd(){ seed = (seed + 0x6D2B79F5) >>> 0; var t = seed; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }
  var deck = P.emojis.slice(0, P.pairs); deck = deck.concat(deck);
  for(var i = deck.length - 1; i > 0; i--){ var j = Math.floor(rnd() * (i + 1)); var tmp = deck[i]; deck[i] = deck[j]; deck[j] = tmp; }
  var cards = [], first = null, lock = false, matched = 0, won = false, over = false, movesLeft = P.moves || 0, peeking = false;
  var ACC = getComputedStyle(document.documentElement).getPropertyValue('--accent').trim();
  deck.forEach(function(sym){
    var el = document.createElement('div'); el.className = 'card';
    el.innerHTML = '<div class="ci"><div class="cf cb"></div><div class="cf cfr plate"></div></div>';
    var back = el.querySelector('.cb'), front = el.querySelector('.cfr'); Art.jelly(back, ACC); back.textContent = '?'; if(Assets.count('tile') >= P.pairs){ Assets.set(front, 'tile', P.emojis.indexOf(sym), sym); front.style.padding = '8%'; } else { front.innerHTML = Icons.html(sym, P.emojis.indexOf(sym)); front.style.padding = '10%'; }
    var c = { el: el, sym: sym, up: false, done: false };
    el.addEventListener('click', function(){ flip(c); });
    field.appendChild(el); cards.push(c);
  });
  function layout(){
    var fw = field.clientWidth, fh = field.clientHeight, n = cards.length, gap = 8, best = 0, bc = 1;
    for(var cols = 1; cols <= n; cols++){
      var rows = Math.ceil(n / cols), s = Math.min((fw - gap * (cols + 1)) / cols, (fh - gap * (rows + 1)) / rows);
      if(s > best){ best = s; bc = cols; }
    }
    var rows2 = Math.ceil(n / bc), totalW = bc * best + (bc - 1) * gap, totalH = rows2 * best + (rows2 - 1) * gap;
    var ox = (fw - totalW) / 2, oy = (fh - totalH) / 2;
    cards.forEach(function(c, k){
      var r = Math.floor(k / bc), col = k % bc;
      c.el.style.width = c.el.style.height = best + 'px'; c.el.style.fontSize = best * 0.5 + 'px';
      c.el.style.left = (ox + col * (best + gap)) + 'px'; c.el.style.top = (oy + r * (best + gap)) + 'px';
    });
  }
  layout(); window.addEventListener('resize', layout);
  function show(c, up){ c.up = up; c.el.className = 'card' + (up ? ' up' : '') + (c.done ? ' done' : ''); }
  function cheer(c){ var q = Art.at(c.el); Art.burst(q.x, q.y, { colors: [ACC, Art.shade(ACC, 0.22), '#ffffff'], count: 12, size: 5, ring: q.w * 0.6 }); }
  function hud(){ scoreEl.textContent = matched + ' / ' + P.pairs + (P.moves ? '  \u00b7  ' + movesLeft + ' ' + I18n.t('moves') : ''); }
  function flip(c){
    if(lock || over || peeking || c.up || c.done){ return; }
    show(c, true); Sound.play('flip');
    if(!first){ first = c; return; }
    var a = first, b = c; first = null;
    if(P.moves){ movesLeft--; }
    if(a.sym === b.sym){
      a.done = b.done = true; show(a, true); show(b, true); matched++; Sound.play('match'); cheer(a); cheer(b);
      hud();
      if(!won && matched >= P.pairs){ won = true; hookEl.textContent = cfg.texts.win; cta.classList.add('pulse'); }
      else if(P.moves && movesLeft <= 0 && !won){ over = true; setTimeout(function(){ Art.lose('Out of moves!'); }, 500); }
    } else {
      lock = true; Sound.play('error'); setTimeout(function(){ Art.shake(a.el); Art.shake(b.el); }, 380);
      hud();
      setTimeout(function(){ show(a, false); show(b, false); lock = false; if(P.moves && movesLeft <= 0 && !won){ over = true; Art.lose('Out of moves!'); } }, P.flip_back_ms);
    }
  }
  hud();
  if((P.peek_ms || 0) > 0){   // all cards are visible for a short time at the start: memorize
    peeking = true; cards.forEach(function(c){ show(c, true); });
    setTimeout(function(){ cards.forEach(function(c){ show(c, false); }); peeking = false; }, P.peek_ms);
  }
  window.__ad = { moves: function(){ return movesLeft; }, over: function(){ return over; }, matched: function(){ return matched; }, n: cards.length, peeking: function(){ return peeking; },
    sym: function(i){ return cards[i].sym; }, tap: function(i){ cards[i].el.click(); } };
  if(window.Juice){ Juice.hint(function(){
    if(won || over){ return null; }
    if(peeking){ return { from: cards[0].el }; }   // hand is also visible during preview (hand retries every 1.5 sec)
    if(lock){ return null; }
    var open = function(c){ return !c.done && !c.up; };
    if(first){ var m = cards.filter(function(c){ return c !== first && c.sym === first.sym && open(c); })[0]; return m ? { from: m.el } : null; }
    var a = cards.filter(open)[0]; if(!a){ return null; } var b = cards.filter(function(c){ return c !== a && c.sym === a.sym && open(c); })[0]; return b ? { from: a.el, then: b.el } : { from: a.el };
  }); }
})();

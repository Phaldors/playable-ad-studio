(function(){
  var cfg = JSON.parse(document.getElementById('ad-config').textContent), P = cfg.params;
  var field = document.getElementById('field'), scoreEl = document.getElementById('score'), hookEl = document.getElementById('hook'), cta = document.getElementById('cta');
  document.getElementById('title').textContent = cfg.texts.title; hookEl.textContent = cfg.texts.hook; cta.textContent = cfg.texts.cta;
  var seed = cfg.seed >>> 0;
  function rnd(){ seed = (seed + 0x6D2B79F5) >>> 0; var t = seed; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }
  var found = 0, lives = P.lives, round = 0, busy = false, over = false, won = false, board = null, cells = [], odd = [0, 0], side = P.start;

  // ---- round plan: pre-generated from seed (same config = same game, G17 depends on this)
  var PLAN = [];
  for(var r = 0; r < P.rounds; r++){
    var s = Math.min(P.max_side, P.start + Math.floor(r / 2)), pi = (r + Math.floor(rnd() * P.pairs.length)) % P.pairs.length, flip = rnd() < 0.5;
    PLAN.push({ side: s, base: P.pairs[pi][flip ? 1 : 0], odd: P.pairs[pi][flip ? 0 : 1], at: Math.floor(rnd() * s * s) });
  }

  var lv = document.createElement('div'); lv.className = 'od-lives'; document.getElementById('hud').appendChild(lv);
  function hearts(){ var h = ''; for(var i = 0; i < P.lives; i++){ h += '<svg viewBox="0 0 24 24" class="od-h' + (i < lives ? '' : ' off') + '"><path d="M12 21s-7-4.6-9.3-9.1C1.1 8.5 3 5 6.3 5c2 0 3.2 1 3.9 2.2h3.6C14.5 6 15.7 5 17.7 5 21 5 22.9 8.5 21.3 11.9 19 16.4 12 21 12 21z" fill="#ff3b6b" stroke="#fff" stroke-width="1.6"/></svg>'; } lv.innerHTML = h; }

  function build(){
    var pl = PLAN[round]; side = pl.side; odd = [Math.floor(pl.at / side), pl.at % side];
    if(board && board.parentNode){ board.parentNode.removeChild(board); }
    var fw = field.clientWidth, fh = field.clientHeight, gap = 6, pad = 8, bd = 4, cell = Math.floor(Math.min((fw - 2 * (pad + bd) - gap * (side - 1)) / side, (fh - 2 * (pad + bd) - gap * (side - 1) - 12) / side));
    var inner = cell * side + gap * (side - 1), outer = inner + 2 * (pad + bd);       // outer dimension = inner + padding + border (no overflow)
    board = document.createElement('div'); board.className = 'od-board';
    board.style.cssText = 'left:' + Math.round((fw - outer) / 2) + 'px;top:' + Math.max(6, Math.round((fh - outer) / 2)) + 'px;width:' + inner + 'px;height:' + inner + 'px;grid-template-columns:repeat(' + side + ',' + cell + 'px);grid-template-rows:repeat(' + side + ',' + cell + 'px)';
    cells = [];
    for(var y = 0; y < side; y++){ cells.push([]); for(var x = 0; x < side; x++){
      var el = document.createElement('div'), isOdd = (y === odd[0] && x === odd[1]); el.className = 'od-c plate'; el.style.fontSize = (cell * 0.62) + 'px';
      el.innerHTML = (window.Assets && Assets.has('tile')) ? Assets.img(Assets.pick('tile', round * 2 + (isOdd ? 1 : 0))) : Icons.html(isOdd ? pl.odd : pl.base, y * side + x);
      (function(e, yy, xx){ e.addEventListener('click', function(){ tap(yy, xx); }); })(el, y, x); board.appendChild(el); cells[y].push(el); } }
    field.appendChild(board);
  }

  function tap(y, x){
    if(busy || over){ return; }
    var el = cells[y] && cells[y][x]; if(!el){ return; }
    if(y === odd[0] && x === odd[1]){
      busy = true; found++; round++; var q = Art.at(el); el.classList.add('od-found'); Sound.play('match'); Art.burst(q.x, q.y, { colors: ['#ffffff', '#ffd23f', '#2ecc71'], count: 12, size: 5, ring: q.w * 0.8 }); Art.text(q.x, q.y - 8, '+1', '#ffffff', 24);
      scoreEl.textContent = found + ' / ' + P.rounds;
      if(found >= P.rounds){ won = true; over = true; hookEl.textContent = cfg.texts.win; cta.classList.add('pulse'); busy = false; return; }
      setTimeout(function(){ build(); busy = false; }, 480);
    } else {
      Sound.play('error'); Art.shake(el); lives--; hearts();
      if(lives <= 0){ over = true; Art.lose('Out of lives!'); }
    }
  }

  build(); hearts(); scoreEl.textContent = '0 / ' + P.rounds;
  if(window.Juice){ Juice.hint(function(){ if(over || busy || !cells[odd[0]]){ return null; } return { from: cells[odd[0]][odd[1]] }; }); }
  window.__ad = { rounds: P.rounds, side: function(){ return side; }, odd: function(){ return [odd[0], odd[1]]; }, plan: function(){ return PLAN.map(function(p){ return { side: p.side, at: p.at, base: p.base, odd: p.odd }; }); },
    tap: function(y, x){ tap(y, x); }, solved: function(){ return won; }, lives: function(){ return lives; }, found: function(){ return found; }, over: function(){ return over; },
    rect: function(y, x){ var q = Art.at(cells[y][x]); return { x: q.x, y: q.y }; } };
})();

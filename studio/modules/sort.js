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
  var groups = [{ label: P.a_label, e: P.a_emojis }, { label: P.b_label, e: P.b_emojis }];
  var ACC = getComputedStyle(document.documentElement).getPropertyValue('--accent').trim(), HUE = Art.hslOf(ACC)[0] * 360, GCOL = [ACC, Art.hsl(HUE + 160, 0.75, 0.6)];
  var T = Assets.list('tile'), GA = Assets.byTag('tile', 'group-a'), GB = Assets.byTag('tile', 'group-b');
  if(!GA.length || !GB.length){ GA = T.slice(0, Math.ceil(T.length / 2)); GB = T.slice(Math.ceil(T.length / 2)); }
  var USEP = T.length >= 2 && GA.length && GB.length, PG = [GA, GB];
  var items = [], selected = null, placed = 0;
  var itemsBox = document.createElement('div'); itemsBox.id = 'sitems';
  var binsBox = document.createElement('div'); binsBox.id = 'sbins';
  field.appendChild(itemsBox); field.appendChild(binsBox);
  var order = []; for(var i = 0; i < P.count; i++){ order.push(i % 2); }
  for(var j = order.length - 1; j > 0; j--){ var k = Math.floor(rnd() * (j + 1)); var tmp = order[j]; order[j] = order[k]; order[k] = tmp; }
  var size = Math.min(15 * vmin, 70);
  order.forEach(function(g){
    var el = document.createElement('div'); el.className = 'sitem plate'; el.style.width = el.style.height = size + 'px'; el.style.fontSize = size * 0.6 + 'px';
    if(USEP){ var pl = PG[g], pa = pl[Math.floor(rnd() * pl.length)]; el.innerHTML = Assets.img(pa); el.style.padding = (size * 0.08) + 'px'; } else { var ge = groups[g].e, gx = Math.floor(rnd() * ge.length); el.innerHTML = Icons.html(ge[gx], gx + g * 3); el.setAttribute('data-e', ge[gx]); }
    var it = { el: el, g: g, done: false };
    el.addEventListener('click', function(){
      if(it.done){ return; }
      if(selected){ selected.el.classList.remove('sel'); }
      selected = (selected === it) ? null : it;
      if(selected){ it.el.classList.add('sel'); }
    });
    itemsBox.appendChild(el); items.push(it);
  });
  groups.forEach(function(gr, gi){
    var b = document.createElement('div'); b.className = 'sbin';
    b.innerHTML = '<div class="sbin-e"></div><div class="sbin-l"></div>';
    if(USEP){ b.firstChild.innerHTML = Assets.img(PG[gi][0]); } else { b.firstChild.innerHTML = Icons.html(gr.e[0], gi * 3); } b.lastChild.textContent = gr.label; b.style.setProperty('--gc', GCOL[gi]); b.firstChild.className = 'sbin-e plate';
    b.addEventListener('click', function(){
      if(!selected){ return; }
      if(selected.g === gi){
        var it = selected, el0 = it.el, a = el0.getBoundingClientRect(), t = b.getBoundingClientRect();
        it.done = true; el0.classList.remove('sel'); selected = null; placed++; scoreEl.textContent = placed + ' / ' + P.count;
        el0.style.transition = 'transform .34s cubic-bezier(.5,0,.9,.5),opacity .34s'; el0.style.zIndex = 5;
        el0.style.transform = 'translate(' + (t.left + t.width / 2 - a.left - a.width / 2) + 'px,' + (t.top + t.height / 2 - a.top - a.height / 2) + 'px) scale(.25)'; el0.style.opacity = 0;
        Sound.play('whoosh'); setTimeout(function(){ var q = Art.at(b); Art.burst(q.x, q.y, { colors: [GCOL[gi], Art.shade(GCOL[gi], 0.22), '#ffffff'], count: 12, size: 5, ring: 40 }); Art.pop(b); Sound.play('snap'); }, 300);
        if(placed >= P.count){ win(); }
      } else {
        var el = selected.el; el.classList.remove('sel'); selected = null; Sound.play('error'); Art.shake(el); b.classList.add('bad'); setTimeout(function(){ b.classList.remove('bad'); }, 350);
      }
    });
    binsBox.appendChild(b);
  });
  scoreEl.textContent = '0 / ' + P.count;
  if(window.Juice){ Juice.hint(function(){
    if(placed >= P.count){ return null; }
    if(selected){ return { from: binsBox.children[selected.g] }; }
    var it = items.filter(function(x){ return !x.done; })[0]; return it ? { from: it.el, then: binsBox.children[it.g] } : null;
  }); }
})();

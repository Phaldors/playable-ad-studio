/* Original mascot characters (SVG, our own design): blob, cat, bear, fox, robot, alien, knight. Expressions: idle, happy, sad, wow.
   Body colors are character-specific, accessories are from the theme's accent color. polished: gradient + shine, chunky: thick outline + flat. No idle animation. */
var Chars = (function(){
  var K = Art.chunky, uid = 0;
  var BASE = { blob: null, cat: '#f4a261', bear: '#b9825b', fox: '#f08a3c', robot: '#9fb3c8', alien: '#7ddf64', knight: '#b8c2cc' };
  var INK = '#1a1530';
  function accent(){ return getComputedStyle(document.documentElement).getPropertyValue('--accent').trim() || '#ffb703'; }
  function sk(c, w){ return K ? 'stroke="#0c0c1e" stroke-width="' + (w || 5) + '" stroke-linejoin="round" stroke-linecap="round"' : 'stroke="' + Art.shade(c, -0.32) + '" stroke-width="' + ((w || 5) * 0.5) + '" stroke-linejoin="round" stroke-linecap="round"'; }
  function fill(id, c){ return K ? c : 'url(#' + id + ')'; }
  function defs(id, c){ return K ? '' : '<radialGradient id="' + id + '" cx=".35" cy=".25" r=".95"><stop offset="0" stop-color="' + Art.shade(c, 0.22, -0.05) + '"/><stop offset=".5" stop-color="' + c + '"/><stop offset="1" stop-color="' + Art.shade(c, -0.18) + '"/></radialGradient>'; }
  function eye(x, y, m, r, ink){ ink = ink || INK;
    var o = '';
    if(m === 'happy'){ return '<path d="M' + (x - r * 0.85) + ' ' + (y + r * 0.3) + ' Q' + x + ' ' + (y - r * 1.2) + ' ' + (x + r * 0.85) + ' ' + (y + r * 0.3) + '" fill="none" stroke="' + ink + '" stroke-width="3.6" stroke-linecap="round"/>'; }
    var rr = m === 'wow' ? r * 1.15 : r;
    o += '<circle cx="' + x + '" cy="' + y + '" r="' + rr + '" fill="#fff" stroke="' + INK + '" stroke-width="1.6"/><circle cx="' + x + '" cy="' + (y + (m === 'sad' ? 1.2 : 0.4)) + '" r="' + (m === 'wow' ? rr * 0.34 : rr * 0.52) + '" fill="' + INK + '"/><circle cx="' + (x - rr * 0.18) + '" cy="' + (y - rr * 0.2) + '" r="' + rr * 0.17 + '" fill="#fff"/>';
    return o;
  }
  function face(m, cx, cy, d, r, ink){
    ink = ink || INK;
    var o = eye(cx - d, cy, m, r, ink) + eye(cx + d, cy, m, r, ink), my = cy + r * 2.1;
    if(m === 'sad'){ o += '<path d="M' + (cx - d - r) + ' ' + (cy - r * 0.95) + ' L' + (cx - d + r * 0.9) + ' ' + (cy - r * 1.35) + ' M' + (cx + d + r) + ' ' + (cy - r * 0.95) + ' L' + (cx + d - r * 0.9) + ' ' + (cy - r * 1.35) + '" stroke="' + ink + '" stroke-width="2.6" stroke-linecap="round"/><path d="M' + (cx + d + r * 0.5) + ' ' + (cy + r * 0.9) + ' q2 3 0 5 q-2 -2 0 -5z" fill="#7dd3fc"/>'; }
    if(m === 'idle'){ o += '<path d="M' + (cx - 6) + ' ' + my + ' Q' + cx + ' ' + (my + 5) + ' ' + (cx + 6) + ' ' + my + '" fill="none" stroke="' + ink + '" stroke-width="3" stroke-linecap="round"/>'; }
    if(m === 'happy'){ o += '<path d="M' + (cx - 9) + ' ' + (my - 1) + ' Q' + cx + ' ' + (my + 13) + ' ' + (cx + 9) + ' ' + (my - 1) + ' Z" fill="#7a1f3d" stroke="' + ink + '" stroke-width="2.4" stroke-linejoin="round"/><path d="M' + (cx - 4) + ' ' + (my + 6) + ' Q' + cx + ' ' + (my + 3) + ' ' + (cx + 4) + ' ' + (my + 6) + ' Q' + cx + ' ' + (my + 10) + ' ' + (cx - 4) + ' ' + (my + 6) + 'Z" fill="#ff7a93"/>'; }
    if(m === 'sad'){ o += '<path d="M' + (cx - 6) + ' ' + (my + 5) + ' Q' + cx + ' ' + (my - 1) + ' ' + (cx + 6) + ' ' + (my + 5) + '" fill="none" stroke="' + ink + '" stroke-width="3" stroke-linecap="round"/>'; }
    if(m === 'wow'){ o += '<ellipse cx="' + cx + '" cy="' + (my + 3) + '" rx="4.4" ry="5.6" fill="#7a1f3d" stroke="' + ink + '" stroke-width="2.2"/>'; }
    o += '<ellipse cx="' + (cx - d - 6) + '" cy="' + (cy + r * 1.6) + '" rx="5" ry="3" fill="#ff8fa3" opacity="' + (m === 'happy' ? 0.7 : 0.4) + '"/><ellipse cx="' + (cx + d + 6) + '" cy="' + (cy + r * 1.6) + '" rx="5" ry="3" fill="#ff8fa3" opacity="' + (m === 'happy' ? 0.7 : 0.4) + '"/>';
    return o;
  }
  var D = {
    blob: function(m, c, a, id){
      return '<path d="M14 72 C12 40 30 18 50 18 C70 18 88 40 86 72 C85 88 70 92 50 92 C30 92 15 88 14 72Z" fill="' + fill(id, c) + '" ' + sk(c) + '/>' +
        '<ellipse cx="34" cy="34" rx="9" ry="5" fill="#fff" opacity=".6" transform="rotate(-35 34 34)"/>' + face(m, 50, 56, 13, 7.5) + '<path d="M44 16 q2 -9 8 -9 q-1 6 -4 9z" fill="' + a + '" ' + sk(a, 3) + '/>';
    },
    cat: function(m, c, a, id){
      return '<path d="M20 44 L24 12 L44 26 Z M80 44 L76 12 L56 26 Z" fill="' + fill(id, c) + '" ' + sk(c) + '/><path d="M26 36 L28 20 L38 28Z M74 36 L72 20 L62 28Z" fill="' + a + '"/>' +
        '<ellipse cx="50" cy="58" rx="36" ry="32" fill="' + fill(id, c) + '" ' + sk(c) + '/><ellipse cx="50" cy="86" rx="20" ry="9" fill="' + fill(id, c) + '" ' + sk(c, 4) + '/>' +
        face(m, 50, 54, 14, 7.5) + '<path d="M47 65 L53 65 L50 69Z" fill="#ff7a93"/><path d="M26 62 L8 58 M26 67 L10 70 M74 62 L92 58 M74 67 L90 70" stroke="' + INK + '" stroke-width="1.8" stroke-linecap="round"/>' +
        '<path d="M50 90 q-8 -2 -10 6 q8 4 10 -2z" fill="' + a + '"/>';
    },
    bear: function(m, c, a, id){
      return '<circle cx="24" cy="26" r="13" fill="' + fill(id, c) + '" ' + sk(c) + '/><circle cx="76" cy="26" r="13" fill="' + fill(id, c) + '" ' + sk(c) + '/><circle cx="24" cy="26" r="6" fill="' + a + '"/><circle cx="76" cy="26" r="6" fill="' + a + '"/>' +
        '<circle cx="50" cy="52" r="34" fill="' + fill(id, c) + '" ' + sk(c) + '/><ellipse cx="50" cy="86" rx="21" ry="9" fill="' + fill(id, c) + '" ' + sk(c, 4) + '/>' +
        '<ellipse cx="50" cy="64" rx="15" ry="11" fill="#f6dcc0" stroke="' + Art.shade(c, -0.3) + '" stroke-width="1.4"/>' + face(m, 50, 50, 14, 7).replace(/<path d="M[^"]*" fill="none"[^>]*stroke-width="3" stroke-linecap="round"\/>/, '') + '<ellipse cx="50" cy="60" rx="5" ry="3.6" fill="' + INK + '"/>' +
        (m === 'happy' ? '' : '<path d="M50 63.6 L50 67 M44 69 Q50 ' + (m === 'sad' ? 65 : 73) + ' 56 69" fill="none" stroke="' + INK + '" stroke-width="2.4" stroke-linecap="round"/>') + '<path d="M40 88 L50 84 L60 88 L56 94 L50 91 L44 94Z" fill="' + a + '"/>';
    },
    fox: function(m, c, a, id){
      return '<path d="M16 50 L18 8 L44 28Z M84 50 L82 8 L56 28Z" fill="' + fill(id, c) + '" ' + sk(c) + '/><path d="M22 38 L22 20 L36 29Z M78 38 L78 20 L64 29Z" fill="#3a2a2a"/>' +
        '<path d="M10 60 Q10 30 50 28 Q90 30 90 60 Q90 86 50 90 Q10 86 10 60Z" fill="' + fill(id, c) + '" ' + sk(c) + '/><path d="M10 62 Q30 58 50 80 Q70 58 90 62 Q88 86 50 90 Q12 86 10 62Z" fill="#fff7ee" opacity=".95"/>' +
        face(m, 50, 52, 15, 7.2) + '<ellipse cx="50" cy="68" rx="4.4" ry="3.2" fill="' + INK + '"/><path d="M50 71 q-4 4 -9 1 M50 71 q4 4 9 1" fill="none" stroke="' + INK + '" stroke-width="2" stroke-linecap="round"/>' +
        '<path d="M42 92 L50 87 L58 92 L50 97Z" fill="' + a + '"/>';
    },
    robot: function(m, c, a, id){
      return '<rect x="47" y="6" width="6" height="14" fill="' + Art.shade(c, -0.15) + '" ' + sk(c, 3) + '/><circle cx="50" cy="7" r="6" fill="' + a + '" ' + sk(a, 3.5) + '/><circle cx="48" cy="5" r="2" fill="#fff" opacity=".8"/>' +
        '<rect x="14" y="20" width="72" height="60" rx="18" fill="' + fill(id, c) + '" ' + sk(c) + '/><rect x="6" y="40" width="9" height="20" rx="4" fill="' + a + '" ' + sk(a, 3.5) + '/><rect x="85" y="40" width="9" height="20" rx="4" fill="' + a + '" ' + sk(a, 3.5) + '/>' +
        '<rect x="22" y="30" width="56" height="38" rx="12" fill="#14223a" stroke="' + Art.shade(c, -0.3) + '" stroke-width="2"/>' + face(m, 50, 47, 14, 6.5, '#c8fbff').replace(/#ff8fa3/g, a) + '<ellipse cx="34" cy="38" rx="9" ry="3.4" fill="#fff" opacity=".18" transform="rotate(-16 34 38)"/>' +
        '<rect x="34" y="82" width="32" height="12" rx="5" fill="' + fill(id, c) + '" ' + sk(c, 4) + '/><circle cx="42" cy="88" r="2" fill="' + a + '"/><circle cx="50" cy="88" r="2" fill="' + a + '"/><circle cx="58" cy="88" r="2" fill="' + a + '"/>';
    },
    alien: function(m, c, a, id){
      var fe = function(x, rot){ return '<ellipse cx="' + x + '" cy="52" rx="' + (m === 'happy' ? 7 : 10) + '" ry="' + (m === 'happy' ? 3.5 : 13) + '" fill="#1b1030" transform="rotate(' + rot + ' ' + x + ' 52)"/>' + (m === 'happy' ? '' : '<ellipse cx="' + (x - 3) + '" cy="46" rx="3.2" ry="4.6" fill="#fff" opacity=".85"/>'); };
      return '<path d="M38 18 Q30 4 22 6 M62 18 Q70 4 78 6" fill="none" stroke="' + Art.shade(c, -0.25) + '" stroke-width="3.4" stroke-linecap="round"/><circle cx="22" cy="6" r="5.5" fill="' + a + '" ' + sk(a, 3) + '/><circle cx="78" cy="6" r="5.5" fill="' + a + '" ' + sk(a, 3) + '/>' +
        '<ellipse cx="50" cy="48" rx="31" ry="34" fill="' + fill(id, c) + '" ' + sk(c) + '/><ellipse cx="50" cy="88" rx="16" ry="8" fill="' + fill(id, c) + '" ' + sk(c, 4) + '/>' + fe(36, -18) + fe(64, 18) +
        (m === 'wow' ? '<ellipse cx="50" cy="73" rx="3.6" ry="4.4" fill="#1b1030"/>' : m === 'sad' ? '<path d="M43 75 Q50 70 57 75" fill="none" stroke="#1b1030" stroke-width="2.6" stroke-linecap="round"/>' : '<path d="M42 72 Q50 ' + (m === 'happy' ? 82 : 77) + ' 58 72" fill="none" stroke="#1b1030" stroke-width="2.6" stroke-linecap="round"/>') +
        '<ellipse cx="33" cy="28" rx="7" ry="4" fill="#fff" opacity=".4" transform="rotate(-30 33 28)"/>';
    },
    knight: function(m, c, a, id){
      return '<path d="M50 4 Q64 -2 72 12 Q60 8 50 14Z" fill="' + a + '" ' + sk(a, 3.5) + '/><path d="M16 56 Q16 16 50 14 Q84 16 84 56 L84 74 Q84 82 50 84 Q16 82 16 74Z" fill="' + fill(id, c) + '" ' + sk(c) + '/>' +
        '<path d="M26 40 L74 40 L74 62 Q74 70 50 70 Q26 70 26 62Z" fill="#1c1f2b" stroke="' + Art.shade(c, -0.3) + '" stroke-width="2"/>' + face(m, 50, 53, 12, 5.6, '#c8fbff').replace(/<ellipse[^>]*#ff8fa3[^>]*\/>/g, '') +
        '<path d="M50 16 L50 38" stroke="' + Art.shade(c, -0.22) + '" stroke-width="3"/><ellipse cx="32" cy="26" rx="7" ry="3.4" fill="#fff" opacity=".5" transform="rotate(-25 32 26)"/><circle cx="26" cy="74" r="2.2" fill="' + Art.shade(c, -0.25) + '"/><circle cx="74" cy="74" r="2.2" fill="' + Art.shade(c, -0.25) + '"/>' +
        '<path d="M34 88 L50 82 L66 88 L62 96 L50 92 L38 96Z" fill="' + a + '" ' + sk(a, 3) + '/>';
    }
  };
  var SP; function sprites(){ if(SP === undefined){ SP = null; try{ var el = document.getElementById('ad-mascot'); if(el){ SP = JSON.parse(el.textContent); } }catch(e){} } return SP; }
  function svg(name, mood, px, crop){
    if(name === 'pack'){ var l = Assets.byTag('character', mood || 'idle'); var a = l[0] || Assets.byTag('character', 'idle')[0] || Assets.list('character')[0]; return a ? Assets.img(a, typeof px === 'number' ? px + 'px' : px) : ''; }
    var sp = sprites(); if(sp && sp[mood || 'idle'] && D[name]){ var w = typeof px === 'number' ? px + 'px' : px; return '<img class="mx-img" alt="" draggable="false" src="' + sp[mood || 'idle'] + '" style="display:block;width:' + w + ';height:' + w + ';object-fit:contain">'; }
    if(!D[name]){ return ''; }
    var a = accent(), base = BASE[name] || a, id = 'ch' + (uid++);
    var body = D[name](mood || 'idle', base, a, id);
    return '<svg viewBox="' + (crop ? '8 0 84 84' : '0 0 100 100') + '" width="' + px + '" height="' + px + '" style="display:block;overflow:visible"><defs>' + defs(id, base) + '</defs>' + body + '</svg>';
  }
  var NAMES = Object.keys(D); if(Assets.has('character')){ NAMES.push('pack'); }
  return { svg: svg, names: NAMES, sprite: function(n){ if(n === 'pack'){ return Assets.has('character'); } var sp = sprites(); return !!(sp && D[n] && sp.idle); } };
})();

/* Mascot: badge in title box (happy/surprised when score increases, sad when it decreases), large celebration above CTA when game ends. Generally follows score text: no module-specific code required. */
var Mascot = (function(){
  var cfg = JSON.parse(document.getElementById('ad-config').textContent), name = cfg.character, noop = { mood: function(){}, name: 'none' };
  if(name === 'pack' && !Assets.has('character')){ name = 'fox'; }
  if(!name || name === 'none' || Chars.names.indexOf(name) < 0){ return noop; }
  var hud = document.getElementById('hud'), score = document.getElementById('score'), cur = 'idle', timer = null;
  document.body.classList.add('has-mascot');
  var spr = Chars.sprite(name); if(spr){ document.body.classList.add('has-sprite'); }
  var av = document.createElement('div'); av.id = 'mascot'; if(spr){ av.className = 'sprm' } av.innerHTML = Chars.svg(name, 'idle', '100%', true);
  // Mascot not in header box: stands below the game area, at the top edge of the CTA (large, responsive character); header box remains simple.
  document.body.appendChild(av); document.body.classList.add('mascot-out');
  var ctaEl = document.getElementById('cta');
  // flagship games, portrait: the mascot stands on top of the board and speaks the hook in a bubble. The class is set before the game
  // measures its play field, so the board makes room; the game's own top bar (created after this) is what the mascot stands on.
  var PERCH = { match3: '.m3-hud', block_blast: '.bb-hud', merge_up: '.mu-info', bottle_sort: '.bs-hud' }[cfg.module], hookBox = document.getElementById('hook');
  if(PERCH){ document.body.classList.add('masc-top'); setTimeout(place, 0); }
  function perch(){
    var bar = document.querySelector(PERCH); if(!bar){ return false; }
    var t = bar.getBoundingClientRect().top, h = av.offsetHeight;
    av.style.bottom = 'auto'; av.style.top = Math.round(t - h - 6) + 'px';
    if(hookBox && !document.body.classList.contains('ended')){ hookBox.style.left = (av.offsetWidth + 18) + 'px'; hookBox.style.top = Math.round(t - h / 2 - hookBox.offsetHeight / 2) + 'px'; }
    return true;
  }
  function place(){ if(!ctaEl){ return; } if(window.innerWidth > window.innerHeight){ av.style.top = 'auto'; av.style.bottom = '4px'; if(hookBox){ hookBox.style.left = hookBox.style.top = ''; } return; } if(PERCH && perch()){ return; } var r = ctaEl.getBoundingClientRect(); if(r.height){ av.style.bottom = Math.max(0, Math.round(window.innerHeight - r.top - 2)) + 'px'; } }
  place(); window.addEventListener('resize', place); setTimeout(place, 500); setTimeout(place, 1500);
  function set(m, ms){
    cur = m; av.innerHTML = Chars.svg(name, m, '100%', true); av.classList.remove('mx-happy', 'mx-sad', 'mx-wow'); void av.offsetWidth;
    if(m === 'happy' || m === 'sad' || m === 'wow'){ av.classList.add('mx-' + (m === 'wow' ? 'happy' : m)); }
    if(timer){ clearTimeout(timer); timer = null; }
    if(ms){ timer = setTimeout(function(){ cur = 'idle'; av.innerHTML = Chars.svg(name, 'idle', '100%', true); }, ms); }
  }
  function num(t){ var m = /\d+/.exec(t || ''); return m ? parseInt(m[0], 10) : 0; }
  var last = num(score && score.textContent);
  if(score){ new MutationObserver(function(){ var n = num(score.textContent), d = n - last; if(d >= 80 && (name !== 'pack' || Assets.byTag('character', 'wow').length)){ set('wow', 1000); } else if(d > 0){ set('happy', 900); } else if(d < 0){ set('sad', 900); } last = n; }).observe(score, { childList: true, characterData: true, subtree: true }); }
  var hero = null;
  new MutationObserver(function(){
    if(document.body.classList.contains('ended') && !hero && !document.getElementById('hero')){
      var lost = document.body.classList.contains('lost');      // losing: sad/crying mascot (tear drops CSS), winning: happy
      hero = document.createElement('div'); hero.id = 'hero'; if(lost){ hero.className = 'sad'; }
      hero.innerHTML = Chars.svg(name, lost ? 'sad' : 'happy', '100%', false) + (lost ? '<i class="tear t1"></i><i class="tear t2"></i>' : ''); document.body.appendChild(hero); set(lost ? 'sad' : 'happy');
    }
  }).observe(document.body, { attributes: true, attributeFilter: ['class'] });
  return { mood: set, name: name };
})();

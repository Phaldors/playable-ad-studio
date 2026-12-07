/* Ortak efekt motoru: canvas parçacıkları, konfeti, uçan yazı. Tohumlu rastgele (deterministik tekrar oynatma). Yalnızca parçacık varken çizer (boşta ekran değişmez). */
var Art = (function(){
  var cfg = JSON.parse(document.getElementById('ad-config').textContent);
  var cv = document.getElementById('fx'), cx = cv.getContext('2d'), P = [], running = false, last = 0, dpr = Math.min(window.devicePixelRatio || 1, 2);
  var seed = (cfg.seed >>> 0) ^ 0x9E3779B9;
  function rnd(){ seed = (seed + 0x6D2B79F5) >>> 0; var t = seed; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }
  function size(){ cv.width = Math.round(innerWidth * dpr); cv.height = Math.round(innerHeight * dpr); }
  size(); window.addEventListener('resize', size);
  /* Yön/boyut değişimi (telefon yan çevrildi, önizlemede tablet yatay seçildi): oyunlar yerleşimi yüklenirken hesaplar; boyut belirgin değiştiyse sahneyi yeniden kur (tohumlu: aynı başlangıç).
     Bitiş ekranında (CTA ortada) yeniden yükleme yok: orada CSS zaten ortalar. */
  (function(){ var w0 = innerWidth, h0 = innerHeight, tm = 0;
    window.addEventListener('resize', function(){ clearTimeout(tm); tm = setTimeout(function(){
      var w = innerWidth, h = innerHeight; if(document.body.classList.contains('ended')){ return; }
      if(Math.abs(w - w0) / w0 > 0.05 || Math.abs(h - h0) / h0 > 0.12 || (w > h) !== (w0 > h0)){ location.reload(); } }, 250); }); })();
  try{ document.fonts.load('700 20px AdFont'); }catch(e){}
  var css = getComputedStyle(document.documentElement);
  function v(n, d){ return (css.getPropertyValue('--' + n) || d || '#ffffff').trim(); }
  var PAL = [v('acc-hi'), v('accent'), v('fg'), v('cta-hi'), '#ffffff'];
  function add(p){ P.push(p); if(!running){ running = true; last = performance.now(); requestAnimationFrame(loop); } }
  function star(c, r){ c.beginPath(); for(var i = 0; i < 10; i++){ var a = i * Math.PI / 5 - Math.PI / 2, rr = i % 2 ? r * 0.45 : r; c.lineTo(Math.cos(a) * rr, Math.sin(a) * rr); } c.closePath(); c.fill(); }
  function loop(now){
    var dt = Math.min((now - last) / 1000, 0.05); last = now;
    cx.setTransform(dpr, 0, 0, dpr, 0, 0); cx.clearRect(0, 0, innerWidth, innerHeight);
    for(var i = P.length - 1; i >= 0; i--){
      var p = P[i]; p.t += dt;
      if(p.t >= p.life){ P.splice(i, 1); continue; }
      var k = p.t / p.life;
      if(p.kind === 'ring'){
        cx.globalAlpha = 1 - k; cx.strokeStyle = p.color; cx.lineWidth = 4 * (1 - k) + 1; cx.beginPath(); cx.arc(p.x, p.y, Math.max(0.1, p.r0 + (p.r1 - p.r0) * k), 0, 7); cx.stroke(); continue;
      }
      if(p.kind === 'text'){
        p.y += p.vy * dt; cx.globalAlpha = k < 0.7 ? 1 : 1 - (k - 0.7) / 0.3; cx.font = '700 ' + p.size + 'px "AdFont","Arial Rounded MT Bold",system-ui,sans-serif'; cx.textAlign = 'center';
        cx.lineWidth = 5; cx.strokeStyle = 'rgba(0,0,0,.55)'; cx.strokeText(p.text, p.x, p.y); cx.fillStyle = p.color; cx.fillText(p.text, p.x, p.y); continue;
      }
      p.vy += p.g * dt; p.x += p.vx * dt; p.y += p.vy * dt; p.rot += p.vr * dt;
      cx.globalAlpha = Math.max(0, 1 - k * k); cx.fillStyle = p.color; cx.save(); cx.translate(p.x, p.y); cx.rotate(p.rot);
      if(p.kind === 'star'){ star(cx, p.size); } else if(p.kind === 'rect'){ cx.fillRect(-p.size, -p.size * 0.5, p.size * 2, p.size); if(p.outline){ cx.lineWidth = 2; cx.strokeStyle = '#0c0c1e'; cx.strokeRect(-p.size, -p.size * 0.5, p.size * 2, p.size); } }
      else if(p.kind === 'glint'){ var gr = p.size * 1.6 * (1 - k * 0.4); cx.beginPath(); cx.moveTo(0, -gr); cx.lineTo(gr * 0.2, 0); cx.lineTo(0, gr); cx.lineTo(-gr * 0.2, 0); cx.closePath(); cx.moveTo(-gr, 0); cx.lineTo(0, -gr * 0.2); cx.lineTo(gr, 0); cx.lineTo(0, gr * 0.2); cx.closePath(); cx.fill(); }
      else if(p.kind === 'drop'){ var dr = p.size * (1 - k * 0.35); cx.rotate(-p.rot + Math.atan2(p.vy, p.vx) + Math.PI / 2); cx.beginPath(); cx.ellipse(0, 0, dr * 0.85, dr * (1 + Math.min(0.55, Math.abs(p.vy) / 900)), 0, 0, 7); cx.fill(); cx.fillStyle = 'rgba(255,255,255,.75)'; cx.beginPath(); cx.arc(-dr * 0.25, -dr * 0.3, dr * 0.28, 0, 7); cx.fill(); }
      else { cx.beginPath(); cx.arc(0, 0, p.size * (1 - k * 0.5), 0, 7); cx.fill(); }
      cx.restore();
    }
    cx.globalAlpha = 1;
    if(P.length){ requestAnimationFrame(loop); } else { running = false; cx.setTransform(1, 0, 0, 1, 0, 0); cx.clearRect(0, 0, cv.width, cv.height); }
  }
  function h2l(hex){ var r = parseInt(hex.substr(1, 2), 16) / 255, g = parseInt(hex.substr(3, 2), 16) / 255, b = parseInt(hex.substr(5, 2), 16) / 255, mx = Math.max(r, g, b), mn = Math.min(r, g, b), l = (mx + mn) / 2, h = 0, s = 0;
    if(mx !== mn){ var d = mx - mn; s = l > 0.5 ? d / (2 - mx - mn) : d / (mx + mn); h = mx === r ? (g - b) / d + (g < b ? 6 : 0) : mx === g ? (b - r) / d + 2 : (r - g) / d + 4; h /= 6; } return [h, s, l]; }
  function l2h(h, s, l){ function f(p, q, t){ if(t < 0){ t += 1; } if(t > 1){ t -= 1; } return t < 1 / 6 ? p + (q - p) * 6 * t : t < 1 / 2 ? q : t < 2 / 3 ? p + (q - p) * (2 / 3 - t) * 6 : p; }
    var q = l < 0.5 ? l * (1 + s) : l + s - l * s, p = 2 * l - q, c = [f(p, q, h + 1 / 3), f(p, q, h), f(p, q, h - 1 / 3)];
    return '#' + c.map(function(x){ var n = Math.round(Math.max(0, Math.min(1, x)) * 255).toString(16); return n.length < 2 ? '0' + n : n; }).join(''); }
  function shade(hex, dl, ds){ var a = h2l(hex); return l2h(a[0], Math.max(0, Math.min(1, a[1] + (ds || 0))), Math.max(0, Math.min(1, a[2] + dl))); }
  // Çizilmiş mücevher/şekil. polished: yontulmuş facet'ler (ışık sol üstten), chunky: kalın konturlu tombul şekil + parlama noktası.
  var CHUNKY = document.body.classList.contains('st-chunky'), JELLY = document.body.classList.contains('st-jelly');
  function poly(pts, fill, stroke, sw){ return '<polygon points="' + pts.map(function(q){ return q[0].toFixed(1) + ',' + q[1].toFixed(1); }).join(' ') + '" fill="' + fill + '"' + (stroke ? ' stroke="' + stroke + '" stroke-width="' + sw + '" stroke-linejoin="round"' : '') + '/>'; }
  function ngon(n, r, rot){ var o = []; for(var i = 0; i < n; i++){ var a = rot + i * 2 * Math.PI / n; o.push([50 + r * Math.cos(a), 50 + r * Math.sin(a)]); } return o; }
  function gem(i, c, px){
    var kind = i % 5, out = '', dk = shade(c, -0.34), CH = CHUNKY;
    var N = [6, 0, 8, 5, 4][kind], pts;
    if(kind === 1){ pts = [[50, 4], [95, 38], [50, 96], [5, 38]]; } else { pts = ngon(N, 44, kind === 4 ? Math.PI / 4 : -Math.PI / 2); }
    if(JELLY){
      // jelly: same five silhouettes (colour-blind safe) but soft: rounded corners via a thick round-joined stroke, radial body, big wet highlight, warm rim glow
      var gid = 'jg' + kind, jhi = shade(c, 0.4, -0.04), jlo = shade(c, -0.2);
      out = '<defs><radialGradient id="' + gid + '" cx=".36" cy=".3" r=".85"><stop offset="0" stop-color="' + jhi + '"/><stop offset=".5" stop-color="' + c + '"/><stop offset="1" stop-color="' + jlo + '"/></radialGradient></defs>' +
        '<g transform="translate(50 50) scale(.86) translate(-50 -50)">' + poly(pts, 'url(#' + gid + ')', 'url(#' + gid + ')', 14) +
        '<ellipse cx="36" cy="27" rx="16" ry="8.5" fill="#fff" opacity=".72" transform="rotate(-30 36 27)"/><ellipse cx="66" cy="72" rx="9" ry="4.5" fill="#fff" opacity=".28" transform="rotate(-30 66 72)"/><circle cx="62" cy="30" r="3.2" fill="#fff" opacity=".85"/></g>';
    } else if(CH){
      var body = poly(pts, 'url(#g' + kind + ')', '#0c0c1e', 7);
      out = '<defs><linearGradient id="g' + kind + '" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="' + shade(c, 0.2, -0.05) + '"/><stop offset=".55" stop-color="' + c + '"/><stop offset="1" stop-color="' + shade(c, -0.16) + '"/></linearGradient></defs>' + body +
        '<ellipse cx="34" cy="30" rx="11" ry="7" fill="#fff" opacity=".75" transform="rotate(-28 34 30)"/>';
    } else {
      var lx = -Math.SQRT1_2, ly = -Math.SQRT1_2;
      if(kind === 1){
        var A = pts[0], B = pts[1], C = pts[2], D = pts[3], L = [28, 38], R = [72, 38];
        out += poly([A, L, R], shade(c, 0.3, -0.1)) + poly([A, D, L], shade(c, 0.16)) + poly([A, B, R], c) + poly([D, L, C], c) + poly([L, R, C], shade(c, -0.16)) + poly([R, B, C], shade(c, -0.26));
        out += poly(pts, 'none', dk, 3.5);
      } else {
        for(var k = 0; k < N; k++){
          var a1 = pts[k], a2 = pts[(k + 1) % N], mx = (a1[0] + a2[0]) / 2 - 50, my = (a1[1] + a2[1]) / 2 - 50, d = Math.hypot(mx, my), dot = (mx * lx + my * ly) / d;
          out += poly([a1, a2, [50, 50]], shade(c, 0.34 * dot - 0.02, dot > 0 ? -0.05 : 0));
        }
        out += poly(ngon(N, 22, kind === 4 ? Math.PI / 4 : -Math.PI / 2), 'rgba(255,255,255,.18)', 'rgba(255,255,255,.35)', 1.2) + poly(pts, 'none', dk, 3.5);
      }
      out += '<ellipse cx="33" cy="27" rx="10" ry="5.5" fill="#fff" opacity=".8" transform="rotate(-32 33 27)"/><path d="M72 20 l2.2 5.4 5.4 2.2 -5.4 2.2 -2.2 5.4 -2.2 -5.4 -5.4 -2.2 5.4 -2.2z" fill="#fff" opacity=".9"/>';
    }
    return '<svg viewBox="0 0 100 100" width="' + px + '" height="' + px + '" style="display:block;overflow:visible;filter:drop-shadow(0 3px 2px rgba(0,0,0,.35))">' + out + '</svg>';
  }
  function pick(a){ return a[Math.floor(rnd() * a.length)]; }
  /* kaybedince üzgün maskot (ağlayan): çizili karakter -> paket 'sad' görseli -> varsayılan blob */
  (function(){ if(!window.MutationObserver){ return; }
    new MutationObserver(function(){
      if(!document.body.classList.contains('ended') || !document.body.classList.contains('lost') || document.body.classList.contains('has-mascot') || document.getElementById('hero')){ return; }
      var h = document.createElement('div'); h.id = 'hero'; h.className = 'sad'; var nm = cfg.character && cfg.character !== 'none' && cfg.character !== 'pack' ? cfg.character : 'blob', html = '';
      if(cfg.character !== 'none' && window.Assets && Assets.has('character')){ var sad = Assets.byTag('character', 'sad'); html = Assets.img((sad[0] || Assets.pick('character', 0)), '100%'); }
      else if(window.Chars){ html = Chars.svg(nm, 'sad', '100%', false); }
      var noMascot = nm === 'blob' && !(cfg.character !== 'none' && window.Assets && Assets.has('character'));   /* sarı blob yedek yüz: kötü duruyor, yerine Try again kartı */
      if(document.body.classList.contains('pk-flat') || noMascot){ h.className = 'sad tryagain'; h.innerHTML = '<div class="ta-card"><i class="ta-ic"><svg viewBox="0 0 24 24" width="100%" height="100%"><path d="M18.4 8.2A7.4 7.4 0 1 0 19.4 13" fill="none" stroke="#fff" stroke-width="2.8" stroke-linecap="round"/><path d="M19.2 3.6v5.4h-5.4" fill="none" stroke="#fff" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/></svg></i><b>' + I18n.t('Try again') + '</b></div>'; }   /* hyper-casual: yüz yok, düz "Try again" yazısı */
      else { h.innerHTML = html + '<i class="tear t1"></i><i class="tear t2"></i>'; }
      document.body.appendChild(h);
      var tc = h.querySelector('.ta-card'); if(tc){ tc.addEventListener('click', function(e){ e.stopPropagation(); if(window.Sound){ Sound.play('tap'); } if(window.AD && AD.openStore){ AD.openStore(); } }); }   /* "Try again" kartı CTA ile aynı yere gider: mağaza sayfası (yalnız dokunuşla) */
    }).observe(document.body, { attributes: true, attributeFilter: ['class'] }); })();
  (function(){ var sc = document.getElementById('score'); if(sc && window.MutationObserver){ var lastTxt = sc.textContent; new MutationObserver(function(){ if(sc.textContent !== lastTxt){ lastTxt = sc.textContent; sc.classList.remove('pop'); void sc.offsetWidth; sc.classList.add('pop'); } }).observe(sc, { childList: true, characterData: true, subtree: true }); } })();
  return {
    pal: PAL, rnd: rnd, shade: shade, gem: gem, chunky: CHUNKY, isJelly: JELLY, hsl: function(h, s2, l){ return l2h(((h % 360) + 360) % 360 / 360, Math.max(0, Math.min(1, s2)), Math.max(0, Math.min(1, l))); }, hslOf: h2l,
    jelly: function(el, c){ el.classList.add('jelly'); el.style.setProperty('--c', c); el.style.setProperty('--hi', shade(c, 0.22, -0.05)); el.style.setProperty('--lo', shade(c, -0.16)); el.style.setProperty('--deep', shade(c, -0.3)); },
    at: function(el){ var r = el.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2, w: r.width, h: r.height }; },
    burst: function(x, y, o){
      o = o || {}; var n = o.count || 14, cols = o.colors || PAL, sp = o.speed || 220;
      var fv = o.flavor ? (JELLY ? 'jelly' : CHUNKY ? 'chunky' : 'royal') : '';
      if(fv){ n = Math.round(n * 1.5); }
      if(document.body.classList.contains('lite')){ n = Math.ceil(n * 0.4); }   // zayıf cihazda parçacık sayısı düşer   // opt-in: jelly drops, royal gold glints, chunky outlined confetti
      for(var i = 0; i < n; i++){ var a = rnd() * 6.2832, s = sp * (0.4 + rnd() * 0.8);
        var kd = fv === 'jelly' ? 'drop' : fv === 'chunky' ? 'rect' : fv === 'royal' ? (rnd() < 0.6 ? 'glint' : 'dot') : (rnd() < 0.35 ? 'star' : 'dot');
        add({ kind: kd, outline: fv === 'chunky', x: x, y: y, vx: Math.cos(a) * s, vy: Math.sin(a) * s - 60, g: fv === 'jelly' ? 700 : 520, t: 0, life: (fv === 'jelly' ? 0.6 : 0.45) + rnd() * 0.35, size: (o.size || 5) * (fv === 'jelly' ? 2.1 : fv === 'royal' ? 1.7 : fv === 'chunky' ? 1.5 : 1) * (0.6 + rnd() * 0.8), color: pick(cols), rot: rnd() * 6, vr: (rnd() - 0.5) * 12 }); }
      add({ kind: 'ring', x: x, y: y, t: 0, life: 0.35, r0: 4, r1: (o.ring || 34), color: cols[0] });
    },
    text: function(x, y, str, color, sz, tag){ if(tag){ for(var i = P.length - 1; i >= 0; i--){ if(P[i].kind === 'text' && P[i].tag === tag){ P.splice(i, 1); } } } add({ kind: 'text', tag: tag || '', x: x, y: y, vy: -70, t: 0, life: 0.9, text: I18n.t(str), color: color || '#fff', size: sz || 26 }); },
    confetti: function(){
      for(var i = 0; i < 70; i++){ add({ kind: rnd() < 0.5 ? 'rect' : 'star', x: rnd() * innerWidth, y: -10 - rnd() * 80, vx: (rnd() - 0.5) * 160, vy: 40 + rnd() * 140, g: 260, t: 0, life: 1.6 + rnd() * 0.9, size: 4 + rnd() * 5, color: pick(PAL.concat(['#ff5d8f', '#ffd23f', '#4cc9f0'])), rot: rnd() * 6, vr: (rnd() - 0.5) * 14 }); }
    },
    /* kaybetme: üzgün/ağlayan maskot + doğrudan bitiş ekranı (CTA ortada). Mağaza kendiliğinden AÇILMAZ: yalnız dokunuşla (ağ politikası + G10). */
    lose: function(msg){
      if(document.body.classList.contains('ended')){ return; }
      document.body.classList.add('lost'); var h = document.getElementById('hook'), sc = document.getElementById('score'), m = sc && /(\d+)\s*\/\s*(\d+)/.exec(sc.textContent);
      if(m && +m[2] > 0 && +m[1] / +m[2] >= 0.6 && +m[1] < +m[2]){ msg = I18n.t('So close! {n} more to go', +m[2] - +m[1]); }      // "az kalsın": hedefin %60+ yapıldıysa özel mesaj
      if(h && msg){ h.textContent = I18n.t(msg); }
      document.getElementById('cta').classList.add('pulse');
    },
    shake: function(el){ el.classList.remove('nope'); void el.offsetWidth; el.classList.add('nope'); },
    pop: function(el){ el.classList.remove('pop'); void el.offsetWidth; el.classList.add('pop'); }
  };
})();
/* Lite mod: ilk saniyelerde kare süresi uzunsa (zayıf telefon, düşük GPU) ağır efektler (filtre, karışım, parçacık) kapanır; ?lite=1 zorlar, ?lite=0 kapatır. Oyun mantığına dokunmaz. */
(function(){
  var q = /[?&]lite=([01])/.exec(location.search || ''); if(q && q[1] === '0'){ return; }
  function on(){ document.body.classList.add('lite'); }
  if(q && q[1] === '1'){ on(); return; }
  if((navigator.deviceMemory && navigator.deviceMemory <= 2) || (navigator.hardwareConcurrency && navigator.hardwareConcurrency <= 2)){ on(); return; }
  var n = 0, last = 0, ds = [];
  function f(t){ if(last){ ds.push(t - last); } last = t; if(++n < 30){ requestAnimationFrame(f); return; } ds.sort(function(a, b){ return a - b; }); if(ds[ds.length >> 1] > 26){ on(); } }
  setTimeout(function(){ requestAnimationFrame(f); }, 900);
})();
/* ?perf=1: telefonda ölçüm için küçük bir gösterge (fps, dokunuştan sonraki kareye kadar geçen süre, uzun görevler, lite). Yalnız bu parametreyle çalışır. */
(function(){
  if(!/[?&]perf=1/.test(location.search || '')){ return; }
  var box = document.createElement('div'); box.style.cssText = 'position:fixed;left:4px;top:4px;z-index:2147483647;padding:4px 6px;border-radius:6px;background:rgba(0,0,0,.75);color:#7CFC9A;font:11px/1.3 monospace;pointer-events:none;white-space:pre';
  document.body.appendChild(box);
  var frames = 0, t0 = performance.now(), fps = 0, tapMs = 0, tapMax = 0, longs = 0, longMax = 0;
  function loop(){ frames++; var now = performance.now(); if(now - t0 >= 1000){ fps = Math.round(frames * 1000 / (now - t0)); frames = 0; t0 = now; paint(); } requestAnimationFrame(loop); }
  function paint(){ box.textContent = 'fps ' + fps + '  tap ' + Math.round(tapMs) + 'ms (max ' + Math.round(tapMax) + ')\nlong tasks ' + longs + ' (max ' + Math.round(longMax) + 'ms)  ' + (document.body.classList.contains('lite') ? 'LITE' : 'full'); }
  window.addEventListener('pointerdown', function(){ var t = performance.now(); requestAnimationFrame(function(){ requestAnimationFrame(function(){ tapMs = performance.now() - t; if(tapMs > tapMax){ tapMax = tapMs; } paint(); }); }); }, true);
  try{ new PerformanceObserver(function(l){ l.getEntries().forEach(function(e){ longs++; if(e.duration > longMax){ longMax = e.duration; } }); }).observe({ entryTypes: ['longtask'] }); }catch(e){}
  requestAnimationFrame(loop);
})();


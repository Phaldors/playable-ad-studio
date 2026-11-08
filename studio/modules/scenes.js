/* Temaya uygun arka plan sahneleri: statik SVG katmanları (idle animasyon yok). Renkler tema bg açıklığından türer; yerleşim tohumlu rastgele (deterministik). */
var Scenes = (function(){
  var cfg = JSON.parse(document.getElementById('ad-config').textContent);
  var MIN = cfg.decor === 'minimal';   // minimal: gök cisimleri (güneş/ay/gezegen), bulut ve baloncuk süsleri yok; zemin siluetleri kalır
  var HUE = { candy: 335, space: null, forest: 135, ocean: 200, desert: 36, castle: 262, city: 222 };
  function mk(seed){ return function(){ seed = (seed + 0x6D2B79F5) >>> 0; var t = seed; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  function f(n){ return Math.round(n * 10) / 10; }
  function hills(W, H, y0, amp, n, col, r, phase){ var d = 'M0 ' + H + ' L0 ' + f(y0 + Math.sin(phase) * amp); for(var i = 0; i <= 24; i++){ var x = W * i / 24; d += ' L' + f(x) + ' ' + f(y0 + Math.sin(phase + i * n) * amp * (0.6 + 0.4 * r())); } return '<path d="' + d + ' L' + W + ' ' + H + ' Z" fill="' + col + '"/>'; }
  function rect(x, y, w, h, c, rx, op){ return '<rect x="' + f(x) + '" y="' + f(y) + '" width="' + f(w) + '" height="' + f(h) + '" rx="' + (rx || 0) + '" fill="' + c + '"' + (op ? ' opacity="' + op + '"' : '') + '/>'; }
  function circ(x, y, r2, c, op){ return '<circle cx="' + f(x) + '" cy="' + f(y) + '" r="' + f(r2) + '" fill="' + c + '"' + (op ? ' opacity="' + op + '"' : '') + '/>'; }
  var S = {
    candy: function(W, H, u, r, C){
      var o = '';
      o += hills(W, H, H * 0.78, u * 5, 0.5, C.far, r, 0.4) + hills(W, H, H * 0.86, u * 4, 0.7, C.mid, r, 2.1) + hills(W, H, H * 0.94, u * 3, 0.9, C.near, r, 4.0);
      for(var i = 0; i < 5; i++){ var x = W * (0.08 + i * 0.22 + r() * 0.06), y = H * (0.80 + r() * 0.08), rr = u * (4 + r() * 3);
        o += '<rect x="' + f(x - 1.2) + '" y="' + f(y) + '" width="2.4" height="' + f(rr * 2.2) + '" fill="rgba(255,255,255,.55)"/>' + circ(x, y, rr, C.pop1) + circ(x, y, rr * 0.66, '#fff', 0.85) + circ(x, y, rr * 0.4, C.pop1) + circ(x, y, rr * 0.16, '#fff', 0.9); }
      for(var c = 0; c < (MIN ? 0 : 4); c++){ var cx = W * (0.12 + r() * 0.76), cy = H * (0.06 + r() * 0.07) + H * 0.08; o += '<g opacity=".5">' + circ(cx, cy, u * 5, '#fff') + circ(cx + u * 5, cy + u, u * 4, '#fff') + circ(cx - u * 5, cy + u, u * 3.6, '#fff') + '</g>'; }
      var cols = [C.pop1, C.pop2, C.pop3, '#ffffff'];
      for(var k = 0; k < 40; k++){ o += '<rect x="' + f(r() * W) + '" y="' + f(H * (0.7 + r() * 0.3)) + '" width="' + f(u * 1.3) + '" height="' + f(u * 0.5) + '" rx="' + f(u * 0.25) + '" fill="' + cols[k % 4] + '" opacity=".6" transform="rotate(' + f(r() * 180) + ' ' + f(r() * W) + ' ' + f(H * 0.8) + ')"/>'; }
      return o;
    },
    space: function(W, H, u, r, C){
      var o = '<defs><radialGradient id="nb1"><stop offset="0" stop-color="' + C.pop1 + '" stop-opacity=".45"/><stop offset="1" stop-color="' + C.pop1 + '" stop-opacity="0"/></radialGradient><radialGradient id="nb2"><stop offset="0" stop-color="' + C.pop2 + '" stop-opacity=".35"/><stop offset="1" stop-color="' + C.pop2 + '" stop-opacity="0"/></radialGradient></defs>';
      o += circ(W * 0.2, H * 0.3, u * 30, 'url(#nb1)') + circ(W * 0.85, H * 0.62, u * 34, 'url(#nb2)');
      for(var i = 0; i < 90; i++){ var x = r() * W, y = r() * H, s2 = r(); o += circ(x, y, s2 < 0.9 ? u * 0.3 : u * 0.6, '#fff', 0.3 + 0.6 * r()); if(s2 > 0.96){ o += '<path d="M' + f(x) + ' ' + f(y - u * 2) + ' L' + f(x + u * 0.4) + ' ' + f(y) + ' L' + f(x) + ' ' + f(y + u * 2) + ' L' + f(x - u * 0.4) + ' ' + f(y) + 'Z" fill="#fff" opacity=".85"/>'; } }
      var px = W * 0.82, pr = u * 11, py = Math.max(H * 0.2, pr * 1.7 + H * 0.12);
      if(!MIN){ o += '<g opacity=".95">' + circ(px, py, pr, C.pop3) + circ(px - pr * 0.3, py - pr * 0.3, pr * 0.5, '#ffffff', 0.18) + '<ellipse cx="' + f(px) + '" cy="' + f(py) + '" rx="' + f(pr * 1.7) + '" ry="' + f(pr * 0.4) + '" fill="none" stroke="' + C.pop1 + '" stroke-width="' + f(u * 1.2) + '" transform="rotate(-18 ' + f(px) + ' ' + f(py) + ')" opacity=".8"/></g>';
      o += circ(W * 0.12, H * 0.82, u * 6, C.pop2, 0.8) + circ(W * 0.1, H * 0.81, u * 1.2, 'rgba(0,0,0,.2)') + circ(W * 0.14, H * 0.84, u * 1.6, 'rgba(0,0,0,.2)'); }
      return o;
    },
    forest: function(W, H, u, r, C){
      var o = '<defs><linearGradient id="ray" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".25"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>';
      for(var i = 0; i < 4; i++){ var x = W * (0.1 + i * 0.25 + r() * 0.1); o += '<polygon points="' + f(x) + ',0 ' + f(x + u * 4) + ',0 ' + f(x + u * 16) + ',' + f(H * 0.75) + ' ' + f(x - u * 8) + ',' + f(H * 0.75) + '" fill="url(#ray)"/>'; }
      function trees(y, sc, col, n){ var t = ''; for(var k = 0; k < n; k++){ var x = (k + r() * 0.6) * W / n, h = u * sc * (4 + r() * 3), w = h * 0.55;
        t += '<polygon points="' + f(x) + ',' + f(y - h) + ' ' + f(x + w) + ',' + f(y) + ' ' + f(x - w) + ',' + f(y) + '" fill="' + col + '"/><polygon points="' + f(x) + ',' + f(y - h * 1.35) + ' ' + f(x + w * 0.72) + ',' + f(y - h * 0.45) + ' ' + f(x - w * 0.72) + ',' + f(y - h * 0.45) + '" fill="' + col + '"/>'; } return t; }
      o += hills(W, H, H * 0.74, u * 4, 0.6, C.far, r, 1) + trees(H * 0.8, 1.4, C.far, 9) + hills(W, H, H * 0.84, u * 3, 0.8, C.mid, r, 2) + trees(H * 0.9, 1.9, C.mid, 7) + hills(W, H, H * 0.94, u * 2, 1, C.near, r, 3);
      for(var g = 0; g < 14; g++){ o += circ(r() * W, H * (0.4 + r() * 0.4), u * 0.45, '#fff6a8', 0.7); }
      return o;
    },
    ocean: function(W, H, u, r, C){
      var o = '<defs><linearGradient id="ray" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".28"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>';
      for(var i = 0; i < 5; i++){ var x = W * (0.05 + i * 0.22 + r() * 0.06); o += '<polygon points="' + f(x) + ',0 ' + f(x + u * 6) + ',0 ' + f(x + u * 20) + ',' + f(H * 0.85) + ' ' + f(x - u * 6) + ',' + f(H * 0.85) + '" fill="url(#ray)"/>'; }
      for(var b = 0; b < (MIN ? 0 : 26); b++){ var bx = r() * W, by = r() * H, br = u * (0.5 + r() * 1.6); o += '<circle cx="' + f(bx) + '" cy="' + f(by) + '" r="' + f(br) + '" fill="rgba(255,255,255,.08)" stroke="rgba(255,255,255,.45)" stroke-width="1"/>' + circ(bx - br * 0.3, by - br * 0.3, br * 0.22, '#fff', 0.7); }
      function wave(y, amp, col, ph){ var d = 'M0 ' + H + ' L0 ' + f(y); for(var i2 = 0; i2 <= 40; i2++){ d += ' L' + f(W * i2 / 40) + ' ' + f(y + Math.sin(ph + i2 * 0.55) * amp); } return '<path d="' + d + ' L' + W + ' ' + H + ' Z" fill="' + col + '"/>'; }
      o += wave(H * 0.84, u * 1.6, C.far, 0.5) + wave(H * 0.9, u * 1.6, C.mid, 2) + wave(H * 0.96, u * 1.4, C.near, 4);
      for(var k = 0; k < 4; k++){ var fx = W * (0.15 + r() * 0.7), fy = H * (0.55 + r() * 0.2); o += '<g opacity=".55"><ellipse cx="' + f(fx) + '" cy="' + f(fy) + '" rx="' + f(u * 2.4) + '" ry="' + f(u * 1.2) + '" fill="' + C.pop1 + '"/><polygon points="' + f(fx + u * 2) + ',' + f(fy) + ' ' + f(fx + u * 3.6) + ',' + f(fy - u * 1.2) + ' ' + f(fx + u * 3.6) + ',' + f(fy + u * 1.2) + '" fill="' + C.pop1 + '"/></g>'; }
      return o;
    },
    desert: function(W, H, u, r, C){
      var o = MIN ? '' : circ(W * 0.78, H * 0.22, u * 12, C.pop1, 0.9) + circ(W * 0.78, H * 0.22, u * 17, C.pop1, 0.2);
      o += hills(W, H, H * 0.76, u * 5, 0.45, C.far, r, 0.6) + hills(W, H, H * 0.86, u * 4, 0.6, C.mid, r, 2.4) + hills(W, H, H * 0.95, u * 3, 0.8, C.near, r, 4.4);
      for(var i = 0; i < 3; i++){ var x = W * (0.12 + i * 0.36 + r() * 0.1), y = H * (0.84 + r() * 0.06), h2 = u * (6 + r() * 3);
        o += rect(x - u, y - h2, u * 2, h2, C.cact, u) + rect(x - u * 3, y - h2 * 0.7, u * 1.6, h2 * 0.4, C.cact, u * 0.8) + rect(x - u * 3, y - h2 * 0.35, u * 2.2, u * 1.4, C.cact, u * 0.7) + rect(x + u * 1.4, y - h2 * 0.8, u * 1.6, h2 * 0.4, C.cact, u * 0.8) + rect(x + u * 0.8, y - h2 * 0.45, u * 2.2, u * 1.4, C.cact, u * 0.7); }
      return o;
    },
    castle: function(W, H, u, r, C){
      var o = MIN ? '' : circ(W * 0.18, H * 0.2, u * 6, '#fff7d6', 0.9) + circ(W * 0.2, H * 0.19, u * 5.4, C.sky, 1);
      for(var i = 0; i < 40; i++){ o += circ(r() * W, r() * H * 0.6, u * 0.3, '#fff', 0.3 + 0.6 * r()); }
      function tower(x, y, w, h, col){ var t = rect(x, y - h, w, h, col); for(var k = 0; k < 4; k++){ t += rect(x + k * w / 4 + w * 0.02, y - h - u * 1.1, w / 5, u * 1.2, col); } t += rect(x + w * 0.38, y - h * 0.62, w * 0.24, h * 0.22, 'rgba(255,214,120,.8)', w * 0.12); return t; }
      function spire(x, y, w, h, col){ return rect(x, y - h, w, h, col) + '<polygon points="' + f(x - w * 0.15) + ',' + f(y - h) + ' ' + f(x + w * 1.15) + ',' + f(y - h) + ' ' + f(x + w / 2) + ',' + f(y - h - w * 1.5) + '" fill="' + C.accent + '"/>' + rect(x + w * 0.38, y - h * 0.6, w * 0.24, h * 0.2, 'rgba(255,214,120,.8)', w * 0.12); }
      var by = H * 0.9;
      o += hills(W, H, H * 0.84, u * 3, 0.5, C.far, r, 1);
      o += tower(W * 0.1, by, u * 8, u * 12, C.mid) + spire(W * 0.3, by, u * 6, u * 18, C.mid) + tower(W * 0.42, by, u * 14, u * 10, C.mid) + spire(W * 0.62, by, u * 7, u * 22, C.mid) + tower(W * 0.78, by, u * 9, u * 13, C.mid);
      o += hills(W, H, H * 0.93, u * 2, 0.9, C.near, r, 3);
      for(var k = 0; k < 3; k++){ var fx = W * (0.3 + k * 0.32); o += rect(fx + u * 2.9, by - u * 20 - (k % 2) * u * 6, 1.4, u * 5, '#d4c08a') + '<polygon points="' + f(fx + u * 3.4) + ',' + f(by - u * 20 - (k % 2) * u * 6) + ' ' + f(fx + u * 6.6) + ',' + f(by - u * 18.4 - (k % 2) * u * 6) + ' ' + f(fx + u * 3.4) + ',' + f(by - u * 17 - (k % 2) * u * 6) + '" fill="' + C.pop1 + '"/>'; }
      return o;
    },
    city: function(W, H, u, r, C){
      var o = MIN ? '' : circ(W * 0.74, H * 0.2, u * 7, C.sun, 0.9) + circ(W * 0.74, H * 0.2, u * 10, C.sun, 0.18);
      function skyline(y, col, hmin, hmax, win, dens){ var x = -u, t = ''; while(x < W){ var w = u * (4 + r() * 5), h = u * (hmin + r() * (hmax - hmin)); t += rect(x, y - h, w, h + u * 2, col);
        if(win){ for(var wy = y - h + u * 1.4; wy < y - u * 1.2; wy += u * 2.2){ for(var wx = x + u * 0.8; wx < x + w - u * 1.2; wx += u * 1.8){ if(r() < dens){ t += rect(wx, wy, u * 0.9, u * 1.1, C.win, 0.5, 0.55 + 0.4 * r()); } } } }
        x += w + u * (0.2 + r() * 0.6); } return t; }
      o += skyline(H * 0.86, C.far, 6, 18, false, 0) + skyline(H * 0.95, C.mid, 5, 14, true, 0.35) + rect(0, H * 0.95, W, H * 0.06, C.near);
      return o;
    }
  };
  function palette(name){
    var hb = Art.hslOf(getComputedStyle(document.documentElement).getPropertyValue('--bg').trim()), L = hb[2], h0 = hb[0] * 360, hue = HUE[name] == null ? h0 : HUE[name];
    var dark = L < 0.5, sat = 0.38;
    function t(dl, s2){ return Art.hsl(hue, s2 == null ? sat : s2, Math.max(0.06, Math.min(0.92, L + dl))); }
    var acc = getComputedStyle(document.documentElement).getPropertyValue('--accent').trim();
    return { far: t(dark ? 0.07 : -0.05), mid: t(dark ? 0.02 : -0.12), near: t(dark ? -0.07 : -0.2), sky: t(dark ? -0.02 : 0.02, 0.4), accent: acc, cact: t(dark ? 0.09 : -0.18, 0.4),
      pop1: Art.hsl(name === 'desert' ? 40 : hue + 20, 0.85, 0.7), pop2: Art.hsl(hue + 150, 0.8, 0.7), pop3: Art.hsl(hue + 60, 0.75, 0.65), win: '#ffd77a', sun: dark ? '#f3efcf' : '#ffd86b' };
  }
  function draw(){
    var name = cfg.scene, bg = document.getElementById('bg');
    if(bg && Assets.has('background')){      // sanatçının arka planı sahnenin yerine geçer; okunurluk için hafif karartma
      var a = Assets.pick('background', (cfg.seed >>> 0) % Assets.count('background')); document.body.classList.add('has-scene');
      bg.innerHTML = '<img alt="" src="' + a.src + '" style="position:absolute;left:0;top:0;width:100%;height:100%;object-fit:cover"><div style="position:absolute;left:0;top:0;right:0;bottom:0;background:linear-gradient(rgba(0,0,0,.18),rgba(0,0,0,.38))"></div>';
      return;
    }
    if(!bg || !name || name === 'none' || !S[name]){ return; }
    document.body.classList.add('has-scene');
    var W = innerWidth, H = innerHeight, u = Math.min(W, H) / 100, C = palette(name), r = mk((cfg.seed >>> 0) ^ 0x5CE4E);
    bg.innerHTML = '<svg width="' + W + '" height="' + H + '" viewBox="0 0 ' + W + ' ' + H + '" style="display:block">' + S[name](W, H, u, r, C) + '</svg>';
  }
  draw(); window.addEventListener('resize', draw);
  return { draw: draw, names: Object.keys(S) };
})();

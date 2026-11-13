/* Background scenes: static layered SVG paintings (no idle animation). Each scene paints its own sky gradient, soft atmospheric layers (far = hazy and light,
   near = saturated and dark), rim-lit ridges, fluffy clouds, glow around the sun/moon and small props. Day or night comes from the theme's lightness;
   placement is seeded (deterministic). A dark foreground shade keeps the CTA and tiles readable. */
var Scenes = (function(){
  var cfg = JSON.parse(document.getElementById('ad-config').textContent);
  var MIN = cfg.decor === 'minimal';   // minimal: no sun/moon/planet, clouds or bubbles; ground silhouettes stay
  function mk(seed){ return function(){ seed = (seed + 0x6D2B79F5) >>> 0; var t = seed; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  function f(n){ return Math.round(n * 10) / 10; }
  function sh(c, k){ return Art.shade(c, k); }
  function Defs(){
    var d = [], n = 0;
    function stops(a){ return a.map(function(s){ return '<stop offset="' + s[0] + '" stop-color="' + s[1] + '"' + (s[2] != null ? ' stop-opacity="' + s[2] + '"' : '') + '/>'; }).join(''); }
    return {
      lg: function(a, horiz){ var id = 'sg' + (n++); d.push('<linearGradient id="' + id + '" x1="0" y1="0" x2="' + (horiz ? 1 : 0) + '" y2="' + (horiz ? 0 : 1) + '">' + stops(a) + '</linearGradient>'); return 'url(#' + id + ')'; },
      rg: function(a, cx, cy, r){ var id = 'sg' + (n++); d.push('<radialGradient id="' + id + '" cx="' + (cx == null ? 0.5 : cx) + '" cy="' + (cy == null ? 0.5 : cy) + '" r="' + (r == null ? 0.5 : r) + '">' + stops(a) + '</radialGradient>'); return 'url(#' + id + ')'; },
      out: function(){ return '<defs>' + d.join('') + '</defs>'; }
    };
  }
  function circ(x, y, r, fill, op){ return '<circle cx="' + f(x) + '" cy="' + f(y) + '" r="' + f(r) + '" fill="' + fill + '"' + (op != null ? ' opacity="' + op + '"' : '') + '/>'; }
  function ell(x, y, rx, ry, fill, op, rot){ return '<ellipse cx="' + f(x) + '" cy="' + f(y) + '" rx="' + f(rx) + '" ry="' + f(ry) + '" fill="' + fill + '"' + (op != null ? ' opacity="' + op + '"' : '') + (rot ? ' transform="rotate(' + rot + ' ' + f(x) + ' ' + f(y) + ')"' : '') + '/>'; }
  function rect(x, y, w, h, fill, rx, op){ return '<rect x="' + f(x) + '" y="' + f(y) + '" width="' + f(w) + '" height="' + f(h) + '" rx="' + f(rx || 0) + '" fill="' + fill + '"' + (op != null ? ' opacity="' + op + '"' : '') + '/>'; }
  function poly(pts, fill, op){ return '<polygon points="' + pts.map(function(p){ return f(p[0]) + ',' + f(p[1]); }).join(' ') + '" fill="' + fill + '"' + (op != null ? ' opacity="' + op + '"' : '') + '/>'; }
  function line(d, stroke, w, op){ return '<path d="' + d + '" fill="none" stroke="' + stroke + '" stroke-width="' + f(w) + '" stroke-linecap="round" stroke-linejoin="round"' + (op != null ? ' opacity="' + op + '"' : '') + '/>'; }
  function star4(x, y, s, op){ return poly([[x, y - s], [x + s * 0.22, y - s * 0.22], [x + s, y], [x + s * 0.22, y + s * 0.22], [x, y + s], [x - s * 0.22, y + s * 0.22], [x - s, y], [x - s * 0.22, y - s * 0.22]], '#fff', op); }
  // smooth ridge (Catmull-Rom -> Bezier): gradient fill + a lighter rim line on top; returns svg
  function ridge(D, W, H, y0, amp, n, top, bot, r, ph, rim){
    var pts = [], N = Math.max(5, n || 8), i;
    for(i = 0; i <= N; i++){ pts.push([W * i / N, y0 + Math.sin(ph + i * 1.3) * amp * 0.6 + (r() - 0.5) * amp * 0.8]); }
    var d = 'M0 ' + f(pts[0][1]), top_d = d;
    for(i = 0; i < N; i++){ var p0 = pts[i - 1] || pts[i], p1 = pts[i], p2 = pts[i + 1], p3 = pts[i + 2] || p2;
      var seg = ' C' + f(p1[0] + (p2[0] - p0[0]) / 6) + ' ' + f(p1[1] + (p2[1] - p0[1]) / 6) + ' ' + f(p2[0] - (p3[0] - p1[0]) / 6) + ' ' + f(p2[1] - (p3[1] - p1[1]) / 6) + ' ' + f(p2[0]) + ' ' + f(p2[1]); d += seg; top_d += seg; }
    var o = '<path d="' + d + ' L' + W + ' ' + H + ' L0 ' + H + ' Z" fill="' + D.lg([[0, top], [1, bot]]) + '"/>';
    if(rim){ o += line(top_d, rim, Math.max(2, W / 170), 0.75); }
    return o;
  }
  function cloud(D, x, y, s, c2){
    var g = D.lg([[0, '#ffffff'], [1, c2 || '#dce8ff']]);
    return circ(x, y, s, g) + circ(x + s * 1.15, y + s * 0.25, s * 0.78, g) + circ(x - s * 1.15, y + s * 0.3, s * 0.68, g) + circ(x + s * 0.45, y - s * 0.4, s * 0.72, g) +
      rect(x - s * 1.8, y + s * 0.15, s * 3.6, s * 0.85, g, s * 0.42) + ell(x - s * 0.35, y - s * 0.35, s * 0.34, s * 0.16, '#fff', 0.7, -20);
  }
  function sun(D, x, y, r, core, glow){
    return circ(x, y, r * 3.2, D.rg([[0, glow, 0.5], [0.45, glow, 0.16], [1, glow, 0]]), 1) + circ(x, y, r * 1.35, glow, 0.2) + circ(x, y, r, D.rg([[0, '#fffbe6'], [0.65, core], [1, sh(core, -0.12)]], 0.4, 0.35, 0.75)) + ell(x - r * 0.3, y - r * 0.35, r * 0.28, r * 0.14, '#fff', 0.7, -30);
  }
  function moon(D, x, y, r){
    return circ(x, y, r * 3, D.rg([[0, '#dfe8ff', 0.4], [1, '#dfe8ff', 0]]), 1) + circ(x, y, r, D.rg([[0, '#ffffff'], [1, '#d7def5']], 0.4, 0.35, 0.8)) + circ(x - r * 0.3, y - r * 0.15, r * 0.2, '#c3cbe6', 0.7) + circ(x + r * 0.35, y + r * 0.3, r * 0.14, '#c3cbe6', 0.7) + circ(x + r * 0.1, y - r * 0.5, r * 0.1, '#c3cbe6', 0.6);
  }
  function stars(W, H, u, r, n, ymax){ var o = ''; for(var i = 0; i < n; i++){ var x = r() * W, y = r() * H * ymax, s = r(); o += circ(x, y, s < 0.88 ? u * 0.28 : u * 0.5, '#fff', 0.3 + 0.6 * r()); if(s > 0.95){ o += star4(x, y, u * 1.9, 0.85); } } return o; }
  function sparkles(W, H, u, r, n, y0, y1, col){ var o = ''; for(var i = 0; i < n; i++){ o += circ(r() * W, H * (y0 + r() * (y1 - y0)), u * (0.3 + r() * 0.4), col, 0.55 + 0.4 * r()); } return o; }
  function sky(D, W, H, a){ return '<rect width="' + W + '" height="' + H + '" fill="' + D.lg(a) + '"/>'; }
  function foreground(D, W, H){ return '<rect x="0" y="' + f(H * 0.62) + '" width="' + W + '" height="' + f(H * 0.4) + '" fill="' + D.lg([[0, '#000', 0], [1, '#050218', 0.34]]) + '"/>'; }   // vignette: ground reads darker, CTA stands out
  function tree(D, x, y, s, a, b, trunk){ return rect(x - s * 0.13, y - s * 0.55, s * 0.26, s * 0.6, trunk, s * 0.05) + circ(x, y - s * 1.0, s * 0.62, D.lg([[0, a], [1, b]])) + circ(x - s * 0.5, y - s * 0.72, s * 0.46, D.lg([[0, a], [1, b]])) + circ(x + s * 0.5, y - s * 0.72, s * 0.46, D.lg([[0, a], [1, b]])) + ell(x - s * 0.18, y - s * 1.28, s * 0.22, s * 0.1, '#fff', 0.3, -25); }
  function pine(D, x, y, s, a, b){ var g = D.lg([[0, a], [1, b]]); return rect(x - s * 0.07, y - s * 0.2, s * 0.14, s * 0.25, sh(b, -0.35)) + poly([[x, y - s * 1.5], [x + s * 0.5, y - s * 0.7], [x - s * 0.5, y - s * 0.7]], g) + poly([[x, y - s * 1.15], [x + s * 0.65, y - s * 0.3], [x - s * 0.65, y - s * 0.3]], g) + poly([[x, y - s * 0.75], [x + s * 0.8, y - s * 0.02], [x - s * 0.8, y - s * 0.02]], g); }

  var S = {
    candy: function(W, H, u, r, N, D){
      var o = sky(D, W, H, N ? [[0, '#2d1b5e'], [0.55, '#9b3f9e'], [1, '#ff9fc4']] : [[0, '#ffb8de'], [0.55, '#ffd9ec'], [1, '#fff1d6']]);
      if(!MIN){ o += N ? moon(D, W * 0.78, H * 0.17, u * 6) + stars(W, H, u, r, 40, 0.4) : sun(D, W * 0.8, H * 0.17, u * 6.5, '#ffe27a', '#fff2a8'); for(var c = 0; c < 4; c++){ o += cloud(D, W * (0.12 + c * 0.26 + r() * 0.06), H * (0.1 + r() * 0.2), u * (3.2 + r() * 2), N ? '#d8b4f0' : '#ffd0e6'); } }
      var far = N ? ['#b04fae', '#7a2c86'] : ['#ffb0d2', '#ff8ec0'], mid = N ? ['#4fae9c', '#2d7a74'] : ['#9ceccb', '#52c9a6'], near = N ? ['#c23a82', '#7a1f55'] : ['#ff6fa8', '#d03d80'];
      o += ridge(D, W, H, H * 0.7, u * 5, 7, far[0], far[1], r, 0.4, 'rgba(255,255,255,.55)') + ridge(D, W, H, H * 0.79, u * 4, 8, mid[0], mid[1], r, 2.1, 'rgba(255,255,255,.55)');
      for(var i = 0; i < 6; i++){ var x = W * (0.07 + i * 0.18 + r() * 0.05), y = H * (0.8 + r() * 0.07), rr = u * (3.4 + r() * 2.4), c1 = [N ? '#ff7ab8' : '#ff5c9e', '#ffe14a', '#6fe0ff', '#b98cff'][i % 4];
        o += rect(x - u * 0.45, y, u * 0.9, rr * 3, '#fff', u * 0.4, 0.85) + circ(x, y, rr, c1) + circ(x, y, rr * 0.72, '#fff', 0.92) + circ(x, y, rr * 0.5, c1) + circ(x, y, rr * 0.28, '#fff', 0.92) + ell(x - rr * 0.35, y - rr * 0.45, rr * 0.3, rr * 0.14, '#fff', 0.8, -30); }
      o += ridge(D, W, H, H * 0.9, u * 3, 8, near[0], near[1], r, 4.0, 'rgba(255,255,255,.5)');
      var cols = ['#ff5c9e', '#ffe14a', '#6fe0ff', '#fff'];
      for(var k = 0; k < 46; k++){ var sx = r() * W, sy = H * (0.82 + r() * 0.18); o += '<rect x="' + f(sx) + '" y="' + f(sy) + '" width="' + f(u * 1.5) + '" height="' + f(u * 0.55) + '" rx="' + f(u * 0.27) + '" fill="' + cols[k % 4] + '" opacity=".85" transform="rotate(' + f(r() * 180) + ' ' + f(sx) + ' ' + f(sy) + ')"/>'; }
      return o + sparkles(W, H, u, r, 16, 0.2, 0.7, '#fff');
    },
    space: function(W, H, u, r, N, D){
      var o = sky(D, W, H, [[0, '#070a24'], [0.6, '#17133f'], [1, '#2b1650']]);
      o += circ(W * 0.18, H * 0.3, u * 34, D.rg([[0, '#7b4dff', 0.5], [1, '#7b4dff', 0]])) + circ(W * 0.86, H * 0.58, u * 38, D.rg([[0, '#ff4fa3', 0.38], [1, '#ff4fa3', 0]])) + circ(W * 0.5, H * 0.9, u * 30, D.rg([[0, '#2fd2ff', 0.25], [1, '#2fd2ff', 0]]));
      o += stars(W, H, u, r, 110, 1);
      if(!MIN){
        var px = W * 0.8, pr = u * 11, py = Math.max(H * 0.2, pr * 1.7 + H * 0.12);
        o += '<g transform="rotate(-18 ' + f(px) + ' ' + f(py) + ')"><ellipse cx="' + f(px) + '" cy="' + f(py) + '" rx="' + f(pr * 1.9) + '" ry="' + f(pr * 0.46) + '" fill="none" stroke="#ffd37a" stroke-width="' + f(u * 1.6) + '" opacity=".55"/></g>';
        o += circ(px, py, pr, D.rg([[0, '#ffb6f0'], [0.55, '#9a5cff'], [1, '#3b1f8f']], 0.35, 0.3, 0.85)) + ell(px, py - pr * 0.1, pr, pr * 0.16, '#fff', 0.14) + ell(px, py + pr * 0.3, pr * 0.96, pr * 0.1, '#fff', 0.1) + ell(px - pr * 0.35, py - pr * 0.45, pr * 0.3, pr * 0.15, '#fff', 0.55, -30);
        o += '<g transform="rotate(-18 ' + f(px) + ' ' + f(py) + ')"><path d="M' + f(px - pr * 1.9) + ' ' + f(py) + ' A' + f(pr * 1.9) + ' ' + f(pr * 0.46) + ' 0 0 0 ' + f(px + pr * 1.9) + ' ' + f(py) + '" fill="none" stroke="#ffd37a" stroke-width="' + f(u * 1.6) + '" opacity=".95"/></g>';
        var mx = W * 0.13, my = H * 0.8, mr = u * 7; o += circ(mx, my, mr, D.rg([[0, '#ffd2a8'], [1, '#c4623f']], 0.35, 0.3, 0.9)) + circ(mx - mr * 0.3, my - mr * 0.1, mr * 0.22, '#a94d33', 0.7) + circ(mx + mr * 0.3, my + mr * 0.35, mr * 0.28, '#a94d33', 0.7) + ell(mx - mr * 0.35, my - mr * 0.5, mr * 0.28, mr * 0.12, '#fff', 0.5, -30);
        o += poly([[W * 0.42, H * 0.12], [W * 0.62, H * 0.075], [W * 0.62, H * 0.081], [W * 0.42, H * 0.126]], D.lg([[0, '#fff', 0], [1, '#fff', 0.85]], true)) + circ(W * 0.62, H * 0.078, u * 0.8, '#fff');
      }
      return o + foreground(D, W, H);
    },
    forest: function(W, H, u, r, N, D){
      var o = sky(D, W, H, N ? [[0, '#06223a'], [0.6, '#0d4a52'], [1, '#2a8a6a']] : [[0, '#6fd0ff'], [0.55, '#c9f1e0'], [1, '#fdf6c8']]);
      if(!MIN){ o += N ? moon(D, W * 0.8, H * 0.15, u * 5.5) + stars(W, H, u, r, 50, 0.35) : sun(D, W * 0.8, H * 0.15, u * 5.5, '#fff0a0', '#fff6c2') + cloud(D, W * 0.22, H * 0.12, u * 3.4) + cloud(D, W * 0.6, H * 0.2, u * 2.6); }
      var ray = D.lg([[0, '#fff', N ? 0.14 : 0.3], [1, '#fff', 0]]);
      for(var i = 0; i < 4; i++){ var x = W * (0.08 + i * 0.25 + r() * 0.08); o += poly([[x, 0], [x + u * 5, 0], [x + u * 18, H * 0.78], [x - u * 8, H * 0.78]], ray); }
      var c = N ? { f: ['#1c5f6a', '#0f3e4e'], m: ['#2f8a5f', '#1a5e48'], n: ['#2f9c4a', '#14602f'], t: ['#43c46a', '#1f8f44'] } : { f: ['#8fd6c0', '#5fb9a0'], m: ['#5fc977', '#2f9f58'], n: ['#37b34a', '#1e7a35'], t: ['#7fe08a', '#34b052'] };
      o += ridge(D, W, H, H * 0.68, u * 5, 8, c.f[0], c.f[1], r, 1, 'rgba(255,255,255,.35)');
      for(var p = 0; p < 11; p++){ o += pine(D, (p + r() * 0.6) * W / 11, H * (0.74 + r() * 0.02), u * (3 + r() * 1.6), c.f[0], c.f[1]); }
      o += ridge(D, W, H, H * 0.78, u * 4, 8, c.m[0], c.m[1], r, 2, 'rgba(255,255,255,.4)');
      for(var t = 0; t < 6; t++){ o += tree(D, W * (0.05 + t * 0.18 + r() * 0.06), H * (0.84 + r() * 0.02), u * (5.5 + r() * 2.5), c.t[0], c.t[1], '#6b4226'); }
      o += ridge(D, W, H, H * 0.9, u * 3, 8, c.n[0], c.n[1], r, 3, 'rgba(255,255,255,.45)');
      for(var m = 0; m < 9; m++){ var fx = r() * W, fy = H * (0.91 + r() * 0.08), fc = ['#ff6b9a', '#ffd23c', '#ffffff', '#ff9a3c'][m % 4]; o += rect(fx - 0.7, fy, 1.4, u * 1.8, '#2f8a4a') + circ(fx, fy, u * 0.9, fc) + circ(fx, fy, u * 0.35, '#ffe9a0'); }
      return o + sparkles(W, H, u, r, 20, 0.35, 0.8, N ? '#c8ffb0' : '#fff6a8') + foreground(D, W, H);
    },
    ocean: function(W, H, u, r, N, D){
      var o = sky(D, W, H, N ? [[0, '#02143a'], [0.5, '#06407a'], [1, '#0a6f9c']] : [[0, '#4fd2ff'], [0.5, '#1f9be0'], [1, '#0b5cab']]);
      var ray = D.lg([[0, '#fff', N ? 0.12 : 0.3], [1, '#fff', 0]]);
      for(var i = 0; i < 5; i++){ var x = W * (0.04 + i * 0.22 + r() * 0.06); o += poly([[x, 0], [x + u * 7, 0], [x + u * 22, H * 0.85], [x - u * 6, H * 0.85]], ray); }
      o += ell(W * 0.5, -u * 4, W * 0.7, u * 9, '#fff', N ? 0.08 : 0.22);
      for(var b = 0; b < (MIN ? 0 : 30); b++){ var bx = r() * W, by = r() * H * 0.9, br = u * (0.5 + r() * 1.6); o += '<circle cx="' + f(bx) + '" cy="' + f(by) + '" r="' + f(br) + '" fill="rgba(255,255,255,.1)" stroke="rgba(255,255,255,.55)" stroke-width="1.2"/>' + circ(bx - br * 0.3, by - br * 0.3, br * 0.22, '#fff', 0.8); }
      var c = N ? { f: ['#0b4d7a', '#06325a'], s: ['#b9a06b', '#7a6840'] } : { f: ['#2a8fd0', '#1b6aa8'], s: ['#ffe39a', '#e0b86a'] };
      o += ridge(D, W, H, H * 0.78, u * 4, 7, c.f[0], c.f[1], r, 0.5, 'rgba(255,255,255,.3)');
      // fish
      if(!MIN){ for(var k = 0; k < 5; k++){ var fx = W * (0.1 + r() * 0.8), fy = H * (0.3 + r() * 0.35), fs = u * (1.8 + r() * 1.4), fc = ['#ffb347', '#ff6f91', '#ffe14a', '#8cf0ff', '#b98cff'][k], dir = r() < 0.5 ? -1 : 1;
        o += '<g transform="translate(' + f(fx) + ' ' + f(fy) + ') scale(' + dir + ' 1)">' + poly([[-fs * 1.1, 0], [-fs * 2, -fs * 0.8], [-fs * 2, fs * 0.8]], sh(fc, -0.12)) + ell(0, 0, fs * 1.3, fs * 0.8, D.lg([[0, sh(fc, 0.15)], [1, fc]])) + circ(fs * 0.6, -fs * 0.15, fs * 0.2, '#fff') + circ(fs * 0.65, -fs * 0.15, fs * 0.09, '#14213d') + ell(-fs * 0.1, -fs * 0.35, fs * 0.5, fs * 0.12, '#fff', 0.45, -8) + '</g>'; } }
      o += ridge(D, W, H, H * 0.9, u * 2.4, 8, c.s[0], c.s[1], r, 2, 'rgba(255,255,255,.5)');
      for(var w = 0; w < 7; w++){ var wx = W * (0.04 + w * 0.15 + r() * 0.05), wy = H * (0.93 + r() * 0.05), wh = u * (5 + r() * 4); o += line('M' + f(wx) + ' ' + f(wy) + ' q' + f(-u * 1.6) + ' ' + f(-wh * 0.4) + ' 0 ' + f(-wh * 0.6) + ' t0 ' + f(-wh * 0.5), N ? '#1f9c6a' : '#2bd17e', u * 0.9, 0.95); }
      var cc = ['#ff6f91', '#ff9a3c', '#b98cff'];
      for(var q = 0; q < 4; q++){ var qx = W * (0.14 + q * 0.26 + r() * 0.06), qy = H * 0.95, qh = u * (4 + r() * 3), col = cc[q % 3]; o += line('M' + f(qx) + ' ' + f(qy) + ' L' + f(qx) + ' ' + f(qy - qh) + ' M' + f(qx) + ' ' + f(qy - qh * 0.5) + ' L' + f(qx - qh * 0.45) + ' ' + f(qy - qh * 0.95) + ' M' + f(qx) + ' ' + f(qy - qh * 0.6) + ' L' + f(qx + qh * 0.45) + ' ' + f(qy - qh * 1.0), col, u * 1.3, 1) + circ(qx, qy - qh, u * 0.95, sh(col, 0.2)) + circ(qx - qh * 0.45, qy - qh * 0.95, u * 0.85, sh(col, 0.2)) + circ(qx + qh * 0.45, qy - qh, u * 0.85, sh(col, 0.2)); }
      return o + foreground(D, W, H);
    },
    desert: function(W, H, u, r, N, D){
      var o = sky(D, W, H, N ? [[0, '#14123d'], [0.55, '#5a2f7a'], [1, '#ff9a5c']] : [[0, '#ff8a4c'], [0.45, '#ffc277'], [1, '#ffeab0']]);
      if(!MIN){ o += N ? moon(D, W * 0.75, H * 0.16, u * 5) + stars(W, H, u, r, 50, 0.4) : sun(D, W * 0.75, H * 0.24, u * 8, '#fff0a0', '#ffe08a') + cloud(D, W * 0.2, H * 0.12, u * 2.6, '#ffd9b0'); }
      var c = N ? { m: ['#6a3a6a', '#44244f'], d1: ['#a2615a', '#6e3d4e'], d2: ['#c4784a', '#7e4a3a'], d3: ['#a8563a', '#5a2a2a'], cac: ['#3fa56a', '#1f6a45'] } : { m: ['#e29a6a', '#c46f4a'], d1: ['#ffc77a', '#e9985a'], d2: ['#f5a85a', '#d0733a'], d3: ['#d9743a', '#a8482a'], cac: ['#58c26a', '#2e8a4a'] };
      for(var i = 0; i < 3; i++){ var mx = W * (0.08 + i * 0.36 + r() * 0.08), mw = u * (14 + r() * 8), mh = u * (9 + r() * 6), my = H * 0.74;
        o += poly([[mx, my], [mx + mw * 0.08, my - mh], [mx + mw * 0.92, my - mh], [mx + mw, my]], D.lg([[0, c.m[0]], [1, c.m[1]]])) + rect(mx + mw * 0.08, my - mh, mw * 0.84, u * 0.8, 'rgba(255,255,255,.35)') + rect(mx + mw * 0.1, my - mh * 0.5, mw * 0.8, u * 0.5, 'rgba(0,0,0,.14)'); }
      o += ridge(D, W, H, H * 0.76, u * 4, 7, c.d1[0], c.d1[1], r, 0.6, 'rgba(255,255,255,.55)') + ridge(D, W, H, H * 0.85, u * 4, 7, c.d2[0], c.d2[1], r, 2.4, 'rgba(255,255,255,.5)');
      for(var k = 0; k < 4; k++){ var x = W * (0.1 + k * 0.26 + r() * 0.08), y = H * (0.85 + r() * 0.05), h = u * (6 + r() * 3), g = D.lg([[0, sh(c.cac[0], 0.12)], [1, c.cac[1]]], true);
        o += rect(x - u, y - h, u * 2, h, g, u) + rect(x - u * 3.1, y - h * 0.7, u * 1.5, h * 0.42, g, u * 0.75) + rect(x - u * 3.1, y - h * 0.4, u * 2.3, u * 1.4, g, u * 0.7) + rect(x + u * 1.6, y - h * 0.82, u * 1.5, h * 0.42, g, u * 0.75) + rect(x + u * 0.8, y - h * 0.5, u * 2.3, u * 1.4, g, u * 0.7) + rect(x - u * 0.6, y - h * 0.95, u * 0.45, h * 0.8, 'rgba(255,255,255,.3)', u * 0.2) + circ(x, y - h - u * 0.2, u * 0.8, '#ff6b9a'); }
      o += ridge(D, W, H, H * 0.94, u * 2.5, 8, c.d3[0], c.d3[1], r, 4.4, 'rgba(255,255,255,.4)');
      for(var b = 0; b < (MIN ? 0 : 3); b++){ var bx = W * (0.2 + r() * 0.5), by = H * (0.3 + r() * 0.1); o += line('M' + f(bx) + ' ' + f(by) + ' q' + f(u * 1.2) + ' ' + f(-u * 1.2) + ' ' + f(u * 2.4) + ' 0 q' + f(u * 1.2) + ' ' + f(-u * 1.2) + ' ' + f(u * 2.4) + ' 0', N ? '#2a1a3a' : '#7a3a22', u * 0.45, 0.7); }
      return o + foreground(D, W, H);
    },
    castle: function(W, H, u, r, N, D){
      var o = sky(D, W, H, [[0, N ? '#140f45' : '#4b3fb0'], [0.55, N ? '#5a2f8a' : '#c46fd0'], [1, N ? '#ff8fb0' : '#ffd0a0']]);
      o += stars(W, H, u, r, N ? 60 : 30, 0.45);
      if(!MIN){ o += moon(D, W * 0.2, H * 0.15, u * 5.2) + cloud(D, W * 0.66, H * 0.18, u * 2.4, N ? '#c9a6ff' : '#ffd0e8'); }
      var c = N ? { f: ['#5a3d9a', '#3a2570'], w: ['#7a5cc0', '#4a3290'], g: ['#2f7a4a', '#16452c'] } : { f: ['#9a8be0', '#7a6bc4'], w: ['#d9ccff', '#a998e8'], g: ['#4fbf6a', '#238f45'] };
      o += ridge(D, W, H, H * 0.74, u * 6, 7, c.f[0], c.f[1], r, 1, 'rgba(255,255,255,.35)');
      var by = H * 0.9, wl = D.lg([[0, c.w[0]], [1, c.w[1]]], true), roof = cfg.theme && cfg.theme.accent ? cfg.theme.accent : '#ff5c8a', win = '#ffd77a';
      function windw(x, y, w, h){ return rect(x, y, w, h, win, w * 0.45) + rect(x + w * 0.2, y + h * 0.1, w * 0.25, h * 0.4, '#fff', w * 0.1, 0.6); }
      function crenel(x, y, w, n){ var t = ''; for(var k = 0; k < n; k++){ t += rect(x + k * w / n + w * 0.03, y - u * 1.3, w / n * 0.62, u * 1.4, wl, u * 0.2); } return t; }
      function tower(x, w, h){ return rect(x, by - h, w, h, wl) + crenel(x, by - h, w, 4) + windw(x + w * 0.38, by - h * 0.62, w * 0.24, h * 0.22) + rect(x, by - h, w * 0.16, h, 'rgba(255,255,255,.22)') + rect(x + w * 0.84, by - h, w * 0.16, h, 'rgba(0,0,0,.18)'); }
      function spire(x, w, h){ var rg = D.lg([[0, sh(roof, 0.12)], [1, sh(roof, -0.18)]]); return rect(x, by - h, w, h, wl) + rect(x, by - h, w * 0.16, h, 'rgba(255,255,255,.22)') + rect(x + w * 0.84, by - h, w * 0.16, h, 'rgba(0,0,0,.18)') + poly([[x - w * 0.2, by - h], [x + w * 1.2, by - h], [x + w / 2, by - h - w * 1.7]], rg) + windw(x + w * 0.38, by - h * 0.62, w * 0.24, h * 0.2) + rect(x + w / 2 - 0.8, by - h - w * 2.6, 1.6, w * 1.0, '#e8dca0') + poly([[x + w / 2 + 0.8, by - h - w * 2.6], [x + w / 2 + w * 0.85, by - h - w * 2.3], [x + w / 2 + 0.8, by - h - w * 2.0]], '#ff5c8a'); }
      o += tower(W * 0.0, u * 11, u * 17) + spire(W * 0.2, u * 8, u * 26) + tower(W * 0.38, u * 19, u * 14) + spire(W * 0.66, u * 9.5, u * 31) + tower(W * 0.84, u * 12, u * 18);
      o += rect(W * 0.34, by - u * 7, u * 10, u * 7, wl, 0) + rect(W * 0.385, by - u * 4.8, u * 4.2, u * 4.8, '#2a1a4a', u * 2.1);
      o += ridge(D, W, H, H * 0.94, u * 2.2, 9, c.g[0], c.g[1], r, 3, 'rgba(255,255,255,.4)');
      return o + sparkles(W, H, u, r, 14, 0.3, 0.8, '#ffe9b0') + foreground(D, W, H);
    },
    city: function(W, H, u, r, N, D){
      var o = sky(D, W, H, N ? [[0, '#0b0f3a'], [0.55, '#4a2a7a'], [1, '#ff8a6a']] : [[0, '#5ec8ff'], [0.55, '#bfe6ff'], [1, '#fff0d0']]);
      if(!MIN){ o += N ? moon(D, W * 0.74, H * 0.16, u * 5) + stars(W, H, u, r, 45, 0.4) : sun(D, W * 0.74, H * 0.18, u * 6, '#fff0a0', '#ffe08a') + cloud(D, W * 0.2, H * 0.12, u * 3) + cloud(D, W * 0.56, H * 0.24, u * 2.2); }
      var c = N ? { f: ['#4a3a8a', '#32246a'], m: ['#2a2260', '#171345'], n: ['#120e34', '#0a0820'], win: '#ffd77a' } : { f: ['#a9c4ee', '#8aa6d8'], m: ['#6f8ec8', '#4f6cae'], n: ['#3a4f8a', '#26386a'], win: '#fff3b0' };
      function skyline(y, a, b, hmin, hmax, win, dens, tall){ var x = -u * 2, t = ''; while(x < W){ var w = u * (4 + r() * 5), h = u * (hmin + r() * (hmax - hmin)), g = D.lg([[0, a], [1, b]]); t += rect(x, y - h, w, h + u * 3, g);
          if(r() < 0.35){ t += rect(x + w * 0.45, y - h - u * 3.4, u * 0.35, u * 3.4, b); }
          t += rect(x, y - h, w, u * 0.5, 'rgba(255,255,255,.28)');
          if(win){ for(var wy = y - h + u * 1.6; wy < y - u * 1.4; wy += u * 2.3){ for(var wx = x + u * 0.9; wx < x + w - u * 1.4; wx += u * 1.9){ if(r() < dens){ t += rect(wx, wy, u * 1.0, u * 1.2, c.win, u * 0.2, 0.55 + 0.4 * r()); } } } }
          x += w + u * (0.1 + r() * 0.4); } return t; }
      o += skyline(H * 0.84, c.f[0], c.f[1], 6, 18, false, 0) + skyline(H * 0.92, c.m[0], c.m[1], 5, 15, true, 0.4) + skyline(H * 1.0, c.n[0], c.n[1], 4, 10, true, 0.25);
      return o + foreground(D, W, H);
    }
  };
  function rl(hex){ var m = /^#?([0-9a-f]{6})$/i.exec((hex || '').trim()); if(!m){ return null; } var v = [0, 2, 4].map(function(i){ var c = parseInt(m[1].substr(i, 2), 16) / 255; return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); }); return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; }
  // Soft plate behind the CTA: dark under a light button, white under a dark one, so the button always separates from the painted scene (G6 samples the ring around it).
  function scrim(){
    var c = document.getElementById('cta'); if(!c){ return ''; }
    var rc = c.getBoundingClientRect(); if(!rc.width || !rc.height){ return ''; }
    var L = rl(getComputedStyle(document.documentElement).getPropertyValue('--cta-bg')); if(L == null){ L = 0.3; }
    var dark = L >= 0.1,   /* mid-light and light buttons get a dark plate; only very dark buttons get a white one (white plate + jelly/gold rim rings confused the G6 ring sample on orange) */ col = dark ? '#070a1f' : '#ffffff', m = Math.max(22, Math.min(rc.width, rc.height) * 0.3);
    return '<defs><filter id="scrimb" x="-30%" y="-80%" width="160%" height="260%"><feGaussianBlur stdDeviation="4"/></filter></defs><rect class="scrim" x="' + f(rc.left - m) + '" y="' + f(rc.top - m) + '" width="' + f(rc.width + 2 * m) + '" height="' + f(rc.height + 2 * m) + '" rx="' + f(m + 10) + '" fill="' + col + '" opacity="' + (dark ? 0.8 : 0.85) + '" filter="url(#scrimb)"/>';
  }
  function draw(){
    var name = cfg.scene, bg = document.getElementById('bg');
    if(bg && Assets.has('background')){      // an artist's background replaces the scene; lightly darkened for legibility
      var a = Assets.pick('background', (cfg.seed >>> 0) % Assets.count('background')); document.body.classList.add('has-scene');
      bg.innerHTML = '<img alt="" src="' + a.src + '" style="position:absolute;left:0;top:0;width:100%;height:100%;object-fit:cover"><div style="position:absolute;left:0;top:0;right:0;bottom:0;background:linear-gradient(rgba(0,0,0,.18),rgba(0,0,0,.38))"></div>';
      return;
    }
    if(!bg || !name || name === 'none' || !S[name]){ return; }
    if(document.body.classList.contains('st-jelly')){   // jelly keeps its own soft pastel sky with white blobs (see art.css): no painted scene, but the CTA plate stays so G6 still has a clear ring around the button
      bg.innerHTML = '<svg width="' + innerWidth + '" height="' + innerHeight + '" viewBox="0 0 ' + innerWidth + ' ' + innerHeight + '" style="display:block">' + scrim() + '</svg>'; return;
    }
    document.body.classList.add('has-scene');
    var W = innerWidth, H = innerHeight, u = Math.min(W, H) / 100, r = mk((cfg.seed >>> 0) ^ 0x5CE4E), D = Defs();
    var L = Art.hslOf(getComputedStyle(document.documentElement).getPropertyValue('--bg').trim())[2], N = name === 'space' ? true : (document.body.classList.contains('st-chunky') ? false : L < 0.5);   // chunky is always a daytime scene, polished follows the theme
    var body = S[name](W, H, u, r, N, D);
    bg.innerHTML = '<svg width="' + W + '" height="' + H + '" viewBox="0 0 ' + W + ' ' + H + '" style="display:block">' + D.out() + body + scrim() + '</svg>';
  }
  draw(); window.addEventListener('resize', draw);
  window.addEventListener('load', draw);   // the game may restyle the CTA once it has built its board: redraw so the plate follows the final button size
  return { draw: draw, names: Object.keys(S) };
})();

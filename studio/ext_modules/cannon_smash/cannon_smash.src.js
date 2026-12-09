(function(){
/* The 3D scene ignores the theme background, so the CTA needs its own contrast: a dark ring around a light button, a white ring around a dark one. */
(function(){
  var h = getComputedStyle(document.body).getPropertyValue('--cta-bg').trim().replace('#', '');
  if(h.length === 3){ h = h.replace(/./g, '$&$&'); }
  var c = [0, 2, 4].map(function(i){ var v = parseInt(h.substr(i, 2), 16) / 255; return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); });
  var lum = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  document.body.style.setProperty('--cs-ring', lum > 0.2 ? '#0d1440' : '#ffffff');
})();
  var cfg = JSON.parse(document.getElementById('ad-config').textContent), P = cfg.params;
  var field = document.getElementById('field'), scoreEl = document.getElementById('score'), hookEl = document.getElementById('hook'), cta = document.getElementById('cta');
  document.getElementById('title').textContent = cfg.texts.title; hookEl.textContent = cfg.texts.hook; cta.textContent = cfg.texts.cta;
  var COL = ['#ffcf3f', '#ff5d6c', '#4f9bff', '#ff9a3c', '#58d68d', '#b57cff'];
  var rnd = CSLogic.rngOf((cfg.seed >>> 0) ^ 0x9e3779b9);                       // visual randomness only (crumb directions); does not affect game outcome
  // ======== LOGIC: cannon_smash.logic.js (arrangement + Matter.js physics); used only here ========
  var layout = CSLogic.makeLayout(P, CSLogic.rngOf(cfg.seed)), world = new CSLogic.World(layout), blocks = layout.blocks;
  var TW = layout.TW, CW = layout.CW, RH = layout.RH, GAP = layout.GAP, TOTAL = layout.TOTAL, PLATC = CSLogic.PLATC;
  var shots = P.shots, need = Math.max(1, Math.ceil(TOTAL * P.goal / 100));

  // ======== 3D SCENE ========
  var CELLU = 0.92, PLAT = 0.0;
  var fw = field.clientWidth, fh = field.clientHeight;
  var renderer;
  try{ renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true }); }
  catch(noGl){   /* no WebGL on this device: a still scene and a working button instead of an empty field */
    var still = window.Assets && Assets.byTag && Assets.byTag('item', 'cs_backdrop')[0];
    field.classList.add('cs-nogl'); if(still){ field.style.backgroundImage = 'url(' + still.src + '),' + getComputedStyle(field).backgroundImage; }
    return;   /* not cta.pulse: the shared layer reads that as "game over, won" and shows the star end card */
  }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2)); renderer.setSize(fw, fh); renderer.setClearColor(0x000000, 0);
  var cv = renderer.domElement; cv.className = 'cs-cv'; field.appendChild(cv);
  var scene = new THREE.Scene(); scene.fog = new THREE.Fog(SNOW ? 0xeaf6ff : 0xd9f1ff, 38, 90);
  var camera = new THREE.PerspectiveCamera(38, fw / fh, 0.1, 80);
  var SNOW = (P.env | 0) === 1;   // 0 meadow, 1 snowy ice
  scene.add(new THREE.HemisphereLight(0xffffff, 0x7fa86a, 0.7));
  var sun = new THREE.DirectionalLight(0xfff2d6, 1.05); sun.position.set(-5, 9, 7); scene.add(sun);

  var TWW = CW * CELLU, TX = [], TZ = [];
  for(var ti = 0; ti < TW; ti++){
    if(TW === 1){ TX.push(0); TZ.push(0); }
    else if(TW === 2){ TX.push((ti === 0 ? -1 : 1) * (TWW / 2 + 0.9)); TZ.push(0); }
    else { var off = TWW + 1.7; TX.push(ti === 0 ? -off : (ti === 1 ? 0 : off)); TZ.push(ti === 1 ? 1.4 : -1.6); }
  }
  var minX = Math.min.apply(null, TX) - TWW / 2 - 0.6, maxX = Math.max.apply(null, TX) + TWW / 2 + 0.6, spanX = maxX - minX, STANDY = TW === 1 ? 2.5 : 1.465, topY = RH * CELLU + 0.9 + (STANDY - 1.465);
  // safe area: title/score at top, CTA at bottom (vertical) or right (horizontal); camera fits the scene into the remaining rectangle (setViewOffset), so towers and ball are visible in every aspect ratio
  var camBase = new THREE.Vector3(), camD = 8, midY = 3, prog = null, cannon = null;
  function insets(){
    var top = 0; ['title', 'hook', 'score'].forEach(function(id){ var e = document.getElementById(id), q = e && e.getBoundingClientRect(); if(q && q.height > 0){ top = Math.max(top, q.bottom); } });
    var c = cta.getBoundingClientRect(), right = 0, bottom = 0;
    if(c.width > 0){ if(c.left > fw * 0.5 && c.top < fh * 0.9){ right = fw - c.left + 6; } else { bottom = fh - c.top + 4; } }
    return { top: top + (fw > fh * 1.4 ? 22 : 26), right: right, bottom: bottom };
  }
  function frameCamera(){
    fw = field.clientWidth; fh = field.clientHeight; renderer.setSize(fw, fh);
    var I = insets(), sw = Math.max(140, fw - I.right), sh = Math.max(140, fh - I.top - I.bottom);
    camera.aspect = sw / sh; camera.setViewOffset(sw, sh, 0, -I.top, fw, fh);
    var vf = camera.fov * Math.PI / 180, aspect = sw / sh;
    var dW = (spanX / 2) / (Math.tan(vf / 2) * aspect), wide = aspect > 1.5, dH = (topY * 0.5 + (wide ? 0.55 + Math.max(0, RH - 6) * 0.25 : 1.25)) / Math.tan(vf / 2);
    camD = Math.max(dW, dH, 6) + 0.2; midY = TW === 1 ? STANDY + RH * CELLU * 0.22 + Math.max(0, RH - 6) * 0.15 : Math.min(topY * 0.5, 3.4);   // tall pictures sit lower, clear of the progress bar
    camera.position.set(0, midY + (camD + 2.4) * 0.19, camD + 2.4); camera.lookAt(0, midY - (TW === 1 ? 1.1 : 0.35), 0); camBase.copy(camera.position); camera.updateProjectionMatrix(); camera.updateMatrixWorld();
    if(prog){ prog.style.top = Math.max(4, I.top - 20) + 'px'; prog.style.left = (sw / 2) + 'px'; }
    if(cannon){ var cr0 = new THREE.Raycaster(), cpl = new THREE.Vector3(); cr0.setFromCamera({ x: (sw / 2) / fw * 2 - 1, y: 1 - (I.top + sh * (aspect > 1.5 ? 0.8 : 0.855)) / fh * 2 }, camera);
      if(cr0.ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 1, 0), -0.85), cpl)){ cannon.position.copy(cpl); } }
  }
  frameCamera();

  // ground: grass plane + sandy circle under tower; fog horizon blends with sky
  var ground = new THREE.Mesh(new THREE.PlaneGeometry(160, 160), new THREE.MeshLambertMaterial({ color: SNOW ? 0xf4fbff : 0x62c25a })); ground.rotation.x = -Math.PI / 2; ground.position.y = -0.02; scene.add(ground);
  function tex(w, h, draw){ var c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); var t = new THREE.CanvasTexture(c); t.anisotropy = 4; return t; }
  // AI-generated drawings: if item/<tag> exists in asset pack it is used, otherwise the canvas placeholder below
  var texLoader = new THREE.TextureLoader();
  function aiTex(tag, fallback){ var a = window.Assets && Assets.byTag && Assets.byTag('item', tag)[0]; if(!a){ return fallback(); }
    var t = texLoader.load(a.src, function(){ t.anisotropy = 4; if(window.__csRender){ window.__csRender(); } }); return t; }
  var gT = tex(256, 256, function(g, w, h){   // meadow: mown strips; snow: fine speckles
    if(SNOW){ g.fillStyle = '#f4fbff'; g.fillRect(0, 0, w, h); for(var i = 0; i < 380; i++){ g.fillStyle = 'rgba(160,205,240,' + (0.12 + (i % 5) * 0.04) + ')'; g.fillRect((i * 97) % w, (i * 53) % h, 3 + i % 4, 2); } }
    else { g.fillStyle = '#66c75c'; g.fillRect(0, 0, w, h / 2); g.fillStyle = '#58b650'; g.fillRect(0, h / 2, w, h / 2); for(var j = 0; j < 500; j++){ g.fillStyle = 'rgba(' + (j % 2 ? '255,255,255' : '20,90,30') + ',.07)'; g.fillRect((j * 131) % w, (j * 71) % h, 2, 5); } } });
  gT.wrapS = gT.wrapT = THREE.RepeatWrapping; gT.repeat.set(SNOW ? 24 : 1, SNOW ? 24 : 16); ground.material.map = gT; ground.material.color.set(0xffffff);
  if(!SNOW && window.Assets && Assets.byTag && Assets.byTag('item', 'cs_ground')[0]){
    var gA = texLoader.load(Assets.byTag('item', 'cs_ground')[0].src, function(){ if(window.__csRender){ window.__csRender(); } });
    gA.wrapS = gA.wrapT = THREE.MirroredRepeatWrapping; gA.repeat.set(34, 34); gA.anisotropy = 8; ground.material.map = gA; ground.material.needsUpdate = true; ground.material.color.setRGB(.69, .69, .69);   /* the two lights add up to about 1.46 on a flat floor and wash a texture out */   // mirrored repeat: no seam
  }
  if(SNOW){   // frozen lake: shiny ice like a mirror + cracks
    var iceT = tex(512, 512, function(g, w, h){ g.fillStyle = '#7fd3ff'; g.fillRect(0, 0, w, h); var gr = g.createRadialGradient(w / 2, h / 2, 20, w / 2, h / 2, w / 2); gr.addColorStop(0, 'rgba(255,255,255,.35)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, w, h);
      g.strokeStyle = 'rgba(255,255,255,.75)'; g.lineWidth = 2; for(var i = 0; i < 16; i++){ var x = (i * 173) % w, y = (i * 97) % h; g.beginPath(); g.moveTo(x, y); for(var k = 0; k < 5; k++){ x += ((i * 37 + k * 59) % 90) - 30; y += ((i * 53 + k * 41) % 70) - 25; g.lineTo(x, y); } g.stroke(); } });
    var ice = new THREE.Mesh(new THREE.CircleGeometry(15, 48), new THREE.MeshPhongMaterial({ map: iceT, shininess: 140, specular: 0xffffff })); ice.rotation.x = -Math.PI / 2; ice.scale.set(1.45, 1, 1); ice.position.set(0, 0.004, -2); scene.add(ice); }
  var sandT = tex(256, 256, function(g, w, h){ var gr = g.createRadialGradient(w / 2, h / 2, 10, w / 2, h / 2, w / 2); gr.addColorStop(0, 'rgba(240,188,84,1)'); gr.addColorStop(.86, 'rgba(222,164,66,1)'); gr.addColorStop(1, 'rgba(222,164,66,0)'); g.fillStyle = gr; g.fillRect(0, 0, w, h); });
  var shadowT = tex(128, 128, function(g, w, h){ var gr = g.createRadialGradient(w / 2, h / 2, 4, w / 2, h / 2, w / 2); gr.addColorStop(0, 'rgba(0,0,0,.4)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gr; g.fillRect(0, 0, w, h); });
  // daytime sky: vertical gradient + clouds (opaque background instead of alpha canvas)
  scene.background = tex(8, 256, function(g, w, h){ var gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, SNOW ? '#3a9af0' : '#2d8fe8'); gr.addColorStop(.55, SNOW ? '#9fdcff' : '#8fd0ff'); gr.addColorStop(.62, SNOW ? '#eaf6ff' : '#d9f1ff'); gr.addColorStop(1, SNOW ? '#eaf6ff' : '#d9f1ff'); g.fillStyle = gr; g.fillRect(0, 0, w, h); }); scene.fog.color.set(SNOW ? 0xeaf6ff : 0xd9f1ff);
  /* a themed pack brings its own sky (cs_sky: top to horizon); the white cartoon clouds belong to the default day sky only */
  var skyA = window.Assets && Assets.byTag && Assets.byTag('item', 'cs_sky')[0];
  if(skyA){ document.body.classList.add('cs-themed');   /* the ground can be any colour now: keep the CTA ring in portrait too */
    scene.background = texLoader.load(skyA.src, function(t){
    var c = document.createElement('canvas'); c.width = 1; c.height = 1; var g = c.getContext('2d'); g.drawImage(t.image, 0, t.image.height - 1, 1, 1, 0, 0, 1, 1);
    var d = g.getImageData(0, 0, 1, 1).data; scene.fog.color.setRGB(d[0] / 255, d[1] / 255, d[2] / 255);
    if(window.__csRender){ window.__csRender(); } }); }
  (skyA || (window.Assets && Assets.byTag && Assets.byTag('item', 'cs_backdrop')[0]) ? [] : [[-7, 9, -30, 4], [6, 11, -32, 5], [14, 7.5, -28, 3.5], [-15, 6.5, -27, 3.2]]).forEach(function(c){ var cg = new THREE.Group(); [[0, 0, 1], [1.1, -.15, .8], [-1.1, -.2, .75], [.4, .45, .7]].forEach(function(q){ var m = new THREE.Mesh(new THREE.SphereGeometry(q[2] * c[3] * .5, 14, 10), new THREE.MeshBasicMaterial({ color: 0xffffff, fog: false })); m.position.set(q[0] * c[3] * .6, q[1] * c[3] * .5, 0); m.scale.y = .7; cg.add(m); }); cg.position.set(c[0], c[1], c[2]); scene.add(cg); });
  // distant hills and trees (depth cue)
  var treeM = !SNOW && [0, 1].map(function(i){ var a = window.Assets && Assets.byTag && Assets.byTag('item', 'cs_tree' + i)[0]; if(!a){ return null; }
    var m = new THREE.SpriteMaterial({ transparent: true, alphaTest: 0.05 }), list = []; m.map = new THREE.TextureLoader().load(a.src, function(tx){ list.forEach(function(sp){ sp.scale.set(sp.userData.h * tx.image.width / tx.image.height, sp.userData.h, 1); sp.visible = true; }); if(window.__csRender){ window.__csRender(); } });
    return { m: m, list: list }; });
  var treeN = 0;
  function tree(x, z, s){
    var art = treeM && treeM[treeN++ % 2]; if(art){ var sp = new THREE.Sprite(art.m); sp.center.set(0.5, 0.02); sp.userData.h = 2.5 * s; sp.visible = false; sp.position.set(x, 0, z); art.list.push(sp); scene.add(sp); return; }
    var g = new THREE.Group(); var tr = new THREE.Mesh(new THREE.CylinderGeometry(.12 * s, .16 * s, .9 * s, 8), new THREE.MeshLambertMaterial({ color: 0x8a5a2b })); tr.position.y = .45 * s; g.add(tr);
    if(SNOW){ [[1.0, 0x2f8f5a, 1.0], [0.75, 0x3aa56a, 1.55], [0.5, 0xffffff, 2.0]].forEach(function(q){ var cn = new THREE.Mesh(new THREE.ConeGeometry(.75 * s * q[0], .9 * s, 12), new THREE.MeshLambertMaterial({ color: q[1] })); cn.position.y = q[2] * s; g.add(cn); }); }
    else { var cr = new THREE.Mesh(new THREE.SphereGeometry(.7 * s, 14, 12), new THREE.MeshLambertMaterial({ color: 0x3fae4f })); cr.position.y = 1.3 * s; g.add(cr); } g.position.set(x, 0, z); scene.add(g); }
  [[-8.5, -18, 1.1], [9, -19, 1.2], [-13.5, -15, 1.0], [13, -16, 1.1], [-5.5, -23, 1.2], [5, -24, 1.1], [-17, -21, 1.2], [16, -22, 1.1]].forEach(function(p){ /* background trees removed: they pulled the eye away from the tower */ });

  // background scenery: layered hills drawn with canvas, tree row, windmill, village houses, hot air balloon
  var bgT = aiTex('cs_backdrop', function(){ return tex(2048, 420, function(g, w, h){
    function hill(y0, amp, col, ph, f2){ g.fillStyle = col; g.beginPath(); g.moveTo(0, h); for(var x = 0; x <= w; x += 16){ g.lineTo(x, y0 - Math.sin(x / w * Math.PI * f2 + ph) * amp - Math.sin(x / w * Math.PI * f2 * 2.3 + ph * 2) * amp * .35); } g.lineTo(w, h); g.closePath(); g.fill(); }
    if(SNOW){ hill(250, 70, '#cfe6fb', 0.3, 3); hill(290, 52, '#e3f1fd', 1.2, 4); hill(335, 38, '#f7fbff', 2.1, 5); } else { hill(250, 70, '#9ccbe8', 0.3, 3); hill(290, 52, '#7fbf8e', 1.2, 4); hill(335, 38, '#5db36a', 2.1, 5); }
    function tr(x, y, s2, c1){ g.fillStyle = '#7a4b22'; g.fillRect(x - 3 * s2, y - 14 * s2, 6 * s2, 16 * s2); [[0, -28, 15], [-9, -20, 11], [9, -20, 11]].forEach(function(q){ g.fillStyle = c1; g.beginPath(); g.arc(x + q[0] * s2, y + q[1] * s2, q[2] * s2, 0, 6.3); g.fill(); }); g.fillStyle = 'rgba(255,255,255,.18)'; g.beginPath(); g.arc(x - 5 * s2, y - 32 * s2, 7 * s2, 0, 6.3); g.fill(); }
    for(var i = 0; i < 70; i++){ var x = (i * 97 + 31) % w, y = 330 + (i * 53 % 40); tr(x, y, 0.9 + (i % 3) * 0.25, SNOW ? (i % 2 ? '#2f7f56' : '#3b9466') : (i % 2 ? '#2f9a4a' : '#3fae55')); }
    function house(x, y, wd, ht, wall, roof){ g.fillStyle = wall; g.fillRect(x, y - ht, wd, ht); g.fillStyle = roof; g.beginPath(); g.moveTo(x - 6, y - ht); g.lineTo(x + wd / 2, y - ht - wd * .5); g.lineTo(x + wd + 6, y - ht); g.closePath(); g.fill(); g.fillStyle = '#fff6d8'; g.fillRect(x + wd * .2, y - ht * .65, wd * .22, ht * .3); g.fillRect(x + wd * .58, y - ht * .65, wd * .22, ht * .3); g.fillStyle = '#7a4b22'; g.fillRect(x + wd * .42, y - ht * .4, wd * .16, ht * .4); }
    house(1170, 345, 70, 44, '#ffe3b0', '#d8503c'); house(1090, 345, 58, 38, '#cfe8ff', '#3c78d8'); house(1240, 345, 64, 46, '#ffd1d9', '#7b4bd8');
    house(900, 345, 66, 42, '#fff0b0', '#e07a2a'); house(960, 345, 60, 36, '#d8f5c8', '#3c78d8');
    // windmill
    var mx = 845, my = 340; g.fillStyle = '#f4ead2'; g.beginPath(); g.moveTo(mx - 26, my); g.lineTo(mx - 15, my - 90); g.lineTo(mx + 15, my - 90); g.lineTo(mx + 26, my); g.closePath(); g.fill(); g.fillStyle = '#d8503c'; g.beginPath(); g.moveTo(mx - 20, my - 88); g.lineTo(mx, my - 112); g.lineTo(mx + 20, my - 88); g.closePath(); g.fill();
    g.save(); g.translate(mx, my - 84); for(var k = 0; k < 4; k++){ g.rotate(Math.PI / 2); g.fillStyle = '#c9402c'; g.fillRect(-3, 0, 6, 64); g.fillStyle = '#ffd23f'; g.fillRect(3, 6, 20, 46); } g.restore(); g.fillStyle = '#7a4b22'; g.beginPath(); g.arc(mx, my - 84, 7, 0, 6.3); g.fill();
    // hot air balloon
    var bx = 1020, by = 70; g.fillStyle = '#ff5d6c'; g.beginPath(); g.ellipse(bx, by, 34, 42, 0, 0, 6.3); g.fill(); g.fillStyle = '#ffd23f'; g.beginPath(); g.ellipse(bx, by, 14, 42, 0, 0, 6.3); g.fill(); g.strokeStyle = '#7a4b22'; g.lineWidth = 2; g.beginPath(); g.moveTo(bx - 18, by + 36); g.lineTo(bx - 8, by + 62); g.moveTo(bx + 18, by + 36); g.lineTo(bx + 8, by + 62); g.stroke(); g.fillStyle = '#9a5a26'; g.fillRect(bx - 10, by + 62, 20, 12);
  }); });
  var bgM = new THREE.Mesh(new THREE.PlaneGeometry(78, 78 * 420 / 2048), new THREE.MeshBasicMaterial({ map: bgT, transparent: true, fog: false, depthWrite: false })); bgM.position.set(0, 78 * 420 / 2048 / 2 - 0.3, -30); scene.add(bgM);
  [-1, 1].forEach(function(sd){ var bc = bgM.clone(); bc.position.x = sd * 77.9; bc.scale.x = -1; scene.add(bc); });   // side copies for wide screens; mirrored: edges match exactly, seam is invisible

  // block geometry: beveled rounded corner box (extrude + bevel), cache per size
  var geoC = {};
  function rrShape(w, h, r){ var s = new THREE.Shape(), x = -w / 2, y = -h / 2; s.moveTo(x + r, y); s.lineTo(x + w - r, y); s.quadraticCurveTo(x + w, y, x + w, y + r); s.lineTo(x + w, y + h - r); s.quadraticCurveTo(x + w, y + h, x + w - r, y + h); s.lineTo(x + r, y + h); s.quadraticCurveTo(x, y + h, x, y + h - r); s.lineTo(x, y + r); s.quadraticCurveTo(x, y, x + r, y); return s; }
  function boxGeo(w, h, d, bev){ var key = w.toFixed(2) + 'x' + h.toFixed(2) + 'x' + d.toFixed(2) + bev; if(geoC[key]){ return geoC[key]; }
    var g = new THREE.ExtrudeGeometry(rrShape(w - 2 * bev, h - 2 * bev, 0.1), { depth: d - 2 * bev, bevelEnabled: true, bevelThickness: bev, bevelSize: bev, bevelSegments: 3, curveSegments: 5 }); g.translate(0, 0, -(d - 2 * bev) / 2); return (geoC[key] = g); }
  var PLATY = STANDY;
  var inkM = new THREE.MeshBasicMaterial({ color: 0x1c1030, side: THREE.BackSide });
  function outline(mesh, th){   // inverted shell: corner points pushed in normal direction, back faces drawn dark
    var g = mesh.geometry.clone(), p = g.attributes.position, n = g.attributes.normal;
    for(var i = 0; i < p.count; i++){ p.setXYZ(i, p.getX(i) + n.getX(i) * th, p.getY(i) + n.getY(i) * th, p.getZ(i) + n.getZ(i) * th); }
    mesh.add(new THREE.Mesh(g, inkM)); return mesh;
  }
  function gloss(color, shin){ return new THREE.MeshPhongMaterial({ color: color, emissive: new THREE.Color(color).multiplyScalar(0.16), specular: 0xbbbbbb, shininess: shin || 90 }); }
  var goldM = gloss(0xf6b51e, 130), blueM = gloss(0x1f52d6, 110), redM = gloss(0xe22a2a, 120), woodM = gloss(0x9a5526, 30), woodD = gloss(0x6e3a1a, 20);
  function part(geo, mat, parent, x, y, z, th){ var m = new THREE.Mesh(geo, mat); m.position.set(x || 0, y || 0, z || 0); if(th){ outline(m, th); } parent.add(m); return m; }
  // platforms: match the ball (dark contour, gold bracelet, bright blue column, wooden board). Physics settles on the board at PLAT height
  var prf = function(a){ return a.map(function(q){ return new THREE.Vector2(q[0], q[1]); }); };
  var footG = new THREE.LatheGeometry(prf([[0.001, 0], [0.98, 0], [1.0, 0.12], [0.86, 0.2], [0.8, 0.34], [0.52, 0.42], [0.001, 0.42]]), 36);
  var colG = new THREE.LatheGeometry(prf([[0.001, 0.4], [0.42, 0.4], [0.28, 0.56], [0.22, 0.86], [0.27, 1.14], [0.46, 1.3], [0.001, 1.3]]), 32);
  var creamM = gloss(0xf3e2bd, 40), peds = [];
  for(var pi = 0; pi < TW; pi++){
    var g0 = new THREE.Group(), sand = new THREE.Mesh(new THREE.CircleGeometry(TWW * 0.78 + 0.5, 40), new THREE.MeshBasicMaterial({ map: sandT, transparent: true, opacity: 0.95, depthWrite: false })); sand.rotation.x = -Math.PI / 2; sand.position.y = 0.01; g0.add(sand);
    var sh = new THREE.Mesh(new THREE.CircleGeometry(TWW * 0.8, 32), new THREE.MeshBasicMaterial({ map: shadowT, transparent: true, depthWrite: false })); sh.rotation.x = -Math.PI / 2; sh.position.y = 0.02; g0.add(sh);
    var ped = new THREE.Group(); ped.scale.y = PLATY / 1.465; g0.add(ped); peds.push(ped);
    part(footG, creamM, ped, 0, 0, 0, 0.04);
    var r1 = part(new THREE.TorusGeometry(0.83, 0.075, 12, 40), goldM, ped, 0, 0.23, 0, 0.025); r1.rotation.x = Math.PI / 2;
    part(colG, blueM, ped, 0, 0, 0, 0.04);
    [[0.44, 0.46], [0.25, 0.86], [0.43, 1.27]].forEach(function(q){ var tr = part(new THREE.TorusGeometry(q[0], 0.07, 12, 32), goldM, ped, 0, q[1], 0, 0.025); tr.rotation.x = Math.PI / 2; });
    part(boxGeo(TWW + 0.55, 0.17, CELLU + 0.6, 0.05), woodM, g0, 0, PLATY - 0.085, 0, 0.04);
    part(new THREE.BoxGeometry(TWW + 0.62, 0.055, CELLU + 0.67), goldM, g0, 0, PLATY - 0.028, 0, 0.022);
    [-1, 1].forEach(function(sx){ part(new THREE.SphereGeometry(0.09, 14, 10), redM, g0, sx * (TWW / 2 + 0.16), PLATY - 0.09, CELLU / 2 + 0.34, 0.022); });
    g0.position.set(TX[pi], 0, TZ[pi]); scene.add(g0);
  }
  PLAT = STANDY;

  function darker(hex, f){ var c = new THREE.Color(hex); c.multiplyScalar(f); return c; }
  var plateT = tex(128, 128, function(g, w, h){ var gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, 'rgba(255,255,255,.55)'); gr.addColorStop(1, 'rgba(255,255,255,.08)'); g.fillStyle = gr; g.beginPath(); g.roundRect ? g.roundRect(14, 14, w - 28, h - 28, 18) : g.rect(14, 14, w - 28, h - 28); g.fill(); });
  var stoneT = aiTex('cs_stone', function(){ return tex(256, 256, function(g, w, h){ g.fillStyle = '#4b63ad'; g.fillRect(0, 0, w, h); for(var i = 0; i < 900; i++){ g.fillStyle = 'rgba(' + (i % 2 ? '255,255,255' : '20,30,80') + ',' + (Math.random() * .12) + ')'; g.fillRect(Math.random() * w, Math.random() * h, 2 + Math.random() * 6, 2 + Math.random() * 6); } }); });
  var crackT = tex(256, 256, function(g, w, h){ g.strokeStyle = 'rgba(15,20,50,.85)'; g.lineWidth = 5; g.lineCap = 'round'; g.beginPath(); g.moveTo(w * .15, h * .1); g.lineTo(w * .45, h * .42); g.lineTo(w * .38, h * .6); g.lineTo(w * .7, h * .9); g.moveTo(w * .45, h * .42); g.lineTo(w * .85, h * .35); g.stroke(); });
  var stripeT = tex(128, 32, function(g, w, h){ for(var i = 0; i < 8; i++){ g.fillStyle = i % 2 ? '#e9ecf5' : '#ff5d6c'; g.fillRect(i * w / 8, 0, w / 8, h); } }); stripeT.wrapS = THREE.RepeatWrapping;
  function asset(tag){ return window.Assets && Assets.byTag && Assets.byTag('item', tag)[0]; }
  // jar drawing: lid and base are preserved, sugar body repeats in long jar (no stretching)
  var jarC = {};
  function jarTex(a, tall){ var key = a.src.length + ':' + a.src.slice(-24) + tall; if(jarC[key]){ return jarC[key]; }
    var c = document.createElement('canvas'), t = new THREE.CanvasTexture(c), im = new Image(); c.width = 4; c.height = 4; t.anisotropy = 4;
    im.onload = function(){ var w = im.width, h = im.height, top = Math.round(h * 0.36), bot = Math.round(h * 0.18), H = Math.round(w * tall), mid = h - top - bot;
      c.width = w; c.height = H; var g = c.getContext('2d'); g.drawImage(im, 0, 0, w, top, 0, 0, w, top); g.drawImage(im, 0, h - bot, w, bot, 0, H - bot, w, bot);
      for(var y = top; y < H - bot; y += mid){ var n = Math.min(mid, H - bot - y); g.drawImage(im, 0, top, w, n, 0, y, w, n); }
      t.dispose(); t.needsUpdate = true; if(window.__csRender){ window.__csRender(); } };
    im.src = a.src; return jarC[key] = t;
  }
  var faceC = {};
  // AI face square drawn; stretching straight in long/wide blocks breaks the star: corners are preserved, starless strips are extended, star is printed in its own ratio
  function aiFace(a, W, H){
    var c = document.createElement('canvas'); c.width = W; c.height = H; var t = new THREE.CanvasTexture(c); t.anisotropy = 4; var im = new Image();
    im.onload = function(){ var g = c.getContext('2d'), s = im.width, m = Math.min(W, H), k = m / s;
      if(W === H){ g.drawImage(im, 0, 0, W, H); }
      else { var tall = H > W, half = s * 0.2, strip = s * 0.04;
        if(tall){ var e = half * k; g.drawImage(im, 0, 0, s, half, 0, 0, W, e); g.drawImage(im, 0, s - half, s, half, 0, H - e, W, e); g.drawImage(im, 0, half, s, strip, 0, e - 1, W, H - 2 * e + 2); }
        else { var f = half * k; g.drawImage(im, 0, 0, half, s, 0, 0, f, H); g.drawImage(im, s - half, 0, half, s, W - f, 0, f, H); g.drawImage(im, half, 0, strip, s, f - 1, 0, W - 2 * f + 2, H); }
        var cs = s * 0.6, o = s * 0.2, d = cs * k; g.drawImage(im, o, o, cs, cs, (W - d) / 2, (H - d) / 2, d, d); }
      t.needsUpdate = true; if(window.__csRender){ window.__csRender(); } };
    im.src = a.src; return t;
  }
  function faceTex(c, ar){ var key = c + ar.toFixed(1); if(faceC[key]){ return faceC[key]; }
    var W = ar >= 1 ? 128 : Math.round(128 * ar), H = ar >= 1 ? Math.round(128 / ar) : 128;
    var ai = window.Assets && Assets.byTag && Assets.byTag('item', 'cs_face' + Math.max(0, COL.indexOf(c)))[0];
    if(ai){ return faceC[key] = aiFace(ai, W, H); }
    return faceC[key] = (function(){ return tex(W, H, function(g, w, h){ var r = Math.min(w, h) * 0.18; g.beginPath(); g.moveTo(r, 0); g.arcTo(w, 0, w, h, r); g.arcTo(w, h, 0, h, r); g.arcTo(0, h, 0, 0, r); g.arcTo(0, 0, w, 0, r); g.closePath(); g.save(); g.clip();
      var gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, c); gr.addColorStop(1, c); g.fillStyle = gr; g.fillRect(0, 0, w, h);
      var sh = g.createLinearGradient(0, 0, 0, h); sh.addColorStop(0, 'rgba(255,255,255,.55)'); sh.addColorStop(.45, 'rgba(255,255,255,.08)'); sh.addColorStop(1, 'rgba(0,0,0,.28)'); g.fillStyle = sh; g.fillRect(0, 0, w, h); g.restore();
      g.lineWidth = 3; g.strokeStyle = 'rgba(0,0,0,.28)'; g.stroke();
      var cx = w / 2, cy = h / 2, R = Math.min(w, h) * 0.26; g.beginPath(); for(var i = 0; i < 10; i++){ var a = -Math.PI / 2 + i * Math.PI / 5, rr = i % 2 ? R * 0.45 : R; g.lineTo(cx + Math.cos(a) * rr, cy + Math.sin(a) * rr); } g.closePath(); g.fillStyle = 'rgba(255,255,255,.55)'; g.fill(); g.strokeStyle = 'rgba(0,0,0,.18)'; g.lineWidth = 2; g.stroke(); }); })(); }
  function stoneFace(ar){ var a = asset('cs_stone'); if(!a){ return stoneT; } var key = 'stone' + ar.toFixed(1);
    return faceC[key] || (faceC[key] = aiFace(a, ar >= 1 ? 128 : Math.round(128 * ar), ar >= 1 ? Math.round(128 / ar) : 128)); }
  var meshes = {};
  function worldPos(b){ var lx = b.x; return new THREE.Vector3(TX[b.t] - TWW / 2 + (lx + b.w / 2) * CELLU, PLAT + (b.y + b.h / 2) * CELLU, TZ[b.t]); }
  // cans and jars are real cylinders. The side wraps the middle of the pack's jar picture when there is one, otherwise painted bands with a star
  var wrapC = {}, capC = {};
  function star(g, cx, cy, R){ g.beginPath(); for(var i = 0; i < 10; i++){ var a = -Math.PI / 2 + i * Math.PI / 5, r = i % 2 ? R * 0.45 : R; g.lineTo(cx + Math.cos(a) * r, cy + Math.sin(a) * r); } g.closePath(); g.fill(); }
  function wrapTex(c){
    if(wrapC[c]){ return wrapC[c]; }
    var cv0 = document.createElement('canvas'); cv0.width = 384; cv0.height = 128; var g = cv0.getContext('2d'), t = new THREE.CanvasTexture(cv0); t.anisotropy = 4;
    g.fillStyle = COL[c]; g.fillRect(0, 0, 384, 128);
    g.fillStyle = 'rgba(255,255,255,.9)'; g.fillRect(0, 14, 384, 9); g.fillRect(0, 105, 384, 9);
    for(var i = 0; i < 3; i++){ star(g, 128 * i + 96, 64, 26); }
    var a = asset('cs_jar' + Math.max(1, c));
    if(a){ var im = new Image(); im.onload = function(){ var w = im.width, h = im.height; g.fillStyle = COL[c]; g.fillRect(0, 0, 384, 128);
        for(var k = 0; k < 3; k++){ g.drawImage(im, w * 0.2, h * 0.42, w * 0.6, h * 0.42, 128 * k, 0, 128, 128); } t.needsUpdate = true; if(window.__csRender){ window.__csRender(); } }; im.src = a.src; }
    return wrapC[c] = t;
  }
  function capTex(c){ return capC[c] || (capC[c] = tex(128, 128, function(g){ g.fillStyle = '#f4f1ea'; g.fillRect(0, 0, 128, 128); g.fillStyle = COL[c]; g.beginPath(); g.arc(64, 64, 46, 0, 6.3); g.fill(); g.fillStyle = '#ffffff'; star(g, 64, 64, 28); })); }
  function can(b, g, w, h){
    var r = Math.min(w, CELLU) * 0.47, cap = new THREE.MeshPhongMaterial({ map: capTex(b.c % COL.length), shininess: 90 });
    g.add(new THREE.Mesh(new THREE.CylinderGeometry(r, r, h - 0.1, 28), [new THREE.MeshPhongMaterial({ map: wrapTex(b.c % COL.length), shininess: 110, specular: 0x999999 }), cap, cap]));
    [-1, 1].forEach(function(sy){ var rim = part(new THREE.TorusGeometry(r * 0.97, 0.045, 10, 28), sy > 0 && b.k === 'j' ? goldM : creamM, g, 0, sy * (h / 2 - 0.055), 0); rim.rotation.x = Math.PI / 2; });
    if(b.k === 'j'){ part(new THREE.SphereGeometry(r * 0.28, 14, 10), goldM, g, 0, h / 2 + 0.02, 0).scale.y = 0.55; }
    g.rotation.y = 0;
  }
  var beamM = gloss(0xaebbd6, 60), gemM = gloss(0xff4f86, 150);
  function beam(b, g, w, h, d){   // long piece: steel body, gold end caps, a gem in the middle (theme packs put their block art on the face)
    var tall = b.h > b.w, L = tall ? h : w;
    g.add(new THREE.Mesh(boxGeo(w - 0.05, h - 0.05, d * 0.9, 0.07), beamM));
    var own = asset('cs_beam'), art = own || asset('cs_stone');
    if(art){ var f = new THREE.Mesh(new THREE.PlaneGeometry(w * 0.95, h * 0.9), new THREE.MeshBasicMaterial({ map: own ? aiFace(own, w >= h ? 256 : Math.round(256 * w / h), w >= h ? Math.round(256 * h / w) : 256) : stoneFace(w / h), transparent: true, depthWrite: false })); f.position.z = d * 0.45 + 0.075; g.add(f); }
    [-1, 1].forEach(function(sd){ var e = L / 2 - 0.13; part(boxGeo(tall ? w : 0.24, tall ? 0.24 : h, d, 0.05), goldM, g, tall ? 0 : sd * e, tall ? sd * e : 0, 0); });
    var gem = part(new THREE.OctahedronGeometry(0.24), gemM, g, 0, 0, d * 0.45 + 0.1); gem.scale.z = 0.55;
  }
  function makeMesh(b){
    var g = new THREE.Group(), w = b.w * CELLU, h = b.h * CELLU, d = CELLU * 0.92;
    if(b.k === 'j' || b.k === 'c'){ can(b, g, w, h); }
    else if(b.k === 'b'){ beam(b, g, w, h, d); }
    else {
      var isS = b.k === 's', colS = COL[b.c % COL.length], col = isS ? 0x4b63ad : new THREE.Color(colS).multiplyScalar(0.72).getHex();
      var body = new THREE.Mesh(boxGeo(w - 0.025, h - 0.025, d, 0.09), new THREE.MeshPhongMaterial({ color: col, shininess: isS ? 12 : 95, specular: isS ? 0x222244 : 0xaaaaaa })); g.add(body);
      var fs = isS ? (asset('cs_stone') ? 0.97 : 0.86) : 0.88, fmat = new THREE.MeshBasicMaterial({ map: isS ? stoneFace(w / h) : faceTex(colS, w / h), transparent: true, depthWrite: false });
      var face = new THREE.Mesh(new THREE.PlaneGeometry(w * fs, h * fs), fmat); face.position.z = d / 2 + 0.075; g.add(face);
      var back = face.clone(); back.position.z = -d / 2 - 0.075; back.rotation.y = Math.PI; g.add(back);   // visible while a knocked piece spins
      if(isS){ var ck = new THREE.Mesh(new THREE.PlaneGeometry(w * 0.9, h * 0.9), new THREE.MeshBasicMaterial({ map: crackT, transparent: true, depthWrite: false })); ck.position.z = d / 2 + 0.082; ck.visible = false; ck.name = 'crack'; g.add(ck); }
    }
    g.position.copy(worldPos(b)); scene.add(g); meshes[b.id] = g; return g;
  }
  blocks.forEach(makeMesh);
  var fadeT = {};
  function syncMeshes(dt){   // physics bodies position/angle -> three.js blocks; those falling from the platform slide toward the front (camera) and fade out
    world.items.forEach(function(it){
      var m = meshes[it.id]; if(!m || it.gone){ return; }
      var c = world.center(it); m.position.set(TX[it.t] - TWW / 2 + c.x * CELLU, PLAT + c.y * CELLU * (c.y < 0 ? PLAT / 1.465 : 1), TZ[it.t] + (c.y < 0.3 ? Math.min(2.4, (0.3 - c.y) * 0.45) : 0)); m.rotation.z = -c.a;
      if(it.fell && dt && it.body.speed > 0.6){ m.rotation.x += dt * (2 + it.id % 3) * (it.id % 2 ? 1 : -1); m.rotation.y += dt * (1.5 + it.id % 4 * 0.6); }
      if(it.fell && dt){ fadeT[it.id] = (fadeT[it.id] || 0) + dt; if(fadeT[it.id] > 1.1){ var k = Math.max(0, 1 - (fadeT[it.id] - 1.1) / 0.4); m.scale.setScalar(Math.max(0.001, k)); if(k <= 0){ scene.remove(m); delete meshes[it.id]; } } }
    });
  }

  // cannon: in front of camera, barrel rotates to target. Same language as drawings: bright blue barrel, gold ring, red tail, wooden spoked wheel, dark outline
  cannon = new THREE.Group();
  var barrel = new THREE.Group(); barrel.position.y = 0.3; cannon.add(barrel);
  // barrel: rotated profile (thick at tail, tapers towards mouth, opens at mouth). Profile along +y; tilted towards -z
  var prof = [[0.001, -0.5], [0.66, -0.42], [0.72, 0.0], [0.62, 0.7], [0.5, 1.55], [0.52, 1.78], [0.64, 1.98], [0.62, 2.1], [0.4, 2.1], [0.38, 1.7]].map(function(q){ return new THREE.Vector2(q[0], q[1]); });
  var tube = part(new THREE.LatheGeometry(prof, 36), blueM, barrel, 0, 0, 0, 0.045); tube.rotation.x = -Math.PI / 2;
  part(new THREE.CircleGeometry(0.4, 28), new THREE.MeshBasicMaterial({ color: 0x14081f, side: THREE.DoubleSide }), barrel, 0, 0, -1.76);   // mouth cavity
  [[2.04, 0.61, 0.11], [1.52, 0.52, 0.07], [0.12, 0.72, 0.09], [-0.34, 0.7, 0.085]].forEach(function(r){ part(new THREE.TorusGeometry(r[1], r[2], 14, 36), goldM, barrel, 0, 0, -r[0], 0.03); });
  var cap = part(new THREE.SphereGeometry(0.56, 30, 18), redM, barrel, 0, 0, 0.42, 0.04); cap.scale.set(1, 1, 0.55);
  part(new THREE.SphereGeometry(0.16, 18, 14), goldM, barrel, 0, 0, 0.78, 0.03);
  [[1.7, 0.18, blueM, -0.72], [1.4, 0.22, goldM, -0.62], [1.12, 0.26, redM, -0.52], [0.86, 0.3, blueM, -0.42]].forEach(function(q){ part(new THREE.CylinderGeometry(q[0], q[0] * 1.04, q[1], 48), q[2], cannon, 0, q[3], 0.1, 0.035); });
  [-1, 1].forEach(function(sx){
    part(boxGeo(0.3, 0.92, 0.9, 0.12), blueM, cannon, sx * 0.84, 0.06, 0.12, 0.035);
    var pin = part(new THREE.CylinderGeometry(0.2, 0.2, 0.16, 24), goldM, cannon, sx * 1.05, 0.3, 0.12, 0.03); pin.rotation.z = Math.PI / 2;
  });
  var shT = tex(128, 128, function(g){ var gr = g.createRadialGradient(64, 64, 8, 64, 64, 62); gr.addColorStop(0, 'rgba(20,60,10,.5)'); gr.addColorStop(1, 'rgba(20,60,10,0)'); g.fillStyle = gr; g.fillRect(0, 0, 128, 128); });
  var shd = part(new THREE.PlaneGeometry(4.4, 3.2), new THREE.MeshBasicMaterial({ map: shT, transparent: true, depthWrite: false }), cannon, 0, -0.86, 0); shd.rotation.x = -Math.PI / 2;
  barrel.rotation.x = 0.4;
  cannon.scale.setScalar(0.8);
  scene.add(cannon); frameCamera();   // cannon is at bottom-center of safe area, on the ground
  var cannonZ = cannon.position.z; window.addEventListener('resize', function(){ setTimeout(function(){ cannonZ = cannon.position.z; }, 0); });
  var BARREL_TIP = function(){ if(cannonModel){ var q = cannonTip.clone().applyAxisAngle(new THREE.Vector3(0, 1, 0), cannonModel.rotation.y - Math.PI - MODELTURN); cannon.localToWorld(q); return q; } var v = new THREE.Vector3(0, 0, -2.2); barrel.localToWorld(v); return v; };

  var ballT = tex(256, 128, function(g){ for(var i = 0; i < 8; i++){ g.fillStyle = i % 2 ? '#ffd23f' : '#ff4d5e'; g.fillRect(i * 32, 0, 32, 128); } g.fillStyle = '#ffffff'; for(var k = 0; k < 4; k++){ star(g, 64 * k + 16, 64, 17); } });
  var ballA = asset('cs_ball'), ballM = new THREE.MeshPhongMaterial({ map: ballA ? texLoader.load(ballA.src) : ballT, shininess: 130, specular: 0xffffff, emissive: 0x331100 });
  // ---- optional .glb models from the asset pack (roles cannon_3d, stand_3d). Convention: glTF front (+Z) = the barrel's firing direction
  var MODELS = {}; try{ MODELS = JSON.parse(document.getElementById('ad-assets').textContent).models || {}; }catch(e){}
  function loadModel(role, maxW, maxH, maxD, done){
    var src = MODELS[role] && MODELS[role][0]; if(!src || !THREE.GLTFLoader){ return; }
    var raw = atob(src.split(',')[1]), u = new Uint8Array(raw.length); for(var i = 0; i < raw.length; i++){ u[i] = raw.charCodeAt(i); }
    try{ new THREE.GLTFLoader().parse(u.buffer, '', function(g){
      var o = g.scene, holder = new THREE.Group();
      o.traverse(function(m){ if(!m.isMesh){ return; } var a = m.material, map = a.map || null; if(map){ map.encoding = THREE.LinearEncoding; }
        if(!m.geometry.attributes.normal){ m.geometry.computeVertexNormals(); }
        m.material = new THREE.MeshPhongMaterial({ map: map, color: a.color ? a.color.clone().convertLinearToSRGB() : 0xffffff, vertexColors: !!m.geometry.attributes.color, shininess: 60, specular: 0x555555, side: a.side }); });
      var box = new THREE.Box3().setFromObject(o), size = box.getSize(new THREE.Vector3()), mid = box.getCenter(new THREE.Vector3());
      var k = Math.min(maxW / Math.max(0.001, size.x), maxH / Math.max(0.001, size.y), maxD / Math.max(0.001, size.z));
      o.scale.multiplyScalar(k); o.position.set(-mid.x * k, -box.min.y * k, -mid.z * k); holder.add(o);
      done(holder, { w: size.x * k, h: size.y * k, d: size.z * k }); renderer.render(scene, camera);
    }, function(){}); }catch(e){}
  }
  var cannonModel = null, cannonTip = null, MODELTURN = (P.cannon_turn || 0) * Math.PI / 4;
  loadModel('cannon_3d', 3.4, 2.4, 3.4, function(m, s){ cannon.children.forEach(function(c){ c.visible = false; }); m.position.y = -0.85; m.rotation.y = Math.PI + MODELTURN; cannon.add(m); cannonModel = m; cannonTip = new THREE.Vector3(0, -0.85 + s.h * 0.75, -s.d / 2); });
  loadModel('stand_3d', 2.6, STANDY - 0.17, 2.0, function(m, s){ peds.forEach(function(p){ p.visible = false; var h = m.clone(); h.scale.y = (STANDY - 0.17) / s.h; p.parent.add(h); }); });
  // helpers
  var ray = new THREE.Raycaster();
  function toScreen(v){ var p = v.clone().project(camera); return { x: (p.x + 1) / 2 * fw, y: (1 - p.y) / 2 * fh }; }
  function cellPoint(gx, gy, t){ var lx = gx - t * (CW + GAP); return new THREE.Vector3(TX[t] - TWW / 2 + lx * CELLU, PLAT + gy * CELLU, TZ[t] + CELLU * 0.46); }
  function pickTarget(sx, sy){   // ray -> each tower plane; snaps to nearest living block (forgiving aim)
    ray.setFromCamera({ x: sx / fw * 2 - 1, y: -(sy / fh) * 2 + 1 }, camera); var best = null;
    for(var t = 0; t < TW; t++){
      var plane = new THREE.Plane(new THREE.Vector3(0, 0, 1), -(TZ[t] + CELLU * 0.46)), hit = new THREE.Vector3();
      if(!ray.ray.intersectPlane(plane, hit)){ continue; }
      var lx = (hit.x - (TX[t] - TWW / 2)) / CELLU, ly = (hit.y - PLAT) / CELLU, near = null;
      world.items.forEach(function(it){ if(it.t !== t || it.gone || it.fell){ return; } var c = world.center(it), dx = Math.max(Math.abs(lx - c.x) - it.w / 2, 0), dy = Math.max(Math.abs(ly - c.y) - it.h / 2, 0), d = Math.hypot(dx, dy);
        if(!near || d < near.d){ near = { d: d, c: c }; } });
      if(!near){ continue; }
      if(near.d > 1.1){ lx = near.c.x; ly = near.c.y; }
      if(!best || near.d < best.d - 0.001 || (Math.abs(near.d - best.d) < 0.001 && hit.z > best.z)){ best = { t: t, lx: lx, ly: ly, gx: lx + t * (CW + GAP), gy: ly, d: near.d, z: hit.z }; }
    }
    return best;
  }

  // animation loop: runs only while interaction continues (no idle animation)
  var physOn = false, phAcc = 0, phMin = 0, inFlight = 0, lastFire = 0, hitStep = 0, praiseAt = 0, praiseBase = 0, anims = [], rafOn = false, last = 0, shakeT = 0, shakeA = 1, tsT = 0, tsK = 1;   // tsT/tsK: hit pause and slow motion
  function slowmo(sec, k){ tsT = sec; tsK = k; kick(); }
  function frame(now){
    var dt = Math.min(0.05, (now - last) / 1000); last = now; if(tsT > 0){ tsT -= dt; dt *= tsK; if(tsT <= 0){ tsK = 1; } }
    var cur = anims; anims = []; cur.forEach(function(a){ if(a(dt)){ anims.push(a); } });   // ensure items added during animation (collision -> debris -> collapse) do not disappear
    if(shakeT > 0){ shakeT -= dt; var k = Math.max(0, shakeT) / 0.3; camera.position.set(camBase.x + (Math.random() - .5) * .22 * k * shakeA, camBase.y + (Math.random() - .5) * .16 * k * shakeA, camBase.z); if(shakeT <= 0){ camera.position.copy(camBase); } }
    if(physOn){ phAcc += dt; var ns = 0; while(phAcc >= 1 / 60 && ns < 5){ world.step(); phAcc -= 1 / 60; ns++; handleEv(); if(world.atRest() && world.steps > phMin){ physOn = false; break; } } syncMeshes(dt); score();
      if(physOn && world.steps - hitStep > 1800){ physOn = false; } }   // safety only: the world says when it is at rest
    var leaving = world.items.some(function(it){ return it.fell && !it.gone && meshes[it.id]; });
    if(leaving && !physOn){ syncMeshes(dt); }   // pieces off the stand keep fading out after the physics has stopped, or they would hang there
    judge();
    renderer.render(scene, camera);
    if(anims.length || shakeT > 0 || physOn || leaving){ requestAnimationFrame(frame); } else { rafOn = false; }
  }
  function kick(){ if(!rafOn){ rafOn = true; last = performance.now(); requestAnimationFrame(frame); } }
  window.addEventListener('resize', function(){ frameCamera(); placeHud(); renderer.render(scene, camera); });
  window.__csRender = function(){ renderer.render(scene, camera); };
  renderer.render(scene, camera);

  // ======== GAME ========
  var hud = document.createElement('div'); hud.className = 'cs-shots'; field.appendChild(hud);
  prog = document.createElement('div'); prog.className = 'cs-prog'; prog.innerHTML = '<i class="cs-pf"></i><b style="left:50%">\u2605</b><b style="left:75%">\u2605</b><b style="left:100%">\u2605</b>'; field.appendChild(prog); var pf = prog.firstChild; frameCamera();
  function drawHud(){ hud.innerHTML = '<i class="cs-dot"></i><b>' + shots + '</b>'; hud.classList.toggle('empty', shots <= 0); hud.setAttribute('aria-label', shots + ' shots left'); }
  // badge stays immediately left of the ball (on every aspect ratio): it used to stay under the title at top left
  function placeHud(){ var v = cannon.position.clone(); v.x -= 1.45; v.y += 0.15; var q = toScreen(v); hud.style.left = Math.max(34, Math.min(fw - 34, q.x - 30)) + 'px'; hud.style.top = q.y + 'px'; }
  drawHud(); placeHud();
  var ret = document.createElement('div'); ret.className = 'cs-ret'; field.appendChild(ret);
  var proxy = document.createElement('div'); proxy.className = 'cs-proxy'; field.appendChild(proxy);
  function score(){ scoreEl.textContent = Math.min(world.cleared(), need) + ' / ' + need; pf.style.width = Math.min(100, world.cleared() / need * 100) + '%'; }
  score();
  var over = false, aiming = false;

  function aim(sx, sy){
    var tg = pickTarget(sx, sy); if(!tg){ return null; }
    var p = cellPoint(tg.gx, tg.gy, tg.t), s = toScreen(p); ret.style.cssText = 'left:' + s.x + 'px;top:' + s.y + 'px;opacity:1';
    var lk = new THREE.Vector3().subVectors(p, cannon.position); var yaw = Math.atan2(lk.x, -lk.z), pit = Math.atan2(lk.y, Math.sqrt(lk.x * lk.x + lk.z * lk.z));
    barrel.rotation.set(0.22 + pit * 0.8, -yaw, 0); if(cannonModel){ cannonModel.rotation.y = Math.PI + MODELTURN - yaw; } renderer.render(scene, camera);
    return tg;
  }
  function burst(v, n, cols){ var s = toScreen(v); Art.burst(s.x, s.y, { colors: cols, count: n, size: 5, ring: 0 }); }
  var lastSnap = 0, chain = 0;
  var dustT = tex(64, 64, function(g){ var gr = g.createRadialGradient(32, 32, 2, 32, 32, 30); gr.addColorStop(0, 'rgba(255,248,230,.95)'); gr.addColorStop(1, 'rgba(255,248,230,0)'); g.fillStyle = gr; g.fillRect(0, 0, 64, 64); });
  var crumbG = new THREE.BoxGeometry(0.15, 0.15, 0.15), ringG = new THREE.RingGeometry(0.42, 0.56, 28);
  function puff(at, size, n){ for(var i = 0; i < n; i++){ (function(i){ var m = new THREE.Sprite(new THREE.SpriteMaterial({ map: dustT, transparent: true, depthWrite: false, opacity: 0.8 })); m.position.copy(at); scene.add(m);
    var a = i / n * 6.283 + rnd(), vx = Math.cos(a) * (0.8 + rnd()), vy = Math.sin(a) * 0.5 + 0.4, life = 0;
    anims.push(function(dt){ life += dt; m.position.x += vx * dt; m.position.y += vy * dt; var k = life / 0.55; m.scale.setScalar(size * (0.5 + k)); m.material.opacity = 0.8 * Math.max(0, 1 - k); if(k >= 1){ scene.remove(m); m.material.dispose(); return false; } return true; }); })(i); } }
  function ring(at){ var m = new THREE.Mesh(ringG, new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.9, depthWrite: false, side: THREE.DoubleSide })); m.position.copy(at); m.position.z += 0.25; scene.add(m); var life = 0;
    anims.push(function(dt){ life += dt; m.scale.setScalar(1 + life * 9); m.material.opacity = Math.max(0, 0.9 - life * 3.2); if(life >= 0.28){ scene.remove(m); m.material.dispose(); return false; } return true; }); }
  function crumbs(at, color, n){ var mat = new THREE.MeshPhongMaterial({ color: new THREE.Color(color), emissive: new THREE.Color(color).multiplyScalar(0.25) });
    for(var i = 0; i < n; i++){ (function(){ var m = new THREE.Mesh(crumbG, mat); m.position.copy(at); m.scale.setScalar(0.6 + rnd() * 0.9); scene.add(m);
      var vx = (rnd() - .5) * 7, vy = 1.5 + rnd() * 5, vz = rnd() * 3, life = 0;
      anims.push(function(dt){ life += dt; vy -= 15 * dt; m.position.x += vx * dt; m.position.y = Math.max(0.08, m.position.y + vy * dt); m.position.z += vz * dt; m.rotation.x += 9 * dt; m.rotation.y += 7 * dt; if(life >= 0.8){ scene.remove(m); return false; } return true; }); })(); } }
  var MATSOUND = { n: 'snap', c: 'coin', j: 'pop', b: 'land', s: 'land' };
  function handleEv(){   // physics events: jar broken -> glass pieces; block fell from platform -> slight sound
    world.ev.forEach(function(e){
      if(e.type === 'shatter'){ var m = meshes[e.id], it = world.byId(e.id); if(!m || !it){ return; } scene.remove(m); delete meshes[e.id]; var o = m.position.clone(), cl = COL[it.c % COL.length], cols = [cl, '#ffffff'];
        for(var q = 0; q < 9; q++){ (function(){ var sh = new THREE.Mesh(new THREE.TetrahedronGeometry(0.13 + rnd() * 0.12), new THREE.MeshPhongMaterial({ color: new THREE.Color(cols[q % 2]), transparent: true, opacity: .9, shininess: 120 })); sh.position.copy(o); scene.add(sh);
          var vx = (rnd() - .5) * 6, vy = 2 + rnd() * 4, vz = (rnd() - .3) * 4, life = 0; anims.push(function(dt){ life += dt; vy -= 14 * dt; sh.position.x += vx * dt; sh.position.y = Math.max(0.1, sh.position.y + vy * dt); sh.position.z += vz * dt; sh.rotation.x += 6 * dt; sh.rotation.z += 5 * dt; sh.material.opacity = Math.max(0, 1 - Math.max(0, life - .6) / .5); if(life >= 1.1){ scene.remove(sh); return false; } return true; }); })(); }
        burst(o, 16, [cl, '#ffffff', '#ffe08a']); Sound.play('pop'); }
      else if(e.type === 'knock'){ var ki = world.byId(e.id), km = meshes[e.id]; if(ki && km){ crumbs(km.position, ki.k === 'b' || ki.k === 's' ? '#c7d2ea' : COL[ki.c % COL.length], 9); Sound.play(MATSOUND[ki.k]); } toss(e.id); }
      else if(e.type === 'fall'){ var fi = world.byId(e.id), fm = meshes[e.id]; if(fi && fm){ puff(fm.position, 0.7, 3); } var tn = performance.now(); if(fi && tn - lastSnap > 90){ lastSnap = tn; chain++; Sound.play(MATSOUND[fi.k], { step: Math.min(12, chain) }); } }
    });
    world.ev.length = 0;
  }
  // the struck piece spins away behind the stand
  function toss(id){ var m = meshes[id]; if(!m){ return; } delete meshes[id];
    var vx = (rnd() - .5) * 5 + m.position.x * 0.5, vy = 4 + rnd() * 3, vz = -(7 + rnd() * 5), rx = (rnd() - .5) * 14, ry = (rnd() - .5) * 14, life = 0;
    anims.push(function(dt){ life += dt; vy -= 15 * dt; m.position.x += vx * dt; m.position.y = Math.max(0.35, m.position.y + vy * dt); m.position.z += vz * dt; m.rotation.x += rx * dt; m.rotation.y += ry * dt;
      if(life > 0.8){ m.scale.setScalar(Math.max(0.001, 1 - (life - 0.8) / 0.4)); } if(life >= 1.2){ scene.remove(m); return false; } return true; }); }
  function fire(sx, sy){
    var now = performance.now(); if(over || shots <= 0 || now - lastFire < 180){ return; }
    var tg = aim(sx, sy); if(!tg){ return; }
    lastFire = now; shots--; drawHud(); launch(tg);
  }
  function opening(){   // one free ball so the ad starts with a collapse; skipped if the player is faster
    if(touched || over){ return; }
    var o = CSLogic.introShot(layout), p = cellPoint(o.lx + o.t * (CW + GAP), o.ly, o.t), sc = toScreen(p);
    aim(sc.x, sc.y); ret.style.opacity = 0; launch({ t: o.t, lx: o.lx, ly: o.ly, gx: o.lx + o.t * (CW + GAP), gy: o.ly });
  }
  function launch(tg){
    inFlight++; Sound.play('whoosh'); ret.style.opacity = 0;
    var from = BARREL_TIP(), to = cellPoint(tg.gx, tg.gy, tg.t), ball = new THREE.Mesh(new THREE.SphereGeometry(0.36, 28, 20), ballM); outline(ball, 0.035); scene.add(ball);
    var t = 0, dur = Math.max(0.34, Math.min(0.6, from.distanceTo(to) / 26)), trailN = 0, cz = cannonZ;
    burst(from, 10, ['#ffffff', '#ffd23f', '#ff7a1a']); var fl = new THREE.Mesh(new THREE.SphereGeometry(0.55, 14, 10), new THREE.MeshBasicMaterial({ color: 0xfff3b0, transparent: true, opacity: .95 })); fl.position.copy(from); scene.add(fl);
    var rt = 0; anims.push(function(dt){ rt += dt; var k = Math.min(1, rt / 0.28); cannon.position.z = cz + 0.5 * Math.sin(Math.min(1, k * 1.6) * Math.PI) * (1 - k * 0.5); barrel.position.z = 0.4 * Math.sin(Math.min(1, rt / 0.2) * Math.PI);
      fl.scale.setScalar(1 + rt * 5); fl.material.opacity = Math.max(0, .95 - rt * 6); if(rt >= 0.28){ cannon.position.z = cz; barrel.position.z = 0; scene.remove(fl); return false; } return true; });
    anims.push(function(dt){ t += dt / dur; var u = Math.min(1, t); ball.position.lerpVectors(from, to, u); ball.position.y += Math.sin(u * Math.PI) * 0.9; ball.rotation.x += 0.4; ball.scale.setScalar(1 + 0.25 * Math.sin(u * Math.PI));
      if((trailN++ & 1) === 0){ var tr = new THREE.Mesh(new THREE.SphereGeometry(0.2, 10, 8), new THREE.MeshBasicMaterial({ color: 0xffc34d, transparent: true, opacity: .6 })); tr.position.copy(ball.position); scene.add(tr); var tl = 0; anims.push(function(d2){ tl += d2; tr.scale.setScalar(Math.max(0.01, 1 - tl / 0.3)); tr.material.opacity = .6 * Math.max(0, 1 - tl / 0.3); if(tl >= 0.3){ scene.remove(tr); return false; } return true; }); }
      if(u >= 1){ scene.remove(ball); impact(tg); return false; } return true; });
    kick();
  }
  var lastAt = null;
  function impact(tg){
    var at = cellPoint(tg.gx, tg.gy, tg.t); lastAt = at; inFlight--;
    if(!praiseAt){ praiseBase = world.cleared(); chain = 0; }
    var n = world.hit(tg.t, tg.lx, tg.ly);
    Sound.play('bomb'); if(window.Juice){ Juice.impact(n > 2 ? 3 : 2); } shakeT = 0.3; shakeA = 0.7 + Math.min(1.6, n * 0.3); slowmo(n >= 4 ? 0.3 : 0.07, n >= 4 ? 0.4 : 0.15);
    burst(at, 14, ['#ffffff', '#ffd23f']); ring(at); puff(at, 1.1, 5);
    world.items.forEach(function(it){ var m = meshes[it.id]; if(!m || it.gone || it.k !== 's'){ return; } var ck = m.getObjectByName('crack'); if(ck){ ck.visible = it.hp < it.hp0; } });
    handleEv(); score(); hitStep = world.steps; praiseAt = world.steps + 60; phMin = world.steps + 24; if(!physOn){ phAcc = 0; physOn = true; } kick();
  }
  function praise(){
    praiseAt = 0; var gained = world.cleared() - praiseBase, sp = toScreen(lastAt || new THREE.Vector3(0, 3, 0));
    if(gained > 0){ Art.text(sp.x, sp.y - 20, gained >= 8 ? 'AMAZING!' : (gained >= 4 ? 'GREAT!' : '+' + gained), gained >= 4 ? '#ffd23f' : '#ffffff', gained >= 4 ? 30 : 22, 'cs-pop'); }
  }
  function judge(){   // called every frame: pieces still falling after the last shot can still finish the level
    if(over){ return; }
    if(world.cleared() >= need){ win(); return; }
    if(praiseAt && (world.steps >= praiseAt || !physOn)){ praise(); }
    if(shots <= 0 && !inFlight && (!physOn || world.steps - hitStep > 600)){ over = true; Art.lose(world.cleared() >= need * 0.6 ? 'So close!' : 'Out of shots!'); }
  }
  function win(){ over = true; slowmo(1.2, 0.22); closeUp(); setTimeout(finish, 1000); }
  function finish(){ hookEl.textContent = cfg.texts.win; cta.classList.add('pulse'); Sound.play('win'); winShow(); }
  function closeUp(){ var from = camBase.clone(), goal = new THREE.Vector3(0, STANDY + 1.2, 0), life = 0;
    anims.push(function(dt){ life += dt / Math.max(0.2, tsK); var k = Math.min(1, life / 0.9), e = k * k * (3 - 2 * k); camBase.copy(from).lerp(goal, 0.2 * e); camera.position.copy(camBase); return k < 1; }); kick(); }
  function winShow(){   // winning: confetti rain, cannon jump, text
    var w = fw, cols = ['#ffd23f', '#ff5d6c', '#4f9bff', '#58d68d', '#ffffff'];
    for(var i = 0; i < 5; i++){ (function(i){ setTimeout(function(){ Art.burst(w * (0.15 + 0.175 * i), fh * 0.25, { colors: cols, count: 22, size: 6, ring: 0 }); }, i * 120); })(i); }
    Art.text(fw / 2, fh * 0.36, 'WELL DONE!', '#ffd23f', 38, 'cs-win'); if(window.Juice){ Juice.impact(3); }
    var wt = 0, cy0 = cannon.position.y; anims.push(function(dt){ wt += dt; cannon.position.y = cy0 + Math.abs(Math.sin(wt * 9)) * 0.45 * Math.max(0, 1 - wt / 1.2); if(wt >= 1.2){ cannon.position.y = cy0; return false; } return true; }); kick();
  }
  function pt(e){ var r = field.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; }
  var touched = false; field.style.touchAction = 'none'; field.style.cursor = 'pointer';
  if(P.intro){ setTimeout(opening, 500); }
  field.addEventListener('pointerdown', function(e){ touched = true; if(over){ return; } aiming = true; var p = pt(e); aim(p.x, p.y); });
  field.addEventListener('pointermove', function(e){ if(!aiming || over){ return; } var p = pt(e); aim(p.x, p.y); });
  field.addEventListener('pointerup', function(e){ if(!aiming){ return; } aiming = false; var p = pt(e); fire(p.x, p.y); });
  field.addEventListener('pointercancel', function(){ aiming = false; ret.style.opacity = 0; });
  function bestScreen(){ var bs = world.bestShot(8); if(!bs){ return null; } var s = toScreen(cellPoint(bs.lx + bs.t * (CW + GAP), bs.ly, bs.t)); return { x: s.x, y: s.y }; }
  function hintScreen(){ var live = world.items.filter(function(it){ return !it.gone && !it.fell; }), pick = null, most = -1;
    live.forEach(function(it){ var c = world.center(it), n = 0; live.forEach(function(o){ var q = world.center(o); if(o.t === it.t && q.y > c.y + 0.5 && Math.abs(q.x - c.x) < 0.8){ n++; } }); if(n > most){ most = n; pick = { x: c.x, y: c.y, t: it.t }; } });
    if(!pick){ return null; } var s = toScreen(cellPoint(pick.x + pick.t * (CW + GAP), pick.y, pick.t)); return { x: s.x, y: s.y }; }
  if(window.Juice){ Juice.hint(function(){ if(over || inFlight || physOn){ return null; } var s = hintScreen(); if(!s){ return null; } proxy.style.cssText = 'left:' + (s.x - 20) + 'px;top:' + (s.y - 20) + 'px;width:40px;height:40px'; return { from: proxy }; }); }
  window.__ad = { leaving: function(){ return world.items.filter(function(it){ return it.fell && !it.gone && meshes[it.id]; }).length; }, busy: function(){ return inFlight > 0 || physOn; }, stats: function(){ return { total: TOTAL, need: need, shots: shots }; }, shotsLeft: function(){ return shots; }, solved: function(){ return world.cleared() >= need; }, cleared: function(){ return world.cleared(); },
    best: bestScreen, fire: fire, fireCell: function(lx, ly, tt){ var s = toScreen(cellPoint(lx + tt * (CW + GAP), ly, tt)); fire(s.x, s.y); },
    blocks: function(){ return world.items.map(function(it){ var c = world.center(it); return { id: it.id, t: it.t, k: it.k, x: c.x - it.w / 2, y: c.y - it.h / 2, w: it.w, h: it.h, gone: it.gone, fell: it.fell }; }); } };
})();

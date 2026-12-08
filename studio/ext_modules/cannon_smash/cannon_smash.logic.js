// cannon_smash LOGIC: layout generation + Matter.js (2D, side view) physics world. Does not know DOM/three; also works in Node (rl_balance.py uses this).
// Coordinate: cell unit, tower local (x right, y up from platform). Physics world is y down and 40 pixels = 1 cell. Same seed + same shots = same result (fixed step, seeded randomness).
var CSLogic = (function(){
  var M = (typeof Matter !== 'undefined') ? Matter : null;
  var U = 40, GROUND = 1 << 6, PLATC = 1.59, DT = 1000 / 60;
  var COLN = 6;

  function rngOf(s0){ var seed = s0 >>> 0; return function(){ seed = (seed + 0x6D2B79F5) >>> 0; var t = seed; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

  // ---- arrangement: block = {id,t,k,x,y,w,h,hp,hp0,c}; k: 'n' normal, 'b' long bar, 's' stone (heavy), 'j' jar. x,y inside tower (from bottom). Patterns: full, columns, bridge, pyramid
  function mask(L, CW, RH){
    return function(x, y){
      if(L === 2){ var hgt = (x === 0 || x === CW - 1) ? RH : (x % 2 ? Math.max(2, Math.floor(RH * 0.55)) : RH); return y < hgt; }
      if(L === 3){ if(x === 0 || x === CW - 1){ return y < RH; } return y === RH - 1 || y < Math.max(1, Math.floor(RH / 3)); }
      if(L === 4){ var inset = Math.floor(y * CW / (2 * RH + 1)); return x >= inset && x < CW - inset; }
      return true;
    };
  }
  function makeLayout(P, rnd){
    var TW = P.towers, CW = P.cols, RH = P.rows, GAP = 1, nid = 0, blocks = [];
    for(var t = 0; t < TW; t++){
      var L = P.layout || 0; if(!L){ var r = rnd(); L = r < 0.3 ? 1 : (r < 0.55 ? 2 : (r < 0.8 ? 3 : 4)); if(CW < 3 && L !== 1){ L = 1; } }
      var has = mask(L, CW, RH), occ = {}, out = [];
      var free = function(x, y, w, h){ for(var i = 0; i < w; i++){ for(var j = 0; j < h; j++){ if(x + i >= CW || y + j >= RH || occ[(x + i) + ',' + (y + j)] || !has(x + i, y + j)){ return false; } } } return true; };
      var put = function(k, w, h, hp, c){
        for(var n = 0; n < 50; n++){ var x = Math.floor(rnd() * CW), y = Math.floor(rnd() * RH);
          if(free(x, y, w, h)){ var b = { id: ++nid, t: t, k: k, x: x, y: y, w: w, h: h, hp: hp, hp0: hp, c: c }; for(var i = 0; i < w; i++){ for(var j = 0; j < h; j++){ occ[(x + i) + ',' + (y + j)] = 1; } } out.push(b); return true; } }
        return false;
      };
      var st = Math.ceil(P.stone / TW), br = Math.ceil(P.bars / TW), jr = Math.ceil(P.jars / TW), i;
      // bridge: top row, SINGLE beam sitting on two side columns (if there were separate cells, the middle ones would be hollow and float in air)
      if(L === 3 && CW >= 3){ out.push({ id: ++nid, t: t, k: 'b', x: 0, y: RH - 1, w: CW, h: 1, hp: 1, hp0: 1, c: 5 }); for(i = 0; i < CW; i++){ occ[i + ',' + (RH - 1)] = 1; } }
      for(i = 0; i < st; i++){ if(rnd() < 0.5){ put('s', 2, 1, 4, 0); } else { put('s', 1, 2, 4, 0); } }
      for(i = 0; i < br; i++){ put('b', 1, 2 + Math.floor(rnd() * 3), 0, 5); }
      for(i = 0; i < jr; i++){ put('j', 1, rnd() < 0.4 ? 2 + Math.floor(rnd() * 2) : 1, 1, 1 + Math.floor(rnd() * 5)); }
      for(var y = 0; y < RH; y++){ for(var x = 0; x < CW; x++){ if(has(x, y) && !occ[x + ',' + y]){ occ[x + ',' + y] = 1; out.push({ id: ++nid, t: t, k: 'n', x: x, y: y, w: 1, h: 1, hp: 1, hp0: 1, c: y % COLN }); } } }
      out.forEach(function(b){ if(b.k === 'b'){ b.hp = b.hp0 = Math.max(b.w, b.h); } blocks.push(b); });
    }
    var total = 0; blocks.forEach(function(b){ total += b.w * b.h; });
    return { blocks: blocks, TW: TW, CW: CW, RH: RH, GAP: GAP, TOTAL: total };
  }

  // ---- physics world
  function ofx(L, t){ return t * (L.CW + L.GAP + 4); }
  function World(layout, snap){
    var self = this, eng = M.Engine.create({ enableSleeping: true, positionIterations: 10, velocityIterations: 8 });
    eng.gravity.y = 1; eng.gravity.scale = 0.0012;
    this.L = layout; this.eng = eng; this.items = []; this.ev = []; this.steps = 0; this.restN = 0;
    var CW = layout.CW, TW = layout.TW, add = [];
    for(var t = 0; t < TW; t++){ add.push(M.Bodies.rectangle((ofx(layout, t) + CW / 2) * U, 0.25 * U, (CW + 0.5) * U, 0.5 * U, { isStatic: true, friction: 0.9, collisionFilter: { category: 1 << t, mask: 0xFFFF } })); }
    add.push(M.Bodies.rectangle(layout.TW * (CW + layout.GAP + 4) * U / 2, (PLATC + 2) * U, 600 * U, 4 * U, { isStatic: true, friction: 0.9, collisionFilter: { category: GROUND, mask: 0xFFFF } }));
    layout.blocks.forEach(function(b){
      var s = snap ? snap.byId[b.id] : null, dens = b.k === 's' ? 0.006 : (b.k === 'j' ? 0.0012 : 0.002);
      var body = M.Bodies.rectangle((ofx(layout, b.t) + b.x + b.w / 2) * U, -(b.y + b.h / 2) * U, b.w * U - 1.6, b.h * U - 1.6,
        { friction: 0.75, frictionStatic: 1.2, restitution: 0.04, density: dens, chamfer: { radius: 3 }, sleepThreshold: 40, collisionFilter: { category: 1 << b.t, mask: (1 << b.t) | GROUND } });
      body.csId = b.id;
      var it = { id: b.id, t: b.t, k: b.k, w: b.w, h: b.h, c: b.c, hp: b.hp, hp0: b.hp0, body: body, gone: false, fell: false, shat: false };
      if(s){ M.Body.setPosition(body, { x: s.x, y: s.y }); M.Body.setAngle(body, s.a); M.Body.setVelocity(body, { x: s.vx, y: s.vy }); M.Body.setAngularVelocity(body, s.av); it.hp = s.hp; it.gone = s.gone; it.fell = s.fell; it.shat = s.shat; }
      if(!it.gone){ add.push(body); }
      self.items.push(it);
    });
    M.Composite.add(eng.world, add);
    if(!snap){ this.items.forEach(function(it){ M.Sleeping.set(it.body, true); }); }       // sleeps at start: tower does not move
    else { this.items.forEach(function(it){ if(!it.gone && it.body.speed < 0.05){ M.Sleeping.set(it.body, true); } }); }
    M.Events.on(eng, 'collisionStart', function(e){
      e.pairs.forEach(function(pr){
        var a = pr.bodyA, b = pr.bodyB; if(a.csId === undefined && b.csId === undefined){ return; }
        var rv = Math.hypot(a.velocity.x - b.velocity.x, a.velocity.y - b.velocity.y);
        if(rv < 5) { return; }
        [a, b].forEach(function(x){ if(x.csId === undefined){ return; } var it = self.byId(x.csId); if(it && it.k === 'j' && !it.gone){ self.shatter(it); } });
      });
    });
  }
  World.prototype.byId = function(id){ for(var i = 0; i < this.items.length; i++){ if(this.items[i].id === id){ return this.items[i]; } } return null; };
  // In Matter, a sleeping body does not wake up automatically when the support below it is removed (block stays in air): when something is missing, the entire tower is awakened
  World.prototype.wake = function(t){ this.items.forEach(function(it){ if(it.t === t && !it.gone){ M.Sleeping.set(it.body, false); it.body.sleepThreshold = 1e9; } }); this.restN = 0; };   // once touched, the tower never sleeps again: block that loses support later also falls
  World.prototype.shatter = function(it){ if(it.gone){ return; } it.gone = it.shat = true; M.Composite.remove(this.eng.world, it.body); this.wake(it.t); this.ev.push({ type: 'shatter', id: it.id, x: it.body.position.x / U, y: -it.body.position.y / U }); };
  // local coordinate (cell) -> center inside tower
  World.prototype.center = function(it){ var p = it.body.position; return { x: p.x / U - ofx(this.L, it.t), y: -p.y / U, a: it.body.angle }; };
  World.prototype.hit = function(t, px, py){
    var self = this, CW = this.L.CW, BASEM = 2.98, n = 0;
    this.wake(t);
    this.items.forEach(function(it){
      if(it.t !== t || it.gone){ return; }
      var c = self.center(it), dx = Math.max(Math.abs(px - c.x) - it.w / 2, 0), dy = Math.max(Math.abs(py - c.y) - it.h / 2, 0), d = Math.hypot(dx, dy);
      if(d > 1.9){ return; }
      if(it.k === 'j' && d <= 0.7){ self.shatter(it); n++; return; }
      var f = d <= 0.62 ? 1 : Math.pow(Math.max(0, 1 - (d - 0.62) / 1.28), 1.3); if(f <= 0.02){ return; }
      var vx = c.x - px, vy = c.y - py, Ln = Math.hypot(vx, vy); if(Ln < 0.05){ vx = c.x >= CW / 2 ? 1 : -1; vy = 0.3; Ln = Math.hypot(vx, vy); }
      vx /= Ln; vy = vy / Ln * 0.55 + 0.4;
      var S = 7.2 * f / Math.pow(it.body.mass / BASEM, it.k === 's' ? 0.62 : 0.4);
      M.Sleeping.set(it.body, false);
      M.Body.setVelocity(it.body, { x: it.body.velocity.x + vx * S, y: it.body.velocity.y - vy * S });
      M.Body.setAngularVelocity(it.body, it.body.angularVelocity - vx * 0.05 * f / Math.sqrt(it.w * it.h) + ((it.id % 3) - 1) * 0.006);
      if(d <= 0.62 && it.k === 's'){ it.hp -= 1; }
      n++;
    });
    this.restN = 0; this.hits = (this.hits || 0) + 1;
    return n;
  };
  World.prototype.step = function(){
    M.Engine.update(this.eng, DT); this.steps++;
    var moving = false, self = this;
    this.items.forEach(function(it){
      if(it.gone){ return; }
      var b = it.body;
      if(!it.fell && b.position.y > 0.35 * U){ it.fell = true; self.ev.push({ type: 'fall', id: it.id }); }
      if(!it.fell && !b.isSleeping && (b.speed > 0.08 || Math.abs(b.angularSpeed) > 0.002)){ moving = true; }
    });
    this.restN = moving ? 0 : this.restN + 1;
  };
  World.prototype.atRest = function(){ return this.restN >= 36; };      // slow tilting block should also end
  World.prototype.runToRest = function(maxSteps){ var n = 0; while(!this.atRest() && n++ < (maxSteps || 420)){ this.step(); } this.ev.length = 0; };
  World.prototype.cleared = function(){ var n = 0; this.items.forEach(function(it){ if(it.shat || it.fell){ n += it.w * it.h; } }); return n; };
  World.prototype.snapshot = function(){
    var byId = {}; this.items.forEach(function(it){ var b = it.body; byId[it.id] = { x: b.position.x, y: b.position.y, a: b.angle, vx: b.velocity.x, vy: b.velocity.y, av: b.angularVelocity, hp: it.hp, gone: it.gone, fell: it.fell, shat: it.shat }; });
    return { byId: byId };
  };
  World.prototype.destroy = function(){ M.Events.off(this.eng); M.Composite.clear(this.eng.world, false); M.Engine.clear(this.eng); };

  // ---- greedy best shot (hint + balancing simulator): candidate = center of stationary blocks; each is tested from the snapshot
  World.prototype.bestShot = function(nCand){
    var live = this.items.filter(function(it){ return !it.gone && !it.fell; }); if(!live.length){ return null; }
    var self = this, snap = this.snapshot(), base = this.cleared();
    live.sort(function(a, b){ return a.t - b.t || a.body.position.y - b.body.position.y || a.id - b.id; });
    var cand = [], step = Math.max(1, live.length / (nCand || 8)); for(var q = 0; q < live.length && cand.length < (nCand || 8); q += step){ cand.push(live[Math.floor(q)]); }
    var best = null;
    cand.forEach(function(it){
      var w = new World(self.L, snap), c = w.center(w.byId(it.id)); w.hit(it.t, c.x, c.y); w.runToRest(360);
      var gain = w.cleared() - base; if(!best || gain > best.gain){ best = { t: it.t, lx: c.x, ly: c.y, gain: gain, id: it.id }; } w.destroy();
    });
    return best;
  };

  return { U: U, makeLayout: makeLayout, World: World, rngOf: rngOf, COLN: COLN, PLATC: PLATC, ofx: ofx };
})();

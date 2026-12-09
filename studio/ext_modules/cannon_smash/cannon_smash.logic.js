// cannon_smash LOGIC: layout generation + Matter.js (2D, side view) physics world. Does not know DOM/three; also works in Node (rl_balance.py uses this).
// Coordinate: cell unit, tower local (x right, y up from platform). Physics world is y down and 40 pixels = 1 cell. Same seed + same shots = same result (fixed step, seeded randomness).
var CSLogic = (function(){
  var M = (typeof Matter !== 'undefined') ? Matter : null;
  var U = 40, GROUND = 1 << 6, PLATC = 1.59, DT = 1000 / 60;
  var COLN = 6;

  function rngOf(s0){ var seed = s0 >>> 0; return function(){ seed = (seed + 0x6D2B79F5) >>> 0; var t = seed; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

  // ---- arrangement: block = {id,t,k,x,y,w,h,hp,hp0,c}; k: 'n' normal, 'b' long bar, 's' stone (heavy), 'j' jar, 'c' can (breaks when the ball hits it or it lands hard). x,y inside tower (from bottom).
  // Patterns 1-4 suit narrow towers (full, columns, bridge, pyramid); 5-8 are one wide picture on a single stand (wall, cans, castle, rings).
  function mask(L, CW, RH){
    return function(x, y){
      if(L === 2){ var hgt = (x === 0 || x === CW - 1) ? RH : (x % 2 ? Math.max(2, Math.floor(RH * 0.55)) : RH); return y < hgt; }
      if(L === 3){ if(x === 0 || x === CW - 1){ return y < RH; } return y === RH - 1 || y < Math.max(1, Math.floor(RH / 3)); }
      if(L === 4){ var inset = Math.floor(y * CW / (2 * RH + 1)); return x >= inset && x < CW - inset; }
      return true;
    };
  }
  // wide patterns: every block is placed explicitly, so the picture is the same whatever the seed
  function picture(L, CW, RH, add){
    var x, y;
    if(L === 5){ for(y = 0; y < RH; y++){ for(x = 0; x < CW; x++){ var edge = x === 0 || y === 0 || x === CW - 1 || y === RH - 1; add(edge ? 'n' : 'c', x, y, 1, 1, edge ? 0 : 5); } } }
    if(L === 6){ for(y = 0; y < RH; y++){ for(x = 0; x < CW; x++){ add('c', x, y, 1, 1, [1, 3, 0, 2, 5, 4][x % 6]); } } }
    if(L === 8){ for(y = 0; y < RH; y++){ for(x = 0; x < CW; x++){ var ring = Math.min(x, y, CW - 1 - x, RH - 1 - y); add(ring % 2 ? 'c' : 'n', x, y, 1, 1, [1, 0, 2, 5, 4][ring % 5]); } } }
    if(L === 7){   // storeys of two-block pillars with a beam across each pair
      var segs = Math.max(1, Math.floor(CW / 3)), off = (CW - segs * 3) / 2, floors = Math.max(1, Math.floor(RH / 3));
      for(var f = 0; f < floors; f++){ for(var g = 0; g < segs; g++){ var x0 = off + g * 3, c = [4, 3, 2, 1, 5][(g + f) % 5];
        for(y = 0; y < 2; y++){ add('n', x0, f * 3 + y, 1, 1, c); add('n', x0 + 2, f * 3 + y, 1, 1, c); }
        add('c', x0 + 1, f * 3, 1, 1, c); add('c', x0 + 1, f * 3 + 1, 1, 1, c);
        add('b', x0, f * 3 + 2, 3, 1, 5); } }
      for(y = floors * 3; y < RH; y++){ add('c', CW / 2 - 1, y, 1, 1, 0); add('c', CW / 2, y, 1, 1, 0); }
    }
  }
  function makeLayout(P, rnd){
    var TW = P.towers, CW = P.cols, RH = P.rows, GAP = 1, nid = 0, blocks = [];
    for(var t = 0; t < TW; t++){
      var L = P.layout || 0; if(!L){ var r = rnd(); L = CW >= 5 && TW === 1 ? 5 + Math.floor(r * 4) : (r < 0.3 ? 1 : (r < 0.55 ? 2 : (r < 0.8 ? 3 : 4))); if(CW < 3 && L !== 1){ L = 1; } }
      if(L >= 5){
        var made = [];
        picture(L, CW, RH, function(k, x, y, w, h, c){ made.push({ id: ++nid, t: t, k: k, x: x, y: y, w: w, h: h, hp: 1, hp0: 1, c: c }); });
        var plain = made.filter(function(b){ return b.w === 1; });
        for(var q = 0; q < Math.ceil((P.stone || 0) / TW) * 2 && plain.length; q++){ var heavy = plain.splice(Math.floor(rnd() * plain.length), 1)[0]; heavy.k = 's'; heavy.hp = heavy.hp0 = 4; }
        made.forEach(function(b){ if(b.k === 'b'){ b.hp = b.hp0 = b.w; } blocks.push(b); });
        continue;
      }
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
      var s = snap ? snap.byId[b.id] : null, dens = b.k === 's' ? 0.006 : (b.k === 'j' || b.k === 'c' ? 0.0012 : 0.002);
      var body = M.Bodies.rectangle((ofx(layout, b.t) + b.x + b.w / 2) * U, -(b.y + b.h / 2) * U, b.w * U - 1.6, b.h * U - 1.6,
        { friction: 0.75, frictionStatic: 1.2, restitution: 0.04, density: dens, chamfer: { radius: 3 }, sleepThreshold: 40, collisionFilter: { category: 1 << b.t, mask: (1 << b.t) | GROUND } });
      body.csId = b.id;
      var it = { id: b.id, t: b.t, k: b.k, w: b.w, h: b.h, c: b.c, hp: b.hp, hp0: b.hp0, body: body, gone: false, fell: false, shat: false };
      if(s){ M.Body.setPosition(body, { x: s.x, y: s.y }); M.Body.setAngle(body, s.a); M.Body.setVelocity(body, { x: s.vx, y: s.vy }); M.Body.setAngularVelocity(body, s.av); it.hp = s.hp; it.gone = s.gone; it.fell = s.fell; it.shat = s.shat; }
      if(it.fell){ body.collisionFilter.mask = GROUND; }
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
        [a, b].forEach(function(x){ if(x.csId === undefined){ return; } var it = self.byId(x.csId); if(it && !it.gone && (it.k === 'j' || (it.k === 'c' && rv >= 6.5))){ self.shatter(it); } });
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
    var self = this, CW = this.L.CW, BASEM = 2.98, n = 0, wide = CW >= 5, R = wide ? 1.1 : 1.9, CORE = wide ? 0.45 : 0.62, POW = wide ? 4 : 7.2;
    this.wake(t);
    if(wide){   // the single piece under the ball flies off the back of the stand (stone first has to crack)
      var struck = null, near = 0.2;
      var loose = function(b){ var c = self.center(b); return !self.items.some(function(o){ if(o === b || o.t !== t || o.gone || o.fell){ return false; } var q = self.center(o); return q.y > c.y + 0.6 && Math.abs(q.x - c.x) < (b.w + o.w) / 2 - 0.2; }); };   // a beam with nothing on it can be shot off too
      this.items.forEach(function(it){ if(it.t !== t || it.gone || it.fell || (it.w * it.h !== 1 && !loose(it))){ return; } var c = self.center(it), d = Math.hypot(Math.max(Math.abs(px - c.x) - it.w / 2, 0), Math.max(Math.abs(py - c.y) - it.h / 2, 0)) + Math.hypot(px - c.x, py - c.y) * 0.01; if(d < near){ near = d; struck = it; } });
      if(struck && (struck.k === 'c' || struck.k === 'j')){   // a jar hit by the ball bursts: it takes its four neighbours with it, so the shot is never wasted
        var jc = self.center(struck); this.shatter(struck); n++;
        this.items.forEach(function(it){
          if(it.t !== t || it.gone || it.fell){ return; }
          var c = self.center(it), d = Math.hypot(Math.max(Math.abs(jc.x - c.x) - it.w / 2, 0), Math.max(Math.abs(jc.y - c.y) - it.h / 2, 0));
          if(d > 0.64){ return; }                                                       // edge neighbours only, not the diagonals
          if(it.k === 'c' || it.k === 'j'){ self.shatter(it); n++; }
          else if(it.w * it.h === 1 && !(it.k === 's' && it.hp > 3)){ it.gone = it.fell = true; M.Composite.remove(self.eng.world, it.body); self.ev.push({ type: 'knock', id: it.id }); n++; }
          else if(it.k !== 's'){ M.Sleeping.set(it.body, false); M.Body.setVelocity(it.body, { x: it.body.velocity.x + (c.x >= jc.x ? 2 : -2), y: it.body.velocity.y - 4.5 }); M.Body.setAngularVelocity(it.body, it.body.angularVelocity + (c.x >= jc.x ? 0.05 : -0.05)); }   // a beam is thrown up and tips
        });
      }
      else if(struck && !(struck.k === 's' && struck.hp > 3)){
        struck.gone = struck.fell = true; M.Composite.remove(this.eng.world, struck.body); n++;
        this.ev.push({ type: 'knock', id: struck.id });
      }
    }
    this.items.forEach(function(it){
      if(it.t !== t || it.gone){ return; }
      var c = self.center(it), dx = Math.max(Math.abs(px - c.x) - it.w / 2, 0), dy = Math.max(Math.abs(py - c.y) - it.h / 2, 0), d = Math.hypot(dx, dy);
      if(d > R){ return; }
      if((it.k === 'j' && d <= 0.7) || (it.k === 'c' && d <= 0.45)){ self.shatter(it); n++; return; }
      var f = d <= CORE ? 1 : Math.pow(Math.max(0, 1 - (d - CORE) / (R - CORE)), 1.3); if(f <= 0.02){ return; }
      var vx = c.x - px, vy = c.y - py, Ln = Math.hypot(vx, vy); if(Ln < 0.05){ vx = c.x >= CW / 2 ? 1 : -1; vy = 0.3; Ln = Math.hypot(vx, vy); }
      vx /= Ln; vy = vy / Ln * 0.55 + 0.4;
      var S = POW * f / Math.pow(it.body.mass / BASEM, it.k === 's' ? 0.62 : 0.4);
      M.Sleeping.set(it.body, false);
      M.Body.setVelocity(it.body, { x: it.body.velocity.x + vx * S, y: it.body.velocity.y - vy * S });
      M.Body.setAngularVelocity(it.body, it.body.angularVelocity - vx * 0.05 * f / Math.sqrt(it.w * it.h) + ((it.id % 3) - 1) * 0.006);
      if(d <= CORE && it.k === 's'){ it.hp -= 1; }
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
      // off the stand = below the board, or past its side edge and on the way down (pieces piled on the ground can sit higher than the board)
      if(!it.fell){ var lx = b.position.x / U - ofx(self.L, it.t); if(b.position.y > 0.35 * U || ((lx < -1 || lx > self.L.CW + 1) && b.velocity.y > -0.5)){ it.fell = true; b.collisionFilter.mask = GROUND; self.ev.push({ type: 'fall', id: it.id }); } }   // out of the game: nothing may catch it on the way down
      if(!b.isSleeping && (b.speed > 0.08 || Math.abs(b.angularSpeed) > 0.002 || (it.fell && b.bounds.max.y < (PLATC - 0.2) * U))){ moving = true; }   // a fallen piece counts until it is down
    });
    this.restN = moving ? 0 : this.restN + 1;
    // a tower that starts to lean is slower than the speed limit above: also look at how far pieces really got, or it would freeze half way down
    if(this.steps % 20 === 0){ this.items.forEach(function(it){ if(it.gone || it.fell){ return; } var b = it.body, w = it.was; if(w && (Math.hypot(b.position.x - w[0], b.position.y - w[1]) > 1 || Math.abs(b.angle - w[2]) > 0.025)){ self.restN = 0; } it.was = [b.position.x, b.position.y, b.angle]; }); }
  };
  World.prototype.atRest = function(){ return this.restN >= 36; };      // slow tilting block should also end
  World.prototype.runToRest = function(maxSteps){ var n = 0; while(!this.atRest() && n++ < (maxSteps || 900)){ this.step(); } this.ev.length = 0; };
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

  // the opening shot the ad plays by itself (free for the player): upper right corner, so the first thing seen is a collapse. Shared with the balance simulator.
  function introShot(L){ return { t: 0, lx: L.CW * 0.8, ly: L.RH * 0.72 }; }

  return { introShot: introShot, U: U, makeLayout: makeLayout, World: World, rngOf: rngOf, COLN: COLN, PLATC: PLATC, ofx: ofx };
})();

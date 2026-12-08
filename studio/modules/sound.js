/* Sound: effects synthesized with Web Audio (no sound file, size ~3 KB). Per browser rules, sound starts with the first user interaction.
   On/off sound button in the title box. If cfg.sound === false, all are silent. API: Sound.play('pop'|'tap'|'coin'|'match'|'flip'|'error'|'win'|'jump'|'land'|'whoosh'|'pour'|'snap'|'bomb'|'cta'|'lose'|'combo') */
var Sound = (function(){
  var cfg = JSON.parse(document.getElementById('ad-config').textContent), on = cfg.sound !== false, muted = false, ctx = null, master = null, played = 0, last = {};
  if(!on){ return { play: function(){}, muted: function(){ return true; }, count: function(){ return 0; }, music: function(){ return false; }, musicSpec: function(){ return null; }, enabled: false }; }
  function init(){
    if(ctx){ return; }
    try{ var AC = window.AudioContext || window.webkitAudioContext; if(!AC){ return; } ctx = new AC(); ctx.onstatechange = function(){ if(ctx && ctx.state === 'running'){ startMusic(); needCheck(); } }; master = ctx.createGain(); master.gain.value = 0.55;
      var comp = ctx.createDynamicsCompressor(); master.connect(comp); comp.connect(ctx.destination); }catch(e){ ctx = null; }
  }
  var BUF = {}, musicSrc = null;
  function b64buf(uri){ var b = atob(uri.split(',')[1]), u = new Uint8Array(b.length); for(var i = 0; i < b.length; i++){ u[i] = b.charCodeAt(i); } return u.buffer; }
  function loadPack(){      // package sounds (if any) are resolved once; unresolved events revert to synthesized sound
    if(!ctx || BUF.__loaded){ return; } BUF.__loaded = true;
    Object.keys(Assets.audio).forEach(function(ev){ BUF[ev] = []; Assets.audio[ev].forEach(function(uri){ try{ ctx.decodeAudioData(b64buf(uri), function(buf){ BUF[ev].push(buf); if(ev === 'music'){ startMusic(); } }, function(){}); }catch(e){} }); });
  }
  /* ---- generated background music: no ready-made track. cfg.music = 'auto' (generated from scene + seed) | 'off' | recipe object {tempo, mode, root, lead, bass, groove, melody_density, drums, progression}.
     Same recipe + seed = same music (seeded randomness). If package music ('music' sound event) exists, it plays. ---- */
  var MODES = { major: [0, 2, 4, 5, 7, 9, 11], minor: [0, 2, 3, 5, 7, 8, 10], dorian: [0, 2, 3, 5, 7, 9, 10], lydian: [0, 2, 4, 6, 7, 9, 11], phrygian: [0, 1, 3, 5, 7, 8, 10],
    harmonic_minor: [0, 2, 3, 5, 7, 8, 11], major_pent: [0, 2, 4, 7, 9], minor_pent: [0, 3, 5, 7, 10], blues: [0, 3, 5, 6, 7, 10] };
  var SCENE_MUSIC = { candy: [[108, 128], ['major', 'lydian', 'major_pent'], ['pluck', 'bell', 'triangle'], ['swing', 'straight']], ocean: [[82, 100], ['lydian', 'dorian', 'major_pent'], ['sine', 'bell'], ['sparse', 'straight']],
    forest: [[96, 116], ['major', 'major_pent', 'dorian'], ['pluck', 'triangle', 'sine'], ['straight', 'swing']], space: [[78, 98], ['dorian', 'minor_pent', 'lydian'], ['sine', 'bell', 'saw'], ['sparse', 'straight']],
    castle: [[88, 110], ['dorian', 'minor', 'harmonic_minor'], ['pluck', 'triangle', 'bell'], ['straight', 'sparse']], desert: [[100, 122], ['phrygian', 'harmonic_minor', 'minor_pent'], ['square', 'pluck'], ['syncopated', 'straight']],
    city: [[108, 132], ['major_pent', 'blues', 'dorian'], ['square', 'saw', 'pluck'], ['driving', 'syncopated']], none: [[100, 120], ['major_pent', 'major'], ['triangle', 'pluck'], ['straight']] };
  function autoSpec(){
    var rs = (cfg.seed >>> 0) ^ 0x51ED; function r(){ rs = (Math.imul(rs, 1664525) + 1013904223) >>> 0; return rs / 4294967296; } function pick(a){ return a[Math.floor(r() * a.length)]; }
    var sc = SCENE_MUSIC[cfg.scene] || SCENE_MUSIC.none, progs = [[0, 3, 4, 2], [0, 5, 3, 4], [0, 4, 5, 3], [5, 3, 0, 4], [0, 2, 3, 4], [0, 3, 0, 4]];
    return { tempo: Math.round(sc[0][0] + r() * (sc[0][1] - sc[0][0])), mode: pick(sc[1]), root: Math.floor(r() * 12), lead: pick(sc[2]), bass: pick(['triangle', 'sine']), groove: pick(sc[3]),
      melody_density: 0.45 + r() * 0.4, drums: 0.35 + r() * 0.5, progression: pick(progs) };
  }
  var MUSIC_PRESETS = {
    royal_harp: { tempo: 104, mode: 'lydian', root: 7, lead: 'pluck', bass: 'triangle', groove: 'straight', melody_density: 0.72, drums: 0.25, progression: [0, 3, 4, 0] },
    cozy_ukulele: { tempo: 114, mode: 'major_pent', root: 0, lead: 'pluck', bass: 'sine', groove: 'swing', melody_density: 0.68, drums: 0.35, progression: [0, 5, 3, 4] },
    dungeon_tension: { tempo: 118, mode: 'harmonic_minor', root: 2, lead: 'saw', bass: 'triangle', groove: 'driving', melody_density: 0.58, drums: 0.75, progression: [0, 5, 3, 4] },
    arcade_rush: { tempo: 128, mode: 'major_pent', root: 5, lead: 'bell', bass: 'triangle', groove: 'syncopated', melody_density: 0.78, drums: 0.65, progression: [0, 3, 4, 5] }
  };
  var synth = null;
  function startSynth(){
    if(synth || !ctx || muted || cfg.music === 'off'){ return; }
    var sp = (cfg.music && typeof cfg.music === 'object') ? cfg.music : (MUSIC_PRESETS[cfg.music] || autoSpec());
    var sc = MODES[sp.mode] || MODES.major_pent, bpm = Math.max(60, Math.min(160, +sp.tempo || 110)), step = 60 / bpm / 4, root = 48 + ((+sp.root || 0) % 12);
    var dens = Math.max(0, Math.min(1, sp.melody_density == null ? 0.6 : +sp.melody_density)), drm = Math.max(0, Math.min(1, sp.drums == null ? 0.5 : +sp.drums)), groove = sp.groove || 'straight';
    var prog = (sp.progression && sp.progression.length === 4 ? sp.progression : [0, 3, 4, 2]).map(function(d){ return (+d || 0) % sc.length; });
    var mg = ctx.createGain(); mg.gain.value = 0.0001; mg.connect(master); mg.gain.exponentialRampToValueAtTime(0.5, ctx.currentTime + 1.2);
    var rs = ((cfg.seed >>> 0) ^ 0xA5A5) + Math.round(bpm * 31 + (+sp.root || 0) * 7); function rr(){ rs = (Math.imul(rs, 1664525) + 1013904223) >>> 0; return rs / 4294967296; }
    var KICK = { straight: [0, 8], swing: [0, 8], syncopated: [0, 6, 10], sparse: [0], driving: [0, 4, 8, 12] }[groove] || [0, 8];
    var HAT = { straight: [2, 6, 10, 14], swing: [2, 6, 10, 14], syncopated: [3, 7, 11, 15], sparse: [], driving: [0, 2, 4, 6, 8, 10, 12, 14] }[groove] || [2, 6, 10, 14];
    var BASS = { straight: [0, 6, 8, 14], swing: [0, 6, 8, 14], syncopated: [0, 3, 6, 10], sparse: [0, 8], driving: [0, 2, 4, 6, 8, 10, 12, 14] }[groove] || [0, 6, 8, 14];
    var MEL = { straight: [0, 2, 4, 6, 8, 10, 12, 14], swing: [0, 2, 4, 6, 8, 10, 12, 14], syncopated: [3, 6, 10, 11, 14], sparse: [0, 4, 8, 12], driving: [0, 2, 4, 6, 8, 10, 12, 14] }[groove] || [0, 4, 8, 12];
    var mel = []; for(var b = 0; b < 4; b++){ var row = {}; MEL.forEach(function(k){ if(rr() < dens){ row[k] = Math.floor(rr() * sc.length); } }); mel.push(row); }
    function hz(m){ return 440 * Math.pow(2, (m - 69) / 12); }
    function voice(type, f, d, vol, at){
      var g = ctx.createGain(), o = ctx.createOscillator(), out = g;
      if(type === 'bell'){ var o2 = ctx.createOscillator(), g2 = ctx.createGain(); o2.frequency.value = f * 2.76; g2.gain.value = 0.35; o2.connect(g2); g2.connect(g); o2.start(at); o2.stop(at + d + 0.05); o.type = 'sine'; d *= 1.3; }
      else if(type === 'pluck'){ var fl = ctx.createBiquadFilter(); fl.type = 'lowpass'; fl.frequency.setValueAtTime(3200, at); fl.frequency.exponentialRampToValueAtTime(500, at + d); o.type = 'triangle'; o.connect(fl); fl.connect(g); o.frequency.value = f; g.gain.setValueAtTime(0.0001, at); g.gain.exponentialRampToValueAtTime(vol, at + 0.006); g.gain.exponentialRampToValueAtTime(0.0001, at + d); g.connect(mg); o.start(at); o.stop(at + d + 0.03); return; }
      else if(type === 'saw'){ var lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 1700; o.type = 'sawtooth'; o.connect(lp); lp.connect(g); o.frequency.value = f; g.gain.setValueAtTime(0.0001, at); g.gain.exponentialRampToValueAtTime(vol * 0.7, at + 0.01); g.gain.exponentialRampToValueAtTime(0.0001, at + d); g.connect(mg); o.start(at); o.stop(at + d + 0.03); return; }
      else { o.type = type; }
      o.frequency.value = f; o.connect(g); g.gain.setValueAtTime(0.0001, at); g.gain.exponentialRampToValueAtTime(vol * (type === 'square' ? 0.6 : 1), at + 0.012); g.gain.exponentialRampToValueAtTime(0.0001, at + d); g.connect(mg); o.start(at); o.stop(at + d + 0.03);
    }
    function hat(at, vol){ var n = Math.floor(ctx.sampleRate * 0.04), buf = ctx.createBuffer(1, n, ctx.sampleRate), ch = buf.getChannelData(0); for(var i = 0; i < n; i++){ ch[i] = (rr() * 2 - 1) * (1 - i / n); }
      var s2 = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain(); s2.buffer = buf; f.type = 'highpass'; f.frequency.value = 6500; g.gain.value = vol; s2.connect(f); f.connect(g); g.connect(mg); s2.start(at); }
    function kick(at, vol){ var kk = ctx.createOscillator(), kg = ctx.createGain(); kk.frequency.setValueAtTime(120, at); kk.frequency.exponentialRampToValueAtTime(45, at + 0.12); kg.gain.setValueAtTime(vol, at); kg.gain.exponentialRampToValueAtTime(0.0001, at + 0.16); kk.connect(kg); kg.connect(mg); kk.start(at); kk.stop(at + 0.18); }
    var pos = 0, nextT = ctx.currentTime + 0.15;
    function pitch(deg, oct){ var i = ((deg % sc.length) + sc.length) % sc.length; return root + sc[i] + 12 * (oct + Math.floor(deg / sc.length)); }
    function tick(){
      if(!ctx || muted){ return; }
      while(nextT < ctx.currentTime + 0.45){
        var bar = Math.floor(pos / 16) % 4, k = pos % 16, cd = prog[bar], at = nextT + ((groove === 'swing' && k % 4 === 2) ? step * 0.34 : 0);
        if(BASS.indexOf(k) >= 0){ voice(sp.bass || 'triangle', hz(pitch(cd, -1)), step * (groove === 'driving' ? 1.6 : 3.2), k === 0 ? 0.2 : 0.14, nextT); }
        if(drm > 0.12){ if(KICK.indexOf(k) >= 0){ kick(nextT, 0.08 + 0.26 * drm); } if(HAT.indexOf(k) >= 0){ hat(at, 0.03 + 0.08 * drm); } }
        if(k === 0){ [0, 2, 4].forEach(function(o){ voice(sp.lead === 'square' || sp.lead === 'saw' ? 'sine' : 'sine', hz(pitch(cd + o, 0)), step * 15, 0.04, nextT); }); }      // pad: chord
        var m = mel[bar][k]; if(m !== undefined){ voice(sp.lead || 'triangle', hz(pitch(m + cd, 1)), step * (groove === 'sparse' ? 3 : 1.9), (sp.lead === 'square' ? 0.05 : 0.08), at); }
        nextT += step; pos++;
      }
    }
    synth = { mg: mg, spec: sp, timer: setInterval(tick, 90) }; tick();
  }
  function stopSynth(){ if(synth){ clearInterval(synth.timer); try{ synth.mg.gain.cancelScheduledValues(0); synth.mg.gain.setValueAtTime(0.0001, ctx.currentTime); synth.mg.disconnect(); }catch(e){} synth = null; } }
  document.addEventListener('visibilitychange', function(){ if(!ctx){ return; } try{ if(document.hidden){ ctx.suspend(); } else if(!muted){ ctx.resume(); } }catch(e){} });
  function startMusic(){
    if(muted || !ctx){ return; }
    var wantPack = (cfg.music === 'pack' || cfg.music === 'auto' || !cfg.music);
    if(wantPack && BUF.music && BUF.music.length){ if(musicSrc){ return; } stopSynth(); var s = ctx.createBufferSource(), g = ctx.createGain(); s.buffer = BUF.music[0]; s.loop = true; g.gain.value = 0.22; s.connect(g); g.connect(master); s.start(); musicSrc = s; return; }
    if(!(wantPack && Assets.audio && Assets.audio.music && Assets.audio.music.length)){ if(cfg.music !== 'pack'){ startSynth(); } }   // wait until package music is resolved
  }
  function stopMusic(){ if(musicSrc){ try{ musicSrc.stop(); }catch(e){} musicSrc = null; } stopSynth(); }
  function needCheck(){ if(!btn){ return; } if(ctx && ctx.state !== 'running' && !muted && gestured){ btn.classList.add('need'); } else { btn.classList.remove('need'); } }   // iOS Safari: scrolling does not unlock sound; speaker button warns "Sound?", one touch unlocks
  var gestured = false;   // NO sound until first real user touch (browser and ad network rule; G12). Sound.play() does not unlock on its own.
  function unlock(){ if(!gestured){ return; } init(); if(ctx && ctx.state !== 'running'){ try{ var rp = ctx.resume(); if(rp && rp.then){ rp.then(function(){ startMusic(); }, function(){}); } }catch(e){} try{ var sb = ctx.createBufferSource(); sb.buffer = ctx.createBuffer(1, 1, 22050); sb.connect(ctx.destination); sb.start(0); }catch(e){} } loadPack(); startMusic(); if(ctx){ setTimeout(needCheck, 400); } }   // iOS Safari: silent buffer + resume, inside the touch (touchend/pointerup); states other than 'suspended' (interrupted) are also tried
  ['pointerdown', 'pointerup', 'touchstart', 'touchend', 'keydown', 'mousedown', 'mouseup', 'click'].forEach(function(ev){ window.addEventListener(ev, function(){ gestured = true; unlock(); }, { passive: true, capture: true }); });
  /* effect sets (cfg.sfx): waveform, pitch multiplier, volume level, duration multiplier. arcade = default */
  var SFX_SETS = { arcade: { wave: null, f: 1, v: 1, d: 1 }, soft: { wave: 'sine', f: 0.8, v: 0.75, d: 1.25 }, retro: { wave: 'square', f: 1.25, v: 0.7, d: 0.75 }, bubble: { wave: 'sine', f: 1.5, v: 0.9, d: 0.9, bend: 1.5 } };
  var SS = SFX_SETS[cfg.sfx] || SFX_SETS.arcade;
  var PM = 1;     // in-game pitch multiplier (rises with the combo): Sound.play(name, { step: semitones })
  function tone(f, d, type, vol, at, to){
    f *= SS.f * PM; d *= SS.d; vol = (vol || 0.3) * SS.v; if(to){ to *= SS.f * PM * (SS.bend || 1); }
    var t = ctx.currentTime + (at || 0), o = ctx.createOscillator(), g = ctx.createGain();
    o.type = (SS.wave && type !== 'sawtooth') ? SS.wave : (type || 'sine'); o.frequency.setValueAtTime(f, t); if(to){ o.frequency.exponentialRampToValueAtTime(to, t + d); }
    g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(vol || 0.3, t + 0.01); g.gain.exponentialRampToValueAtTime(0.0001, t + d);
    o.connect(g); g.connect(master); o.start(t); o.stop(t + d + 0.02);
  }
  function noise(d, vol, f0, f1, at){
    vol *= SS.v; var t = ctx.currentTime + (at || 0), n = Math.max(1, Math.floor(ctx.sampleRate * d)), buf = ctx.createBuffer(1, n, ctx.sampleRate), ch = buf.getChannelData(0);
    for(var i = 0; i < n; i++){ ch[i] = (Math.random() * 2 - 1) * (1 - i / n); }
    var s = ctx.createBufferSource(), fl = ctx.createBiquadFilter(), g = ctx.createGain(); s.buffer = buf; fl.type = 'bandpass'; fl.frequency.setValueAtTime(f0, t); if(f1){ fl.frequency.exponentialRampToValueAtTime(f1, t + d); }
    g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.0001, t + d); s.connect(fl); fl.connect(g); g.connect(master); s.start(t); s.stop(t + d + 0.02);
  }
  var FX = {
    tap: function(){ tone(520, 0.07, 'triangle', 0.22, 0, 700); },
    pop: function(){ tone(700, 0.09, 'sine', 0.3, 0, 260); noise(0.07, 0.2, 2200, 900); },
    coin: function(){ tone(988, 0.08, 'square', 0.12); tone(1319, 0.16, 'square', 0.12, 0.07); },
    match: function(){ [523, 659, 784, 1047].forEach(function(f, i){ tone(f, 0.16, 'triangle', 0.22, i * 0.06); }); },
    flip: function(){ noise(0.05, 0.16, 3000, 1200); tone(380, 0.05, 'triangle', 0.1); },
    error: function(){ tone(210, 0.2, 'sawtooth', 0.16, 0, 120); tone(160, 0.2, 'square', 0.1, 0.08, 90); },
    win: function(){ [523, 659, 784, 1047, 1319].forEach(function(f, i){ tone(f, 0.28, 'triangle', 0.24, i * 0.09); tone(f * 2, 0.2, 'sine', 0.08, i * 0.09); }); tone(1568, 0.5, 'triangle', 0.18, 0.5); },
    jump: function(){ tone(280, 0.18, 'square', 0.14, 0, 720); },
    land: function(){ tone(130, 0.08, 'sine', 0.22, 0, 70); noise(0.06, 0.1, 500, 250); },
    whoosh: function(){ noise(0.22, 0.14, 500, 2600); },
    pour: function(){ noise(0.28, 0.12, 900, 1800); tone(440, 0.22, 'sine', 0.06, 0, 660); },
    snap: function(){ tone(660, 0.06, 'triangle', 0.24, 0, 990); tone(990, 0.1, 'sine', 0.18, 0.05); },
    combo: function(){ tone(784, 0.1, 'triangle', 0.16); tone(1175, 0.16, 'sine', 0.14, 0.06); },
    cta: function(){ tone(1319, 0.22, 'sine', 0.2); tone(1760, 0.3, 'sine', 0.18, 0.12); tone(2093, 0.5, 'sine', 0.12, 0.26); },
    lose: function(){ [392, 370, 349, 294].forEach(function(f, i){ tone(f, i === 3 ? 0.7 : 0.26, 'triangle', 0.24, i * 0.26, f * 0.97); }); },
    bomb: function(){ noise(0.35, 0.34, 400, 90); tone(90, 0.3, 'sawtooth', 0.22, 0, 40); }
  };
  function play(name, opt){
    if(muted || !FX[name]){ return; }
    PM = (opt && opt.step) ? Math.pow(2, opt.step / 12) : 1;
    unlock(); if(!ctx || ctx.state !== 'running'){ return; }
    var now = performance.now(); if(last[name] && now - last[name] < 45){ return; } last[name] = now;   // limit excessive overlapping
    var pk = BUF[name];
    if(pk && pk.length){ try{ var src = ctx.createBufferSource(); src.buffer = pk[Math.floor(Math.random() * pk.length)]; src.playbackRate.value = PM; src.connect(master); src.start(); played++; return; }catch(e){} }
    try{ FX[name](); played++; }catch(e){}
  }
  var btn = document.createElement('button'); btn.id = 'mute'; btn.setAttribute('aria-label', 'sound');
  function icon(){ btn.innerHTML = '<svg viewBox="0 0 24 24" width="100%" height="100%"><path d="M3 9v6h4l5 4V5L7 9H3z" fill="#fff"/>' + (muted ? '<path d="M15 9l6 6M21 9l-6 6" stroke="#fff" stroke-width="2.4" stroke-linecap="round"/>' : '<path d="M15.5 8.5a5 5 0 010 7M18 6a8.5 8.5 0 010 12" stroke="#fff" stroke-width="2" fill="none" stroke-linecap="round"/>') + '</svg>'; }
  icon();
  ['pointerdown', 'click', 'touchstart'].forEach(function(ev){ btn.addEventListener(ev, function(e){ e.stopPropagation(); }); });   // do not trigger game inputs
  btn.addEventListener('click', function(){ if(!muted && ctx && ctx.state !== 'running'){ try{ ctx.resume().then(function(){ startMusic(); needCheck(); }, function(){}); }catch(e){} startMusic(); play('tap'); needCheck(); return; }   // if sound is muted, this touch unmutes it, not mutes it
    muted = !muted; icon(); if(muted){ stopMusic(); } else { startMusic(); play('tap'); } });
  document.getElementById('hud').appendChild(btn);
  return { play: play, muted: function(){ return muted; }, count: function(){ return played; }, music: function(){ return !!(synth || musicSrc); }, musicSpec: function(){ return synth ? synth.spec : null; }, enabled: true };
})();

"""Fixed MRAID/CTA block: independent of the model, the same code is added to every playable.

MRAID start-up (waiting for ready and for viewability), a fallback object when there is no mraid, the virtual clock that pauses the whole game while the ad is hidden,
and `mraid.open` on the CTA click all live in one place. The game module is wrapped in AD.onReady and starts only when MRAID is ready and the ad is viewable."""
import re

STORE_URL = "https://example.com/store"      # placeholder: replaced with `config.store_url` in real ad (profile audit reports placeholder)

import re as _re

_STORE_RE = _re.compile(r"^(https://[^\s'\"<>\\]{4,280}|(market|itms-apps|itms-appss)://[^\s'\"<>\\]{3,280})$")


def check_store_url(v: str) -> str:
    """Empty (use placeholder) or a safe store address: https, market:// or itms-apps://. No quotes, spaces, <, >, \\ (embedded in JS string). Throws error."""
    v = (v or "").strip()
    if v and not _STORE_RE.match(v):
        raise ValueError("store_url must be empty or an https://, market:// or itms-apps:// address (no spaces, quotes, < > or backslashes, at most ~280 characters)")
    return v

SDK_BLOCK = """<script id="ad-sdk">
(function(){
  /* ---- Virtual clock: when the ad is not viewable (MRAID viewableChange=false) the game STOPS, and resumes where it left off once viewable (Unity spec).
     Timers, requestAnimationFrame, performance.now, Date.now and Web Audio are wrapped; they freeze while paused, with no time jump. Transparent while not paused.
     NOTE: this block is produced with Python string formatting: do not use the percent sign inside the JS (double it if you must). */
  var rn = performance.now.bind(performance), rd = Date.now, rST = window.setTimeout.bind(window), rCT = window.clearTimeout.bind(window), rRAF = window.requestAnimationFrame.bind(window), rCAF = window.cancelAnimationFrame.bind(window);
  var paused = false, p0 = 0, e0 = 0, shift = 0, tid = 1e9, rid = 1e9, T = {}, R = {}, acs = [];
  performance.now = function(){ return (paused ? p0 : rn()) - shift; };
  Date.now = function(){ return (paused ? e0 : rd()) - shift; };
  function arm(t){ t.start = performance.now(); t.real = rST(function(){ if(t.iv){ t.left = t.delay; arm(t); } else { delete T[t.id]; } t.fn.apply(window, t.args); }, t.left); }
  function timer(iv){ return function(fn, d){
    if(typeof fn !== 'function'){ return (iv ? rSI : rST).apply(window, arguments); }
    var t = { id: ++tid, fn: fn, delay: Math.max(iv ? 1 : 0, +d || 0), args: Array.prototype.slice.call(arguments, 2), iv: iv, real: 0 }; t.left = t.delay; T[t.id] = t; if(!paused){ arm(t); } return t.id; }; }
  var rSI = window.setInterval.bind(window); window.setTimeout = timer(false); window.setInterval = timer(true);
  window.clearTimeout = window.clearInterval = function(id){ var t = T[id]; if(t){ if(t.real){ rCT(t.real); } delete T[id]; } else { rCT(id); } };
  function reg(id){ var e = R[id]; e.real = rRAF(function(ts){ delete R[id]; e.cb(ts - shift); }); }
  window.requestAnimationFrame = function(cb){ var id = ++rid; R[id] = { cb: cb, real: 0 }; if(!paused){ reg(id); } return id; };
  window.cancelAnimationFrame = function(id){ var e = R[id]; if(e){ if(e.real){ rCAF(e.real); } delete R[id]; } };
  var AC = window.AudioContext || window.webkitAudioContext;
  if(AC){ var PAC = function(o){ var c = o === undefined ? new AC() : new AC(o); acs.push(c); if(paused){ try{ c.suspend(); }catch(e){} } return c; }; PAC.prototype = AC.prototype; window.AudioContext = PAC; window.webkitAudioContext = PAC; }
  function mark(on){ var el = document.body || document.documentElement; el.classList[on ? 'add' : 'remove']('ad-paused'); }
  function pause(){
    if(paused){ return; } p0 = rn(); e0 = rd(); paused = true;
    for(var k in T){ var t = T[k]; if(t.real){ rCT(t.real); t.real = 0; t.left = Math.max(0, t.left - (p0 - shift - t.start)); } }
    for(var j in R){ if(R[j].real){ rCAF(R[j].real); R[j].real = 0; } }
    acs.forEach(function(c){ try{ c.suspend(); }catch(e){} }); mark(true);
  }
  function resume(){
    if(!paused){ return; } shift += rn() - p0; paused = false;
    for(var k in T){ if(!T[k].real){ arm(T[k]); } } for(var j in R){ if(!R[j].real){ reg(j); } }
    acs.forEach(function(c){ try{ if(c.state === 'suspended'){ c.resume(); } }catch(e){} }); mark(false);
  }
  window.__adPause = pause; window.__adResume = resume;

  /* ---- MRAID: start when ready + viewable; stop when no longer viewable */
  var m = window.mraid || {getState:function(){return 'default';},addEventListener:function(){},removeEventListener:function(){},open:function(){}};
  function viewable(){ try{ return typeof m.isViewable !== 'function' || !!m.isViewable(); }catch(e){ return true; } }
  var ready = false, queue = [];
  window.AD = {
    onReady: function(f){ if(ready){ f(); } else { queue.push(f); } },
    openStore: function(){ if(ready){ m.open('%s'); } }
  };
  function init(){
    if(ready){ return; }
    ready = true;
    queue.splice(0).forEach(function(f){ try{ f(); }catch(e){ console.error(e); } });
  }
  function whenViewable(){ if(viewable()){ init(); } else { m.addEventListener('viewableChange', function once(v){ if(v){ try{ m.removeEventListener('viewableChange', once); }catch(e){} init(); } }); } }
  if(!viewable()){ pause(); }
  m.addEventListener('viewableChange', function(v){ if(v){ resume(); } else { pause(); } });
  if(m.getState() === 'loading'){ m.addEventListener('ready', whenViewable); } else { whenViewable(); }
  function bind(){
    var c = document.getElementById('cta');
    if(c){ c.addEventListener('click', function(e){ e.stopPropagation(); window.AD.openStore(); }); }
  }
  if(document.readyState === 'loading'){ document.addEventListener('DOMContentLoaded', bind); } else { bind(); }
})();
</script>
""" % STORE_URL


def inject(html):
    """Adds the SDK block immediately after the <head> opening (otherwise at the beginning of the document)."""
    m = re.search(r"<head[^>]*>", html, re.I)
    if m:
        return html[:m.end()] + "\n" + SDK_BLOCK + html[m.end():]
    return SDK_BLOCK + html

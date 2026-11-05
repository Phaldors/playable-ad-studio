"""Sabit MRAID/CTA bloğu: modelden bağımsız, her playable'a aynı kod eklenir.

MRAID başlatma (ready beklemesi), mraid yoksa yedek nesne ve #cta tıklamasında mraid.open tek yerde durur.
Model yalnızca oyunu yazar; isterse AD.onReady(fn) ile MRAID hazır olunca başlatabilir.
"""
import re

STORE_URL = "https://example.com/store"

SDK_BLOCK = """<script id="ad-sdk">
(function(){
  var m = window.mraid || {getState:function(){return 'default';},addEventListener:function(){},removeEventListener:function(){},open:function(){}};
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
  if(m.getState() === 'loading'){ m.addEventListener('ready', init); } else { init(); }
  function bind(){
    var c = document.getElementById('cta');
    if(c){ c.addEventListener('click', function(e){ e.stopPropagation(); window.AD.openStore(); }); }
  }
  if(document.readyState === 'loading'){ document.addEventListener('DOMContentLoaded', bind); } else { bind(); }
})();
</script>
""" % STORE_URL


def inject(html):
    """SDK bloğunu <head> açılışından hemen sonra ekler (yoksa belgenin başına)."""
    m = re.search(r"<head[^>]*>", html, re.I)
    if m:
        return html[:m.end()] + "\n" + SDK_BLOCK + html[m.end():]
    return SDK_BLOCK + html

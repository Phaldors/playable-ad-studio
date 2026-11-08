"""Sabit MRAID/CTA bloğu: modelden bağımsız, her playable'a aynı kod eklenir.

MRAID başlatma (ready beklemesi), mraid yoksa yedek nesne ve #cta tıklamasında mraid.open tek yerde durur.
Model yalnızca oyunu yazar; isterse AD.onReady(fn) ile MRAID hazır olunca başlatabilir.
"""
import re

STORE_URL = "https://example.com/store"      # yer tutucu: gerçek reklamda config.store_url ile değiştirilir (profil denetimi yer tutucuyu raporlar)

import re as _re

_STORE_RE = _re.compile(r"^(https://[^\s'\"<>\\]{4,280}|(market|itms-apps|itms-appss)://[^\s'\"<>\\]{3,280})$")


def check_store_url(v: str) -> str:
    """Boş (yer tutucu kullan) ya da güvenli bir mağaza adresi: https, market:// ya da itms-apps://. Tırnak, boşluk, <, >, \\ yok (JS metnine gömülür). Hata fırlatır."""
    v = (v or "").strip()
    if v and not _STORE_RE.match(v):
        raise ValueError("store_url must be empty or an https://, market:// or itms-apps:// address (no spaces, quotes, < > or backslashes, at most ~280 characters)")
    return v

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

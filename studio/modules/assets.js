/* Sanatçı varlık paketi (varsa): playable'a gömülü #ad-assets verisi. Paket yoksa tüm çağrılar boş/yedek döner; modüller emoji ve sentez ses kullanır.
   Roller: character (idle/happy/sad/wow etiketi), item, hazard, obstacle, tile, background, logo. Ses olayları: Sound.play adlarıyla aynı. */
var Assets = (function(){
  var el = document.getElementById('ad-assets'), D = { images: {}, audio: {}, meta: null };
  try{ if(el){ D = JSON.parse(el.textContent); } }catch(e){}
  function list(role){ return (D.images && D.images[role]) || []; }
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function img(a, px){
    if(a.frames > 1){ return '<span class="spr" aria-hidden="true" style="--n:' + a.frames + ';--fps:' + (a.fps || 12) + ';width:' + (px || '100%') + ';height:' + (px || '100%') + ';background-image:url(' + a.src + ');background-size:' + (a.frames * 100) + '% 100%"></span>'; }   // sprite şeridi: kare animasyonu CSS ile, ilk dokunuştan sonra
    return '<img alt="" draggable="false" src="' + a.src + '" style="width:' + (px || '100%') + ';height:' + (px || '100%') + ';object-fit:contain;pointer-events:none;display:block">'; }
  var api = {
    meta: D.meta, audio: D.audio || {},
    has: function(r){ return list(r).length > 0; }, count: function(r){ return list(r).length; }, list: list,
    pick: function(r, i){ var l = list(r); return l.length ? l[((i % l.length) + l.length) % l.length] : null; },
    byTag: function(r, tag){ return list(r).filter(function(a){ return a.tags.indexOf(tag) >= 0; }); },
    img: img,
    /* el'e paket görselini (varsa) ya da yedek metni (emoji) yazar; paket görseli kullanıldıysa true */
    set: function(node, role, i, fallback){ var a = api.pick(role, i); if(a){ node.innerHTML = img(a); return true; } if(fallback != null && fallback !== ''){ node.innerHTML = Icons.html(fallback, i); } else { node.textContent = ''; } return false; },
    html: function(role, i, fallback){ var a = api.pick(role, i); return a ? img(a) : esc(fallback); }
  };
  // bitiş ekranında firma logosu (CTA'nın altında)
  if(api.has('logo')){
    new MutationObserver(function(){
      if(document.body.classList.contains('ended') && !document.getElementById('brandlogo')){
        var d = document.createElement('div'); d.id = 'brandlogo'; d.innerHTML = img(api.pick('logo', 0)); document.body.appendChild(d);
      }
    }).observe(document.body, { attributes: true, attributeFilter: ['class'] });
  }
  return api;
})();

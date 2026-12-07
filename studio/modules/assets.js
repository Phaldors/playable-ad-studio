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
    /* 3D: modeli rolünün yuvasına sığdırır (pack verisindeki slots3d = studio/assets.py SLOTS_3D): tek ölçek, en fazla genişlik, yükseklik ve derinlik.
       Yalnızca yükseklikle ölçeklenen geniş model komşusuna taşar. Model ayağı y=0'a, yatayda merkeze oturur. Yuvası olmayan rol ölçeklenmez. */
    fit3d: function(THREE, root, role){
      var slot = (D.slots3d || {})[role];
      var box = new THREE.Box3().setFromObject(root), sz = new THREE.Vector3(), ctr = new THREE.Vector3();
      box.getSize(sz); box.getCenter(ctr);
      var sc = 1;
      if(slot){ sc = Math.min(slot[1] / Math.max(0.001, sz.y), slot[0] / Math.max(0.001, sz.x), slot[2] / Math.max(0.001, sz.z)); }
      root.scale.setScalar(sc);
      root.position.set(-ctr.x * sc, -box.min.y * sc, -ctr.z * sc);
      return { scale: sc, size: [sz.x * sc, sz.y * sc, sz.z * sc] };
    },
    /* 3D: yönlü ışığın gölge kamerasını sahnedeki gölge düşüren/alan nesnelere sıkıca oturtur. Sabit, geniş bir kutu gölge haritası pikselini boşa harcar
       (gölge kenarı tırtıklı) ve sahne kutudan taşarsa gölge kesilir. Dönen değer: {texel: dünya birimi/piksel, size, box} ya da nesne yoksa null. */
    fitShadow: function(THREE, light, scene, opt){
      opt = opt || {};
      var box = new THREE.Box3(), any = false;
      scene.traverse(function(o){ if(o.isMesh && o.visible && (o.castShadow || o.receiveShadow)){ box.expandByObject(o); any = true; } });
      if(!any || box.isEmpty()){ return null; }
      var sh = light.shadow, cam = sh.camera;
      scene.updateMatrixWorld(true); light.updateMatrixWorld(true); light.target.updateMatrixWorld(true);
      sh.updateMatrices(light);
      var inv = cam.matrixWorldInverse, v = new THREE.Vector3(), mn = new THREE.Vector3(1e9, 1e9, 1e9), mx = new THREE.Vector3(-1e9, -1e9, -1e9);
      for(var i = 0; i < 8; i++){
        v.set(i & 1 ? box.max.x : box.min.x, i & 2 ? box.max.y : box.min.y, i & 4 ? box.max.z : box.min.z).applyMatrix4(inv);
        mn.min(v); mx.max(v);
      }
      var m = opt.margin == null ? 0.5 : opt.margin;
      cam.left = mn.x - m; cam.right = mx.x + m; cam.bottom = mn.y - m; cam.top = mx.y + m;
      cam.near = Math.max(0.1, -mx.z - m); cam.far = -mn.z + m;
      cam.updateProjectionMatrix();
      var span = Math.max(cam.right - cam.left, cam.top - cam.bottom), want = opt.texel || 0.012, size = 512;
      while(size < (opt.maxSize || 2048) && span / size > want){ size *= 2; }
      if(sh.mapSize.x !== size){ sh.mapSize.set(size, size); if(sh.map){ sh.map.dispose(); sh.map = null; } }
      var texel = span / size;
      sh.normalBias = texel * 0.5;        // acne guard that scales with the texel instead of a hand-tuned depth bias
      return { texel: texel, size: size, box: [box.min.toArray(), box.max.toArray()] };
    },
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

/* Paket üst panel (item:header) ve CTA düğmesi (item:cta) plakası verdiyse #hud ve #cta o görselin 9 dilimli çerçevesiyle çizilir (görsel gerilmez). */
(function(){
  function plate(id, tag, cls){
    var a = Assets.byTag('item', tag)[0], host = document.getElementById(id); if(!a || !host){ return; }
    document.body.classList.add(cls); document.body.style.setProperty('--' + tag + 'img', 'url(' + a.src + ')'); if(a.avg){ document.body.style.setProperty('--' + tag + 'avg', a.avg); }
    var p = document.createElement('i'); p.className = 'pk-plate'; p.setAttribute('data-for', id); host.insertBefore(p, host.firstChild);
  }
  function skin(tag){   // küçük öğeler (skor çipi, hamle/hedef hapları, yuvarlak düğmeler): yalnız görsel değişkeni ve gövde sınıfı; çizimi CSS yapar
    var a = Assets.byTag('item', tag)[0]; if(!a){ return; }
    document.body.classList.add('has-' + tag); document.body.style.setProperty('--' + tag + 'img', 'url(' + a.src + ')');
  }
  function go(){ if(Assets.meta && Assets.meta.style === 'flat2d'){ document.body.classList.add('pk-flat'); } plate('hud', 'header', 'has-hdr'); if(!document.body.classList.contains('pk-flat')){ plate('cta', 'cta', 'has-ctap'); } /* düz (hyper-casual) paketlerde CTA görselsiz, CSS ile çizilir: bitişte büyüyünce çarpılmaz */ skin('chip'); skin('btn'); }
  if(document.readyState === 'loading'){ document.addEventListener('DOMContentLoaded', go); } else { go(); }
})();

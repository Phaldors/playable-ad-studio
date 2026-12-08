/* Drawn icons: config's emoji -> embedded vector drawing (#ad-icons, studio/icons.py). For unknown emojis, a jewel drawn in theme color; emoji GLYPH is not shown on screen. */
var Icons = (function(){
  var D = {}; try{ var el = document.getElementById('ad-icons'); if(el){ D = JSON.parse(el.textContent); } }catch(e){}
  function key(s){ return String(s == null ? '' : s).replace(/️/g, ''); }
  function html(e, i){
    var svg = D[key(e)];
    if(svg){ return svg.replace('<svg ', '<svg class="ic" aria-hidden="true" '); }
    return Art.gem(i || 0, Art.hsl((i || 0) * 67 + 20, 0.78, 0.58), '100%').replace('<svg ', '<svg class="ic" aria-hidden="true" ');
  }
  return { has: function(e){ return !!D[key(e)]; }, html: html, set: function(node, e, i){ node.innerHTML = html(e, i); } };
})();

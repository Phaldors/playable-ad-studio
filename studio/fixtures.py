"""Kapı denetleyicisini doğrulamak için el yazması playable ve kasıtlı bozuk sürümleri.

Her bozuk sürümün hangi kapıda kalması gerektiği VARIANTS'ta yazılı; tests/test_gate_fixtures.py bunu kontrol eder.
"""

GOOD = """<!DOCTYPE html>
<html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, user-scalable=no">
<style>
html,body{margin:0;height:100%;background:#1b2a49;font-family:sans-serif;overflow:hidden}
#game{position:absolute;left:0;right:0;top:0;bottom:22%;display:flex;flex-wrap:wrap;align-content:center;justify-content:center;gap:8px;padding:8px}
.tile{width:18vmin;height:18vmin;border-radius:14px;background:#ffb703;transition:transform .15s,background .15s}
.tile.on{background:#fb5607;transform:scale(.8)}
#score{position:absolute;top:8px;left:0;right:0;text-align:center;color:#fff;font-size:5vmin}
#cta{position:fixed;left:50%;bottom:3%;transform:translateX(-50%);width:70%;height:14%;max-height:20vmin;border:0;border-radius:18px;
 background:#2ecc71;color:#08210f;font-size:6vmin;font-weight:700}
</style></head><body>
<div id="score">Score: 0</div>
<div id="game"></div>
<button id="cta">PLAY FREE</button>
<script>
var score=0, game=document.getElementById('game');
for(var i=0;i<9;i++){var t=document.createElement('div');t.className='tile';t.onclick=function(){this.classList.toggle('on');score++;document.getElementById('score').textContent='Score: '+score;};game.appendChild(t);}
var m = window.mraid || {getState:function(){return 'default'},addEventListener:function(){},open:function(){}};
var ready=false;
function init(){ready=true;}
if(m.getState()==='loading'){m.addEventListener('ready',init);}else{init();}
document.getElementById('cta').addEventListener('click',function(e){e.stopPropagation(); if(ready){m.open('https://example.com/store');}});
</script></body></html>
"""

VARIANTS = {
    "good": (GOOD, []),
    "bad_external": (GOOD.replace("</head>", '<script src="https://cdn.example.org/lib.js"></script></head>'), ["G2s", "G2d"]),
    "bad_small_cta": (GOOD.replace("width:70%;height:14%;max-height:20vmin", "width:60px;height:24px"), ["G7"]),
    "bad_covered": (GOOD.replace("</body>", '<div style="position:fixed;left:0;right:0;bottom:0;height:30%;background:rgba(0,0,0,.5)"></div></body>'), ["G8"]),
    "bad_first_tap_store": (GOOD.replace("var ready=false;", "var ready=false; document.addEventListener('click',function(){m.open('https://example.com/store');});"), ["G10"]),
    "bad_static": (GOOD.replace("t.onclick=function(){this.classList.toggle('on');score++;document.getElementById('score').textContent='Score: '+score;};", ""), ["Gp"]),
    "bad_lowcontrast": (GOOD.replace("background:#2ecc71;color:#08210f", "background:#1f2f50;color:#2a3d63"), ["G6"]),
    "bad_offscreen_landscape": (GOOD.replace("</style>", "@media (orientation:landscape){#cta{bottom:-60px!important}}</style>"), ["G5[l]", "G8[l]"]),
    "bad_no_ready_wait": (GOOD.replace("if(m.getState()==='loading'){m.addEventListener('ready',init);}else{init();}", "init();").replace("getState", "gs"), ["G3s_ready"]),
    "bad_console_error": (GOOD.replace("var ready=false;", "var ready=false; undefinedFunction();"), ["G4"]),
    "bad_autoplay_audio": (GOOD.replace("var ready=false;", "var ready=false; try{var ac=new (window.AudioContext||window.webkitAudioContext)();var o=ac.createOscillator();o.connect(ac.destination);o.start();}catch(e){}"), ["G12"]),
}

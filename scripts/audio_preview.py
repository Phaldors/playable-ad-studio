"""Builds one self-contained HTML page that plays every sound of an asset pack (for listening by ear).
Usage: python scripts/audio_preview.py PACK_ID OUT.html"""
import base64
import html
import json
import sys
from pathlib import Path

from studio import assets

ORDER = ["tap", "snap", "pop", "match", "combo", "coin", "whoosh", "bomb", "cta", "error", "win", "lose", "music"]


def main(pack_id: str, out: Path) -> None:
    pack = assets.get_pack(pack_id)
    rows, by = [], {}
    for a in pack["assets"]:
        if a["kind"] == "audio":
            by.setdefault(a["role"], []).append(a)
    for ev in sorted(by, key=lambda e: ORDER.index(e) if e in ORDER else 99):
        cells = []
        for i, a in enumerate(by[ev], 1):
            p, mime = assets.asset_path(pack_id, a["id"])
            uri = f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()
            cells.append(f'<button data-src="{uri}" data-loop="{int(ev == "music")}">▶ {i} <small>{a["bytes"] / 1000:.1f} KB</small></button>')
        rows.append(f"<tr><th>{html.escape(ev)}</th><td>{''.join(cells)}</td></tr>")
    combo = json.dumps(["data:audio/mpeg;base64," + base64.b64encode(assets.asset_path(pack_id, a["id"])[0].read_bytes()).decode() for a in by.get("combo", [])[:1]])
    page = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Sound preview</title>
<style>body{font:16px system-ui;background:#1d1538;color:#f3ead0;max-width:720px;margin:24px auto;padding:0 16px}h1{font-size:22px}table{width:100%%;border-collapse:collapse}th{text-align:left;width:90px;padding:8px;color:#ffd978}td{padding:6px}
button{background:#4b3b8c;color:#fff;border:2px solid #d9a93b;border-radius:10px;padding:10px 14px;margin:3px;font-size:16px;cursor:pointer}button.on{background:#d9a93b;color:#1d1538}small{opacity:.7;font-size:12px}.big{background:#2a7d4f}p{opacity:.8}</style>
<h1>%s: sounds</h1><p>Click to play. Music loops until you click it again.</p>
<p><button class=big id=steps>▶ Combo steps (pitch rises 1→6)</button></p><table>%s</table>
<script>
var cur=null,curBtn=null;
function stop(){if(cur){cur.pause();cur=null}if(curBtn){curBtn.classList.remove('on');curBtn=null}}
document.querySelectorAll('td button').forEach(function(b){b.onclick=function(){var was=curBtn===b;var loop=b.dataset.loop==='1';
  if(loop||was){stop();if(was)return}
  var a=new Audio(b.dataset.src);a.loop=loop;a.play();if(loop){cur=a;curBtn=b;b.classList.add('on')}}});
var COMBO=%s;
document.getElementById('steps').onclick=function(){if(!COMBO.length)return;var ctx=new (window.AudioContext||window.webkitAudioContext)();
  fetch(COMBO[0]).then(r=>r.arrayBuffer()).then(b=>ctx.decodeAudioData(b)).then(function(buf){for(var i=0;i<6;i++){(function(i){setTimeout(function(){var s=ctx.createBufferSource();s.buffer=buf;s.playbackRate.value=Math.pow(2,i/12);s.connect(ctx.destination);s.start()},i*420)})(i)}})};
</script>""" % (html.escape(pack["name"]), "".join(rows), combo)
    out.write_text(page)
    print(f"wrote {out} ({out.stat().st_size / 1000:.0f} KB)")


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))

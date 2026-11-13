"""Final demo video (2560x1440, ~90 s): storyboard scenes recorded with the high-quality recorder, then assembled with a music bed.

Usage: python scripts/demo_final.py [scene ...] | assemble     scenes: s1 s2 s3 s4 s5 s6 s7
Native 2K scenes are recorded here (games from demo/itch/*.html, the studio UI from localhost:8767 and a throw-away studio instance for the asset upload).
The only reused footage is the sped-up generation wait (recorded earlier at 720p), and it is labelled as such on screen.
"""
from __future__ import annotations

import functools
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from hq_record import frames_to_mp4, record_hq  # noqa: E402

FINAL = ROOT / "demo" / "final"
SEG = FINAL / "seg"
WORK = Path(tempfile.gettempdir()) / "pa_demo_final"          # raw frames live outside the Drive-synced folder
STUDIO = "http://localhost:8767"

FIND2 = """() => { const g=__ad.kinds(), N=g.length; let best=null;
  function cells(g){ const s=new Set(); for(let r=0;r<N;r++){ let c=0; while(c<N){ let e=c; while(e+1<N&&g[r][e+1]===g[r][c]) e++; if(e-c+1>=3) for(let k=c;k<=e;k++) s.add(r+','+k); c=e+1; } }
    for(let c=0;c<N;c++){ let r=0; while(r<N){ let e=r; while(e+1<N&&g[e+1][c]===g[r][c]) e++; if(e-r+1>=3) for(let k=r;k<=e;k++) s.add(k+','+c); r=e+1; } } return s; }
  for(let r=0;r<N;r++) for(let c=0;c<N;c++) for(const [dr,dc] of [[0,1],[1,0]]){ const r2=r+dr,c2=c+dc; if(r2>=N||c2>=N) continue;
    const h=g.map(x=>x.slice()); [h[r][c],h[r2][c2]]=[h[r2][c2],h[r][c]]; const cs=cells(h); if(cs.size<3) continue;
    const ice=[...cs].filter(k=>{const [a,b]=k.split(',').map(Number); return __ad.iceAt(a,b);}).length; const sc=ice*10+cs.size;
    if(!best||sc>best[0]) best=[sc,r,c,r2,c2,ice,cs.size]; }
  return best; }"""


def serve() -> int:
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):  # noqa: D401
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(ROOT / "demo")))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv.server_address[1]


def host(port, **p) -> str:
    return f"http://127.0.0.1:{port}/final/host.html?" + urlencode(p)


def games(pg):
    fr = [f for f in pg.frames if f != pg.main_frame]
    for f in fr:
        f.wait_for_function("window.__ad", timeout=15000)
    return fr


FINGER_JS = """() => { let d = document.getElementById('finger'); if(!d){ d = document.createElement('div'); d.id = 'finger';
  d.style.cssText = 'position:fixed;width:46px;height:46px;margin:-23px 0 0 -23px;border-radius:50%;background:rgba(255,255,255,.5);border:3px solid #fff;box-shadow:0 3px 10px rgba(10,30,100,.4);pointer-events:none;z-index:99;opacity:0;transition:opacity .12s,transform .12s;transform:scale(1.25)';
  document.body.appendChild(d); } }"""


def swap_best(pg, fr):
    """Plays the best move the way a player does: a real mouse drag (press, swipe to the neighbour, release) with a touch dot so the swipe is visible on video."""
    best = fr.evaluate(FIND2)
    if not best:
        return None
    pg.evaluate(FINGER_JS)
    box = fr.frame_element().bounding_box(); sc = box["width"] / 390
    a = fr.evaluate(f"__ad.rect({best[1]},{best[2]})"); c = fr.evaluate(f"__ad.rect({best[3]},{best[4]})")
    x0, y0 = box["x"] + a["x"] * sc, box["y"] + a["y"] * sc
    x1, y1 = box["x"] + c["x"] * sc, box["y"] + c["y"] * sc
    dot = lambda x, y, o: pg.evaluate("([x,y,o]) => { const d = document.getElementById('finger'); d.style.left = x + 'px'; d.style.top = y + 'px'; d.style.opacity = o; d.style.transform = o ? 'scale(1)' : 'scale(1.25)'; }", [x, y, o])
    pg.mouse.move(x0, y0); dot(x0, y0, 1); pg.wait_for_timeout(140); pg.mouse.down()
    for i in range(1, 7):
        t = i / 6; x, y = x0 + (x1 - x0) * t * 0.95, y0 + (y1 - y0) * t * 0.95
        pg.mouse.move(x, y); dot(x, y, 1); pg.wait_for_timeout(28)
    pg.mouse.up(); dot(x1, y1, 0)
    return best


def pours(pg, fr, n, select_ms=420, settle_ms=1250):
    path = fr.evaluate("__ad.solve()") or []
    for i, j in path[:n]:
        fr.evaluate(f"document.querySelectorAll('.btube')[{i}].click()"); pg.wait_for_timeout(select_ms)
        fr.evaluate(f"document.querySelectorAll('.btube')[{j}].click()"); pg.wait_for_timeout(settle_ms)


def encode(b, name, fn, skip=1.5, speed=1.0, vp=(1280, 720)):
    d = WORK / name
    record_hq(b, WORK / (name + '_warm'), fn, viewport=vp)          # throw-away pass: warms the browser (first-load hitches) so the recorded pass is smooth
    shutil.rmtree(WORK / (name + '_warm'), ignore_errors=True)
    frames, secs = record_hq(b, d, fn, viewport=vp)
    out = SEG / f"{name}.mp4"
    frames_to_mp4(frames, out, skip=skip, speed=speed, size=(vp[0] * 2, vp[1] * 2))
    shutil.rmtree(d, ignore_errors=True)
    print(f"  {name}: {len(frames)} frames, {secs:.1f}s recorded", flush=True)
    return out


CAP1 = "Playable Ad Studio — AI-Assisted Creative Production"


def s1(b, port):
    def a(pg):
        pg.goto(host(port, mode="single", srcs="../itch/match3_polished.html", cap=CAP1)); fr = games(pg)[0]; pg.wait_for_timeout(1200)
        swap_best(pg, fr); pg.wait_for_timeout(2300); swap_best(pg, fr); pg.wait_for_timeout(700)
    encode(b, "s1a", a, skip=1.2)

    def c(pg):
        pg.goto(host(port, mode="single", srcs="../itch/bottle_sort_polished.html", cap=CAP1)); fr = games(pg)[0]; pg.wait_for_timeout(1200)
        pours(pg, fr, 2, select_ms=350, settle_ms=1150)
    encode(b, "s1b", c, skip=1.2)


def s3(b, port):
    CAP = "One mechanic. Three visual identities."

    def a(pg):
        pg.goto(host(port, mode="single", s="1.05", ch="570", top="78", srcs="../itch/match3_polished.html", cap=CAP)); fr = games(pg)[0]; pg.wait_for_timeout(1200)
        for _ in range(4):
            swap_best(pg, fr); pg.wait_for_timeout(2150)
    encode(b, "s3a", a, skip=1.2)

    def c(pg):
        pg.goto(host(port, mode="triple", srcs="../itch/match3_polished.html,../itch/match3_jelly.html,../itch/match3_chunky.html", labels="Polished|Jelly|Chunky", cap=CAP)); frs = games(pg); pg.wait_for_timeout(1200)
        for _ in range(2):
            for f in frs:
                swap_best(pg, f)
            pg.wait_for_timeout(2600)
    encode(b, "s3b", c, skip=1.2)


def s4(b, port):
    def a(pg):
        pg.goto(host(port, mode="single", s="1.05", ch="570", top="78", srcs="../itch/bottle_sort_polished.html", cap="Different mechanics. One production workflow.")); fr = games(pg)[0]; pg.wait_for_timeout(1200)
        pours(pg, fr, 8)
    encode(b, "s4", a, skip=1.2)


def s5b(b, port):
    def a(pg):
        pg.goto(host(port, mode="triple", srcs="../itch/match3_polished.html,../itch/match3pack_polished.html,../itch/match3ai_polished.html",
                     labels="Built-in art|Uploaded pack|AI-generated pack", cap="Bring your own art. Keep creative control.")); frs = games(pg); pg.wait_for_timeout(1200)
        for _ in range(3):
            for f in frs:
                swap_best(pg, f)
            pg.wait_for_timeout(2900)
    encode(b, "s5b", a, skip=1.2)


def s7(b, port):
    def a(pg):
        pg.goto(host(port, mode="dual", s="0.66", srcs="../itch/match3_polished.html,../itch/bottle_sort_polished.html", top="84", cap="Not replacing artists — giving creative teams more control.",
                     foot="Playable Ad Studio · Reusable Game Templates · Artist Assets · Human-Guided AI")); frs = games(pg); pg.wait_for_timeout(1200)
        swap_best(pg, frs[0]); pours(pg, frs[1], 1, select_ms=350, settle_ms=900); pg.wait_for_timeout(2600); swap_best(pg, frs[0]); pg.wait_for_timeout(2200)
    encode(b, "s7", a, skip=1.2)



CAPJS = """(t) => { let e = document.getElementById('__cap'); if(!e){ e = document.createElement('div'); e.id='__cap';
 e.style.cssText='position:fixed;left:50%;bottom:20px;transform:translateX(-50%);z-index:2147483647;background:#fff;color:#17306b;font:800 30px/1.1 ui-rounded,-apple-system,Helvetica,sans-serif;padding:10px 28px;border-radius:999px;box-shadow:0 5px 0 #17489f,0 12px 20px rgba(10,30,100,.28);white-space:nowrap';
 document.body.appendChild(e); } e.textContent = t; }"""


def cap(pg, t):
    pg.evaluate(CAPJS, t)


def zoom(pg, z, y=0):
    pg.evaluate(f"document.body.style.zoom={z}; window.scrollTo(0,{y})")


def s2(b, port):
    def a(pg):
        pg.goto(STUDIO + "/"); pg.wait_for_timeout(1000); zoom(pg, 1.5); cap(pg, "One brief. Multiple playable variations.")
        pg.fill("#game_name", ""); pg.type("#game_name", "Gem Match", delay=70); pg.wait_for_timeout(300)
        pg.fill("#genre", ""); pg.type("#genre", "match-3 puzzle", delay=45); pg.wait_for_timeout(300)
        pg.evaluate("document.querySelector('#mgrid').scrollIntoView({block:'center'})"); pg.wait_for_timeout(400)
        pg.evaluate("[...document.querySelectorAll('#mgrid button')].find(b=>/Match-3/i.test(b.textContent)).click()"); pg.wait_for_timeout(1400)
        pg.evaluate("document.querySelector('#vstyle').scrollIntoView({block:'center'})"); pg.wait_for_timeout(1500)
        pg.evaluate("document.querySelector('#go').scrollIntoView({block:'center'})"); pg.wait_for_timeout(1400)
    encode(b, "s2a", a, skip=1.2)


def s5a(b, port):
    import socket
    import time
    import urllib.request
    tmp = Path(tempfile.mkdtemp(prefix="packdemo_")); ad = tmp / "assets"; rd = tmp / "runs"; ad.mkdir(); rd.mkdir()
    sk = socket.socket(); sk.bind(("127.0.0.1", 0)); sp = sk.getsockname()[1]; sk.close()
    env = dict(os.environ, STUDIO_ASSETS_DIR=str(ad))
    srv = subprocess.Popen([str(ROOT / ".venv/bin/python"), "review/server.py", str(sp), str(rd)], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{sp}/api/packs", timeout=1); break
            except Exception:  # noqa: BLE001
                time.sleep(0.25)
        files = []
        for i, f in enumerate(sorted((ROOT / "assets/gleamberry-gems-f2a0").glob("*.webp"))):
            g = tmp / f"tile__gem{i + 1}.webp"; shutil.copy(f, g); files.append(str(g))

        def a(pg):
            pg.goto(f"http://127.0.0.1:{sp}/"); pg.wait_for_timeout(900); pg.click("#t-assets"); pg.wait_for_timeout(500); zoom(pg, 1.35); cap(pg, "Bring your own art. Keep creative control.")
            pg.click("#newpack summary"); pg.wait_for_timeout(300)
            pg.type("#np_name", "Gem tiles", delay=60); pg.type("#np_owner", "Art team", delay=60); pg.check("#np_rights"); pg.wait_for_timeout(500)
            pg.click("#newpack button.primary"); pg.wait_for_timeout(1000)
            pg.set_input_files("#fileIn", files); pg.wait_for_timeout(1700)
            pg.evaluate("window.scrollTo(0, 0)"); pg.click("#upBtn"); pg.wait_for_timeout(1500)
            pg.evaluate("window.scrollTo(0, 120)"); pg.wait_for_timeout(1800)
        encode(b, "s5a", a, skip=1.2)
    finally:
        srv.terminate()


def s6(b, port):
    def a(pg):
        pg.goto(STUDIO + "/review"); pg.wait_for_timeout(900); pg.select_option("select >> nth=0", value="gleamberry-match-4fe87b"); pg.wait_for_timeout(2200); zoom(pg, 1.4); cap(pg, "Automated checks. Human decisions.")
        pg.wait_for_timeout(1200)
        for y in (330, 1500):
            pg.evaluate(f"window.scrollTo({{top:{y},behavior:'smooth'}})"); pg.wait_for_timeout(2000)
    encode(b, "s6", a, skip=1.2)


def genbg_v(b, port):
    pg = b.new_page(viewport={"width": 720, "height": 1280}, device_scale_factor=1)
    pg.goto(VH(port, mode="single", cap="Local AI fills a tested template \u2014 no code is written.", tag="Sped up 14\u00d7")); pg.wait_for_timeout(800)
    pg.evaluate("document.querySelector('#stage').innerHTML=''"); pg.screenshot(path=str(FINAL / "gen_bg_v.png")); pg.close()


def genbg(b, port):
    pg = b.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=1)
    pg.goto(host(port, mode="single", cap="Local AI fills a tested template — no code is written.", tag="Sped up 14×")); pg.wait_for_timeout(800)
    pg.evaluate("document.querySelector('#stage').innerHTML=''"); pg.screenshot(path=str(FINAL / "gen_bg.png")); pg.close()


REQ = "\u201cMake it a warm sunset orange and remove the circles in the background.\u201d"


def s6a(b, port):
    def a(pg):
        pg.goto(host(port, mode="dual", s="0.6", top="124", srcs="../final/rev/v00.html,../final/rev/v04.html", labels="Before|After", cap="Revise: one sentence changes the variant.", foot=REQ)); frs = games(pg); pg.wait_for_timeout(1300)
        for f in frs:
            swap_best(pg, f)
        pg.wait_for_timeout(2400)
        for f in frs:
            swap_best(pg, f)
        pg.wait_for_timeout(1500)
    encode(b, "s6a", a, skip=1.2)


def s6b(b, port):
    def a(pg):
        pg.goto(f"http://127.0.0.1:{port}/final/qa.html"); pg.wait_for_timeout(3800)
    encode(b, "s6b", a, skip=0.3)


V = (720, 1280)
VH = lambda port, **p: f"http://127.0.0.1:{port}/final/host_v.html?" + urlencode(p)   # noqa: E731


def v1(b, port):
    def a(pg):
        pg.goto(VH(port, mode="single", srcs="../itch/match3_polished.html", cap=CAP1)); fr = games(pg)[0]; pg.wait_for_timeout(1200)
        swap_best(pg, fr); pg.wait_for_timeout(2300); swap_best(pg, fr); pg.wait_for_timeout(600)
    encode(b, "v1a", a, skip=1.2, vp=V)

    def c(pg):
        pg.goto(VH(port, mode="single", srcs="../itch/bottle_sort_polished.html", cap=CAP1)); fr = games(pg)[0]; pg.wait_for_timeout(1200)
        pours(pg, fr, 2, select_ms=350, settle_ms=1150)
    encode(b, "v1b", c, skip=1.2, vp=V)


def v3(b, port):
    for k, (f, lab) in enumerate((("polished", "Polished"), ("jelly", "Jelly"), ("chunky", "Chunky"))):
        def a(pg, f=f, lab=lab):
            pg.goto(VH(port, mode="single", srcs=f"../itch/match3_{f}.html", labels=lab, cap="One mechanic. Three visual identities.")); fr = games(pg)[0]; pg.wait_for_timeout(1100)
            swap_best(pg, fr); pg.wait_for_timeout(2300); swap_best(pg, fr); pg.wait_for_timeout(700)
        encode(b, f"v3{'abc'[k]}", a, skip=1.1, vp=V)


def v4(b, port):
    def a(pg):
        pg.goto(VH(port, mode="single", srcs="../itch/bottle_sort_polished.html", cap="Different mechanics. One production workflow.")); fr = games(pg)[0]; pg.wait_for_timeout(1200)
        pours(pg, fr, 6)
    encode(b, "v4", a, skip=1.2, vp=V)


def v5(b, port):
    for k, (src, lab) in enumerate((("match3_polished", "Built-in art"), ("match3pack_polished", "Uploaded pack"), ("match3ai_polished", "AI-generated pack"))):
        def a(pg, src=src, lab=lab):
            pg.goto(VH(port, mode="single", srcs=f"../itch/{src}.html", labels=lab, cap="Bring your own art. Keep creative control.")); fr = games(pg)[0]; pg.wait_for_timeout(1100)
            swap_best(pg, fr); pg.wait_for_timeout(2300); swap_best(pg, fr); pg.wait_for_timeout(600)
        encode(b, f"v5{'abc'[k]}", a, skip=1.1, vp=V)


def v6(b, port):
    def a(pg):
        pg.goto(VH(port, mode="dual", s="0.8", top="330", srcs="../final/rev/v00.html,../final/rev/v04.html", labels="Before|After", cap="Revise: one sentence changes the variant.", foot=REQ)); frs = games(pg); pg.wait_for_timeout(1300)
        for f in frs:
            swap_best(pg, f)
        pg.wait_for_timeout(2400)
        for f in frs:
            swap_best(pg, f)
        pg.wait_for_timeout(1500)
    encode(b, "v6a", a, skip=1.2, vp=V)

    def c(pg):
        pg.goto(f"http://127.0.0.1:{port}/final/qa.html"); pg.wait_for_timeout(3800)
    encode(b, "v6b", c, skip=0.3, vp=V)


def v7(b, port):
    def a(pg):
        pg.goto(VH(port, mode="dual", s="0.8", top="300", srcs="../itch/match3_polished.html,../itch/bottle_sort_polished.html", cap="Not replacing artists \u2014 giving creative teams more control.",
                   foot="Playable Ad Studio\nReusable Game Templates \u00b7 Artist Assets \u00b7 Human-Guided AI")); frs = games(pg); pg.wait_for_timeout(1200)
        swap_best(pg, frs[0]); pours(pg, frs[1], 1, select_ms=350, settle_ms=900); pg.wait_for_timeout(2600); swap_best(pg, frs[0]); pg.wait_for_timeout(1800)
    encode(b, "v7", a, skip=1.2, vp=V)


SCENES = {"s1": s1, "s2": s2, "s3": s3, "s4": s4, "s5a": s5a, "s5b": s5b, "s6": s6, "s6a": s6a, "s6b": s6b, "s7": s7, "v1": v1, "v3": v3, "v4": v4, "v5": v5, "v6": v6, "v7": v7}


ORDER = ["s1a", "s1b", "s2a", "gen", "s3a", "s3b", "s4", "s5a", "s5b", "s6", "s6a", "s6b", "s7"]
ORDER_V = ["v1a", "v1b", "gen_v", "v3a", "v3b", "v3c", "v4", "v5a", "v5b", "v5c", "v6a", "v6b", "v7"]


def ff(*a):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)], capture_output=True, text=True).stdout.strip())


def assemble():
    # the one reused clip: the real generation wait, recorded earlier at 720p and already sped up 14x (it carries the on-screen "14x" tag); upscaled, not native 2K
    ff("-ss", 15, "-t", 6.5, "-i", ROOT / "demo/segments/s10_generate.mp4", "-loop", 1, "-framerate", 30, "-i", FINAL / "gen_bg.png",
       "-filter_complex", "[0:v]crop=620:520:330:40,scale=1060:890:flags=lanczos[c];[1:v]scale=2560:1440[b];[b][c]overlay=(W-w)/2:(H-h)/2+40:eof_action=endall,fps=30,format=yuv420p",
       "-c:v", "libx264", "-preset", "medium", "-crf", 16, SEG / "gen.mp4")
    lst = SEG / "list.txt"; lst.write_text("".join(f"file '{SEG / (n + '.mp4')}'\n" for n in ORDER))
    silent = FINAL / "demo_final_silent.mp4"
    ff("-f", "concat", "-safe", 0, "-i", lst, "-c:v", "libx264", "-preset", "medium", "-crf", 17, "-pix_fmt", "yuv420p", "-r", 30, "-an", silent)
    total = dur(silent); music = ROOT / "demo/music/05_custom_upbeat.mp3"
    ff("-stream_loop", -1, "-i", music, "-t", f"{total:.2f}", "-af", f"volume=0.34,afade=t=in:st=0:d=1.5,afade=t=out:st={total - 3:.2f}:d=3", "-c:a", "aac", "-b:a", "192k", FINAL / "bed.m4a")
    ff("-i", silent, "-i", FINAL / "bed.m4a", "-vf", f"fade=t=out:st={total - 0.6:.2f}:d=0.6", "-c:v", "libx264", "-preset", "medium", "-crf", 17, "-pix_fmt", "yuv420p", "-c:a", "copy", "-shortest", FINAL / "demo_final_2k.mp4")
    print(f"demo/final/demo_final_2k.mp4  {total:.1f} s")


def assemble_v():
    ff("-ss", 15, "-t", 6.5, "-i", ROOT / "demo/segments/s10_generate.mp4", "-loop", 1, "-framerate", 30, "-i", FINAL / "gen_bg_v.png",
       "-filter_complex", "[0:v]crop=620:520:330:40,scale=1260:1057:flags=lanczos[c];[1:v]scale=1440:2560[b];[b][c]overlay=(W-w)/2:(H-h)/2:eof_action=endall,fps=30,format=yuv420p",
       "-c:v", "libx264", "-preset", "medium", "-crf", 16, SEG / "gen_v.mp4")
    lst = SEG / "list_v.txt"; lst.write_text("".join(f"file '{SEG / (n + '.mp4')}'\n" for n in ORDER_V))
    silent = FINAL / "demo_final_vertical_silent.mp4"
    ff("-f", "concat", "-safe", 0, "-i", lst, "-c:v", "libx264", "-preset", "medium", "-crf", 17, "-pix_fmt", "yuv420p", "-r", 30, "-an", silent)
    total = dur(silent); music = ROOT / "demo/music/05_custom_upbeat.mp3"
    ff("-stream_loop", -1, "-i", music, "-t", f"{total:.2f}", "-af", f"volume=0.34,afade=t=in:st=0:d=1.5,afade=t=out:st={total - 3:.2f}:d=3", "-c:a", "aac", "-b:a", "192k", FINAL / "bed_v.m4a")
    ff("-i", silent, "-i", FINAL / "bed_v.m4a", "-vf", f"fade=t=out:st={total - 0.6:.2f}:d=0.6", "-c:v", "libx264", "-preset", "medium", "-crf", 17, "-pix_fmt", "yuv420p", "-c:a", "copy", "-shortest", FINAL / "demo_final_vertical.mp4")
    print(f"demo/final/demo_final_vertical.mp4  {total:.1f} s (1440x2560)")


def main():
    from playwright.sync_api import sync_playwright
    SEG.mkdir(parents=True, exist_ok=True); WORK.mkdir(parents=True, exist_ok=True)
    if sys.argv[1:] == ["assemble"]:
        assemble(); return
    if sys.argv[1:] == ["assemble_v"]:
        assemble_v(); return
    names = sys.argv[1:] or list(SCENES)
    port = serve()
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True, args=["--force-device-scale-factor=2"])
        genbg(b, port); genbg_v(b, port)
        for n in names:
            print("scene", n, flush=True); SCENES[n](b, port)
        b.close()


if __name__ == "__main__":
    main()

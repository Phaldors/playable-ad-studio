"""LinkedIn cut (1920x1080, ~45 s, readable without sound): six trending casual mechanics played by bots, three phones per scene, then the pipeline, the checks, the numbers.
Usage: python scripts/demo_linkedin.py   -> demo/demo_linkedin.mp4   (needs Chrome and ffmpeg; the games are rendered fresh from studio/example.py, so it needs no Ollama)
Honesty: the clips are real playable HTML played by scripted bots with the games' own test hooks; nothing is edited or faked."""
from __future__ import annotations

import copy
import shutil
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from studio.config import validate_config  # noqa: E402
from studio.example import EXAMPLES  # noqa: E402
from studio.render import render_html  # noqa: E402

OUT = ROOT / "demo"; RAW = OUT / "raw" / "linkedin"; RAW.mkdir(parents=True, exist_ok=True)
UPBEAT = OUT / "music" / "05_custom_upbeat.mp3"
VW, VH = 540, 1170                      # recording size (same aspect as the 390x844 phone layout, sharper)
PW, PH = 340, 736                       # phone screen size inside the 1080p frame
XS, Y0 = (310, 790, 1270), 215

CSS = """*{box-sizing:border-box}html,body{margin:0}body{width:1920px;height:1080px;overflow:hidden;font-family:-apple-system,'SF Pro Display','Helvetica Neue',Arial,sans-serif;color:#fff;position:relative;
background:radial-gradient(1200px 700px at 20% 0%,#2a2f7a 0%,transparent 60%),radial-gradient(1000px 700px at 100% 100%,#5a2a8a 0%,transparent 55%),#0d1233}
.tag{position:absolute;left:96px;top:70px;background:#ffd166;color:#2a1a00;font-weight:800;font-size:26px;letter-spacing:3px;text-transform:uppercase;padding:10px 24px;border-radius:99px}
h1{font-size:84px;line-height:1.04;margin:0;letter-spacing:-1.5px;font-weight:800}
h2{font-size:38px;font-weight:500;margin:0;color:#c9d3ff;line-height:1.3}
.lab{position:absolute;width:420px;text-align:center;font-size:34px;font-weight:700;top:995px}
.lab small{display:block;font-size:24px;font-weight:500;color:#aeb9ee;margin-top:4px}
.panel{background:rgba(255,255,255,.08);border:2px solid rgba(255,255,255,.18);border-radius:28px;padding:36px 44px}
.big{font-size:150px;font-weight:800;line-height:1;color:#ffd166;letter-spacing:-3px}
.sm{font-size:30px;color:#c9d3ff;margin-top:12px;font-weight:500;line-height:1.3}
.chip{display:inline-block;background:rgba(255,255,255,.12);border:2px solid rgba(255,255,255,.25);font-weight:700;font-size:30px;padding:12px 26px;border-radius:99px;margin:0 8px}
"""


def ff(*a):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


def page(body, extra=""):
    return f"<!doctype html><meta charset=utf-8><style>{CSS}{extra}</style>{body}"


def shot_html(b, html, name):
    f = RAW / f"{name}.html"; f.write_text(html)
    pg = b.new_page(viewport={"width": 1920, "height": 1080}); pg.goto(f.as_uri()); pg.wait_for_timeout(500)
    out = RAW / f"{name}.png"; pg.screenshot(path=str(out)); pg.close(); return out


def cfg_for(mod, **over):
    raw = copy.deepcopy(EXAMPLES[mod]); raw["style"] = "polished"; raw["juice"] = {"hand": False}; raw.update(over)
    c, e = validate_config(raw); assert not e, (mod, e); return c


def play(pg, mod, seconds):
    end = time.time() + seconds
    if mod == "match3":
        import random
        rng = random.Random(3)
        while time.time() < end:
            bd = pg.evaluate("__ad.kinds()"); N = len(bd); best = None
            for r in range(N):
                for c in range(N):
                    for dr, dc in ((0, 1), (1, 0)):
                        r2, c2 = r + dr, c + dc
                        if r2 >= N or c2 >= N: continue
                        b2 = copy.deepcopy(bd); b2[r][c], b2[r2][c2] = b2[r2][c2], b2[r][c]
                        cells = set()
                        for rr in range(N):
                            for cc in range(N - 2):
                                if b2[rr][cc] == b2[rr][cc + 1] == b2[rr][cc + 2]: cells |= {(rr, cc), (rr, cc + 1), (rr, cc + 2)}
                        for cc in range(N):
                            for rr in range(N - 2):
                                if b2[rr][cc] == b2[rr + 1][cc] == b2[rr + 2][cc]: cells |= {(rr, cc), (rr + 1, cc), (rr + 2, cc)}
                        if cells and (best is None or len(cells) + rng.random() > best[0]): best = (len(cells) + rng.random(), r, c, r2, c2)
            if not best or pg.evaluate("document.body.classList.contains('ended')"): break
            _, r, c, r2, c2 = best
            for rc in ((r, c), (r2, c2)):
                q = pg.evaluate(f"__ad.rect({rc[0]},{rc[1]})"); pg.mouse.move(q["x"], q["y"], steps=6); pg.wait_for_timeout(180); pg.mouse.click(q["x"], q["y"]); pg.wait_for_timeout(260)
            pg.wait_for_timeout(1100)
    elif mod == "block_blast":
        while time.time() < end:
            placed = False
            for i in range(3):
                for y in range(8):
                    for x in range(8):
                        if not placed and pg.evaluate(f"__ad.place({i},{x},{y})"): placed = True
            pg.wait_for_timeout(900 if placed else 300)
    elif mod == "merge_up":
        while time.time() < end:
            pr = pg.evaluate("__ad.pair()")
            if not pr: break
            pg.evaluate(f"__ad.tap({pr[0]})"); pg.wait_for_timeout(380); pg.evaluate(f"__ad.tap({pr[1]})"); pg.wait_for_timeout(800)
    elif mod == "tap_away":
        while time.time() < end:
            g = pg.evaluate("__ad.grid()"); done = False
            for r in range(len(g)):
                for c in range(len(g[0])):
                    if not done and g[r][c] >= 0 and pg.evaluate(f"__ad.free({r},{c})"):
                        pg.evaluate(f"__ad.tap({r},{c})"); pg.wait_for_timeout(520); done = True
            if not done: pg.wait_for_timeout(300)
    elif mod == "pin_pull":
        for i in pg.evaluate("__ad.solution()"):
            if time.time() > end: break
            pg.evaluate(f"__ad.tap({i})"); pg.wait_for_timeout(950)
    elif mod == "bottle_sort":
        for a, c in pg.evaluate("__ad.solve()") or []:
            if time.time() > end: break
            pg.evaluate(f"document.querySelectorAll('.btube')[{a}].click()"); pg.wait_for_timeout(260)
            pg.evaluate(f"document.querySelectorAll('.btube')[{c}].click()"); pg.wait_for_timeout(700)
    pg.wait_for_timeout(max(0, int((end - time.time()) * 1000)))


GAMES = [("match3", "castle", "knight", "Match-3", "swap, chain, break the ice"), ("block_blast", "city", "fox", "Block puzzle", "fill the lines"), ("merge_up", "forest", "alien", "Merge", "two of a kind"),
         ("tap_away", "city", "cat", "Parking jam", "cars slide the way they face"), ("pin_pull", "castle", "blob", "Pin pull", "right order, right outcome"), ("bottle_sort", "ocean", "robot", "Colour sort", "a full tube gets a cap")]


def record_clip(b, mod, scene, char, secs=10.6):
    f = RAW / f"clip_{mod}.html"; f.write_text(render_html(cfg_for(mod, scene=scene, character=char)))
    d = RAW / f"rec_{mod}"; shutil.rmtree(d, ignore_errors=True)
    ctx = b.new_context(viewport={"width": VW, "height": VH}, record_video_dir=str(d), record_video_size={"width": VW, "height": VH})
    pg = ctx.new_page(); pg.goto(f.as_uri()); pg.wait_for_timeout(900); play(pg, mod, secs); ctx.close()
    return next(d.glob("*.webm"))


def bezel(path):
    im = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for x in XS:
        d.rounded_rectangle((x - 16, Y0 - 16, x + PW + 16, Y0 + PH + 16), radius=48, fill=(14, 19, 48, 255), outline=(255, 255, 255, 235), width=4)
        hole = Image.new("L", (1920, 1080), 255); ImageDraw.Draw(hole).rounded_rectangle((x, Y0, x + PW, Y0 + PH), radius=32, fill=0)
        a = im.getchannel("A"); a.paste(0, (0, 0), Image.eval(hole, lambda v: 255 - v)); im.putalpha(a)
    im.save(path)


def montage(clips, labels, headline, bg_png, bez_png, out, dur=8.0):
    ins = []
    for c in [bg_png, *clips, bez_png]:
        ins += (["-loop", "1", "-t", dur, "-i", c] if str(c).endswith(".png") else ["-i", c])
    f = "".join(f"[{i + 1}:v]trim=start=1.0:duration={dur},setpts=PTS-STARTPTS,scale={PW}:{PH},fps=30[c{i}];" for i in range(3))
    f += f"[0:v]fps=30[b0];[b0][c0]overlay={XS[0]}:{Y0}[t0];[t0][c1]overlay={XS[1]}:{Y0}[t1];[t1][c2]overlay={XS[2]}:{Y0}[t2];[t2][4:v]overlay=0:0,format=yuv420p[v]"
    ff(*ins, "-filter_complex", f, "-map", "[v]", "-t", dur, "-c:v", "libx264", "-preset", "medium", "-crf", "17", out)


def card(png, out, dur, fade_out=False):
    """Hard cuts between scenes (a fade through black reads as a black flicker); only the last card fades out. The first frame is the hook itself, which also becomes the preview image."""
    fo = f"fade=t=out:st={dur - 0.8}:d=0.8," if fade_out else ""
    ff("-loop", "1", "-t", dur, "-i", png, "-vf", f"scale=1920:1080,{fo}fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "17", out)


def main():
    segs = []
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True, args=["--allow-file-access-from-files"])
        REUSE = "--reuse" in sys.argv and all(list((RAW / f"rec_{m}").glob("*.webm")) for m, *_ in GAMES)
        recs = {m: next((RAW / f"rec_{m}").glob("*.webm")) for m, *_ in GAMES} if REUSE else {m: record_clip(b, m, sc, ch) for m, sc, ch, _, _ in GAMES}
        stills = {}
        for m in ("match3", "tap_away", "bottle_sort"):
            stills[m] = RAW / f"still_{m}.png"
            if not REUSE:
                ff("-ss", "2.4" if m == "tap_away" else "6", "-i", recs[m], "-frames:v", "1", stills[m])
        ph = lambda m, rot, x, y, z: f'<img src="file://{stills[m]}" style="position:absolute;left:{x}px;top:{y}px;width:360px;border-radius:34px;border:6px solid #fff;box-shadow:0 30px 60px rgba(0,0,0,.5);transform:rotate({rot}deg);z-index:{z}">'
        hook = shot_html(b, page('<div class=tag>Playable ads</div><div style="position:absolute;left:96px;top:300px;width:1000px"><h1 style="font-size:92px">Playable ads for today\'s trending casual mechanics.</h1>'
                                  '<h2 style="margin-top:46px;font-size:42px">Brief in, tested playable out. Local AI, real Chrome, a human approves.</h2></div>'
                                  + ph("tap_away", -9, 1130, 170, 1) + ph("bottle_sort", 8, 1450, 200, 1) + ph("match3", -2, 1290, 130, 2)), "hook")
        how = shot_html(b, page('<div class=tag>How it works</div><div style="position:absolute;left:96px;top:250px;right:96px"><h1 style="font-size:92px">The AI never writes game code.</h1>'
                                '<div style="display:flex;gap:26px;align-items:stretch;margin-top:90px">' +
                                "".join(f'<div class=panel style="flex:1;text-align:center;padding:60px 24px"><div style="font-size:44px;color:#ffd166;font-weight:800">{n}</div><div style="font-size:50px;font-weight:800;margin-top:14px">{t}</div><div class=sm style="font-size:32px;margin-top:18px">{s}</div></div>'
                                        for n, t, s in (("1", "Brief", "genre, tone, brand"), ("2", "Local LLM", "fills a validated config"), ("3", "Template", "15 hand-built games"), ("4", "21 checks", "real Chrome, two orientations"), ("5", "Human", "approves or revises"))) +
                                '</div><h2 style="margin-top:80px;font-size:44px">Only the config comes from the model. The games are hand-written, so every output is gate-tested.</h2></div>'), "how")
        gates = shot_html(b, page('<div class=tag>Quality gates</div><div style="position:absolute;left:96px;top:230px;right:96px"><h1 style="font-size:84px">17 gates, playability, 3 more checks</h1>'
                                  '<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:30px;margin-top:70px">' +
                                  "".join(f'<div class=panel style="padding:50px 44px"><div style="font-size:46px;font-weight:800;color:#ffd166">{t}</div><div class=sm style="font-size:34px;margin-top:16px">{s}</div></div>' for t, s in (
                                      ("Single file, offline", "size limit, no external request, clean load"), ("CTA that works", "visible, big enough, not covered, exactly one store call"), ("Really playable", "taps must change the screen"),
                                      ("Contrast", "button vs. surround, text vs. button"), ("Other screens", "320x568, tablet, small landscape"), ("Colour blindness", "simulated for three types, not tested with people"))) +
                                  '</div></div>'), "gates")
        nums = shot_html(b, page('<div class=tag>In numbers</div><div style="position:absolute;left:96px;top:240px;right:96px;display:flex;gap:30px">' +
                                 "".join(f'<div class=panel style="flex:1;text-align:center;padding:70px 20px"><div class=big style="font-size:170px">{n}</div><div class=sm style="font-size:34px;margin-top:20px">{s}</div></div>' for n, s in (("15", "game templates"), ("21", "checks: 17 gates, playability, 3 more"), ("~775", "tests, each game in a browser"), ("0", "cloud calls: local models")))
                                 + '</div><div style="position:absolute;left:96px;right:96px;top:780px"><h2 style="font-size:40px">A working prototype. Honest limits: MRAID tested against a stub, no real ad-network data, difficulty checked with bots, not with players.</h2></div>'), "nums")
        outro = shot_html(b, page('<div style="position:absolute;left:0;right:0;top:300px;text-align:center"><h1 style="font-size:104px">Playable Ad Studio</h1><h2 style="margin-top:28px">Local · measured · human in the loop</h2>'
                                  '<div style="margin-top:54px;font-size:46px;font-weight:800">Yusuf Arda Kuş</div><div style="margin-top:44px"><span class=chip>Python</span><span class=chip>LangGraph</span><span class=chip>Pydantic</span><span class=chip>Playwright</span><span class=chip>Ollama</span></div>'
                                  '<div style="margin-top:44px;font-size:28px;color:#aeb9ee">Working prototype</div></div>'), "outro")
        bez = RAW / "bezel.png"; bezel(bez)
        # montages
        for k, grp in enumerate((GAMES[:3], GAMES[3:])):
            clips = [recs[m] for m, _, _, _, _ in grp]
            head = "Six trending mechanics, one pipeline" if k == 0 else "Same pipeline, different mechanic"
            labs = "".join(f'<div class=lab style="left:{x + PW // 2 - 210}px">{lab}<small>{sub}</small></div>' for x, (_, _, _, lab, sub) in zip(XS, grp))
            bg = shot_html(b, page(f'<div class=tag>{"Trending mechanics" if k == 0 else "More mechanics"}</div><div style="position:absolute;left:96px;top:116px"><h1 style="font-size:64px">{head}</h1></div>' + labs), f"bg{k}")
            montage(clips, grp, head, bg, bez, RAW / f"m{k}.mp4")
        b.close()
    card(hook, RAW / "s0.mp4", 4.0); card(how, RAW / "s3.mp4", 8.0); card(gates, RAW / "s4.mp4", 7.0); card(nums, RAW / "s5.mp4", 6.0); card(outro, RAW / "s6.mp4", 4.5, fade_out=True)
    order = ["s0", "m0", "m1", "s3", "s4", "s5", "s6"]
    lst = RAW / "list.txt"; lst.write_text("".join(f"file '{RAW / (n + '.mp4')}'\n" for n in order))
    ff("-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", RAW / "silent.mp4")
    total = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(RAW / "silent.mp4")], capture_output=True, text=True).stdout.strip())
    ff("-i", RAW / "silent.mp4", "-stream_loop", "-1", "-i", UPBEAT, "-filter_complex", f"[1:a]volume=0.28,afade=t=in:st=0:d=1.5,afade=t=out:st={total - 3:.2f}:d=3[a]", "-map", "0:v", "-map", "[a]", "-t", f"{total:.2f}",
       "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT / "demo_linkedin.mp4")
    print(f"demo/demo_linkedin.mp4 {total:.0f} s, 1920x1080")


if __name__ == "__main__":
    main()

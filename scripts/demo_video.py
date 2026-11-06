"""Demo video builder: records the real studio (Playwright video) + title/measurement cards, then assembles one mp4 with ffmpeg.

Usage:
  python scripts/demo_video.py cards          # render only the title/measurement cards (fast, for checking the look)
  python scripts/demo_video.py all [--run RUN] # full video; RUN = an existing runs/<name> to reuse instead of generating live
Output: demo/demo.mp4 (1280x720, 30 fps, captions burned into the page, silent) + demo/segments/*.mp4
Requires: the studio server on :8767 (review/server.py), Ollama with the orchestrator model for live generation, ffmpeg.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT = ROOT / "demo"
SEG = OUT / "segments"
RAW = OUT / "raw"
W, H = 1280, 720
BASE = "http://localhost:8767"

CARD_CSS = """
*{box-sizing:border-box}body{margin:0;width:1280px;height:720px;background:radial-gradient(120% 120% at 20% 0%,#243b6b,#0e1730 60%);
color:#fff;font-family:-apple-system,'SF Pro Display','Helvetica Neue',Arial,sans-serif;display:flex;flex-direction:column;justify-content:center;padding:0 110px}
h1{font-size:64px;margin:0 0 18px;letter-spacing:-.5px;line-height:1.08}h2{font-size:30px;font-weight:500;color:#9fb4e8;margin:0 0 34px;line-height:1.3}
ul{list-style:none;margin:0;padding:0}li{font-size:30px;line-height:1.35;margin:0 0 14px;padding-left:34px;position:relative}
li:before{content:"";position:absolute;left:0;top:15px;width:14px;height:14px;border-radius:4px;background:#ffb703}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:22px;margin-top:6px}.stat{background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.14);border-radius:18px;padding:22px 26px}
.stat b{display:block;font-size:52px;color:#ffb703;letter-spacing:-1px}.stat span{font-size:21px;color:#c9d6f5;line-height:1.3;display:block;margin-top:4px}
.tag{position:absolute;top:44px;left:110px;font-size:20px;letter-spacing:3px;color:#ffb703;font-weight:700;text-transform:uppercase}
.foot{position:absolute;bottom:40px;left:110px;font-size:20px;color:#7f93c4}
.warn li:before{background:#ff7a7a}
"""

CAPTION_JS = """(t) => { let e = document.getElementById('__cap'); if(!e){ e = document.createElement('div'); e.id='__cap';
 e.style.cssText='position:fixed;left:50%;bottom:34px;transform:translateX(-50%);max-width:78%;z-index:2147483647;background:rgba(10,16,34,.88);color:#fff;font:600 24px/1.3 -apple-system,Helvetica,Arial,sans-serif;padding:14px 26px;border-radius:14px;box-shadow:0 8px 30px rgba(0,0,0,.4);text-align:center;border:1px solid rgba(255,255,255,.18);transition:opacity .25s';
 document.body.appendChild(e); } e.textContent = t; e.style.opacity = t ? 1 : 0; }"""


def sh(*a, **k):
    subprocess.run([str(x) for x in a], check=True, **k)


def ffmpeg(*a):
    sh("ffmpeg", "-y", "-loglevel", "error", *a)


def html_page(body: str) -> str:
    return f"<!doctype html><meta charset=utf-8><style>{CARD_CSS}</style>{body}"


def card(browser, name: str, body: str, secs: float):
    """Static card -> mp4 with 0.4 s fades."""
    SEG.mkdir(parents=True, exist_ok=True)
    pg = browser.new_page(viewport={"width": W, "height": H})
    pg.set_content(html_page(body))
    png = RAW / f"{name}.png"
    pg.screenshot(path=str(png))
    pg.close()
    ffmpeg("-loop", "1", "-t", str(secs), "-i", png, "-vf", f"fade=t=in:st=0:d=0.4,fade=t=out:st={secs - 0.4}:d=0.4,fps=30,format=yuv420p",
           "-c:v", "libx264", "-preset", "medium", "-crf", "18", SEG / f"{name}.mp4")


CARDS = {
    "c00_title": ("""<div class="tag">Portfolio project</div><h1>Playable Ad Studio</h1>
        <h2>Brief in. Playable ads out.<br>Tested in a real browser, checked by gates and a VLM judge, approved by a human.</h2>
        <div class="foot">Fully local · Ollama · no API keys</div>""", 5),
    "c01_problem": ("""<div class="tag">The idea</div><h1>The LLM does not write game code</h1>
        <ul><li>First experiment: LLM writes the whole playable. Only 0–6 of 10 pass all gates.</li>
        <li>So: 12 hand-built, gate-tested game templates.</li>
        <li>The LLM only fills a validated config: theme, texts, difficulty, music.</li>
        <li>Output is always a tested template, never a broken game.</li></ul>""", 8),
    "c02_pipeline": ("""<div class="tag">Pipeline</div><h1>From brief to approved variant</h1>
        <ul><li>Orchestrator (LangGraph + gemma4:26b): config, repair, contrast tool</li>
        <li>Template + config → single-file HTML playable (offline, MRAID-ready)</li>
        <li>Gates G1–G17 in headless Chrome, portrait and landscape</li>
        <li>VLM hook judge (warnings only) → human decision → revision loop</li></ul>""", 8),
    "c03_games": ("""<div class="tag">12 game modules</div><h1>Playable, and tested to be playable</h1>
        <ul><li>Match-3 with boosters and ice · Pin Rescue · Parking Jam · Merge Garden · Block Blast</li>
        <li>Runner, Catch, Tap &amp; pop, Drag &amp; drop, Sort, Memory, Tube sort</li>
        <li>Difficulty is checked with bots and solvers (not yet with humans)</li></ul>""", 7),
    "c04_measure": ("""<div class="tag">Measurement</div><h1>What was actually measured</h1><div class="grid">
        <div class="stat"><b>6/10</b><span>best model passes all gates when writing code directly (spike 003)</span></div>
        <div class="stat"><b>100%</b><span>configs valid after repair, gemma4:26b, 20 briefs (spike 004)</span></div>
        <div class="stat"><b>77%</b><span>defect catch rate of the VLM judge on 294 real frames (spike 006)</span></div></div>
        <div class="foot">Small samples. Defects that code can catch (geometry, contrast, overlay) stay in code.</div>""", 8),
    "c05_limits": ("""<div class="tag">Honest limits</div><h1>What is not done yet</h1><ul class="warn">
        <li>One human labeler (the author) and small samples; a second labeler and a test-retest are still to do.</li>
        <li>No human playtests, no real ad metrics.</li>
        <li>No generated art (LoRA); visuals are drawn SVG + uploaded packs.</li>
        <li>Full test suite takes ~80 min; parallelisation is on the backlog.</li></ul>""", 9),
    "c06_outro": ("""<div class="tag">Playable Ad Studio</div><h1>Thanks for watching</h1>
        <h2>Local · measured · human in the loop</h2><ul><li>Python · LangGraph · Pydantic · Playwright · Ollama</li><li>350+ tests · 17 gates · 12 games</li></ul>""", 5),
}


def caption(page, text: str, secs: float = 0):
    page.evaluate(CAPTION_JS, text)
    if secs:
        page.wait_for_timeout(int(secs * 1000))


def record(browser_factory, name: str, fn, viewport=(W, H)):
    """Run fn(page) inside a recorded context; return the webm path."""
    RAW.mkdir(parents=True, exist_ok=True)
    d = RAW / f"rec_{name}"
    shutil.rmtree(d, ignore_errors=True)
    ctx = browser_factory.new_context(viewport={"width": viewport[0], "height": viewport[1]}, record_video_dir=str(d),
                                      record_video_size={"width": viewport[0], "height": viewport[1]})
    pg = ctx.new_page()
    fn(pg)
    ctx.close()
    return next(d.glob("*.webm"))


def to_mp4(webm: Path, name: str, speed: float = 1.0, pad_phone: bool = False):
    SEG.mkdir(parents=True, exist_ok=True)
    vf = f"setpts=PTS/{speed},fps=30"
    if pad_phone:  # portrait phone capture centred on a blurred backdrop of itself
        fc = (f"[0:v]split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:5,eq=brightness=-0.25[bg];"
              f"[b]scale=-2:{H - 40}[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,setpts=PTS/{speed},fps=30,format=yuv420p[v]")
        ffmpeg("-i", webm, "-filter_complex", fc, "-map", "[v]", "-c:v", "libx264", "-preset", "medium", "-crf", "20", SEG / f"{name}.mp4")
    else:
        ffmpeg("-i", webm, "-vf", vf + ",format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "20", SEG / f"{name}.mp4")


def assemble(names: list[str]):
    lst = OUT / "list.txt"
    lst.write_text("".join(f"file '{(SEG / n).with_suffix('.mp4')}'\n" for n in names))
    ffmpeg("-f", "concat", "-safe", "0", "-i", lst, "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-an", OUT / "demo.mp4")
    dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(OUT / "demo.mp4")], capture_output=True, text=True).stdout.strip()
    print(f"demo/demo.mp4 ready, {float(dur):.0f} s")


def main():
    from playwright.sync_api import sync_playwright
    mode = sys.argv[1] if len(sys.argv) > 1 else "cards"
    RAW.mkdir(parents=True, exist_ok=True)
    SEG.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        for n, (body, secs) in CARDS.items():
            card(b, n, body, secs)
        print("cards done:", ", ".join(CARDS))
        if mode == "cards":
            return
        import demo_segments  # live-recorded segments live in scripts/demo_segments.py
        order = demo_segments.build(b, record, to_mp4, caption, ROOT, sys.argv)
        assemble(order)


if __name__ == "__main__":
    main()

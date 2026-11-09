"""Demo video builder: real Playwright recordings of the studio and games + designed cards + generated music, assembled with ffmpeg.

Usage:
  python scripts/demo_video.py cards            # only render the cards to mp4 segments
  python scripts/demo_video.py all [--run RUN]  # record everything (live LLM generation unless --run is given), then assemble both cuts
  python scripts/demo_video.py assemble         # only re-assemble the cuts from existing segments
Output: demo/demo_long.mp4 and demo/demo_short.mp4 (1280x720, 30 fps, English captions, music bed with a calm -> upbeat -> calm crossfade plan).
Requires: studio server on :8767, Ollama (orchestrator + judge models) for the live part, ffmpeg.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT, SEG, RAW, CARDS = ROOT / "demo", ROOT / "demo" / "segments", ROOT / "demo" / "raw", ROOT / "demo" / "cards"
W, H = 1280, 720
CALM, UPBEAT = OUT / "music" / "06_custom_calm.mp3", OUT / "music" / "05_custom_upbeat.mp3"

CAPTION_JS = """(t) => { let e = document.getElementById('__cap'); if(!e){ e = document.createElement('div'); e.id='__cap';
 e.style.cssText='position:fixed;left:50%;bottom:34px;transform:translateX(-50%);max-width:78%;z-index:2147483647;background:rgba(10,16,34,.9);color:#fff;font:600 24px/1.3 -apple-system,Helvetica,Arial,sans-serif;padding:14px 26px;border-radius:14px;box-shadow:0 8px 30px rgba(0,0,0,.4);text-align:center;border:1px solid rgba(255,255,255,.18);transition:opacity .25s';
 document.body.appendChild(e); } e.textContent = t; e.style.opacity = t ? 1 : 0; }"""
CARD_SECS = {"c00_title": 5, "c01_idea": 7, "c02_pipeline": 7, "c03_gates": 7, "c08_beforeafter": 8, "c09_styles": 6, "c10_look": 7, "c04_games": 5, "c05_measure": 8, "c06_limits": 9, "c07_outro": 5}


def ff(*a):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


def duration(p: Path) -> float:
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)], capture_output=True, text=True).stdout.strip())


def caption(page, text: str, secs: float = 0):
    page.evaluate(CAPTION_JS, text)
    if secs:
        page.wait_for_timeout(int(secs * 1000))


def record(browser, name: str, fn, viewport=(W, H)):
    d = RAW / f"rec_{name}"
    shutil.rmtree(d, ignore_errors=True)
    ctx = browser.new_context(viewport={"width": viewport[0], "height": viewport[1]}, record_video_dir=str(d), record_video_size={"width": viewport[0], "height": viewport[1]})
    pg = ctx.new_page()
    try:
        fn(pg)
    finally:
        ctx.close()
    return next(d.glob("*.webm"))


def cards_to_mp4():
    subprocess.run([sys.executable, str(ROOT / "scripts" / "demo_cards.py")], check=True, cwd=ROOT)
    for name, secs in CARD_SECS.items():
        ff("-loop", "1", "-t", secs, "-i", CARDS / f"{name}.png", "-vf", f"fade=t=in:st=0:d=0.4,fade=t=out:st={secs - 0.4}:d=0.4,fps=30,format=yuv420p",
           "-c:v", "libx264", "-preset", "medium", "-crf", "18", SEG / f"{name}.mp4")


def concat(names: list[str], out: Path, trims: dict | None = None):
    parts = []
    for n in names:
        src = SEG / f"{n}.mp4"
        t = (trims or {}).get(n)
        if t:                                   # (start, length): re-encode a trimmed copy
            tmp = RAW / f"trim_{n}.mp4"
            ff("-ss", t[0], "-t", t[1], "-i", src, "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p", tmp)
            src = tmp
        parts.append(src)
    lst = RAW / (out.stem + "_list.txt")
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    ff("-f", "concat", "-safe", "0", "-i", lst, "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-an", out)


def music_bed(plan: list[tuple[Path, float]], total: float, out: Path):
    """plan: [(track, seconds)]; tracks are looped and joined with 3 s crossfades; quiet bed with fade in/out."""
    inputs, filt, labels = [], [], []
    n = len(plan)
    for k, (tr, sec) in enumerate(plan):
        length = sec + (1.5 if k > 0 else 0) + (1.5 if k < n - 1 else 0)
        inputs += ["-stream_loop", "-1", "-i", str(tr)]
        filt.append(f"[{k}:a]atrim=0:{length:.2f},asetpts=PTS-STARTPTS,aformat=sample_rates=44100:channel_layouts=stereo[a{k}]")
        labels.append(f"a{k}")
    chain, cur = [], labels[0]
    for k in range(1, n):
        chain.append(f"[{cur}][{labels[k]}]acrossfade=d=3:c1=tri:c2=tri[x{k}]"); cur = f"x{k}"
    chain.append(f"[{cur}]volume=0.32,afade=t=in:st=0:d=2,afade=t=out:st={total - 3:.2f}:d=3[m]")
    ff(*inputs, "-filter_complex", ";".join(filt + chain), "-map", "[m]", "-t", f"{total:.2f}", "-c:a", "aac", "-b:a", "160k", out)


def mux(video: Path, audio: Path, out: Path):
    ff("-i", video, "-i", audio, "-c:v", "copy", "-c:a", "copy", "-shortest", out)


def assemble():
    long_names = ["c00_title", "c01_idea", "c02_pipeline", "c03_gates", "s10_generate", "s20_play", "s30_review", "c08_beforeafter", "s40_pin_pull", "s40_tap_away", "s40_merge_up",
                  "s40_block_blast", "s40_bottle_sort", "c09_styles", "c10_look", "c04_games", "s50_win", "c05_measure", "c06_limits", "c07_outro"]
    concat(long_names, OUT / "long_silent.mp4")
    d = {n: duration(SEG / f"{n}.mp4") for n in long_names}
    t1 = sum(d[n] for n in long_names[:long_names.index("s20_play")])         # calm until the game starts
    t2 = sum(d[n] for n in long_names[:long_names.index("c05_measure")])      # calm again from the measurement cards
    total = sum(d.values())
    music_bed([(CALM, t1), (UPBEAT, t2 - t1), (CALM, total - t2)], total, OUT / "long_music.m4a")
    mux(OUT / "long_silent.mp4", OUT / "long_music.m4a", OUT / "demo_long.mp4")
    print(f"demo/demo_long.mp4 {total:.0f} s (music: calm 0-{t1:.0f}, upbeat -{t2:.0f}, calm to end)")

    short = ["c00_title", "s10_generate", "s20_play", "s40_pin_pull", "s40_tap_away", "s40_bottle_sort", "c09_styles", "s50_win", "c07_outro"]
    gen = d["s10_generate"]
    trims = {"c00_title": (0, 3.5), "s10_generate": (max(0, gen - 26), 22), "s20_play": (0, 14), "s40_pin_pull": (0, 5), "s40_tap_away": (0, 5), "s40_bottle_sort": (0, 5), "c09_styles": (0, 5), "s50_win": (max(0, d["s50_win"] - 7), 7), "c07_outro": (0, 3.5)}
    concat(short, OUT / "short_silent.mp4", trims)
    ts = duration(OUT / "short_silent.mp4")
    music_bed([(CALM, 3.5 + 22), (UPBEAT, ts - 25.5)], ts, OUT / "short_music.m4a")
    mux(OUT / "short_silent.mp4", OUT / "short_music.m4a", OUT / "demo_short.mp4")
    print(f"demo/demo_short.mp4 {ts:.0f} s")


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "cards"
    SEG.mkdir(parents=True, exist_ok=True); RAW.mkdir(parents=True, exist_ok=True)
    if mode == "assemble":
        assemble(); return
    if mode == "cards":
        cards_to_mp4(); return
    if mode == "play":                                   # re-record only the Match-3 play-through, then re-assemble
        import json
        from playwright.sync_api import sync_playwright
        import demo_segments
        info = json.loads((OUT / "run_info.json").read_text())
        with sync_playwright() as p:
            b = p.chromium.launch(channel="chrome", headless=True, args=["--allow-file-access-from-files"])
            run = ROOT / "runs" / info["run"]
            sl = demo_segments.find_seed(b, run, info["vid"], "lose", "lost")
            sw = demo_segments.find_seed(b, run, info["vid"], "win", "won")
            if sl is None or sw is None:
                raise SystemExit(f"no suitable bot seed (lose={sl}, win={sw})")
            demo_segments.record_play(b, record, ROOT, run, info["vid"], "lose", sl)
            demo_segments.record_play(b, record, ROOT, run, info["vid"], "win", sw)
            b.close()
        assemble(); return
    from playwright.sync_api import sync_playwright
    import demo_segments
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True, args=["--allow-file-access-from-files"])
        demo_segments.build(b, record, ROOT, sys.argv)
        b.close()
    cards_to_mp4()                                   # after the recordings: the before/after card uses the real screenshots
    assemble()


if __name__ == "__main__":
    main()

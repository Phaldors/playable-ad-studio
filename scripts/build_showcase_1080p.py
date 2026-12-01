"""Build a 1080p (1920x1080, 30fps, H.264 + AAC) storyboarded showcase video for Playable Ad Studio.

Combines crisp HTML-rendered 1080p story/architecture cards, Dark Mode Studio UI showcases,
and live automated gameplay recordings of the 4 Flagship games into a single shareable MP4:
    demo/playable_ad_studio_showcase_1080p.mp4
"""
from __future__ import annotations

import base64
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

from studio import videogen

ROOT = Path(__file__).resolve().parent.parent
OUT_MP4 = ROOT / "demo" / "playable_ad_studio_showcase_1080p.mp4"
W, H, FPS = 1920, 1080, 30


def _b64_img(path: Path) -> str:
    return "data:image/jpeg;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def _render_card_png(browser, html: str, out_png: Path) -> Path:
    ctx = browser.new_context(viewport={"width": W, "height": H}, device_scale_factor=1)
    pg = ctx.new_page()
    pg.set_content(html, wait_until="load")
    pg.wait_for_timeout(150)
    pg.screenshot(path=str(out_png), type="png")
    ctx.close()
    return out_png


def _still_clip(png: Path, out_mp4: Path, duration: float) -> Path:
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-loop", "1", "-t", f"{duration:.2f}", "-i", str(png),
            "-vf", f"fps={FPS},scale={W}:{H},format=yuv420p",
            "-c:v", "libx264", "-preset", "fast", "-crf", "18",
            str(out_mp4),
        ],
        check=True,
    )
    return out_mp4


def _record_phone_clip(browser, html_path: Path, workdir: Path, out_mp4: Path, duration: float = 8.0) -> Path:
    """Record live automated 9:16 gameplay at 390x694 @ 2x -> 780x1388 -> scaled into a crisp clip."""
    vw, vh = 390, 694
    ctx = browser.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=2)
    pg = ctx.new_page()
    cdp = ctx.new_cdp_session(pg)
    frames: list[tuple[float, Path]] = []
    fdir = workdir / f"f_{out_mp4.stem}"
    fdir.mkdir(parents=True, exist_ok=True)

    def on_frame(ev):
        fp = fdir / f"{len(frames):05d}.jpg"
        fp.write_bytes(base64.b64decode(ev["data"]))
        frames.append((float(ev["metadata"].get("timestamp") or time.time()), fp))
        try:
            cdp.send("Page.screencastFrameAck", {"sessionId": ev["sessionId"]})
        except Exception:  # noqa: BLE001
            pass

    cdp.on("Page.screencastFrame", on_frame)
    pg.goto(html_path.resolve().as_uri(), wait_until="load")
    pg.wait_for_timeout(450)
    cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 90, "maxWidth": vw * 2, "maxHeight": vh * 2, "everyNthFrame": 1})
    pg.wait_for_timeout(550)
    deadline = time.time() + duration
    while time.time() < deadline:
        alive = videogen._autoplay_step(pg)
        if not alive:
            pg.wait_for_timeout(1200)
            break
        pg.wait_for_timeout(580)
    try:
        cdp.send("Page.stopScreencast")
    finally:
        ctx.close()

    lst = fdir / "list.txt"
    t_end = frames[-1][0] + 0.3
    with open(lst, "w", encoding="utf-8") as f:
        for i, (ts, fp) in enumerate(frames):
            nxt = frames[i + 1][0] if i + 1 < len(frames) else t_end
            f.write(f"file '{fp}'\nduration {max(0.016, min(1.5, nxt - ts)):.4f}\n")
        f.write(f"file '{frames[-1][1]}'\n")

    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", str(lst),
            "-t", f"{duration:.2f}",
            "-vf", f"fps={FPS},scale=500:890:flags=lanczos,format=yuv420p",
            "-c:v", "libx264", "-preset", "fast", "-crf", "18",
            str(out_mp4),
        ],
        check=True,
    )
    return out_mp4


def _composite_single_phone(bg_png: Path, phone_mp4: Path, out_mp4: Path, x: int = 1230, y: int = 95) -> Path:
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-loop", "1", "-i", str(bg_png),
            "-i", str(phone_mp4),
            "-filter_complex", f"[0:v][1:v]overlay={x}:{y}:shortest=1,format=yuv420p[v]",
            "-map", "[v]", "-r", str(FPS),
            "-c:v", "libx264", "-preset", "fast", "-crf", "18",
            str(out_mp4),
        ],
        check=True,
    )
    return out_mp4


def _composite_dual_phones(bg_png: Path, left_mp4: Path, right_mp4: Path, out_mp4: Path) -> Path:
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-loop", "1", "-i", str(bg_png),
            "-i", str(left_mp4),
            "-i", str(right_mp4),
            "-filter_complex",
            "[1:v]scale=460:818[l];[2:v]scale=460:818[r];"
            "[0:v][l]overlay=340:195:shortest=1[m];[m][r]overlay=1120:195:shortest=1,format=yuv420p[v]",
            "-map", "[v]", "-r", str(FPS),
            "-c:v", "libx264", "-preset", "fast", "-crf", "18",
            str(out_mp4),
        ],
        check=True,
    )
    return out_mp4


BASE_STYLE = """
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{width:1920px;height:1080px;overflow:hidden;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
  background:radial-gradient(1200px 700px at 15% 15%, #1e293b 0%, #0b0f19 55%, #070a12 100%);color:#f8fafc;position:relative}
.glow{position:absolute;width:620px;height:620px;border-radius:50%;filter:blur(120px);opacity:.26;pointer-events:none}
.g1{background:#3b82f6;top:-180px;left:-140px} .g2{background:#a855f7;bottom:-220px;right:-120px}
.wrap{position:relative;z-index:2;width:100%;height:100%;padding:72px 96px;display:flex;flex-direction:column;justify-content:center}
.tag{display:inline-flex;align-items:center;gap:10px;padding:10px 22px;border-radius:99px;background:rgba(59,130,246,.16);border:1.5px solid rgba(96,165,250,.45);color:#93c5fd;font-size:22px;font-weight:700;letter-spacing:.3px;width:fit-content;margin-bottom:28px}
h1{font-size:84px;font-weight:900;letter-spacing:-2px;line-height:1.05;margin-bottom:24px}
h1 span{background:linear-gradient(90deg,#60a5fa,#a78bfa,#facc15);-webkit-background-clip:text;-webkit-text-fill-color:transparent}
h2{font-size:54px;font-weight:800;letter-spacing:-1px;line-height:1.12;margin-bottom:18px}
p.lead{font-size:30px;color:#cbd5e1;line-height:1.45;max-width:1100px}
.chips{display:flex;gap:14px;flex-wrap:wrap;margin-top:38px}
.chip{padding:14px 24px;border-radius:14px;background:rgba(30,41,59,.85);border:1.5px solid rgba(148,163,184,.28);font-size:23px;font-weight:700;color:#e2e8f0}
.chip.ok{background:rgba(34,197,94,.14);border-color:rgba(74,222,128,.45);color:#86efac}
.left{max-width:960px}
ul.pts{list-style:none;margin-top:32px;display:flex;flex-direction:column;gap:20px}
ul.pts li{font-size:28px;color:#e2e8f0;display:flex;align-items:center;gap:16px;padding:18px 24px;border-radius:16px;background:rgba(17,24,39,.75);border:1px solid rgba(148,163,184,.2)}
ul.pts li b{color:#60a5fa}
.pframe{position:absolute;width:524px;height:914px;border-radius:36px;border:5px solid #e6b84c;background:#000;box-shadow:0 24px 70px rgba(0,0,0,.65)}
.shot{border-radius:20px;border:2px solid rgba(148,163,184,.3);box-shadow:0 24px 64px rgba(0,0,0,.55);display:block}
</style>
"""


def main() -> int:
    OUT_MP4.parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="pas_showcase_"))
    t0 = time.time()
    try:
        with sync_playwright() as p:
            br = p.chromium.launch(channel="chrome", headless=True)

            # 1. Intro Card (4.5s)
            c1_png = _render_card_png(
                br,
                f"""<!doctype html><html><head>{BASE_STYLE}</head><body><div class="glow g1"></div><div class="glow g2"></div>
                <div class="wrap">
                  <div class="tag">⚡ 100% Local AI · Zero Cloud Calls · Open Source</div>
                  <h1>Playable Ad <span>Studio</span></h1>
                  <p class="lead">End-to-end AI pipeline that turns a game brief into gate-verified interactive HTML5 playable ads, social 9:16 MP4 video ads, and RL-balanced levels.</p>
                  <div class="chips">
                    <div class="chip ok">15 Gate-Tested Games</div>
                    <div class="chip">Local FLUX.2 2D Art Studio</div>
                    <div class="chip">4-Game RL Q-Learning</div>
                    <div class="chip">6-Network Ad Export</div>
                    <div class="chip">SQL + Bayesian UA → RAG</div>
                  </div>
                </div></body></html>""",
                work / "01_intro.png",
            )
            seg1 = _still_clip(c1_png, work / "seg1.mp4", 4.5)

            # 2. Studio & Local FLUX.2 AI Studio Card (6.0s)
            ai_b64 = _b64_img(ROOT / "docs/img/studio_ai_assets.jpg")
            runs_b64 = _b64_img(ROOT / "docs/img/studio_dark_runs.jpg")
            c2_png = _render_card_png(
                br,
                f"""<!doctype html><html><head>{BASE_STYLE}</head><body><div class="glow g1"></div><div class="glow g2"></div>
                <div class="wrap" style="justify-content:flex-start;padding-top:52px">
                  <div class="tag">1 · Local Multimodal AI Studio &amp; Distribution</div>
                  <h2>Generate 2D Painterly Art, Export to 6 Ad Networks &amp; Render MP4s</h2>
                  <div style="display:grid;grid-template-columns:1fr 1fr;gap:32px;margin-top:24px;align-items:start">
                    <div><img class="shot" src="{ai_b64}" style="width:100%"><p style="margin-top:14px;font-size:22px;color:#94a3b8;text-align:center"><b style="color:#fff">Local FLUX.2 Asset Studio</b> · 2D tiles, boosters, reactive mascots &amp; contrast gate</p></div>
                    <div><img class="shot" src="{runs_b64}" style="width:100%"><p style="margin-top:14px;font-size:22px;color:#94a3b8;text-align:center"><b style="color:#fff">Productions Hub</b> · Live Tweaker, 6-Network Export, 9:16 Video Ad &amp; HITL Review</p></div>
                  </div>
                </div></body></html>""",
                work / "02_studio.png",
            )
            seg2 = _still_clip(c2_png, work / "seg2.mp4", 6.0)

            # 3. Live Gameplay: Match-3 Flagship (9.0s)
            bg3_png = _render_card_png(
                br,
                f"""<!doctype html><html><head>{BASE_STYLE}</head><body><div class="glow g1"></div><div class="glow g2"></div>
                <div class="wrap"><div class="left">
                  <div class="tag">2 · Live Flagship Gameplay — Match-3</div>
                  <h2>Gem Rush <span>Flagship</span></h2>
                  <p class="lead">Single-file offline HTML5 playable ad generated from a brief with custom local FLUX.2 2D gems, boosters &amp; reactive fox mascot.</p>
                  <ul class="pts">
                    <li><b>Opening 4-Match Rocket</b> &amp; 5 Booster Combos (Laser + Shockwave VFX)</li>
                    <li><b>2-HP Wooden Crates</b>, Ice Blockers &amp; Fly-to-HUD Particle Feedback</li>
                    <li><b>RL Q-Learning Balanced</b> + 17 Automated Chrome Quality Gates</li>
                    <li><b>4 Procedural Music Themes</b> (Royal Harp, Arcade Rush, Cozy Ukulele)</li>
                  </ul>
                </div></div>
                <div class="pframe" style="left:1218px;top:83px"></div></body></html>""",
                work / "03_m3_bg.png",
            )
            m3_phone = _record_phone_clip(br, ROOT / "runs/gem-rush-demo-v2-4915a7/variants/v00.html", work, work / "m3_phone.mp4", duration=9.0)
            seg3 = _composite_single_phone(bg3_png, m3_phone, work / "seg3.mp4")

            # 4. Dual Live Gameplay: Block Blast + Magic Sort (8.0s)
            bg4_png = _render_card_png(
                br,
                f"""<!doctype html><html><head>{BASE_STYLE}</head><body><div class="glow g1"></div><div class="glow g2"></div>
                <div class="wrap" style="justify-content:flex-start;padding-top:40px;align-items:center;text-align:center">
                  <div class="tag" style="margin-bottom:14px">3 · Multi-Genre Flagship Lineup — Live Automated Gameplay</div>
                  <h2 style="font-size:44px;margin-bottom:0">Block Blast Flagship &nbsp;·&nbsp; Magic Sort Flagship (AI Owl Mascot)</h2>
                </div>
                <div class="pframe" style="left:330px;top:185px;width:480px;height:838px"></div>
                <div class="pframe" style="left:1110px;top:185px;width:480px;height:838px"></div></body></html>""",
                work / "04_dual_bg.png",
            )
            bb_phone = _record_phone_clip(br, ROOT / "runs/block-blast-flagship-584a65/variants/v00.html", work, work / "bb_phone.mp4", duration=8.0)
            bs_phone = _record_phone_clip(br, ROOT / "runs/magic-sort-flagship-1bef75/variants/v00.html", work, work / "bs_phone.mp4", duration=8.0)
            seg4 = _composite_dual_phones(bg4_png, bb_phone, bs_phone, work / "seg4.mp4")

            # 5. Live Gameplay: Cozy Bakery Merge (7.5s)
            bg5_png = _render_card_png(
                br,
                f"""<!doctype html><html><head>{BASE_STYLE}</head><body><div class="glow g1"></div><div class="glow g2"></div>
                <div class="wrap"><div class="left">
                  <div class="tag">4 · Live Flagship Gameplay — Merge Up</div>
                  <h2>Cozy Bakery <span>Merge</span></h2>
                  <p class="lead">Hand-painted FLUX.2 2D pastries and bakery village generated locally, rendered into a responsive merge puzzle ad.</p>
                  <ul class="pts">
                    <li><b>Visual Progress HUD</b> with Low-Move Red Pulse &amp; Sad Mascot Tension</li>
                    <li><b>Merge Shockwaves</b> &amp; Fly-to-HUD Tier Badges on Every Upgrade</li>
                    <li><b>Live No-Code Tweaker</b> to Swap AI Packs, Colors &amp; Difficulty in &lt;50 ms</li>
                  </ul>
                </div></div>
                <div class="pframe" style="left:1218px;top:83px"></div></body></html>""",
                work / "05_mu_bg.png",
            )
            mu_phone = _record_phone_clip(br, ROOT / "runs/cozy-bakery-merge-b5aa6f/variants/v00.html", work, work / "mu_phone.mp4", duration=7.5)
            seg5 = _composite_single_phone(bg5_png, mu_phone, work / "seg5.mp4")

            # 6. Analytics, UA Star Schema, Bayesian A/B -> RAG & 4-Game RL Card (6.5s)
            ana_b64 = _b64_img(ROOT / "docs/img/studio_analytics_rl.jpg")
            c6_png = _render_card_png(
                br,
                f"""<!doctype html><html><head>{BASE_STYLE}</head><body><div class="glow g1"></div><div class="glow g2"></div>
                <div class="wrap" style="justify-content:flex-start;padding-top:46px;align-items:center">
                  <div class="tag" style="margin-bottom:16px">5 · Closed-Loop Data &amp; AI Engineering</div>
                  <h2 style="font-size:46px;margin-bottom:22px;text-align:center">SQL Star Schema · Live MMP CSV · Bayesian A/B → Hybrid RRF RAG · RL</h2>
                  <img class="shot" src="{ana_b64}" style="height:740px;width:auto">
                </div></body></html>""",
                work / "06_ana.png",
            )
            seg6 = _still_clip(c6_png, work / "seg6.mp4", 6.5)

            # 7. Outro Card (4.5s)
            c7_png = _render_card_png(
                br,
                f"""<!doctype html><html><head>{BASE_STYLE}</head><body><div class="glow g1"></div><div class="glow g2"></div>
                <div class="wrap" style="align-items:center;text-align:center">
                  <div class="tag">Built for Interactive Ad Creative Scaling</div>
                  <h1>Playable Ad <span>Studio</span></h1>
                  <p class="lead" style="text-align:center">Generate → RL Balance → Export Playable &amp; 9:16 Video → Measure IPM/ROAS → Feed Bayesian Winners Back to RAG</p>
                  <div class="chips" style="justify-content:center">
                    <div class="chip ok">github.com/Phaldors/playable-ad-studio</div>
                    <div class="chip">800+ Automated Tests</div>
                    <div class="chip">CI Green ✓</div>
                  </div>
                </div></body></html>""",
                work / "07_outro.png",
            )
            seg7 = _still_clip(c7_png, work / "seg7.mp4", 4.5)
            br.close()

        # Concat all segments + mux procedural Royal Harp soundtrack
        segs = [seg1, seg2, seg3, seg4, seg5, seg6, seg7]
        concat_txt = work / "concat.txt"
        concat_txt.write_text("".join(f"file '{s}'\n" for s in segs), encoding="utf-8")
        silent_mp4 = work / "silent.mp4"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(silent_mp4)],
            check=True,
        )
        wav_p = videogen.synth_theme_wav(work / "soundtrack.wav", theme="royal_harp", duration_sec=48.0, sr=44100)
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-i", str(silent_mp4), "-i", str(wav_p),
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                str(OUT_MP4),
            ],
            check=True,
        )
        mb = OUT_MP4.stat().st_size / (1024 * 1024)
        print(f"SHOWCASE READY: {OUT_MP4} ({mb:.2f} MB, {time.time() - t0:.1f}s)")
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

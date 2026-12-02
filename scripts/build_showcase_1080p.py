"""Build a complete 10-card 1080p (1920x1080, 30fps, H.264 + AAC) showcase video for Playable Ad Studio.

Tells the full story of the project from brief -> LangGraph orchestrator -> 15 templates & 17 Chrome gates
-> Local FLUX.2 AI Studio & 7 reactive AI mascots -> 4 live Flagship gameplay demos -> Live Tweaker &
6-Network Export & 9:16 Video Ads -> SQL Star Schema + Live MMP CSV + Bayesian A/B -> Hybrid RRF RAG + 4-Game RL.

Output:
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
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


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
.wrap{position:relative;z-index:2;width:100%;height:100%;padding:64px 92px;display:flex;flex-direction:column;justify-content:center}
.tag{display:inline-flex;align-items:center;gap:10px;padding:9px 20px;border-radius:99px;background:rgba(59,130,246,.16);border:1.5px solid rgba(96,165,250,.45);color:#93c5fd;font-size:21px;font-weight:700;letter-spacing:.3px;width:fit-content;margin-bottom:22px}
h1{font-size:84px;font-weight:900;letter-spacing:-2px;line-height:1.05;margin-bottom:22px}
h1 span,h2 span{background:linear-gradient(90deg,#60a5fa,#a78bfa,#facc15);-webkit-background-clip:text;-webkit-text-fill-color:transparent}
h2{font-size:50px;font-weight:800;letter-spacing:-1px;line-height:1.12;margin-bottom:16px}
p.lead{font-size:28px;color:#cbd5e1;line-height:1.42;max-width:1120px}
.chips{display:flex;gap:14px;flex-wrap:wrap;margin-top:34px}
.chip{padding:13px 22px;border-radius:14px;background:rgba(30,41,59,.85);border:1.5px solid rgba(148,163,184,.28);font-size:22px;font-weight:700;color:#e2e8f0}
.chip.ok{background:rgba(34,197,94,.14);border-color:rgba(74,222,128,.45);color:#86efac}
.left{max-width:960px}
ul.pts{list-style:none;margin-top:26px;display:flex;flex-direction:column;gap:16px}
ul.pts li{font-size:25px;color:#e2e8f0;padding:16px 22px;border-radius:15px;background:rgba(17,24,39,.78);border:1px solid rgba(148,163,184,.22);line-height:1.35}
ul.pts li b{color:#60a5fa}
.pframe{position:absolute;width:524px;height:914px;border-radius:36px;border:5px solid #e6b84c;background:#000;box-shadow:0 24px 70px rgba(0,0,0,.65)}
.shot{border-radius:18px;border:2px solid rgba(148,163,184,.3);box-shadow:0 22px 60px rgba(0,0,0,.55);display:block}
.pipe{display:grid;grid-template-columns:repeat(4,1fr);gap:18px;margin-top:30px}
.pbox{padding:22px;border-radius:18px;background:rgba(17,24,39,.85);border:1.5px solid rgba(96,165,250,.32)}
.pbox small{display:block;font-size:16px;font-weight:800;color:#60a5fa;text-transform:uppercase;letter-spacing:.8px;margin-bottom:8px}
.pbox b{display:block;font-size:24px;color:#fff;margin-bottom:8px}
.pbox p{font-size:19px;color:#94a3b8;line-height:1.35}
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
            c1 = _render_card_png(
                br,
                f"""<!doctype html><html><head>{BASE_STYLE}</head><body><div class="glow g1"></div><div class="glow g2"></div>
                <div class="wrap">
                  <div class="tag">⚡ 100% Local AI · Zero Cloud Calls · Open Source</div>
                  <h1>Playable Ad <span>Studio</span></h1>
                  <p class="lead">End-to-end AI pipeline that turns a game brief into gate-verified interactive HTML5 playable ads, social 9:16 MP4 video ads, and RL-balanced levels.</p>
                  <div class="chips">
                    <div class="chip ok">15 Gate-Tested Games</div>
                    <div class="chip">Local FLUX.2 2D Art + 7 AI Mascots</div>
                    <div class="chip">4-Game RL Q-Learning</div>
                    <div class="chip">6-Network Ad Export</div>
                    <div class="chip">SQL + Bayesian UA → RAG</div>
                  </div>
                </div></body></html>""",
                work / "01_intro.png",
            )
            seg1 = _still_clip(c1, work / "seg1.mp4", 4.5)

            # 2. Architecture & Key Engineering Decision Card (5.5s)
            c2 = _render_card_png(
                br,
                f"""<!doctype html><html><head>{BASE_STYLE}</head><body><div class="glow g1"></div><div class="glow g2"></div>
                <div class="wrap">
                  <div class="tag">1 · System Architecture &amp; Key Design Decision</div>
                  <h2>The LLM Never Writes Raw Game Code — <span>20/20</span> Validated Configs</h2>
                  <p class="lead">Raw LLM codegen passed strict contrast gates only 2/10 times. Instead, LangGraph + local <b>gemma4:26b</b> fills a strict Pydantic config for 15 gate-tested templates, with automatic repair &amp; WCAG contrast auto-fix.</p>
                  <div class="pipe">
                    <div class="pbox"><small>Stage 1 · Orchestrate</small><b>Brief + Hybrid RAG</b><p>LangGraph + gemma4:26b injects past winners and validates config (≤2 repairs).</p></div>
                    <div class="pbox"><small>Stage 2 · Render &amp; Gate</small><b>17 Chrome Gates</b><p>Single-file offline HTML5 tested in real Chrome for size, contrast, CTA, MRAID &amp; playability.</p></div>
                    <div class="pbox"><small>Stage 3 · Evaluate</small><b>VLM Judge + RL Sim</b><p>qwen3-vl:32b flags hook mismatches; Q-Learning checks win &amp; near-miss balance.</p></div>
                    <div class="pbox"><small>Stage 4 · Ship &amp; Learn</small><b>HITL → Export → RAG</b><p>Human sign-off, 6-network export, 9:16 MP4, and Bayesian UA winners back to RAG.</p></div>
                  </div>
                </div></body></html>""",
                work / "02_arch.png",
            )
            seg2 = _still_clip(c2, work / "seg2.mp4", 5.5)

            # 3. 15 Gate-Tested Games & Quality Gates Card (5.5s)
            games_b64 = _b64_img(ROOT / "docs/img/games.jpg")
            c3 = _render_card_png(
                br,
                f"""<!doctype html><html><head>{BASE_STYLE}</head><body><div class="glow g1"></div><div class="glow g2"></div>
                <div class="wrap" style="padding:48px 72px"><div style="display:grid;grid-template-columns:1.05fr 0.95fr;gap:44px;align-items:center">
                  <div>
                    <div class="tag">2 · Breadth &amp; Reliability — 15 Templates</div>
                    <h2>15 Playable Genres · <span>21</span> Chrome Quality Checks</h2>
                    <ul class="pts">
                      <li><b>17 Blocking Gates</b>: file size, zero external calls, MRAID CTA, WCAG contrast, touch drag &amp; playability</li>
                      <li><b>4 Languages (EN/TR/ES/DE)</b>: full in-game localization &amp; brand-kit color contrast auto-fix</li>
                      <li><b>Viewability &amp; Haptics</b>: pauses timers/audio off-screen per Unity/MRAID spec</li>
                      <li><b>800+ Automated Tests</b>: every game exercised in headless Chrome with CI green</li>
                    </ul>
                  </div>
                  <div><img class="shot" src="{games_b64}" style="max-height:920px;width:100%;object-fit:contain"></div>
                </div></div></body></html>""",
                work / "03_games.png",
            )
            seg3 = _still_clip(c3, work / "seg3.mp4", 5.5)

            # 4. Local FLUX.2 AI Studio & 7 Reactive AI Mascots Card (6.0s)
            ai_b64 = _b64_img(ROOT / "docs/img/studio_ai_assets.jpg")
            mas_b64 = _b64_img(ROOT / "docs/img/mascots.png")
            c4 = _render_card_png(
                br,
                f"""<!doctype html><html><head>{BASE_STYLE}</head><body><div class="glow g1"></div><div class="glow g2"></div>
                <div class="wrap" style="justify-content:flex-start;padding-top:46px">
                  <div class="tag" style="margin-bottom:14px">3 · Local Multimodal AI — FLUX.2-klein-base-4B</div>
                  <h2 style="font-size:44px;margin-bottom:20px">Custom 2D Painterly Art Studio &amp; 7 Reactive AI Mascots (Idle · Happy · Sad)</h2>
                  <div style="display:grid;grid-template-columns:1fr 1fr;gap:30px;align-items:center">
                    <div><img class="shot" src="{ai_b64}" style="width:100%"><p style="margin-top:12px;font-size:21px;color:#94a3b8;text-align:center"><b style="color:#fff">Local FLUX.2 AI Studio</b> · Alpha-edge &amp; WCAG contrast gated</p></div>
                    <div><img class="shot" src="{mas_b64}" style="width:100%"><p style="margin-top:12px;font-size:21px;color:#94a3b8;text-align:center"><b style="color:#fff">7 Built-in 2D AI Mascots</b> · Royal, Jelly &amp; Chunky finishes</p></div>
                  </div>
                </div></body></html>""",
                work / "04_ai.png",
            )
            seg4 = _still_clip(c4, work / "seg4.mp4", 6.0)

            # 5. Live Gameplay: Match-3 Flagship (8.5s)
            bg5 = _render_card_png(
                br,
                f"""<!doctype html><html><head>{BASE_STYLE}</head><body><div class="glow g1"></div><div class="glow g2"></div>
                <div class="wrap"><div class="left">
                  <div class="tag">4 · Live Flagship Gameplay — Match-3</div>
                  <h2>Gem Rush <span>Flagship</span></h2>
                  <p class="lead">Single-file offline HTML5 playable ad with custom local FLUX.2 2D gems, 4 AI boosters &amp; reactive fox mascot.</p>
                  <ul class="pts">
                    <li><b>Opening 4-Match Rocket</b> &amp; 5 Booster Combos (Laser + Shockwave VFX)</li>
                    <li><b>2-HP Wooden Crates</b>, Ice Blockers &amp; Fly-to-HUD Particle Feedback</li>
                    <li><b>RL Q-Learning Balanced</b> + 4 Procedural Music Themes (Royal Harp)</li>
                  </ul>
                </div></div>
                <div class="pframe" style="left:1218px;top:83px"></div></body></html>""",
                work / "05_m3_bg.png",
            )
            m3_phone = _record_phone_clip(br, ROOT / "runs/gem-rush-demo-v2-4915a7/variants/v00.html", work, work / "m3_phone.mp4", duration=8.5)
            seg5 = _composite_single_phone(bg5, m3_phone, work / "seg5.mp4")

            # 6. Dual Live Gameplay: Block Blast + Magic Sort (8.0s)
            bg6 = _render_card_png(
                br,
                f"""<!doctype html><html><head>{BASE_STYLE}</head><body><div class="glow g1"></div><div class="glow g2"></div>
                <div class="wrap" style="justify-content:flex-start;padding-top:40px;align-items:center;text-align:center">
                  <div class="tag" style="margin-bottom:14px">5 · Multi-Genre Flagship Lineup — Live Automated Gameplay</div>
                  <h2 style="font-size:44px;margin-bottom:0">Block Blast Flagship &nbsp;·&nbsp; Magic Sort Flagship (AI Owl Mascot)</h2>
                </div>
                <div class="pframe" style="left:330px;top:185px;width:480px;height:838px"></div>
                <div class="pframe" style="left:1110px;top:185px;width:480px;height:838px"></div></body></html>""",
                work / "06_dual_bg.png",
            )
            bb_phone = _record_phone_clip(br, ROOT / "runs/block-blast-flagship-584a65/variants/v00.html", work, work / "bb_phone.mp4", duration=8.0)
            bs_phone = _record_phone_clip(br, ROOT / "runs/magic-sort-flagship-1bef75/variants/v00.html", work, work / "bs_phone.mp4", duration=8.0)
            seg6 = _composite_dual_phones(bg6, bb_phone, bs_phone, work / "seg6.mp4")

            # 7. Live Gameplay: Cozy Bakery Merge (7.0s)
            bg7 = _render_card_png(
                br,
                f"""<!doctype html><html><head>{BASE_STYLE}</head><body><div class="glow g1"></div><div class="glow g2"></div>
                <div class="wrap"><div class="left">
                  <div class="tag">6 · Live Flagship Gameplay — Merge Up</div>
                  <h2>Cozy Bakery <span>Merge</span></h2>
                  <p class="lead">Hand-painted FLUX.2 2D pastries &amp; sunlit bakery village rendered into a responsive merge puzzle ad.</p>
                  <ul class="pts">
                    <li><b>Visual Progress HUD</b> with Low-Move Red Pulse &amp; Sad Mascot Tension</li>
                    <li><b>Merge Shockwaves</b> &amp; Fly-to-HUD Tier Badges on Every Upgrade</li>
                    <li><b>RL Q-Learning Simulator</b> verifies win rate &amp; 1-merge-away tension</li>
                  </ul>
                </div></div>
                <div class="pframe" style="left:1218px;top:83px"></div></body></html>""",
                work / "07_mu_bg.png",
            )
            mu_phone = _record_phone_clip(br, ROOT / "runs/cozy-bakery-merge-b5aa6f/variants/v00.html", work, work / "mu_phone.mp4", duration=7.0)
            seg7 = _composite_single_phone(bg7, mu_phone, work / "seg7.mp4")

            # 8. Live Tweaker + 6-Network Ad Export + 9:16 Video Ads Card (6.0s)
            tw_b64 = _b64_img(ROOT / "docs/img/studio_tweaker.jpg")
            runs_b64 = _b64_img(ROOT / "docs/img/studio_dark_runs.jpg")
            c8 = _render_card_png(
                br,
                f"""<!doctype html><html><head>{BASE_STYLE}</head><body><div class="glow g1"></div><div class="glow g2"></div>
                <div class="wrap" style="justify-content:flex-start;padding-top:46px">
                  <div class="tag" style="margin-bottom:14px">7 · No-Code Tweaking &amp; Multi-Channel Ad Distribution</div>
                  <h2 style="font-size:44px;margin-bottom:20px">&lt;50 ms Live Tweaker · 6 Ad Networks · 9:16 H.264+AAC Video Ads</h2>
                  <div style="display:grid;grid-template-columns:1fr 1fr;gap:30px;align-items:start">
                    <div><img class="shot" src="{tw_b64}" style="width:100%"><p style="margin-top:12px;font-size:21px;color:#94a3b8;text-align:center"><b style="color:#fff">Live Polish Tweaker</b> · Swap AI packs, mascots, music &amp; difficulty</p></div>
                    <div><img class="shot" src="{runs_b64}" style="width:100%"><p style="margin-top:12px;font-size:21px;color:#94a3b8;text-align:center"><b style="color:#fff">6-Network Export &amp; Video Ad</b> · AppLovin, Unity, Meta, TikTok, Google</p></div>
                  </div>
                </div></body></html>""",
                work / "08_dist.png",
            )
            seg8 = _still_clip(c8, work / "seg8.mp4", 6.0)

            # 9. Closed-Loop Data & AI Engineering Card (6.5s)
            ana_b64 = _b64_img(ROOT / "docs/img/studio_analytics_rl.jpg")
            c9 = _render_card_png(
                br,
                f"""<!doctype html><html><head>{BASE_STYLE}</head><body><div class="glow g1"></div><div class="glow g2"></div>
                <div class="wrap" style="justify-content:flex-start;padding-top:44px;align-items:center">
                  <div class="tag" style="margin-bottom:14px">8 · Closed-Loop Data &amp; AI Engineering</div>
                  <h2 style="font-size:44px;margin-bottom:20px;text-align:center">SQL Star Schema · Live MMP CSV · Bayesian A/B → Hybrid RRF RAG · 4-Game RL</h2>
                  <img class="shot" src="{ana_b64}" style="height:750px;width:auto">
                </div></body></html>""",
                work / "09_ana.png",
            )
            seg9 = _still_clip(c9, work / "seg9.mp4", 6.5)

            # 10. Outro Card (4.5s)
            c10 = _render_card_png(
                br,
                f"""<!doctype html><html><head>{BASE_STYLE}</head><body><div class="glow g1"></div><div class="glow g2"></div>
                <div class="wrap" style="align-items:center;text-align:center">
                  <div class="tag">Built for Interactive Ad Creative Scaling</div>
                  <h1>Playable Ad <span>Studio</span></h1>
                  <p class="lead" style="text-align:center">Generate → RL Balance → Export Playable &amp; 9:16 Video → Measure IPM/ROAS → Feed Bayesian Winners Back to RAG</p>
                  <div class="chips" style="justify-content:center">
                    <div class="chip ok">github.com/Phaldors/playable-ad-studio</div>
                    <div class="chip">15 Games · 17 Chrome Gates</div>
                    <div class="chip">800+ Tests · CI Green ✓</div>
                  </div>
                </div></body></html>""",
                work / "10_outro.png",
            )
            seg10 = _still_clip(c10, work / "seg10.mp4", 4.5)
            br.close()

        segs = [seg1, seg2, seg3, seg4, seg5, seg6, seg7, seg8, seg9, seg10]
        concat_txt = work / "concat.txt"
        concat_txt.write_text("".join(f"file '{s}'\n" for s in segs), encoding="utf-8")
        silent_mp4 = work / "silent.mp4"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(silent_mp4)],
            check=True,
        )
        wav_p = videogen.synth_theme_wav(work / "soundtrack.wav", theme="royal_harp", duration_sec=65.0, sr=44100)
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

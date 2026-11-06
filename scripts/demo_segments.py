"""Live-recorded segments of the demo video (used by scripts/demo_video.py).

Phases that wait on the local LLM are recorded in real time and sped up afterwards (time marks -> ffmpeg trim + setpts), so the
video shows the real thing without minutes of waiting. Pass `--run <runs/name>` to reuse an existing run instead of generating live.
"""
from __future__ import annotations

import copy
import json
import random
import subprocess
import time
from pathlib import Path

FONT = "/System/Library/Fonts/Helvetica.ttc"
BASE = "http://localhost:8767"
W, H = 1280, 720


def ff(*a):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


def esc(t: str) -> str:
    return t.replace("\\", "\\\\").replace(":", "\\:").replace("'", "’").replace("%", "\\%")


def phases_to_mp4(webm: Path, out: Path, phases, caption: str | None = None, phone: bool = False):
    """phases: [(t0, t1, speed)] in recorded seconds; trimmed, sped up and concatenated into one mp4. phone: portrait capture on blurred backdrop."""
    parts, labels = [], []
    for i, (t0, t1, sp) in enumerate(phases):
        parts.append(f"[0:v]trim={t0}:{t1},setpts=(PTS-STARTPTS)/{sp},fps=30[p{i}]")
        labels.append(f"[p{i}]")
    chain = ";".join(parts) + f";{''.join(labels)}concat=n={len(phases)}:v=1:a=0[cat]"
    if phone:
        chain += (f";[cat]split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:5,eq=brightness=-0.3[bg];"
                  f"[b]scale=-2:{H - 40}[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2[cat2]")
    else:
        chain += ";[cat]null[cat2]"
    sig = f"drawtext=fontfile={FONT}:text='Yusuf Arda Ku\u015f \u00b7 Playable Ad Studio':fontcolor=white@0.8:fontsize=20:x=w-text_w-24:y=18:shadowcolor=black@0.5:shadowx=1:shadowy=1"
    if caption:
        chain += (f";[cat2]drawtext=fontfile={FONT}:text='{esc(caption)}':fontcolor=white:fontsize=30:box=1:boxcolor=0x0a1022@0.85:boxborderw=16:"
                  f"x=(w-text_w)/2:y=h-70,{sig}[outv]")
    else:
        chain += f";[cat2]{sig}[outv]"
    ff("-i", webm, "-filter_complex", chain, "-map", "[outv]", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", out)


class Marks:
    def __init__(self):
        self.t0 = time.time()
        self.m = {}

    def __call__(self, label):
        self.m[label] = time.time() - self.t0


def live_generate(b, record, caption):
    """Fill the brief in the real studio and generate; returns (webm, marks, run_id)."""
    marks = Marks()
    out = {}

    def fn(pg):
        marks.t0 = time.time()
        pg.goto(BASE + "/?lang=en")
        pg.wait_for_selector("#module option >> nth=1", state="attached")
        pg.wait_for_timeout(800)
        marks("form_start")
        caption(pg, "1. Describe the game in a brief", 2.2)
        pg.select_option("#module", "match3")
        pg.wait_for_timeout(500)
        pg.select_option("#vstyle", "candy")
        pg.wait_for_timeout(400)
        for k, v in (("game_name", "Gem Crush"), ("genre", "match-3 puzzle"), ("audience", "adults"), ("tone", "sparkly, exciting"), ("cta_text", "PLAY FREE")):
            pg.fill("#" + k, "")
            pg.type("#" + k, v, delay=45)
        caption(pg, "2. The mechanic is a locked, gate-tested template. The LLM fills theme, texts and difficulty.", 3.2)
        pg.fill("#max_variants", "4") if pg.query_selector("#max_variants") else None
        marks("click_go")
        pg.click("#go")
        caption(pg, "3. The local LLM writes a config, repairs it, and the studio renders and tests every variant", 0)
        marks("gen_start")
        pg.wait_for_selector("#lbox.done", timeout=20 * 60 * 1000)
        marks("gen_end")
        caption(pg, "Ready: variants rendered and checked by the gates", 3.0)
        marks("end")
        out["run"] = pg.evaluate("fetch('/api/jobs').then(r => r.json()).then(j => (Array.isArray(j) ? j : j.jobs || [])[0].run_id)")

    webm = record(b, "generate", fn)
    return webm, marks, out["run"]


def build(b, record, to_mp4, caption, ROOT, argv):
    from studio.example import EXAMPLES
    from studio.config import validate_config
    from studio.render import render_html
    SEG, RAW = ROOT / "demo" / "segments", ROOT / "demo" / "raw"
    order = ["c00_title", "c01_problem", "c02_pipeline"]
    run_id = None
    if "--run" in argv:
        run_id = Path(argv[argv.index("--run") + 1]).name
    else:
        webm, m, run_id = live_generate(b, record, caption)
        mm = m.m
        phases = [(mm["form_start"], mm["click_go"] + 1.0, 1.0), (mm["click_go"] + 1.0, mm["gen_end"], 14.0), (mm["gen_end"], mm["end"], 1.0)]
        phases_to_mp4(webm, SEG / "s10_generate.mp4", phases)
        order.append("s10_generate")
    run = ROOT / "runs" / run_id
    man = json.loads((run / "manifest.json").read_text())
    vid = next(v["id"] for v in man["variants"] if v.get("ok"))
    print("using run", run_id, "variant", vid)

    # --- play the generated Match-3 with a bot (phone portrait) ---
    def play_match3(pg):
        pg.goto((run / "variants" / f"{vid}.html").as_uri())
        pg.wait_for_timeout(1200)
        N = 5
        def runs(bd):
            cells = set()
            for r in range(N):
                for c in range(N - 2):
                    if bd[r][c] == bd[r][c + 1] == bd[r][c + 2]: cells |= {(r, c), (r, c + 1), (r, c + 2)}
            for c in range(N):
                for r in range(N - 2):
                    if bd[r][c] == bd[r + 1][c] == bd[r + 2][c]: cells |= {(r, c), (r + 1, c), (r + 2, c)}
            return cells
        for _ in range(9):
            if pg.evaluate("document.body.classList.contains('ended')") or pg.evaluate("__ad.moves()") <= 0:
                break
            bd = pg.evaluate("__ad.kinds()"); bst = {(x["r"], x["c"]) for x in pg.evaluate("__ad.boosters()")}
            best = None
            for r in range(N):
                for c in range(N):
                    for dr, dc in ((0, 1), (1, 0)):
                        r2, c2 = r + dr, c + dc
                        if r2 >= N or c2 >= N: continue
                        b2 = copy.deepcopy(bd); b2[r][c], b2[r2][c2] = b2[r2][c2], b2[r][c]
                        n = len(runs(b2)) + (8 if ((r, c) in bst or (r2, c2) in bst) else 0) + 3 * (pg.evaluate(f"__ad.iceAt({r},{c})") + pg.evaluate(f"__ad.iceAt({r2},{c2})"))
                        if (n and (best is None or n > best[0])): best = (n, (r, c), (r2, c2))
            if not best: break
            for rc in (best[1], best[2]):
                q = pg.evaluate(f"__ad.rect({rc[0]},{rc[1]})")
                pg.mouse.move(q["x"], q["y"], steps=8); pg.wait_for_timeout(250); pg.mouse.click(q["x"], q["y"]); pg.wait_for_timeout(350)
            pg.wait_for_timeout(1700)
        pg.wait_for_timeout(1500)

    webm = record(b, "play", play_match3, viewport=(390, 844))
    phases_to_mp4(webm, SEG / "s20_play.mp4", [(0.5, 60.0, 1.0)], caption="Every variant is a real, playable game (boosters, ice, lose screen)", phone=True)
    order.append("s20_play")

    # --- review UI: gates, revise, apply ---
    marks = Marks()
    def review(pg):
        marks.t0 = time.time()
        pg.goto(f"{BASE}/review?run={run_id}")
        pg.wait_for_timeout(2500)
        marks("review_start")
        caption(pg, "Human review: gate results and judge warnings sit next to each variant", 4.0)
        pg.mouse.wheel(0, 500); pg.wait_for_timeout(1500); pg.mouse.wheel(0, -500)
        pg.wait_for_timeout(800)
        caption(pg, "Reviewer picks Revise and asks for a change in plain words", 2.0)
        pg.check(f"input[name='d-{vid}'][value='revize']")
        pg.wait_for_timeout(700)
        pg.type(f"#r-{vid}", "make the colors warmer and remove the circle in the background", delay=40)
        pg.wait_for_timeout(600)
        pg.click("button:has-text('Save')")
        pg.wait_for_timeout(1500)
        marks("apply")
        caption(pg, "The LLM edits only the config; the new variant must pass all gates again", 0)
        pg.click("#revgo")
        pg.wait_for_function("document.getElementById('revmsg') && /done|ready|new variant|created/i.test(document.getElementById('revmsg').textContent) || !document.getElementById('revgo') || document.getElementById('revgo').disabled === false && document.getElementById('revload').style.display === 'none'", timeout=15 * 60 * 1000)
        marks("applied")
        pg.wait_for_timeout(1500)
        caption(pg, "A new variant appears, with the request and the diff recorded", 3.0)
        marks("end")

    webm = record(b, "review", review)
    mm = marks.m
    phases_to_mp4(webm, SEG / "s30_review.mp4", [(mm["review_start"], mm["apply"] + 1.0, 1.0), (mm["apply"] + 1.0, mm["applied"], 8.0), (mm["applied"], mm["end"], 1.0)])
    order.append("s30_review")

    # --- games montage ---
    order.append("c03_games")
    clips = [("tap_score", "Tap & pop: bombs cost lives, golden targets"), ("runner", "Runner: coins, flying obstacles, double jump"),
             ("tap_away", "Parking Jam: cars slide out the way they face"), ("catch", "Catch: lives and golden stars")]
    for mod, cap in clips:
        raw = copy.deepcopy(EXAMPLES[mod]); cfg, e = validate_config(raw); assert not e, e
        f = RAW / f"clip_{mod}.html"; f.write_text(render_html(cfg))

        def play(pg, mod=mod, f=f):
            pg.goto(f.as_uri()); pg.wait_for_timeout(900)
            end = time.time() + 7.5
            while time.time() < end:
                if mod == "tap_score":
                    pg.evaluate("(() => { const t = document.querySelector('.target:not(.pop):not(.bomb)'); if (t) t.click(); })()")
                    pg.wait_for_timeout(420)
                elif mod == "runner":
                    pg.evaluate("document.dispatchEvent(new PointerEvent('pointerdown', {bubbles: true}))"); pg.wait_for_timeout(1100)
                elif mod == "tap_away":
                    g = pg.evaluate("__ad.grid()")
                    for r in range(len(g)):
                        for c in range(len(g[0])):
                            if g[r][c] >= 0 and pg.evaluate(f"__ad.free({r},{c})"):
                                pg.evaluate(f"__ad.tap({r},{c})"); pg.wait_for_timeout(450); break
                        else:
                            continue
                        break
                    else:
                        pg.wait_for_timeout(400)
                elif mod == "catch":
                    pg.evaluate("document.getElementById('field').dispatchEvent(new PointerEvent('pointerdown', {clientX: 195, clientY: 400, bubbles: true}))")
                    it = pg.evaluate("__ad.items().filter(i => !i.bad).sort((a, b) => b.y - a.y)[0]")
                    if it: pg.evaluate(f"__ad.setX({it['x']})")
                    pg.wait_for_timeout(120)

        webm = record(b, f"clip_{mod}", play, viewport=(390, 844))
        phases_to_mp4(webm, SEG / f"s40_{mod}.mp4", [(0.4, 8.4, 1.0)], caption=cap, phone=True)
        order.append(f"s40_{mod}")

    order += ["c04_measure", "c05_limits", "c06_outro"]
    return order

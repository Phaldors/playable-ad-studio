"""Live-recorded segments of the demo video (used by scripts/demo_video.py).

Everything here is a real run: the studio UI is driven with Playwright, the local LLM really generates, the games are really played by bots.
Phases that wait on the LLM are recorded in real time and sped up afterwards (time marks -> ffmpeg trim + setpts); the video labels them.
"""
from __future__ import annotations

import copy
import json
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

FONT = "/System/Library/Fonts/Helvetica.ttc"
BASE = "http://localhost:8767"
W, H = 1280, 720
PY = sys.executable
RAW_DIR = Path(__file__).resolve().parent.parent / "demo" / "raw"
SIG = "Yusuf Arda Kuş · Playable Ad Studio"
REVISE_PROMPTS = [
    "Make it a warm sunset orange and remove the circles in the background.",
    "Change the whole color scheme to warm sunset orange and red tones and remove the decorations in the background.",
    "Use warm orange colors everywhere and a minimal background without circles.",
]


def ff(*a):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


def esc(t: str) -> str:
    return t.replace("\\", "\\\\").replace(":", "\\:").replace("'", "’").replace("%", "\\%")


def api(path: str):
    return json.loads(urllib.request.urlopen(BASE + path, timeout=30).read())


def overlay_png(caption: str | None, out: Path):
    """The system ffmpeg has no drawtext filter, so caption bar + signature are drawn with Pillow into one transparent frame-sized PNG and overlaid."""
    from PIL import Image, ImageDraw, ImageFont
    def font(sz):
        for fp in (FONT, "/System/Library/Fonts/Supplemental/Arial.ttf", "/Library/Fonts/Arial.ttf"):
            try:
                return ImageFont.truetype(fp, sz)
            except Exception:
                continue
        return ImageFont.load_default()
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f = font(17); tw = d.textlength(SIG, font=f)                      # signature: bottom-right, below the caption bar (top-right collides with the studio's status chips)
    d.text((W - tw - 19, H - 25), SIG, font=f, fill=(0, 0, 0, 150)); d.text((W - tw - 20, H - 26), SIG, font=f, fill=(255, 255, 255, 220))
    if caption:
        f2 = font(30); words, lines, cur = caption.split(), [], ""
        for w_ in words:                                   # wrap to 80% of the frame width
            t = (cur + " " + w_).strip()
            if d.textlength(t, font=f2) > W * 0.8 and cur:
                lines.append(cur); cur = w_
            else:
                cur = t
        lines.append(cur)
        lh = 40; bw = max(d.textlength(l, font=f2) for l in lines) + 36; bh = lh * len(lines) + 24
        x0, y0 = (W - bw) / 2, H - 40 - bh
        d.rounded_rectangle((x0, y0, x0 + bw, y0 + bh), radius=14, fill=(10, 16, 34, 225))
        for i, l in enumerate(lines):
            d.text((W / 2 - d.textlength(l, font=f2) / 2, y0 + 12 + i * lh), l, font=f2, fill=(255, 255, 255, 255))
    im.save(out)


def phases_to_mp4(webm: Path, out: Path, phases, caption: str | None = None, phone: bool = False, label: str | None = None):
    """phases: [(t0, t1, speed)] in recorded seconds -> trimmed, sped up, concatenated mp4 with caption + signature overlay."""
    parts, labels = [], []
    for i, (t0, t1, sp) in enumerate(phases):
        parts.append(f"[0:v]trim={t0}:{t1},setpts=(PTS-STARTPTS)/{sp},fps=30[p{i}]")
        labels.append(f"[p{i}]")
    chain = ";".join(parts) + f";{''.join(labels)}concat=n={len(phases)}:v=1:a=0[cat]"
    if phone:
        chain += (f";[cat]split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:5,eq=brightness=-0.3[bg];"
                  f"[b]scale=-2:{H - 40}[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2[cat2]")
    else:
        chain += f";[cat]scale={W}:{H}[cat2]"
    ov = out.with_suffix(".overlay.png"); overlay_png(caption, ov)
    chain += ";[cat2][1:v]overlay=0:0[outv]"
    ff("-i", webm, "-i", ov, "-filter_complex", chain, "-map", "[outv]", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", out)
    ov.unlink(missing_ok=True)


class Marks:
    def __init__(self):
        self.t0 = time.time()
        self.m = {}

    def __call__(self, label):
        self.m[label] = time.time() - self.t0


def speed_tag(page, text):
    page.evaluate("""(t) => { let e = document.getElementById('__spd'); if (!e) { e = document.createElement('div'); e.id = '__spd';
      e.style.cssText = 'position:fixed;right:24px;top:56px;z-index:2147483647;background:#ffb703;color:#3b2a00;font:800 22px/1 -apple-system,Helvetica,Arial,sans-serif;padding:8px 14px;border-radius:99px;box-shadow:0 3px 0 #b86f00';
      document.body.appendChild(e); } e.textContent = t; e.style.display = t ? 'block' : 'none'; }""", text)


def live_generate(b, record, caption):
    """Fill the brief in the real studio and generate; returns (webm, marks, run_id)."""
    marks, out = Marks(), {}
    pack_id = (Path.home() / "pa_lora" / "gems_pack_id.txt").read_text().strip()

    def fn(pg):
        marks.t0 = time.time()
        pg.goto(BASE + "/?lang=en")
        pg.wait_for_selector("#module option >> nth=1", state="attached")
        pg.wait_for_timeout(900)
        marks("form_start")
        caption(pg, "1. Write a brief for a fictional game", 2.4)
        pg.click("#mgrid button[data-m='match3']")
        pg.wait_for_timeout(500)
        for k, v in (("game_name", "Gleamberry Match"), ("genre", "match-3 puzzle"), ("audience", "adults"), ("tone", "sparkly, exciting")):
            pg.fill("#" + k, "")
            pg.type("#" + k, v, delay=40)
        pg.fill("#cta_text", "PLAY FREE")
        caption(pg, "2. Lock the mechanic: a gate-tested template. The LLM only fills theme, texts and difficulty.", 3.4)
        pg.select_option("#vstyle", "candy")
        pg.wait_for_timeout(500)
        pg.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)")
        pg.select_option("#preferred_style", "jelly")
        pg.select_option("#asset_pack", pack_id)
        pg.evaluate("document.getElementById('asset_pack').scrollIntoView({block: 'center'})")
        caption(pg, "3. Pick a style and an artist asset pack (painted gem tiles)", 3.0)
        if pg.query_selector("#max_variants"):
            pg.fill("#max_variants", "4")
        pg.evaluate("document.getElementById('go').scrollIntoView({block: 'center'})")
        pg.wait_for_timeout(600)
        marks("click_go")
        pg.click("#go")
        caption(pg, "4. The local LLM writes a config, repairs it, then every variant is rendered and gate-checked", 0)
        speed_tag(pg, "14×")
        marks("gen_start")
        pg.wait_for_selector("#lbox.done, #lbox.fail", timeout=25 * 60 * 1000)
        if pg.query_selector("#lbox.fail"):
            raise RuntimeError("generation failed in the studio")
        speed_tag(pg, "")
        marks("gen_end")
        caption(pg, "Ready: 4 variants rendered and checked by the gates", 3.2)
        marks("end")
        jobs = api("/api/jobs")
        jobs = jobs if isinstance(jobs, list) else jobs.get("jobs", [])
        done = [j for j in jobs if j.get("status") == "done" and (j.get("brief") or {}).get("game_name") == "Gleamberry Match"]
        out["run"] = sorted(done, key=lambda j: j.get("created", 0))[-1]["run_id"]

    webm = record(b, "generate", fn)
    (RAW_DIR / "marks_generate.json").write_text(json.dumps({"marks": marks.m, "run": out["run"]}))
    return webm, marks, out["run"]


def preflight_revision(run_dir: Path, vid: str) -> str:
    """Try the revision prompts on a COPY of the run (not recorded) with the real LLM; return the first prompt whose result visibly changes the palette."""
    for pr in REVISE_PROMPTS:
        tmp = run_dir.parent / (run_dir.name + "-pre")
        shutil.rmtree(tmp, ignore_errors=True)
        shutil.copytree(run_dir, tmp)
        (tmp / "decisions.jsonl").write_text(json.dumps({"variant": vid, "decision": "revize", "note": "", "revise_request": pr, "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}) + "\n")
        r = subprocess.run([PY, "-m", "studio.revise", str(tmp), "--no-prepare"], cwd=run_dir.parent.parent, capture_output=True, text=True, timeout=1500)
        man = json.loads((tmp / "manifest.json").read_text())
        new = [v for v in man["variants"] if v.get("parent") == vid]
        diff = (new[-1].get("diff") or {}) if new else {}
        print("preflight:", pr[:50], "->", list(diff)[:8], flush=True)
        shutil.rmtree(tmp, ignore_errors=True)
        if any(k.startswith("theme.bg") or k == "theme.bg" for k in diff) and any(k.startswith("decor") for k in diff):
            return pr
    return REVISE_PROMPTS[0]


def _runs(bd, N=5):
    cells = set()
    for r in range(N):
        for c in range(N - 2):
            if bd[r][c] == bd[r][c + 1] == bd[r][c + 2]: cells |= {(r, c), (r, c + 1), (r, c + 2)}
    for c in range(N):
        for r in range(N - 2):
            if bd[r][c] == bd[r + 1][c] == bd[r + 2][c]: cells |= {(r, c), (r + 1, c), (r + 2, c)}
    return cells


def _pick_move(pg, mode: str, seed: int = 0, N: int = 5):
    """Choose a REAL move (a swap that matches nothing is reverted by the game and would loop forever).
    mode 'lose': greedy with a small ice bonus (finishes with ice left, so the lose screen shows); mode 'win': strongly prefers matches that sit on ice."""
    import random
    bd = pg.evaluate("__ad.kinds()"); bst = {(x["r"], x["c"]) for x in pg.evaluate("__ad.boosters()")}
    ice = {(r, c) for r in range(N) for c in range(N) if pg.evaluate(f"__ad.iceAt({r},{c})")}
    cands = []
    for r in range(N):
        for c in range(N):
            for dr, dc in ((0, 1), (1, 0)):
                r2, c2 = r + dr, c + dc
                if r2 >= N or c2 >= N: continue
                b2 = copy.deepcopy(bd); b2[r][c], b2[r2][c2] = b2[r2][c2], b2[r][c]
                cells = _runs(b2); boost = ((r, c) in bst or (r2, c2) in bst)
                base = len(cells) + (8 if boost else 0)
                if not base: continue
                n = base - 6 * len(cells & ice) if mode == "lose" else base + 25 * len(cells & ice) + (10 if boost else 0)      # lose: dodge the ice so some is left; win: break it
                cands.append((n, r, c, r2, c2))
    if not cands: return None
    rng = random.Random(seed); cands.sort(key=lambda x: (-x[0], rng.random()))
    return cands[0]


def find_seed(b, run: Path, vid: str, mode: str, want: str) -> int | None:
    """Unrecorded dry run (fast taps via the test hooks): find a tie-break seed for which the bot really ends with `want` ('won' or 'lost')."""
    for seed in range(12):
        pg = b.new_page(viewport={"width": 390, "height": 844}); pg.goto((run / "variants" / f"{vid}.html").as_uri()); pg.wait_for_timeout(900)
        for _ in range(26):
            if pg.evaluate("__ad.won()") or pg.evaluate("document.body.classList.contains('ended')") or pg.evaluate("__ad.moves()") <= 0: break
            m = _pick_move(pg, mode, seed)
            if not m: break
            _, r, c, r2, c2 = m
            pg.evaluate(f"__ad.tap({r},{c})"); pg.wait_for_timeout(120); pg.evaluate(f"__ad.tap({r2},{c2})")
            pg.wait_for_function("!__ad.busy()", timeout=15000); pg.wait_for_timeout(250)
        pg.wait_for_timeout(600)
        outcome = "won" if pg.evaluate("__ad.won()") else "lost"
        pg.close()
        print(f"dry-run {mode} seed {seed} -> {outcome}", flush=True)
        if outcome == want: return seed
    return None


def record_play(b, record, ROOT, run: Path, vid: str, mode: str = "lose", seed: int = 0):
    """Match-3 (the generated variant) played by a bot in a phone-sized page until the game ends (mode 'lose' ends on the lose screen, 'win' on the win screen)."""
    SEG = ROOT / "demo" / "segments"

    def play_match3(pg):
        pg.goto((run / "variants" / f"{vid}.html").as_uri()); pg.wait_for_timeout(1200)
        for _ in range(26):
            if pg.evaluate("document.body.classList.contains('ended')") or pg.evaluate("__ad.moves()") <= 0 or pg.evaluate("__ad.won()"):
                break
            m = _pick_move(pg, mode, seed)
            if not m: break
            _, r, c, r2, c2 = m
            for rc in ((r, c), (r2, c2)):
                q = pg.evaluate(f"__ad.rect({rc[0]},{rc[1]})")
                pg.mouse.move(q["x"], q["y"], steps=8); pg.wait_for_timeout(250); pg.mouse.click(q["x"], q["y"]); pg.wait_for_timeout(350)
            pg.wait_for_timeout(1500)
        pg.wait_for_timeout(3500 if mode == "win" else 2500)

    webm = record(b, "play_" + mode, play_match3, viewport=(390, 844))
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(webm)], capture_output=True, text=True).stdout.strip())
    if mode == "lose":
        phases = [(0.5, dur - 4.5, 1.6), (dur - 4.5, dur - 0.2, 1.0)]       # a bit faster, normal speed on the ending
        out, cap = "s20_play.mp4", "The generated game is real: boosters, ice, a real lose screen"
    else:
        phases = [(0.5, 9.0, 1.0), (9.0, dur - 5.0, 2.0), (dur - 5.0, dur - 0.2, 1.0)]
        out, cap = "s50_win.mp4", "And it can be won: break all the ice and reach the score"
    phases_to_mp4(webm, SEG / out, phases, caption=cap, phone=True)


def build(b, record, ROOT, argv):
    from studio.example import EXAMPLES
    from studio.config import validate_config
    from studio.render import render_html
    SEG, RAW = ROOT / "demo" / "segments", ROOT / "demo" / "raw"
    SEG.mkdir(parents=True, exist_ok=True); RAW.mkdir(parents=True, exist_ok=True)
    from demo_video import caption
    info = {}
    if "--run" in argv:
        run_id = Path(argv[argv.index("--run") + 1]).name
        mf = RAW / "marks_generate.json"
        recs = list((RAW / "rec_generate").glob("*.webm"))
        if mf.exists() and recs and json.loads(mf.read_text()).get("run") == run_id:       # resume: rebuild the generation segment from the saved timings
            mm = json.loads(mf.read_text())["marks"]
            phases_to_mp4(recs[0], SEG / "s10_generate.mp4", [(mm["form_start"], mm["click_go"] + 1.0, 1.0), (mm["click_go"] + 1.0, mm["gen_end"], 14.0), (mm["gen_end"], mm["end"], 1.0)])
    else:
        webm, m, run_id = live_generate(b, record, caption)
        mm = m.m
        phases_to_mp4(webm, SEG / "s10_generate.mp4", [(mm["form_start"], mm["click_go"] + 1.0, 1.0), (mm["click_go"] + 1.0, mm["gen_end"], 14.0), (mm["gen_end"], mm["end"], 1.0)])
    run = ROOT / "runs" / run_id
    man = json.loads((run / "manifest.json").read_text())
    vid = next(v["id"] for v in man["variants"] if v.get("ok"))
    info.update(run=run_id, vid=vid)
    print("run", run_id, "variant", vid, flush=True)

    record_play(b, record, ROOT, run, vid)

    # --- review + live revision ---
    prompt = preflight_revision(run, vid)
    print("revision prompt:", prompt, flush=True)
    marks, n0 = Marks(), len(man["variants"])

    def review(pg):
        marks.t0 = time.time()
        pg.goto(f"{BASE}/review?run={run_id}"); pg.wait_for_timeout(2600)
        marks("review_start")
        caption(pg, "Human review: gate results and judge warnings sit next to every variant", 4.0)
        pg.mouse.wheel(0, 420); pg.wait_for_timeout(1600); pg.mouse.wheel(0, -420); pg.wait_for_timeout(800)
        caption(pg, "The reviewer picks Revise and asks for a change in plain words", 2.0)
        pg.click(f"label:has(input[name='d-{vid}'][value='revize']) span"); pg.wait_for_timeout(700)   # the radio itself is hidden by the pill styling
        pg.type(f"#r-{vid}", prompt, delay=38); pg.wait_for_timeout(700)
        pg.click(f"#sb-{vid}"); pg.wait_for_timeout(1500)
        marks("apply")
        caption(pg, "The LLM edits only the config; the new variant must pass every gate again", 0)
        speed_tag(pg, "8×")
        pg.click("#revgo")
        deadline = time.time() + 14 * 60
        while time.time() < deadline:
            pg.wait_for_timeout(4000)
            if len(api(f"/api/run/{run_id}")["variants"]) > n0:
                break
        speed_tag(pg, "")
        marks("applied")
        pg.reload(); pg.wait_for_timeout(2600)
        pg.evaluate("window.scrollTo(0, document.body.scrollHeight)"); pg.wait_for_timeout(500)
        caption(pg, "A new variant appears, with the request and the diff recorded", 3.4)
        marks("end")

    webm = record(b, "review", review)
    (RAW / "marks_review.json").write_text(json.dumps(marks.m))
    mm = marks.m
    phases_to_mp4(webm, SEG / "s30_review.mp4", [(mm["review_start"], mm["apply"] + 1.0, 1.0), (mm["apply"] + 1.0, mm["applied"], 8.0), (mm["applied"], mm["end"], 1.0)])
    man2 = json.loads((run / "manifest.json").read_text())
    new = [v for v in man2["variants"] if v.get("parent") == vid]
    info["revised"] = bool(new)
    if new:
        nid = new[-1]["id"]; info["new_vid"] = nid; info["diff"] = new[-1].get("diff")
        for tag, v in (("before", vid), ("after", nid)):
            pg = b.new_page(viewport={"width": 390, "height": 844}); pg.goto((run / "variants" / f"{v}.html").as_uri()); pg.wait_for_timeout(1500)
            pg.screenshot(path=str(RAW / f"real_{tag}.png")); pg.close()
    (ROOT / "demo" / "run_info.json").write_text(json.dumps(info, indent=1, default=str))

    # --- trend games: short bot clips (jelly style) ---
    clips = [("pin_pull", "Pin Rescue: pull the pins in the right order"), ("tap_away", "Parking Jam: cars slide the way they face"), ("merge_up", "Merge Garden: merge two of a kind"),
             ("block_blast", "Block Blast: fill the lines"), ("bottle_sort", "Tube sort: a full tube gets a cap")]
    for mod, cap in clips:
        raw = copy.deepcopy(EXAMPLES[mod]); raw["style"] = "jelly"; cfg, e = validate_config(raw); assert not e, e
        f = RAW / f"clip_{mod}.html"; f.write_text(render_html(cfg))

        def play(pg, mod=mod, f=f):
            pg.goto(f.as_uri()); pg.wait_for_timeout(1000)
            end = time.time() + 7.4
            if mod == "pin_pull":
                for i in pg.evaluate("__ad.solution()"):
                    if time.time() > end: break
                    pg.evaluate(f"__ad.tap({i})"); pg.wait_for_timeout(950)
            elif mod == "tap_away":
                while time.time() < end:
                    g = pg.evaluate("__ad.grid()"); done = False
                    for r in range(len(g)):
                        for c in range(len(g[0])):
                            if not done and g[r][c] >= 0 and pg.evaluate(f"__ad.free({r},{c})"):
                                pg.evaluate(f"__ad.tap({r},{c})"); pg.wait_for_timeout(520); done = True
                    if not done: pg.wait_for_timeout(300)
            elif mod == "merge_up":
                while time.time() < end:
                    pr = pg.evaluate("__ad.pair()")
                    if not pr: break
                    pg.evaluate(f"__ad.tap({pr[0]})"); pg.wait_for_timeout(380); pg.evaluate(f"__ad.tap({pr[1]})"); pg.wait_for_timeout(800)
            elif mod == "block_blast":
                while time.time() < end:
                    placed = False
                    for i in range(3):
                        for y in range(8):
                            for x in range(8):
                                if not placed and pg.evaluate(f"__ad.place({i},{x},{y})"):
                                    placed = True
                    pg.wait_for_timeout(900 if placed else 300)
            elif mod == "bottle_sort":
                for a, c in pg.evaluate("__ad.solve()") or []:
                    if time.time() > end: break
                    pg.evaluate(f"document.querySelectorAll('.btube')[{a}].click()"); pg.wait_for_timeout(260)
                    pg.evaluate(f"document.querySelectorAll('.btube')[{c}].click()"); pg.wait_for_timeout(700)
            pg.wait_for_timeout(max(0, int((end - time.time()) * 1000)))

        webm = record(b, f"clip_{mod}", play, viewport=(390, 844))
        phases_to_mp4(webm, SEG / f"s40_{mod}.mp4", [(0.5, 8.5, 1.0)], caption=cap, phone=True)
    return info

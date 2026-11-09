"""Video cards in the jelly look (sky-blue palette, white frames, dark-blue outlined titles). Each card = full HTML page (1280x720).
Usage: python scripts/demo_cards.py -> demo/cards/*.png + demo/cards/sheet.png (contact sheet). demo_video.py renders the same HTML to video segments."""
from __future__ import annotations
import copy, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
LOGO = f"file://{ROOT}/review/logo.svg"
GATES = ["G1 file size", "G2 single file", "G3 CTA call", "G4 loads clean", "G5 first frame", "G6 contrast", "G7 CTA size", "G8 not covered", "G9 orientation", "G10 first tap", "G11 timer|manual", "G12 sound", "G13 WebGL|n/a", "G14 load time", "G15 touch drag", "G16 one call", "G17 config", "Gp playable"]
INFO = [("G18", "text fits"), ("G19", "3 more screens"), ("G20", "colour-blind sim")]
CSS = """
*{box-sizing:border-box}html,body{margin:0}body{width:1280px;height:720px;overflow:hidden;font-family:-apple-system,'SF Pro Display','Helvetica Neue',Arial,sans-serif;color:#fff;position:relative;
background:linear-gradient(135deg,#8fe0ff 0%,#3d8cff 52%,#2a54d8 100%)}
.bub{position:absolute;border-radius:50%;background:rgba(255,255,255,.2)}
.tag{position:absolute;left:70px;top:46px;background:#fff;color:#1b4fb8;font-weight:800;font-size:20px;letter-spacing:2px;text-transform:uppercase;padding:8px 18px;border-radius:99px;box-shadow:0 4px 0 #17489f}
h1{font-size:62px;line-height:1.05;margin:0 0 18px;letter-spacing:-.5px;-webkit-text-stroke:8px #16409a;paint-order:stroke fill;text-shadow:0 6px 0 rgba(10,40,120,.5)}
h2{font-size:28px;font-weight:600;margin:0;color:#eaf6ff;text-shadow:0 2px 0 rgba(10,40,120,.5);line-height:1.3}
.wrap{position:absolute;left:70px;right:70px;top:120px}
.panel{background:#fff;color:#1b2f66;border-radius:28px;border:6px solid #fff;box-shadow:0 8px 0 #17489f,0 20px 30px rgba(10,30,100,.35);padding:24px 28px}
.chip{display:inline-block;background:#fff;color:#1b4fb8;font-weight:800;font-size:22px;padding:10px 18px;border-radius:99px;box-shadow:0 4px 0 #17489f}
.big{font-size:84px;font-weight:900;color:#ff9a00;line-height:1;letter-spacing:-2px;text-shadow:0 4px 0 #ffd27a}
.sm{font-size:23px;line-height:1.3;color:#3a4f86;margin-top:8px;font-weight:600}
.row{display:flex;gap:26px}.row>*{flex:1}
.ok{background:#e9fff1;border:3px solid #3cc36f;color:#177a42;border-radius:14px;padding:10px 6px;font-weight:800;font-size:19px;text-align:center}
.ok b{display:block;font-size:26px;color:#22a557}
.warn{background:#fff4e0;border-left:10px solid #ff9a00;border-radius:14px;padding:14px 18px;font-size:24px;font-weight:700;color:#5a3300;margin-bottom:14px}
.arrow{align-self:center;font-size:44px;color:#fff;flex:0 0 40px;text-shadow:0 3px 0 #16409a;font-weight:900;text-align:center}
.ph{border-radius:22px;border:5px solid #fff;overflow:hidden;box-shadow:0 8px 0 #17489f,0 14px 20px rgba(10,30,100,.4);background:#000}.ph img{display:block;width:100%}
.foot{position:absolute;left:70px;bottom:36px;font-size:21px;color:#dcecff;font-weight:600;text-shadow:0 2px 0 rgba(10,40,120,.5)}
"""
def page(body, extra=""): return f"<!doctype html><meta charset=utf-8><style>{CSS}{extra}</style>{body}"
BUB = '<div class=bub style="width:260px;height:260px;left:-70px;top:430px"></div><div class=bub style="width:150px;height:150px;left:1130px;top:-40px"></div><div class=bub style="width:100px;height:100px;left:1150px;top:560px"></div>'
def cards(shots: dict) -> dict:
    """shots: name -> png path (phone screenshots)."""
    c = {}
    s = lambda n: f"file://{shots[n]}"
    c["c00_title"] = page(BUB + f'''<div style="position:absolute;left:70px;top:90px;width:560px"><img src="{LOGO}" style="width:92px;margin-bottom:22px;filter:drop-shadow(0 6px 0 rgba(10,40,120,.45))">
<h1 style="font-size:78px">Playable Ad<br>Studio</h1><h2>Brief in. Playable ads out.<br>Tested in a real browser,<br>approved by a human.</h2>
<div style="margin-top:30px;display:flex;gap:12px"><span class=chip>Local LLM</span><span class=chip>21 checks</span><span class=chip>15 games</span></div><div style="margin-top:26px;font-size:26px;font-weight:800;color:#fff;text-shadow:0 2px 0 rgba(10,40,120,.6)">by Yusuf Arda Kuş</div></div>
<div class=ph style="position:absolute;left:690px;top:70px;width:270px;transform:rotate(-5deg)"><img src="{s('tube')}"></div>
<div class=ph style="position:absolute;left:1000px;top:120px;width:270px;transform:rotate(6deg)"><img src="{s('park')}"></div>
<div class=ph style="position:absolute;left:840px;top:40px;width:270px;z-index:3"><img src="{s('gleam')}"></div>''')
    c["c01_idea"] = page(BUB + '''<div class=tag>The idea</div><div class=wrap><h1>The LLM does not write game code</h1>
<div class=row style="margin-top:28px"><div class=panel><div class=big style="color:#e8453c;text-shadow:0 4px 0 #ffb3ad">6 / 10</div><div class=sm>best result when a model writes the whole playable and every gate must pass (4 models, 10 briefs; 2/10 under a strict 3:1 contrast rule)</div></div>
<div class=arrow>&rarr;</div><div class=panel><div class=big style="color:#1fa85a;text-shadow:0 4px 0 #a6e8c4">100%</div><div class=sm>valid configs after repair when the LLM only fills a validated config (gemma4:26b, 20 briefs)</div></div></div>
<h2 style="margin-top:26px">So: 15 hand-built, gate-tested game templates. The LLM picks theme, texts, difficulty and music.</h2></div>''')
    steps = ["Brief", "Orchestrator<br><small>LangGraph + gemma4</small>", "Config<br><small>validated JSON</small>", "Playable<br><small>one HTML file</small>", "17 gates<br><small>real browser</small>", "Human review<br><small>approve / revise</small>"]
    c["c02_pipeline"] = page(BUB + '<div class=tag>The pipeline</div><div class=wrap><h1>From brief to approved variant</h1><div class=row style="margin-top:40px;gap:10px">' +
        '<div class=arrow>&rarr;</div>'.join(f'<div class=panel style="text-align:center;font-weight:800;font-size:25px;padding:22px 8px">{x}</div>' for x in steps) +
        '</div><h2 style="margin-top:40px">A rejected config is repaired up to twice. A revision may only change the config, and must pass every gate again.</h2></div>',
        "small{font-size:17px;font-weight:600;color:#5a6fa8}.arrow{flex:0 0 22px;font-size:30px}")
    info = "".join(f'<div class=ok style="background:#e8f1ff;border-color:#3d8cff;color:#1b4fb8"><b style="color:#2a6fe0">i</b>{a} {b}</div>' for a, b in INFO)
    c["c03_gates"] = page(BUB + '<div class=tag>Quality gates</div><div class=wrap style="top:104px"><h1 style="font-size:54px;margin-bottom:6px">17 gates + playability + 3 checks</h1><div style="display:grid;grid-template-columns:repeat(6,1fr);gap:10px;margin-top:16px">' +
        "".join((f'<div class=ok style="padding:7px 4px"><b style="font-size:21px">&#10003;</b>{g}</div>' if "|" not in g else f'<div class=ok style="background:#fff4e0;border-color:#ffb703;color:#8a5200;padding:7px 4px"><b style="color:#d98a00;font-size:21px">&#9679;</b>{g.split("|")[0]}<br><span style="font-size:14px">{g.split("|")[1]}</span></div>') for g in GATES) +
        info.replace('class=ok', 'class=ok style2').replace(' style2 style="', ' style="padding:7px 4px;') +
        '</div><h2 style="margin-top:16px;font-size:23px">Real Chrome, portrait and landscape. G11 is checked by hand; G13 only applies to WebGL games. The blue checks are informational: G20 simulates three kinds of colour blindness with standard matrices, it is not a test with real people.</h2></div>')
    cells = "".join(f'<div class=ph style="width:130px;height:192px;border-radius:12px;border-width:3px"><img src="{s(k)}"></div>' for k in shots if k.startswith("g_"))
    c["c04_games"] = page(BUB + f'<div class=tag>15 game modules</div><div class=wrap style="top:100px"><h1 style="font-size:50px;margin-bottom:12px">One pipeline, fifteen games</h1><div style="display:grid;grid-template-columns:repeat(8,130px);gap:10px 10px;justify-content:center">{cells}</div></div>')
    c["c05_measure"] = page(BUB + '''<div class=tag>Measurement</div><div class=wrap><h1>What was actually measured</h1><div class=row style="margin-top:30px">
<div class=panel><div class=big>77%</div><div class=sm>defect catch rate of the VLM judge on 294 real playable frames (spike 006). Code catches overlay, contrast, geometry.</div></div>
<div class=panel><div class=big>5 / 6</div><div class=sm>problem ads flagged on 18 never-seen items, 1 false alarm in 12; pre-registered criteria, tiny sample (spike 007)</div></div>
<div class=panel><div class=big>9 / 9</div><div class=sm>deliberately broken test games fail at the expected gate (gate validation)</div></div></div>
<h2 style="margin-top:26px">Small samples. Code catches what code can; the judge only asks semantic questions.</h2></div>''')
    c["c06_limits"] = page(BUB + '''<div class=tag>Honest limits</div><div class=wrap><h1>What is not done yet</h1>
<div class=warn>One human labeler (the author) and small samples; a second labeler and a 7-day test-retest are still to do.</div>
<div class=warn>No human playtests and no real ad metrics. Difficulty is checked with bots and solvers.</div>
<div class=warn>MRAID is tested against a stub, not a real ad network; the store link is a placeholder.</div>
<div class=warn>No real ad data: only own and CC0 material, so every benchmark here is synthetic.</div></div>''')
    c["c07_outro"] = page(BUB + f'''<div style="position:absolute;left:0;right:0;top:170px;text-align:center"><img src="{LOGO}" style="width:110px;filter:drop-shadow(0 6px 0 rgba(10,40,120,.45))"><h1 style="font-size:70px;margin-top:20px">Playable Ad Studio</h1>
<h2>Local &middot; measured &middot; human in the loop</h2><div style="margin-top:22px;font-size:34px;font-weight:800;text-shadow:0 3px 0 rgba(10,40,120,.6)">Yusuf Arda Kuş</div><div style="margin-top:30px;display:flex;gap:12px;justify-content:center"><span class=chip>Python</span><span class=chip>LangGraph</span><span class=chip>Pydantic</span><span class=chip>Playwright</span><span class=chip>Ollama</span></div></div>''')
    c["c08_beforeafter"] = page(BUB + f'''<div class=tag>Revision</div><div class=wrap style="top:92px"><div class=row style="gap:50px;justify-content:center"><div style="text-align:center;flex:0 0 236px"><div class=chip style="margin-bottom:14px">Before</div><div class=ph style="width:236px"><img src="{s('before')}"></div></div>
<div class=arrow style="flex:0 0 60px">&rarr;</div><div style="text-align:center;flex:0 0 236px"><div class=chip style="margin-bottom:14px;background:#ffd23f;color:#5a3300">After</div><div class=ph style="width:236px"><img src="{s('after')}"></div></div></div></div>
<div class=foot style="left:0;right:0;text-align:center;font-size:25px;bottom:14px;color:#fff;background:rgba(14,40,110,.7);padding:12px 0">"Make it a warm sunset orange and remove the circles in the background"</div>''')
    ph = lambda k, lab: f'<div style="text-align:center"><div class=chip style="margin-bottom:12px">{lab}</div><div class=ph style="width:210px"><img src="{s(k)}"></div></div>'
    c["c09_styles"] = page(BUB + f'''<div class=tag>Three styles, one engine</div><div class=wrap style="top:96px"><div class=row style="gap:34px;justify-content:center;align-items:flex-start">{ph('s_polished','polished')}{ph('s_chunky','chunky')}{ph('s_jelly','jelly')}</div></div>
<div class=foot style="left:0;right:0;text-align:center;font-size:25px;bottom:16px;color:#fff;background:rgba(14,40,110,.7);padding:12px 0">Same game, same code. A style changes palette, panels and outlines. Tiles are painted SVG, no AI.</div>''')
    c["c10_look"] = page(BUB + f'''<div class=tag>Own art</div><div class=wrap style="top:92px"><h1 style="font-size:46px;margin-bottom:14px">7 mascots, 7 scenes, 78 icons: all our own code</h1>
<div style="text-align:center"><img src="{s('scenes')}" style="width:980px;border-radius:18px;border:5px solid #fff;box-shadow:0 8px 0 #17489f"></div>
<div style="text-align:center;margin-top:14px"><img src="{s('mascots_row')}" style="width:900px;filter:drop-shadow(0 5px 0 rgba(10,40,120,.4))"></div></div>
<div class=foot style="left:0;right:0;text-align:center;font-size:23px;bottom:14px;color:#fff;background:rgba(14,40,110,.7);padding:10px 0">Mascots: 3D models rendered with Three.js. Scenes and icons: painted SVG. No AI, no third-party art.</div>''')
    return c

if __name__ == "__main__":
    from playwright.sync_api import sync_playwright
    from PIL import Image
    from studio.example import EXAMPLES
    from studio.config import validate_config
    from studio.render import render_html
    from studio import assets
    raw_dir = ROOT / "demo" / "raw"; raw_dir.mkdir(parents=True, exist_ok=True)
    pid = open(Path.home() / "pa_lora/gems_pack_id.txt").read().strip()
    shots = {}
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True, args=["--allow-file-access-from-files"])
        def shot(name, module, **over):
            raw = copy.deepcopy(EXAMPLES[module]); raw["style"] = "jelly"; raw.update(over)
            cfg, e = validate_config(raw); assert not e, (module, e)
            f = raw_dir / f"card_{name}.html"; f.write_text(render_html(cfg))
            pg = b.new_page(viewport={"width": 390, "height": 844}); pg.goto(f.as_uri()); pg.wait_for_timeout(1100)
            out = raw_dir / f"card_{name}.png"; pg.screenshot(path=str(out)); pg.close(); return str(out)
        gem = dict(asset_pack=pid, asset_sha=assets.pack_sha(pid), character="cat", scene="candy", texts={"title": "Gleamberry Match", "hook": "Swap to match 3!", "win": "Sparkling!", "cta": "PLAY FREE"})
        shots["gleam"] = shot("gleam", "match3", **gem)
        shots["tube"] = shot("tube", "bottle_sort"); shots["park"] = shot("park", "tap_away")
        for i, m in enumerate(EXAMPLES):
            shots[f"g_{i:02d}"] = shot(f"g_{m}", m)
        shots["before"] = shots["gleam"]
        shots["scenes"] = str(ROOT / "docs" / "img" / "scenes.jpg")
        from PIL import Image as _I
        row = _I.new("RGBA", (7 * 150, 150), (0, 0, 0, 0))
        for i_, n_ in enumerate(["fox", "cat", "robot", "bear", "alien", "knight", "blob"]):
            im_ = _I.open(ROOT / "studio" / "assets" / "mascots" / n_ / "jelly" / "idle.webp").convert("RGBA"); im_.thumbnail((140, 140)); row.alpha_composite(im_, (i_ * 150 + (150 - im_.width) // 2, (150 - im_.height) // 2))
        row.save(raw_dir / "mascot_row.png"); shots["mascots_row"] = str(raw_dir / "mascot_row.png")
        shots["after"] = shot("after", "match3", **{**gem, "theme": {"bg": "#7a2a10", "fg": "#ffffff", "accent": "#ffb703", "cta_bg": "#2ecc71", "cta_fg": "#08210f"}, "decor": "minimal"})
        for st in ("polished", "chunky", "jelly"):
            shots["s_" + st] = shot("s_" + st, "match3", **{**gem, "style": st})
        for k in ("before", "after"):                       # real revision screenshots (made by the video run) replace the placeholders
            real = raw_dir / f"real_{k}.png"
            if real.exists():
                shots[k] = str(real)
        pg = b.new_page(viewport={"width": 1280, "height": 720}); out = ROOT / "demo" / "cards"; out.mkdir(parents=True, exist_ok=True)
        for name, html in cards(shots).items():
            f = raw_dir / f"{name}.html"; f.write_text(html); pg.goto(f.as_uri()); pg.wait_for_timeout(500); pg.screenshot(path=str(out / f"{name}.png"))
    fs = sorted(out.glob("c*.png")); w = Image.new("RGB", (1280, 360 * ((len(fs) + 1) // 2)), (20, 24, 40))
    for i, f in enumerate(fs): w.paste(Image.open(f).resize((640, 360)), ((i % 2) * 640, (i // 2) * 360))
    w.save(out / "sheet.png"); print("cards:", [f.name for f in fs])

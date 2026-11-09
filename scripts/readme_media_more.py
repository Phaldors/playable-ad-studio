"""More README pictures: styles.jpg (one game, three styles), scenes.jpg (the 7 scenes), mascots.png (7 characters x 4 moods), icons.jpg (all drawn icons)
and two play-through GIFs (tap_pop.gif, odd_one.gif). Usage: python scripts/readme_media_more.py   (needs Chrome; about 2 minutes)"""
import copy
import io
import sys
from pathlib import Path

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from studio.config import validate_config  # noqa: E402
from studio.example import EXAMPLES  # noqa: E402
from studio.icons import ICONS  # noqa: E402
from studio.render import render_html  # noqa: E402

OUT = ROOT / "docs" / "img"; OUT.mkdir(parents=True, exist_ok=True)
W, H = 390, 844


def cfg(module, **kw):
    raw = copy.deepcopy(EXAMPLES[module]); raw["juice"] = {"hand": False}
    for k, v in kw.items():
        raw[k] = v
    c, err = validate_config(raw); assert not err, err
    return c


def open_page(b, c, wait=800):
    pg = b.new_page(viewport={"width": W, "height": H}); pg.set_content(render_html(c)); pg.wait_for_timeout(wait); return pg


def shot(pg, scale=1.0):
    im = Image.open(io.BytesIO(pg.screenshot())).convert("RGB")
    return im.resize((int(W * scale), int(H * scale)), Image.LANCZOS) if scale != 1 else im


def gif(frames, path, ms=110):
    pal = [f.quantize(colors=112, method=Image.MEDIANCUT) for f in frames]
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=ms, loop=0, optimize=True)


with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    # 1) one game, three styles
    tiles = []
    for st in ("polished", "jelly", "chunky"):
        pg = open_page(b, cfg("match3", style=st, scene="castle", character="knight")); tiles.append((st, shot(pg, 0.8))); pg.close()
    w, h = tiles[0][1].size; sheet = Image.new("RGB", (3 * w + 4 * 12, h + 54), (20, 24, 38)); d = ImageDraw.Draw(sheet)
    for i, (st, im) in enumerate(tiles):
        sheet.paste(im, (12 + i * (w + 12), 40)); d.text((12 + i * (w + 12) + 4, 14), {"polished": "polished (royal)", "jelly": "jelly", "chunky": "chunky"}[st], fill=(235, 238, 250))
    sheet.save(OUT / "styles.jpg", quality=86, optimize=True)
    # 2) the seven scenes
    tiles = []
    for sc, ch in zip(["candy", "forest", "ocean", "desert", "castle", "city", "space"], ["fox", "cat", "bear", "robot", "knight", "alien", "blob"]):
        pg = open_page(b, cfg("tap_score", style="polished", scene=sc, character=ch)); tiles.append(shot(pg, 0.5)); pg.close()
    w, h = tiles[0].size; sheet = Image.new("RGB", (7 * w + 8 * 8, h + 16), (20, 24, 38))
    for i, t in enumerate(tiles):
        sheet.paste(t, (8 + i * (w + 8), 8))
    sheet.save(OUT / "scenes.jpg", quality=86, optimize=True)
    # 3) icons on a sky panel (the real outline rules from art.css)
    css = (ROOT / "studio" / "modules" / "art.css").read_text()
    cells = "".join(f'<div class=i>{svg.replace("<svg ", "<svg class=ic ", 1)}</div>' for svg in ICONS.values())
    pg = b.new_page(viewport={"width": 1300, "height": 560})
    pg.set_content(f'<!doctype html><style>{css}body{{margin:0;background:linear-gradient(#5aa0f0,#2f5fc4)}}.g{{display:grid;grid-template-columns:repeat(13,1fr);gap:8px;padding:16px}}.i{{width:84px;height:84px;margin:auto}}.i svg{{width:84px;height:84px}}</style><body class="st-jelly"><div class=g>{cells}</div>')
    pg.wait_for_timeout(300); pg.screenshot(path=OUT / "icons.jpg", type="jpeg", quality=88, full_page=True); pg.close()
    # 4) Tap & pop: tap the stars as they appear
    pg = open_page(b, cfg("tap_score", style="polished", scene="candy", character="fox", seed=11)); frames = [shot(pg, 0.5)] * 3
    pg.mouse.click(W / 2, H / 2)
    for _ in range(46):
        t = pg.query_selector_all(".target:not(.pop)")
        for el in t[:1]:
            bb = el.bounding_box()
            if bb: pg.mouse.click(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
        pg.wait_for_timeout(95); frames.append(shot(pg, 0.5))
        if pg.evaluate("document.body.classList.contains('ended')"):
            frames += [shot(pg, 0.5) for _ in range(9)]; break
    gif(frames, OUT / "tap_pop.gif"); pg.close()
    # 5) Odd One Out: find the cell that differs and tap it
    pg = open_page(b, cfg("odd_one", style="polished", scene="forest", character="knight", seed=5)); frames = [shot(pg, 0.5)] * 5
    for _ in range(7):
        idx = pg.evaluate("""() => { const c = [...document.querySelectorAll('.od-c')]; const h = c.map(e => e.innerHTML), n = {}; h.forEach(x => n[x] = (n[x] || 0) + 1);
            return h.findIndex(x => n[x] === 1); }""")
        if idx >= 0:
            bb = pg.query_selector_all(".od-c")[idx].bounding_box(); pg.mouse.click(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
        for _ in range(5):
            pg.wait_for_timeout(110); frames.append(shot(pg, 0.5))
    gif(frames, OUT / "odd_one.gif", 120); pg.close()
    b.close()
# 6) the seven mascots in the royal set, four moods each
names = ["fox", "cat", "bear", "robot", "alien", "knight", "blob"]; moods = ["idle", "happy", "sad", "wow"]; cell = 150
sheet = Image.new("RGBA", (len(moods) * cell + 20, len(names) * cell + 20), (26, 22, 58, 255))
for r, n in enumerate(names):
    for c, m in enumerate(moods):
        im = Image.open(ROOT / "studio" / "assets" / "mascots" / n / "royal" / f"{m}.webp").convert("RGBA"); im.thumbnail((cell - 16, cell - 16), Image.LANCZOS)
        sheet.alpha_composite(im, (10 + c * cell + (cell - im.width) // 2, 10 + r * cell + (cell - im.height) // 2))
sheet.save(OUT / "mascots.png", optimize=True)
print({f.name: f"{f.stat().st_size // 1024} KB" for f in sorted(OUT.iterdir())})

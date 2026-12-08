"""Builds the README pictures: docs/img/games.jpg (contact sheet of the 16 games in this repository) and docs/img/draw_shield.gif (a deterministic play-through).
Usage: python scripts/readme_media.py   (needs Chrome; about 40 s). The GIF is rendered with the game's fixed-step physics, so it is identical on every run."""
import copy
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from studio.config import validate_config  # noqa: E402
from studio.example import EXAMPLES  # noqa: E402
from studio.render import render_html  # noqa: E402

OUT = ROOT / "docs" / "img"
OUT.mkdir(parents=True, exist_ok=True)
W, H, S = 390, 844, 0.5


CHARS = ["fox", "cat", "robot", "bear", "alien", "knight", "blob"]
SCENES = {"tap_score": "candy", "memory": "forest", "catch": "space", "sort": "forest", "runner": "desert", "drag_drop": "candy", "match3": "space", "bottle_sort": "ocean",
          "block_blast": "city", "draw_shield": "castle", "gate_rush": "castle", "merge_up": "candy", "odd_one": "forest", "pin_pull": "castle", "tap_away": "city"}


def page(b, module, juice_off=True):
    raw = copy.deepcopy(EXAMPLES[module]); raw["style"] = "polished"; raw["scene"] = SCENES.get(module, raw.get("scene", "none")); raw["character"] = CHARS[list(EXAMPLES).index(module) % 7]
    if juice_off:
        raw["juice"] = {"hand": False}
    pg = b.new_page(viewport={"width": W, "height": H}); pg.set_content(render_html(validate_config(raw)[0])); pg.wait_for_timeout(700)
    return pg


def shot(pg):
    import io
    return Image.open(io.BytesIO(pg.screenshot())).convert("RGB").resize((int(W * S), int(H * S)), Image.LANCZOS)


with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    tiles = []
    for m in [m for m in EXAMPLES if m in SCENES or m == "cannon_smash"]:      # an explicit list: local-only games must never reach a public picture
        pg = page(b, m); tiles.append(shot(pg)); pg.close()
    cols = 8; rows = (len(tiles) + cols - 1) // cols; tw, th = tiles[0].size; gap = 8
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * gap, rows * th + (rows + 1) * gap), (24, 28, 40))
    for i, t in enumerate(tiles):
        sheet.paste(t, (gap + (i % cols) * (tw + gap), gap + (i // cols) * (th + gap)))
    sheet.save(OUT / "games.jpg", quality=84, optimize=True)

    pg = page(b, "draw_shield"); pg.evaluate("window.__ad.manual(true)")
    h = pg.evaluate("window.__ad.hero()"); w, hh = pg.evaluate("window.__ad.W"), pg.evaluate("window.__ad.H")
    frames = [shot(pg)] * 6
    pg.evaluate(f"window.__ad.stroke({[[h['x'] - w * 0.27, h['y'] - hh * 0.11], [h['x'], h['y'] - hh * 0.2], [h['x'] + w * 0.27, h['y'] - hh * 0.11]]})")
    for _ in range(46):
        pg.evaluate("window.__ad.sim(130)"); pg.wait_for_timeout(60); frames.append(shot(pg))
    frames += [frames[-1]] * 8
    pal = [f.quantize(colors=96, method=Image.MEDIANCUT) for f in frames]
    pal[0].save(OUT / "draw_shield.gif", save_all=True, append_images=pal[1:], duration=110, loop=0, optimize=True)
    b.close()
print("wrote", [f"{f.name} {f.stat().st_size // 1024} KB" for f in OUT.iterdir()])

"""Contact sheet of all example games with the built-in mascots: python scripts/games_sheet.py [style] -> runs/audit/games_<style>.png"""
import copy
import sys
from pathlib import Path

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from studio.config import validate_config  # noqa: E402
from studio.example import EXAMPLES  # noqa: E402
from studio.render import render_html  # noqa: E402

style = sys.argv[1] if len(sys.argv) > 1 else "jelly"
chars = ["fox", "cat", "robot", "bear", "alien", "knight", "blob"]
scenes = {"tap_score": "candy", "memory": "forest", "catch": "space", "sort": "forest", "runner": "desert", "drag_drop": "candy", "match3": "space", "bottle_sort": "ocean",
          "block_blast": "city", "draw_shield": "castle", "gate_rush": "castle", "merge_up": "candy", "odd_one": "forest", "pin_pull": "castle", "tap_away": "city"}
ims = []
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    for i, (m, base) in enumerate(EXAMPLES.items()):
        raw = copy.deepcopy(base); raw["character"] = chars[i % 7]; raw["scene"] = scenes.get(m, raw.get("scene", "none")); raw["style"] = style
        cfg, err = validate_config(raw); assert not err, err
        pg = b.new_page(viewport={"width": 390, "height": 844}); pg.set_content(render_html(cfg)); pg.wait_for_timeout(900)
        for k in range(4):
            pg.mouse.click(130 + 45 * k, 430 + 35 * (k % 3)); pg.wait_for_timeout(250)
        pg.wait_for_timeout(500); out = ROOT / "runs" / "audit" / "_g.png"; pg.screenshot(path=out)
        ims.append((m, Image.open(out).convert("RGB").copy())); pg.close()
    b.close()
cols, w, h = 5, 300, 650
S = Image.new("RGB", (cols * (w + 10) + 10, 3 * (h + 34) + 10), (24, 24, 30)); d = ImageDraw.Draw(S)
for i, (m, im) in enumerate(ims):
    x, y = 10 + (i % cols) * (w + 10), 10 + (i // cols) * (h + 34)
    S.paste(im.resize((w, h), Image.LANCZOS), (x, y + 24)); d.text((x + 4, y + 4), m, fill=(230, 230, 230))
S.save(ROOT / "runs" / "audit" / f"games_{style}.png"); print(S.size)

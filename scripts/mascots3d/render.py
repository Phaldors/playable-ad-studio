"""Renders the clay-toy mascots (scripts/mascots3d/mascots.html, Three.js) to sprites: docs/img/mascots_sheet.png (contact sheet) and, with --write,
studio/assets/mascots/<name>/<mood>.webp (the built-in mascot sprites used by the playables).
Usage: python scripts/mascots3d/render.py [--write] [name ...]   (needs Chrome with WebGL; about 1 minute)"""
import io
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image, ImageFilter
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
MOODS = ["idle", "happy", "sad", "wow"]
args = [a for a in sys.argv[1:] if not a.startswith("--")]
WRITE = "--write" in sys.argv
LOOK = next((a.split("=")[1] for a in sys.argv if a.startswith("--look=")), "flat")   # flat | jelly | royal
srv = subprocess.Popen([sys.executable, "-m", "http.server", "8797", "--directory", str(ROOT)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
sprites = {}
try:
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True, args=["--use-angle=metal"])
        pg = b.new_page(viewport={"width": 512, "height": 512})
        pg.on("pageerror", lambda e: print("PAGE ERROR", e))
        pg.on("console", lambda m: print("console", m.text) if m.type == "error" else None)
        pg.goto("http://localhost:8797/scripts/mascots3d/mascots.html"); pg.wait_for_function("window.READY === true", timeout=30000); pg.evaluate(f"setLook('{LOOK}')")
        names = args or pg.evaluate("window.NAMES")
        for n in names:
            for m in MOODS:
                pg.evaluate(f"renderMascot('{n}', '{m}')")
                im = Image.open(io.BytesIO(pg.locator("canvas").screenshot(omit_background=True))).convert("RGBA")
                bb = im.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
                im = im.crop(bb) if bb else im
                if LOOK == "jelly":      # white sticker border like the jelly style's white frames
                    pad = 14; big = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0)); big.alpha_composite(im, (pad, pad))
                    halo = big.getchannel("A").filter(ImageFilter.MaxFilter(2 * 6 + 1)); white = Image.new("RGBA", big.size, (255, 255, 255, 255)); white.putalpha(halo)
                    white.alpha_composite(big); im = white
                sprites[(n, m)] = im
        b.close()
finally:
    srv.terminate()
names = sorted({k[0] for k in sprites}, key=lambda n: list(dict.fromkeys(k[0] for k in sprites)).index(n))
cell = 300
sheet = Image.new("RGBA", (len(MOODS) * cell, len(names) * cell), (236, 240, 250, 255))
for r, n in enumerate(names):
    for c, m in enumerate(MOODS):
        im = sprites[(n, m)].copy(); im.thumbnail((cell - 20, cell - 20), Image.LANCZOS)
        sheet.alpha_composite(im, (c * cell + (cell - im.width) // 2, r * cell + (cell - im.height) // 2))
(ROOT / "runs" / "audit").mkdir(parents=True, exist_ok=True)
sheet.convert("RGB").save(ROOT / "runs" / "audit" / ("mascots_sheet.png" if LOOK == "flat" else f"mascots_sheet_{LOOK}.png"))
if WRITE:
    for (n, m), im in sprites.items():
        d = ROOT / "studio" / "assets" / "mascots" / n / ("" if LOOK == "flat" else LOOK); d.mkdir(parents=True, exist_ok=True)
        s = im.copy(); s.thumbnail((384, 384), Image.LANCZOS)
        s.save(d / f"{m}.webp", "WEBP", quality=90, method=6)
print("done", len(sprites), "sprites", "(written)" if WRITE else "(preview only)")

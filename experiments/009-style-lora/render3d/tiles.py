"""Procedural 3D match-tile set: one design system (same key light, dark outline, bevel, saturated colours), transparent background, no AI involved.
Imports the tiles into a studio asset pack ('Gem Tiles'); also writes PNGs to ../tiles_out for inspection."""
import subprocess, sys, time, io
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from studio import assets
OUT = HERE.parent / "tiles_out"; OUT.mkdir(exist_ok=True)
TILES = [("cube", 0xe8283c, "red cube"), ("shield", 0x2f7bff, "blue shield"), ("star", 0xffc21a, "yellow star"), ("gem", 0x20c46a, "green gem"),
         ("drop", 0x9b4dff, "purple drop"), ("heart", 0xff4f93, "pink heart"), ("leaf", 0x12b8a6, "teal leaf"), ("orb", 0xff8a1f, "orange orb"), ("hex", 0x3cc4f0, "cyan hex")]
srv = subprocess.Popen([sys.executable, "-m", "http.server", "8798", "--directory", str(HERE)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
imgs = []
try:
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True, args=["--use-angle=metal"])
        pg = b.new_page(viewport={"width": 512, "height": 512})
        pg.goto("http://localhost:8798/tiles.html"); pg.wait_for_function("window.READY === true", timeout=30000)
        for kind, col, name in TILES:
            pg.evaluate(f"renderTile('{kind}', {col})")
            png = pg.locator("canvas").screenshot(omit_background=True)
            im = Image.open(io.BytesIO(png)).convert("RGBA"); im.save(OUT / f"{kind}.png"); imgs.append((name, im))
finally:
    srv.terminate()
pack = assets.create_pack("Gem Tiles", "Phaldors (procedural)", True, "Procedurally rendered 3D match tiles (Three.js, our own geometry). No AI, no third-party art.")
for name, im in imgs:
    buf = io.BytesIO(); im.save(buf, "PNG"); assets.add_image(pack["id"], buf.getvalue(), "tile", tags=[], label=name)
(Path.home() / "pa_lora" / "tiles_pack_id.txt").write_text(pack["id"])
print(pack["id"], assets.summary(pack["id"])["images"])

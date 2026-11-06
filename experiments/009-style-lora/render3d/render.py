"""Render the 3D training set: each object built from primitives in Three.js, lit like a studio shot, on the same flat grey backdrop used by the 2D set.
Own geometry only (no downloaded 3D assets). Output: ../data3d/NN.png + NN.txt (caption with the rare token `jelly3d`)."""
import subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "data3d"
OUT.mkdir(exist_ok=True)
TRIG = "jelly3d"
# (kind, color hex, caption subject)
SPEC = [
 ("apple", 0xe8283c, "a red apple"), ("apple", 0x5fc84a, "a green apple"), ("orange", 0xff9a1f, "an orange"), ("lemon", 0xffe033, "a lemon"), ("cherries", 0xd1103a, "a pair of cherries"),
 ("plum", 0x7a35c9, "a purple plum"), ("grapes", 0x8a3fd1, "a bunch of purple grapes"), ("strawberry", 0xf03a4f, "a strawberry"),
 ("ruby", 0xe0245e, "a red ruby gem"), ("sapphire", 0x2f7bff, "a blue sapphire gem"), ("emerald", 0x1fbf6e, "a green emerald gem"), ("diamond", 0x8fe3ff, "a cyan diamond"), ("crystal", 0xb06bff, "a purple crystal cluster"),
 ("block", 0xff4d5e, "a red toy block"), ("block", 0x3a8dff, "a blue toy block"), ("block", 0x3ed67a, "a green toy block"), ("block", 0xffc93c, "a yellow toy block"), ("block", 0xb36bff, "a purple toy block"), ("block", 0xff8a3d, "an orange toy block"),
 ("coin", 0xffc42e, "a gold coin"), ("coin", 0xcfd6e6, "a silver coin"), ("heart", 0xff2e63, "a red heart"), ("heart", 0xff8fb3, "a pink heart"), ("star", 0xffd23f, "a yellow star"), ("star", 0xff9a3c, "an orange star"),
 ("potion", 0x7a5cff, "a purple potion bottle"), ("potion", 0x2ec4ff, "a blue potion bottle"),
 ("blob", 0x4cd964, "a green blob mascot"), ("blob", 0xff7ab8, "a pink blob mascot"), ("cat", 0xff9a3c, "an orange cat mascot"), ("bunny", 0xf5eef2, "a white bunny mascot"), ("frog", 0x56d65a, "a green frog mascot"), ("bear", 0xa8683a, "a brown bear mascot"),
 ("bomb", 0x23232e, "a black bomb with a lit fuse"), ("cupcake", 0xff7ab8, "a pink frosted cupcake"), ("donut", 0xff6fae, "a pink glazed donut with sprinkles"), ("lollipop", 0xff5a7a, "a swirl lollipop"),
 ("candy", 0x39c5ff, "a wrapped blue candy"), ("balloon", 0xff3b5c, "a red balloon"), ("flower", 0xff7ab8, "a pink flower"),
]
srv = subprocess.Popen([sys.executable, "-m", "http.server", "8799", "--directory", str(HERE)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
try:
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True, args=["--use-angle=metal", "--enable-unsafe-swiftshader"])
        pg = b.new_page(viewport={"width": 512, "height": 512}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.goto("http://localhost:8799/scene.html"); pg.wait_for_function("window.READY === true", timeout=30000)
        for i, (kind, col, subj) in enumerate(SPEC):
            pg.evaluate(f"renderObject('{kind}', {col}, {0.35 + (i % 3) * 0.22}, 0.2)")
            pg.locator("canvas").screenshot(path=str(OUT / f"{i:02d}.png"))
            (OUT / f"{i:02d}.txt").write_text(f"{TRIG} style game asset, 3d rendered, {subj}, glossy clay look, soft studio lighting, centered, plain light grey background")
        (OUT / "preview_1.txt").write_text(f"{TRIG} style game asset, 3d rendered, a smiling pineapple, glossy clay look, soft studio lighting, centered, plain light grey background")
        (OUT / "preview_2.txt").write_text(f"{TRIG} style game asset, 3d rendered, a treasure chest, glossy clay look, soft studio lighting, centered, plain light grey background")
        print(len(SPEC), "images; errors:", errs[:3])
finally:
    srv.terminate()

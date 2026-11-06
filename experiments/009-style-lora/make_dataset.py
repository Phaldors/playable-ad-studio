"""Build the LoRA training set from our own drawn Jelly Critters pack (self-made art, no third-party data).
RGBA sprites -> square 512 px on a flat grey backdrop (easy to key out again later) + one caption each."""
from pathlib import Path
from PIL import Image

SRC = Path(__file__).resolve().parents[2] / "test-assets" / "jelly-critters"
OUT = Path(__file__).resolve().parent / "data"
OUT.mkdir(exist_ok=True)
BG = (216, 216, 216)
TRIG = "jellycrit"                      # rare token = the style handle
SUBJ = {"character__happy": "a happy cat mascot", "character__idle": "a cat mascot standing", "character__sad": "a sad crying cat mascot", "character__wow": "a surprised cat mascot",
        "hazard__bomb": "a round black bomb with a lit fuse", "hazard__spike": "a spiky hazard", "item__coin": "a shiny gold coin", "item__gem": "a faceted gem",
        "item__heart": "a red heart", "item__star": "a yellow star", "obstacle__cactus": "a small cactus", "obstacle__rock": "a grey rock",
        "tile__group-a__cherry": "a pair of cherries", "tile__group-a__grapes": "a bunch of grapes", "tile__group-a__lemon": "a lemon", "tile__group-a__strawberry": "a strawberry",
        "tile__group-b__bunny": "a cute bunny", "tile__group-b__cat": "a cute cat face", "tile__group-b__dog": "a cute dog face", "tile__group-b__frog": "a cute frog face"}
n = 0
for stem, subj in SUBJ.items():
    p = SRC / f"{stem}.png"
    if not p.exists():
        print("missing", p.name); continue
    im = Image.open(p).convert("RGBA")
    s = max(im.size)
    canvas = Image.new("RGBA", (s, s), BG + (255,))
    canvas.alpha_composite(im, ((s - im.width) // 2, (s - im.height) // 2))
    canvas.convert("RGB").resize((512, 512), Image.LANCZOS).save(OUT / f"{n:02d}.png")
    (OUT / f"{n:02d}.txt").write_text(f"{TRIG} style game sprite, {subj}, glossy jelly look, soft rounded shapes, bold outline, centered, plain light grey background")
    n += 1
(OUT / "preview_1.txt").write_text(f"{TRIG} style game sprite, a smiling pineapple, glossy jelly look, soft rounded shapes, bold outline, centered, plain light grey background")
(OUT / "preview_2.txt").write_text(f"{TRIG} style game sprite, a treasure chest, glossy jelly look, soft rounded shapes, bold outline, centered, plain light grey background")
print(n, "training images ->", OUT)

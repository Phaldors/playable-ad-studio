"""010: LoRA eğitim seti, dört flagship paketimizden (kendi ürettiğimiz + kenarı normalize edilmiş sprite'lar; üçüncü taraf veri yok).
RGBA sprite -> kare 512 px düz gri zemin (sonra yine anahtarlanır) + tek caption, nadir tetik sözcüğü `pkflag`."""
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "data"
OUT.mkdir(exist_ok=True)
BG = (216, 216, 216)
TRIG = "pkflag"
STYLE = "polished 2D mobile game sprite, glossy painted look, bold dark outline, rich saturated colours, centered, plain light grey background"
PACKS = {
    "sky-blocks-block-blast-f663": {
        "tile": lambda t: f"a glossy {t} rounded square block",
        "character": lambda t: {"idle": "a teal dragon mascot with a gold hard hat standing", "happy": "a teal dragon mascot with a gold hard hat cheering", "sad": "a teal dragon mascot with a gold hard hat sad and crying", "wow": "a teal dragon mascot with a gold hard hat surprised"}[t],
        "frame": lambda t: "an ornate gold square board frame with a hollow middle"},
    "royal-jewels-match-3-2bbd": {
        "tile": lambda t: {"ruby": "a faceted red heart ruby gem", "sapphire": "a round blue sapphire gem in a gold ring", "emerald": "a green octagon emerald gem in a gold frame", "topaz": "a golden star topaz", "amethyst": "a purple teardrop amethyst gem"}[t],
        "booster": lambda t: {"bomb": "a black round bomb with a golden crown and lit fuse", "color": "a rainbow crystal ball on a golden stand", "col": "a gold coin with a purple gem and vertical arrows", "row": "a gold coin with a cyan gem and horizontal arrows"}[t],
        "frame": lambda t: "an ornate gold and purple square board frame with a hollow middle"},
    "merge-garden-c607": {
        "tile": lambda t: "a golden trophy cup with a crown" if t == "trophy" else f"a juicy {t}",
        "character": lambda t: {"idle": "a hedgehog gardener mascot with a straw hat and blue overalls standing", "happy": "a hedgehog gardener mascot with a straw hat cheering", "sad": "a hedgehog gardener mascot with a straw hat sad and crying", "wow": "a hedgehog gardener mascot with a straw hat surprised"}[t],
        "frame": lambda t: "a wooden square board frame wrapped in leafy vines with a hollow middle"},
    "alchemist-cellar-bottle-sort-2504": {
        "character": lambda t: {"idle": "a wizard owl mascot with a purple star hat and glasses standing", "happy": "a wizard owl mascot with a purple star hat cheering", "sad": "a wizard owl mascot with a purple star hat sad and crying", "wow": "a wizard owl mascot with a purple star hat surprised"}[t]},
}
n = 0
for pack, rules in PACKS.items():
    pk = json.loads((ROOT / "assets" / pack / "pack.json").read_text())
    for a in pk["assets"]:
        if a["kind"] != "image" or a.get("frames", 1) > 1:
            continue
        tag = a["tags"][0] if a["tags"] else ""
        role = a["role"]
        key = "frame" if role == "item" and tag == "frame" else role
        if key not in rules:
            continue
        im = Image.open(ROOT / "assets" / pack / a["file"]).convert("RGBA")
        bb = im.getbbox()
        im = im.crop(bb)
        s = max(im.size) + 24
        canvas = Image.new("RGBA", (s, s), BG + (255,))
        canvas.alpha_composite(im, ((s - im.width) // 2, (s - im.height) // 2))
        canvas.convert("RGB").resize((512, 512), Image.LANCZOS).save(OUT / f"{n:02d}.png")
        (OUT / f"{n:02d}.txt").write_text(f"{TRIG} style {STYLE}, {rules[key](tag)}")
        n += 1
for i, subj in enumerate(["a smiling pineapple", "a treasure chest", "a cute fox mascot"], 1):
    (OUT / f"preview_{i}.txt").write_text(f"{TRIG} style {STYLE}, {subj}")
print(n, "images ->", OUT)

"""Single edge type: crops the halo of stone/liquid/character sprites in the pack, adds a darkened line of the same thickness based on color.
Usage: python scripts/normalize_pack_style.py PACK [--apply]   (--apply without only writes preview page)
Undo: assets.restore_image(pack, id)."""
import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from studio import assets  # noqa: E402

RULES = {"tile": (9, 13, None), "character": (5, 9, (40, 22, 44))}   # (erode kernel, dilate kernel, fixed line color)


def mean_rgb(im, mask):
    px = [p for p, m in zip(im.getdata(), mask.getdata()) if m]
    n = max(1, len(px))
    return tuple(sum(q[i] for q in px) // n for i in range(3))


def normalize(im, role):
    ke, kd, fixed = RULES[role]
    im = im.convert("RGBA")
    a = im.split()[3].point(lambda v: 255 if v > 128 else 0)
    inner = a.filter(ImageFilter.MinFilter(ke))
    edge = fixed or tuple(int(c * .38) for c in mean_rgb(im, inner))
    outer = inner.filter(ImageFilter.MaxFilter(kd))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.paste(Image.new("RGBA", im.size, edge + (255,)), mask=outer)
    body = Image.new("RGBA", im.size, (0, 0, 0, 0))
    body.paste(im, mask=inner)
    out.alpha_composite(body)
    return out


def equalize(ims):
    """Crop sprites in the same group and fit them into a common box at the same scale (eliminates large/small deviations)."""
    crops = [i.crop(i.getbbox()) for i in ims]
    tw = sorted(c.width for c in crops)[len(crops) // 2]
    th = sorted(c.height for c in crops)[len(crops) // 2]
    res = []
    for c, i in zip(crops, ims):
        c2 = c.resize((tw, th), Image.LANCZOS)   # strip liquids are forced into the common box because they stretch into the slot in-game
        canvas = Image.new("RGBA", i.size, (0, 0, 0, 0))
        canvas.paste(c2, ((i.width - c2.width) // 2, (i.height - c2.height) // 2), c2)
        res.append(canvas)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pack")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--equalize", action="store_true", help="tile grubunu ortak boyuta getir (sıvı şeritleri)")
    ap.add_argument("--out", default=".")
    a = ap.parse_args()
    root = Path("assets") / a.pack
    pk = json.loads((root / "pack.json").read_text())
    todo = [x for x in pk["assets"] if x["kind"] == "image" and x["role"] in RULES and x.get("frames", 1) == 1]
    src = [Image.open(root / x["file"]).convert("RGBA") for x in todo]
    new = [normalize(im, x["role"]) for im, x in zip(src, todo)]
    tiles = [i for i, x in enumerate(todo) if x["role"] == "tile"]
    if a.equalize and tiles:
        eq = equalize([new[i] for i in tiles])
        for i, e in zip(tiles, eq):
            new[i] = e
    W = 150
    sheet = Image.new("RGB", (W * len(todo), W * 2), (58, 52, 76))
    for i, (o, n) in enumerate(zip(src, new)):
        for r, x in enumerate((o, n)):
            t = x.copy()
            t.thumbnail((W - 8, W - 8))
            sheet.paste(t, (i * W + 4, r * W + 4), t)
    sheet.save(Path(a.out) / f"norm_{a.pack}.png")
    if a.apply:
        for x, n in zip(todo, new):
            assets.replace_image(a.pack, x["id"], n, applied=["style-normalize"])
        print("uygulandı:", len(todo))


main()

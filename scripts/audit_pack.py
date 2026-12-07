"""Checks a match-3 asset pack against a working checklist taken from common mobile match-3 production practice (not an official standard).
Usage: PYTHONPATH=. python scripts/audit_pack.py PACK_ID    (exit code 1 when a hard check fails)
Hard checks fail the run; notes only inform. Numbers cannot judge taste: look at the pictures and listen to the sounds too."""
import colorsys
import sys

import numpy as np
from PIL import Image

from studio import assets

NEED_EVENTS = ["tap", "snap", "pop", "match", "combo", "bomb", "win", "lose", "cta", "error", "music"]
NEED_BOOSTERS = ["row", "col", "bomb", "color"]


def mask(im: Image.Image) -> np.ndarray:
    return np.asarray(im.convert("RGBA").resize((64, 64)))[:, :, 3] > 40


def hue(im: Image.Image) -> float:
    a = np.asarray(im.convert("RGBA").resize((64, 64))).reshape(-1, 4)
    a = a[a[:, 3] > 200][:, :3] / 255.0
    hs = [colorsys.rgb_to_hsv(*p) for p in a if colorsys.rgb_to_hsv(*p)[1] > 0.45 and colorsys.rgb_to_hsv(*p)[2] > 0.3]
    return float(np.median([h[0] for h in hs])) if hs else 0.0


def main(pid: str, boosters: bool = True) -> int:
    p = assets.get_pack(pid)
    A = p["assets"]
    d = assets._dir(pid)
    fails, notes = [], []
    tiles = [a for a in A if a["role"] == "tile"]
    if len(tiles) < 5:
        fails.append(f"needs at least 5 tiles, has {len(tiles)}")
    ims = [Image.open(d / a["file"]) for a in tiles]
    for a, im in zip(tiles, ims):
        if boosters and (im.size[0] < 128 or im.size != (im.size[0], im.size[0])):
            fails.append(f"tile {a['tags']} is {im.size}, wants a square of at least 128 px")
        elif not boosters and (im.size[0] < 128 or im.size[1] < 64):      # liquid slabs etc. are wider than tall
            fails.append(f"tile {a['tags']} is {im.size}, wants at least 128 x 64 px")
        if not a.get("alpha"):
            fails.append(f"tile {a['tags']} has no transparent background")
    for i in range(len(ims)):
        for j in range(i + 1, len(ims)):
            mi, mj = mask(ims[i]), mask(ims[j])
            iou = (mi & mj).sum() / max(1, (mi | mj).sum())
            dh = abs(hue(ims[i]) - hue(ims[j]))
            dh = min(dh, 1 - dh)
            if boosters and iou > 0.9 and dh < 0.08:
                fails.append(f"tiles {tiles[i]['tags']} and {tiles[j]['tags']} look alike in shape (overlap {iou:.2f}) and colour (hue gap {dh:.2f})")
            elif dh < 0.08:
                notes.append(f"tiles {tiles[i]['tags']} and {tiles[j]['tags']} have close hues (gap {dh:.2f}); colour-blind players rely on shape")
    have = {t for a in A if a["role"] == "booster" for t in a["tags"]}
    for t in (NEED_BOOSTERS if boosters else ()):
        if t not in have:
            fails.append(f"missing booster '{t}'")
    bgs = [a for a in A if a["role"] == "background"]
    if not bgs:
        fails.append("no background")
    for a in bgs:
        g = np.asarray(Image.open(d / a["file"]).convert("L"), dtype=float)
        h, w = g.shape
        centre = g[h // 4:3 * h // 4, w // 4:3 * w // 4]
        if centre.std() > 38:
            notes.append(f"background centre is busy (std {centre.std():.0f}); the board sits there")
        if centre.mean() > 110:
            fails.append(f"background centre too bright ({centre.mean():.0f}); gems lose contrast")
    ev = {a["role"] for a in A if a["kind"] == "audio"}
    for e in NEED_EVENTS:
        if e not in ev:
            fails.append(f"missing sound '{e}'")
    for e in ("pop", "match", "tap"):
        n = sum(1 for a in A if a["role"] == e)
        if n < 2:
            notes.append(f"'{e}' has {n} variant; 2+ stops repetition fatigue")
    total = sum(a["bytes"] for a in A)
    if total > assets.LIMITS["pack_bytes"]:
        fails.append(f"pack is {total} bytes, over the {assets.LIMITS['pack_bytes']} limit")
    print(f"{p['name']}: {len(A)} assets, {total / 1000:.0f} KB, {len(tiles)} tiles, boosters {sorted(have)}, sounds {len(ev)} events")
    for n in notes:
        print("note:", n)
    for f in fails:
        print("FAIL:", f)
    print("PASS" if not fails else f"{len(fails)} hard check(s) failed")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1], boosters="--no-boosters" not in sys.argv))   # --no-boosters: for non-Match-3 games

"""Stage 1 of "fix assets automatically": deterministic clean-up of 2D sprites in an asset pack.

No model is involved. `analyze` measures a sprite with the same numbers the generator's quality gate uses (artgen.quality),
`fix_image` repairs what can be repaired with plain image operations, and the result is re-measured: a fix is only offered
when it reduces the number of problems. Problems that need new pixels (a sprite cut off by the canvas edge, an opaque
image with no transparency) are reported as `needs_regeneration` and left alone (stage 2).

Fixes, in this order:
  fragments    keep the main subject, drop stray specks
  shadow       remove soft translucent areas that stand away from the opaque body (cast shadows, haze)
  framing      crop to the subject and re-centre it with an even margin (too small, too large, off-centre)
  low_contrast add a thin outline in a colour that contrasts with the target background (needs the background colour)

Stage 3 (3D models, .glb): `analyze_glb` measures the model (bounding box from the glTF accessors, node transforms included; it agrees with
three.js Box3 on the demo pack) and reports how the game will scale it to its slot. The repair itself lives in the game module (`normalizeGlb`
fits a model into its slot by width, depth and height, not by height alone), so the report says "auto-fitted" rather than rewriting the file.
"""
from __future__ import annotations

import base64
import colorsys
import io
import json
import shutil
import struct
import tempfile
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter, ImageStat

from . import artgen
from . import assets as _assets

SPRITE_ROLES = ("character", "item", "hazard", "obstacle", "tile", "booster")   # not background (a scene) and not logo
MIN_CONTRAST = 2.0
SHADOW_REACH = 3          # px (at 512): a translucent fringe this close to the opaque body is kept as anti-aliasing


def _bbox(a: Image.Image):
    return a.point(lambda v: 255 if v > 40 else 0).getbbox()


def analyze(img: Image.Image, role: str, bg_hex: str | None = None, target_cover: float | None = None) -> dict:
    """{'issues': [{'id', 'fixable', 'detail'}], 'stats': {...}}. Issue ids: fragments, shadow, framing, cut_off, low_contrast, no_alpha."""
    rgba = img.convert("RGBA")
    a = rgba.getchannel("A")
    if a.getextrema()[0] >= 250:
        return {"issues": [{"id": "no_alpha", "fixable": False, "detail": "the image has no transparency (opaque background)"}], "stats": {}}
    _, st = artgen.quality(rgba, role=role, bg_hex=bg_hex, min_contrast=MIN_CONTRAST)
    if st.get("reason") == "empty":
        return {"issues": [{"id": "empty", "fixable": False, "detail": "the sprite is empty"}], "stats": st}
    w, h = a.size
    bb = _bbox(a)
    issues = []
    _, sizes, keep = _split_fragments(rgba)
    stray = sum(v for k, v in sizes.items() if k not in keep) / max(1, sum(sizes.values()))   # exactly what drop_fragments would remove
    st = dict(st, stray=round(stray, 4))
    if stray >= STRAY_MIN:
        issues.append({"id": "fragments", "fixable": True, "detail": f"loose pieces apart from the main body ({stray * 100:.1f}% of the subject): specks, sparkles or a detached shadow"})
    if st["soft"] >= 0.02:
        issues.append({"id": "shadow", "fixable": True, "detail": f"soft translucent area around the body ({st['soft'] * 100:.1f}%), usually a cast shadow"})
    touches = bb[0] <= 0 or bb[1] <= 0 or bb[2] >= w or bb[3] >= h
    if touches or st["border_alpha"] >= 4:
        issues.append({"id": "cut_off", "fixable": False, "detail": "the subject touches the edge of the image, so part of it may be cut off"})
    elif st["cover"] < 0.25 or st["cover"] > 0.97:
        issues.append({"id": "framing", "fixable": True, "detail": f"the subject fills {st['cover'] * 100:.0f}% of the frame (target 25 to 97%)"})
    else:
        cx, cy = (bb[0] + bb[2]) / 2 / w, (bb[1] + bb[3]) / 2 / h
        if abs(cx - 0.5) > 0.12 or abs(cy - 0.5) > 0.12:
            issues.append({"id": "framing", "fixable": True, "detail": "the subject is off-centre"})
    if target_cover and not any(i["id"] in ("framing", "cut_off") for i in issues) and not (OUTLIER_LOW <= st["cover"] / target_cover <= OUTLIER_HIGH):
        issues.append({"id": "size_outlier", "fixable": True, "detail": f"the subject fills {st['cover'] * 100:.0f}% of the frame while the other sprites of this role fill about {target_cover * 100:.0f}%"})
    if bg_hex and st.get("contrast", 99) < MIN_CONTRAST:
        issues.append({"id": "low_contrast", "fixable": True, "detail": f"contrast against the background is {st['contrast']}:1 (needs {MIN_CONTRAST}:1)"})
    return {"issues": issues, "stats": st}


FLAT_EDGE_FRAC = 0.45   # share of the subject's rows (or columns) that end on the same line before that side counts as a flat cut
FLAT_EDGE_TOL = 0.015   # how far from the extreme line an end may be, as a share of the subject's size


def touched_sides(img: Image.Image) -> list:
    """Sides on which the subject reaches the border of the picture (where a cut-off sprite was cut)."""
    a = img.convert("RGBA").getchannel("A")
    bb = a.getbbox()
    if not bb:
        return []
    w, h = a.size
    return [n for n, hit in (("left", bb[0] <= 0), ("top", bb[1] <= 0), ("right", bb[2] >= w), ("bottom", bb[3] >= h)) if hit]


def flat_edges(img: Image.Image) -> list:
    """Sides of the subject that end in a straight line ('left', 'right', 'top', 'bottom'): the look of a cut-off picture, even when the cut is inside the frame.
    A round object touches its extreme line on a short stretch only; used on regenerated candidates when the original was cut off."""
    a = img.convert("RGBA").getchannel("A").point(lambda v: 255 if v > 128 else 0)
    bb = a.getbbox()
    if not bb:
        return []
    sub = a.crop(bb).resize((128, 128), Image.NEAREST)
    px = sub.load()
    tol = max(1, round(FLAT_EDGE_TOL * 128))
    rows = [[x for x in range(128) if px[x, y]] for y in range(128)]
    cols = [[y for y in range(128) if px[x, y]] for x in range(128)]
    out = []
    for name, lines, pick in (("left", rows, min), ("right", rows, max), ("top", cols, min), ("bottom", cols, max)):
        ends = [pick(v) for v in lines if v]
        if not ends:
            continue
        ext = pick(ends)
        near = sum(1 for e in ends if abs(e - ext) <= tol)
        if near / 128 >= FLAT_EDGE_FRAC:
            out.append(name)
    return out


# ---------------------------------------------------------------- operations
OUTLIER_LOW, OUTLIER_HIGH = 0.6, 1.5   # a sprite this much smaller or larger than the median of its role (4 or more sprites) looks out of place in the game
MIN_PEERS = 4
KEEP_RATIO = 0.08    # a piece at least this big relative to the largest stays (an ear, a leaf, a second hand); smaller ones are dust unless they are sparkles
STRAY_MIN = 0.005   # stray pieces under 0.5% of the subject are not flagged: real packs carry near-invisible generator specks (0.1 to 0.4%) that are not worth touching
FRAG_N = 256   # thumbnail side for fragment labelling (artgen.quality uses 96, where dust vanishes)


def _labels(mask: Image.Image, n: int = FRAG_N):
    """4-neighbour component labels on an n x n thumbnail: (grid, sizes)."""
    m = mask.resize((n, n), Image.NEAREST).load()
    grid = [[0] * n for _ in range(n)]
    sizes = {}
    nxt = 1
    for y in range(n):
        for x in range(n):
            if m[x, y] and not grid[y][x]:
                grid[y][x] = nxt
                q, c = [(x, y)], 0
                while q:
                    cx, cy = q.pop()
                    c += 1
                    for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                        if 0 <= nx < n and 0 <= ny < n and m[nx, ny] and not grid[ny][nx]:
                            grid[ny][nx] = nxt
                            q.append((nx, ny))
                sizes[nxt] = c
                nxt += 1
    return grid, sizes


SPARKLE_LUMA = 0.12     # a small piece this much brighter than the main body (and at least SPARKLE_MIN bright) is a deliberate sparkle, not dust
SPARKLE_MIN = 0.55      # a cast-shadow remnant is dark; sparkles are bright even when their soft edges are translucent (measured on a real pack)
SPARKLE_SAT = 0.3       # ... and coloured: the grey or white loose pieces on the jelly tiles have saturation 0.02-0.06, the yellow sparkles 0.46-0.70. A pure white sparkle is not told from a white speck


def _luma(r, g, b):
    return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255


def _split_fragments(img: Image.Image, n: int = FRAG_N, keep_ratio: float = KEEP_RATIO):
    """(grid, sizes, keep): the labelled pieces and which ones stay. A piece stays when it is big enough (an ear, a leaf, a second hand)
    or when it is a bright, coloured sparkle. Shadow remnants and dust go."""
    rgba = img.convert("RGBA")
    grid, sizes = _labels(rgba.getchannel("A").point(lambda v: 255 if v > 40 else 0), n)
    if not sizes:
        return grid, sizes, set()
    big_id = max(sizes, key=sizes.get)
    keep = {k for k, v in sizes.items() if v >= keep_ratio * sizes[big_id]}
    px = rgba.resize((n, n), Image.NEAREST).load()
    acc = {}
    for y in range(n):
        for x in range(n):
            g = grid[y][x]
            if g and g not in keep or g == big_id:
                r, gg, b, al = px[x, y]
                t = acc.setdefault(g, [0, 0.0, 0.0])
                t[0] += 1
                t[1] += _luma(r, gg, b)
                t[2] += colorsys.rgb_to_hsv(r / 255, gg / 255, b / 255)[1]
    body_luma = acc[big_id][1] / acc[big_id][0]
    for k, (cnt, ls, sat) in acc.items():
        if k != big_id and ls / cnt >= SPARKLE_MIN and ls / cnt - body_luma >= SPARKLE_LUMA and sat / cnt >= SPARKLE_SAT:
            keep.add(k)
    return grid, sizes, keep


def drop_fragments(img: Image.Image, keep_ratio: float = KEEP_RATIO) -> Image.Image:
    """Remove dust and detached shadows; keep big pieces and deliberate sparkles (see _split_fragments)."""
    a = img.getchannel("A")
    n = FRAG_N
    grid, sizes, keep = _split_fragments(img, n, keep_ratio)
    if len(sizes) < 2:
        return img
    kept, dropped = Image.new("L", (n, n), 0), Image.new("L", (n, n), 0)
    kp, dp = kept.load(), dropped.load()
    for y in range(n):
        for x in range(n):
            g = grid[y][x]
            if g in keep:
                kp[x, y] = 255
            elif g:
                dp[x, y] = 255
    kept = kept.resize(img.size, Image.NEAREST)
    drop = dropped.resize(img.size, Image.NEAREST).filter(ImageFilter.MaxFilter(5))   # a little slack so the speck's own soft edge goes too
    allow = ImageChops.lighter(kept, ImageChops.invert(drop))                         # keep everything except the dropped pieces; kept pixels win at the borders
    out = img.copy()
    out.putalpha(ImageChops.multiply(a, allow))
    return out


def remove_shadow(img: Image.Image, reach: int = SHADOW_REACH) -> Image.Image:
    """Zero the translucent pixels that are farther than `reach` px from the opaque body."""
    a = img.getchannel("A")
    core = a.point(lambda v: 255 if v >= 235 else 0)
    near = core.filter(ImageFilter.MaxFilter(2 * reach + 1))
    out = img.copy()
    out.putalpha(ImageChops.multiply(a, near))
    return out


def reframe(img: Image.Image, pad: float = 0.08) -> Image.Image:
    bb = _bbox(img.getchannel("A"))
    if not bb:
        return img
    sub = img.crop(bb)
    side = int(max(sub.size) * (1 + 2 * pad))
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.alpha_composite(sub, ((side - sub.width) // 2, (side - sub.height) // 2))
    return canvas.resize((max(img.size), max(img.size)), Image.LANCZOS)


def lift_contrast(img: Image.Image, bg_hex: str, target: float = MIN_CONTRAST + 0.2, max_mix: float = 0.6) -> Image.Image:
    """Blend the sprite colours toward white (dark background) or near-black (light background), keeping alpha, in 10% steps until the
    measured contrast reaches `target` or max_mix is used. The gate measures the mean sprite colour, so an outline alone cannot satisfy it."""
    h = bg_hex.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    end = (255, 255, 255) if artgen._rel_lum(r, g, b) < 0.4 else (10, 14, 28)
    a = img.getchannel("A")
    rgb = img.convert("RGB")
    best = img
    for step in range(1, int(max_mix * 10) + 1):
        t = step / 10
        mixed = Image.blend(rgb, Image.new("RGB", img.size, end), t).convert("RGBA")
        mixed.putalpha(a)
        best = mixed
        if artgen.sprite_contrast(mixed, bg_hex) >= target:
            break
    return best


def outline(img: Image.Image, bg_hex: str) -> Image.Image:
    """Thin outline, white on a dark background and near-black on a light one."""
    h = bg_hex.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    dark_bg = artgen._rel_lum(r, g, b) < 0.4
    col = (248, 250, 252, 255) if dark_bg else (15, 23, 42, 255)
    k = max(2, round(0.012 * max(img.size)))
    a = img.getchannel("A")
    ring = ImageChops.subtract(a.point(lambda v: 255 if v > 40 else 0).filter(ImageFilter.MaxFilter(2 * k + 1)), a.point(lambda v: 255 if v > 40 else 0))
    layer = Image.new("RGBA", img.size, col)
    layer.putalpha(ring)
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.alpha_composite(layer)
    out.alpha_composite(img)
    return out


# ---------------------------------------------------------------- orchestration
def fix_image(img: Image.Image, role: str, bg_hex: str | None = None, target_cover: float | None = None) -> dict:
    """Analyse, repair, re-measure. {'before', 'after', 'applied', 'remaining', 'changed', 'image'}; `image` is the repaired sprite
    (the original when nothing could be improved)."""
    rgba = img.convert("RGBA")
    before = analyze(rgba, role, bg_hex, target_cover)
    ids = {i["id"] for i in before["issues"]}
    out = rgba
    applied = []
    if "fragments" in ids:
        out = drop_fragments(out); applied.append("fragments")
    if "shadow" in ids:
        out = remove_shadow(out); applied.append("shadow")
    if "framing" in ids or ("cut_off" in ids and "shadow" in ids):
        out = reframe(out); applied.append("framing")
    if "size_outlier" in ids:
        out = reframe(out, pad=(1 / target_cover - 1) / 2); applied.append("size_outlier")
    if "low_contrast" in ids and bg_hex:
        out = outline(lift_contrast(out, bg_hex), bg_hex); applied.append("low_contrast")
    after = analyze(out, role, bg_hex, target_cover)
    better = len(after["issues"]) < len(before["issues"])
    if not applied or not better:
        return {"before": before, "after": before, "applied": [], "remaining": before["issues"], "changed": False, "image": rgba}
    return {"before": before, "after": after, "applied": applied, "remaining": after["issues"], "changed": True, "image": out}


def thumb_data_url(img: Image.Image, size: int = 96) -> str:
    t = img.copy()
    t.thumbnail((size, size), Image.LANCZOS)
    b = io.BytesIO()
    t.save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def role_targets(assets_mod, pack_id: str) -> dict:
    """role -> median 'cover' of its static sprites, for roles with at least MIN_PEERS of them (an opaque or empty sprite does not count)."""
    by_role: dict = {}
    for a in assets_mod.get_pack(pack_id)["assets"]:
        if a["kind"] != "image" or a["role"] not in SPRITE_ROLES or a.get("frames", 1) > 1:
            continue
        path, _ = assets_mod.asset_path(pack_id, a["id"])
        with Image.open(path) as im:
            im.load()
            rgba = im.convert("RGBA")
            if rgba.getchannel("A").getextrema()[0] >= 250:
                continue
            ok, st = artgen.quality(rgba, role=a["role"])
            if "cover" in st:
                by_role.setdefault(a["role"], []).append(st["cover"])
    out = {}
    for role, v in by_role.items():
        if len(v) >= MIN_PEERS:
            v.sort()
            out[role] = v[len(v) // 2]
    return out


def pack_backdrop(assets_mod, pack_id: str) -> str | None:
    """Mean colour of the pack's own background picture, '#rrggbb', or None. Contrast is judged against what the sprites are drawn over; when the caller
    gives no colour, the pack's backdrop is a better reference than none (the ad's palette colour still wins when it is given)."""
    for a in assets_mod.get_pack(pack_id)["assets"]:
        if a["kind"] == "image" and a["role"] == "background":
            try:
                path, _ = assets_mod.asset_path(pack_id, a["id"])
                with Image.open(path) as im:
                    r, g, b = ImageStat.Stat(im.convert("RGB").resize((64, 64))).mean
                return "#%02x%02x%02x" % (round(r), round(g), round(b))
            except (OSError, ValueError):
                return None
    return None


def scan_pack(assets_mod, pack_id: str, bg_hex: str | None = None) -> dict:
    """Dry run over every static 2D sprite in the pack. Nothing is written."""
    bg_hex = bg_hex or pack_backdrop(assets_mod, pack_id)
    pack = assets_mod.get_pack(pack_id)
    rows = []
    skipped = 0
    targets = role_targets(assets_mod, pack_id)
    for a in pack["assets"]:
        if a["kind"] != "image" or a["role"] not in SPRITE_ROLES or a.get("frames", 1) > 1:
            skipped += 1
            continue
        path, _ = assets_mod.asset_path(pack_id, a["id"])
        with Image.open(path) as im:
            im.load()
            res = fix_image(im, a["role"], bg_hex, targets.get(a["role"]))
        row = {"id": a["id"], "role": a["role"], "label": a.get("label", ""), "changed": res["changed"],
               "issues": res["before"]["issues"], "applied": res["applied"], "remaining": res["remaining"],
               "fixed_before": bool(a.get("fixed")), "has_backup": assets_mod.has_backup(pack_id, a["id"])}
        if res["changed"]:
            row["after_preview"] = thumb_data_url(res["image"])
        rows.append(row)
    models = scan_models(assets_mod, pack_id)
    return {"pack": pack_id, "scanned": len(rows), "skipped": skipped, "assets": rows, "models": models,
            "fixable": sum(1 for r in rows if r["changed"]), "models_fixable": sum(1 for m in models if m["repairable"]),
            "needs_regeneration": sum(1 for r in rows if any(not i["fixable"] for i in r["remaining"]))}


def apply_fixes(assets_mod, pack_id: str, ids: list[str], bg_hex: str | None = None) -> dict:
    bg_hex = bg_hex or pack_backdrop(assets_mod, pack_id)
    done, failed = [], []
    pack = assets_mod.get_pack(pack_id)
    by_id = {a["id"]: a for a in pack["assets"]}
    targets = role_targets(assets_mod, pack_id)
    for aid in ids:
        a = by_id.get(aid)
        if a and a["kind"] == "model3d":
            path, _ = assets_mod.asset_path(pack_id, aid)
            rep = repair_glb(path.read_bytes(), a["role"])
            if not rep:
                failed.append({"id": aid, "error": "nothing to improve"})
                continue
            try:
                assets_mod.replace_model3d(pack_id, aid, rep[0], rep[1])
            except assets_mod.AssetError as e:
                failed.append({"id": aid, "error": str(e)})
                continue
            done.append({"id": aid, "applied": rep[1], "remaining": []})
            continue
        if not a or a["kind"] != "image" or a["role"] not in SPRITE_ROLES or a.get("frames", 1) > 1:
            failed.append({"id": aid, "error": "not a static 2D sprite"})
            continue
        path, _ = assets_mod.asset_path(pack_id, aid)
        with Image.open(path) as im:
            im.load()
            res = fix_image(im, a["role"], bg_hex, targets.get(a["role"]))
        if not res["changed"]:
            failed.append({"id": aid, "error": "nothing to improve"})
            continue
        try:
            assets_mod.replace_image(pack_id, aid, res["image"], res["applied"])
        except assets_mod.AssetError as e:
            failed.append({"id": aid, "error": str(e)})
            continue
        done.append({"id": aid, "applied": res["applied"], "remaining": [i["id"] for i in res["remaining"]]})
    return {"ok": True, "fixed": done, "failed": failed, "pack_sha": assets_mod.pack_sha(pack_id)}


# ---------------------------------------------------------------- stage 3: 3D models
SLOTS_3D = _assets.SLOTS_3D        # (max width, target height, max depth); the game fits models with the same table (Assets.fit3d)
HEAVY_TRIS = 20000          # triangles; a single-file ad should stay light


def _m4(a, b):
    """Column-major 4x4 product a*b."""
    return [sum(a[k * 4 + r] * b[c * 4 + k] for k in range(4)) for c in range(4) for r in range(4)]


def _node_matrix(n):
    if "matrix" in n:
        return list(n["matrix"])
    t, (x, y, z, w), sc = n.get("translation", [0, 0, 0]), n.get("rotation", [0, 0, 0, 1]), n.get("scale", [1, 1, 1])
    rot = [1 - 2 * (y * y + z * z), 2 * (x * y + z * w), 2 * (x * z - y * w), 0, 2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w), 0,
           2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y), 0, 0, 0, 0, 1]
    m = _m4(rot, [sc[0], 0, 0, 0, 0, sc[1], 0, 0, 0, 0, sc[2], 0, 0, 0, 0, 1])
    m[12], m[13], m[14] = t
    return m


def glb_info(raw: bytes) -> dict:
    """{'dims': (x, y, z), 'tris': n, 'meshes': n}. Raises ValueError on a file that is not a readable glTF binary."""
    if len(raw) < 20 or raw[:4] != b"glTF":
        raise ValueError("not a binary glTF file")
    try:
        n = struct.unpack("<I", raw[12:16])[0]
        j = json.loads(raw[20:20 + n])
        lo, hi, tris, meshes = [1e18] * 3, [-1e18] * 3, 0, 0
        seen = set()

        def visit(i, parent):
            nonlocal tris, meshes
            if i in seen:
                return
            seen.add(i)
            node = j["nodes"][i]
            m = _m4(parent, _node_matrix(node))
            if "mesh" in node:
                meshes += 1
                for pr in j["meshes"][node["mesh"]]["primitives"]:
                    acc = j["accessors"][pr["attributes"]["POSITION"]]
                    for cx in (acc["min"][0], acc["max"][0]):
                        for cy in (acc["min"][1], acc["max"][1]):
                            for cz in (acc["min"][2], acc["max"][2]):
                                pt = (m[0] * cx + m[4] * cy + m[8] * cz + m[12], m[1] * cx + m[5] * cy + m[9] * cz + m[13], m[2] * cx + m[6] * cy + m[10] * cz + m[14])
                                for k in range(3):
                                    lo[k], hi[k] = min(lo[k], pt[k]), max(hi[k], pt[k])
                    tris += (j["accessors"][pr["indices"]]["count"] if "indices" in pr else acc["count"]) // 3
            for c in node.get("children", []):
                visit(c, m)

        ident = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]
        for r in j["scenes"][j.get("scene", 0)]["nodes"]:
            visit(r, ident)
    except (KeyError, IndexError, TypeError, ValueError, struct.error) as e:
        raise ValueError(f"unreadable glTF ({type(e).__name__})") from None
    if meshes == 0 or lo[0] > hi[0]:
        raise ValueError("the model has no geometry")
    return {"dims": tuple(round(hi[k] - lo[k], 3) for k in range(3)), "tris": tris, "meshes": meshes}


TEX_MAX = 1024     # px; a playable ad is one file with a size budget, and a phone shows a model at a fraction of this


def _glb_parts(raw: bytes):
    """(json dict, bin bytes or b'') of a binary glTF; raises ValueError when it is not one."""
    if len(raw) < 20 or raw[:4] != b"glTF":
        raise ValueError("not a binary glTF file")
    jl = struct.unpack("<I", raw[12:16])[0]
    j = json.loads(raw[20:20 + jl])
    rest = raw[20 + jl:]
    binary = b""
    if len(rest) >= 8 and rest[4:8] == b"BIN\x00":
        n = struct.unpack("<I", rest[:4])[0]
        binary = rest[8:8 + n]
    return j, binary


def _pack_glb(j: dict, binary: bytes) -> bytes:
    body = json.dumps(j, separators=(",", ":")).encode()
    body += b" " * (-len(body) % 4)
    binary += b"\x00" * (-len(binary) % 4)
    total = 12 + 8 + len(body) + (8 + len(binary) if binary else 0)
    out = b"glTF" + struct.pack("<II", 2, total) + struct.pack("<I", len(body)) + b"JSON" + body
    return out + (struct.pack("<I", len(binary)) + b"BIN\x00" + binary if binary else b"")


def glb_textures(raw: bytes) -> list:
    """[(image index, width, height)] of the embedded textures (those stored in the binary chunk)."""
    try:
        j, binary = _glb_parts(raw)
        out = []
        for i, im in enumerate(j.get("images", [])):
            bv = j["bufferViews"][im["bufferView"]]
            with Image.open(io.BytesIO(binary[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv["byteLength"]])) as t:
                out.append((i, t.width, t.height))
        return out
    except (ValueError, KeyError, IndexError, TypeError, OSError, struct.error):
        return []


def shrink_textures(raw: bytes, max_px: int = TEX_MAX) -> tuple[bytes, int] | None:
    """Downscale embedded textures larger than max_px (keeping format and aspect) and rebuild the binary chunk. Returns (new bytes, how many) or None."""
    try:
        j, binary = _glb_parts(raw)
        views = j["bufferViews"]
        replace = {}
        for im in j.get("images", []):
            bv = j["bufferViews"][im["bufferView"]]
            data = binary[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv["byteLength"]]
            with Image.open(io.BytesIO(data)) as t:
                t.load()
                if max(t.size) <= max_px:
                    continue
                k = max_px / max(t.size)
                small = t.resize((max(1, round(t.width * k)), max(1, round(t.height * k))), Image.LANCZOS)
                buf = io.BytesIO()
                fmt = "PNG" if (im.get("mimeType") or "").endswith("png") or t.format == "PNG" else "JPEG"
                small.convert("RGBA" if fmt == "PNG" else "RGB").save(buf, fmt, **({"quality": 85} if fmt == "JPEG" else {}))
                replace[im["bufferView"]] = buf.getvalue()
        if not replace:
            return None
        new_bin, pos = bytearray(), 0
        for idx, bv in enumerate(views):
            chunk = replace.get(idx, binary[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv["byteLength"]])
            new_bin += b"\x00" * (-len(new_bin) % 4)
            pos = len(new_bin)
            new_bin += chunk
            bv["byteOffset"], bv["byteLength"] = pos, len(chunk)
        j["buffers"][0]["byteLength"] = len(new_bin)
        return _pack_glb(j, bytes(new_bin)), len(replace)
    except (ValueError, KeyError, IndexError, TypeError, OSError, struct.error):
        return None


_CT = {5120: "b", 5121: "B", 5122: "h", 5123: "H", 5125: "I", 5126: "f"}
_NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT2": 4, "MAT3": 9, "MAT4": 16}


def _read_accessor(j: dict, binary: bytes, idx: int):
    """numpy array (count, components) of a plain (non-sparse) accessor, honouring the buffer view's stride."""
    import numpy as np
    acc = j["accessors"][idx]
    if "sparse" in acc or "bufferView" not in acc:
        raise ValueError("sparse accessor")
    bv = j["bufferViews"][acc["bufferView"]]
    dt = np.dtype("<" + _CT[acc["componentType"]])
    n = _NCOMP[acc["type"]]
    stride = bv.get("byteStride") or dt.itemsize * n
    base = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    raw = np.frombuffer(binary, dtype=np.uint8, count=stride * (acc["count"] - 1) + dt.itemsize * n, offset=base)
    rows = np.lib.stride_tricks.as_strided(raw, shape=(acc["count"], dt.itemsize * n), strides=(stride, 1))
    return np.ascontiguousarray(rows).view(dt).reshape(acc["count"], n)


def simplify_glb(raw: bytes, max_tris: int = HEAVY_TRIS) -> tuple[bytes, dict] | None:
    """Reduce the triangle count of a heavy model to about `max_tris` with meshoptimizer (an optional dependency; None when it is missing, the file is
    compressed or has a shape this does not handle). Only positions drive the error (the package's attribute-aware call does not work), so a very strong reduction can stretch a texture along UV seams; vertices
    that are no longer used are dropped and every accessor and buffer view that nothing refers to is removed, so the file really gets smaller.
    Returns (new bytes, {'before', 'after', 'bytes_before', 'bytes_after'}) or None."""
    try:
        import meshoptimizer as mo
        import numpy as np
    except ImportError:
        return None
    try:
        j, binary = _glb_parts(raw)
        if len(j.get("buffers", [])) != 1 or j.get("extensionsRequired") or any(sk.get("extensions") for sk in j.get("skins", [])):
            return None
        prims = [pr for m in j.get("meshes", []) for pr in m["primitives"]]
        tris = lambda pr: (j["accessors"][pr["indices"]]["count"] if "indices" in pr else j["accessors"][pr["attributes"]["POSITION"]]["count"]) // 3  # noqa: E731
        total = sum(tris(pr) for pr in prims)
        if total <= max_tris:
            return None
        ratio = max_tris / total
        simplified = 0
        for pr in prims:
            t = tris(pr)
            if t < 300 or pr.get("mode", 4) != 4 or "indices" not in pr or pr.get("extensions"):
                continue
            pos = _read_accessor(j, binary, pr["attributes"]["POSITION"]).astype(np.float32)
            idx = _read_accessor(j, binary, pr["indices"]).astype(np.uint32).ravel()
            target = max(3 * 100, int(len(idx) * ratio) // 3 * 3)
            dest = np.zeros(len(idx), dtype=np.uint32)
            n = mo.simplify(dest, idx, pos, target_index_count=target, target_error=0.02)
            new_idx = dest[:n]
            if n < 9 or n >= len(idx):
                continue
            used, inverse = np.unique(new_idx, return_inverse=True)
            groups = [("attributes", pr["attributes"])] + [("target", t_) for t_ in pr.get("targets", [])]
            for _, group in groups:
                for name, ai in list(group.items()):
                    arr = _read_accessor(j, binary, ai)[used]
                    old = j["accessors"][ai]
                    dt = np.dtype("<" + _CT[old["componentType"]])
                    j["bufferViews"].append({"buffer": 0, "byteLength": arr.size * dt.itemsize, "target": 34962, "_data": arr.astype(dt).tobytes()})
                    new = {k: v for k, v in old.items() if k not in ("bufferView", "byteOffset", "min", "max", "count")}
                    new.update(bufferView=len(j["bufferViews"]) - 1, count=len(used))
                    if name == "POSITION":
                        arr32 = arr.astype(np.float32)
                        new["min"], new["max"] = arr32.min(axis=0).tolist(), arr32.max(axis=0).tolist()
                    j["accessors"].append(new)
                    group[name] = len(j["accessors"]) - 1
            ict, idt = (5123, "<u2") if len(used) < 65535 else (5125, "<u4")
            data = inverse.astype(idt).tobytes()
            j["bufferViews"].append({"buffer": 0, "byteLength": len(data), "target": 34963, "_data": data})
            j["accessors"].append({"bufferView": len(j["bufferViews"]) - 1, "componentType": ict, "count": int(n), "type": "SCALAR"})
            pr["indices"] = len(j["accessors"]) - 1
            simplified += 1
        if not simplified:
            return None
        # drop accessors nothing refers to, then buffer views nothing refers to, and rebuild the binary chunk
        refs = set()
        for m in j["meshes"]:
            for pr in m["primitives"]:
                refs.update(pr["attributes"].values())
                if "indices" in pr:
                    refs.add(pr["indices"])
                for t_ in pr.get("targets", []):
                    refs.update(t_.values())
        for an in j.get("animations", []):
            for sm in an.get("samplers", []):
                refs.update((sm["input"], sm["output"]))
        for sk in j.get("skins", []):
            if "inverseBindMatrices" in sk:
                refs.add(sk["inverseBindMatrices"])
        keep = sorted(refs)
        amap = {o: i for i, o in enumerate(keep)}
        accessors = [j["accessors"][o] for o in keep]
        for m in j["meshes"]:
            for pr in m["primitives"]:
                pr["attributes"] = {k: amap[v] for k, v in pr["attributes"].items()}
                if "indices" in pr:
                    pr["indices"] = amap[pr["indices"]]
                for t_ in pr.get("targets", []):
                    for k in list(t_):
                        t_[k] = amap[t_[k]]
        for an in j.get("animations", []):
            for sm in an.get("samplers", []):
                sm["input"], sm["output"] = amap[sm["input"]], amap[sm["output"]]
        for sk in j.get("skins", []):
            if "inverseBindMatrices" in sk:
                sk["inverseBindMatrices"] = amap[sk["inverseBindMatrices"]]
        used_bv = {a["bufferView"] for a in accessors if "bufferView" in a} | {im["bufferView"] for im in j.get("images", []) if "bufferView" in im}
        for a in accessors:
            if "sparse" in a:
                return None
        new_bin, bvmap, views = bytearray(), {}, []
        for ob, bv in enumerate(j["bufferViews"]):
            if ob not in used_bv:
                continue
            chunk = bv.pop("_data", None)
            if chunk is None:
                chunk = binary[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv["byteLength"]]
            new_bin += b"\x00" * (-len(new_bin) % 4)
            bv["byteOffset"], bv["byteLength"] = len(new_bin), len(chunk)
            new_bin += chunk
            bvmap[ob] = len(views)
            views.append(bv)
        for a in accessors:
            if "bufferView" in a:
                a["bufferView"] = bvmap[a["bufferView"]]
        for im in j.get("images", []):
            if "bufferView" in im:
                im["bufferView"] = bvmap[im["bufferView"]]
        j["accessors"], j["bufferViews"] = accessors, views
        j["buffers"][0]["byteLength"] = len(new_bin)
        out = _pack_glb(j, bytes(new_bin))
        after = glb_info(out)["tris"]
        return out, {"before": glb_info(raw)["tris"], "after": after, "bytes_before": len(raw), "bytes_after": len(out)}
    except (ValueError, KeyError, IndexError, TypeError, OSError, struct.error):
        return None


def repair_glb(raw: bytes, role: str) -> tuple[bytes, list] | None:
    """Everything the Studio can fix in a model file: textures over TEX_MAX are downscaled and the slot fit is baked in. (bytes, applied ids) or None."""
    out, applied = raw, []
    sh = shrink_textures(out)
    if sh:
        out = sh[0]
        applied.append("big_textures")
    sim = simplify_glb(out)
    if sim:
        out = sim[0]
        applied.append("heavy")
    fit = fit_glb(out, role)
    if fit:
        out = fit[0]
        applied.append("oversize")
    return (out, applied) if applied else None


def _have_meshopt() -> bool:
    try:
        import meshoptimizer  # noqa: F401
        import numpy  # noqa: F401
        return True
    except ImportError:
        return False


def analyze_glb(raw: bytes, role: str) -> dict:
    """{'issues': [{'id', 'fixable', 'detail', 'auto'}], 'stats': {...}}. `auto` = handled by the game at render time (nothing is written to the file)."""
    try:
        info = glb_info(raw)
    except ValueError as e:
        return {"issues": [{"id": "bad_glb", "fixable": False, "auto": False, "detail": str(e)}], "stats": {}}
    x, y, z = info["dims"]
    issues = []
    stats = {"dims": [x, y, z], "tris": info["tris"]}
    slot = SLOTS_3D.get(role)
    if y < 0.01 * max(x, z, 1e-6):
        issues.append({"id": "flat", "fixable": True, "auto": True, "detail": "the model is almost flat; the game sizes it by its footprint, not its height"})
    if slot:
        mw, th, md = slot
        scale = min(th / max(y, 1e-6), mw / max(x, 1e-6), md / max(z, 1e-6))
        old = th / max(y, 1e-6)                                   # what a height-only fit would have done
        stats.update(slot=[mw, th, md], fit_scale=round(scale, 3), fit_dims=[round(x * scale, 2), round(y * scale, 2), round(z * scale, 2)])
        if abs(scale - 1) > 0.02 and scale < old * 0.98:          # width or depth is the limit; a file already baked to its slot has scale 1
            issues.append({"id": "oversize", "fixable": True, "auto": True,
                           "detail": f"sized by height alone it would be {old * x:.2f} x {old * z:.2f} wide; the game fits it to {mw} x {md}"})
    big = [(w, h) for _, w, h in glb_textures(raw) if max(w, h) > TEX_MAX]
    if big:
        issues.append({"id": "big_textures", "fixable": True, "auto": False,
                       "detail": f"{len(big)} texture(s) up to {max(max(w, h) for w, h in big)} px; repair downscales them to {TEX_MAX} px (the ad is one file with a size budget)"})
    if info["tris"] > HEAVY_TRIS:
        can = _have_meshopt()
        issues.append({"id": "heavy", "fixable": can, "auto": False,
                       "detail": f"{info['tris']:,} triangles; keep a playable ad under about {HEAVY_TRIS:,}" + ("; repair simplifies it" if can else " (install meshoptimizer to simplify it automatically)")})
    return {"issues": issues, "stats": stats}


def fit_glb(raw: bytes, role: str) -> tuple[bytes, float] | None:
    """Bake the slot fit into the file: a new root node with a uniform scale wraps the scene, so the model keeps its parts and animations.
    Returns (new bytes, scale), or None when the model is unreadable, has no slot, or already fits."""
    slot = SLOTS_3D.get(role)
    try:
        info = glb_info(raw)
        jl = struct.unpack("<I", raw[12:16])[0]
        j = json.loads(raw[20:20 + jl])
        rest = raw[20 + jl:]
    except (ValueError, struct.error, IndexError):
        return None
    if not slot:
        return None
    x, y, z = info["dims"]
    scale = min(slot[1] / max(y, 1e-6), slot[0] / max(x, 1e-6), slot[2] / max(z, 1e-6))
    if abs(scale - 1) <= 0.02:
        return None
    sc = j["scenes"][j.get("scene", 0)]
    j["nodes"].append({"name": "slot_fit", "scale": [round(scale, 6)] * 3, "children": list(sc["nodes"])})
    sc["nodes"] = [len(j["nodes"]) - 1]
    body = json.dumps(j, separators=(",", ":")).encode()
    body += b" " * (-len(body) % 4)
    return b"glTF" + struct.pack("<II", 2, 20 + len(body) + len(rest)) + struct.pack("<I", len(body)) + b"JSON" + body + rest, scale


def scan_models(assets_mod, pack_id: str) -> list:
    out = []
    for a in assets_mod.get_pack(pack_id)["assets"]:
        if a["kind"] != "model3d":
            continue
        path, _ = assets_mod.asset_path(pack_id, a["id"])
        res = analyze_glb(path.read_bytes(), a["role"])
        out.append({"id": a["id"], "role": a["role"], "label": a.get("label", ""), "issues": res["issues"], "stats": res["stats"],
                    "repairable": any(i["id"] in ("oversize", "big_textures", "heavy") and i.get("fixable") for i in res["issues"]), "has_backup": assets_mod.has_backup(pack_id, a["id"]),
                    "fixed_before": bool(a.get("fixed"))})
    return out


# ---------------------------------------------------------------- verify in the real ad
def gate_failures(raw_cfg: dict) -> set:
    """Render the ad from a Tweaker config in headless Chrome and return the names of the gates that fail (info_* gates do not count)."""
    from playwright.sync_api import sync_playwright

    from . import gates, render
    from .config import AdConfig
    cfg_d = dict(raw_cfg)
    cfg_d.pop("asset_sha", None)                       # the pack changes on purpose; the G17 freshness check must not judge a repair
    if cfg_d.get("asset_pack") is None:
        cfg_d["asset_pack"] = ""
    html = render.render_html(AdConfig.model_validate(cfg_d))
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tf:
        tf.write(html)
        path = Path(tf.name)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chrome", headless=True)
            res = gates.check_file(browser, path)
            browser.close()
    finally:
        path.unlink(missing_ok=True)
    return {k for k, ok in (res.get("flat") or {}).items() if not ok and not k.startswith("info_")}


def apply_fixes_verified(assets_mod, pack_id: str, ids: list[str], bg_hex: str | None, raw_cfg: dict, gate_fn=None) -> dict:
    """apply_fixes, then run the real ad's gates before and after. If the repair makes a gate fail that passed before, the pack is put back
    exactly as it was (the whole pack folder is snapshotted first, so an earlier repair is not undone by accident)."""
    gate_fn = gate_fn or gate_failures
    cfg = dict(raw_cfg, asset_pack=pack_id)
    before = gate_fn(cfg)
    src = assets_mod._dir(pack_id)
    with tempfile.TemporaryDirectory() as tmp:
        snap = Path(tmp) / "pack"
        shutil.copytree(src, snap)
        res = apply_fixes(assets_mod, pack_id, ids, bg_hex)
        if not res["fixed"]:
            res["verify"] = {"before": sorted(before), "after": sorted(before), "new": [], "reverted": False}
            return res
        after = gate_fn(cfg)
        new = sorted(after - before)
        if new:
            shutil.rmtree(src)
            shutil.copytree(snap, src)
            res = {"ok": True, "fixed": [], "failed": [{"id": f["id"], "error": "reverted: the repair broke " + ", ".join(new)} for f in res["fixed"]] + res["failed"],
                   "pack_sha": assets_mod.pack_sha(pack_id)}
        res["verify"] = {"before": sorted(before), "after": sorted(after), "new": new, "reverted": bool(new)}
        return res


def scan_one(assets_mod, pack_id: str, rec: dict) -> list:
    """Problems of one just-uploaded asset as [{'id', 'detail'}] (sprites and 3D models; other kinds have none). Used to warn at upload time."""
    try:
        path, _ = assets_mod.asset_path(pack_id, rec["id"])
        if rec["kind"] == "image" and rec["role"] in SPRITE_ROLES and rec.get("frames", 1) == 1:
            with Image.open(path) as im:
                im.load()
                res = analyze(im, rec["role"], None)
            return [{"id": i["id"], "detail": i["detail"]} for i in res["issues"]]
        if rec["kind"] == "model3d":
            return [{"id": i["id"], "detail": i["detail"]} for i in analyze_glb(path.read_bytes(), rec["role"])["issues"] if not i.get("auto")]
    except Exception:  # noqa: BLE001 - a scan problem must never fail an upload
        return []
    return []

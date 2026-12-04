"""Art generation: local FLUX.2 klein base 4B (mflux + optional style LoRA) generates 2D painterly game sprites and scenes;
this module keys out the flat backdrop for foreground roles (soft alpha), runs a deterministic quality + contrast gate,
and imports passing assets into an artist asset pack so every game module can use them.

Generation runs in a separate venv (~/pa_lora/venv, mflux) as a subprocess; the studio venv needs no ML packages.
No cloud calls, no silent downloads.
"""
from __future__ import annotations

import argparse
import io
import json
import os
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageFilter, ImageStat

ROOT = Path(__file__).resolve().parent.parent
LAB = ROOT / "experiments" / "009-style-lora"
VENV = Path(os.environ.get("PA_LORA_VENV") or Path.home() / "pa_lora" / "venv")   # outside the Drive-synced folder (torch has tens of thousands of files)
TRIGGER = "jellycrit"
STYLE_TAIL = "glossy jelly look, soft rounded shapes, bold outline, centered with a wide empty margin around it, plain light grey background"

STYLES = {
    "raw": lambda subj: subj,
    "royal2d": lambda subj: (
        f"{subj}, hand-painted 2D mobile game sprite, rich layered shading, warm rim light, "
        f"soft dark violet outline, painterly depth, no 3D render, no glossy plastic, "
        f"centered with a wide empty margin around it, plain light grey background"
    ),
    "jelly2d": lambda subj: (
        f"{TRIGGER} style 2D mobile game sprite, {subj}, soft painterly shading, warm bounce light, "
        f"clean navy outline, cohesive hand-drawn depth, no 3D plastic, "
        f"centered with a wide empty margin around it, plain light grey background"
    ),
    "2d": lambda subj: f"{TRIGGER} style game sprite, {subj}, {STYLE_TAIL}",
    "3d": lambda subj: f"jelly3d style game asset, 3d rendered, {subj}, glossy clay look, soft studio lighting, centered with a wide empty margin around it, plain light grey background",
}

BG_STYLES = {
    "raw": lambda subj: subj,
    "royal2d": lambda subj: (
        f"hand-painted 2D mobile game background scene, {subj}, rich layered atmospheric depth, "
        f"warm painterly lighting, uncluttered top and bottom edges for UI, no text, no watermark, no 3D plastic"
    ),
    "jelly2d": lambda subj: (
        f"{TRIGGER} style hand-painted 2D mobile game background scene, {subj}, soft pastel atmospheric layers, "
        f"warm sky light, uncluttered top and bottom edges for UI, no text, no watermark, no 3D plastic"
    ),
}


def prompt_for(subject: str, style: str = "raw", role: str = "tile") -> str:
    if style not in STYLES:
        raise ValueError(f"unknown style '{style}' (choose from: {', '.join(STYLES)})")
    if style == "raw":
        return subject
    if role == "background":
        low = subject.lower()
        if any(k in low for k in ("seamless", "tileable", "texture", "floor", "top-down", "overhead", "albedo", "brick", "marble", "parquet", "zemin", "fayans")):
            return (
                f"orthographic flat 2D seamless albedo texture map, {subject}, "
                "100% uniform even flat lighting edge-to-edge across the entire frame, "
                "no perspective, no horizon, no walls, no room, no vignette, no spotlight, no shadows, no text"
            )
        fn = BG_STYLES.get(style, BG_STYLES["royal2d"])
        return fn(subject)
    return STYLES[style](subject)


def mflux_ready() -> tuple[bool, str]:
    """Check whether the local mflux generator binary is available (never downloads anything)."""
    bin_path = VENV / "bin" / "mflux-generate-flux2"
    if bin_path.exists():
        return True, str(bin_path)
    return False, f"mflux binary not found at {bin_path} (install mflux in {VENV} or set PA_LORA_VENV)"


def _rel_lum(r: float, g: float, b: float) -> float:
    def lin(c: float) -> float:
        c = max(0.0, min(1.0, c))
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def sprite_contrast(img_rgba: Image.Image, bg_hex: str) -> float:
    """WCAG contrast ratio between the opaque foreground sprite pixels and a target hex background/tile colour."""
    h = bg_hex.lstrip("#")
    if len(h) != 6:
        raise ValueError(f"invalid hex colour: {bg_hex}")
    br, bg_c, bb = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    bg_l = _rel_lum(br, bg_c, bb)
    rgba = img_rgba.convert("RGBA").resize((64, 64), Image.BILINEAR)
    pts = [(r / 255.0, g / 255.0, b / 255.0) for r, g, b, a in rgba.getdata() if a > 120]
    if not pts:
        return 1.0
    mr = sum(p[0] for p in pts) / len(pts)
    mg = sum(p[1] for p in pts) / len(pts)
    mb = sum(p[2] for p in pts) / len(pts)
    fg_l = _rel_lum(mr, mg, mb)
    hi, lo = max(fg_l, bg_l), min(fg_l, bg_l)
    return round((hi + 0.05) / (lo + 0.05), 2)


def _bg_color(rgb: Image.Image) -> tuple:
    """Backdrop colour = per-channel median of the border pixels (the generator does not always paint exactly the flat grey we asked for)."""
    w, h = rgb.size
    px = rgb.load()
    pts = [px[x, y] for x in range(0, w, 4) for y in (0, h - 1)] + [px[x, y] for y in range(0, h, 4) for x in (0, w - 1)]
    return tuple(sorted(p[c] for p in pts)[len(pts) // 2] for c in range(3))


def key_out(img: Image.Image, tol: int = 22, soft: int = 26, fit: bool = True, pad: float = 0.08, size: int = 512) -> Image.Image:
    """Backdrop -> transparent (soft alpha from the colour distance to the estimated backdrop), 1px erode + blur against halos; then, if fit, crop to the subject
    and centre it on a square canvas with `pad` margin so sprites of any generated size come out equally framed."""
    rgb = img.convert("RGB")
    bg = _bg_color(rgb)
    px = rgb.load()
    w, h = rgb.size
    # candidate backdrop = pixels close to the backdrop colour; only candidates CONNECTED to the border are removed (interior highlights stay opaque)
    cand = [[max(abs(px[x, y][0] - bg[0]), abs(px[x, y][1] - bg[1]), abs(px[x, y][2] - bg[2])) for x in range(w)] for y in range(h)]
    seen = bytearray(w * h)
    stack = [(x, y) for x in range(w) for y in (0, h - 1)] + [(x, y) for y in range(h) for x in (0, w - 1)]
    for x, y in stack:
        seen[y * w + x] = 1
    while stack:
        x, y = stack.pop()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h and not seen[ny * w + nx] and cand[ny][nx] <= tol + soft:
                seen[ny * w + nx] = 1
                stack.append((nx, ny))
    for y0 in range(h):                                        # enclosed regions that match the backdrop exactly (ring/donut holes): remove when large enough
        for x0 in range(w):
            if not seen[y0 * w + x0] and cand[y0][x0] <= tol:
                comp, st2 = [], [(x0, y0)]
                seen[y0 * w + x0] = 2
                while st2:
                    x, y = st2.pop(); comp.append((x, y))
                    for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                        if 0 <= nx < w and 0 <= ny < h and not seen[ny * w + nx] and cand[ny][nx] <= tol:
                            seen[ny * w + nx] = 2; st2.append((nx, ny))
                if len(comp) < 0.0025 * w * h:
                    for x, y in comp:
                        seen[y * w + x] = 0                 # too small: a highlight or detail, keep opaque
    a = Image.new("L", (w, h), 255)
    ap = a.load()
    for y in range(h):
        row = cand[y]
        for x in range(w):
            if seen[y * w + x] and (x, y):
                d = row[x]
                ap[x, y] = 0 if d <= tol else int(255 * (d - tol) / soft)
    a = a.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
    out = rgb.convert("RGBA")
    out.putalpha(a)
    if fit:
        bbox = a.point(lambda v: 255 if v > 40 else 0).getbbox()
        if bbox:
            sub = out.crop(bbox)
            side = int(max(sub.size) * (1 + 2 * pad))
            canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
            canvas.alpha_composite(sub, ((side - sub.width) // 2, (side - sub.height) // 2))
            out = canvas.resize((size, size), Image.LANCZOS)
    return out


def _components(mask: Image.Image, n: int = 96):
    """Connected-component sizes of a binary mask (4-neighbour BFS on an n x n thumbnail)."""
    m = mask.resize((n, n), Image.NEAREST).load()
    seen, sizes = set(), []
    for y in range(n):
        for x in range(n):
            if m[x, y] and (x, y) not in seen:
                q, c = [(x, y)], 0
                seen.add((x, y))
                while q:
                    cx, cy = q.pop()
                    c += 1
                    for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                        if 0 <= nx < n and 0 <= ny < n and m[nx, ny] and (nx, ny) not in seen:
                            seen.add((nx, ny)); q.append((nx, ny))
                sizes.append(c)
    return sorted(sizes, reverse=True)


BG_MIN_STD = 3.0   # was 12.0, which rejected deliberately smooth seamless textures (std 4-7) from the raw style


def quality(img_rgba: Image.Image, role: str = "tile", bg_hex: str | None = None, min_contrast: float = 2.0) -> tuple[bool, dict]:
    """Gate: for foreground roles check subject size, margin, one connected subject, clean keyed border, and optional
    per-sprite contrast against target tile/background hex. For `background`, check dimensions and non-flat variance (BG_MIN_STD: a flat fill is ~0, smooth textures measure ~4-7 and must pass)."""
    if role == "background":
        rgb = img_rgba.convert("RGB")
        w, h = rgb.size
        std = sum(ImageStat.Stat(rgb).stddev) / 3.0
        stats = {"width": w, "height": h, "std": round(std, 1)}
        return (w >= 256 and h >= 256 and std >= BG_MIN_STD), stats
    a = img_rgba.getchannel("A")
    w, h = a.size
    mask = a.point(lambda v: 255 if v > 40 else 0)
    bbox = mask.getbbox()
    if not bbox:
        return False, {"reason": "empty"}
    cover = max((bbox[2] - bbox[0]) / w, (bbox[3] - bbox[1]) / h)
    border = [a.getpixel((x, y)) for x in range(0, w, 8) for y in (0, h - 1)] + [a.getpixel((x, y)) for y in range(0, h, 8) for x in (0, w - 1)]
    border_alpha = sum(border) / len(border)
    semi = a.point(lambda v: 255 if 20 < v < 235 else 0).filter(ImageFilter.MinFilter(7))   # thin anti-aliased edges vanish; wide soft areas (cast shadows) survive
    soft_ratio = sum(1 for v in semi.getdata() if v) / max(1, sum(1 for v in a.getdata() if v > 40))
    comps = _components(mask)
    main = comps[0] / max(1, sum(comps))
    stats = {"cover": round(cover, 2), "border_alpha": round(border_alpha, 1), "main_component": round(main, 2), "fragments": len([c for c in comps if c > 12]), "soft": round(soft_ratio, 3)}
    ok = 0.25 <= cover <= 0.97 and border_alpha < 4 and main >= 0.9 and soft_ratio < 0.02 and bbox[0] > 0 and bbox[1] > 0 and bbox[2] < w and bbox[3] < h
    if bg_hex:
        cr = sprite_contrast(img_rgba, bg_hex)
        stats["contrast"] = cr
        ok = ok and cr >= min_contrast
    return ok, stats


def generate(subject: str, out: Path, lora: Path | None = None, seed: int = 1, steps: int = 30, size: int = 512, guidance: float = 3.0, style: str = "royal2d", role: str = "tile") -> Path:
    ready, info = mflux_ready()
    if not ready:
        raise RuntimeError(info)
    w, h = (768, 512) if role == "background" else (size, size)
    cmd = [info, "--model", "flux2-klein-base-4b", "--prompt", prompt_for(subject, style, role=role), "--seed", str(seed),
           "--steps", str(steps), "--width", str(w), "--height", str(h), "--guidance", str(guidance), "--output", str(out)]
    if lora:
        cmd += ["--lora-paths", str(lora), "--lora-scales", "1.0"]
    subprocess.run(cmd, check=True)
    return out


def subjects_for_brief(brief, module: str | None = None) -> dict[str, str]:
    """Derive a compact, cohesive role -> subject prompt map from a Brief so pipeline --generate-assets needs no manual JSON."""
    name = (getattr(brief, "game_name", "") or "casual game").strip()
    genre = (getattr(brief, "genre", "") or "puzzle").strip().lower()
    mech = (getattr(brief, "core_mechanic", "") or "").strip()
    ctx = f"{name} ({genre})"
    if module in ("match3", "memory", "merge_up", "block_blast") or "match" in genre or "puzzle" in genre:
        return {
            "tile:0": f"ruby heart gem for {ctx}",
            "tile:1": f"emerald diamond gem for {ctx}",
            "tile:2": f"bright sky-blue cyan star crystal for {ctx}",
            "tile:3": f"amber sun coin for {ctx}",
            "character:idle": f"friendly mascot hero for {ctx}, calm smile, front view",
            "character:happy": f"friendly mascot hero for {ctx}, joyful cheering smile, starry eyes, front view",
            "character:sad": f"friendly mascot hero for {ctx}, worried sad expression, drooping ears, front view",
            "background": f"storybook backdrop for {ctx}, {mech[:60]}".rstrip(", "),
        }
    return {
        "character:idle": f"friendly mascot hero for {ctx}, calm smile, front view",
        "character:happy": f"friendly mascot hero for {ctx}, joyful cheering smile, front view",
        "character:sad": f"friendly mascot hero for {ctx}, worried sad expression, front view",
        "item": f"collectible golden star reward for {ctx}",
        "hazard": f"cartoon spiky bomb hazard for {ctx}",
        "obstacle": f"wooden crate obstacle for {ctx}",
        "background": f"storybook backdrop for {ctx}, {mech[:60]}".rstrip(", "),
    }


def import_into_pack(pack_id: str, subjects: dict[str, str], lora: Path | None = None, workdir: Path | None = None, seeds=(1, 2, 3), log=print,
                     style: str = "royal2d", bg_hex: str | None = None, min_contrast: float = 2.0, generator=None) -> dict:
    """subjects: {role[:tag]: subject text} (role = character | item | hazard | obstacle | tile | background).
    Best passing image per subject goes into the pack via studio.assets.add_image."""
    from . import assets
    gen = generator or generate
    wd = Path(workdir) if workdir else Path(tempfile.mkdtemp(prefix="pa_artgen_"))
    wd.mkdir(parents=True, exist_ok=True)
    report = {}
    for i, (role_label, subject) in enumerate(subjects.items()):
        role = role_label.split(":")[0]
        got = None
        last_stats = {}
        for seed in seeds:
            raw_path = gen(subject, wd / f"{i:02d}_{seed}.png", lora, seed=seed, style=style, role=role)
            img = Image.open(raw_path)
            processed = img.convert("RGB") if role == "background" else key_out(img)
            ok, st = quality(processed, role=role, bg_hex=bg_hex if role != "background" else None, min_contrast=min_contrast)
            last_stats = st
            log(f"{role_label} seed {seed}: {'ok' if ok else 'rejected'} {st}")
            if ok:
                buf = io.BytesIO()
                processed.save(buf, "PNG")
                got = (buf.getvalue(), st)
                break
        if got:
            raw_tag = role_label.split(":", 1)[1] if ":" in role_label else ""
            tag = raw_tag if (raw_tag and not raw_tag.isdigit()) else None
            assets.add_image(pack_id, got[0], role, tags=[tag] if tag else [], label=subject[:30])
        report[role_label] = {"imported": bool(got), **(got[1] if got else last_stats)}
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate local AI sprites/scenes into a Playable Ad Studio asset pack.")
    ap.add_argument("--pack", required=True, help="Existing asset pack id")
    ap.add_argument("--spec", help="JSON file with {role[:tag]: subject} mapping")
    ap.add_argument("--brief", help="Brief JSON file to derive default subjects from")
    ap.add_argument("--style", default="royal2d", choices=list(STYLES))
    ap.add_argument("--lora", help="Optional LoRA adapter path")
    ap.add_argument("--bg-hex", help="Optional hex colour to enforce per-sprite contrast against (e.g. #4a2c8a)")
    ap.add_argument("--seeds", default="1,2,3", help="Comma-separated seed attempts per subject")
    ap.add_argument("--workdir", help="Optional directory for intermediate PNGs")
    a = ap.parse_args()
    if a.spec:
        subjects = json.loads(Path(a.spec).read_text(encoding="utf-8"))
    elif a.brief:
        from .brief import Brief
        b = Brief.model_validate(json.loads(Path(a.brief).read_text(encoding="utf-8")))
        subjects = subjects_for_brief(b)
    else:
        ap.error("provide either --spec or --brief")
    seeds = tuple(int(s.strip()) for s in a.seeds.split(",") if s.strip())
    lora = Path(a.lora) if a.lora else None
    rep = import_into_pack(a.pack, subjects, lora=lora, workdir=Path(a.workdir) if a.workdir else None,
                           seeds=seeds, style=a.style, bg_hex=a.bg_hex)
    ok_n = sum(1 for v in rep.values() if v.get("imported"))
    print(f"Artgen complete: {ok_n}/{len(rep)} imported into pack {a.pack}")
    return 0 if ok_n > 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())

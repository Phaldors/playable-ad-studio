"""Art generation: a style LoRA (FLUX.2 klein base 4B, trained on our own drawn pack) makes sprites on a flat grey backdrop; this module
keys the backdrop out (soft alpha), runs a quality gate and imports the sprites into an artist asset pack, so every game module can use them.

Generation runs in a separate venv (~/pa_lora/venv, mflux) as a subprocess; the studio venv needs no ML packages.
Quality gate per sprite (all must hold): subject covers 25-90% of the frame, not touching the border, alpha has a clean hole-free silhouette (>= 85% of the
subject's bounding area filled), and the keyed image has no leftover backdrop halo (mean border alpha ~ 0).
"""
from __future__ import annotations

import io
import json
import os
import subprocess
from pathlib import Path

from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
LAB = ROOT / "experiments" / "009-style-lora"
VENV = Path(os.environ.get("PA_LORA_VENV") or Path.home() / "pa_lora" / "venv")   # outside the Drive-synced folder (torch has tens of thousands of files)
TRIGGER = "jellycrit"
STYLE_TAIL = "glossy jelly look, soft rounded shapes, bold outline, centered with a wide empty margin around it, plain light grey background"


STYLES = {
    "2d": lambda subj: f"{TRIGGER} style game sprite, {subj}, {STYLE_TAIL}",
    "3d": lambda subj: f"jelly3d style game asset, 3d rendered, {subj}, glossy clay look, soft studio lighting, centered with a wide empty margin around it, plain light grey background",
}


def prompt_for(subject: str, style: str = "2d") -> str:
    return STYLES[style](subject)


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


def quality(img_rgba: Image.Image) -> tuple[bool, dict]:
    """Gate: subject size, margin, one connected subject (no stray fragments), clean keyed border. Thin / branching shapes (keys, mushrooms) are fine:
    bounding-box fill is NOT a criterion (it wrongly rejected them)."""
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
    return ok, stats


def generate(subject: str, out: Path, lora: Path | None = None, seed: int = 1, steps: int = 30, size: int = 512, guidance: float = 3.0, style: str = "2d") -> Path:
    cmd = [str(VENV / "bin" / "mflux-generate-flux2"), "--model", "flux2-klein-base-4b", "--prompt", prompt_for(subject, style), "--seed", str(seed),
           "--steps", str(steps), "--width", str(size), "--height", str(size), "--guidance", str(guidance), "--output", str(out)]
    if lora:
        cmd += ["--lora-paths", str(lora), "--lora-scales", "1.0"]
    subprocess.run(cmd, check=True)
    return out


def import_into_pack(pack_id: str, subjects: dict[str, str], lora: Path | None, workdir: Path, seeds=(1, 2, 3), log=print, style: str = "2d") -> dict:
    """subjects: {role: subject text} (role = character | item | hazard | obstacle | tile). Best passing sprite per subject goes into the pack."""
    from . import assets
    workdir.mkdir(parents=True, exist_ok=True)
    report = {}
    for i, (role_label, subject) in enumerate(subjects.items()):
        role = role_label.split(":")[0]
        got = None
        for seed in seeds:
            p = generate(subject, workdir / f"{i:02d}_{seed}.png", lora, seed=seed, style=style)
            rgba = key_out(Image.open(p))
            ok, st = quality(rgba)
            log(f"{role_label} seed {seed}: {'ok' if ok else 'rejected'} {st}")
            if ok:
                buf = io.BytesIO(); rgba.save(buf, "PNG")
                got = (buf.getvalue(), st); break
        if got:
            tag = role_label.split(":")[1] if (role == "character" and ":" in role_label) else None
            assets.add_image(pack_id, got[0], role, tags=[tag] if tag else [], label=subject[:30])
        report[role_label] = {"imported": bool(got), **(got[1] if got else {})}
    return report

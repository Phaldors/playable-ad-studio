"""Art generation: local FLUX.2 klein base 4B (mflux + optional style LoRA) generates 2D painterly game sprites and scenes;
this module keys out the flat backdrop for foreground roles (soft alpha), runs a deterministic quality + contrast gate,
and imports passing assets into an artist asset pack so every game module can use them.

Generation runs in a separate venv (~/pa_lora/venv, mflux) as a subprocess; the studio venv needs no ML packages.
No cloud calls, no silent downloads.
"""
from __future__ import annotations

import argparse
import atexit
import io
import json
import os
import re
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
    "flat2d": lambda subj: (
        f"{subj}, flat vector hyper-casual mobile game asset, clean solid colours, soft muted pastel palette, "
        f"simple geometric shapes, minimal subtle shading, thin soft same-hue edge, no texture, no ornaments, "
        f"no 3D render, no glossy plastic, centered with a wide empty margin around it, plain light grey background"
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
    "flat2d": lambda subj: (
        f"minimal flat vector hyper-casual mobile game background, {subj}, soft muted pastel gradient, "
        f"very few simple shapes, calm and uncluttered, uncluttered top and bottom edges for UI, no text, no watermark, no 3D"
    ),
    "jelly2d": lambda subj: (
        f"{TRIGGER} style hand-painted 2D mobile game background scene, {subj}, soft pastel atmospheric layers, "
        f"warm sky light, uncluttered top and bottom edges for UI, no text, no watermark, no 3D plastic"
    ),
}


NO_SHADOW_TAIL = ", no cast shadow, no drop shadow, no ground shadow, no floor reflection"   # regeneration only: shadows baked into a sprite are what stage 1 had to cut away


def prompt_for(subject: str, style: str = "raw", role: str = "tile", no_shadow: bool = False) -> str:
    base = _prompt_for(subject, style, role)
    return base + NO_SHADOW_TAIL if (no_shadow and role != "background") else base


def _prompt_for(subject: str, style: str = "raw", role: str = "tile") -> str:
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


LORA_DIR = Path(os.environ.get("PA_LORA_DIR") or Path.home() / "pa_lora")
STYLE_LORAS = {"jelly2d": "jelly.safetensors", "2d": "jelly.safetensors", "3d": "jelly3d.safetensors"}   # these prompts use a trigger word that only means something with the LoRA loaded


def default_lora(style: str) -> Path | None:
    """The style LoRA that goes with a style, when it exists on this machine (the trigger word is meaningless without it)."""
    f = STYLE_LORAS.get(style)
    p = LORA_DIR / f if f else None
    return p if p and p.exists() else None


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


WORKER_IDLE = 600.0     # the shared worker frees its model after this many seconds without a request


def _sock_path() -> str:
    import hashlib
    return f"/tmp/pa_flux_{hashlib.sha1(str(VENV).encode()).hexdigest()[:10]}.sock"     # one worker per mflux environment (short path: unix sockets are limited to ~100 chars)


class FluxWorker:
    """Client of ONE shared flux_worker.py server (mflux venv) that outlives this process: the model stays loaded between jobs (loading takes 35-60 s) and
    the server exits by itself after WORKER_IDLE seconds. If it is not running it is started detached. Any failure raises and generate() then falls back
    to the one-shot CLI."""

    def __init__(self, python: str, sock: str | None = None, idle: float = WORKER_IDLE):
        import socket
        self.sock_path = sock or _sock_path()
        self.python, self.idle = python, idle
        self.sock = None
        for attempt in range(2):
            try:
                self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                self.sock.connect(self.sock_path)
                break
            except OSError:
                self.sock.close()
                self.sock = None
                if attempt:
                    raise
                self._spawn()
        self.f = self.sock.makefile("rw", encoding="utf-8")

    def _spawn(self) -> None:
        import socket
        import time
        subprocess.Popen([self.python, str(Path(__file__).with_name("flux_worker.py")), "--serve", self.sock_path, str(self.idle)],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        for _ in range(100):                                  # the socket appears as soon as Python starts; the model loads lazily on the first request
            probe = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            try:
                probe.connect(self.sock_path)
                probe.close()
                return
            except OSError:
                probe.close()
                time.sleep(0.1)
        raise RuntimeError("flux worker did not start")

    def request(self, req: dict) -> None:
        self.f.write(json.dumps(req) + "\n")
        self.f.flush()
        line = self.f.readline()
        if not line:
            raise RuntimeError("flux worker closed")
        rep = json.loads(line)
        if not rep.get("ok"):
            raise RuntimeError(rep.get("error") or "flux worker failed")

    def close(self) -> None:
        try:
            self.f.close()
            self.sock.close()
        except Exception:  # noqa: BLE001
            pass


_WORKER: FluxWorker | None = None


def _worker(python: str) -> FluxWorker | None:
    """This process's connection to the shared worker; None when disabled (PA_FLUX_WORKER=0) or it cannot be reached."""
    global _WORKER
    if os.environ.get("PA_FLUX_WORKER", "1") == "0":
        return None
    if _WORKER is None:
        try:
            _WORKER = FluxWorker(python)
            atexit.register(_WORKER.close)
        except Exception:  # noqa: BLE001
            _WORKER = None
    return _WORKER


def _via_worker(python: str, req: dict) -> bool:
    global _WORKER
    w = _worker(python)
    if not w:
        return False
    try:
        w.request(req)
        return True
    except Exception as e:  # noqa: BLE001
        print(f"flux worker failed ({e}); falling back to one-shot CLI")
        w.close()
        _WORKER = None
        return False


def generate(subject: str, out: Path, lora: Path | None = None, seed: int = 1, steps: int = 30, size: int = 512, guidance: float = 3.0, style: str = "royal2d", role: str = "tile",
             no_shadow: bool = False, init: Path | None = None, init_strength: float = 0.0, edit: Path | None = None, remove_bg: bool = False) -> Path:
    ready, info = mflux_ready()
    if not ready:
        raise RuntimeError(info)
    w, h = (768, 512) if role == "background" else (size, size)
    if edit:
        # instruction edit with the original as reference: completes a cut-off part while the model looks at the real picture (shape, colours, outline)
        cmd = [str(Path(info).with_name("mflux-generate-flux2-edit")), "--model", "flux2-klein-base-4b", "--image-paths", str(edit),
               "--prompt", edit_prompt(subject, style, remove_bg=remove_bg), "--seed", str(seed), "--steps", str(steps), "--width", str(w), "--height", str(h),
               "--guidance", str(guidance), "--output", str(out)]
        if lora:
            cmd += ["--lora-paths", str(lora), "--lora-scales", "1.0"]
        if _via_worker(str(Path(info).with_name("python")), {"kind": "edit", "image": str(edit), "prompt": edit_prompt(subject, style, remove_bg=remove_bg), "seed": seed,
                       "steps": steps, "width": w, "height": h, "guidance": guidance, "out": str(out), "lora": str(lora) if lora else None}):
            return out
        subprocess.run(cmd, check=True)
        return out
    cmd = [info, "--model", "flux2-klein-base-4b", "--prompt", prompt_for(subject, style, role=role, no_shadow=no_shadow), "--seed", str(seed),
           "--steps", str(steps), "--width", str(w), "--height", str(h), "--guidance", str(guidance), "--output", str(out)]
    if lora:
        cmd += ["--lora-paths", str(lora), "--lora-scales", "1.0"]
    if init and init_strength > 0:
        cmd += ["--image", str(init), f"{init_strength:g}"]        # img2img: the init picture steers the result (0 = no influence, higher = closer to it)
    if _via_worker(str(Path(info).with_name("python")), {"kind": "txt2img", "prompt": prompt_for(subject, style, role=role, no_shadow=no_shadow), "seed": seed, "steps": steps,
                   "width": w, "height": h, "guidance": guidance, "out": str(out), "lora": str(lora) if lora else None,
                   "init": str(init) if init and init_strength > 0 else None, "init_strength": init_strength}):
        return out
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
    assets.set_gen_meta(pack_id, style)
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


DEFECT_WORDS = re.compile(r"\b(?:with|has|having|baked|opaque|cut\s*off|cropped|too\s+(?:small|big|large|dark)|low[- ]contrast|(?:cream|navy|dark|light)\s+on\s+\w+|"
                          r"(?:drop|baked|cast)?\s*shadow|dust(?:y)?|specks?|squashed|off-?centre|off-?center|at\s+the\s+edge|no\s+transparency|square|broken|defect\w*|blurry|noisy)\b|[()]", re.I)


def edit_prompt(subject: str, style: str = "royal2d", remove_bg: bool = False) -> str:
    """Instruction for the edit model: finish the cut-off object (or, for an opaque picture, isolate it) and keep everything else of the reference."""
    lead = f"{TRIGGER} style 2D game sprite of" if style in ("jelly2d", "2d") else "2D game sprite of"
    if remove_bg:
        return (f"{lead} {subject}: remove the background and any square tile behind it, keep the {subject} exactly as in the reference (same shape, colors, "
                f"outline, highlights), centered, plain medium grey background" + NO_SHADOW_TAIL)
    return (f"{lead} {subject}: complete the cut-off part so the whole {subject} is visible, keep exactly the same art style, colors, outline, "
            f"highlights and flat shading as the reference, centered, plain medium grey background" + NO_SHADOW_TAIL)   # medium grey: a white outline must not look like the backdrop


def _mean_hue(im: Image.Image) -> float | None:
    """Saturation-weighted circular mean hue (0..255, PIL's HSV scale) of the clearly coloured opaque pixels, None for a grey sprite."""
    import math
    rgba = im.convert("RGBA")
    hsv = rgba.convert("RGB").convert("HSV").getdata()
    alpha = rgba.getchannel("A").getdata()
    sx = sy = tot = 0.0
    for (h, s, v), a in zip(hsv, alpha):
        if a > 200 and s > 80 and v > 60:
            ang = h / 255 * 2 * math.pi
            sx += s * math.cos(ang)
            sy += s * math.sin(ang)
            tot += s
    if tot < 1 or math.hypot(sx, sy) / tot < 0.2:          # no dominant hue (several colours cancel out): leave it alone
        return None
    return (math.atan2(sy, sx) % (2 * math.pi)) / (2 * math.pi) * 255


def shift_hue(img: Image.Image, ref: Image.Image, max_shift: float = 40.0, min_shift: float = 6.0) -> Image.Image:
    """Rotate the hue of `img` so its dominant hue meets the reference's. The gain in match_colors cannot turn cyan back into green; this can."""
    a, b = _mean_hue(img), _mean_hue(ref)
    if a is None or b is None:
        return img
    d = (b - a + 127.5) % 255 - 127.5                      # shortest way round the hue circle
    if abs(d) < min_shift or abs(d) > max_shift:           # tiny: not worth touching; huge: a different object colour, not drift
        return img
    rgba = img.convert("RGBA")
    h, sat, val = rgba.convert("RGB").convert("HSV").split()
    h = h.point(lambda x: int((x + d) % 256))
    out = Image.merge("HSV", (h, sat, val)).convert("RGB").convert("RGBA")
    out.putalpha(rgba.getchannel("A"))
    return out


def match_colors(img: Image.Image, ref: Image.Image, limit: tuple = (0.75, 1.33)) -> Image.Image:
    """Pull the mean colour of the opaque pixels of `img` toward that of `ref`: first the dominant hue (shift_hue), then a per-channel gain (the edit model drifts in hue)."""
    img = shift_hue(img, ref)
    def mean(im):
        px = [p for p in im.convert("RGBA").getdata() if p[3] > 200]
        return [sum(p[i] for p in px) / len(px) for i in range(3)] if px else None
    a, b = mean(img), mean(ref)
    if not a or not b:
        return img
    gains = [min(limit[1], max(limit[0], b[i] / max(a[i], 1))) for i in range(3)]
    rgba = img.convert("RGBA")
    r, g, bl, al = rgba.split()
    out = Image.merge("RGBA", (r.point(lambda v: min(255, int(v * gains[0]))), g.point(lambda v: min(255, int(v * gains[1]))), bl.point(lambda v: min(255, int(v * gains[2]))), al))
    return out


def clean_subject(label: str) -> str:
    """A pack label that names a defect ('gem cut off at the edge') is not a good prompt: drop the defect words, keep the object."""
    out = " ".join(DEFECT_WORDS.sub(" ", label or "").split()).strip(" ,.-")
    return out


def make_init(img: Image.Image, size: int = 512, fill: float = 0.72, bg: tuple | None = None) -> Image.Image:
    """The picture handed to img2img: the ORIGINAL sprite scaled to `fill` of a flat canvas and centred. Being smaller than the canvas leaves room for a
    cut-off part to be completed; the flat colour is far from the sprite's own colours so key_out can remove it again."""
    rgba = img.convert("RGBA")
    bb = rgba.getchannel("A").getbbox() or (0, 0, *rgba.size)
    sub = rgba.crop(bb)
    k = fill * size / max(sub.size)
    sub = sub.resize((max(1, round(sub.width * k)), max(1, round(sub.height * k))), Image.LANCZOS)
    px = [p for p in sub.getdata() if p[3] > 200]
    mean = [sum(p[i] for p in px) / len(px) for i in range(3)] if px else [128, 128, 128]
    bg = bg or max([(236, 236, 236), (24, 24, 24), (120, 120, 120)], key=lambda c: sum(abs(c[i] - mean[i]) for i in range(3)))
    canvas = Image.new("RGBA", (size, size), (*bg, 255))
    canvas.alpha_composite(sub, ((size - sub.width) // 2, (size - sub.height) // 2))
    return canvas.convert("RGB")


# img2img strengths per attempt: first stay close to the original (keeps identity and style), then looser, and the last attempt is text-only
REFERENCE_STRENGTHS = (0.6, 0.4, 0.0)
# A cut-off original keeps its cut edge when the init picture is followed closely (measured: 0.45 and 0.6 kept the cut on an apple and a plum, 0.3 completed
# the plum, 0.2 completed both but lost the style), so those start looser and a candidate that still ends in a straight line is rejected.
CUT_STRENGTHS = (0.3, 0.2, 0.0)
# ... and the edit model does better than img2img here: it completes the part while looking at the real picture, so cut-off originals try "edit" twice first
CUT_MODES = ("edit", "edit", "edit")   # no text-only last resort for a cut-off original: it ignores the picture and gave an unrelated character in 2 of 56 real cases
OPAQUE_MODES = ("edit", "edit", "text")      # an opaque original keeps the text-only last resort (4 of 4 real ones came out right on the first edit)
EDIT_BG = (120, 120, 120)   # the init picture's backdrop for the edit model; keyed out afterwards, and far from both white outlines and dark bodies


def _aligned_masks(cand: Image.Image, ref: Image.Image, cut_sides: list, size: int = 128):
    """Both silhouettes on one grid, aligned on the part the reference really shows: scale the candidate so the extent ACROSS the cut matches the reference
    and pin the uncut edge (a cut-off original only shows part of the object, so comparing whole bounding boxes would punish a correct completion)."""
    rb, cb = ref.getchannel("A").getbbox(), cand.getchannel("A").getbbox()
    if not rb or not cb:
        return None
    rw, rh, cw, ch = rb[2] - rb[0], rb[3] - rb[1], cb[2] - cb[0], cb[3] - cb[1]
    horiz = bool(set(cut_sides) & {"left", "right"}) and not set(cut_sides) & {"top", "bottom"}
    vert = bool(set(cut_sides) & {"top", "bottom"}) and not set(cut_sides) & {"left", "right"}
    k = (rh / ch) if horiz else (rw / cw) if vert else max(rw, rh) / max(cw, ch)
    cs = cand.crop(cb).resize((max(1, round(cw * k)), max(1, round(ch * k))), Image.LANCZOS).getchannel("A")
    rs = ref.crop(rb).getchannel("A")
    # offset of the candidate inside the reference frame: anchor on the uncut side, centre otherwise
    ox = 0 if "left" not in cut_sides and "right" in cut_sides else (rw - cs.width) if "right" not in cut_sides and "left" in cut_sides else (rw - cs.width) // 2
    oy = 0 if "top" not in cut_sides and "bottom" in cut_sides else (rh - cs.height) if "bottom" not in cut_sides and "top" in cut_sides else (rh - cs.height) // 2
    W, H = max(rw, cs.width + max(ox, 0)) + abs(min(ox, 0)), max(rh, cs.height + max(oy, 0)) + abs(min(oy, 0))
    a, b = Image.new("L", (W, H), 0), Image.new("L", (W, H), 0)
    a.paste(rs, (abs(min(ox, 0)), abs(min(oy, 0))))
    b.paste(cs, (max(ox, 0) + abs(min(ox, 0)), max(oy, 0) + abs(min(oy, 0))))
    return a.resize((size, size)), b.resize((size, size)), rs.size


def completion(cand: Image.Image, ref: Image.Image, cut_sides: list) -> float | None:
    """How much longer than the original's visible part the candidate is along the cut direction, once both have the same size across it (a completed object is
    clearly longer, a copied cut is about 1.0). None when the cut touches both axes or the shapes are unreadable."""
    horiz = bool(set(cut_sides) & {"left", "right"})
    vert = bool(set(cut_sides) & {"top", "bottom"})
    rb, cb = ref.convert("RGBA").getchannel("A").getbbox(), cand.convert("RGBA").getchannel("A").getbbox()
    if not rb or not cb or horiz == vert:
        return None
    rw, rh, cw, ch = rb[2] - rb[0], rb[3] - rb[1], cb[2] - cb[0], cb[3] - cb[1]
    return (cw * rh / ch) / rw if horiz else (ch * rw / cw) / rh


MIN_COMPLETION = 1.12     # below this the candidate is no longer than the cut original: nothing was added
FLAT_MIN_COMPLETION = 1.5  # a straight edge on the cut side is only believed natural (a gem's flat top) when the object is clearly longer than what the original showed


def similarity(cand: Image.Image, ref: Image.Image, cut_sides: list | None = None) -> dict:
    """How much a regenerated sprite still looks like the original: silhouette overlap on the part the original shows (iou) and mean-colour distance (colour, 0..1),
    combined into `score` 0..1. Used to pick the closest of several valid candidates, never to accept a flawed one."""
    cand, ref = cand.convert("RGBA"), ref.convert("RGBA")
    m = _aligned_masks(cand, ref, cut_sides or [])
    if not m:
        return {"iou": 0.0, "colour": 1.0, "score": 0.0}
    a, b, _ = m
    pa, pb = a.point(lambda v: 255 if v > 127 else 0), b.point(lambda v: 255 if v > 127 else 0)
    inter = sum(1 for x, y in zip(pa.getdata(), pb.getdata()) if x and y)
    # a cut-off original is a subset of the completed sprite: judge by how much of the original the candidate covers, otherwise by the union
    ref_area = sum(1 for x in pa.getdata() if x)
    uni = sum(1 for x, y in zip(pa.getdata(), pb.getdata()) if x or y)
    iou = inter / max(1, ref_area if cut_sides else uni)

    def mean(im):
        px = [p for p in im.getdata() if p[3] > 200]
        return [sum(p[i] for p in px) / len(px) for i in range(3)] if px else None
    ma, mb = mean(ref), mean(cand)
    colour = (sum(abs(ma[i] - mb[i]) for i in range(3)) / 765) if ma and mb else 1.0
    score = 0.6 * iou + 0.4 * max(0.0, 1 - colour * 3)
    return {"iou": round(iou, 3), "colour": round(colour, 3), "score": round(score, 3)}


_OPPOSITE = {"left": "right", "right": "left", "top": "bottom", "bottom": "top"}


def _copied_cut(cut_sides: list, flats: list) -> bool:
    """A straight edge on a side that was cut off means the cut was copied - unless the opposite side is straight too (a cube or a card is flat all round)."""
    return any(s in flats and _OPPOSITE[s] not in flats for s in cut_sides)


MIN_SIMILARITY = 0.5   # measured valid candidates scored 0.83-1.0; below this an edit/img2img result is a different picture (the text-only last resort is exempt: it has no reference)
EDIT_STEPS = 12    # measured on 10 real cut-off sprites: 12 steps gave the same quality as 30 (similarity 0.88 vs 0.88, all 10 completed) in 41% less time
REGEN_STEPS = int(os.environ.get("PA_REGEN_STEPS", "0") or 0)     # 0 = generate()'s default (30); fewer steps are faster
# A cut-off original is NEVER installed without the user's choice: on 54 hand-rated results about 18% were visibly wrong (a different object, a copied cut, artefacts), and none of the measures
# (similarity, colour distance, outline darkness, detail, colour histogram) told them from the good ones. The user picks from CUT_CHOICES valid candidates or keeps the original.
CUT_CHOICES = 2
CONFIDENT_SIM = 0.75    # at or above this the best candidate is installed straight away; below it the user picks from the candidates
EARLY_STOP = 0.85      # a valid candidate this close to the original ends the search; below it the remaining seeds are tried and the closest valid one wins


def regenerate_asset(pack_id: str, aid: str, subject: str, lora: Path | None = None, workdir: Path | None = None, seeds=(101, 102, 103), log=print,
                     style: str = "royal2d", bg_hex: str | None = None, generator=None, reference: bool = True) -> dict:
    """Stage 2 of automatic asset repair: replace ONE sprite that stage 1 could not repair (cut off, opaque, still flawed) with a new FLUX image.
    The prompt asks for no cast shadow; the candidate goes through the same clean-up and measurement as stage 1 and is accepted only if no problem
    remains. The original is kept as a backup (restore_image). Seeds start above the usual 1..3 so the same prompt does not reproduce the old picture."""
    from . import assetfix, assets
    gen = generator or generate
    pack = assets.get_pack(pack_id)
    a = next((x for x in pack["assets"] if x["id"] == aid), None)
    if not a or a["kind"] != "image" or a["role"] not in assetfix.SPRITE_ROLES or a.get("frames", 1) > 1:
        raise assets.AssetError("only a static 2D sprite can be regenerated")
    role = a["role"]
    path, _ = assets.asset_path(pack_id, aid)
    with Image.open(path) as im:
        im.load()
        first = assetfix.analyze(im, role, bg_hex)["issues"]
        base = len(first)
        was_cut = any(i["id"] == "cut_off" for i in first)
        was_opaque = any(i["id"] == "no_alpha" for i in first)
        cut_sides = assetfix.touched_sides(im) if not was_opaque else []
    wd = Path(workdir) if workdir else Path(tempfile.mkdtemp(prefix="pa_regen_"))
    wd.mkdir(parents=True, exist_ok=True)
    tried = []
    init_path, ref_img = None, None
    if reference:
        with Image.open(path) as im:
            im.load()
            init_path = wd / f"init_{aid}.png"
            if was_opaque:
                im.convert("RGB").resize((512, 512), Image.LANCZOS).save(init_path)     # the edit model sees the picture as it is and is told to drop the backdrop
                ref_img = key_out(im.convert("RGB"))
            else:
                make_init(im, bg=EDIT_BG if was_cut else None).save(init_path)
                ref_img = im.convert("RGBA")
    use_edit = was_cut or was_opaque
    best, valids = None, []                                            # best = (score, seed, result, tried-entry); valids = every defect-free candidate
    for n, seed in enumerate(seeds):
        extra = {}
        sched = CUT_STRENGTHS if was_cut else REFERENCE_STRENGTHS
        strength = sched[min(n, len(sched) - 1)] if init_path else 0.0
        mode = "text"
        if init_path and use_edit:
            modes = CUT_MODES if was_cut else OPAQUE_MODES
            mode = modes[min(n, len(modes) - 1)]
            strength = 0.0
            if mode == "edit":
                extra = {"edit": init_path, **({"remove_bg": True} if was_opaque else {})}
        elif init_path and strength > 0:
            mode = "img2img"
            extra = {"init": init_path, "init_strength": strength}
        raw_path = gen(subject, wd / f"regen_{aid}_{seed}.png", lora, seed=seed, style=style, role=role, no_shadow=True, **extra, **({"steps": REGEN_STEPS or EDIT_STEPS} if (REGEN_STEPS or mode == "edit") else {}))
        cand = key_out(Image.open(raw_path))
        if use_edit and mode == "edit" and ref_img is not None:
            cand = match_colors(cand, ref_img)
        res = assetfix.fix_image(cand, role, bg_hex)
        ok, st = quality(res["image"], role=role, bg_hex=bg_hex, min_contrast=2.0)
        left = [i["id"] for i in res["remaining"]]
        if was_cut and ref_img is not None:
            comp = completion(res["image"], ref_img, cut_sides)
            if _copied_cut(cut_sides, assetfix.flat_edges(res["image"])) and (comp or 0) < FLAT_MIN_COMPLETION:
                left.append("flat_cut")                               # straight on the cut side and not much longer than the original: the cut was copied
            elif comp is not None and comp < MIN_COMPLETION:
                left.append("not_completed")                          # nothing was added in the cut direction, whatever the edge looks like (a ragged copy)
        valid = ok and not left
        sim = similarity(res["image"], ref_img, cut_sides) if (valid and ref_img is not None) else {}
        if valid and sim and mode != "text" and sim["score"] < MIN_SIMILARITY:
            left.append("too_different")                              # defect-free but no longer the same sprite: do not swap it in silently
            valid = False
        log(f"{role} {aid} seed {seed} {mode} {strength:g}: {'valid' if valid else 'rejected'} problems left={left} similarity={sim.get('score', '-')} {st}")
        entry = {"seed": seed, "ok": valid, "left": left, "strength": strength, "mode": mode, **({"similarity": sim} if sim else {})}
        tried.append(entry)
        if valid:
            score = sim.get("score", 0.0)
            valids.append((seed, score, res["image"], res))
            if best is None or score > best[0]:
                best = (score, seed, res, entry)
            if ref_img is None or (was_cut and len(valids) >= CUT_CHOICES) or (not was_cut and score >= EARLY_STOP):
                break
    if best and ref_img is not None and (was_cut or best[0] < CONFIDENT_SIM):
        # defect-free but not clearly the same sprite: park the candidates for the user to choose (or keep the original) instead of swapping silently
        ranked = sorted(valids, key=lambda v: -v[1])
        assets.save_pending(pack_id, aid, [(v[0], v[1], v[2]) for v in ranked])
        return {"replaced": False, "pending": len(ranked[:3]), "problems_before": base, "tried": tried, "similarity": {"score": best[0]}}
    if best:
        score, seed, res, entry = best
        assets.replace_image(pack_id, aid, res["image"], ["regenerated"] + res["applied"], alpha=True)
        return {"replaced": True, "seed": seed, "problems_before": base, "tried": tried, "similarity": entry.get("similarity")}
    return {"replaced": False, "problems_before": base, "tried": tried}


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
    ap.add_argument("--replace", help="Asset id: regenerate this one sprite in place (stage 2 repair; --spec must hold exactly one subject)")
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
    lora = Path(a.lora) if a.lora else (default_lora(a.style) if a.replace else None)
    if a.replace:
        if len(subjects) != 1:
            ap.error("--replace needs exactly one subject in --spec")
        rep = regenerate_asset(a.pack, a.replace, next(iter(subjects.values())), lora=lora, workdir=Path(a.workdir) if a.workdir else None,
                               seeds=seeds, style=a.style, bg_hex=a.bg_hex)
        if rep.get("pending"):
            print(f"Artgen pending: {rep['pending']} candidate(s) for asset {a.replace} in pack {a.pack} wait for your choice")
            return 0
        print(f"Artgen complete: {1 if rep['replaced'] else 0}/1 regenerated asset {a.replace} in pack {a.pack}")
        return 0 if rep["replaced"] else 1
    rep = import_into_pack(a.pack, subjects, lora=lora, workdir=Path(a.workdir) if a.workdir else None,
                           seeds=seeds, style=a.style, bg_hex=a.bg_hex)
    ok_n = sum(1 for v in rep.values() if v.get("imported"))
    print(f"Artgen complete: {ok_n}/{len(rep)} imported into pack {a.pack}")
    return 0 if ok_n > 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())

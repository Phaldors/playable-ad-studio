"""Built-in mascot sprites: studio/assets/mascots/<name>/<mood>.webp (flat) and <name>/jelly/<mood>.webp (jelly), rendered by scripts/mascots3d/render.py (our own procedural Three.js
characters, flat cartoon shading). Only the chosen character's three moods are embedded in a playable (about 60 KB) as data: URIs;
the SVG drawings in modules/characters.js stay as the fallback when a sprite is missing."""
from __future__ import annotations

import base64
from pathlib import Path

DIR = Path(__file__).parent / "assets" / "mascots"
MOODS = ("idle", "happy", "sad")


def sprites_for(name: str, style: str = "") -> dict[str, str]:
    """{mood: data URI} for a built-in mascot; the jelly style gets the soft-shaded set with a navy outline (assets/mascots/<name>/jelly), every other style the flat
    cel-shaded set. {} for 'none', 'pack' or an unknown name (the SVG fallback is used)."""
    d = DIR / name
    if style == "jelly" and (d / "jelly").is_dir():
        d = d / "jelly"
    if not name or "/" in name or not d.is_dir():
        return {}
    out = {}
    for m in MOODS:
        f = d / f"{m}.webp"
        if f.is_file():
            out[m] = "data:image/webp;base64," + base64.b64encode(f.read_bytes()).decode()
    return out if len(out) == len(MOODS) else {}

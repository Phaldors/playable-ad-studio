"""Built-in mascot sprites: studio/assets/mascots/<name>/<mood>.webp, generated with local FLUX by scripts/gen_builtin_mascots.py (full body, four poses each, one design per character).
Only the chosen character's four poses are embedded in a playable (about 50 KB) as data: URIs; the SVG drawings in modules/characters.js stay as the fallback when a sprite is missing."""
from __future__ import annotations

import base64
from pathlib import Path

DIR = Path(__file__).parent / "assets" / "mascots"
MOODS = ("idle", "happy", "sad", "wow")


def sprites_for(name: str, style: str = "") -> dict[str, str]:
    """{mood: data URI} for a built-in mascot, the same set for every style (`style` is kept for the callers' signature). {} for 'none', 'pack' or an unknown name (the SVG fallback is used)."""
    d = DIR / name
    if not name or "/" in name or not d.is_dir():
        return {}
    out = {}
    for m in MOODS:
        f = d / f"{m}.webp"
        if f.is_file():
            out[m] = "data:image/webp;base64," + base64.b64encode(f.read_bytes()).decode()
    return out if len(out) == len(MOODS) else {}

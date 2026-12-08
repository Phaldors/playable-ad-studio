"""Explains a failed gate in plain language: likely cause + suggested fix (a deterministic table; no LLM).

Gate keys are the names in the output of `studio/gates.py` and `studio/checks.py` (e.g. "G6_kontrast[p]": the bracket is the orientation).
Explanations are based on the RULE, not on guesses; numbers from the detail text (e.g. "buton/çevre 2.1") are put into the sentence."""
from __future__ import annotations

import re

# gate prefix -> (cause, fix). Prefix is the part of the key before "_" (G6, G2s, Gp ...) or the full name.
RULES: dict[str, tuple[str, str]] = {
    "G1": ("The HTML file is larger than the network limit (5 MB).",
           "Remove or shrink embedded images and fonts; use fewer asset-pack images or a smaller font set."),
    "G2s": ("The file references an external URL (script, image or font). Playable ads must be a single offline file.",
            "Inline the resource (data: URI) or remove it; check the asset pack for linked images."),
    "G2d": ("The page tried to fetch something over the network while running.",
            "Remove fetch/XHR calls and external fonts; everything must ship inside the file."),
    "G3s": ("The CTA is not wired to mraid.open, or the ad does not wait for MRAID to be ready.",
            "Call mraid.open(...) from the CTA handler and start only after the ready event (use the studio SDK block)."),
    "G3d": ("Tapping the CTA did not call mraid.open.",
            "Check that the CTA element has the click handler and is not covered by another element."),
    "G4": ("The page threw a JavaScript error or logged a console error while loading.",
           "Open the file in a browser console and fix the first error. Typical causes: a browser API called before the first tap "
           "(vibration, audio) or a missing asset."),
    "G5": ("The call-to-action is not fully visible in the first frame.",
           "Shorten the CTA text or reduce its size; check that the layout leaves room for it on small screens."),
    "G6": ("The CTA colour does not stand out enough from its background, or its text is hard to read on it.",
           "Pick a CTA background that differs more in lightness from the page background (auto-fix tries darker/lighter tones) "
           "and use black or white CTA text."),
    "G7": ("The CTA is too small to tap comfortably.",
           "Use a shorter CTA text so the button can stay large, or choose a layout with a bigger button."),
    "G8": ("Another element covers part of the CTA, so taps may not reach it.",
           "Move or shrink the overlapping element; decorative overlays must use pointer-events:none."),
    "G10": ("The first tap outside the CTA opened the store.",
            "Only the CTA may call mraid.open; remove store links from the game area and from touchstart handlers."),
    "G11": ("The timer starts before the player's first interaction.",
            "Start countdowns only after the first tap."),
    "G12": ("Sound started before the player's first touch.",
           "Do not start music or effects until a real user gesture; route all sound through the shared Sound helper."),
    "G13": ("The game needs WebGL but has no fallback.", "Add a 2D/canvas fallback or avoid WebGL."),
    "G14": ("The ad loads too slowly.", "Reduce file size, inline fewer large assets and avoid heavy start-up work."),
    "G15": ("Touch dragging does not work on a real touch device (the browser takes over the gesture).",
            "Set touch-action:none on draggable elements."),
    "G16": ("The CTA calls mraid.open more than once per tap.", "Make sure there is exactly one handler and that it fires once."),
    "G17": ("The config does not pass the schema or its rules.", "Read the listed error and fix the named field (see the config contract)."),
    "Gp": ("Taps barely change the screen, so the ad may not look playable.",
           "Make sure the game responds visibly to touch (movement, score, animation) in the first seconds."),
    "G18": ("Title, hook, CTA or score text does not fit its box or runs off the screen (typical for long translations).",
            "Shorten the text, or pick a shorter translation; very long words need a smaller font size."),
    "G19": ("On some other screen sizes (small phones, tall phones, tablets, small landscape) the CTA leaves the frame, is covered or too small, text overflows, or the page scrolls sideways.",
            "Size the CTA with relative units (%, vmin) instead of fixed pixels and test it at 320x568; the detail lists which sizes failed."),
    "G20": ("For people with red-green or blue-yellow colour blindness the CTA stands out too little from its surround, or its text is hard to read on it.",
            "Increase the lightness difference between CTA and background (not just the hue); dark reds on dark backgrounds are the usual cause."),
    "info": ("A stricter, informational check did not pass (it does not block publishing).",
             "Optional: increase contrast or reduce overlap to pass it as well."),
}

_ORIENT = {"p": "portrait", "l": "landscape"}


def _prefix(key: str) -> str:
    base = key.split("[")[0]
    if base.startswith("info_"):
        inner = base[5:].split("_")[0]
        return inner if inner in ("G18", "G19", "G20") else "info"
    return base.split("_")[0]


def explain(key: str, detail: str = "") -> dict:
    """Single gate {gate, orientation, cause, fix, detail}. Returns a general response for unknown gates (no hallucinated explanation)."""
    m = re.search(r"\[(\w)\]$", key)
    orient = _ORIENT.get(m.group(1)) if m else None
    cause, fix = RULES.get(_prefix(key), ("No explanation is registered for this check.", "See the gate's detail text."))
    extra = ""
    nums = re.findall(r"\d+(?:\.\d+)?", detail or "")
    if _prefix(key) == "G6" and len(nums) >= 2:
        extra = f"Measured: button/surround {nums[0]}:1, text/button {nums[1]}:1 (needs about 3:1 for a strict pass)."
    elif _prefix(key) == "G7" and nums:
        extra = f"Measured size ratio: {detail}."
    elif _prefix(key) == "G14" and nums:
        extra = f"Measured load time: {nums[0]} ms."
    return {"gate": key.split("[")[0], "orientation": orient, "cause": cause, "fix": fix, "detail": detail or "", "measured": extra}


def explain_failures(failed: list[str], details: dict | None = None) -> list[dict]:
    """Failed gate keys -> descriptions (if the same gate fails in two orientations, they are merged)."""
    details = details or {}
    merged: dict[str, dict] = {}
    for k in failed:
        e = explain(k, details.get(k, ""))
        cur = merged.setdefault(e["gate"], {**e, "orientation": []})
        if e["orientation"] and e["orientation"] not in cur["orientation"]:
            cur["orientation"].append(e["orientation"])
    out = []
    for e in merged.values():
        e["orientation"] = ", ".join(e["orientation"]) or None
        out.append(e)
    return out


def as_markdown(expl: list[dict]) -> str:
    if not expl:
        return ""
    lines = []
    for e in expl:
        where = f" ({e['orientation']})" if e["orientation"] else ""
        lines.append(f"- **{e['gate']}**{where}: {e['cause']} Fix: {e['fix']}" + (f" {e['measured']}" if e["measured"] else ""))
    return "\n".join(lines)

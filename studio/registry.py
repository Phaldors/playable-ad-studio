"""Game module registry: built-in module information (menu label, default mechanic description) + external module plugins.

Adding a module: generate a skeleton with `python -m studio.newmodule <name> "Label"`, fill it in under studio/ext_modules/<name>/ (see docs/ADDING_A_MODULE.md).
A plugin folder contains: module.py (SPEC = ModuleSpec(...)), <name>.js, an optional <name>.css and README.md.
Discovered modules are added automatically to config.MODULES, the LLM module catalogue, the variant tables, the example configs (EXAMPLES) and the gate tests."""
from __future__ import annotations

import importlib.util
import os
import re
import traceback
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

EXT_DIR = Path(os.environ.get("STUDIO_EXT_DIR") or Path(__file__).parent / "ext_modules")   # tests use temporary folder
NAME_RE = re.compile(r"^[a-z][a-z0-9_]{2,24}$")

# built-in modules: (menu label, default mechanic recipe: written to brief when user module is locked)
BUILTIN_INFO = {
    "tap_score": ("Dokun ve patlat", "Targets appear on screen and the player taps them to score before they vanish."),
    "memory": ("Hafıza eşleştirme", "Face-down cards; the player flips two at a time to find matching pairs and clear the board."),
    "catch": ("Yakala", "Objects fall from the top; the player slides a catcher left and right to catch the good ones and avoid the bad ones."),
    "sort": ("Ayıkla (iki kutu)", "The player taps an item and then taps the box it belongs to, sorting everything into two categories."),
    "runner": ("Koşu (zıpla)", "A character runs automatically and the player taps to jump over obstacles coming from the right."),
    "drag_drop": ("Sürükle ve bırak", "The player drags each piece with a finger and drops it onto its matching slot."),
    "match3": ("Match-3", "Swap neighbouring gems to line up three or more of the same kind and clear them within limited moves."),
    "bottle_sort": ("Tüp ayıklama", "Colorful liquids are mixed in glass tubes. Tap a tube and then another tube to pour the top color, until every tube contains a single color."),
}

# Game-appropriate emoji and English label for the menu (built-in modules)
BUILTIN_EMOJI = {"tap_score": "👆", "memory": "🃏", "catch": "🧺", "sort": "🗂️", "runner": "🏃", "drag_drop": "🧩", "match3": "💎", "bottle_sort": "🧪"}
BUILTIN_LABEL_EN = {"tap_score": "Tap & pop", "memory": "Memory match", "catch": "Catch", "sort": "Sort (two bins)", "runner": "Runner (jump)",
                    "drag_drop": "Drag & drop", "match3": "Match-3", "bottle_sort": "Tube sort"}


@dataclass
class ModuleSpec:
    name: str                                   # snake_case, same as folder name
    label: str                                  # Turkish name visible in menu
    doc: str                                    # Single sentence describing the module to the LLM (English): which game, what the player does
    default_mechanic: str                       # mechanic description written to brief when module locks (English)
    params: type                                # pydantic BaseModel: module-specific parameters
    keyframe: type | None = None                # difficulty keyframe model (None if none, difficulty should be empty)
    example: dict | None = None                 # valid, full AdConfig raw dictionary (gate tests use this)
    hooks: list = field(default_factory=list)   # short hook texts for variants
    rules: str = ""                             # Module rules to be given to the LLM (English, single paragraph)
    variation: Callable | None = None           # (cfg: dict, axis: str, rng) -> bool ; True = you applied the axis
    validate: Callable | None = None            # (params: dict, difficulty: list) -> None ; ValueError if invalid
    scale: Callable | None = None               # (cfg: dict, s: float) -> None ; template difficulty level: s < 1 easier, 1 unchanged, s > 1 harder
    dir: Path | None = None
    emoji: str = "🎮"                              # module icon in menu
    label_en: str = ""                             # English menu label (label if empty)
    shipped: bool = False                         # module coming with the project (does not say "plugin" in the menu)


LOAD_ERRORS: dict = {}

# Developed games: the Create screen offers only these. Every other module stays on disk (and in the tests) but is frozen.
OFFERED = ("match3", "block_blast", "bottle_sort", "merge_up", "cannon_smash")


def load_external(taken: set) -> dict:
    """Loads studio/ext_modules/*/module.py files. Faulty plugins do not break the system: written to LOAD_ERRORS and skipped."""
    specs: dict = {}
    if not EXT_DIR.exists():
        return specs
    for d in sorted(EXT_DIR.iterdir()):
        if not d.is_dir() or d.name.startswith(("_", ".")):
            continue
        try:
            if not NAME_RE.match(d.name):
                raise ValueError(f"geçersiz modül adı '{d.name}' (küçük harf, rakam, alt çizgi; 3-25 karakter)")
            spec_ = importlib.util.spec_from_file_location(f"studio_ext_{d.name}", d / "module.py")
            mod = importlib.util.module_from_spec(spec_)
            spec_.loader.exec_module(mod)
            s: ModuleSpec = mod.SPEC
            if s.name != d.name:
                raise ValueError(f"SPEC.name ('{s.name}') klasör adıyla ('{d.name}') aynı olmalı")
            if s.name in taken or s.name in specs:
                raise ValueError(f"'{s.name}' adı zaten kullanılıyor")
            if not (d / f"{s.name}.js").exists():
                raise ValueError(f"{s.name}.js bulunamadı")
            s.dir = d
            specs[s.name] = s
        except Exception:  # noqa: BLE001
            LOAD_ERRORS[d.name] = traceback.format_exc(limit=3).strip().splitlines()[-1]
    return specs


def ext_signature() -> tuple:
    """Plugin folder (module.py, <name>.js, <name>.css) modification times: to detect new/changed modules without restarting the server."""
    sig = []
    if EXT_DIR.exists():
        for d in sorted(EXT_DIR.iterdir()):
            if d.is_dir() and not d.name.startswith(("_", ".")):
                for f in sorted(d.glob("*.py")) + sorted(d.glob("*.js")) + sorted(d.glob("*.css")):
                    try:
                        sig.append((str(f), f.stat().st_mtime_ns))
                    except OSError:
                        pass
    return tuple(sig)


def menu(modules: dict, external: dict) -> list:
    """Module list for menu: [{id, label, mechanic, builtin}]. Order: built-ins, then plugins."""
    out = []
    for name in modules:
        if name in BUILTIN_INFO:
            out.append({"id": name, "label": BUILTIN_INFO[name][0], "label_en": BUILTIN_LABEL_EN.get(name, name), "emoji": BUILTIN_EMOJI.get(name, "🎮"), "mechanic": BUILTIN_INFO[name][1], "builtin": True})
        elif name in external:
            s = external[name]
            out.append({"id": name, "label": s.label, "label_en": s.label_en or s.label, "emoji": s.emoji or "🎮", "mechanic": s.default_mechanic, "builtin": bool(s.shipped)})
    return out

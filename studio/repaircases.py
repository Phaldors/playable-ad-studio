"""Broken configs for measuring the repair agent. Each is a template example with ONE planted fault.

kind: contrast (the validator rejects a colour pair), brand (a forbidden word), rule (an impossible game setting), gate (valid config, only the browser gate sees it)."""
import copy
import re

from .config import MIN_CTA_BG_CONTRAST, MIN_TEXT_CONTRAST, contrast
from .example import EXAMPLES

# (id, module, kind, {path: value}, brand_rules, contrast pair to measure afterwards)
_CASES = [
    ("cta_into_page", "tap_score", "contrast", {"theme.cta_bg": "#22345a", "theme.cta_fg": "#ffffff"}, [], ("cta_bg", "bg", MIN_CTA_BG_CONTRAST)),
    ("cta_label_faint", "memory", "contrast", {"theme.cta_fg": "#27a35c"}, [], ("cta_fg", "cta_bg", MIN_TEXT_CONTRAST)),
    ("title_faint", "match3", "contrast", {"theme.fg": "#4a5a7d"}, [], ("fg", "bg", MIN_TEXT_CONTRAST)),
    ("cta_into_sky", "cannon_smash", "contrast", {"theme.cta_bg": "#bfe3f8", "theme.cta_fg": "#0a1a40"}, [], ("cta_bg", "bg", MIN_CTA_BG_CONTRAST)),
    ("banned_hook", "tap_score", "brand", {"texts.hook": "Free money for every star"}, ["free money"], None),
    ("banned_win", "memory", "brand", {"texts.win": "Guaranteed winner!"}, ["guaranteed"], None),
    ("banned_title", "match3", "brand", {"texts.title": "Best Gems Ever"}, ["best"], None),
    ("goal_unreachable", "match3", "rule", {"params.goal": 600}, [], None),
    ("ice_unbreakable", "match3", "rule", {"params.moves": 5, "params.goal": 150, "params.ice": 12}, [], None),
    ("too_few_moves", "memory", "rule", {"params.moves": 5}, [], None),
    ("too_few_cards", "memory", "rule", {"params.pairs": 8, "params.emojis": ["🍎", "🍊", "🍋", "🍇", "🍓"]}, [], None),
    ("jump_longer_than_gap", "runner", "rule", {"params.jump_ms": 900, "difficulty.0.spawn_ms": 900}, [], None),
    ("button_like_grass", "cannon_smash", "gate", {"theme.bg": "#0d1440", "theme.fg": "#ffffff", "theme.cta_bg": "#79d957", "theme.cta_fg": "#06220a"}, [], None),
    ("button_like_lawn", "cannon_smash", "gate", {"theme.bg": "#0d1440", "theme.fg": "#ffffff", "theme.cta_bg": "#8be06a", "theme.cta_fg": "#08260c"}, [], None),
]


def _put(cfg: dict, path: str, value) -> None:
    keys = path.split(".")
    for k in keys[:-1]:
        cfg = cfg[int(k)] if isinstance(cfg, list) else cfg[k]
    cfg[keys[-1]] = value


def cases() -> list[dict]:
    out = []
    for cid, module, kind, edits, brand, pair in _CASES:
        cfg = copy.deepcopy(EXAMPLES[module])
        for path, value in edits.items():
            _put(cfg, path, copy.deepcopy(value))
        out.append({"id": cid, "module": module, "kind": kind, "config": cfg, "brand_rules": brand, "pair": pair})
    return out


MARGIN = 1.15
GATE_BUTTON_CONTRAST = 1.6          # the browser gate G6: button against what surrounds it


def gate_has_margin(details: dict) -> bool:
    """From the browser gate's own measurement in both orientations ("buton/çevre 1.7, ..."): clearly above the threshold, not just over it."""
    ratios = [float(m.group(1)) for k, v in details.items() if k.startswith("G6_kontrast") and (m := re.search(r"çevre ([\d.]+)", str(v)))]
    return bool(ratios) and min(ratios) >= GATE_BUTTON_CONTRAST * MARGIN


def has_margin(case: dict, theme: dict, factor: float = MARGIN) -> bool | None:
    """For a colour fault: is the repaired pair clearly above the threshold, not just over it? None for other kinds."""
    if not case["pair"]:
        return None
    a, b, need = case["pair"]
    return contrast(theme[a], theme[b]) >= need * factor

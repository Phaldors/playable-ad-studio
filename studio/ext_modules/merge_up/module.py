"""Merge: combine two items of the same level to produce a higher-level item; reach the target level. The number of items on the board remains constant (each merge creates a new level-1); move limit is verified with a solver bot (JS)."""
from pydantic import BaseModel, Field, field_validator

from studio.config import _check_emojis
from studio.registry import ModuleSpec


class Params(BaseModel):
    cols: int = Field(ge=4, le=5)
    rows: int = Field(ge=4, le=5)
    target: int = Field(ge=4, le=5)                          # level to reach (1 = smallest)
    items: int = Field(ge=7, le=10)                          # number of items on board (always constant)
    slack: int = Field(ge=0, le=8)                           # extra move on top of bot's required move (low = harder)
    chain: list[str] = Field(min_length=4, max_length=6)     # level 1..target icons (small to large)
    intro: int = Field(default=0, ge=0, le=1)                # 1 = the ad plays the first merge itself (it uses a move)
    _c = field_validator("chain")(lambda cls, v: _check_emojis(v))


def validate(params: dict, difficulty: list) -> None:
    if len(params["chain"]) < params["target"]:
        raise ValueError(f"params.chain needs at least target ({params['target']}) emojis, one per level")
    if len(set(params["chain"])) != len(params["chain"]):
        raise ValueError("params.chain must not repeat emojis")
    if params["items"] > params["cols"] * params["rows"] - 2:
        raise ValueError("params.items must leave at least 2 free cells (items <= cols * rows - 2)")
    if params["items"] < params["target"] + 3:
        raise ValueError("params.items must be at least target + 3: with fewer, touching pairs are too rare to reach the target")


CHAINS = [["🍒", "🍓", "🍎", "🍉", "🏆", "💎"], ["🍋", "🍊", "🍎", "🍇", "🍉", "🏆"], ["🐛", "🐸", "🐱", "🦊", "🦁", "🏆"], ["⭐", "🌟", "💎", "🔮", "🪙", "🏆"]]


def variation(cfg: dict, axis: str, rng) -> bool:
    p = cfg["params"]
    if axis == "difficulty":
        p["target"] = rng.choice([x for x in (4, 5) if x != p["target"]])
        p["slack"] = rng.choice([0, 2, 4, 6])
        p["items"] = max(p["target"] + 3, min(p["items"], p["cols"] * p["rows"] - 2))
        if len(p["chain"]) < p["target"]:
            p["chain"] = list(CHAINS[0])
        return True
    if axis == "emojis":
        p["chain"] = list(rng.choice(CHAINS))
        return True
    return False


def scale(cfg: dict, s: float) -> None:
    """Template difficulty level relative to the current params: s < 1 easier, s > 1 harder."""
    if s == 1:
        return
    p = cfg["params"]
    p["target"] = max(4, p["target"] - 1) if s < 1 else min(5, p["target"] + 1)
    p["slack"] = min(8, p["slack"] + 3) if s < 1 else max(0, p["slack"] - 1)
    p["items"] = max(p["target"] + 3, p["items"])
    if len(p["chain"]) < p["target"]:
        p["chain"] = list(CHAINS[0])


SPEC = ModuleSpec(
    name="merge_up",
    label="Birleştir",
    doc="a board of items; tap two touching items of the same level to merge them into one item of the next level; reach the target level before the moves run out",
    default_mechanic="Items of different levels sit on a board. Tap an item and then a touching item (up, down, left or right) of the same level to merge them into one item of the next level, and a new level-1 item appears next to it. Create the target-level item within the move limit.",
    params=Params,
    keyframe=None,
    variation=variation,
    validate=validate, scale=scale,
    hooks=["Merge them all!", "Tap two touching twins!", "Can you make the top one?", "Merge to level up!"],
    rules="cols 4-5; rows 4-5; target 4-5 (level to reach); items 7-10 and at least target + 3 and at most cols*rows-2; slack 0-8 extra moves (less = harder); chain = exactly one emoji per level from smallest to largest, at least target long, all different (for example a fruit growing path).",
    emoji="🌱", label_en="Merge up", shipped=True,
    example={
        "module": "merge_up", "seed": 3, "style": "polished", "font": "rounded", "scene": "forest", "character": "none", "sound": True,
        "theme": {"bg": "#1d3b2a", "fg": "#ffffff", "accent": "#ffd23f", "cta_bg": "#ff6b35", "cta_fg": "#1a0f08"},
        "texts": {"title": "Merge Garden", "hook": "Tap two touching twins!", "win": "You made it!", "cta": "PLAY FREE"},
        "params": {"cols": 4, "rows": 4, "target": 5, "items": 10, "slack": 2, "chain": ["🍒", "🍓", "🍎", "🍉", "🏆"], "intro": 1},
        "difficulty": [],
    },
)

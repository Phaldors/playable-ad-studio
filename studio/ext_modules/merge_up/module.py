"""Merge: aynı seviyeli iki öğeyi birleştirip üst seviye öğe üret; hedef seviyeye ulaş. Tahtadaki öğe sayısı sabit kalır (her birleştirmede yeni seviye-1 doğar); hamle limiti çözücü botla doğrulanır (JS)."""
from pydantic import BaseModel, Field, field_validator

from studio.config import _check_emojis
from studio.registry import ModuleSpec


class Params(BaseModel):
    cols: int = Field(ge=4, le=5)
    rows: int = Field(ge=4, le=5)
    target: int = Field(ge=4, le=6)                          # ulaşılacak seviye (1 = en küçük)
    items: int = Field(ge=6, le=10)                          # tahtadaki öğe sayısı (hep sabit)
    slack: int = Field(ge=0, le=8)                           # botun gereken hamlesinin üstüne ek hamle (düşük = daha zor)
    chain: list[str] = Field(min_length=4, max_length=6)     # seviye 1..target simgeleri (küçükten büyüğe)
    _c = field_validator("chain")(lambda cls, v: _check_emojis(v))


def validate(params: dict, difficulty: list) -> None:
    if len(params["chain"]) < params["target"]:
        raise ValueError(f"params.chain needs at least target ({params['target']}) emojis, one per level")
    if len(set(params["chain"])) != len(params["chain"]):
        raise ValueError("params.chain must not repeat emojis")
    if params["items"] > params["cols"] * params["rows"] - 2:
        raise ValueError("params.items must leave at least 2 free cells (items <= cols * rows - 2)")
    if params["items"] < params["target"] + 1:
        raise ValueError("params.items must be at least target + 1 so merges are always possible")


CHAINS = [["🍒", "🍓", "🍎", "🍉", "🏆", "💎"], ["🍋", "🍊", "🍎", "🍇", "🍉", "🏆"], ["🐛", "🐸", "🐱", "🦊", "🦁", "🏆"], ["⭐", "🌟", "💎", "🔮", "🪙", "🏆"]]


def variation(cfg: dict, axis: str, rng) -> bool:
    p = cfg["params"]
    if axis == "difficulty":
        p["target"] = rng.choice([x for x in (4, 5, 6) if x != p["target"]])
        p["slack"] = rng.choice([0, 2, 4, 6])
        p["items"] = max(p["target"] + 1, min(p["items"], p["cols"] * p["rows"] - 2))
        if len(p["chain"]) < p["target"]:
            p["chain"] = list(CHAINS[0])
        return True
    if axis == "emojis":
        p["chain"] = list(rng.choice(CHAINS))
        return True
    return False

SPEC = ModuleSpec(
    name="merge_up",
    label="Birleştir",
    doc="a board of items; tap two items of the same level to merge them into one item of the next level; reach the target level before the moves run out",
    default_mechanic="Items of different levels sit on a board. Tap an item and then another item of the same level to merge them into one item of the next level, and a new level-1 item appears. Create the target-level item within the move limit.",
    params=Params,
    keyframe=None,
    variation=variation,
    validate=validate,
    hooks=["Merge them all!", "Tap two of a kind!", "Can you make the top one?", "Merge to level up!"],
    rules="cols 4-5; rows 4-5; target 4-6 (level to reach); items 6-10 and at least target + 1 and at most cols*rows-2; slack 0-8 extra moves (less = harder); chain = exactly one emoji per level from smallest to largest, at least target long, all different (for example a fruit growing path).",
    emoji="🌱", label_en="Merge up", shipped=True,
    example={
        "module": "merge_up", "seed": 7, "style": "polished", "font": "rounded", "scene": "forest", "character": "none", "sound": True,
        "theme": {"bg": "#1d3b2a", "fg": "#ffffff", "accent": "#ffd23f", "cta_bg": "#ff6b35", "cta_fg": "#1a0f08"},
        "texts": {"title": "Merge Garden", "hook": "Tap two of a kind!", "win": "You made it!", "cta": "PLAY FREE"},
        "params": {"cols": 4, "rows": 5, "target": 5, "items": 9, "slack": 1, "chain": ["🍒", "🍓", "🍎", "🍉", "🏆"]},
        "difficulty": [],
    },
)

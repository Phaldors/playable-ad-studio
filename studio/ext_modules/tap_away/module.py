"""Parking Jam (tap-away): cars stuck in a parking lot (2-3 cells long, top-down view). Each car only moves in the direction it faces; if the front is clear, it exits on touch; if the front is blocked, lives are lost. Clear them all. Level is generated from a seed, solvability is verified (JS)."""
from pydantic import BaseModel, Field, field_validator

from studio.config import _check_emojis
from studio.registry import ModuleSpec


class Params(BaseModel):
    cols: int = Field(ge=4, le=6)
    rows: int = Field(ge=4, le=7)
    fill: float = Field(ge=0.45, le=0.85)                    # parking lot occupancy rate (ratio of cells occupied by cars; high = harder)
    lives: int = Field(ge=2, le=5)                           # allowed taps on a blocked car
    emojis: list[str] = Field(min_length=2, max_length=4)    # vehicle theme: determines how many car colors to use (2-4)
    _e = field_validator("emojis")(lambda cls, v: _check_emojis(v))


def validate(params: dict, difficulty: list) -> None:
    if params["cols"] * params["rows"] * params["fill"] < 8:
        raise ValueError("params: the board must hold at least 8 blocks (cols * rows * fill >= 8)")
    if len(set(params["emojis"])) < 2:
        raise ValueError("params.emojis needs at least 2 different emojis")


def variation(cfg: dict, axis: str, rng) -> bool:
    p = cfg["params"]
    if axis == "difficulty":
        p["fill"] = round(min(0.85, max(0.45, p["fill"] + rng.choice([-0.14, -0.07, 0.07, 0.14]))), 2)
        p["lives"] = rng.choice([x for x in (2, 3, 4, 5) if x != p["lives"]])
        return True
    if axis == "emojis":
        p["emojis"] = list(rng.choice([["🚗", "🚌", "🚁"], ["🍎", "🍊", "🍋"], ["🐱", "🐶", "🐰"], ["⭐", "🌟", "💎"], ["🍓", "🍇", "🍒"]]))
        return True
    return False


def scale(cfg: dict, s: float) -> None:
    """Template difficulty level relative to the current params: s < 1 easier, s > 1 harder."""
    if s == 1:
        return
    p = cfg["params"]
    p["fill"] = round(min(0.85, max(0.45, p["fill"] + (-0.14 if s < 1 else 0.1))), 2)
    p["lives"] = min(5, max(2, p["lives"] + (1 if s < 1 else -1)))


SPEC = ModuleSpec(
    name="tap_away",
    label="Park yeri",
    doc="a jammed parking lot seen from above: cars of length 2-3 that can only drive forward in the direction they face; tap a car whose way out is clear to drive it off the board, tapping a blocked car costs a life; clear every car",
    default_mechanic="A parking lot is jammed with cars seen from above. Each car can only drive forward, in the direction it faces. Tap a car whose way out is clear and it drives off the board. Tapping a blocked car costs a life. Clear every car before you run out of lives.",
    params=Params,
    keyframe=None,
    variation=variation,
    validate=validate, scale=scale,
    hooks=["Clear the board!", "Tap the free ones!", "Which block is free?", "Slide them out!"],
    rules="cols 4-6; rows 4-7; fill 0.45-0.85 (share of the lot covered by cars, more = harder); lives 2-5; emojis 2-4 different vehicle emojis (the count sets how many car colors appear).",
    emoji="🚗", label_en="Tap away", shipped=True,
    example={
        "module": "tap_away", "seed": 5, "style": "chunky", "font": "chunky", "scene": "city", "character": "none", "sound": True,
        "theme": {"bg": "#e8f4ff", "fg": "#1b2a49", "accent": "#ff5d8f", "cta_bg": "#1b2a49", "cta_fg": "#ffffff"},
        "texts": {"title": "Parking Jam", "hook": "Tap the free ones!", "win": "All cleared!", "cta": "PLAY FREE"},
        "params": {"cols": 5, "rows": 6, "fill": 0.72, "lives": 3, "emojis": ["🚗", "🚌", "🚁"]},
        "difficulty": [],
    },
)

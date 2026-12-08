"""Draw Shield: hazards fall from above toward the hero. Draw a line with your finger: hazards bounce and slide off the line. Hazards start once the first line is finished. You win if they all miss the hero.
Physics is discrete-step and seeded (same config = same game). Playing WITHOUT drawing ANYTHING ALWAYS results in a loss: hazards are aimed at the hero."""
from pydantic import BaseModel, Field, field_validator

from studio.config import _check_emojis
from studio.registry import ModuleSpec


class Params(BaseModel):
    count: int = Field(ge=3, le=10)                         # how many hazards will fall (all aimed at the hero)
    gap_ms: int = Field(ge=450, le=1400)                    # duration between two hazards (low = harder)
    ink: int = Field(ge=100, le=300)                        # total line length budget, percentage of area width (low = harder)
    hero: list[str] = Field(min_length=1, max_length=1)     # hero to protect (single emoji)
    hazard: list[str] = Field(min_length=1, max_length=1)   # falling hazard (single emoji)
    _e = field_validator("hero", "hazard")(lambda cls, v: _check_emojis(v))


def validate(params: dict, difficulty: list) -> None:
    if params["hero"] == params["hazard"]:
        raise ValueError("params.hero and params.hazard must be different emojis")
    if params["count"] * params["gap_ms"] > 12000:
        raise ValueError("the level must last at most 12 s (count * gap_ms <= 12000)")


def variation(cfg: dict, axis: str, rng) -> bool:
    p = cfg["params"]
    if axis == "difficulty":
        p["gap_ms"] = rng.choice([x for x in (600, 800, 1000, 1200) if x != p["gap_ms"] and p["count"] * x <= 12000] or [p["gap_ms"]])
        p["ink"] = rng.choice([x for x in (130, 170, 220, 280) if x != p["ink"]])
        return True
    if axis == "emojis":
        p["hero"] = [rng.choice(["🐱", "🐶", "🐰", "🐼", "🐵"])]
        p["hazard"] = [rng.choice(["🐛", "💣", "🪨", "🔥"])]
        return True
    return False


def scale(cfg: dict, s: float) -> None:
    """Template difficulty level relative to the current params: s < 1 easier, s > 1 harder."""
    if s == 1:
        return
    p = cfg["params"]
    if s < 1:
        p["count"] = max(3, p["count"] - 1)
        p["gap_ms"] = min(1400, p["gap_ms"] + 200, 12000 // p["count"])
        p["ink"] = min(300, p["ink"] + 50)
    else:
        p["count"] = min(10, p["count"] + 2)
        p["gap_ms"] = max(450, min(p["gap_ms"] - 150, 12000 // p["count"]))
        p["ink"] = max(100, p["ink"] - 60)


SPEC = ModuleSpec(
    name="draw_shield",
    label="Kalkan çiz",
    doc="hazards fall from the top toward a hero at the bottom; the player draws lines with a finger to make a shield that the hazards bounce off and slide along; drawing the first line starts the fall; the hero survives if every hazard misses",
    default_mechanic="Hazards fall from the top of the screen straight toward a hero at the bottom. Draw a line with your finger to build a shield: hazards bounce off the line and slide away. Ink is limited. Protect the hero from every hazard to win; if one touches the hero you lose.",
    params=Params,
    keyframe=None,
    variation=variation,
    validate=validate, scale=scale,
    hooks=["Draw to protect!", "Draw a shield!", "Save the hero!", "Block them all!", "Draw a line to save it!"],
    rules="count 3-10 hazards; gap_ms 450-1400 (time between hazards; count*gap_ms <= 12000); ink 100-300 (line budget as % of screen width, lower = harder); hero: ONE emoji; hazard: ONE different emoji.",
    emoji="🛡", label_en="Draw shield", shipped=True,
    example={
        "module": "draw_shield", "seed": 6, "style": "chunky", "font": "chunky", "scene": "forest", "character": "none", "sound": True,
        "theme": {"bg": "#e8f4ff", "fg": "#1b2a49", "accent": "#ff5d8f", "cta_bg": "#1b2a49", "cta_fg": "#ffffff"},
        "texts": {"title": "Shield Hero", "hook": "Draw to protect!", "win": "Saved!", "cta": "PLAY FREE"},
        "params": {"count": 6, "gap_ms": 800, "ink": 220, "hero": ["🐱"], "hazard": ["🐛"]},
        "difficulty": [],
    },
)

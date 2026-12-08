"""Odd One Out (farklıyı bul): ızgarada hepsi aynı sembol, biri çok benzeyen başka bir sembol. Farklı olana dokun; yanlış dokunuş can götürür. Tur sayısı kadar bul, ızgara büyür."""
from pydantic import BaseModel, Field, field_validator

from studio.config import _check_emojis
from studio.registry import ModuleSpec


class Params(BaseModel):
    rounds: int = Field(ge=4, le=10)                          # kazanmak için bulunacak tur sayısı
    lives: int = Field(ge=2, le=5)                            # yanlış dokunuş hakkı
    start: int = Field(ge=3, le=4)                            # ilk turun ızgara kenarı (start x start)
    max_side: int = Field(ge=4, le=6)                         # ızgara her iki turda bir büyür, en çok bu kenara kadar (yüksek = daha zor)
    pairs: list[list[str]] = Field(min_length=2, max_length=5)  # her tur bir çift: [yaygın sembol, farklı sembol] (rastgele hangisi çoğunluk olur)

    @field_validator("pairs")
    @classmethod
    def _pairs(cls, v):
        for p in v:
            if len(p) != 2:
                raise ValueError("each pair needs exactly 2 emojis")
        flat = _check_emojis([e for p in v for e in p])
        return [[flat[2 * i], flat[2 * i + 1]] for i in range(len(v))]


def validate(params: dict, difficulty: list) -> None:
    if params["max_side"] < params["start"]:
        raise ValueError("params.max_side must be at least params.start")
    for p in params["pairs"]:
        if p[0] == p[1]:
            raise ValueError("params.pairs: the two emojis of a pair must differ")


def variation(cfg: dict, axis: str, rng) -> bool:
    p = cfg["params"]
    if axis == "difficulty":
        p["max_side"] = rng.choice([x for x in (4, 5, 6) if x >= p["start"] and x != p["max_side"]] or [p["max_side"]])
        p["lives"] = rng.choice([x for x in (2, 3, 4, 5) if x != p["lives"]])
        return True
    if axis == "emojis":
        p["pairs"] = [list(x) for x in rng.choice([[["🍎", "🍏"], ["🍊", "🍋"], ["🍇", "🍒"]], [["🔵", "🟣"], ["🟢", "🟡"], ["🔴", "🟠"]], [["🐱", "🦊"], ["🐶", "🐕"], ["🐰", "🐼"]]])]
        return True
    return False


def scale(cfg: dict, s: float) -> None:
    """Template difficulty level relative to the current params: s < 1 easier, s > 1 harder."""
    if s == 1:
        return
    p = cfg["params"]
    step = -1 if s < 1 else 1
    p["max_side"] = min(6, max(4, p["start"], p["max_side"] + step))
    p["lives"] = min(5, max(2, p["lives"] - step))
    p["rounds"] = min(10, max(4, p["rounds"] + 2 * step))


SPEC = ModuleSpec(
    name="odd_one",
    label="Farklıyı bul",
    doc="a grid of identical-looking symbols where exactly one is a similar but different symbol; tap the odd one to score, a wrong tap costs a life; the grid grows every two rounds; find it in every round to win",
    default_mechanic="A grid is full of the same symbol, except one that is a slightly different symbol. Tap the odd one out. Each correct tap starts a new round with a bigger grid. A wrong tap costs a life. Find the odd one in every round to win.",
    params=Params,
    keyframe=None,
    variation=variation,
    validate=validate, scale=scale,
    hooks=["Spot the odd one!", "Which one is different?", "Find the odd one out!", "Sharp eyes? Tap the odd one!", "One of them is different!"],
    rules="rounds 4-10; lives 2-5; start 3-4 (first grid side); max_side 4-6 and >= start; pairs: 2-5 pairs of EXACTLY two different, similar-looking emojis each, e.g. [['🍎','🍏'],['🍊','🍋']].",
    emoji="🔍", label_en="Odd one out", shipped=True,
    example={
        "module": "odd_one", "seed": 3, "style": "chunky", "font": "chunky", "scene": "forest", "character": "none", "sound": True,
        "theme": {"bg": "#e8f4ff", "fg": "#1b2a49", "accent": "#ff5d8f", "cta_bg": "#1b2a49", "cta_fg": "#ffffff"},
        "texts": {"title": "Sharp Eyes", "hook": "Spot the odd one!", "win": "Eagle eyes!", "cta": "PLAY FREE"},
        "params": {"rounds": 6, "lives": 3, "start": 3, "max_side": 5, "pairs": [["🍎", "🍏"], ["🍊", "🍋"], ["🔵", "🟣"]]},
        "difficulty": [],
    },
)

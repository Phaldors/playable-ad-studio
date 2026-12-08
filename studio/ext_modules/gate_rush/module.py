"""Gate Rush (kapı seç): kalabalığın önüne her satırda iki kapı gelir (+, ×, −, ÷). Birini seç, kalabalık değişir. Son satırdan sonra patron çıkar: kalabalık patrondan büyükse kazanırsın.
Zorluk simülasyonla ayarlanır: tüm 2^rows yol hesaplanır, en iyi yol patronu yener, rastgele seçimle kazanma olasılığı sınırlıdır (bkz. gate_rush.js `gen`)."""
from pydantic import BaseModel, Field, field_validator

from studio.config import _check_emojis
from studio.registry import ModuleSpec


class Params(BaseModel):
    rows: int = Field(ge=3, le=6)                          # kapı satırı sayısı (her satırda 2 kapı)
    start: int = Field(ge=3, le=30)                        # başlangıç kalabalığı
    boss: float = Field(ge=0.5, le=0.95)                   # patron gücü: en iyi yolla ulaşılabilecek kalabalığın bu oranı (yüksek = daha zor)
    mul: bool = True                                       # × ve ÷ kapıları var mı (kapalıysa yalnız + ve −)
    emoji: list[str] = Field(min_length=1, max_length=1)   # kalabalığı oluşturan sembol (tek emoji)
    boss_emoji: list[str] = Field(default=["🐻"], min_length=1, max_length=1)   # patron sembolü (tek emoji; çizili ikon seti dışındakiler reddedilir)
    _e = field_validator("emoji", "boss_emoji")(lambda cls, v: _check_emojis(v))


def validate(params: dict, difficulty: list) -> None:
    if len(params["emoji"]) != 1 or len(params.get("boss_emoji", ["x"])) != 1:
        raise ValueError("params.emoji and params.boss_emoji need exactly one emoji each")
    if params["emoji"] == params.get("boss_emoji"):
        raise ValueError("params.boss_emoji must differ from params.emoji")


def variation(cfg: dict, axis: str, rng) -> bool:
    p = cfg["params"]
    if axis == "difficulty":
        p["boss"] = round(rng.choice([x for x in (0.55, 0.65, 0.75, 0.85, 0.92) if abs(x - p["boss"]) > 0.05]), 2)
        p["rows"] = rng.choice([x for x in (3, 4, 5, 6) if x != p["rows"]])
        return True
    if axis == "emojis":
        p["emoji"] = [rng.choice(["🐱", "🐶", "🐰", "🐸", "🐼", "🐵", "🦊"])]
        p["boss_emoji"] = [rng.choice(["🐻", "🦁"])]
        return True
    return False


def scale(cfg: dict, s: float) -> None:
    """Template difficulty level relative to the current params: s < 1 easier, s > 1 harder."""
    if s == 1:
        return
    p = cfg["params"]
    step = -1 if s < 1 else 1
    p["rows"] = min(6, max(3, p["rows"] + step))
    p["boss"] = round(min(0.95, max(0.5, p["boss"] + (-0.15 if s < 1 else 0.12))), 2)


SPEC = ModuleSpec(
    name="gate_rush",
    label="Kapı seç",
    doc="a small crowd faces rows of two gates (plus, times, minus, divide); tap one gate per row to change the crowd size; after the last row a boss with a number appears and the crowd must be bigger than the boss to win",
    default_mechanic="A small crowd runs forward and meets rows of two gates, each with a number operation like +10, x2, -5 or /2. Pick the better gate in every row to grow the crowd. After the last row a boss appears: if your crowd is bigger than the boss number you win, otherwise you lose.",
    params=Params,
    keyframe=None,
    variation=variation,
    validate=validate, scale=scale,
    hooks=["Pick the best gate!", "Grow your crowd!", "Choose wisely!", "Beat the boss!", "Which gate is better?"],
    rules="rows 3-6; start 3-30 (starting crowd); boss 0.5-0.95 (boss strength as a share of the best reachable crowd, higher = harder); mul true/false (x and / gates); emoji: exactly ONE emoji for the crowd member; boss_emoji: exactly ONE different emoji for the boss (optional, default bear).",
    emoji="🚪", label_en="Gate rush", shipped=True,
    example={
        "module": "gate_rush", "seed": 4, "style": "chunky", "font": "chunky", "scene": "candy", "character": "none", "sound": True,
        "theme": {"bg": "#1b2a49", "fg": "#ffffff", "accent": "#ffb703", "cta_bg": "#2ecc71", "cta_fg": "#08210f"},
        "texts": {"title": "Gate Rush", "hook": "Pick the best gate!", "win": "Boss crushed!", "cta": "PLAY FREE"},
        "params": {"rows": 4, "start": 8, "boss": 0.75, "mul": True, "emoji": ["🐱"], "boss_emoji": ["🐻"]},
        "difficulty": [],
    },
)

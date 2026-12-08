"""Pin-pull v2: üst üste odalar; pim çekilince oda içeriği açık tabanlardan düşer. Altın toplanır, ATEŞ kahramanı öldürür ama BUZ (kalkan) bir ateşi söndürür.
Sıra her şeydir: buzu ateşten ÖNCE ulaştır, ateşi kapalı bir tabana park et. Seviye tohumdan üretilir, çözücü çözülebilirliği ve "aşağıdan yukarı / yukarıdan aşağı çekmek kazandırmaz" kuralını doğrular (JS)."""
from pydantic import BaseModel, Field, field_validator

from studio.config import _check_emojis
from studio.registry import ModuleSpec


class Params(BaseModel):
    chambers: int = Field(ge=5, le=7)                       # üst üste odalar (her odanın tabanında bir pim)
    coin_rooms: int = Field(ge=2, le=4)                     # toplam altın sayısı (odalara rastgele dağılır)
    hazards: int = Field(ge=1, le=3)                        # ateş + buz çifti sayısı (her ateş için bir buz)
    coin: str                                               # altın simgesi (çizilmiş ikon seti)
    danger: str                                             # tehlike simgesi (ateş/böcek)
    helper: str                                             # tehlikeyi etkisiz kılan simge (buz/kurbağa)
    _c = field_validator("coin")(lambda cls, v: _check_emojis([v])[0])
    _d = field_validator("danger")(lambda cls, v: _check_emojis([v])[0])
    _h = field_validator("helper")(lambda cls, v: _check_emojis([v])[0])


def validate(params: dict, difficulty: list) -> None:
    if params["coin_rooms"] + 2 * params["hazards"] > params["chambers"] * 2 - 2:
        raise ValueError("params: coin_rooms + 2 * hazards must be at most 2 * chambers - 2 (rooms hold two items at most and some rooms stay empty)")
    if len({params["coin"], params["danger"], params["helper"]}) != 3:
        raise ValueError("params: coin, danger and helper must be three different emojis")


def variation(cfg: dict, axis: str, rng) -> bool:
    p = cfg["params"]
    if axis == "difficulty":
        p["chambers"] = rng.choice([x for x in (5, 6, 7) if x != p["chambers"]])
        p["hazards"] = rng.choice([1, 2])
        p["coin_rooms"] = max(2, min(rng.choice([2, 3, 4]), p["chambers"] * 2 - 2 - 2 * p["hazards"]))
        return True
    if axis == "emojis":
        p["coin"], p["danger"], p["helper"] = rng.choice([("🪙", "🔥", "❄"), ("💎", "🔥", "⛄"), ("🍎", "🐛", "🐸"), ("⭐", "🔥", "❄")])
        return True
    return False


def scale(cfg: dict, s: float) -> None:
    """Template difficulty level relative to the current params: s < 1 easier, s > 1 harder."""
    if s == 1:
        return
    p = cfg["params"]
    step = -1 if s < 1 else 1
    p["chambers"] = min(7, max(5, p["chambers"] + step))
    p["hazards"] = min(3, max(1, p["hazards"] + step))


SPEC = ModuleSpec(
    name="pin_pull",
    label="Pim çek",
    doc="stacked chambers with pins; pulling a pin drops that chamber's contents through the open floors; collect all the gold, a fire kills the hero unless ice reaches the hero first; the order of the pins is the puzzle",
    default_mechanic="Chambers are stacked above a hero. Each chamber holds up to two items (gold, fire or ice) behind a pin. Pull a pin and its contents fall through every open floor below and pile onto the first closed floor; the item that fell last reaches the hero first. Collect all the gold: fire kills the hero unless an ice reaches the hero first to put it out. Pull the pins in the right order.",
    params=Params,
    keyframe=None,
    variation=variation,
    validate=validate, scale=scale,
    hooks=["Pull the right pin!", "Order matters!", "Ice before fire!", "Save the hero!"],
    rules="chambers 5-7; coin_rooms 2-4 (the total number of gold coins, spread over the rooms); hazards 1-3 (each is one fire plus one ice); coin_rooms + 2*hazards <= 2*chambers - 2; coin, danger (fire/bug) and helper (ice/frog that beats the danger) are three different emojis, for example 🪙 🔥 ❄ or 🍎 🐛 🐸.",
    emoji="📍", label_en="Pin pull", shipped=True,
    example={
        "module": "pin_pull", "seed": 4, "style": "polished", "font": "rounded", "scene": "castle", "character": "knight", "sound": True,
        "theme": {"bg": "#1b2a49", "fg": "#ffffff", "accent": "#ffb703", "cta_bg": "#2ecc71", "cta_fg": "#08210f"},
        "texts": {"title": "Pin Rescue", "hook": "Ice before fire!", "win": "Hero saved!", "cta": "PLAY FREE"},
        "params": {"chambers": 6, "coin_rooms": 3, "hazards": 2, "coin": "🪙", "danger": "🔥", "helper": "❄"},
        "difficulty": [],
    },
)

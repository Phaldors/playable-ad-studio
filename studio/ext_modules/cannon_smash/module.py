"""Top at, devir: kanonla blok kulelerini devir. Izgara tabanlı, deterministik yıkım (aynı tohum = aynı oyun): normal bloklar tek vuruşta, uzun çubuklar boyu kadar vuruşta,
taş bloklar (ağır) iki kat dayanıklı; kavanozlar tek vuruşta kırılır; altı boşalan blok düşer, düşen kavanoz ve (taş ise) hafif blok ezilir. Hedefe atış limiti içinde ulaş."""
from pydantic import BaseModel, Field

from studio.registry import ModuleSpec


class Params(BaseModel):
    towers: int = Field(ge=1, le=3)       # kule sayısı
    cols: int = Field(ge=2, le=5)         # kule başına sütun
    rows: int = Field(ge=3, le=7)         # kule yüksekliği (hücre)
    shots: int = Field(ge=2, le=6)        # top sayısı
    goal: int = Field(ge=50, le=100)      # temizlenmesi gereken hücre yüzdesi
    stone: int = Field(ge=0, le=4)        # ağır taş blok sayısı
    bars: int = Field(ge=0, le=4)         # uzun çubuk sayısı
    jars: int = Field(ge=0, le=10)        # kavanoz sayısı
    env: int = Field(default=0, ge=0, le=1)       # ortam: 0 çayır, 1 karlı buz
    layout: int = Field(default=0, ge=0, le=4)   # kule deseni (0 otomatik, 1 tam, 2 sütunlar, 3 köprü, 4 piramit)


def validate(params: dict, difficulty: list) -> None:
    cells = params["towers"] * params["cols"] * params["rows"]
    heavy = params["stone"] * 2 + params["bars"] * 3 + params["jars"]
    if heavy > cells * 0.75:
        raise ValueError(f"params: stone*2 + bars*3 + jars ({heavy}) must fit in 75% of the tower cells ({cells})")
    if params["towers"] * params["cols"] + (params["towers"] - 1) > 14:
        raise ValueError("params: towers * cols + gaps must be at most 14 cells wide")


def variation(cfg: dict, axis: str, rng) -> bool:
    p = cfg["params"]
    if axis == "difficulty":
        p["shots"] = rng.choice([x for x in (3, 4, 5) if x != p["shots"]])
        p["goal"] = rng.choice([60, 70, 80, 90])
        return True
    return False


def scale(cfg: dict, s: float) -> None:
    """Template difficulty level relative to the current params: s < 1 easier, s > 1 harder."""
    if s == 1:
        return
    p = cfg["params"]
    if s < 1:      # measured with the game's own physics on the default level: greedy bot 100%, random shots about 55%
        p.update(rows=max(3, p["rows"] - 2), shots=min(6, p["shots"] + 1), goal=max(50, p["goal"] - 10), stone=0)
    else:          # greedy bot 70%, random shots about 12% (the default level: 92% and 17%)
        p.update(rows=min(7, p["rows"] + 1), stone=min(4, p["stone"] + 2))


SPEC = ModuleSpec(
    name="cannon_smash",
    label="Top at, devir",
    doc="a cannon at the bottom fires balls at towers of blocks; aim by dragging and release to fire; blocks break or topple and the stack collapses; clear enough of the towers before the shots run out",
    default_mechanic="A cannon sits at the bottom of the screen and towers of blocks stand in front of it. Drag to aim and release to fire a ball. Normal blocks break in one hit, tall bars need more hits, heavy stone blocks are twice as tough, jars shatter in one hit, and blocks above a gap fall and crush jars. Clear the goal share of the blocks before the shots run out.",
    params=Params,
    keyframe=None,
    variation=variation,
    validate=validate, scale=scale,
    hooks=["Smash the tower!", "Aim and fire!", "Knock them all down!", "Break the jars!"],
    rules="towers 1-3; cols 2-5 per tower; rows 3-7; shots 2-6; goal 50-100 (percent of cells to clear); stone 0-4 heavy stone blocks; bars 0-4 tall bars; jars 0-10; stone*2 + bars*3 + jars at most 75% of the cells; towers*cols+gaps at most 14.",
    emoji="💥", label_en="Cannon smash", shipped=True,
    example={
        "module": "cannon_smash", "seed": 5, "style": "polished", "font": "rounded", "scene": "none", "character": "none", "sound": True, "juice": {"combo": False, "praise": False},
        "theme": {"bg": "#d9f1ff", "fg": "#0a1a40", "accent": "#ffd23f", "cta_bg": "#14206b", "cta_fg": "#ffffff"},
        "texts": {"title": "Cannon Smash", "hook": "Smash the tower!", "win": "Tower down!", "cta": "PLAY FREE"},
        "params": {"towers": 2, "cols": 3, "rows": 6, "shots": 4, "goal": 70, "stone": 2, "bars": 1, "jars": 3, "layout": 0, "env": 0},
        "difficulty": [],
    },
)

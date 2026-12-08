"""Cannon Smash: tap to fire a cannon ball at a structure on a stand and knock the pieces off. Matter.js physics (same seed + same shots = same game): the piece under the ball
flies off the back of a wide stand, its neighbours topple, jars shatter, stone is heavy and must crack first. Clear the goal share before the shots run out."""
from pydantic import BaseModel, Field

from studio.registry import ModuleSpec


class Params(BaseModel):
    towers: int = Field(ge=1, le=3)       # number of towers
    cols: int = Field(ge=2, le=9)         # column per tower
    rows: int = Field(ge=3, le=9)         # tower height (cell)
    shots: int = Field(ge=2, le=12)       # shot count
    goal: int = Field(ge=50, le=100)      # percentage of cells to clear
    stone: int = Field(ge=0, le=4)        # heavy stone block count
    bars: int = Field(ge=0, le=4)         # long bar count
    jars: int = Field(ge=0, le=10)        # jar count
    env: int = Field(default=0, ge=0, le=1)       # environment: 0 meadow, 1 snowy ice
    layout: int = Field(default=0, ge=0, le=8)   # 0 auto; towers: 1 full, 2 columns, 3 bridge, 4 pyramid; one wide stand: 5 wall, 6 cans, 7 castle, 8 rings
    intro: int = Field(default=1, ge=0, le=1)    # 1 = the ad plays a free opening shot by itself
    cannon_turn: int = Field(default=0, ge=0, le=7)   # turns an uploaded cannon .glb in 45 degree steps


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
        p["shots"] = rng.choice([x for x in range(p["shots"] - 1, p["shots"] + 3) if x != p["shots"] and 2 <= x <= 12])
        p["goal"] = rng.choice([80, 90, 100])
        return True
    return False


def scale(cfg: dict, s: float) -> None:
    """Template difficulty level relative to the current params: s < 1 easier, s > 1 harder."""
    if s == 1:
        return
    p = cfg["params"]
    if p["towers"] == 1 and p["cols"] >= 5:   # one wide stand, measured per pattern: with the opening shot, random play wins 57-88% on easy, 32-68% on the default 6 shots, 10-40% on hard; the greedy bot 64-100%
        if s < 1:
            p.update(shots=min(12, p["shots"] + 2), stone=0)
        else:
            p.update(stone=min(4, p["stone"] + 1))
        return
    if s < 1:      # measured with the game's own physics on the default level: greedy bot 100%, random shots about 55%
        p.update(rows=max(3, p["rows"] - 2), shots=min(12, p["shots"] + 1), goal=max(50, p["goal"] - 10), stone=0)
    else:          # greedy bot 70%, random shots about 12% (the default level: 92% and 17%)
        p.update(rows=min(9, p["rows"] + 1), stone=min(4, p["stone"] + 2))


# every picture or model of the game a user can swap in the Tweaker: (slot, name, kind). Images are 'item' assets tagged with the slot; models use the slot as their 3D role.
ART_SLOTS = ([("cs_backdrop", "Backdrop", "image"), ("cs_sky", "Sky", "image"), ("cs_ground", "Ground", "image"), ("cs_tree0", "Tree 1", "image"), ("cs_tree1", "Tree 2", "image")]
             + [(f"cs_face{i}", f"Block {c}", "image") for i, c in enumerate(("yellow", "red", "blue", "orange", "green", "violet"))]
             + [("cs_stone", "Stone block", "image"), ("cs_beam", "Beam", "image")]
             + [(f"cs_jar{i}", f"Can {c}", "image") for i, c in enumerate(("red", "blue", "orange", "green", "violet"), 1)]
             + [("cs_ball", "Cannon ball", "image"), ("cannon_3d", "Cannon (.glb)", "model"), ("stand_3d", "Stand (.glb)", "model")])


SPEC = ModuleSpec(
    name="cannon_smash",
    label="Top at, devir",
    doc="a cannon at the bottom fires balls at towers of blocks; tap to fire at that point; blocks break or topple and the stack collapses; clear enough of the towers before the shots run out",
    default_mechanic="A cannon sits at the bottom of the screen and towers of blocks stand in front of it. Tap to fire a ball at that point; shots can follow each other quickly. Normal blocks break in one hit, tall bars need more hits, heavy stone blocks are twice as tough, jars shatter in one hit, and blocks above a gap fall and crush jars. Clear the goal share of the blocks before the shots run out.",
    params=Params,
    keyframe=None,
    variation=variation,
    validate=validate, scale=scale,
    hooks=["Smash the tower!", "Aim and fire!", "Knock them all down!", "Break the jars!"],
    rules="towers 1-3; cols 2-9 per tower; rows 3-9; shots 2-12; goal 50-100 (percent of cells to clear); stone 0-4 heavy stone blocks; bars 0-4 tall bars; jars 0-10; stone*2 + bars*3 + jars at most 75% of the cells; towers*cols+gaps at most 14.",
    emoji="💥", label_en="Cannon smash", shipped=True,
    example={
        "module": "cannon_smash", "seed": 5, "style": "polished", "font": "rounded", "scene": "none", "character": "none", "sound": True, "juice": {"combo": False, "praise": False},
        "theme": {"bg": "#d9f1ff", "fg": "#0a1a40", "accent": "#ffd23f", "cta_bg": "#14206b", "cta_fg": "#ffffff"},
        "texts": {"title": "Cannon Smash", "hook": "Smash the tower!", "win": "Tower down!", "cta": "PLAY FREE"},
        "params": {"towers": 1, "cols": 6, "rows": 6, "shots": 6, "goal": 100, "stone": 0, "bars": 0, "jars": 0, "layout": 7, "env": 0, "intro": 1, "cannon_turn": 0},
        "difficulty": [],
    },
)

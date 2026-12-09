"""Block-blast: drag pieces to the grid, full rows/columns are cleared; clear as many lines as the target. A line can be completed on the first move (guaranteed); if a piece cannot be placed, the game is lost."""
from pydantic import BaseModel, Field

from studio.registry import ModuleSpec


class Params(BaseModel):
    size: int = Field(ge=6, le=8)                            # grid size (size x size)
    goal_lines: int = Field(ge=2, le=6)                      # number of lines to clear
    prefill: float = Field(ge=0.05, le=0.4)                  # initial full cell ratio (high = harder)
    slack: int = Field(ge=1, le=8)                           # extra piece above the required number of pieces for the smart bot (lower = harder)
    intro: int = Field(default=0, ge=0, le=1)                # 1 = the ad first drops one piece by itself and clears a row (not scored)


def validate(params: dict, difficulty: list) -> None:
    if params["goal_lines"] > params["size"]:
        raise ValueError("params.goal_lines must be at most size")


def variation(cfg: dict, axis: str, rng) -> bool:
    p = cfg["params"]
    if axis == "difficulty":
        p["size"] = rng.choice([6, 7, 8])
        p["goal_lines"] = min(p["size"], rng.choice([2, 3, 4, 5]))
        p["prefill"] = round(rng.choice([0.15, 0.25, 0.32]), 2)
        p["slack"] = rng.choice([2, 3, 4, 6])
        return True
    return False


def scale(cfg: dict, s: float) -> None:
    """Template difficulty level relative to the current params: s < 1 easier, s > 1 harder."""
    if s == 1:
        return
    p = cfg["params"]
    if s < 1:
        p.update(goal_lines=max(2, p["goal_lines"] - 1), prefill=round(max(0.05, p["prefill"] - 0.1), 2), slack=min(8, p["slack"] + 2))
    else:
        p.update(goal_lines=min(6, p["size"], p["goal_lines"] + 1), prefill=round(min(0.4, p["prefill"] + 0.07), 2), slack=max(1, p["slack"] - 2))


SPEC = ModuleSpec(
    name="block_blast",
    label="Blok yerleştir",
    doc="a grid and three block pieces; drag each piece onto the grid, full rows and columns clear; clear the goal number of lines before no piece fits",
    default_mechanic="Three block pieces wait under a grid. Drag a piece onto the grid; every full row or column clears. Clear the goal number of lines before none of your pieces fits any more.",
    params=Params,
    keyframe=None,
    variation=variation,
    validate=validate, scale=scale,
    hooks=["Fill the lines!", "Drag the blocks!", "Blast the rows!", "Don't run out of room!"],
    rules="size 6-8; goal_lines 2-6 and at most size; prefill 0.05-0.4 (more filled cells = harder); slack 1-8 extra pieces over what a smart player needs (fewer = harder, 3-4 is a fair challenge).",
    emoji="🧱", label_en="Block blast", shipped=True,
    example={
        "module": "block_blast", "seed": 2, "style": "chunky", "font": "chunky", "scene": "castle", "character": "none", "sound": True,
        "theme": {"bg": "#1a1b3a", "fg": "#ffffff", "accent": "#7b5cff", "cta_bg": "#ffd23f", "cta_fg": "#241500"},
        "texts": {"title": "Block Blast", "hook": "Fill the lines!", "win": "Boom! Cleared!", "cta": "PLAY FREE"},
        "params": {"size": 7, "goal_lines": 4, "prefill": 0.28, "slack": 3, "intro": 1},
        "difficulty": [],
    },
)

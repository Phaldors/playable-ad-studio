"""Difficulty estimate and target presets for the Tweaker's balance panel.

A game folder may ship `rl_balance.py` with `evaluate_balance(params, action, target)` (a real simulator); it is used when present.
The games `studio.difficulty` has a bot for are measured by playing the built ad on its own level.
Every other game gets a formula-based estimate from its parameters: a quick guide for the designer, not a measurement, and it is labelled so."""
from __future__ import annotations

import importlib

from . import difficulty

PRESETS = {
    "match3": {
        "easy": {"moves": 16, "goal": 180, "ice": 0, "crates": 0},
        "sweet_spot": {"moves": 12, "goal": 260, "ice": 4, "crates": 2},
        "hard": {"moves": 10, "goal": 290, "ice": 7, "crates": 4},
    },
    "block_blast": {
        "easy": {"goal_lines": 2, "prefill": 0.1, "slack": 5},
        "sweet_spot": {"goal_lines": 4, "prefill": 0.22, "slack": 3},
        "hard": {"goal_lines": 6, "prefill": 0.32, "slack": 1},
    },
    "bottle_sort": {
        "easy": {"colors": 3, "capacity": 3, "empty": 2, "pours": 5},
        "sweet_spot": {"colors": 4, "capacity": 4, "empty": 2, "pours": 7},
        "hard": {"colors": 5, "capacity": 4, "empty": 1, "pours": 11},
    },
    "merge_up": {
        "easy": {"target": 4, "items": 8, "moves": 16},
        "sweet_spot": {"target": 5, "items": 9, "moves": 12},
        "hard": {"target": 6, "items": 10, "moves": 10},
    },
}


def verdict(random_win: float, trained_win: float, avg_seconds: float) -> dict:
    """The band shown to the designer, from the win rates (percent) and the average play time."""
    if random_win >= 48 or avg_seconds < 11.5:
        return {"band": "Too Easy", "color": "#f59e0b", "summary": "Random play clears too easily or too fast — raise difficulty or tighten budget."}
    if trained_win < 68:
        return {"band": "Too Hard", "color": "#ef4444",
                "summary": "High difficulty: even trained RL struggles — great for 'Hard' hooks or ease params for higher completion."}
    if trained_win >= 82 and random_win <= 28 and 14.0 <= avg_seconds <= 26.0:
        return {"band": "Sweet Spot", "color": "#22c55e", "summary": "Optimal playable tension: strong skill gap, high RL clear rate, ideal 15–24s loop."}
    return {"band": "Balanced", "color": "#38bdf8", "summary": "Fair difficulty curve; nudge difficulty or click a target preset."}


def _pressure(module: str, p: dict) -> float:
    """How tight the level is: the goal compared with the budget and obstacles. Higher is harder."""
    if module == "match3":
        obstacles = float(p.get("ice", 0)) + float(p.get("crates", 0)) * 1.3
        return float(p.get("goal", 240)) / max(1.0, float(p.get("moves", 12)) * 24.0) + obstacles * 0.045
    if module == "block_blast":
        size = float(p.get("size", 6))
        goal = float(p.get("goal_lines", 4))
        prefill = float(p.get("prefill", 0.2))
        slack = float(p.get("slack", 3))
        return (goal * 0.24) + prefill * 1.4 + (8.0 - size) * 0.08 - slack * 0.07
    if module == "bottle_sort":
        left = min(1.0, float(p.get("pours") or 14) / 14.0)      # a nearly sorted start is proportionally easier
        return left * (float(p.get("colors", 4)) * float(p.get("capacity", 4))) / max(1.0, (float(p.get("empty", 2)) * 8.5))
    if module == "merge_up":
        return (float(p.get("target", 5)) * 2.6) / max(1.0, float(p.get("moves", 14)))
    budget = float(p.get("moves") or p.get("time_limit_s") or 14)
    goal = float(p.get("goal") or p.get("target") or 10)
    return goal / max(1.0, budget * 1.1)


def _estimate(module: str, params: dict) -> dict:
    pressure = _pressure(module, params)
    random_win = round(max(1.0, min(88.0, 74.0 - pressure * 52.0)), 1)
    trained_win = round(max(random_win + 10.0, min(99.0, 118.0 - pressure * 36.0)), 1)
    seconds = round(max(8.0, min(30.0, 8.5 + pressure * 10.5)), 1)
    return {
        "engine": "Formula estimate, not played",
        "random_win_pct": random_win,
        "greedy_win_pct": round((random_win + trained_win) / 2, 1),
        "rl_win_pct": trained_win,
        "near_miss_pct": round(max(5.0, min(48.0, (100.0 - trained_win) * 0.65 + 10.0)), 1),
        "avg_duration_s": seconds,
        "skill_gap": round(trained_win - random_win, 1),
        "verdict": verdict(random_win, trained_win, seconds),
    }


def _game_simulator(module: str):
    try:
        found = importlib.import_module(f"studio.ext_modules.{module}.rl_balance")
    except Exception:  # noqa: BLE001
        return None
    return found if hasattr(found, "evaluate_balance") else None


def evaluate(config: dict, action: str = "eval", target: str = "sweet_spot") -> dict:
    """Answer for the balance panel. With action "auto" the target preset is applied first and returned as `recommended_params`."""
    module = str(config.get("module") or "")
    params = dict(config.get("params") or {})
    simulator = _game_simulator(module)
    if simulator is not None and module not in difficulty.GAMES:
        result = simulator.evaluate_balance(params, action=action, target=target)
        result["ok"] = True
        result["verdict"] = verdict(result["random_win_pct"], result["rl_win_pct"], result["avg_duration_s"])
        return result
    recommended = None
    preset = PRESETS.get(module, {}).get(target) if action == "auto" else None
    if action == "auto" and simulator is not None:                           # the game ships its own measured presets
        recommended = simulator.evaluate_balance(params, action=action, target=target).get("recommended_params")
        params = {**params, **(recommended or {})}
    elif preset:
        recommended = {k: v for k, v in preset.items() if k in params}     # only knobs this config already has
        params = {**params, **recommended}
    if module in difficulty.GAMES:
        try:
            r = difficulty.measure({**config, "params": params})
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "error": f"playing the level failed: {str(e)[:160]}"}
        return {"ok": True, "engine": f"Played on this level, {r['runs']} casual games", "random_win_pct": r["casual_win_pct"],
                "rl_win_pct": 100.0 if r["careful_won"] else 0.0, "avg_duration_s": r["seconds"], "moves": r["careful_moves"],
                "verdict": r["verdict"], "recommended_params": recommended}
    return {"ok": True, **_estimate(module, params), "recommended_params": recommended}

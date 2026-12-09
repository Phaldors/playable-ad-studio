"""Duration estimate: ESTIMATES the minimum time a playable takes from start to win (not a measurement).

Why an estimate: game duration depends on the player's speed and there is no real solver bot for all 15 games. The model adds two parts:
  * number of actions x time per action (one tap/drag: A_FAST = 0.6 s very fast player, A_TYP = 1.0 s typical player; BOTH ARE ASSUMPTIONS)
  * the game's own forced waits (spawn intervals, animations; from the config and the template's constants)
The output is a RANGE: (fast, typical). Industry observation (Playable Factory's 2022 report, second-hand): playables of 0-10 s perform better; this is used as a
reference line (TARGET_S = 10) but is NOT A PROVEN RULE. For real durations at least 5 people must be timed; tests/test_duration.py compares three new games with a real bot
(the estimate must stay within 20% of the bot's time)."""
from __future__ import annotations

import math

A_FAST, A_TYP = 0.6, 1.0     # seconds / conscious action (assumption)
TARGET_S = 10.0              # second-hand industry figure: 0-10 sec short playable (unverified)


def _t(actions: float, waits: float) -> tuple[float, float]:
    return (round(actions * A_FAST + waits, 1), round(actions * A_TYP + waits, 1))


def _tap_score(p, d):
    k = (d or [{}])[0]
    pace = p["goal"] * k.get("spawn_ms", 1000) / 1000          # targets come in order: speed is limited by game tempo
    return (round(max(pace, p["goal"] * A_FAST), 1), round(max(pace, p["goal"] * A_TYP), 1))


def _memory(p, d):
    mism = math.ceil(p["pairs"] / 2)                           # assumption: one mismatch every two pairs
    return _t(2 * p["pairs"] + 2 * mism, p.get("peek_ms", 0) / 1000 + mism * p["flip_back_ms"] / 1000)


def _catch(p, d):
    k = (d or [{}])[0]
    needed = p["goal"] / max(0.2, 1 - k.get("bad_pct", 0) / 100)
    t = needed * k.get("spawn_ms", 1000) / 1000 + k.get("fall_ms", 2000) / 1000
    return (round(t, 1), round(t, 1))


def _sort(p, d):
    return _t(2 * p["count"], 0.3 * p["count"])


def _runner(p, d):
    k = (d or [{}])[0]
    t = p["goal"] * k.get("spawn_ms", 1500) / 1000 + k.get("cross_ms", 3000) / 1000
    return (round(t, 1), round(t, 1))


def _drag_drop(p, d):
    return _t(p["count"], 0.4 * p["count"])


def _match3(p, d):
    need = min(p["moves"], math.ceil(p["goal"] / 35))          # assumption: ~35 points / move
    return _t(need, 0.9 * need)


def _bottle_sort(p, d):
    moves = p.get("pours") or 2 * p["colors"] + 2              # short puzzle: known; else assume ~2 moves / color + 2
    return _t(moves * 1.6, 0.6 * moves)                         # move = select + pour (1.6 action)


def _block_blast(p, d):
    pieces = math.ceil(p["goal_lines"] * 2.2)                   # assumption: ~2.2 pieces per row
    return _t(pieces * 1.3, 0.6 * pieces)


def _merge_up(p, d):
    merges = max(2, 2 ** (p["target"] - 2))                     # assumption: ~2^(target-2) merges to target level
    return _t(merges * 1.5, 0.4 * merges)


def _pin_pull(p, d):
    return _t(p["chambers"] * 1.5, 1.0 * p["chambers"])


def _tap_away(p, d):
    cars = max(4, round(p["cols"] * p["rows"] * p["fill"] / 2.4))
    return _t(cars, 0.3 * cars)


def _odd_one(p, d):
    return _t(p["rounds"] * 1.5, 0.5 * p["rounds"])             # 1.5 action: search + touch; turn transition 0.5 sec


def _gate_rush(p, d):
    return _t(p["rows"], 0.5 * p["rows"] + 1.3)                 # row transition + boss encounter


def _draw_shield(p, d):
    return _t(2, (p["count"] - 1) * p["gap_ms"] / 1000 + 0.35 + 2.4)   # drawing + hazard fall schedule; 2.4 sec = last hazard falling and sliding (corrected by measuring with real bot: 1.6 sec was missing 0.8 sec)


MODELS = {"tap_score": _tap_score, "memory": _memory, "catch": _catch, "sort": _sort, "runner": _runner, "drag_drop": _drag_drop, "match3": _match3, "bottle_sort": _bottle_sort,
          "block_blast": _block_blast, "merge_up": _merge_up, "pin_pull": _pin_pull, "tap_away": _tap_away, "odd_one": _odd_one, "gate_rush": _gate_rush, "draw_shield": _draw_shield}


def estimate(cfg: dict) -> dict:
    """{module, fast_s, typical_s, within_target (fast prediction <= TARGET_S), note}. If no model (new module), None values and an explicit note."""
    m = cfg["module"]
    f = MODELS.get(m)
    if f is None:
        return {"module": m, "fast_s": None, "typical_s": None, "within_target": None, "note": "no duration model for this module"}
    lo, hi = f(cfg["params"], cfg.get("difficulty") or [])
    return {"module": m, "fast_s": lo, "typical_s": hi, "within_target": lo <= TARGET_S,
            "note": "model estimate from assumed action times and the template's pacing constants; not measured with players"}


def table(configs: dict) -> str:
    L = ["| module | fast player (s) | typical player (s) | fast estimate ≤ 10 s |", "| --- | --- | --- | --- |"]
    for m, c in configs.items():
        e = estimate(c)
        L.append(f"| {m} | {e['fast_s']} | {e['typical_s']} | {'yes' if e['within_target'] else 'NO'} |" if e["fast_s"] is not None else f"| {m} | – | – | no model |")
    L += ["", f"Assumptions: {A_FAST} s (fast) and {A_TYP} s (typical) per deliberate tap/drag; pacing and animation constants from the templates.",
          "The 10 s target comes from a second-hand industry observation (2022 data, not verified); estimates are not measurements."]
    return "\n".join(L) + "\n"


def main():
    import json
    import sys

    from .example import EXAMPLES
    if len(sys.argv) > 1:
        print(json.dumps(estimate(json.load(open(sys.argv[1]))), indent=1))
    else:
        print(table(EXAMPLES))


if __name__ == "__main__":
    main()

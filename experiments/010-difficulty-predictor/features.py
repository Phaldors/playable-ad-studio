"""Initial-state features for the difficulty predictor (computed only from the starting position and the params, never from the solver)."""
from __future__ import annotations

import itertools
import math

FEATURES = ["colors", "capacity", "empty", "tubes", "mixed_adjacent", "frac_mixed_adjacent", "tops_distinct", "top_pairs_same", "top_run_mean", "uniform_tubes",
            "bury_max", "bury_mean", "bury_std", "spread_mean", "spread_max", "inversions", "mutual_block_pairs", "bottom_distinct"]


def canonical(ts, n_colors: int):
    """Canonical key: minimum over all colour relabelings of the sorted tube tuples. Equivalent puzzles (renamed colours, reordered tubes) share it."""
    best = None
    for perm in itertools.permutations(range(n_colors)):
        k = tuple(sorted(tuple(perm[c] for c in t) for t in ts))
        if best is None or k < best:
            best = k
    return best


def features(ts, colors: int, capacity: int, empty: int) -> dict:
    full = [t for t in ts if t]
    mixed = sum(sum(1 for a, b in zip(t, t[1:]) if a != b) for t in full)
    pairs_total = sum(max(0, len(t) - 1) for t in full)
    tops = [t[-1] for t in full]
    top_pairs_same = sum(1 for a, b in itertools.combinations(tops, 2) if a == b)
    top_runs = []
    for t in full:
        r = 0
        for x in reversed(t):
            if x != t[-1]:
                break
            r += 1
        top_runs.append(r)
    uniform = sum(1 for t in full if len(set(t)) == 1)
    # burial depth of every unit = number of layers above it; per colour: sum of depths
    bury = [0] * colors
    spread = [0] * colors
    inversions = 0
    above = set()                                                     # (upper colour, lower colour) pairs seen with upper != lower
    for t in full:
        for pos, c in enumerate(t):
            bury[c] += len(t) - 1 - pos
        for c in set(t):
            spread[c] += 1
        for lo in range(len(t)):
            for hi in range(lo + 1, len(t)):
                if t[hi] != t[lo]:
                    inversions += 1
                    above.add((t[hi], t[lo]))
    mutual = sum(1 for a, b in above if a < b and (b, a) in above)
    mean = lambda xs: sum(xs) / len(xs)
    bm = mean(bury)
    return {
        "colors": colors, "capacity": capacity, "empty": empty, "tubes": colors + empty,
        "mixed_adjacent": mixed, "frac_mixed_adjacent": mixed / pairs_total if pairs_total else 0.0,
        "tops_distinct": len(set(tops)), "top_pairs_same": top_pairs_same, "top_run_mean": mean(top_runs), "uniform_tubes": uniform,
        "bury_max": max(bury), "bury_mean": bm, "bury_std": math.sqrt(mean([(b - bm) ** 2 for b in bury])),
        "spread_mean": mean(spread), "spread_max": max(spread), "inversions": inversions, "mutual_block_pairs": mutual,
        "bottom_distinct": len({t[0] for t in full}),
    }

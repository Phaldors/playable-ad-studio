"""Build the puzzle dataset: for every parameter combination and many seeds, generate the puzzle exactly as the game does, compute the two targets
(shortest solution length by BFS; success rate of a random player within 2x the optimal number of moves) and the initial-state features.
Usage: python build_dataset.py [seeds_per_combo=1500]   ->   data/dataset.csv"""
from __future__ import annotations

import csv
import hashlib
import itertools
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import features as F
import sim

HERE = Path(__file__).resolve().parent
COMBOS = list(itertools.product((3, 4, 5), (3, 4), (1, 2)))           # colors, capacity, empty tubes


def one(args):
    colors, capacity, empty, seed = args
    g = sim.Game(colors, capacity, empty)
    ts = g.generate(seed)
    opt, _ = sim.optimal_moves(g, ts)
    if opt is None:
        return None
    rate = sim.random_win_rate(g, ts, games=300, cap=max(8, 2 * opt), seed=seed)
    canon = F.canonical(ts, colors)
    split_bucket = int(hashlib.sha1(repr((colors, capacity, empty, canon)).encode()).hexdigest(), 16) % 100          # split by canonical puzzle: equivalent puzzles never straddle splits
    row = {"colors": colors, "capacity": capacity, "empty": empty, "seed": seed, "canon": hashlib.sha1(repr(canon).encode()).hexdigest()[:12],
           "bucket": split_bucket, "opt_moves": opt, "rand_win_2x": round(rate, 4)}
    row.update(F.features(ts, colors, capacity, empty))
    return row


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 1500
    jobs = [(c, k, e, s) for (c, k, e) in COMBOS for s in range(1, n + 1)]
    t0 = time.time()
    with ProcessPoolExecutor() as ex:
        rows = [r for r in ex.map(one, jobs, chunksize=50) if r]
    seen, uniq = set(), []
    for r in rows:                                                    # keep one row per canonical puzzle (equivalent puzzles are the same data point)
        k = (r["colors"], r["capacity"], r["empty"], r["canon"])
        if k not in seen:
            seen.add(k); uniq.append(r)
    cols = ["colors", "capacity", "empty", "seed", "canon", "bucket", "opt_moves", "rand_win_2x"] + [c for c in F.FEATURES if c not in ("colors", "capacity", "empty")]
    out = HERE / "data" / "dataset.csv"
    out.parent.mkdir(exist_ok=True)
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in uniq:
            w.writerow({c: r[c] for c in cols})
    print(f"{len(jobs)} generated, {len(rows)} solvable, {len(uniq)} unique canonical puzzles in {time.time() - t0:.0f}s -> {out}")
    for combo in COMBOS:
        c = [r for r in uniq if (r["colors"], r["capacity"], r["empty"]) == combo]
        print(combo, "unique", len(c), "opt mean", round(sum(r["opt_moves"] for r in c) / max(1, len(c)), 2), "rand mean", round(sum(r["rand_win_2x"] for r in c) / max(1, len(c)), 3))


if __name__ == "__main__":
    main()

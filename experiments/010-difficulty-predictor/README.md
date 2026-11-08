# 010: Difficulty predictor (Tube sort)

**Question.** Can a small ML model predict, from the starting position alone, how hard a Tube sort puzzle is, so the studio can pick or reject puzzles without running a solver or a bot?

**Important limit, up front.** "Difficulty" here is a *bot/solver proxy*, not human difficulty. No human played these puzzles. The result says the model learns the solver's and a random bot's view of difficulty; whether people agree is untested.

## Setup
- `sim.py`: pure-Python replica of the game's rules, seeded generator (mulberry32) and solver. `tests/test_tube_sim.py` checks it against the real game page: identical starting position for 8 seeds x 12 parameter combinations (96 puzzles, all equal).
- `build_dataset.py`: 12 combinations (3-5 colours x capacity 3-4 x 1-2 empty tubes) x 3000 seeds = 36,000 puzzles, reduced to **19,691 unique puzzles** after removing duplicates up to colour renaming and tube order (canonical form). Combos (3,3,x) only have ~45 distinct puzzles each.
- Targets: (1) `opt_moves`: shortest solution length (BFS, exact). (2) `rand_win_2x`: fraction of 300 random-play games that solve it within 2x the optimal move count. For 2-empty-tube combos this is ~0.9-1.0 for almost everything (saturated), so it is evaluated on 1-empty combos only.
- Features (`features.py`): 15 hand-built descriptors of the starting position (mixed adjacent layers, burial depth of each colour, how many tops share a colour, mutual blocking pairs, ...) plus the size parameters. No solver output is used as a feature.
- Splits are by canonical puzzle (hash bucket): 70/15/15 train/val/test, so equivalent puzzles never straddle splits. Second evaluation: leave-one-combo-out (train on 11 sizes, test on the 12th).
- Models: Ridge, HistGradientBoosting. Baselines: global mean, per-combo mean (what the size parameters alone can say), and a one-feature model.

## Results (test split, n about 3000 / 1450)

| Target | Per-combo-mean baseline | One feature (`mixed_adjacent`) + params | Ridge, all features | HistGB, all features |
| --- | --- | --- | --- | --- |
| `opt_moves` MAE (moves) / R2 | 1.18 / 0.69 | 0.45 / 0.96 | 0.34 / 0.975 | **0.29 / 0.98** |
| `rand_win_2x` MAE / R2 (1-empty combos) | 0.186 / 0.14 | 0.18 / 0.18 | 0.14 / 0.47 | **0.098 / 0.70** |

- Leave-one-combo-out (unseen puzzle sizes): `opt_moves` MAE 0.35, R2 0.97 (works); `rand_win_2x` HistGB R2 0.17 but Ridge 0.44 (the tree model does not extrapolate to unseen sizes; the linear one does somewhat).
- Within a combo, ranking puzzles by predicted difficulty: Spearman 0.96 (`opt_moves`), 0.78 (`rand_win_2x`).
- Noise floor of the random-play target: 300 games give a standard error of about 0.02, so MAE 0.098 is not yet at the floor.
- Permutation importance (HistGB): for `opt_moves`, `mixed_adjacent` dominates (+2.6 moves of MAE when shuffled; next feature 0.23). For `rand_win_2x`, burial-depth spread (`bury_std`), distinct bottom colours and colour count.

## Honest reading
1. **`opt_moves` is almost a counting problem.** One feature, the number of mixed adjacent layers, already gives R2 0.96 and a within-combo Spearman of 0.87-0.97. The full model adds only 0.16 moves of MAE. This is a nice result about the puzzle, but it is *not* an impressive ML result, and the solver is cheap anyway (milliseconds), so a predictor buys nothing for this target.
2. **`rand_win_2x` is where the model earns its place**: size parameters explain R2 0.14 of it, the state features take it to 0.70. It is a bot-failure rate, so it is the closer proxy to "players get stuck", but still a proxy.
3. Generalisation to new sizes holds for the optimum, only weakly for the random-bot rate.
4. Everything is synthetic and for one game. Calibration against human play (even 5 people) is the missing step; features and the random-bot target were fixed before looking at test results, but the choice of 2x-optimal as the cap was made after seeing that a fixed cap saturated.

## Reproduce
```bash
python build_dataset.py 3000   # ~40 s
python train_eval.py           # writes data/results.json
```

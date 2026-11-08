"""Train and evaluate difficulty predictors. Two targets, two evaluations, three baselines.
Splits are by canonical puzzle (bucket column), so equivalent puzzles never leak across train/val/test.
Usage: python train_eval.py  -> prints a report and writes data/results.json"""
from __future__ import annotations

import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import features as F

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
df = pd.read_csv(HERE / "data" / "dataset.csv")
PARAMS = ["colors", "capacity", "empty"]
ALL = [c for c in F.FEATURES]
STATE = [c for c in ALL if c not in PARAMS + ["tubes"]]
combo = df[PARAMS].astype(str).agg("-".join, axis=1)
df["combo"] = combo


def models():
    return {"ridge": make_pipeline(StandardScaler(), Ridge(alpha=1.0)),
            "hgb": HistGradientBoostingRegressor(max_depth=4, learning_rate=0.06, max_iter=300, random_state=0)}


def within_spearman(d, pred, y):
    """Mean Spearman between prediction and truth INSIDE each combo: does it rank puzzles of the same size? (params alone can't)"""
    vals = []
    for c, g in d.groupby("combo"):
        if len(g) > 20 and g[y].nunique() > 2 and np.std(pred[g.index]) > 1e-9:
            vals.append(spearmanr(pred[g.index], g[y]).correlation)
    return float(np.mean(vals)) if vals else float("nan")


def score(d, pred, y):
    pred = pd.Series(pred, index=d.index)
    return {"mae": round(mean_absolute_error(d[y], pred), 3), "r2": round(r2_score(d[y], pred), 3),
            "rho": round(float(spearmanr(pred, d[y]).correlation), 3), "within_rho": round(within_spearman(d, pred, y), 3)}


def run(y, sub):
    out = {}
    tr, va, te = sub[sub.bucket < 70], sub[(sub.bucket >= 70) & (sub.bucket < 85)], sub[sub.bucket >= 85]
    base_global = pd.Series(tr[y].mean(), index=te.index)
    pc = tr.groupby("combo")[y].mean()
    base_combo = te["combo"].map(pc)
    out["split_sizes"] = [len(tr), len(va), len(te)]
    out["baseline_global_mean"] = score(te, base_global.values, y)
    out["baseline_per_combo_mean"] = score(te, base_combo.fillna(tr[y].mean()).values, y)
    for name, feats in (("params_only", PARAMS), ("one_feature_mixed_adjacent+params", PARAMS + ["mixed_adjacent"]), ("state_only", STATE), ("all", ALL)):
        for mname, m in models().items():
            m.fit(tr[feats], tr[y])
            out[f"{mname}[{name}]"] = score(te, m.predict(te[feats]), y)
    # leave-one-combo-out (tests transfer to unseen puzzle sizes); uses only state features + params so it must extrapolate
    loco = {}
    for name, feats in (("ridge", ALL), ("hgb", ALL)):
        preds = pd.Series(index=sub.index, dtype=float)
        for c in sub.combo.unique():
            trn, tst = sub[sub.combo != c], sub[sub.combo == c]
            m = models()[name]; m.fit(trn[feats], trn[y]); preds[tst.index] = m.predict(tst[feats])
        pm = sub.groupby("combo")[y].transform("mean")
        loco[name] = {"mae": round(mean_absolute_error(sub[y], preds), 3), "r2": round(r2_score(sub[y], preds), 3),
                      "rho": round(float(spearmanr(preds, sub[y]).correlation), 3), "within_rho": round(within_spearman(sub, preds.values, y), 3)}
    pg = pd.Series(index=sub.index, dtype=float)
    for c in sub.combo.unique():
        pg[sub.combo == c] = sub[sub.combo != c][y].mean()
    loco["global_mean_baseline"] = {"mae": round(mean_absolute_error(sub[y], pg), 3), "r2": round(r2_score(sub[y], pg), 3)}
    out["leave_one_combo_out"] = loco
    # permutation importance of the best state-aware model on the test split
    m = models()["hgb"]; m.fit(tr[ALL], tr[y])
    pi = permutation_importance(m, te[ALL], te[y], n_repeats=10, random_state=0, scoring="neg_mean_absolute_error")
    out["perm_importance_mae"] = {f: round(float(v), 3) for f, v in sorted(zip(ALL, pi.importances_mean), key=lambda t: -t[1])[:8]}
    # error analysis: where is hgb[all] worst
    pred = pd.Series(m.predict(te[ALL]), index=te.index)
    err = (pred - te[y]).abs()
    out["worst_combos_mae"] = {k: round(float(v), 3) for k, v in err.groupby(te["combo"]).mean().sort_values(ascending=False).head(3).items()}
    return out


res = {}
res["opt_moves (all combos)"] = run("opt_moves", df)
e1 = df[df["empty"] == 1].reset_index(drop=True)
res["rand_win_2x (empty=1 only; empty=2 is saturated near 1.0)"] = run("rand_win_2x", e1)
(HERE / "data" / "results.json").write_text(json.dumps(res, indent=1))
for k, v in res.items():
    print("\n=====", k, "| train/val/test:", v["split_sizes"])
    for kk, vv in v.items():
        if kk == "split_sizes":
            continue
        print(f"  {kk}: {vv}")

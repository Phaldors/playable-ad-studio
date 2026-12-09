"""Experiment 013: recall per defect type for the VLM (verdict WARN/FAIL = flag) and for the hard gates, false-flag rate on clean items, AUC of the VLM score.
PYTHONPATH=. .venv/bin/python experiments/013-vlm-qa-ungated-defects/analyze.py"""
import json
import math
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
R = HERE / "results"


def wilson(k, n, z=1.96):
    if not n:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(c - h, 2), round(c + h, 2))


def load(p):
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


def auc(neg, pos):
    """P(score of a defective item < score of a clean item); ties count half."""
    if not neg or not pos:
        return None
    s = sum((d < c) + 0.5 * (d == c) for d in pos for c in neg)
    return round(s / (len(neg) * len(pos)), 2)


def main():
    vlm, gates = load(R / "raw_vlm.jsonl"), {g["id"]: g for g in load(R / "gates.jsonl")}
    by = defaultdict(lambda: {"n": 0, "vlm": 0, "gate": 0, "either": 0, "gate_n": 0})
    scores = defaultdict(list)
    for r in vlm:
        k = r["label"]
        flag = r["result"]["verdict"] != "PASS"
        g = gates.get(r["id"])
        b = by[k]
        b["n"] += 1
        b["vlm"] += flag
        scores["clean" if k == "clean" else "bad"].append(r["result"]["score"])
        if g:
            b["gate_n"] += 1
            b["gate"] += bool(g["failed"])
            b["either"] += flag or bool(g["failed"])
    rows = {}
    for k, b in by.items():
        rows[k] = {**b, "vlm_ci": wilson(b["vlm"], b["n"]), "gate_ci": wilson(b["gate"], b["gate_n"])}
        print(f"{k:16s} n={b['n']:2d}  VLM {b['vlm']:2d}/{b['n']} {rows[k]['vlm_ci']}   gates {b['gate']:2d}/{b['gate_n']} {rows[k]['gate_ci']}   either {b['either']}/{b['gate_n']}")
    bad = [k for k in by if k != "clean"]
    tot = {x: sum(by[k][x] for k in bad) for x in ("n", "vlm", "gate", "either", "gate_n")}
    print(f"ALL DEFECTS      n={tot['n']}  VLM {tot['vlm']}/{tot['n']} {wilson(tot['vlm'], tot['n'])}   gates {tot['gate']}/{tot['gate_n']} {wilson(tot['gate'], tot['gate_n'])}   either {tot['either']}/{tot['gate_n']}")
    a = auc(scores["clean"], scores["bad"])
    print("VLM score AUC (defective below clean):", a)
    (R / "summary.json").write_text(json.dumps({"by_type": rows, "all_defects": tot, "auc": a}, indent=1, default=list) + "\n")


if __name__ == "__main__":
    main()

"""Experiment 014: flag rate per type for V0..V5 on a set (dev or test). V1 threshold T = lowest mean score of any clean dev item (DESIGN.md).
PYTHONPATH=. .venv/bin/python experiments/014-vlm-qa-heldout/analyze.py <dev|test>"""
import json
import math
import sys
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
    return (round(max(0, c - h), 2), round(min(1, c + h), 2))


def load(p):
    return {r["id"]: r for r in map(json.loads, p.read_text(encoding="utf-8").splitlines())} if p.exists() else {}


def threshold():
    dev = load(HERE.parent / "013-vlm-qa-ungated-defects" / "results" / "raw_vlm.jsonl")
    return min(r["result"]["score"] for r in dev.values() if r["label"] == "clean")


def main(which):
    t = threshold()
    v0, v2 = load(R / f"{which}_V0.jsonl"), load(R / f"{which}_V2.jsonl")
    if which == "dev":
        v0 = load(HERE.parent / "013-vlm-qa-ungated-defects" / "results" / "raw_vlm.jsonl")
    gates = load(R / f"{which}_gates.jsonl")
    ids = sorted(set(v0) | set(v2) | set(gates))
    cols = {"V0 prod": lambda i: v0[i]["result"]["verdict"] != "PASS" if i in v0 else None,
            f"V1 score<{t}": lambda i: v0[i]["result"]["score"] < t if i in v0 else None,
            "V2 regions": lambda i: v2[i]["result"]["verdict"] != "PASS" if i in v2 else None,
            "V3 gates": lambda i: bool(gates[i]["failed"]) if i in gates else None}
    cols["V4 V2|V3"] = lambda i: (cols["V2 regions"](i) or cols["V3 gates"](i)) if cols["V2 regions"](i) is not None and cols["V3 gates"](i) is not None else None
    cols["V5 V0|V3"] = lambda i: (cols["V0 prod"](i) or cols["V3 gates"](i)) if cols["V0 prod"](i) is not None and cols["V3 gates"](i) is not None else None
    labels = {}
    for i in ids:
        labels[i] = (v0.get(i) or v2.get(i) or gates.get(i))["label"]
    types = sorted({v for v in labels.values() if v != "clean"}, key=lambda t_: t_)
    out = {}
    print(f"{'':16s}" + "".join(f"{c:>16s}" for c in cols))
    groups = [("clean", ["clean"])] + [(t_, [t_]) for t_ in types]
    old = [t_ for t_ in types if t_ in ("stray_text", "board_blank", "board_offscreen", "hud_clipped", "board_covered")]
    new = [t_ for t_ in types if t_ not in old]
    groups += [("OLD types", old), ("NEW types", new), ("ALL faults", types)]
    for name, ts in groups:
        row = f"{name:16s}"
        for c, f in cols.items():
            sel = [i for i in ids if labels[i] in ts and f(i) is not None]
            k = sum(bool(f(i)) for i in sel)
            row += f"{f'{k}/{len(sel)}':>16s}"
            out.setdefault(name, {})[c] = [k, len(sel), wilson(k, len(sel))]
        print(row)
    (R / f"summary_{which}.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])

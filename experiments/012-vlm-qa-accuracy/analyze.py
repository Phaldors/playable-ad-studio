"""Experiment 012 (small version): metrics from results/raw_A.jsonl against the criteria frozen in FREEZE.json.

Run: python experiments/012-vlm-qa-accuracy/analyze.py   (prints a table, writes results/summary.md)
"""
import json
import sys
import math
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent
KEYS = ("score", "ok", "cta_ok", "clarity_ok")


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - h) / d, (c + h) / d)


def auc(pos, neg):
    """P(score of a defective item < score of a clean item); ties count 0.5."""
    if not pos or not neg:
        return float("nan")
    s = sum(1.0 if p < q else 0.5 if p == q else 0.0 for p in pos for q in neg)
    return s / (len(pos) * len(neg))


def kappa(tp, fn, fp, tn):
    n = tp + fn + fp + tn
    po = (tp + tn) / n
    pe = ((tp + fn) * (tp + fp) + (fp + tn) * (fn + tn)) / (n * n)
    return (po - pe) / (1 - pe) if pe != 1 else float("nan")


def pct(x):
    return f"{100 * x:.0f}%"


def ci(k, n):
    lo, hi = wilson(k, n)
    return f"{k}/{n} = {pct(k / n if n else 0)} (95% CI {pct(lo)} to {pct(hi)})"


COND = "B" if "--cond=B" in sys.argv else "A"


def main():
    freeze = json.loads((HERE / "FREEZE.json").read_text(encoding="utf-8"))
    crit = freeze["criteria"]
    rows = [json.loads(x) for x in (HERE / "results" / f"raw_{COND}.jsonl").read_text(encoding="utf-8").splitlines()]
    by = defaultdict(list)
    for r in rows:
        r["flag"] = r["result"]["verdict"] != "PASS"
        by[r["label"]].append(r)
    clean, bad = by["clean"], [r for r in rows if r["label"] != "clean"]
    out = [f"# Results: {freeze['experiment']}", "", f"Model `{freeze['model']['name']}` (digest `{freeze['model']['digest'][:12]}`), {len(rows)} items "
           f"({len(clean)} clean, {len(bad)} defective), one pass, " + ("strict checklist prompt (condition B)." if COND == "B" else "production prompt."), ""]
    tp = sum(r["flag"] for r in bad)
    fp = sum(r["flag"] for r in clean)
    fn, tn = len(bad) - tp, len(clean) - fp
    out += ["## Per defect type", "", "| Type | Flagged (recall) | PASS / WARN / FAIL | Mean score |", "| --- | --- | --- | --- |"]
    rec = {}
    for d in ("low_contrast", "tiny", "clipped", "covered", "missing"):
        rs = by[d]
        k = sum(r["flag"] for r in rs)
        rec[d] = k / len(rs) if rs else 0
        v = [sum(r["result"]["verdict"] == x for r in rs) for x in ("PASS", "WARN", "FAIL")]
        out.append(f"| {d} | {ci(k, len(rs))} | {v[0]} / {v[1]} / {v[2]} | {sum(r['result']['score'] for r in rs) / len(rs):.0f} |")
    v = [sum(r["result"]["verdict"] == x for r in clean) for x in ("PASS", "WARN", "FAIL")]
    out.append(f"| clean (false flags) | {ci(fp, len(clean))} | {v[0]} / {v[1]} / {v[2]} | {sum(r['result']['score'] for r in clean) / len(clean):.0f} |")
    a = auc([r["result"]["score"] for r in bad], [r["result"]["score"] for r in clean])
    silent = sum(any(k not in r[o] for o in ("p", "l") for k in KEYS) for r in rows)
    errs = sum(any("_error" in r[o] for o in ("p", "l")) for r in rows)
    out += ["", "## Summary metrics", "", f"- Overall recall: {ci(tp, len(bad))}", f"- False-flag rate on clean items: {ci(fp, len(clean))}",
            f"- Cohen's kappa (flag vs truth): {kappa(tp, fn, fp, tn):.2f}", f"- AUC of the score (defective below clean): {a:.2f}",
            f"- Items with at least one silently defaulted key: {ci(silent, len(rows))}; model call or JSON errors: {errs}", ""]
    checks = [("Overall recall >= %s" % pct(crit["overall_recall_min"]), tp / len(bad) >= crit["overall_recall_min"])]
    for d, m in crit["per_type_recall_min"].items():
        checks.append((f"Recall {d} >= {pct(m)}", rec[d] >= m))
    checks += [("False-flag rate <= %s" % pct(crit["false_flag_rate_max"]), fp / len(clean) <= crit["false_flag_rate_max"]),
               ("AUC >= %.2f" % crit["auc_min"], a >= crit["auc_min"]),
               ("Silent defaults <= %s" % pct(crit["silent_defaults_max"]), silent / len(rows) <= crit["silent_defaults_max"])]
    out += ["## Frozen criteria", "", "| Criterion | Result |", "| --- | --- |"] + [f"| {n} | {'met' if ok else 'MISSED'} |" for n, ok in checks]
    text = "\n".join(out) + "\n"
    (HERE / "results" / ("summary_B.md" if COND == "B" else "summary.md")).write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()

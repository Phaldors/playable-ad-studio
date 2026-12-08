"""Import A/B results: ties the numbers from a network (impressions, game starts, CTA clicks, installs) to the axes of an A/B package.

CSV columns: id (the file id in the A/B package: control, cta, hook, ...), impressions, starts, clicks, installs (starts/clicks/installs optional).
Every arm is compared with the CONTROL (two-proportion z-test, two-sided) and p-values are Bonferroni-adjusted for the number of comparisons.
Honesty rules (in the code, not optional):
  * If an arm has fewer than MIN_N impressions, or fewer than MIN_SUCCESS successes or non-successes, NO VERDICT is given: "insufficient sample".
  * The outcome metric must be chosen beforehand (default: clicks/impressions). Changing it after seeing results inflates false positives; the report says so.
  * Significant is not the same as important: absolute and relative differences are shown separately. This is not proof of causation, only the comparison the single-axis rule gives."""
from __future__ import annotations

import csv
import math
from pathlib import Path

MIN_N = 1000
MIN_SUCCESS = 20
ALPHA = 0.05
METRICS = {"ctr": ("clicks", "impressions"), "start_rate": ("starts", "impressions"), "install_rate": ("installs", "impressions"), "cvr": ("installs", "clicks")}


def _phi_sf(z: float) -> float:
    return 0.5 * math.erfc(z / math.sqrt(2))


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n <= 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def two_prop_z(k1: int, n1: int, k2: int, n2: int) -> tuple[float, float]:
    """(z, two-way p). Pooled standard error; if the denominator is zero, (0, 1)."""
    p = (k1 + k2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    if se == 0:
        return 0.0, 1.0
    z = (k2 / n2 - k1 / n1) / se
    return z, min(1.0, 2 * _phi_sf(abs(z)))


def required_n_per_arm(base_rate: float, relative_lift: float, alpha: float = ALPHA, power: float = 0.8) -> int:
    """Approximate impressions per arm for a baseline of `base_rate` and a relative lift of `relative_lift` (e.g. 0.1 = 10%) (two-sided, normal approximation)."""
    from statistics import NormalDist
    p1, p2 = base_rate, base_rate * (1 + relative_lift)
    if not (0 < p1 < 1 and 0 < p2 < 1 and p2 != p1):
        raise ValueError(f"a {relative_lift:.0%} relative lift is not possible from a base rate of {base_rate:.2%} (the target rate must stay between 0 and 100%)")
    za, zb = NormalDist().inv_cdf(1 - alpha / 2), NormalDist().inv_cdf(power)
    pbar = (p1 + p2) / 2
    num = (za * math.sqrt(2 * pbar * (1 - pbar)) + zb * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2
    return math.ceil(num / (p2 - p1) ** 2)


def load_csv(path: str | Path) -> dict[str, dict[str, int]]:
    rows = {}
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            rid = (r.get("id") or "").strip()
            if not rid:
                continue
            rows[rid] = {k: int(float(r[k])) for k in ("impressions", "starts", "clicks", "installs") if r.get(k) not in (None, "")}
    return rows


def analyze(rows: dict[str, dict[str, int]], manifest: dict | None = None, metric: str = "ctr") -> dict:
    """{metric, arms:[...], notes:[...]}. `manifest` = manifest.json of the A/B package (to add axis and hypothesis)."""
    if metric not in METRICS:
        raise ValueError(f"bilinmeyen ölçüt {metric!r}; geçerli: {sorted(METRICS)}")
    num, den = METRICS[metric]
    if "control" not in rows:
        raise ValueError("sonuçlarda 'control' satırı yok")
    for k, r in rows.items():
        if num not in r or den not in r:
            raise ValueError(f"{k}: '{num}' ve '{den}' sütunları gerekli")
        if r[den] < 0 or r[num] < 0 or r[num] > r[den]:
            raise ValueError(f"{k}: geçersiz sayılar ({num}={r[num]}, {den}={r[den]})")
    if rows["control"][den] <= 0:
        raise ValueError(f"control: '{den}' must be > 0 (no baseline to compare with)")
    meta = {v["id"]: v for v in (manifest or {}).get("variants", [])}
    c = rows["control"]
    n_cmp = max(1, len(rows) - 1)
    arms = []
    for k, r in rows.items():
        lo, hi = wilson(r[num], r[den])
        arm = {"id": k, "axis": (meta.get(k) or {}).get("axis"), "hypothesis": (meta.get(k) or {}).get("hypothesis"), "n": r[den], "successes": r[num], "rate": r[num] / r[den] if r[den] else 0.0, "ci": (lo, hi)}
        if k != "control" and r[den] == 0:                           # no observation in this column (e.g., 0 clicks for cvr): not an error, no judgment
            arm.update({"abs_diff": 0.0, "rel_diff": None, "z": 0.0, "p": 1.0, "p_adj": 1.0, "verdict": "insufficient sample"})
        elif k != "control":
            z, p = two_prop_z(c[num], c[den], r[num], r[den])
            padj = min(1.0, p * n_cmp)
            enough = all(x[den] >= MIN_N and min(x[num], x[den] - x[num]) >= MIN_SUCCESS for x in (c, r))      # success AND failure count must be sufficient (normal approach)
            diff = arm["rate"] - c[num] / c[den]
            arm.update({"abs_diff": diff, "rel_diff": diff / (c[num] / c[den]) if c[num] else None, "z": z, "p": p, "p_adj": padj})
            if not enough:
                arm["verdict"] = "insufficient sample"
            elif padj < ALPHA:
                arm["verdict"] = "higher than control (significant)" if diff > 0 else "lower than control (significant)"
            else:
                arm["verdict"] = "no detectable difference"
        arms.append(arm)
    base = c[num] / c[den]
    notes = [f"Metric: {num}/{den}, chosen before looking at the data; changing it afterwards inflates false positives.",
             f"p-values are Bonferroni-adjusted for {n_cmp} comparison(s) against the control; alpha = {ALPHA}.",
             f"A verdict needs at least {MIN_N} {den} and at least {MIN_SUCCESS} {num} AND {MIN_SUCCESS} non-{num} in both arms; otherwise it says 'insufficient sample'.",
             "Single-axis files make a difference attributable to that axis, but significance is not importance: read the absolute and relative differences."]
    if 0 < base and base * 1.10 < 1:
        notes.append(f"For a 10% relative lift on the control's rate ({base:.2%}) you would need about {required_n_per_arm(base, 0.10):,} {den} per arm.")
    elif base > 0:
        notes.append(f"A 10% relative lift is not possible from the control's rate ({base:.2%}); sample-size advice is omitted.")
    return {"metric": metric, "arms": arms, "notes": notes}


def to_markdown(res: dict) -> str:
    L = [f"# A/B results ({res['metric']})", "", "| arm | axis | n | rate (95% CI) | abs. diff | rel. diff | p (adj.) | verdict |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for a in res["arms"]:
        ci = f"{a['rate']:.2%} ({a['ci'][0]:.2%}–{a['ci'][1]:.2%})"
        if a["id"] == "control":
            L.append(f"| control | – | {a['n']:,} | {ci} | – | – | – | reference |")
        else:
            rel = "–" if a["rel_diff"] is None else f"{a['rel_diff']:+.1%}"
            L.append(f"| {a['id']} | {a['axis'] or '?'} | {a['n']:,} | {ci} | {a['abs_diff']:+.2%} | {rel} | {a['p_adj']:.3f} | {a['verdict']} |")
    L += [""] + [f"- {n}" for n in res["notes"]]
    return "\n".join(L) + "\n"


def main():
    import argparse
    import json
    ap = argparse.ArgumentParser(description="Analyse an A/B result CSV (id, impressions, clicks, ...) against the control.")
    ap.add_argument("csv")
    ap.add_argument("--manifest", help="manifest.json of the A/B package (adds axis and hypothesis)")
    ap.add_argument("--metric", default="ctr", choices=sorted(METRICS))
    a = ap.parse_args()
    man = json.loads(Path(a.manifest).read_text()) if a.manifest else None
    print(to_markdown(analyze(load_csv(a.csv), man, a.metric)))


if __name__ == "__main__":
    main()

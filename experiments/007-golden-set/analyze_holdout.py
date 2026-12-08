"""Validation (g43-g60): frozen multi-frame judge without the extra sentence vs human hook_match; against PRE-WRITTEN criteria in FREEZE.json."""
import collections, json, math
from pathlib import Path
HERE = Path(__file__).parent; DATA = HERE / "data"; M = "qwen3-vl_32b-instruct"
MAP = {"yes": "evet", "partly": "kismen", "no": "hayir"}
H = {json.loads(l)["id"]: json.loads(l) for l in (HERE / "labels" / "hook_match.jsonl").read_text().splitlines() if l.strip()}
pub = {i["id"]: i for i in json.loads((DATA / "items_public.json").read_text())}
priv = {i["id"]: i for i in json.loads((DATA / "items_private.json").read_text())}
main = {json.loads(l)["id"]: json.loads(l) for l in (HERE / "labels" / "labels.jsonl").read_text().splitlines() if l.strip()}
J = {r["id"]: r["judge"]["hook_match"] for r in json.loads((DATA / f"judge_hookmulti_noclause_holdout__{M}.json").read_text())["rows"] if r["judge"]}
ids = sorted(i for i in J if i in H)


def wilson(k, n, z=1.96):
    if n == 0: return (0, 0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return max(0, c - h), min(1, c + h)


def kappa(a, b):
    n = len(a); cats = set(a) | set(b); po = sum(x == y for x, y in zip(a, b)) / n; pe = sum((a.count(c) / n) * (b.count(c) / n) for c in cats)
    return None if pe == 1 else (po - pe) / (1 - pe)


h = [H[i]["hook_match"] for i in ids]; j = [MAP[J[i]] for i in ids]
hb = [x != "evet" for x in h]; jb = [x != "evet" for x in j]
tp = sum(a and b for a, b in zip(hb, jb)); fn = sum(a and not b for a, b in zip(hb, jb)); fp = sum((not a) and b for a, b in zip(hb, jb)); tn = sum((not a) and (not b) for a, b in zip(hb, jb))
ag = sum(x == y for x, y in zip(h, j)); kb = kappa(hb, jb); k3 = kappa(h, j)
rl, rh = wilson(tp, tp + fn); fl, fh = wilson(fp, fp + tn)
print(f"n={len(ids)}; insan hook_match: {dict(collections.Counter(h))}; 'hep evet' tabanı %{100*h.count('evet')/len(h):.0f}")
print(f"3 sınıf uyum {ag}/{len(ids)} = %{100*ag/len(ids):.0f}, κ3={'tanımsız' if k3 is None else f'{k3:.2f}'}")
print(f"\nÖNCEDEN YAZILMIŞ ÖLÇÜTLER (dev g01-g42: yakalama 9/11, fazla işaret 3/31, ikili κ 0.70)")
rec = tp / (tp + fn) if tp + fn else None; ff = fp / (fp + tn) if fp + tn else None
print(f"  yakalama (≥ %70): {tp}/{tp + fn}" + (f" = %{100*rec:.0f} (GA %{100*rl:.0f}–%{100*rh:.0f}) → {'TUTTU' if rec >= .7 else 'TUTMADI'}" if rec is not None else " (sorunlu öğe yok: ölçülemez)"))
print(f"  fazla işaret (≤ %25): {fp}/{fp + tn}" + (f" = %{100*ff:.0f} (GA %{100*fl:.0f}–%{100*fh:.0f}) → {'TUTTU' if ff <= .25 else 'TUTMADI'}" if ff is not None else ""))
print(f"  ikili κ (≥ 0.40): {'tanımsız' if kb is None else f'{kb:.2f} → ' + ('TUTTU' if kb >= .4 else 'TUTMADI')}")
print("\nöğe öğe (insan | hakem):")
for i in ids:
    mark = "" if H[i]["hook_match"] == MAP[J[i]] else "  ← uyuşmuyor"
    print(f"  {i} {priv[i]['kind']:15s} {pub[i]['ad']['module']:9s} insan={H[i]['hook_match']:6s} hakem={MAP[J[i]]:6s} (ana hook_clear={main[i]['answers']['hook_clear']}, ms={H[i]['ms']//1000}s) | {pub[i]['ad']['hook'][:40]}{mark}")
print(f"\ninsan hook_match 4 sn altı: {sum(H[i]['ms'] < 4000 for i in ids)}/{len(ids)}")

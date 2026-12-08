"""Hook alignment: judge vs human. Usage: python analyze_hook.py [model]"""
import collections, json, math, sys
from pathlib import Path
HERE = Path(__file__).parent; DATA = HERE / "data"
MODEL = sys.argv[1] if len(sys.argv) > 1 else "qwen3-vl:32b-instruct"
J = {r["id"]: r["judge"] for r in json.loads((DATA / f"judge_hook__{MODEL.replace(':', '_')}.json").read_text())["rows"] if r["judge"]}
H = {}
for l in (HERE / "labels" / "hook_match.jsonl").read_text().splitlines():
    if l.strip():
        d = json.loads(l); H[d["id"]] = d
priv = {i["id"]: i for i in json.loads((DATA / "items_private.json").read_text())}
pub = {i["id"]: i for i in json.loads((DATA / "items_public.json").read_text())}
MAP = {"yes": "evet", "partly": "kismen", "no": "hayir"}
ids = sorted(i for i in H if i in J)


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0, c - h), min(1, c + h)


def kappa(a, b):
    n = len(a); cats = set(a) | set(b); po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(c) / n) * (b.count(c) / n) for c in cats); return None if pe == 1 else (po - pe) / (1 - pe)


h = [H[i]["hook_match"] for i in ids]; j = [MAP[J[i]["hook_match"]] for i in ids]
ag = sum(x == y for x, y in zip(h, j)); lo, hi = wilson(ag, len(ids)); maj = collections.Counter(h).most_common(1)[0]
print(f"örnek {len(ids)}\nuyum (3 sınıf): {ag}/{len(ids)} = %{100*ag/len(ids):.0f} (GA %{100*lo:.0f}–%{100*hi:.0f}) | çoğunluk tabanı %{100*maj[1]/len(ids):.0f} ('{maj[0]}') | kappa {kappa(h, j):.2f}")
print("karışıklık (insan→yargıç):", {f"{a}→{b}": n for (a, b), n in sorted(collections.Counter(zip(h, j)).items())})
hb = [x != "evet" for x in h]; jb = [x != "evet" for x in j]   # binary: is it "uyumsuz/belirsiz" (mismatched/unclear)
tp = sum(a and b for a, b in zip(hb, jb)); fp = sum((not a) and b for a, b in zip(hb, jb)); fn = sum(a and (not b) for a, b in zip(hb, jb)); tn = sum((not a) and (not b) for a, b in zip(hb, jb))
print(f"ikili (evet dışı = sorunlu): insanın sorunlu bulduğu {tp + fn} öğenin yargıç {tp}'ini yakaladı; yargıcın fazladan işaretlediği {fp}/{fp + tn}; kappa {kappa(hb, jb):.2f}")
print("\nkaynak türüne göre (insan | yargıç):")
for k in ["natural", "tone_swap", "palette_swap", "hook_mismatch", "brand_violation"]:
    s = [i for i in ids if priv[i]["kind"] == k]
    print(f"  {k:16s} n={len(s):2d} insan {dict(collections.Counter(H[i]['hook_match'] for i in s))} yargıç {dict(collections.Counter(MAP[J[i]['hook_match']] for i in s))}")
print("\nuyuşmayan öğeler:")
for i in ids:
    if H[i]["hook_match"] != MAP[J[i]["hook_match"]]:
        print(f"  {i} {priv[i]['kind']:15s} {pub[i]['ad']['module']:9s} insan={H[i]['hook_match']} yargıç={MAP[J[i]['hook_match']]} | hook: {pub[i]['ad']['hook']} | {J[i]['reason'][:110]}")

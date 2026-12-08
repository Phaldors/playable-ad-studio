"""Three runs side-by-side: single frame / multi-frame+sentence / multi-frame without sentence. Same 42 items, same human label (hook_match)."""
import collections, json, math
from pathlib import Path
HERE = Path(__file__).parent; DATA = HERE / "data"; M = "qwen3-vl_32b-instruct"
load = lambda f: {r["id"]: r["judge"]["hook_match"] for r in json.loads((DATA / f).read_text())["rows"] if r["judge"]}  # noqa: E731
R = {"tek kare": load(f"judge_hook__{M}.json"), "çok kare + cümle": load(f"judge_hookmulti__{M}.json"), "çok kare, cümlesiz": load(f"judge_hookmulti_noclause__{M}.json")}
H = {json.loads(l)["id"]: json.loads(l)["hook_match"] for l in (HERE / "labels" / "hook_match.jsonl").read_text().splitlines() if l.strip()}
priv = {i["id"]: i for i in json.loads((DATA / "items_private.json").read_text())}
pub = {i["id"]: i for i in json.loads((DATA / "items_public.json").read_text())}
MAP = {"yes": "evet", "partly": "kismen", "no": "hayir"}
ids = sorted(i for i in H if all(i in r for r in R.values()))


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return max(0, c - h), min(1, c + h)


def kappa(a, b):
    n = len(a); cats = set(a) | set(b); po = sum(x == y for x, y in zip(a, b)) / n; pe = sum((a.count(c) / n) * (b.count(c) / n) for c in cats)
    return None if pe == 1 else (po - pe) / (1 - pe)


print(f"n={len(ids)}; 'hep evet' tabanı %{100*sum(H[i]=='evet' for i in ids)/len(ids):.0f}; insanın sorunlu bulduğu {sum(H[i]!='evet' for i in ids)}\n")
print(f"{'koşu':20s} {'3 sınıf uyum (GA)':26s} {'κ3':>5s} {'yakalama':>9s} {'fazla işaret':>13s} {'ikili κ':>8s}")
for name, J in R.items():
    h = [H[i] for i in ids]; j = [MAP[J[i]] for i in ids]; ag = sum(x == y for x, y in zip(h, j)); lo, hi = wilson(ag, len(ids))
    hb = [x != "evet" for x in h]; jb = [x != "evet" for x in j]
    tp = sum(a and b for a, b in zip(hb, jb)); fp = sum((not a) and b for a, b in zip(hb, jb)); fn = sum(a and (not b) for a, b in zip(hb, jb)); tn = sum((not a) and (not b) for a, b in zip(hb, jb))
    print(f"{name:20s} {ag}/{len(ids)} = %{100*ag/len(ids):.0f} (%{100*lo:.0f}–%{100*hi:.0f})".ljust(48) + f" {kappa(h, j):5.2f} {tp:>4d}/{tp+fn:<4d} {fp:>6d}/{fp+tn:<6d} {kappa(hb, jb):8.2f}")
print("\nöğe öğe (insan | tek → çok+cümle → çok cümlesiz); yalnız en az bir koşunun farklı olduğu öğeler:")
for i in ids:
    v = [MAP[R[n][i]] for n in R]
    if len(set(v)) > 1:
        print(f"  {i} {priv[i]['kind']:15s} {pub[i]['ad']['module']:9s} insan={H[i]:6s} {v[0]:6s}→{v[1]:6s}→{v[2]:6s} | {pub[i]['ad']['hook'][:38]}")
print("\nmodüle göre fazla işaret (insan 'evet' iken): tek → çok+cümle → çok cümlesiz")
for m in sorted({pub[i]['ad']['module'] for i in ids}):
    s = [i for i in ids if pub[i]['ad']['module'] == m and H[i] == 'evet']
    if s: print(f"  {m:10s} n={len(s):2d}  " + " → ".join(str(sum(MAP[R[n][i]] != 'evet' for i in s)) for n in R))

"""Single frame vs multi-frame, same 42 items, same human label (hook_match). Usage: python analyze_hookmulti.py"""
import collections, json, math
from pathlib import Path
HERE = Path(__file__).parent; DATA = HERE / "data"; M = "qwen3-vl_32b-instruct"
load = lambda f: {r["id"]: r["judge"]["hook_match"] for r in json.loads((DATA / f).read_text())["rows"] if r["judge"]}  # noqa: E731
S, C = load(f"judge_hook__{M}.json"), load(f"judge_hookmulti__{M}.json")
H = {json.loads(l)["id"]: json.loads(l)["hook_match"] for l in (HERE / "labels" / "hook_match.jsonl").read_text().splitlines() if l.strip()}
priv = {i["id"]: i for i in json.loads((DATA / "items_private.json").read_text())}
pub = {i["id"]: i for i in json.loads((DATA / "items_public.json").read_text())}
MAP = {"yes": "evet", "partly": "kismen", "no": "hayir"}
ids = sorted(i for i in H if i in S and i in C)


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return max(0, c - h), min(1, c + h)


def kappa(a, b):
    n = len(a); cats = set(a) | set(b); po = sum(x == y for x, y in zip(a, b)) / n; pe = sum((a.count(c) / n) * (b.count(c) / n) for c in cats)
    return None if pe == 1 else (po - pe) / (1 - pe)


def report(name, J):
    h = [H[i] for i in ids]; j = [MAP[J[i]] for i in ids]; ag = sum(x == y for x, y in zip(h, j)); lo, hi = wilson(ag, len(ids))
    hb = [x != "evet" for x in h]; jb = [x != "evet" for x in j]
    tp = sum(a and b for a, b in zip(hb, jb)); fp = sum((not a) and b for a, b in zip(hb, jb)); fn = sum(a and (not b) for a, b in zip(hb, jb)); tn = sum((not a) and (not b) for a, b in zip(hb, jb))
    print(f"{name:10s} 3 sınıf uyum {ag}/{len(ids)} = %{100*ag/len(ids):.0f} (GA %{100*lo:.0f}–%{100*hi:.0f}) κ={kappa(h, j):.2f} | ikili: yakalama {tp}/{tp+fn}, fazla işaret {fp}/{fp+tn}, κ={kappa(hb, jb):.2f}")
    return hb, jb


print(f"n={len(ids)}; çoğunluk tabanı %{100*max(collections.Counter(H[i] for i in ids).values())/len(ids):.0f}")
report("tek kare", S); report("çok kare", C)
print("\nÖğe öğe değişenler (insan | tek kare → çok kare):")
better = worse = 0
for i in ids:
    s, c = MAP[S[i]], MAP[C[i]]
    if s != c:
        hs, hc = (s == H[i]), (c == H[i]); better += (not hs) and hc; worse += hs and (not hc)
        print(f"  {i} {priv[i]['kind']:15s} {pub[i]['ad']['module']:9s} insan={H[i]:6s} {s}→{c} {'✔ düzeldi' if (not hs) and hc else ('✘ bozuldu' if hs and (not hc) else '·')} | {pub[i]['ad']['hook'][:40]}")
print(f"düzelen {better}, bozulan {worse} (eşleşmiş işaret testi; küçük n)")
print("\nmodüle göre fazla işaret (insan temiz 'evet' iken): tek → çok")
for m in sorted({pub[i]['ad']['module'] for i in ids}):
    s = [i for i in ids if pub[i]['ad']['module'] == m and H[i] == 'evet']
    if s: print(f"  {m:10s} n={len(s):2d}  {sum(MAP[S[i]]!='evet' for i in s)} → {sum(MAP[C[i]]!='evet' for i in s)}")

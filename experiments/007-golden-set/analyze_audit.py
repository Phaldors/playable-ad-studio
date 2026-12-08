"""Label audit run: noise measurement (checks), corrections in marked pairs, labels_audited production (two versions), recalculation of results across three versions."""
import collections, json, math
from pathlib import Path
HERE = Path(__file__).parent; D = HERE / "data"; LB = HERE / "labels"
Q = ["hook_clear", "tone_fit", "brand_ok", "mechanic_fit", "verdict"]
aset = json.loads((LB / "audit_set.json").read_text())
orig, hm0, aud = {}, {}, {}
for l in (LB / "labels.jsonl").read_text().splitlines():
    if l.strip(): d = json.loads(l); orig[d["id"]] = d["answers"]
for l in (LB / "hook_match.jsonl").read_text().splitlines():
    if l.strip(): d = json.loads(l); hm0[d["id"]] = d["hook_match"]
for l in (LB / "audit_round.jsonl").read_text().splitlines():
    if l.strip(): d = json.loads(l); aud[d["id"]] = d
old = lambda i, q: hm0[i] if q == "hook_match" else orig[i][q]  # noqa: E731
new = lambda i, q: aud[i]["answers"][q]  # noqa: E731
ALLQ = Q + ["hook_match"]
print(f"denetim turu: {len(aud)}/{len(aset['order'])} öğe etiketlendi; eksik: {sorted(set(aset['order']) - set(aud))}; 'emin değilim': {[i for i in aud if aud[i]['unsure']]}")
print(f"süre medyanı: {sorted(round(aud[i]['ms']/1000) for i in aud)[len(aud)//2]} sn\n")

ctr = [i for i, v in aset["items"].items() if v["source"] == "control" and i in aud]
print(f"== 1) GÜRÜLTÜ ÖLÇÜMÜ (kontrol {len(ctr)} öğe, sorunsuz: orijinal vs yeniden etiket)")
tot = ch = 0
for q in ALLQ:
    c = [i for i in ctr if old(i, q) != new(i, q)]; tot += len(ctr); ch += len(c)
    print(f"  {q:13s} değişen {len(c)}/{len(ctr)}" + (" " + str([(i, old(i, q), new(i, q)) for i in c]) if c else ""))
print(f"  TOPLAM değişim: {ch}/{tot} = %{100*ch/max(tot,1):.0f}  (bu, aynı kişinin ~aynı gün tekrar etiketleme tutarsızlığıdır)")
ag = {q: sum(old(i, q) == new(i, q) for i in ctr) / len(ctr) for q in ALLQ}

print("\n== 2) İŞARETLİ ÇİFTLER (öğe, soru): eski → yeni")
pairs = []   # (id, q, src)
for i, v in aset["items"].items():
    if i not in aud: continue
    for p in v["pairs"]:
        post = "post_judge" in p or v["source"] == "post_judge"
        q = p.split("(")[0]
        pairs.append((i, q, "post_judge" if post else "rule"))
for i, q, src in sorted(pairs):
    flag = "DEĞİŞTİ" if old(i, q) != new(i, q) else "aynı"
    print(f"  {i} {q:11s} [{src:10s}] {old(i, q):7s} → {new(i, q):7s} {flag}")
rule_changed = sum(1 for i, q, s in pairs if s == "rule" and old(i, q) != new(i, q)); rule_n = sum(1 for _, _, s in pairs if s == "rule")
pj_changed = sum(1 for i, q, s in pairs if s == "post_judge" and old(i, q) != new(i, q)); pj_n = sum(1 for _, _, s in pairs if s == "post_judge")
print(f"  kural tabanlı çiftlerde değişen: {rule_changed}/{rule_n}; post_judge çiftlerde değişen: {pj_changed}/{pj_n}")

print("\n== 3) İşaretli öğelerde DİĞER sorular (gürültü benzeri; kabul EDİLMEZ)")
for i, v in aset["items"].items():
    if v["source"] != "control" and i in aud:
        fl = {p.split('(')[0] for p in v["pairs"]}
        o = [(q, old(i, q), new(i, q)) for q in ALLQ if q not in fl and old(i, q) != new(i, q)]
        if o: print(f"  {i}: {o}")

# ---- labels_audited (two versions): only marked pairs change
def make(include_post):
    A = {i: dict(orig[i]) for i in orig}; H = dict(hm0)
    for i, q, src in pairs:
        if src == "post_judge" and not include_post: continue
        (H if q == "hook_match" else A[i]).__setitem__(*((i, new(i, q)) if q == "hook_match" else (q, new(i, q))))
    return A, H
for name, inc in [("audited_rule", False), ("audited_rule_postjudge", True)]:
    A, H = make(inc)
    (LB / f"{name}.json").write_text(json.dumps({"labels": A, "hook_match": H, "kural": "yalnız işaretli çiftler yeni cevapla değişti; orijinal dosyalara dokunulmadı"}, ensure_ascii=False, indent=1))
VERS = {"orijinal": (orig, hm0), "denetlenmiş (kural)": make(False), "denetlenmiş (kural+post_judge)": make(True)}

MAP = {"yes": "evet", "partly": "kismen", "no": "hayir", "none": "yok", "violation": "var", "unsure": "emin_degil", "accept": "kabul", "revise": "revize", "reject": "ret"}
def wilson(k, n, z=1.96):
    if n == 0: return 0, 0
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return max(0, c - h), min(1, c + h)
def kappa(a, b):
    n = len(a); cats = set(a) | set(b); po = sum(x == y for x, y in zip(a, b)) / n; pe = sum((a.count(c) / n) * (b.count(c) / n) for c in cats)
    return None if pe == 1 else (po - pe) / (1 - pe)

print("\n== 4) HOOK HAKEMİ (çok kare, cümlesiz; dev g01–g42 + doğrulama g43–g60) — üç etiket sürümünde")
dev = {r["id"]: MAP[r["judge"]["hook_match"]] for r in json.loads((D / "judge_hookmulti_noclause__qwen3-vl_32b-instruct.json").read_text())["rows"] if r["judge"]}
hold = {r["id"]: MAP[r["judge"]["hook_match"]] for r in json.loads((D / "judge_hookmulti_noclause_holdout__qwen3-vl_32b-instruct.json").read_text())["rows"] if r["judge"]}
for label, J in [("dev (42)", dev), ("doğrulama (18)", hold)]:
    for vn, (A, H) in VERS.items():
        ids = sorted(J); h = [H[i] for i in ids]; j = [J[i] for i in ids]
        ag3 = sum(x == y for x, y in zip(h, j)); hb = [x != "evet" for x in h]; jb = [x != "evet" for x in j]
        tp = sum(a and b for a, b in zip(hb, jb)); fn = sum(a and not b for a, b in zip(hb, jb)); fp = sum((not a) and b for a, b in zip(hb, jb)); tn = sum((not a) and (not b) for a, b in zip(hb, jb))
        kb = kappa(hb, jb)
        print(f"  {label:15s} {vn:32s} 3sınıf {ag3}/{len(ids)}=%{100*ag3/len(ids):.0f} | yakalama {tp}/{tp+fn} | fazla işaret {fp}/{fp+tn} | ikili κ {'—' if kb is None else f'{kb:.2f}'}")

print("\n== 5) ANA HAKEM (5 soru, tek kare; dev 42 öğe) — soru başına uyum üç sürümde")
J5 = {r["id"]: {q: MAP[r["judge"][q]] for q in Q} for r in json.loads((D / "judge__qwen3-vl_32b-instruct.json").read_text())["rows"] if r["judge"]}
for q in Q:
    row = f"  {q:13s}"
    for vn, (A, H) in VERS.items():
        ids = sorted(J5); h = [A[i][q] for i in ids]; j = [J5[i][q] for i in ids]
        k = kappa(h, j); row += f" | {vn.split(' (')[0][:10]:10s} %{100*sum(x==y for x,y in zip(h,j))/len(ids):.0f} κ={'—' if k is None else f'{k:.2f}'}"
    print(row)
print(f"\n  'hep çoğunluk' tabanı (verdict, orijinal): %{100*max(collections.Counter(orig[i]['verdict'] for i in J5).values())/len(J5):.0f}; denetlenmiş: %{100*max(collections.Counter(VERS['denetlenmiş (kural)'][0][i]['verdict'] for i in J5).values())/len(J5):.0f}")

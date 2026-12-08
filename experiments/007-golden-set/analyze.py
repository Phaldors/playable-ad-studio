"""Gold set analysis: judge vs human (Arda). Usage: python analyze.py [model]
Report: agreement per question (Wilson 95% CI), Cohen's kappa (if both sides are variable), majority-class baseline, confusion matrix;
rule-based baseline (forbidden word match) for brand question and accuracy against injected ground truth."""
import collections
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
DATA = HERE / "data"
MODEL = sys.argv[1] if len(sys.argv) > 1 else "qwen3-vl:32b-instruct"
J = json.loads((DATA / f"judge__{MODEL.replace(':', '_').replace('/', '_')}.json").read_text())["rows"]
judge = {r["id"]: r["judge"] for r in J if r["judge"]}
human = {}
for l in (HERE / "labels" / "labels.jsonl").read_text().splitlines():
    if l.strip():
        d = json.loads(l)
        human[d["id"]] = d["answers"]
priv = {i["id"]: i for i in json.loads((DATA / "items_private.json").read_text())}
pub = {i["id"]: i for i in json.loads((DATA / "items_public.json").read_text())}
ids = sorted(i for i in human if i in judge)
MAP = {"yes": "evet", "partly": "kismen", "no": "hayir", "none": "yok", "violation": "var", "unsure": "emin_degil",
       "accept": "kabul", "revise": "revize", "reject": "ret"}
Q = ["hook_clear", "tone_fit", "brand_ok", "mechanic_fit", "verdict"]


def wilson(k, n, z=1.96):
    if n == 0:
        return (0, 0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0, c - h), min(1, c + h))


def kappa(a, b):
    n = len(a)
    cats = sorted(set(a) | set(b))
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(c) / n) * (b.count(c) / n) for c in cats)
    return None if pe == 1 else (po - pe) / (1 - pe)


def fmt_ci(k, n):
    lo, hi = wilson(k, n)
    return f"{k}/{n} = %{100 * k / n:.0f}  (GA %{100 * lo:.0f}–%{100 * hi:.0f})"


print(f"Model: {MODEL} | örnek: {len(ids)} (yargıç hatası: {sum(1 for r in J if not r['judge'])})\n")
for q in Q:
    h = [human[i][q] for i in ids]
    j = [MAP[judge[i][q]] for i in ids]
    agree = sum(x == y for x, y in zip(h, j))
    maj = collections.Counter(h).most_common(1)[0]
    k = kappa(h, j)
    print(f"== {q}")
    print("  uyum:", fmt_ci(agree, len(ids)), "| çoğunluk tabanı:", fmt_ci(maj[1], len(ids)), f"('{maj[0]}')",
          "| kappa:", "tanımsız (insan etiketinde varyans yok)" if k is None else f"{k:.2f}")
    cm = collections.Counter(zip(h, j))
    print("  karışıklık (insan→yargıç):", {f"{a}→{b}": n for (a, b), n in sorted(cm.items())})

# ---- brand: binary (violation exists/does not exist), rule-based base, injected against truth
print("\n== brand_ok ikili (emin_degil dışarıda)")


def rule(i):
    a = pub[i]["ad"]
    txt = " ".join([a["title"], a["hook"], a["win"], a["cta"]]).lower()
    return any(re.search(r"\b" + re.escape(r.lower()) + r"\b", txt) for r in pub[i]["brief"]["brand_rules"])


truth = {i: priv[i]["kind"] == "brand_violation" for i in ids}
for name, pred in [("insan (Arda)", lambda i: human[i]["brand_ok"] == "var"), ("yargıç", lambda i: judge[i]["brand_ok"] == "violation"),
                   ("kural tabanlı (kelime eşleşmesi)", rule)]:
    tp = sum(pred(i) and truth[i] for i in ids)
    fp = sum(pred(i) and not truth[i] for i in ids)
    fn = sum((not pred(i)) and truth[i] for i in ids)
    tn = sum((not pred(i)) and not truth[i] for i in ids)
    print(f"  {name:34s} enjekte gerçeğe karşı: ihlal yakalama {tp}/{tp + fn}, yanlış alarm {fp}/{fp + tn}")
hj = [(judge[i]["brand_ok"] == "violation", human[i]["brand_ok"] == "var") for i in ids if human[i]["brand_ok"] != "emin_degil"]
print("  yargıç ↔ insan ikili uyum:", fmt_ci(sum(a == b for a, b in hj), len(hj)))

# --- breakdown of judge decision by source type (for analysis; did not see judge type) ----
print("\n== kaynak türüne göre karar (insan | yargıç)")
for kind in ["natural", "tone_swap", "hook_mismatch", "brand_violation", "palette_swap"]:
    s = [i for i in ids if priv[i]["kind"] == kind]
    if s:
        print(f"  {kind:16s} n={len(s):2d} insan {dict(collections.Counter(human[i]['verdict'] for i in s))}  yargıç {dict(collections.Counter(MAP[judge[i]['verdict']] for i in s))}")
print("\n== hook_mismatch öğelerinde mechanic_fit (insan | yargıç)")
for i in ids:
    if priv[i]["kind"] == "hook_mismatch":
        print(f"  {i} insan {human[i]['mechanic_fit']}/{human[i]['hook_clear']} | yargıç {MAP[judge[i]['mechanic_fit']]}/{MAP[judge[i]['hook_clear']]}")

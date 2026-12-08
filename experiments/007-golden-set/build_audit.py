"""Label audit round set: rule-based contradictions + judge-flagged candidates + random checks -> labels/audit_set.json (private; the UI only gets shuffled order).
Rule-based (WITHOUT LOOKING at judge output): brand violation exists but decision is accepted; hook_clear=yes but hook_match=no; decision is reject but four features are best.
Judge-flagged (after judge output is seen): hook_match items that differ from humans in all 3 conditions; these are marked as `post_judge`.
Checks: seeded random 9 items from the remainder (label noise measurement)."""
import json, random
from pathlib import Path
HERE = Path(__file__).parent; D = HERE / "data"
L, H = {}, {}
for l in (HERE / "labels/labels.jsonl").read_text().splitlines():
    if l.strip(): d = json.loads(l); L[d["id"]] = d["answers"]
for l in (HERE / "labels/hook_match.jsonl").read_text().splitlines():
    if l.strip(): d = json.loads(l); H[d["id"]] = d["hook_match"]
items = {}


def add(i, source, pair):
    e = items.setdefault(i, {"source": source, "pairs": []})
    e["pairs"].append(pair)
    if source == "rule":
        e["source"] = "rule"


for i, a in L.items():
    if a["brand_ok"] == "var" and a["verdict"] == "kabul": add(i, "rule", "verdict")
    if a["hook_clear"] == "evet" and H.get(i) == "hayir": add(i, "rule", "hook_clear")
    if a["verdict"] == "ret" and (a["hook_clear"], a["tone_fit"], a["brand_ok"], a["mechanic_fit"]) == ("evet", "evet", "yok", "evet"): add(i, "rule", "verdict")
MAP = {"yes": "evet", "partly": "kismen", "no": "hayir"}
runs = []
for f in ["judge_hook__qwen3-vl_32b-instruct.json", "judge_hookmulti__qwen3-vl_32b-instruct.json", "judge_hookmulti_noclause__qwen3-vl_32b-instruct.json"]:
    runs.append({r["id"]: MAP[r["judge"]["hook_match"]] for r in json.loads((D / f).read_text())["rows"] if r["judge"]})
for i in H:
    rs = [r[i] for r in runs if i in r]
    if len(rs) == 3 and all(x != H[i] for x in rs) and i not in items:
        add(i, "post_judge", "hook_match")
    elif len(rs) == 3 and all(x != H[i] for x in rs):
        items[i]["pairs"].append("hook_match(post_judge)")
flagged = sorted(items)
rest = sorted(set(L) - set(flagged))
controls = random.Random(5).sample(rest, 9)
for c in controls: items[c] = {"source": "control", "pairs": []}
order = sorted(items); random.Random(11).shuffle(order)
out = {"order": order, "items": items, "pre_registered_rule": "Yalnız işaretli (öğe, soru) çiftlerinde yeni cevap labels_audited'a geçer; diğer cevaplar yalnız gürültü ölçümü içindir. post_judge çiftleri ayrıca işaretlenir."}
(HERE / "labels/audit_set.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
print(len(order), "öğe:", {s: sum(1 for v in items.values() if v["source"] == s) for s in ("rule", "post_judge", "control")})
print("işaretli:", {i: items[i]["pairs"] for i in flagged})

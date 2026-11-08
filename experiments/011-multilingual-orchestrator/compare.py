"""Model karşılaştırması (yalnız İngilizce): out/results.json (gemma4:26b), results_<model>.json -> compare.md. Her model YALNIZ ortak brief altkümesinde de karşılaştırılır."""
import json
import math
from pathlib import Path

HERE = Path(__file__).parent
FILES = {"gemma4:26b": "results.json", "qwen3:30b-a3b": "results_qwen3_30b-a3b.json", "gpt-oss:20b (3000-token cap, production)": "results_gpt-oss_20b.json", "gpt-oss:20b (12000-token cap)": "results_gpt-oss_20b_12000tok.json"}


def wilson(k, n, z=1.96):
    if n == 0:
        return (0, 0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0, c - h), min(1, c + h))


def pct(k, n):
    lo, hi = wilson(k, n)
    return f"{k}/{n} ({100 * lo:.0f}–{100 * hi:.0f}%)" if n else "–"


R = {m: {v["id"]: v for v in json.loads((HERE / "out" / f).read_text()).values() if v["lang"] == "en"} for m, f in FILES.items() if (HERE / "out" / f).exists()}
common = sorted(set.intersection(*[set(r) for r in R.values()]))
L = ["# Model comparison, English briefs (experiment 011)", "",
     "95% Wilson intervals in brackets. One run per brief and model, same production code path and prompts, schema-constrained output, `think` disabled where accepted.", "",
     f"Briefs run by every model: {len(common)} ({', '.join(common)}). Models were run on different numbers of briefs (a reasoning model was too slow for all 20), so the table is shown twice.", ""]


def table(ids, title):
    out = [f"## {title}", "", "| model | n | valid first try | valid ≤ 2 repairs | mean attempts | s / brief (median) | module = gold |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for m, r in R.items():
        rows = [r[i] for i in ids if i in r]
        n = len(rows)
        ok = [x for x in rows if x["status"] == "ok"]
        ft = sum(1 for x in rows if x.get("first_try"))
        att = sum(x.get("attempts", 0) for x in rows) / max(1, n)
        secs = sorted(x["sec"] for x in rows)
        med = secs[len(secs) // 2] if secs else 0
        mg = sum(1 for x in ok if x["module"] == x["gold"] or x["module"] in x["alt"])
        out.append(f"| {m} | {n} | {pct(ft, n)} | {pct(len(ok), n)} | {att:.2f} | {med:.0f} | {pct(mg, len(ok))} |")
    return out + [""]


L += table(common, f"Same {len(common)} briefs for every model")
for m, r in R.items():
    if len(r) > len(common):
        L += table(sorted(r), f"All briefs run, per model (n differs)") if m == list(R)[0] else []
        break
fails = {}
for m, r in R.items():
    for x in r.values():
        for e in x.get("errors", [])[:1]:
            k = (e[0] if e else "")[:70]
            fails.setdefault(m, {}).setdefault(k, 0)
            fails[m][k] += 1
L += ["## Most common first rejections per model", ""]
for m, d in fails.items():
    L.append(f"- **{m}**: " + "; ".join(f"{v}× `{k}`" for k, v in sorted(d.items(), key=lambda x: -x[1])[:3]))
(HERE / "compare.md").write_text("\n".join(L) + "\n")
print("\n".join(L))

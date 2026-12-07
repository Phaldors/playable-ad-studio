"""python experiments/013-art-critic/run.py MODEL [MODEL ...]  ->  results.json (every answer) and a summary per model."""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from studio import artcritic  # noqa: E402

cases = json.loads((HERE / "cases.json").read_text())
out_path = HERE / "results.json"
results = json.loads(out_path.read_text()) if out_path.exists() else {}
for model in sys.argv[1:]:
    rows = []
    t0 = time.time()
    for c in cases:
        v = artcritic.judge(model, (HERE / c["image"]).read_bytes(), c["requirement"])
        rows.append({**c, **v})
    good = [r for r in rows if r["label"]]
    summary = {"n": len(rows), "sec_per_case": round((time.time() - t0) / len(rows), 1), "unreadable": sum(r["ok"] is None for r in rows),
               "good_accepted": f"{sum(r['ok'] is True for r in good)}/{len(good)}"}
    for kind in ("defect", "swapped"):
        bad = [r for r in rows if r["kind"] == kind]
        summary[f"{kind}_caught"] = f"{sum(r['ok'] is False for r in bad)}/{len(bad)}"
    results[model] = {"summary": summary, "rows": rows}
    out_path.write_text(json.dumps(results, indent=1))
    print(model, summary, flush=True)

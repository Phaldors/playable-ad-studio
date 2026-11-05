"""Spike 003: model x brief -> playable üret -> G1-G14 kapıları.

Kullanım: python run_spike.py <model> [brief_sayısı=10] [seed=1]
Çıktı: out/<model>/<brief_id>.html ve out/<model>/results.json (üretim süresi, token hızı, kapı sonuçları).
"""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

import gates
from gen import generate

HERE = Path(__file__).parent
MODEL = sys.argv[1]
N = int(sys.argv[2]) if len(sys.argv) > 2 else 10
SEED = int(sys.argv[3]) if len(sys.argv) > 3 else 1
CAP = int(sys.argv[4]) if len(sys.argv) > 4 else 9000  # üretim token sınırı; varsayılan = eski koşularla aynı
SDK = len(sys.argv) > 5 and sys.argv[5] == "sdk"  # sabit MRAID/CTA bloğu (sdk.py) enjekte edilir
briefs = json.loads((HERE / "briefs.json").read_text())[:N]

out_dir = HERE / "out" / (MODEL.replace(":", "_").replace("/", "_") + ("" if CAP == 9000 else f"_cap{CAP}") + ("_sdk" if SDK else ""))
out_dir.mkdir(parents=True, exist_ok=True)
results = []

with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    for b in briefs:
        print(f"[{MODEL}] {b['id']} üretiliyor...", flush=True)
        try:
            g = generate(MODEL, b, seed=SEED, num_predict=CAP, sdk=SDK)
        except Exception as e:  # noqa: BLE001
            print("  üretim hatası:", repr(e)[:150], flush=True)
            results.append({"brief": b["id"], "error": repr(e)[:200]})
            continue
        row = {"brief": b["id"], **{k: v for k, v in g.items() if k != "html"}, "has_html": bool(g["html"])}
        if g["html"]:
            path = out_dir / f"{b['id']}.html"
            path.write_text(g["html"])
            c = gates.check_file(browser, path)
            row.update(all_pass=c["all_pass"], all_pass_strict=c["all_pass_strict"], gates=c["flat"], details=c["details"])
            bad = [k for k, v in c["flat"].items() if not v]
            print(f"  {g['sec']} sn, {g['tokens']} token ({g['tok_per_sec']} tok/s), geçmeyen kapı: {bad or 'yok'}", flush=True)
        else:
            row["all_pass"] = False
            print(f"  HTML çıkarılamadı ({g['sec']} sn, kesildi={g['truncated']})", flush=True)
        results.append(row)
        (out_dir / "results.json").write_text(json.dumps(results, indent=1, ensure_ascii=False))
    browser.close()

ok = sum(1 for r in results if r.get("all_pass"))
print(f"\n{MODEL}: tüm kapıları geçen {ok}/{len(results)}")

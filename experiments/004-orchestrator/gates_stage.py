"""Renders the last configs that passed validation and runs the full gate suite (G1-G17) on them. Run it while the LLM is not running.
Usage: python gates_stage.py <model_folder_name>"""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from studio.checks import check_playable  # noqa: E402
from studio.config import validate_config  # noqa: E402
from studio.render import render_html  # noqa: E402

HERE = Path(__file__).parent
d = HERE / "out" / sys.argv[1]
briefs = {b["id"]: b for b in json.loads((HERE / "briefs.json").read_text())}
rows = json.loads((d / "results.json").read_text())
res = []
with sync_playwright() as p:
    br = p.chromium.launch(channel="chrome", headless=True)
    for r in rows:
        if not r.get("cfg"):
            continue
        cfg, err = validate_config({**r["cfg"], "seed": 1}, briefs[r["id"]]["brand_rules"])
        f = d / f"{r['id']}.html"
        f.write_text(render_html(cfg))
        c = check_playable(br, f, cfg.module, briefs[r["id"]]["brand_rules"])
        res.append({"id": r["id"], "module": cfg.module, "ok": c["ok"], "failed": c["failed"]})
        print(r["id"], "OK" if c["ok"] else c["failed"], flush=True)
    br.close()
(d / "gates.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
print(sys.argv[1], f"kapılardan geçen {sum(x['ok'] for x in res)}/{len(res)} (geçerli config'li)")

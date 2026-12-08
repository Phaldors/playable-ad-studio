"""Multilingual orchestrator experiment: 20 briefs x lang. Usage: python run.py [model] [lang ...]   (restartable)
Default: gemma4:26b, 4 langs -> out/results.json. Other model: out/results_<model>.json (e.g. python run.py gpt-oss:20b en --n=10)."""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from studio.brief import Brief  # noqa: E402
from studio.llm import OllamaLLM  # noqa: E402
from studio.orchestrator import run as orchestrate  # noqa: E402
from studio.variants import I18N  # noqa: E402

HERE = Path(__file__).parent
OUT = HERE / "out"
MODEL = sys.argv[1] if len(sys.argv) > 1 else "gemma4:26b"
args = [a for a in sys.argv[2:] if not a.startswith("--n=")]
LANGS = args or ["en", "tr", "es", "de"]
N = next((int(a[4:]) for a in sys.argv[2:] if a.startswith("--n=")), None)     # only the first N briefs (for slow models)
briefs = json.loads((ROOT / "experiments/004-orchestrator/briefs.json").read_text())[:N]
import os  # noqa: E402
TAG = os.environ.get("STUDIO_DRAFT_TOKENS")        # run with increased token limit: separate result file
res_p = OUT / ("results.json" if MODEL == "gemma4:26b" and not TAG else f"results_{MODEL.replace(':', '_').replace('/', '_')}{'_' + TAG + 'tok' if TAG else ''}.json")
OUT.mkdir(exist_ok=True)
results = json.loads(res_p.read_text()) if res_p.exists() else {}
llm = OllamaLLM(MODEL)
ok_checker = lambda path, module, brand: {"ok": True, "failed": []}   # noqa: E731  (gates are language independent; LLM is measured here)

for lang in LANGS:
    for b in briefs:
        key = f"{b['id']}:{lang}"
        if key in results:
            continue
        brief = Brief.from_experiment(b)
        data = brief.model_dump()
        data["language"] = lang
        if lang != "en":
            data["cta_text"] = I18N[lang]["cta"][0]
        brief = Brief.model_validate(data)
        t0 = time.time()
        try:
            man = orchestrate(brief, llm, OUT / "runs" / MODEL.replace(":", "_"), checker=ok_checker, check_variants=False, model_name=MODEL, log=lambda *a: None)
            att = man.get("attempts", [])
            cfg = man.get("config") or {}
            results[key] = {"id": b["id"], "lang": lang, "gold": b["gold"], "alt": b.get("alt", []), "status": man["status"], "module": man.get("module"),
                            "attempts": len(att), "first_try": bool(att and att[0]["ok"]), "sec": round(time.time() - t0, 1),
                            "hook": (cfg.get("texts") or {}).get("hook"), "win": (cfg.get("texts") or {}).get("win"), "font": cfg.get("font"),
                            "errors": [a["errors"][:2] for a in att if not a["ok"]]}
        except Exception as e:  # noqa: BLE001
            results[key] = {"id": b["id"], "lang": lang, "gold": b["gold"], "alt": b.get("alt", []), "status": "crash", "error": repr(e)[:200], "sec": round(time.time() - t0, 1)}
        res_p.write_text(json.dumps(results, ensure_ascii=False, indent=1))
        print(key, results[key]["status"], results[key].get("attempts"), results[key]["sec"], flush=True)

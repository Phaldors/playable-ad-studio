"""Çok dilli orkestratör deneyi: 20 brief x 4 dil. Kullanım: python run.py   (yeniden başlatılabilir; out/results.json)."""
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
LANGS = ["en", "tr", "es", "de"]
briefs = json.loads((ROOT / "experiments/004-orchestrator/briefs.json").read_text())
res_p = OUT / "results.json"
OUT.mkdir(exist_ok=True)
results = json.loads(res_p.read_text()) if res_p.exists() else {}
llm = OllamaLLM("gemma4:26b")
ok_checker = lambda path, module, brand: {"ok": True, "failed": []}   # noqa: E731  (kapılar dilden bağımsız; burada ölçülen LLM)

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
            man = orchestrate(brief, llm, OUT / "runs", checker=ok_checker, check_variants=False, model_name="gemma4:26b", log=lambda *a: None)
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

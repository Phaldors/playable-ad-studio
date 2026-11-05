"""Spike 005: kontrast aracının onarım başarısına etkisi (eşleştirilmiş tasarım).

Her brief için tek ilk taslak (spike 004 brief'leri, modül = altın etiket). Taslak geçersizse iki koşula dallanır:
  A: onarım geri bildirimi = yalnız doğrulama hataları
  B: hatalar + kontrast aracının ölçülmüş değerleri ve düzeltme önerileri (studio.tools.contrast_feedback)
Her koşul en fazla 2 onarım turu alır. Kullanım: python run.py <model>   Çıktı: out/<model>/results.json
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from studio.brief import Brief  # noqa: E402
from studio.llm import OllamaLLM  # noqa: E402
from studio.orchestrator import validate_draft  # noqa: E402
from studio.tools import contrast_feedback  # noqa: E402

HERE = Path(__file__).parent
REPAIRS = 2


def feedback(errors):
    return "The JSON was rejected:\n- " + "\n- ".join(errors[:8]) + "\nReturn the corrected complete JSON object only."


def attempt(llm, brief, module, history):
    r = llm.draft_config(brief, module, history)
    raw = r.get("raw")
    if raw is None:
        return r, None, [f"JSON çözümlenemedi: {r.get('parse_error', '')}"], None
    cfg, errors = validate_draft(brief, module, raw)
    return r, cfg, errors, raw


def branch(llm, brief, module, first_text, first_errors, first_raw, with_tool):
    history, log = [], []
    errors, raw, text = first_errors, first_raw, first_text
    for i in range(REPAIRS):
        errs = list(errors)
        if with_tool and raw is not None:
            errs += contrast_feedback(raw.get("theme"))
        history.append((text, feedback(errs)))
        r, cfg, errors, raw = attempt(llm, brief, module, history)
        text = r["text"]
        log.append({"ok": cfg is not None, "errors": errors, "sec": r["sec"], "tokens": r["tokens"]})
        if cfg is not None:
            break
    return log


def main():
    model = sys.argv[1]
    llm = OllamaLLM(model)
    briefs = json.loads((ROOT / "experiments" / "004-orchestrator" / "briefs.json").read_text())
    out = HERE / "out" / model.replace(":", "_").replace("/", "_")
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for b in briefs:
        brief, module = Brief.from_experiment(b), b["gold"]
        print(f"[{model}] {b['id']}", flush=True)
        r, cfg, errors, raw = attempt(llm, brief, module, [])
        row = {"id": b["id"], "module": module, "first_ok": cfg is not None, "first_errors": errors, "first_sec": r["sec"],
               "first_contrast_error": any("kontrast" in e or "contrast" in e for e in errors)}
        if cfg is None:
            row["A"] = branch(llm, brief, module, r["text"], errors, raw, with_tool=False)
            row["B"] = branch(llm, brief, module, r["text"], errors, raw, with_tool=True)
        rows.append(row)
        print("  ilk:", row["first_ok"], "A:", [a["ok"] for a in row.get("A", [])], "B:", [a["ok"] for a in row.get("B", [])], flush=True)
        (out / "results.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()

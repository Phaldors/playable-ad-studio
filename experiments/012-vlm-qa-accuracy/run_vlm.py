"""Experiment 012 (small version): run the production VLM QA code on every frozen item, condition A, one pass.

Uses studio.vlmqa (the code the endpoint runs): capture() for both orientations, audit_one() for the raw model
answer, combine() for the verdict. Raw answers are stored in results/raw_A.jsonl (resumable). The model digest is
written into FREEZE.json before the first model call.

Run: python experiments/012-vlm-qa-accuracy/run_vlm.py
"""
import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from studio import vlmqa  # noqa: E402

HERE = Path(__file__).parent
MODEL = "gemma4:26b"
OUT = HERE / "results"
OUT.mkdir(exist_ok=True)
COND = "B" if "--cond=B" in sys.argv else "A"      # A = production prompt, B = studio.vlmqa.prompt_strict (added after A was measured; not tuned on these items)
RAW = OUT / f"raw_{COND}.jsonl"


def model_digest():
    tags = json.loads(urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=10).read())
    return next(m["digest"] for m in tags["models"] if m["name"] == MODEL)


def main():
    freeze_path = HERE / "FREEZE.json"
    freeze = json.loads(freeze_path.read_text(encoding="utf-8"))
    if "model" not in freeze:
        freeze["model"] = {"name": MODEL, "digest": model_digest(), "prompt": "production (studio/vlmqa.py prompt, with the 82-96 hint)", "temperature": 0.2}
        freeze_path.write_text(json.dumps(freeze, indent=1, ensure_ascii=False), encoding="utf-8")
    done = {json.loads(line)["id"] for line in RAW.read_text(encoding="utf-8").splitlines()} if RAW.exists() else set()
    items = freeze["items"]
    t0 = time.time()
    with RAW.open("a", encoding="utf-8") as fh:
        for n, it in enumerate(items):
            if it["id"] in done:
                continue
            html = (HERE / "data" / "html" / f"{it['id']}.html").read_text(encoding="utf-8")
            assert hashlib.sha256(html.encode()).hexdigest() == it["sha256"], f"{it['id']} changed after freeze"
            m = it["meta"]
            args = (m["title"], m["module"], m["hook"], m["cta"])
            b_p, b_l = vlmqa.capture(html)
            rec = {"id": it["id"], "label": it["label"], "model": MODEL}
            for key, img, orient in (("p", b_p, "Phone Portrait (9:16)"), ("l", b_l, "Phone Landscape (16:9)")):
                try:
                    rec[key] = vlmqa.audit_one(MODEL, img, orient, *args, prompt_fn=vlmqa.prompt_strict) if COND == "B" else vlmqa.audit_one(MODEL, img, orient, *args)
                except Exception as e:  # noqa: BLE001  (a failed or non-JSON answer is a result too)
                    rec[key] = {"_error": str(e)[:200]}
            rec["result"] = vlmqa.combine({k: v for k, v in rec["p"].items() if not k.startswith("_")}, {k: v for k, v in rec["l"].items() if not k.startswith("_")})
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fh.flush()
            print(f"{n + 1}/{len(items)} {it['id']} {rec['result']['verdict']} {rec['result']['score']} ({time.time() - t0:.0f}s)", flush=True)


if __name__ == "__main__":
    main()

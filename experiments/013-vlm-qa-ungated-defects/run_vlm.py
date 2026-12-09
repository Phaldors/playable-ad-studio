"""Experiment 013: production VLM QA (studio.vlmqa, gemma4:26b, production prompt) on every frozen item, one pass. Resumable.
PYTHONPATH=. .venv/bin/python experiments/013-vlm-qa-ungated-defects/run_vlm.py"""
import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path

from studio import vlmqa

HERE = Path(__file__).resolve().parent
MODEL = "gemma4:26b"
RAW = HERE / "results" / "raw_vlm.jsonl"


def digest():
    tags = json.loads(urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=10).read())
    return next(m["digest"] for m in tags["models"] if m["name"] == MODEL)


def main():
    fp = HERE / "FREEZE.json"
    freeze = json.loads(fp.read_text(encoding="utf-8"))
    if "model" not in freeze:
        freeze["model"] = {"name": MODEL, "digest": digest(), "prompt": "production (studio/vlmqa.py)", "temperature": 0.2}
        fp.write_text(json.dumps(freeze, indent=1, ensure_ascii=False), encoding="utf-8")
    done = {json.loads(x)["id"] for x in RAW.read_text(encoding="utf-8").splitlines()} if RAW.exists() else set()
    t0 = time.time()
    with RAW.open("a", encoding="utf-8") as fh:
        for n, it in enumerate(freeze["items"]):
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
                    rec[key] = vlmqa.audit_one(MODEL, img, orient, *args)
                except Exception as e:  # noqa: BLE001
                    rec[key] = {"_error": str(e)[:200]}
            rec["result"] = vlmqa.combine({k: v for k, v in rec["p"].items() if not k.startswith("_")}, {k: v for k, v in rec["l"].items() if not k.startswith("_")})
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fh.flush()
            print(f"{n + 1}/{len(freeze['items'])} {it['id']} {rec['result']['verdict']} {rec['result']['score']} ({time.time() - t0:.0f}s)", flush=True)


if __name__ == "__main__":
    sys.exit(main())

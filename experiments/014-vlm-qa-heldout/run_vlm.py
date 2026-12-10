"""Experiment 014: run V0 (production prompt) and V2 (prompt_regions) on a frozen item folder, raw answers to results/<set>_<cond>.jsonl. Resumable.
PYTHONPATH=. .venv/bin/python experiments/014-vlm-qa-heldout/run_vlm.py <dev|test> <V0|V2>
dev = the 013 items (read from ../013-vlm-qa-ungated-defects), test = this folder's FREEZE.json."""
import hashlib
import json
import sys
import time
from pathlib import Path

from studio import vlmqa

HERE = Path(__file__).resolve().parent
MODEL = "gemma4:26b"


def main(which, cond):
    base = HERE.parent / "013-vlm-qa-ungated-defects" if which == "dev" else HERE
    items = json.loads((base / "FREEZE.json").read_text(encoding="utf-8"))["items"]
    out = HERE / "results" / f"{which}_{cond}.jsonl"
    fn = vlmqa.prompt if cond == "V0" else vlmqa.prompt_regions
    done = {json.loads(x)["id"] for x in out.read_text(encoding="utf-8").splitlines()} if out.exists() else set()
    t0 = time.time()
    with out.open("a", encoding="utf-8") as fh:
        for n, it in enumerate(items):
            if it["id"] in done:
                continue
            html = (base / "data" / "html" / f"{it['id']}.html").read_text(encoding="utf-8")
            assert hashlib.sha256(html.encode()).hexdigest() == it["sha256"], f"{it['id']} changed after freeze"
            m = it["meta"]
            args = (m["title"], m["module"], m["hook"], m["cta"])
            b_p, b_l = vlmqa.capture(html)
            rec = {"id": it["id"], "label": it["label"], "model": MODEL, "cond": cond}
            for key, img, orient in (("p", b_p, "Phone Portrait (9:16)"), ("l", b_l, "Phone Landscape (16:9)")):
                try:
                    rec[key] = vlmqa.audit_one(MODEL, img, orient, *args, prompt_fn=fn)
                except Exception as e:  # noqa: BLE001
                    rec[key] = {"_error": str(e)[:200]}
            rec["result"] = vlmqa.combine({k: v for k, v in rec["p"].items() if not k.startswith("_")}, {k: v for k, v in rec["l"].items() if not k.startswith("_")})
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fh.flush()
            print(f"{n + 1}/{len(items)} {it['id']} {rec['result']['verdict']} {rec['result']['score']} ({time.time() - t0:.0f}s)", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

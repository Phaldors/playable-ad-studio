"""Experiment 013: the full gate suite (studio.gates.check_file) on every frozen item. A gate flag = any hard (non info_) gate other than G21-G24 fails.
Resumable. PYTHONPATH=. .venv/bin/python experiments/013-vlm-qa-ungated-defects/run_gates.py"""
import json
import re
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

from studio.gates import check_file

HERE = Path(__file__).resolve().parent
OUT = HERE / "results" / "gates.jsonl"


def main():
    items = json.loads((HERE / "FREEZE.json").read_text(encoding="utf-8"))["items"]
    done = {json.loads(x)["id"] for x in OUT.read_text(encoding="utf-8").splitlines()} if OUT.exists() else set()
    t0 = time.time()
    with sync_playwright() as pw, OUT.open("a", encoding="utf-8") as fh:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        for n, it in enumerate(items):
            if it["id"] in done:
                continue
            res = check_file(browser, str(HERE / "data" / "html" / f"{it['id']}.html"))
            # check_file returns {"flat": {gate: bool}, ...}. G21-G24 are excluded: this experiment asks what the suite caught before they existed.
            failed = sorted(k for k, v in res["flat"].items() if not v and not k.startswith("info_") and not re.match(r"G2[1-4]_", k))
            fh.write(json.dumps({"id": it["id"], "label": it["label"], "failed": failed}, ensure_ascii=False) + "\n")
            fh.flush()
            print(f"{n + 1}/{len(items)} {it['id']} failed={failed} ({time.time() - t0:.0f}s)", flush=True)
        browser.close()


if __name__ == "__main__":
    main()

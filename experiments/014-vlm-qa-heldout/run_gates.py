"""Experiment 014: V3, the new gates G21-G24 (studio.gates.play_area_gates) on every test item, both orientations, results/test_gates.jsonl.
PYTHONPATH=. .venv/bin/python experiments/014-vlm-qa-heldout/run_gates.py"""
import json
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

from studio.gates import play_area_gates

HERE = Path(__file__).resolve().parent
VIEWS = {"portrait": (390, 844), "landscape": (844, 390)}


def main():
    items = json.loads((HERE / "FREEZE.json").read_text(encoding="utf-8"))["items"]
    with sync_playwright() as pw, (HERE / "results" / "test_gates.jsonl").open("w", encoding="utf-8") as fh:
        b = pw.chromium.launch(channel="chrome", headless=True)
        for it in items:
            failed = set()
            for vw, vh in VIEWS.values():
                ctx = b.new_context(viewport={"width": vw, "height": vh}, is_mobile=True, has_touch=True)
                pg = ctx.new_page()
                pg.goto("file://" + os.path.abspath(HERE / "data" / "html" / f"{it['id']}.html"), wait_until="load")
                pg.wait_for_timeout(700)
                failed |= {k for k, v in play_area_gates(pg).items() if not v[0]}
                ctx.close()
            fh.write(json.dumps({"id": it["id"], "label": it["label"], "failed": sorted(failed)}) + "\n")
        b.close()


if __name__ == "__main__":
    main()

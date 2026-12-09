"""Run the deterministic gates on the same 108 items as experiment 012 and combine them with the saved VLM answers (no model call).
Run from the project root: .venv/bin/python experiments/012-vlm-qa-accuracy/gates_on_dataset.py
Caveat written next to the result: the five injected defects were parameterised below the gate thresholds, so the gates catching them is expected."""
import io
import json
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

from studio import gates

HERE = Path(__file__).resolve().parent
OUT = HERE / "results" / "gates_on_dataset.json"


VIEWS = {"portrait": (390, 844), "landscape": (844, 390)}   # the sizes gates.VIEWPORTS uses


def cta_gates(page, vw, vh):
    """G5, G6, G7, G8 exactly as studio/gates.py computes them (same thresholds, same helper functions), without the slow playability and tap gates."""
    box = page.evaluate("""() => { const e=document.getElementById('cta'); if(!e) return null;
        const r=e.getBoundingClientRect(), s=getComputedStyle(e);
        return {x:r.x,y:r.y,w:r.width,h:r.height,color:s.color,bg:s.backgroundColor,
                vis:s.visibility!=='hidden'&&s.display!=='none'&&parseFloat(s.opacity)>0}; }""")
    if not box:
        return ["G5_cta_cerceve_icinde", "G6_kontrast", "G7_boyut", "G8_ortulu_degil"]
    x, y, w, h = box["x"], box["y"], box["w"], box["h"]
    failed = []
    if not (box["vis"] and x >= -0.5 and y >= -0.5 and x + w <= vw + 0.5 and y + h <= vh + 0.5 and w > 0 and h > 0):
        failed.append("G5_cta_cerceve_icinde")
    if not (w / vw >= 0.25 and h / vh >= 0.05):
        failed.append("G7_boyut")
    pts = [(x + w / 2, y + h / 2), (x + w * 0.15, y + h * 0.5), (x + w * 0.85, y + h * 0.5), (x + w / 2, y + h * 0.2), (x + w / 2, y + h * 0.8)]
    ok = [page.evaluate("([px,py]) => { const t=document.elementFromPoint(px,py); const c=document.getElementById('cta'); return !!(t && c && (t===c||c.contains(t))); }",
                        [min(max(px, 0), vw - 1), min(max(py, 0), vh - 1)]) for px, py in pts]
    if not all(ok):
        failed.append("G8_ortulu_degil")
    shot = Image.open(io.BytesIO(page.screenshot()))
    xi, yi, wi, hi = int(x), int(y), int(w), int(h)
    ring_in = [(xi + 3, yi + 3, xi + wi - 3, yi + 6), (xi + 3, yi + hi - 6, xi + wi - 3, yi + hi - 3)]
    ring_out = [(xi, yi - 10, xi + wi, yi - 4), (xi, yi + hi + 4, xi + wi, yi + hi + 10), (xi - 10, yi, xi - 4, yi + hi), (xi + wi + 4, yi, xi + wi + 10, yi + hi)]
    fill, surround = gates.median_color(shot, ring_in), gates.median_color(shot, ring_out)
    tcol, _ = gates.parse_rgb(box["color"])
    bgcol, bga = gates.parse_rgb(box["bg"])
    fill_for_text = bgcol if (bgcol and bga > 0.9) else fill
    c1 = gates.contrast(fill, surround) if fill and surround else 0
    c2 = gates.contrast(tcol, fill_for_text) if tcol and fill_for_text else 0
    if not (c1 >= 1.6 and c2 >= 2.0):
        failed.append("G6_kontrast")
    return failed


def main():
    items = json.loads((HERE / "FREEZE.json").read_text())["items"]
    rows = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        for it in items:
            failed = set()
            for orient, (vw, vh) in VIEWS.items():
                ctx = browser.new_context(viewport={"width": vw, "height": vh}, is_mobile=True, has_touch=True, device_scale_factor=1)
                pg = ctx.new_page()
                pg.goto((HERE / "data" / "html" / f"{it['id']}.html").as_uri(), wait_until="load", timeout=15000)
                pg.wait_for_timeout(500)
                failed |= set(cta_gates(pg, vw, vh))
                ctx.close()
            rows.append({"id": it["id"], "label": it["label"], "cta_gates_failed": sorted(failed)})
            print(it["id"], it["label"], sorted(failed), flush=True)
        browser.close()
    OUT.write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()

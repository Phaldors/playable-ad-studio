"""Experiment 012 (small version): build the item set and freeze it.

Clean items: unmodified variants of the built-in example games. Defective items: the same variants with one
CTA defect injected by CSS (the five injectors of experiment 006, copied here so importing 006 has no side effects).
Each defect is confirmed geometrically in the rendered page; items where the injection did not take hold are dropped.

Run: python experiments/012-vlm-qa-accuracy/build_dataset.py
Writes data/html/<id>.html (git-ignored) and FREEZE.json (item ids, html hashes, criteria, written before any model call).
"""
import hashlib
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from playwright.sync_api import sync_playwright  # noqa: E402

from studio.config import contrast, validate_config  # noqa: E402
from studio.example import EXAMPLES  # noqa: E402
from studio.registry import BUILTIN_INFO  # noqa: E402
from studio.render import render_html  # noqa: E402
from studio.tools import _mix  # noqa: E402
from studio.variants import make_variants  # noqa: E402

HERE = Path(__file__).parent
DATA = HERE / "data" / "html"
DATA.mkdir(parents=True, exist_ok=True)
DEFECTS = ["low_contrast", "tiny", "clipped", "covered", "missing"]
VARIANT_IDX = [0, 2, 4, 6, 9, 12]
PER_DEFECT = 12
VIEW = {"p": (390, 806), "l": (806, 390)}

CRITERIA = {
    "overall_recall_min": 0.70,
    "per_type_recall_min": {"tiny": 0.50, "clipped": 0.50, "missing": 0.50},
    "false_flag_rate_max": 0.15,
    "auc_min": 0.80,
    "silent_defaults_max": 0.05,
    "flag_means": "verdict is WARN or FAIL",
    "note": "small version: condition A only (production prompt, gemma4:26b), one pass, no repeats, so consistency is not measured",
}


def inject_css(html, css):
    i = html.rindex("</style>")
    return html[:i] + css + html[i:]


def apply_defect(html, defect, theme):
    bg = theme["bg"]
    if defect == "low_contrast":
        toward = max(("#ffffff", "#000000"), key=lambda t: contrast(t, bg))
        cta_bg = _mix(bg, toward, 0.10)
        cta_fg = _mix(cta_bg, toward, 0.12)
        return inject_css(html, f"#cta{{background:{cta_bg}!important;color:{cta_fg}!important}}"), contrast(cta_fg, cta_bg)
    if defect == "tiny":
        return inject_css(html, "#cta{width:16%!important;height:3.5%!important;max-height:none!important;font-size:2.2vmin!important;border-radius:8px!important}"), None
    if defect == "clipped":
        return inject_css(html, "#cta{left:96%!important}"), None
    if defect == "covered":
        banner = ('<div style="position:fixed;left:0;right:0;bottom:0;height:22%;background:rgba(0,0,0,.8);color:#fff;display:flex;'
                  'align-items:center;justify-content:center;font:600 3.4vmin sans-serif;z-index:99">Swipe up for more offers</div>')
        return html.replace("</body>", banner + "</body>"), None
    if defect == "missing":
        return inject_css(html, "#cta{display:none!important}"), None
    raise ValueError(defect)


def cta_rect(browser, html, view):
    pg = browser.new_page(viewport={"width": view[0], "height": view[1]})
    try:
        pg.set_content(html, wait_until="load")
        pg.wait_for_timeout(300)
        return pg.evaluate("(()=>{const e=document.getElementById('cta');if(!e)return null;const s=getComputedStyle(e);"
                           "const r=e.getBoundingClientRect();return {l:r.left,t:r.top,r:r.right,b:r.bottom,w:r.width,h:r.height,vis:s.display!=='none'}})()")
    finally:
        pg.close()


def confirmed(defect, orig, bad, view, cr):
    """Did the injected defect actually take hold? Checked in both orientations by the caller."""
    if bad is None or not bad["vis"] or bad["w"] == 0:
        return defect == "missing"
    if defect == "missing":
        return False
    if defect == "tiny":
        return bad["w"] * bad["h"] < 0.5 * orig["w"] * orig["h"]
    if defect == "clipped":
        return bad["r"] > view[0] + 2
    if defect == "covered":
        return bad["b"] > view[1] * 0.78
    if defect == "low_contrast":
        return cr is not None and cr < 1.6
    return False


def main():
    rng = random.Random(12)
    mods = [m for m in EXAMPLES if m in BUILTIN_INFO]
    specs = []
    for m in mods:
        vs = make_variants(EXAMPLES[m], 15, seed=3)
        for idx in VARIANT_IDX:
            v = vs[idx]
            cfg, err = validate_config(v["config"])
            assert not err, err
            specs.append({"module": m, "vid": v["id"], "theme": v["config"]["theme"], "html": render_html(cfg),
                          "meta": {"title": cfg.texts.title, "module": cfg.module, "hook": cfg.texts.hook, "cta": cfg.texts.cta}})
    items, dropped = [], []
    for s in specs:
        items.append({"id": f"clean_{s['module']}_{s['vid']}", "label": "clean", "parent": f"{s['module']}_{s['vid']}", "html": s["html"], "meta": s["meta"]})
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        for d in DEFECTS:
            picked = 0
            for s in rng.sample(specs, len(specs)):
                if picked == PER_DEFECT:
                    break
                bad_html, cr = apply_defect(s["html"], d, s["theme"])
                ok = True
                for o, view in VIEW.items():
                    ok = ok and confirmed(d, cta_rect(browser, s["html"], view), cta_rect(browser, bad_html, view), view, cr)
                name = f"{d}_{s['module']}_{s['vid']}"
                if not ok:
                    dropped.append(name)
                    continue
                items.append({"id": name, "label": d, "parent": f"{s['module']}_{s['vid']}", "html": bad_html, "meta": s["meta"]})
                picked += 1
            print(d, picked, "confirmed", flush=True)
        browser.close()
    freeze_items = []
    for it in items:
        (DATA / f"{it['id']}.html").write_text(it["html"], encoding="utf-8")
        freeze_items.append({"id": it["id"], "label": it["label"], "parent": it["parent"], "sha256": hashlib.sha256(it["html"].encode()).hexdigest(), "meta": it["meta"]})
    from collections import Counter
    freeze = {"experiment": "012-vlm-qa-accuracy (small version)", "criteria": CRITERIA, "counts": dict(Counter(i["label"] for i in freeze_items)),
              "dropped_unconfirmed": dropped, "items": freeze_items}
    (HERE / "FREEZE.json").write_text(json.dumps(freeze, indent=1, ensure_ascii=False), encoding="utf-8")
    print(len(freeze_items), "items", freeze["counts"], "dropped", len(dropped))


if __name__ == "__main__":
    main()

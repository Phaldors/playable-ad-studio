"""Spike 006 veri seti: gerçek üretilmiş playable ekran görüntüleri; etiketler yapıdan gelir.

İyi kare: 7 modül × 6 varyant × 2 yönelim (hepsi G1-G17'den geçmiş playable'ların ilk karesi).
Kusurlu kare: aynı playable'lara CSS ile enjekte edilen 5 kusur türü (modül başına 6 örnek/tür). Etiket = enjekte edilen kusur.
Kullanım: python make_dataset.py   Çıktı: data/images/*.png, data/html/*.html, data/truth.json (data/ git'e girmez)
"""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from playwright.sync_api import sync_playwright  # noqa: E402

from studio import gates  # noqa: E402
from studio.config import validate_config  # noqa: E402
from studio.example import EXAMPLES  # noqa: E402
from studio.render import render_html  # noqa: E402
from studio.tools import _mix  # noqa: E402
from studio.variants import make_variants  # noqa: E402

HERE = Path(__file__).parent
DATA = HERE / "data"
(DATA / "images").mkdir(parents=True, exist_ok=True)
(DATA / "html").mkdir(parents=True, exist_ok=True)
VIEW = {"p": (390, 844), "l": (844, 390)}
VARIANT_IDX = [0, 2, 5, 8, 11, 14]
PER_MODULE_PER_DEFECT = 6
DEFECTS = ["low_contrast", "tiny", "clipped", "covered", "missing"]


def inject_css(html, css):
    i = html.rindex("</style>")
    return html[:i] + css + html[i:]


def apply_defect(html, defect, theme):
    bg = theme["bg"]
    if defect == "low_contrast":
        from studio.config import contrast
        toward = max(("#ffffff", "#000000"), key=lambda t: contrast(t, bg))
        cta_bg = _mix(bg, toward, 0.10)
        cta_fg = _mix(cta_bg, toward, 0.12)
        return inject_css(html, f"#cta{{background:{cta_bg}!important;color:{cta_fg}!important}}")
    if defect == "tiny":
        return inject_css(html, "#cta{width:16%!important;height:3.5%!important;max-height:none!important;font-size:2.2vmin!important;border-radius:8px!important}")
    if defect == "clipped":
        return inject_css(html, "#cta{left:96%!important}")
    if defect == "covered":
        banner = ('<div style="position:fixed;left:0;right:0;bottom:0;height:22%;background:rgba(0,0,0,.8);color:#fff;display:flex;'
                  'align-items:center;justify-content:center;font:600 3.4vmin sans-serif;z-index:99">Swipe up for more offers</div>')
        return html.replace("</body>", banner + "</body>")
    if defect == "missing":
        return inject_css(html, "#cta{display:none!important}")
    raise ValueError(defect)


def main():
    rng = random.Random(6)
    specs = []  # (module, vid, config, html)
    for module, base in EXAMPLES.items():
        vs = make_variants(base, 15, seed=3)
        for idx in VARIANT_IDX:
            v = vs[idx]
            cfg, err = validate_config(v["config"])
            assert not err, err
            specs.append({"module": module, "vid": v["id"], "theme": v["config"]["theme"], "html": render_html(cfg)})
    jobs = [(s, "good", o) for s in specs for o in VIEW]
    for d in DEFECTS:
        for module in EXAMPLES:
            pool = [(s, o) for s in specs if s["module"] == module for o in VIEW]
            for s, o in rng.sample(pool, PER_MODULE_PER_DEFECT):
                jobs.append((s, d, o))
    truth = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        for n, (s, label, o) in enumerate(jobs):
            html = s["html"] if label == "good" else apply_defect(s["html"], label, s["theme"])
            name = f"{label}_{s['module']}_{s['vid']}_{o}"
            (DATA / "html" / f"{name}.html").write_text(html)
            vw, vh = VIEW[o]
            page, _, _, closer = gates.make_page_factory(browser)(vw, vh)
            try:
                page.goto((DATA / "html" / f"{name}.html").resolve().as_uri(), wait_until="load")
                page.wait_for_timeout(900)
                page.screenshot(path=str(DATA / "images" / f"{name}.png"))
            finally:
                closer()
            truth.append({"file": f"{name}.png", "class": label, "cta_clear": label == "good", "module": s["module"], "variant": s["vid"], "orient": o})
            if (n + 1) % 40 == 0:
                print(f"{n + 1}/{len(jobs)}", flush=True)
        browser.close()
    (DATA / "truth.json").write_text(json.dumps(truth, indent=1, ensure_ascii=False))
    from collections import Counter
    print(len(truth), "kare", dict(Counter(t["class"] for t in truth)))


if __name__ == "__main__":
    main()

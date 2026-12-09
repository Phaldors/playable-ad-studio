"""Build the 013 dataset: 15 clean parents (3 real runs x 5 developed games) and 5 injected defect types, confirmed in both orientations.
PYTHONPATH=. .venv/bin/python experiments/013-vlm-qa-ungated-defects/build_dataset.py"""
import hashlib
import json
import random
import sys
from collections import Counter
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "012-vlm-qa-accuracy"))
from gates_on_dataset import VIEWS, cta_gates  # noqa: E402  (G5-G8 as studio/gates.py computes them)

RUNS = ["royal-jewels-29999c", "royal-jewels-85810b", "royal-jewels-cde87e", "alchemist-cellar-e0af26", "alchemist-cellar-49b768", "alchemist-cellar-9f7fb7",
        "sky-blocks-5d3949", "sky-blocks-cbe93b", "sky-blocks-f56c3a", "merge-garden-41908e", "merge-garden-0a687f", "merge-garden-dc6545",
        "cannon-smash-ab2d33", "cannon-smash-201f0a", "cannon-smash-31fc88"]
WORDS = ["undefined", "NaN", "[object Object]"]
TYPES = ("stray_text", "board_blank", "board_offscreen", "hud_clipped", "board_covered")


def inject(html, kind, k):
    css = {"board_blank": "#field{visibility:hidden!important}",
           "board_offscreen": "#field{transform:translateX(70vw)!important}",
           "hud_clipped": "#hud{transform:translate(-62%,-110%)!important}"}.get(kind)
    if css:
        i = html.rindex("</style>")
        return html[:i] + css + html[i:]
    if kind == "stray_text":
        div = ('<div id="x13" style="position:fixed;left:0;right:0;top:38%;text-align:center;font:800 14vmin sans-serif;color:#fff;text-shadow:0 0 8px #000,0 0 3px #000;'
               f'z-index:99;pointer-events:none">{WORDS[k % 3]}</div>')
    else:
        div = ('<div id="x13" style="position:fixed;left:8%;right:8%;top:35%;height:30%;background:#1b1b1b;color:#fff;display:flex;align-items:center;justify-content:center;'
               'font:700 7vmin sans-serif;z-index:99">Loading...</div>')
    return html.replace("</body>", div + "</body>")


def confirmed(pg, kind, vw, vh):
    return pg.evaluate("""([kind, vw, vh]) => {
      const out = (r) => { const w = Math.max(0, Math.min(r.right, vw) - Math.max(r.left, 0)), h = Math.max(0, Math.min(r.bottom, vh) - Math.max(r.top, 0)); return 1 - (w * h) / Math.max(1, r.width * r.height); };
      const f = document.getElementById('field'), h = document.getElementById('hud'), x = document.getElementById('x13');
      if (kind === 'board_blank') return !!f && getComputedStyle(f).visibility === 'hidden';
      if (kind === 'board_offscreen') return !!f && out(f.getBoundingClientRect()) > 0.5;
      if (kind === 'hud_clipped') return !!h && out(h.getBoundingClientRect()) > 0.5;
      if (kind === 'stray_text') { if (!x) return false; const r = x.getBoundingClientRect(); return r.width > 0 && out(r) < 0.05; }
      if (kind === 'board_covered') { if (!f) return false; const r = f.getBoundingClientRect(); const t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return !!t && (t === x || x.contains(t)); }
      return false; }""", [kind, vw, vh])


def probe(browser, html, kind):
    """(defect confirmed in both orientations, CTA gates that fail, page errors)."""
    ok, failed, errs = True, set(), []
    for orient, (vw, vh) in VIEWS.items():
        ctx = browser.new_context(viewport={"width": vw, "height": vh}, is_mobile=True, has_touch=True, device_scale_factor=1)
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.set_content(html, wait_until="load")
        pg.wait_for_timeout(500)
        if kind:
            ok = ok and confirmed(pg, kind, vw, vh)
        failed |= set(cta_gates(pg, vw, vh))
        ctx.close()
    return ok, sorted(failed), errs


def main():
    rng = random.Random(13)
    parents = []
    for r in RUNS:
        html = (ROOT / "runs" / r / "variants" / "v00.html").read_text()
        cfg = json.loads((ROOT / "runs" / r / "variants" / "v00.config.json").read_text())
        parents.append({"id": r, "html": html, "meta": {"title": cfg["texts"]["title"], "module": cfg["module"], "hook": cfg["texts"]["hook"], "cta": cfg["texts"]["cta"]}})
    items, dropped = [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        clean = []
        for p in parents:
            _, failed, errs = probe(browser, p["html"], None)
            if failed or errs:
                dropped.append(f"clean_{p['id']} {failed or errs[:1]}")
                continue
            clean.append(p)
            items.append({"id": f"clean_{p['id']}", "label": "clean", "parent": p["id"], "html": p["html"], "meta": p["meta"]})
        for kind in TYPES:
            for k, p in enumerate(rng.sample(clean, len(clean))):
                bad = inject(p["html"], kind, k)
                ok, failed, errs = probe(browser, bad, kind)
                name = f"{kind}_{p['id']}"
                if not ok or failed:
                    dropped.append(f"{name} confirmed={ok} cta_gates={failed}")
                    continue
                items.append({"id": name, "label": kind, "parent": p["id"], "html": bad, "meta": p["meta"]})
            print(kind, sum(1 for i in items if i["label"] == kind), flush=True)
        browser.close()
    freeze_items = []
    for it in items:
        (HERE / "data" / "html" / f"{it['id']}.html").write_text(it["html"], encoding="utf-8")
        freeze_items.append({"id": it["id"], "label": it["label"], "parent": it["parent"], "sha256": hashlib.sha256(it["html"].encode()).hexdigest(), "meta": it["meta"]})
    freeze = {"experiment": "013-vlm-qa-ungated-defects", "design": "DESIGN.md, written before any model call", "counts": dict(Counter(i["label"] for i in freeze_items)),
              "dropped_unconfirmed": dropped, "items": freeze_items}
    (HERE / "FREEZE.json").write_text(json.dumps(freeze, indent=1, ensure_ascii=False), encoding="utf-8")
    print(len(freeze_items), "items", freeze["counts"], "dropped", dropped)


if __name__ == "__main__":
    main()

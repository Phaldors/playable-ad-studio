"""Build the 014 test set as DESIGN.md says: 24 clean parents (runs outside the 013 dev parents) and 8 fault types x 12, confirmed in both orientations.
PYTHONPATH=. .venv/bin/python experiments/014-vlm-qa-heldout/build_dataset.py"""
import glob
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
sys.path.insert(0, str(ROOT / "experiments" / "013-vlm-qa-ungated-defects"))
import build_dataset as b13  # noqa: E402  (the five 013 injections)
from gates_on_dataset import VIEWS, cta_gates  # noqa: E402

GAMES = ["match3", "bottle_sort", "block_blast", "merge_up", "cannon_smash"]
OLD = ("stray_text", "board_blank", "board_offscreen", "hud_clipped", "board_covered")
NEW = ("dim_scrim", "blur_scrim", "board_squashed")
PER_TYPE, PARENTS_PER_GAME = 12, 5
DEV = set(b13.RUNS)


def inject(html, kind, k):
    if kind in OLD:
        return b13.inject(html, kind, k)
    if kind == "board_squashed":
        css = "#field{transform:scaleY(.15)!important;transform-origin:center!important}"
        i = html.rindex("</style>")
        return html[:i] + css + html[i:]
    style = {"dim_scrim": "background:rgba(0,0,0,.62)", "blur_scrim": "backdrop-filter:blur(7px);-webkit-backdrop-filter:blur(7px)"}[kind]
    return html.replace("</body>", f'<div id="x14" style="position:fixed;inset:0;{style};z-index:99;pointer-events:none"></div></body>')


def confirmed(pg, kind, vw, vh, base_h):
    if kind in OLD:
        return b13.confirmed(pg, kind, vw, vh)
    if kind == "board_squashed":
        return pg.evaluate("([bh]) => { const f = document.getElementById('field'); return !!f && f.getBoundingClientRect().height < 0.25 * bh; }", [base_h])
    return pg.evaluate("([vw, vh]) => { const x = document.getElementById('x14'); if (!x) return false; const r = x.getBoundingClientRect(); return r.width >= vw - 1 && r.height >= vh - 1; }", [vw, vh])


def field_h(pg):
    return pg.evaluate("() => { const f = document.getElementById('field'); return f ? f.getBoundingClientRect().height : 0; }")


def probe(browser, html, kind, base):
    ok, failed, errs, heights = True, set(), [], {}
    for orient, (vw, vh) in VIEWS.items():
        ctx = browser.new_context(viewport={"width": vw, "height": vh}, is_mobile=True, has_touch=True, device_scale_factor=1)
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.set_content(html, wait_until="load")
        pg.wait_for_timeout(500)
        heights[orient] = field_h(pg)
        if kind:
            ok = ok and confirmed(pg, kind, vw, vh, (base or {}).get(orient, 0))
        failed |= set(cta_gates(pg, vw, vh))
        ctx.close()
    return ok, sorted(failed), errs, heights


def main():
    rng = random.Random(14)
    by_game = {g: [] for g in GAMES}
    for f in sorted(glob.glob(str(ROOT / "runs" / "*" / "variants" / "*.config.json"))):
        run = Path(f).parts[-3]
        cfg = json.loads(Path(f).read_text())
        if run in DEV or cfg.get("module") not in by_game or any(x["run"] == run for x in by_game[cfg["module"]]) or not Path(f.replace(".config.json", ".html")).exists():
            continue
        by_game[cfg["module"]].append({"run": run, "vid": Path(f).name.split(".")[0], "cfg": cfg})
    parents = []
    for g in GAMES:
        for x in rng.sample(by_game[g], min(len(by_game[g]), PARENTS_PER_GAME + 2)):
            html = (ROOT / "runs" / x["run"] / "variants" / f"{x['vid']}.html").read_text()
            parents.append({"id": f"{x['run']}_{x['vid']}", "html": html, "game": g, "meta": {"title": x["cfg"]["texts"]["title"], "module": x["cfg"]["module"], "hook": x["cfg"]["texts"]["hook"], "cta": x["cfg"]["texts"]["cta"]}})
    items, dropped, clean, per_game = [], [], [], Counter()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        for p in parents:
            if per_game[p["game"]] >= PARENTS_PER_GAME:
                continue
            _, failed, errs, h = probe(browser, p["html"], None, None)
            if failed or errs or not h["portrait"]:
                dropped.append(f"clean_{p['id']} {failed or errs[:1] or 'no #field'}")
                continue
            p["h"] = h
            clean.append(p)
            per_game[p["game"]] += 1
            items.append({"id": f"clean_{p['id']}", "label": "clean", "parent": p["id"], "html": p["html"], "meta": p["meta"]})
        for kind in OLD + NEW:
            n = 0
            for k, p in enumerate(rng.sample(clean, len(clean))):
                if n == PER_TYPE:
                    break
                ok, failed, errs, _ = probe(browser, inject(p["html"], kind, k), kind, p["h"])
                name = f"{kind}_{p['id']}"
                if not ok or failed:
                    dropped.append(f"{name} confirmed={ok} cta_gates={failed}")
                    continue
                items.append({"id": name, "label": kind, "parent": p["id"], "html": inject(p["html"], kind, k), "meta": p["meta"]})
                n += 1
            print(kind, n, flush=True)
        browser.close()
    fz = []
    for it in items:
        (HERE / "data" / "html" / f"{it['id']}.html").write_text(it["html"], encoding="utf-8")
        fz.append({"id": it["id"], "label": it["label"], "parent": it["parent"], "sha256": hashlib.sha256(it["html"].encode()).hexdigest(), "meta": it["meta"]})
    freeze = {"experiment": "014-vlm-qa-heldout", "design": "DESIGN.md (commit 8b58a98, before this file was built)", "counts": dict(Counter(i["label"] for i in fz)), "dropped_unconfirmed": dropped, "items": fz}
    (HERE / "FREEZE.json").write_text(json.dumps(freeze, indent=1, ensure_ascii=False), encoding="utf-8")
    print(len(fz), "items", freeze["counts"], "dropped", len(dropped))


if __name__ == "__main__":
    main()

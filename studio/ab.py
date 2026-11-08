"""A/B dışa aktarım: tek eksen kuralı. Kontrol (ana config) + her varyant kontrolden YALNIZ BİR eksende farklı.

Neden: `studio/variants.py` karışık (1-3 eksenli) varyantlar üretir; sonuç değişirse nedeni ayıramazsınız. Bu modül her eksen için ayrı bir
hipotezli varyant üretir, hepsi aynı kapılardan geçer (isteğe bağlı), ve ağa yüklenecek bir zip paketi yazar:
  control.html, <axis>.html ..., manifest.json (eksen, hipotez, config farkı, sha256, kapı sonucu), README.md.
Sınır: trafik bölme, istatistiksel güç ve sonuç analizi ağın/kullanıcının işidir; bu paket yalnız karşılaştırılabilir dosyaları verir.
"""
from __future__ import annotations

import copy
import hashlib
import json
import random
import zipfile
from pathlib import Path

from .config import validate_config
from .render import render_html
from .variants import AXES, LANGUAGES, _apply, diff

HYPOTHESES = {
    "palette": "A different colour palette changes the install rate (attention and mood).",
    "cta": "A different call-to-action text changes the tap-through rate.",
    "hook": "A different hook sentence changes how many players start playing.",
    "emojis": "Different game symbols change engagement with the first interaction.",
    "difficulty": "An easier or harder first minute changes completion and CTA taps.",
    "style": "A different visual style changes perceived quality.",
    "scene": "A different background scene changes perceived quality and focus.",
    "character": "A mascot (or a different one) changes emotional pull.",
    "audio": "Different music and sound effects change engagement (only for ad networks that play sound).",
    "tutorial": "A tutorial hand with another delay (or none) changes first-interaction rate.",
}


def make_ab_variants(base: dict, axes: list[str] | None = None, seed: int = 0, brand_rules: list[str] | None = None, lock: set[str] | None = None, language: str = "en", skipped: list | None = None) -> list[dict]:
    """[{id, axis, hypothesis, diff, config}] — ilk eleman 'control'. Kilitli ya da config'i değiştirmeyen / geçersiz kılan eksenler atlanır."""
    cfg0, err = validate_config(base, brand_rules)
    if err:
        raise ValueError(f"ana config geçersiz: {err}")
    lang = language if language in LANGUAGES else "en"
    rng = random.Random(seed)
    out = [{"id": "control", "axis": None, "hypothesis": "Reference version.", "diff": {}, "config": copy.deepcopy(base)}]
    if skipped is not None:
        skipped.clear()
    for ax in (axes or AXES):
        if ax not in AXES:
            raise ValueError(f"bilinmeyen eksen: {ax} (geçerli: {AXES})")
        if ax in (lock or set()):
            if skipped is not None:
                skipped.append({"axis": ax, "reason": "locked by the brief (client choice, asset pack or brand colours)"})
            continue
        if ax == "audio" and base.get("sound") is False:
            if skipped is not None:
                skipped.append({"axis": ax, "reason": "sound is off"})
            continue
        for _ in range(40):                                    # eksen bazen aynı değeri üretir ya da kuralı bozar: yeniden dene
            cand = copy.deepcopy(base)
            _apply(cand, ax, rng, lang)
            d = diff(base, cand)
            if d and validate_config(cand, brand_rules)[0] is not None:
                out.append({"id": ax, "axis": ax, "hypothesis": HYPOTHESES[ax], "diff": d, "config": cand})
                break
        else:
            if skipped is not None:
                skipped.append({"axis": ax, "reason": "no valid different value found in 40 tries (no translated text for this language/module, or every candidate broke a rule)"})
    return out


def export_ab(base: dict, out_zip: Path | str, *, axes: list[str] | None = None, seed: int = 0, brand_rules: list[str] | None = None,
              lock: set[str] | None = None, browser=None, language: str = "en") -> dict:
    """Zip yazar ve manifest sözlüğünü döndürür. `browser` (playwright) verilirse her dosya tüm kapılardan geçirilir."""
    skipped: list[dict] = []
    variants = make_ab_variants(base, axes, seed, brand_rules, lock, language, skipped)
    rows, files = [], {}
    for v in variants:
        cfg, err = validate_config({**v["config"]}, brand_rules)
        if cfg is None:
            raise ValueError(f"variant {v['id']} is invalid: {err}")
        html = render_html(cfg)
        name = f"{v['id']}.html"
        files[name] = html
        row = {"id": v["id"], "file": name, "axis": v["axis"], "hypothesis": v["hypothesis"], "diff": v["diff"],
               "sha256": hashlib.sha256(html.encode()).hexdigest(), "bytes": len(html.encode()), "gates": None}
        if browser is not None:
            import tempfile
            from . import gates
            with tempfile.TemporaryDirectory() as d:
                p = Path(d) / name
                p.write_text(html)
                r = gates.check_file(browser, p)
            row["gates"] = {"all_pass": r["all_pass"], "failed": sorted(k for k, ok in r["flat"].items() if not ok and not k.startswith("info_"))}
        rows.append(row)
    man = {"module": base.get("module"), "seed": seed, "control": "control.html", "variants": rows, "skipped_axes": skipped,
           "note": "Each variant differs from the control in exactly one axis. Traffic split and result analysis are done by the ad network."}
    readme = ["# A/B package", "", f"Module: {base.get('module')}. `control.html` is the reference; every other file changes ONE axis.", "",
              "| file | axis | hypothesis | gates |", "| --- | --- | --- | --- |"]
    for r in rows:
        g = "not checked" if r["gates"] is None else ("pass" if r["gates"]["all_pass"] else "FAIL: " + ", ".join(r["gates"]["failed"]))
        readme.append(f"| {r['file']} | {r['axis'] or 'control'} | {r['hypothesis']} | {g} |")
    if skipped:
        readme += ["", "Axes NOT included: " + "; ".join(f"{s['axis']} ({s['reason']})" for s in skipped)]
    readme += ["", "Caveats: one axis per file lets you attribute a difference, but you still need enough traffic per arm for it to be meaningful.",
               "The MRAID calls are tested against a local stub, not a real ad-network SDK."]
    out_zip = Path(out_zip)
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for n, h in files.items():
            z.writestr(n, h)
        z.writestr("manifest.json", json.dumps(man, indent=1, ensure_ascii=False))
        z.writestr("README.md", "\n".join(readme) + "\n")
    return man


def main():
    import argparse
    ap = argparse.ArgumentParser(description="Bir run'ın ana config'inden tek-eksenli A/B paketi (zip) üretir.")
    ap.add_argument("run", help="runs/<run> klasörü (manifest.json + brief.json içerir)")
    ap.add_argument("--axes", nargs="*", help=f"eksenler (varsayılan: hepsi) {AXES}")
    ap.add_argument("--check", action="store_true", help="her dosyayı kapılardan geçir (Chrome gerekir)")
    ap.add_argument("--out", help="zip yolu (varsayılan: <run>/ab_package.zip)")
    a = ap.parse_args()
    run = Path(a.run)
    man = json.loads((run / "manifest.json").read_text())
    from .brief import Brief, locked_axes, pack_locked_axes
    brief = Brief.model_validate(man["brief"])
    base = json.loads((run / "variants" / "v00.config.json").read_text())
    lock = locked_axes(brief) | pack_locked_axes(brief)
    lang = brief.language
    out = a.out or str(run / "ab_package.zip")
    if a.check:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = p.chromium.launch(channel="chrome", headless=True)
            res = export_ab(base, out, axes=a.axes, brand_rules=brief.brand_rules, lock=lock, browser=b, language=lang)
            b.close()
    else:
        res = export_ab(base, out, axes=a.axes, brand_rules=brief.brand_rules, lock=lock, language=lang)
    print(f"{out}: {len(res['variants'])} dosya (control + {len(res['variants']) - 1} tek-eksen)")


if __name__ == "__main__":
    main()

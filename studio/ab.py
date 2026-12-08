"""A/B export: the single-axis rule. A control (the main config) plus variants that each differ from it in exactly ONE axis.

Why: `studio/variants.py` makes mixed variants (1-3 axes at once); if one wins you cannot tell why. This module builds one variant per axis, each with a
stated hypothesis, optionally runs every file through the gates, and writes a zip to upload to a network:
  control.html, <axis>.html ..., manifest.json (axis, hypothesis, config diff, sha256, gate result, skipped axes), README.md.
Limit: traffic split, statistical power and result analysis are the network's / the user's job; this package only provides comparable files."""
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
    """[{id, axis, hypothesis, diff, config}] — first element is 'control'. Locked axes or those that do not change/invalidate config are skipped."""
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
        for _ in range(40):                                    # axis sometimes produces same value or breaks rule: retry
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
    """Writes zip and returns manifest dictionary. If `browser` (playwright) is provided, every file goes through all gates."""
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


def export_run_zip(run_dir: Path) -> bytes:
    """The A/B package of a run's main variant, with the brief's brand rules, locked axes and language."""
    import tempfile

    from .brief import Brief, locked_axes, pack_locked_axes

    manifest = json.loads((run_dir / "manifest.json").read_text())
    brief = Brief.model_validate(manifest["brief"])
    base = json.loads((run_dir / "variants" / "v00.config.json").read_text())
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / "ab.zip"
        export_ab(base, out, brand_rules=brief.brand_rules, lock=locked_axes(brief) | pack_locked_axes(brief), language=brief.language)
        return out.read_bytes()


def main():
    import argparse
    ap = argparse.ArgumentParser(description="Build a single-axis A/B package (zip) from a run's main config.")
    ap.add_argument("run", help="runs/<run> folder (contains manifest.json + brief.json)")
    ap.add_argument("--axes", nargs="*", help=f"axes to include (default: all) {AXES}")
    ap.add_argument("--check", action="store_true", help="run every file through the gates (needs Chrome)")
    ap.add_argument("--out", help="zip path (default: <run>/ab_package.zip)")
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

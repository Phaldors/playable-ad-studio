"""Template run: a playable template plus a variant matrix, no brief and no LLM.

The user picks a template (module), sets a few base fields (title, CTA, hook, palette, language, store URL) and lists the values to try on some axes
(for example 3 hooks x 2 CTAs x 3 palettes). Every combination becomes a variant: it is validated, rendered and put through the same gates as a
brief-based run, and the run is written in the same `manifest.json` shape, so the Studio, A/B compare, export and decision log work unchanged.

Spec (a plain dict, also the JSON body of the API):
    {"module": "match3",
     "base": {"title": "Gem Rush", "cta": "PLAY FREE", "hook": "...", "win": "...", "language": "en", "store_url": "", "theme": {...},
              "style": "polished", "scene": "candy", "character": "none", "sound": true, "asset_pack": ""},
     "matrix": {"hook": [...], "cta": [...], "palette": [0, 2, {theme}], "style": [...], "scene": [...], "character": [...], "difficulty": [0.7, 1.3]},
     "limit": 30, "seed": 1}
A matrix value of "auto" means the built-in pool for that axis (hooks and CTAs for the module and language, the six palettes, three difficulty scales).
The base config is always `v00`. When the number of combinations is over the limit, a seeded sample is taken, so the same spec gives the same variants.
"""
from __future__ import annotations

import copy
import hashlib
import itertools
import json
import os
import random
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable

from . import variants as V
from .brief import Brief
from .config import MODULES, validate_config
from .example import EXAMPLES
from .registry import BUILTIN_INFO
from .render import render_html

ROOT = Path(__file__).resolve().parent.parent
MAX_TEMPLATE_VARIANTS = 30
MATRIX_AXES = ["hook", "cta", "palette", "style", "scene", "character", "difficulty"]
STYLES = ["polished", "chunky", "jelly"]
SCENES = ["none", "candy", "space", "forest", "ocean", "desert", "castle", "city"]
CHARACTERS = ["none", "blob", "cat", "bear", "fox", "robot", "alien", "knight"]
BASE_KEYS = {"title", "cta", "hook", "win", "language", "store_url", "theme", "style", "scene", "character", "sound", "asset_pack"}


class SpecError(ValueError):
    """The spec is not usable; the message says what to fix."""


class _Pick:
    """A stand-in for random.Random whose `choice` returns one fixed value (lets the difficulty axis reuse `variants._apply`)."""
    def __init__(self, value):
        self.value = value

    def choice(self, _seq):
        return self.value


def default_workers(n_variants: int) -> int:
    """Chrome instances to check variants in parallel: bounded by variants, CPU and a fixed cap (each Chrome is heavy)."""
    return max(1, min(n_variants, (os.cpu_count() or 2) // 2, 6))


def pools(module: str, language: str = "en") -> dict:
    """The built-in value pool of every matrix axis for a module and language (what "auto" expands to)."""
    lang = language if language in V.LANGUAGES else "en"
    return {"hook": list(V._hooks(module, lang) or []), "cta": list(V._ctas(lang)), "palette": list(range(len(V.PALETTES))),
            "style": list(STYLES), "scene": list(SCENES), "character": list(CHARACTERS), "difficulty": list(V.DIFFICULTY_SCALES)}


def normalise_spec(raw: dict) -> dict:
    """Checks the spec and returns a clean copy with defaults filled in. Raises SpecError with a short, fixable message."""
    if not isinstance(raw, dict):
        raise SpecError("the spec must be an object")
    module = str(raw.get("module") or "")
    if module not in MODULES or module not in EXAMPLES:
        from .config import reload_if_changed
        reload_if_changed()                                  # newly added module appears without restarting the server
    if module not in MODULES or module not in EXAMPLES:
        raise SpecError(f"unknown template '{module}'")
    base = raw.get("base") or {}
    if not isinstance(base, dict) or set(base) - BASE_KEYS:
        raise SpecError("base may only contain: " + ", ".join(sorted(BASE_KEYS)))
    matrix_in = raw.get("matrix") or {}
    if not isinstance(matrix_in, dict) or set(matrix_in) - set(MATRIX_AXES):
        raise SpecError("matrix axes must be among: " + ", ".join(MATRIX_AXES))
    lang = str(base.get("language") or "en")
    if lang not in V.LANGUAGES:
        raise SpecError(f"language must be one of {V.LANGUAGES}")
    pool = pools(module, lang)
    matrix = {}
    for ax, vals in matrix_in.items():
        vals = list(pool[ax]) if vals == "auto" else vals
        if not isinstance(vals, list) or len(vals) > 12:
            raise SpecError(f"matrix.{ax} must be a list of at most 12 values (or \"auto\")")
        if ax == "difficulty" and not all(isinstance(x, (int, float)) and 0.3 <= x <= 3 for x in vals):
            raise SpecError("difficulty values are scales between 0.3 and 3")
        if ax == "palette" and not all((isinstance(x, int) and 0 <= x < len(V.PALETTES)) or isinstance(x, dict) for x in vals):
            raise SpecError("palette values are palette numbers or complete theme objects")
        vals = [x for i, x in enumerate(vals) if x not in vals[:i]]       # no duplicates
        if vals:
            matrix[ax] = vals
    limit = raw.get("limit", MAX_TEMPLATE_VARIANTS)
    if not isinstance(limit, int) or not 1 <= limit <= MAX_TEMPLATE_VARIANTS:
        raise SpecError(f"limit must be 1..{MAX_TEMPLATE_VARIANTS}")
    seed = raw.get("seed", 1)
    if not isinstance(seed, int) or not 0 <= seed < 2**31:
        raise SpecError("seed must be a non-negative integer")
    return {"module": module, "base": copy.deepcopy(base), "matrix": matrix, "limit": limit, "seed": seed}


def base_config(spec: dict) -> dict:
    """The example config of the template with the base fields applied (not yet validated)."""
    b = spec["base"]
    cfg = copy.deepcopy(EXAMPLES[spec["module"]])
    t = cfg.setdefault("texts", {})
    for key, tk in (("title", "title"), ("cta", "cta"), ("hook", "hook"), ("win", "win")):
        if b.get(key):
            t[tk] = str(b[key])
    for key in ("language", "store_url", "style", "scene", "character", "sound", "asset_pack"):
        if key in b and b[key] is not None:
            cfg[key] = b[key]
    if b.get("theme"):
        cfg["theme"] = copy.deepcopy(b["theme"])
    return cfg


def _apply_value(cfg: dict, axis: str, value, lang: str) -> None:
    if axis == "hook":
        cfg["texts"]["hook"] = str(value)
    elif axis == "cta":
        cfg["texts"]["cta"] = str(value)
    elif axis == "palette":
        cfg["theme"] = copy.deepcopy(V.PALETTES[value] if isinstance(value, int) else value)
    elif axis in ("style", "scene", "character"):
        cfg[axis] = value
    elif axis == "difficulty":
        ext = V.EXTERNAL.get(cfg["module"])
        if ext and ext.scale:                      # a plug-in game knows which way each of its own params makes a level harder
            ext.scale(cfg, float(value))
        else:
            V._apply(cfg, "difficulty", _Pick(float(value)), lang)


def expand(spec: dict) -> tuple[list[dict], list[dict]]:
    """(variants, skipped). Variants are `{id, axes, diff, config}`, base first as v00; skipped are combinations the config rules reject."""
    lang = spec["base"].get("language") or "en"
    base = base_config(spec)
    cfg0, err = validate_config(base)
    if err:
        raise SpecError("the base settings are not valid: " + "; ".join(err[:3]))
    axes = list(spec["matrix"])
    combos = list(itertools.product(*(spec["matrix"][a] for a in axes))) if axes else []
    rng = random.Random(spec["seed"])
    if len(combos) > spec["limit"] - 1:
        combos = rng.sample(combos, spec["limit"] - 1)
    out = [{"id": "v00", "axes": [], "diff": {}, "config": copy.deepcopy(base)}]
    seen, skipped = {json.dumps(base, sort_keys=True)}, []
    for combo in combos:
        cand = copy.deepcopy(base)
        for ax, val in zip(axes, combo):
            _apply_value(cand, ax, val, lang)
        key = json.dumps(cand, sort_keys=True)
        if key in seen:
            continue
        seen.add(key)
        parsed, errs = validate_config(cand)
        if parsed is None:
            skipped.append({"values": dict(zip(axes, combo)), "errors": errs[:2]})
            continue
        changed = sorted(a for a, v in zip(axes, combo) if json.dumps(_probe(base, a, v, lang), sort_keys=True) != json.dumps(base, sort_keys=True))
        out.append({"id": f"v{len(out):02d}", "axes": changed, "diff": V.diff(base, cand), "config": cand})
    return out, skipped


def _probe(base: dict, axis: str, value, lang: str) -> dict:
    cfg = copy.deepcopy(base)
    _apply_value(cfg, axis, value, lang)
    return cfg


def plan(raw_spec: dict) -> dict:
    """What a spec would produce, without rendering anything: counts and a rough gate time (about 29 s per variant, one after another)."""
    spec = normalise_spec(raw_spec)
    vs, skipped = expand(spec)
    return {"count": len(vs), "skipped": len(skipped), "axes": list(spec["matrix"]), "est_seconds": -(-len(vs) // default_workers(len(vs))) * 29 + 10}


def synth_brief(spec: dict, cfg: dict) -> Brief:
    """The manifest and the Studio expect a brief; a template run has none, so one is made from the template's own description."""
    m = spec["module"]
    label = BUILTIN_INFO[m][0] if m in BUILTIN_INFO else m
    from .registry import menu
    info = next((x for x in menu(MODULES, V.EXTERNAL) if x["id"] == m), None)
    return Brief(game_name=(cfg["texts"].get("title") or m)[:40], genre=(info or {}).get("label_en") or label, audience="general", tone="playful",
                 core_mechanic=(info or {}).get("mechanic") or "Template run: no brief", cta_text=(cfg["texts"].get("cta") or "PLAY FREE")[:20],
                 preferred_module=m, language=cfg.get("language", "en"), store_url=cfg.get("store_url", ""), asset_pack=cfg.get("asset_pack", ""),
                 sound=bool(cfg.get("sound", True)), max_variants=15)


def _slug(spec: dict, title: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", (title or spec["module"]).lower()).strip("-") or "ad"
    return f"{base}-{hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()[:6]}"


def run(raw_spec: dict, out_root: Path | str = ROOT / "runs", *, checker: Callable | None = None, check_variants: bool = True, workers: int = 0, log=print) -> dict:
    """Builds the variants of a spec, renders them, runs the gates and writes the run folder. Returns the manifest (with `out`)."""
    spec = normalise_spec(raw_spec)
    t0 = time.time()
    vs, skipped = expand(spec)
    brief = synth_brief(spec, vs[0]["config"])
    out = Path(out_root) / _slug(spec, vs[0]["config"]["texts"].get("title", ""))
    (out / "variants").mkdir(parents=True, exist_ok=True)

    def go(chk, workers=1):
        paths = []
        for v in vs:                                                   # rendering is cheap: do it first, in order
            cfg, _ = validate_config(v["config"])
            html = render_html(cfg)
            (out / "variants" / f"{v['id']}.html").write_text(html)
            (out / "variants" / f"{v['id']}.config.json").write_text(json.dumps(v["config"], ensure_ascii=False, indent=1))
            if v["id"] == "v00":
                (out / "index.html").write_text(html)
                (out / "config.json").write_text(json.dumps(v["config"], ensure_ascii=False, indent=1))
            paths.append(out / "variants" / f"{v['id']}.html")
        results = [None] * len(vs)
        if check_variants:
            lock = threading.Lock()

            def one(i):
                c = chk(paths[i], spec["module"], [])
                with lock:
                    results[i] = c
                    v = vs[i]
                    log(f"[varyant] {v['id']} {v['axes']} {'✓' if c['ok'] else '✗ ' + ', '.join(c['failed'][:3])}")   # same tags as the brief pipeline, so the loading screen follows it
            if workers <= 1:
                for i in range(len(vs)):
                    one(i)
            else:
                with ThreadPoolExecutor(max_workers=workers) as ex:
                    for f in [ex.submit(one, i) for i in range(len(vs))]:
                        f.result()
        else:
            for v in vs:
                log(f"[varyant] {v['id']} {v['axes']} denetlenmedi")
        rows, base_gates = [], None
        for v, c in zip(vs, results):
            ok, failed = (c["ok"], c["failed"]) if c else (None, [])
            if v["id"] == "v00":
                base_gates = {"ok": ok, "failed": failed}
            rows.append({"id": v["id"], "axes": v["axes"], "diff": v["diff"], "ok": ok, "failed": failed})
        return rows, base_gates

    if checker is None and check_variants:
        from playwright.sync_api import sync_playwright

        from .checks import check_playable
        n = max(1, workers if workers else default_workers(len(vs)))
        local, opened = threading.local(), []

        def real(path, module, brand):                                 # one Playwright + Chrome per worker thread (the sync API is not thread-safe)
            if not hasattr(local, "browser"):
                local.pw = sync_playwright().start()
                local.browser = local.pw.chromium.launch(channel="chrome", headless=True)
                opened.append(local)
            return check_playable(local.browser, path, module, brand)
        try:
            rows, base_gates = go(real, n)
        finally:
            for loc in opened:
                try:
                    loc.browser.close()
                    loc.pw.stop()
                except Exception:
                    pass
    else:
        rows, base_gates = go(checker, max(1, workers))
    status = "gates_failed" if (check_variants and base_gates and base_gates["ok"] is False) else "ok"
    manifest = {"status": status, "template_run": True, "spec": spec, "brief": brief.model_dump(), "model": None, "module": spec["module"], "module_reason": "template run",
                "config": vs[0]["config"], "attempts": [], "gates": base_gates or {"ok": None, "failed": []}, "variants": rows, "skipped": skipped, "seed": spec["seed"],
                "sec": round(time.time() - t0, 1), "timing": {}, "tokens": 0, "errors": [] if status == "ok" else ["the base variant failed the gates"]}
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1))
    (out / "brief.json").write_text(brief.model_dump_json(indent=1))
    manifest["out"] = str(out)
    return manifest


def main():
    import argparse

    ap = argparse.ArgumentParser(description="Template run: a template plus a variant matrix, no brief and no model. Prints `Rapor: <run>/report.md` for the job queue.")
    ap.add_argument("spec", help="spec JSON file (see the module docstring)")
    ap.add_argument("--out", default=str(ROOT / "runs"))
    ap.add_argument("--no-gates", action="store_true", help="render only; variants are recorded as not checked")
    ap.add_argument("--workers", type=int, default=0, help="Chrome instances for the gate checks (0 = automatic, 1 = one after another)")
    a = ap.parse_args()
    try:
        m = run(json.loads(Path(a.spec).read_text()), a.out, check_variants=not a.no_gates, workers=a.workers)
    except SpecError as e:
        raise SystemExit(f"Spec error: {e}") from None
    out = Path(m["out"])
    from .pipeline import build_report
    (out / "report.md").write_text(build_report(out, "en"), encoding="utf-8")
    ok = sum(1 for v in m["variants"] if v["ok"])
    print(f"\nStatus: {m['status']}  template: {m['module']}  time: {m['sec']} s  variants: {len(m['variants'])} made, {ok} passed the gates" + ("" if not m["skipped"] else f", {len(m['skipped'])} skipped"))
    print(f"Rapor: {out}/report.md")


if __name__ == "__main__":
    main()

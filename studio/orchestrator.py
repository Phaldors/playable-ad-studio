"""LangGraph orchestrator: brief -> module -> config (repair with validation feedback) -> render -> gates -> variants -> output.

One orchestrator + deterministic tools. The LLM does only two things (module choice, writing the config); validation, contrast advice, rendering,
gates and variant derivation are code. Output: index.html, config.json, variants/, manifest.json under runs/<game>-<digest>/.

Usage:  python -m studio.orchestrator examples/gem_crush.json [--model gemma4:26b] [--variants 6] [--no-variant-checks]"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import time
from pathlib import Path
from typing import Callable, TypedDict

from langgraph.graph import END, START, StateGraph

from .brief import Brief, locked_axes, pack_locked_axes
from .config import validate_config
from .render import render_html
from .tools import auto_fix_theme, contrast_feedback
from .variants import make_variants

ROOT = Path(__file__).resolve().parent.parent


class State(TypedDict, total=False):
    module: str
    reason: str
    history: list  # [(previous response, feedback)]
    attempts: list  # [{ok, errors, sec, tokens}]
    cfg: dict | None
    errors: list
    gates: dict
    variants: list
    timing: dict  # {node: total seconds} (draft can be called multiple times, summed up)
    status: str  # ok | module_failed | config_failed | gates_failed


def _slug(brief: Brief) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", brief.game_name.lower()).strip("-") or "ad"
    new = {"language", "brand_theme", "store_url"}                       # later added fields: exclude from summary if default (to keep old run names unchanged)
    skip = {k for k in new if getattr(brief, k) == Brief.model_fields[k].default}
    return f"{base}-{hashlib.sha256(brief.model_dump_json(exclude=skip).encode()).hexdigest()[:6]}"


def validate_draft(brief: Brief, module: str, raw: dict):
    """Validates draft config: schema + pre-render rules + orchestrator rules (CTA and game name must match brief).
    (cfg | None, errors). Contrast tool suggestions are NOT here, they are added by the caller (so spike 005 can separate two conditions)."""
    raw = dict(raw)
    raw["seed"], raw["module"] = 1, module
    for k, pref in (("style", brief.preferred_style), ("scene", brief.preferred_scene), ("font", brief.preferred_font), ("character", brief.preferred_character)):
        if pref:
            raw[k] = pref           # customer preference overrides LLM selection
    raw["sound"] = brief.sound
    raw["language"] = brief.language
    raw["store_url"] = brief.store_url
    if brief.brand_theme:                              # brand colors overwrite LLM theme (contrast still guaranteed with auto_fix_theme)
        raw["theme"], _ = auto_fix_theme(dict(brief.brand_theme))
    if raw.get("module") == "match3" and raw.get("music", "auto") == "auto":
        raw["music"] = "royal_harp"
    if brief.asset_pack:                               # artist pack: connects to config; if character visual exists, character becomes 'pack'
        from . import assets as _assets
        raw["asset_pack"], raw["asset_sha"] = brief.asset_pack, _assets.pack_sha(brief.asset_pack)
        if _assets.summary(brief.asset_pack)["images"].get("character"):
            raw["character"] = "pack"
    raw.setdefault("difficulty", [])
    cfg, errors = validate_config(raw, brief.brand_rules)
    if cfg is not None:
        if cfg.texts.cta != brief.cta_text:
            errors.append(f"texts.cta must be exactly {brief.cta_text!r}")
        if cfg.texts.title != brief.game_name:
            errors.append(f"texts.title must be exactly {brief.game_name!r}")
        if errors:
            cfg = None
    return cfg, errors


def apply_autofix(brief: Brief, raw: dict) -> list[str]:
    """Deterministic fixes (instead of feedback loop to LLM): title/CTA text must match brief exactly, theme contrast. Returns what was done."""
    fixes = []
    texts = raw.get("texts")
    if isinstance(texts, dict):
        if texts.get("title") != brief.game_name:
            texts["title"] = brief.game_name; fixes.append("texts.title set from brief")
        if texts.get("cta") != brief.cta_text:
            texts["cta"] = brief.cta_text; fixes.append("texts.cta set from brief")
    if not brief.preferred_font and isinstance(texts, dict):    # if text characters are missing in selected font (e.g. Turkish ğ ş İ), switch to embedded font that covers characters
        from .config import font_charset
        need = {ord(ch) for v in texts.values() if isinstance(v, str) for ch in v if ord(ch) >= 0x20}
        cur = raw.get("font", "rounded")
        try:
            if need - font_charset(cur):
                for f in ("rounded", "chunky", "fantasy", "comic", "scifi"):
                    if not need - font_charset(f):
                        raw["font"] = f; fixes.append(f"font {cur} -> {f} (text letters)"); break
        except KeyError:
            pass
    if isinstance(raw.get("theme"), dict):
        raw["theme"], tf = auto_fix_theme(raw["theme"])
        fixes += ["theme." + f for f in tf]
    return fixes


def retry_cta_colors(cfg: dict, brand, html_path, checker, log):
    """If G6 (CTA/environmental contrast) fails, it darkens/lightens/converts the CTA background tone to black-white and re-checks. Returns the first successful one (config dict), otherwise None."""
    from .tools import _mix
    th = cfg.get("theme") or {}
    base = th.get("cta_bg")
    if not isinstance(base, str):
        return None
    cands = [_mix(base, "#000000", 0.38), _mix(base, "#ffffff", 0.5), "#111111", "#ffffff", th.get("accent") or "#222222"]
    tried = {base.lower()}
    for cand in cands:
        if not isinstance(cand, str) or cand.lower() in tried:
            continue
        tried.add(cand.lower())
        t2, _ = auto_fix_theme({**th, "cta_bg": cand})
        c2 = {**cfg, "theme": t2}
        v, errs = validate_config({**c2, "seed": 1}, brand)
        if v is None:
            continue
        html_path.write_text(render_html(v))
        r = checker(html_path, v.module, brand)
        if r["ok"]:
            log(f"[gates] auto-fix CTA colors: cta_bg {base} -> {t2['cta_bg']}, cta_fg -> {t2['cta_fg']}")
            return c2
    return None


def build_graph(brief: Brief, llm, out: Path, checker: Callable, *, max_repairs: int = 2, check_variants: bool = True, log=print):
    brand = brief.brand_rules

    def pick_module(state: State) -> State:
        if brief.preferred_module:
            log(f"[modül] {brief.preferred_module} (müşteri tercihi)")
            return {"module": brief.preferred_module, "reason": "client choice", "history": [], "attempts": []}
        r = llm.pick_module(brief)
        log(f"[modül] {r['module']} ({r['sec']} sn): {r.get('reason', '')}")
        if not r["module"]:
            return {"status": "module_failed", "errors": ["module could not be chosen"]}
        return {"module": r["module"], "reason": r.get("reason", ""), "history": [], "attempts": []}

    def draft(state: State) -> State:
        rag_ctx = ""
        if not state["history"]:
            try:
                import inspect
                if "rag_context" in inspect.signature(llm.draft_config).parameters:
                    from . import rag as _rag
                    q = f"{brief.game_name} {brief.genre} {brief.tone} {brief.visual_style} {state['module']}"
                    hits = _rag.retrieve_winners(q, out.parent, top_k=3)
                    if hits:
                        rag_ctx = _rag.format_rag_context(hits)
                        log(f"[rag] retrieved {len(hits)} winning creative(s) (top sim={hits[0]['score']})")
            except Exception:  # noqa: BLE001
                rag_ctx = ""
        r = llm.draft_config(brief, state["module"], state["history"], rag_context=rag_ctx) if rag_ctx else llm.draft_config(brief, state["module"], state["history"])
        raw = r.get("raw")
        if raw is None:
            cfg, errors = None, [f"could not parse JSON: {r.get('parse_error', '')}"]
        elif not isinstance(raw, dict):                  # not a root object (list, text, number...): crash, send to repair turn
            cfg, errors = None, [f"the JSON root must be an object, got {type(raw).__name__}"]
        else:
            fixes = apply_autofix(brief, raw)
            if fixes:
                log("[config] auto-fix: " + "; ".join(fixes))
            cfg, errors = validate_draft(brief, state["module"], raw)
            if cfg is None:
                errors = errors + contrast_feedback(raw.get("theme"))  # tool: measured contrast + correction suggestion
        attempts = state["attempts"] + [{"ok": cfg is not None, "errors": errors, "sec": r["sec"], "tokens": r["tokens"]}]
        log(f"[config] deneme {len(attempts)}: {'geçerli' if cfg else 'reddedildi: ' + '; '.join(errors[:3])}")
        history = state["history"]
        if cfg is None:
            feedback = "The JSON was rejected:\n- " + "\n- ".join(errors[:8]) + "\nReturn the corrected complete JSON object only."
            history = history + [(r["text"], feedback)]
        return {"attempts": attempts, "history": history, "errors": errors, "cfg": cfg.model_dump() if cfg else None}

    def after_draft(state: State) -> str:
        if state["cfg"]:
            return "render_check"
        return "draft" if len(state["attempts"]) <= max_repairs else "give_up"

    def give_up(state: State) -> State:
        return {"status": "config_failed"}

    def render_check(state: State) -> State:
        cfg, _ = validate_config({**state["cfg"], "seed": 1}, brand)
        out.mkdir(parents=True, exist_ok=True)
        html_path = out / "index.html"
        html_path.write_text(render_html(cfg))
        (out / "config.json").write_text(json.dumps(state["cfg"], ensure_ascii=False, indent=1))
        c = checker(html_path, cfg.module, brand)
        if not c["ok"] and c["failed"] and all(k.startswith("G6_kontrast") for k in c["failed"]):
            # CTA button does not contrast enough with scene/background (measured contrast): try tone changes (no feedback loop to LLM, deterministic)
            fixed = retry_cta_colors(state["cfg"], brand, html_path, checker, log)
            if fixed is not None:
                state = {**state, "cfg": fixed}
                cfg, _ = validate_config({**fixed, "seed": 1}, brand)
                html_path.write_text(render_html(cfg))
                (out / "config.json").write_text(json.dumps(fixed, ensure_ascii=False, indent=1))
                c = {"ok": True, "failed": []}
        log(f"[kapılar] {'G1-G17 tamam' if c['ok'] else 'kalan: ' + ', '.join(c['failed'][:5])}")
        return {"gates": {"ok": c["ok"], "failed": c["failed"]}, "status": "ok" if c["ok"] else "gates_failed", **({"cfg": state["cfg"]} if c["ok"] else {})}

    def after_render(state: State) -> str:
        return "variants" if state["status"] == "ok" else "end"

    def variants(state: State) -> State:
        vs = make_variants(state["cfg"], brief.max_variants, seed=1, brand_rules=brand, lock=locked_axes(brief) | pack_locked_axes(brief), language=brief.language)
        (out / "variants").mkdir(exist_ok=True)
        rows = []
        for v in vs:
            cfg, _ = validate_config(v["config"], brand)
            path = out / "variants" / f"{v['id']}.html"
            path.write_text(render_html(cfg))
            (out / "variants" / f"{v['id']}.config.json").write_text(json.dumps(v["config"], ensure_ascii=False, indent=1))
            ok, failed = None, []
            if check_variants:
                c = checker(path, cfg.module, brand)
                ok, failed = c["ok"], c["failed"]
            rows.append({"id": v["id"], "axes": v["axes"], "diff": v["diff"], "ok": ok, "failed": failed})
            log(f"[varyant] {v['id']} {v['axes']} {'✓' if ok else ('✗ ' + ', '.join(failed[:3]) if ok is False else 'denetlenmedi')}")
        return {"variants": rows}

    g = StateGraph(State)
    def timed(name, fn):                                  # stage durations: manifest.timing (which stage is slow, which is LLM)
        def wrapped(state):
            t0 = time.time()
            r = fn(state) or {}
            d = dict(state.get("timing") or {})
            d[name] = round(d.get(name, 0) + time.time() - t0, 2)
            return {**r, "timing": d}
        return wrapped

    for name, fn in [("pick_module", pick_module), ("draft", draft), ("give_up", give_up), ("render_check", render_check), ("variants", variants)]:
        g.add_node(name, timed(name, fn))
    g.add_edge(START, "pick_module")
    g.add_conditional_edges("pick_module", lambda s: "end" if s.get("status") == "module_failed" else "draft", {"draft": "draft", "end": END})
    g.add_conditional_edges("draft", after_draft, {"render_check": "render_check", "draft": "draft", "give_up": "give_up"})
    g.add_edge("give_up", END)
    g.add_conditional_edges("render_check", after_render, {"variants": "variants", "end": END})
    g.add_edge("variants", END)
    return g.compile()


def run(brief: Brief, llm, out_root: Path | str = ROOT / "runs", *, checker: Callable | None = None, max_repairs: int = 2,
        check_variants: bool = True, model_name: str = "?", log=print) -> dict:
    out = Path(out_root) / _slug(brief)
    t0 = time.time()

    def go(chk):
        graph = build_graph(brief, llm, out, chk, max_repairs=max_repairs, check_variants=check_variants, log=log)
        return graph.invoke({})

    if checker is None:
        from playwright.sync_api import sync_playwright

        from .checks import check_playable
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", headless=True)
            try:
                final = go(lambda path, module, brand: check_playable(browser, path, module, brand))
            finally:
                browser.close()
    else:
        final = go(checker)
    out.mkdir(parents=True, exist_ok=True)
    manifest = {
        "status": final.get("status"), "brief": brief.model_dump(), "model": model_name, "module": final.get("module"),
        "module_reason": final.get("reason"), "config": final.get("cfg"), "attempts": final.get("attempts", []),
        "gates": final.get("gates"), "variants": final.get("variants", []), "seed": 1, "sec": round(time.time() - t0, 1),
        "timing": final.get("timing", {}), "tokens": sum(a.get("tokens", 0) for a in final.get("attempts", [])),
        "errors": final.get("errors") if final.get("status") != "ok" else [],
    }
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1))
    (out / "brief.json").write_text(brief.model_dump_json(indent=1))
    manifest["out"] = str(out)
    return manifest


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("brief", help="brief JSON file (schema in studio/brief.py)")
    ap.add_argument("--model", default="gemma4:26b")
    ap.add_argument("--variants", type=int, help="overrides max_variants from the brief (1-15)")
    ap.add_argument("--repairs", type=int, default=2)
    ap.add_argument("--no-variant-checks", action="store_true", help="do not run the variants through the gates (faster)")
    ap.add_argument("--out", default=str(ROOT / "runs"))
    a = ap.parse_args()
    data = json.loads(Path(a.brief).read_text())
    if a.variants:
        data["max_variants"] = a.variants
    from .llm import OllamaLLM
    m = run(Brief.model_validate(data), OllamaLLM(a.model), a.out, max_repairs=a.repairs, check_variants=not a.no_variant_checks, model_name=a.model)
    ok = sum(1 for v in m["variants"] if v["ok"])
    print(f"\nDurum: {m['status']}  modül: {m['module']}  süre: {m['sec']} sn  çıktı: {m['out']}")
    if m["variants"]:
        print(f"Varyant: {len(m['variants'])} üretildi, {ok} kapılardan geçti")


if __name__ == "__main__":
    main()

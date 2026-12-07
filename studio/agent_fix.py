"""Gate-repair agent: reads WHY a variant failed its gates, edits the config, checks again, and stops on a budget.

The loop is observe -> act -> verify, with tools and a hard budget:
  observe  the failed gates and their detail strings (checker output) plus tool output (`contrast_feedback`: the real contrast ratios of the theme)
  act      the LLM answers with a small patch: [{path, value}] on the config (never a rewrite), plus a one-sentence reason
  verify   the patch is applied, the config is validated (schema + brand rules), rendered and run through the same gates again
Guardrails: only whitelisted top-level fields can change (not module, seed, asset pack); at most `max_steps` LLM calls; a patch that changes nothing, or that
makes the failure list longer, is fed back as a rejection; the best config seen is returned, and `status == "fixed"` only if every gate passed.
Every step is recorded in `trace` (what the agent saw, what it changed, what happened), so the behaviour can be audited and measured.

This generalises `orchestrator.retry_cta_colors`, which only knows one failure (G6) and one remedy (shade the CTA). The agent handles any gate whose detail text
points at a config field, and falls back to "gave_up" with the evidence when it cannot.

Usage: python -m studio.agent_fix runs/<run> <variant> [--model gemma4:26b] [--steps 3]   (adds a new variant to the run when the fix works)"""
from __future__ import annotations

import argparse
import copy
import json
import time
from pathlib import Path
from typing import Callable

from .brief import Brief
from .config import validate_config
from .render import render_html
from .tools import contrast_feedback

FROZEN = {"module", "seed", "asset_pack", "asset_sha", "schema_version"}


def set_path(cfg: dict, path: str, value) -> None:
    """cfg['a']['b'][0] = value for 'a.b.0'. Raises KeyError/IndexError/ValueError when the path does not exist (the agent may not invent fields)."""
    parts = path.split(".")
    if not parts or parts[0] in FROZEN:
        raise ValueError(f"field '{parts[0] if parts else path}' cannot be changed")
    cur = cfg
    for p in parts[:-1]:
        cur = cur[int(p)] if isinstance(cur, list) else cur[p]
    last = parts[-1]
    if isinstance(cur, list):
        cur[int(last)] = value
    elif isinstance(cur, dict) and last in cur:
        cur[last] = value
    else:
        raise KeyError(f"no field '{path}' in the config")


def apply_patch(cfg: dict, patch: list[dict]) -> tuple[dict | None, list[str]]:
    out, errs = copy.deepcopy(cfg), []
    for op in patch or []:
        try:
            value = json.loads(op["value_json"]) if "value_json" in op else op["value"]
            set_path(out, str(op["path"]), value)
        except (KeyError, IndexError, ValueError, TypeError) as e:
            errs.append(f"{op.get('path', '?')}: {e}")
    return (None, errs) if errs else (out, [])


def observe(cfg: dict, result: dict) -> dict:
    """What the agent is shown: failed gates with their detail text, and tool output for theme contrast."""
    obs = {"failed_gates": {g: str((result.get("details") or {}).get(g))[:300] for g in result["failed"]}}
    th = cfg.get("theme")
    if isinstance(th, dict):
        tips = contrast_feedback(th)
        if tips:
            obs["tool_contrast_feedback"] = tips[:6]
    return obs


def repair(cfg: dict, brand_rules, llm, checker: Callable, work_dir: Path | str, *, brief: Brief | None = None, max_steps: int = 3, log=print) -> dict:
    """cfg: a config dict. checker(path, module, brand_rules) -> {ok, failed, details}. Returns {status, config, trace, steps, sec}."""
    work = Path(work_dir)
    work.mkdir(parents=True, exist_ok=True)
    t0 = time.time()

    def evaluate(raw: dict, tag: str):
        v, errs = validate_config(raw, brand_rules)
        if v is None:
            return None, {"ok": False, "failed": ["config_invalid"], "details": {"config_invalid": "; ".join(errs[:4])}}
        p = work / f"{tag}.html"
        p.write_text(render_html(v))
        return v, checker(p, v.module, brand_rules)

    cur = copy.deepcopy(cfg)
    v0, res = evaluate(cur, "step0")
    trace = [{"step": 0, "failed": res["failed"]}]
    if res["ok"]:
        return {"status": "already_ok", "config": v0.model_dump(), "trace": trace, "steps": 0, "sec": round(time.time() - t0, 1)}
    best = {"cfg": cur, "failed": list(res["failed"])}
    history: list[tuple[str, str]] = []
    module = cur.get("module")
    for step in range(1, max_steps + 1):
        obs = observe(cur, res)
        r = llm.fix_config(brief, module, cur, obs, history)
        entry = {"step": step, "saw": obs, "explanation": r.get("explanation", ""), "patch": r.get("patch")}
        if r.get("patch") is None:
            entry["outcome"] = "unparseable"
            trace.append(entry)
            history.append((r.get("text", ""), "Return valid JSON {explanation, patch:[{path, value_json}]} only."))
            continue
        new, errs = apply_patch(cur, r["patch"])
        if new is None:
            entry["outcome"] = "rejected: " + "; ".join(errs[:3])
            trace.append(entry)
            history.append((r["text"], "The patch was rejected: " + "; ".join(errs[:3]) + ". Use only paths that exist in the current config."))
            continue
        if new == cur:
            entry["outcome"] = "rejected: the patch changes nothing"
            trace.append(entry)
            history.append((r["text"], "The patch changed nothing. The gates still fail. Change a field that causes the failure."))
            continue
        v, res2 = evaluate(new, f"step{step}")
        entry["failed_after"] = res2["failed"]
        if v is None:
            entry["outcome"] = "rejected: " + res2["details"]["config_invalid"]
            history.append((r["text"], "The config was rejected by validation: " + res2["details"]["config_invalid"] + ". Your patch was discarded: the config is still the one shown first. Send ONE patch that contains every change needed together."))
            trace.append(entry)
            continue
        if res2["ok"]:
            entry["outcome"] = "fixed"
            trace.append(entry)
            log(f"[agent_fix] fixed in {step} step(s): {entry['explanation'][:100]}")
            return {"status": "fixed", "config": v.model_dump(), "trace": trace, "steps": step, "sec": round(time.time() - t0, 1)}
        worse = len(res2["failed"]) > len(res["failed"])
        entry["outcome"] = "worse" if worse else "still failing"
        trace.append(entry)
        if len(res2["failed"]) < len(best["failed"]):
            best = {"cfg": new, "failed": list(res2["failed"])}
        if not worse:
            cur, res = new, res2             # progress is kept; a worse result is discarded and the agent retries from the last good state
        history.append((r["text"], f"After your patch these gates fail: {res2['failed']} (details: {observe(new, res2)['failed_gates']}). "
                        + ("This is worse than before: your patch was discarded. " if worse else "") + "Return the next patch."))
    log(f"[agent_fix] gave up after {max_steps} step(s); best remaining failures: {best['failed']}")
    return {"status": "gave_up", "config": best["cfg"], "trace": trace, "steps": max_steps, "remaining": best["failed"], "sec": round(time.time() - t0, 1)}


def fix_variant(run_dir: Path | str, vid: str, llm, checker: Callable, *, max_steps: int = 3, log=print) -> dict:
    """Runs the agent on one variant of a run; on success adds the fixed config as a NEW variant (parent, axes ['agent_fix']) and always appends the trace
    to runs/<run>/agent_fix.jsonl."""
    run_dir = Path(run_dir)
    man = json.loads((run_dir / "manifest.json").read_text())
    brief = Brief.model_validate(man["brief"])
    cfg = json.loads((run_dir / "variants" / f"{vid}.config.json").read_text())
    out = repair(cfg, brief.brand_rules, llm, checker, run_dir / "agent_fix" / vid, brief=brief, max_steps=max_steps, log=log)
    new_id = None
    if out["status"] == "fixed":
        from .revise import _next_id
        from .variants import diff
        new_id = _next_id(man["variants"])
        v, _ = validate_config(out["config"], brief.brand_rules)
        (run_dir / "variants" / f"{new_id}.html").write_text(render_html(v))
        (run_dir / "variants" / f"{new_id}.config.json").write_text(json.dumps(out["config"], ensure_ascii=False, indent=1))
        man["variants"].append({"id": new_id, "axes": ["agent_fix"], "diff": diff(cfg, out["config"]), "ok": True, "failed": [], "parent": vid,
                                "explanation": out["trace"][-1].get("explanation", "")})
        (run_dir / "manifest.json").write_text(json.dumps(man, indent=1, ensure_ascii=False))
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "variant": vid, "new_variant": new_id, "status": out["status"], "steps": out["steps"], "sec": out["sec"], "trace": out["trace"]}
    with (run_dir / "agent_fix.jsonl").open("a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("variant")
    ap.add_argument("--model", default="gemma4:26b")
    ap.add_argument("--steps", type=int, default=3)
    a = ap.parse_args()
    from playwright.sync_api import sync_playwright

    from .checks import check_playable
    from .llm import OllamaLLM
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        try:
            rec = fix_variant(a.run, a.variant, OllamaLLM(a.model), lambda p, m, b: check_playable(browser, p, m, b), max_steps=a.steps)
        finally:
            browser.close()
    print(json.dumps({k: rec[k] for k in ("variant", "new_variant", "status", "steps", "sec")}, ensure_ascii=False))


if __name__ == "__main__":
    main()

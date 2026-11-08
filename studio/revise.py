"""M4 revision loop: the human's "Revise" decision + request goes back to the orchestrator.

The review UI writes decisions to runs/<run>/decisions.jsonl. This module reads the unprocessed revision requests (decision == "revize" with a non-empty request text)
and for each one: the LLM applies the request to the current config (module fixed) -> validation + repair (same rules as the orchestrator, at most 2 repairs)
-> render -> gates G1-G17 -> if they pass it is added to the run as a NEW variant (manifest: parent, request, round). Failed/unsupported requests produce no new variant;
they are written with their reason to runs/<run>/revisions.jsonl. A (variant, decision time) pair is processed only once.
Limits: the revision chain is at most 3 rounds deep (PLAN: at most 3 revisions). The LLM may change config fields only; a request for a new game type, art or rules is recorded as "unsupported".

Usage: python -m studio.revise runs/<game>-<digest> [--model gemma4:26b] [--no-checks] [--no-prepare]"""
from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path
from typing import Callable

from .brief import Brief
from .config import validate_config
from .orchestrator import apply_autofix, retry_cta_colors, validate_draft
from .render import render_html
from .tools import contrast_feedback
from .variants import diff

MAX_ROUNDS = 3


def _read_jsonl(p: Path) -> list[dict]:
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []


def pending(run_dir: Path) -> list[dict]:
    """İşlenmemiş revizyon istekleri: her varyantın SON kararı "revize" + istek dolu ve (varyant, karar zamanı) revisions.jsonl'de yok."""
    run_dir = Path(run_dir)
    latest = {}
    for r in _read_jsonl(run_dir / "decisions.jsonl"):
        latest[r["variant"]] = r
    done = {(r["variant"], r["decision_ts"]) for r in _read_jsonl(run_dir / "revisions.jsonl")}
    return [r for r in latest.values() if r["decision"] == "revize" and r.get("revise_request", "").strip() and (r["variant"], r["ts"]) not in done]


def depth(variants: list[dict], vid: str) -> int:
    """Zincir derinliği: orijinal varyant 0, ondan türeyen revizyon 1 ..."""
    by = {v["id"]: v for v in variants}
    d = 0
    while by.get(vid, {}).get("parent"):
        vid = by[vid]["parent"]
        d += 1
    return d


def _next_id(variants: list[dict]) -> str:
    return f"v{max(int(v['id'][1:]) for v in variants) + 1:02d}"


def revise_run(run_dir: Path | str, llm, *, checker: Callable | None = None, max_repairs: int = 2, max_rounds: int = MAX_ROUNDS,
               model_name: str = "?", log=print) -> list[dict]:
    run_dir = Path(run_dir)
    todo = pending(run_dir)
    if not todo:
        return []
    man = json.loads((run_dir / "manifest.json").read_text())
    brief = Brief.model_validate(man["brief"])
    module = man["module"]
    own_browser = None
    if checker is None:
        from playwright.sync_api import sync_playwright

        from .checks import check_playable
        pw = sync_playwright().start()
        browser = pw.chromium.launch(channel="chrome", headless=True)
        own_browser = (pw, browser)
        checker = lambda path, mod, brand: check_playable(browser, path, mod, brand)  # noqa: E731
    results = []
    try:
        for req in todo:
            parent = req["variant"]
            entry = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "variant": parent, "decision_ts": req["ts"], "request": req["revise_request"],
                     "model": model_name, "status": None, "new_variant": None, "explanation": "", "attempts": 0}
            rnd = depth(man["variants"], parent) + 1
            entry["round"] = rnd
            if rnd > max_rounds:
                entry.update(status="round_limit", explanation=f"revision chains are limited to {max_rounds} rounds; this variant is already at round {rnd - 1}")
            else:
                cfg_p = run_dir / "variants" / f"{parent}.config.json"
                current = json.loads(cfg_p.read_text())
                history, final = [], None
                others = {}                     # istek başka bir varyanta atıf yapıyorsa ("v01'deki sesi kullan") o varyantların config'leri modele verilir
                for vid in dict.fromkeys(re.findall(r"\bv\d{2,3}\b", req["revise_request"].lower())):
                    p_ = run_dir / "variants" / f"{vid}.config.json"
                    if vid != parent and p_.exists():
                        others[vid] = json.loads(p_.read_text())
                for attempt in range(1, max_repairs + 2):
                    r = llm.revise_config(brief, module, current, req["revise_request"], history, others=others) if others else llm.revise_config(brief, module, current, req["revise_request"], history)
                    entry["attempts"] = attempt
                    if r.get("feasible") is False:
                        entry.update(status="unsupported", explanation=r.get("explanation", ""))
                        break
                    raw = r.get("raw")
                    if raw is None:
                        cfg, errors = None, [f"could not parse JSON: {r.get('parse_error', '')}"]
                    else:
                        fx = apply_autofix(brief, raw)
                        if fx:
                            log(f"[revision {parent}] auto-fix: " + "; ".join(fx))
                        cfg, errors = validate_draft(brief, module, raw)
                        if cfg is None:
                            errors = errors + contrast_feedback(raw.get("theme"))
                    log(f"[revision {parent}] attempt {attempt}: {'valid' if cfg else 'rejected: ' + '; '.join(errors[:3])}")
                    if cfg is not None:
                        final, entry["explanation"] = cfg, r.get("explanation", "")
                        break
                    history.append((r["text"], "The JSON was rejected:\n- " + "\n- ".join(errors[:8]) + "\nReturn the corrected complete envelope JSON only."))
                else:
                    entry.update(status="config_failed", explanation="; ".join(errors[:3]))
                if entry["status"] is None and final is not None:
                    new_cfg, _ = validate_config({**final.model_dump(), "seed": current.get("seed", 1)}, brief.brand_rules)
                    new_raw = new_cfg.model_dump()
                    cur_cfg, _e = validate_config(current, brief.brand_rules)   # eski config'lerde sonradan eklenen varsayılan alanlar sahte fark sayılmasın
                    d = diff(cur_cfg.model_dump() if cur_cfg else current, new_raw)
                    if not d:
                        entry.update(status="no_change", explanation=entry["explanation"] or "the model changed nothing")
                    else:
                        vid = _next_id(man["variants"])
                        path = run_dir / "variants" / f"{vid}.html"
                        path.write_text(render_html(new_cfg))
                        (run_dir / "variants" / f"{vid}.config.json").write_text(json.dumps(new_raw, ensure_ascii=False, indent=1))
                        c = checker(path, new_cfg.module, brief.brand_rules)
                        if not c["ok"] and c["failed"] and all(f.startswith("G6") for f in c["failed"]):
                            # yalnız CTA kontrastı (G6) kırıldıysa orkestratördeki gibi CTA renklerini yeniden dene (ör. "daha sıcak renkler" isteği yeşil CTA'yı çevreyle karıştırabilir)
                            fixed = retry_cta_colors(new_cfg.model_dump(), brief.brand_rules, path, checker, log)
                            if fixed:
                                new_cfg, _ = validate_config({**fixed, "seed": current.get("seed", 1)}, brief.brand_rules)
                                new_raw = new_cfg.model_dump()
                                d = diff(cur_cfg.model_dump() if cur_cfg else current, new_raw)
                                path.write_text(render_html(new_cfg))
                                (run_dir / "variants" / f"{vid}.config.json").write_text(json.dumps(new_raw, ensure_ascii=False, indent=1))
                                c = checker(path, new_cfg.module, brief.brand_rules)
                        if not c["ok"]:
                            path.unlink()
                            (run_dir / "variants" / f"{vid}.config.json").unlink()
                            entry.update(status="gates_failed", explanation="gates: " + ", ".join(c["failed"][:5]))
                        else:
                            man["variants"].append({"id": vid, "axes": ["revision"], "diff": d, "ok": True, "failed": [], "parent": parent,
                                                    "request": req["revise_request"], "round": rnd, "explanation": entry["explanation"]})
                            entry.update(status="ok", new_variant=vid)
            log(f"[revision {parent}] {entry['status']}" + (f" -> {entry['new_variant']}" if entry["new_variant"] else f": {entry['explanation'][:120]}"))
            with (run_dir / "revisions.jsonl").open("a") as f:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
            results.append(entry)
        (run_dir / "manifest.json").write_text(json.dumps(man, indent=1, ensure_ascii=False))
    finally:
        if own_browser:
            own_browser[1].close()
            own_browser[0].stop()
    return results


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", help="runs/<game>-<digest>")
    ap.add_argument("--model", default="gemma4:26b")
    ap.add_argument("--no-prepare", action="store_true", help="do not prepare review warnings (judge) for the new variants")
    a = ap.parse_args()
    from .llm import OllamaLLM
    res = revise_run(a.run, OllamaLLM(a.model), model_name=a.model)
    if not res:
        print("No pending revision requests (in the review screen choose Revise on a variant, write the request and save).")
        return
    new = [r["new_variant"] for r in res if r["new_variant"]]
    print(f"\n{len(res)} request(s) processed: {len(new)} new variant(s) {new}; "
          f"others: {[(r['variant'], r['status']) for r in res if not r['new_variant']]}")
    if new and not a.no_prepare:
        from .review_prep import prepare
        prepare(Path(a.run), judge=True, only=set(new))


if __name__ == "__main__":
    main()

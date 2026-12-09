"""Read side of the runs folder for the server: one run's view, the run list, approved variants, exported decisions."""
import hashlib
import json
from datetime import datetime

from studio import difficulty
from studio.ledger import latest_decisions, pending_revisions, read_jsonl

APPROVED = {"kabul", "onay"}   # the review page writes "kabul"; the Project Studio / A/B pick writes "onay"


def run_view(d, rid):
    man = json.loads((d / "manifest.json").read_text())
    review_path = d / "review" / "review.json"
    review = json.loads(review_path.read_text()) if review_path.exists() else None
    reviewed = {v["id"]: v for v in (review or {}).get("variants", [])}
    decisions = latest_decisions(d)
    revisions = read_jsonl(d / "revisions.jsonl")
    variants = []
    for v in man.get("variants", []):
        config_path = d / "variants" / f"{v['id']}.config.json"
        config = json.loads(config_path.read_text()) if config_path.exists() else {}
        variants.append({**v, "texts": config.get("texts", {}), "theme": config.get("theme", {}), "review": reviewed.get(v["id"]),
                         "decision": decisions.get(v["id"]), "revisions": [r for r in revisions if r["variant"] == v["id"]],
                         "measurable": config.get("module") in difficulty.GAMES, "difficulty": difficulty.saved(d, v["id"], config)})
    return {"id": rid, "status": man.get("status"), "brief": man.get("brief"), "module": man.get("module"), "model": man.get("model"),
            "module_reason": man.get("module_reason"), "gates": man.get("gates"), "attempts": len(man.get("attempts", [])), "prepared": review is not None,
            "pending_revisions": len(pending_revisions(d)), "judge_model": (review or {}).get("judge_model"), "variants": variants,
            "has_index": (d / "index.html").exists(), "gates_failed": ((man.get("gates") or {}).get("failed") or [])[:6]}


def _newest_change(d):
    manifest = d / "manifest.json"
    return (manifest if manifest.exists() else d).stat().st_mtime


def run_list(runs):
    """One summary per run folder, newest first."""
    if not runs.exists():
        return []
    out = []
    for d in sorted((x for x in runs.iterdir() if x.is_dir()), key=_newest_change, reverse=True):
        manifest = d / "manifest.json"
        if not manifest.exists():
            continue
        man = json.loads(manifest.read_text())
        config = man.get("config") or {}
        variants = man.get("variants", [])
        out.append({"id": d.name, "game": (man.get("brief") or {}).get("game_name"), "status": man.get("status"), "variants": len(variants),
                    "module": man.get("module"), "style": config.get("style"), "scene": config.get("scene"), "font": config.get("font"),
                    "character": config.get("character"), "passed": sum(1 for v in variants if v.get("ok")), "sec": man.get("sec"),
                    "mtime": int(manifest.stat().st_mtime), "decided": len(latest_decisions(d)), "pending": len(pending_revisions(d)),
                    "prepared": (d / "review" / "review.json").exists()})
    return out


def approved_variants(d, valid_id):
    """The approved variants of a run with their HTML and last gate result, for the batch export."""
    ids = [v for v, r in latest_decisions(d).items() if r["decision"] in APPROVED]
    try:
        gates = {v["id"]: v.get("ok") for v in json.loads((d / "manifest.json").read_text(encoding="utf-8")).get("variants", [])}
    except (OSError, ValueError):
        gates = {}
    items = []
    for vid in sorted(ids):
        page = d / "variants" / f"{vid}.html"
        if valid_id.match(vid) and page.exists():
            items.append({"id": vid, "html": page.read_text(encoding="utf-8", errors="replace"), "gates_ok": gates.get(vid)})
    return items


def decision_row(d, request):
    """The record for one review decision, including the warnings that were on screen when the person decided."""
    variant = request["variant"]
    shown = next(x for x in run_view(d, request["run"])["variants"] if x["id"] == variant)
    review = shown.get("review") or {}
    judge = review.get("judge") or {}
    config_bytes = (d / "variants" / f"{variant}.config.json").read_bytes()
    return {"ts": datetime.now().isoformat(timespec="seconds"), "run": request["run"], "variant": variant, "decision": request["decision"],
            "note": str(request.get("note", ""))[:1000], "revise_request": str(request.get("revise_request", ""))[:1000],
            "unsure": bool(request.get("unsure")), "ms": int(request.get("ms", 0)), "texts": shown["texts"],
            "config_sha": hashlib.sha256(config_bytes).hexdigest()[:16],
            "warnings_shown": {"brand_hits": review.get("brand_hits", []), "hook_match": judge.get("hook_match"), "hook_reason": judge.get("reason"),
                               "judge_model": judge.get("model"), "prepared": bool(review)}}


def export_rows(runs):
    rows = []
    for d in sorted(runs.iterdir()) if runs.exists() else []:
        if not (d / "manifest.json").exists():
            continue
        man = json.loads((d / "manifest.json").read_text())
        for vid, r in latest_decisions(d).items():
            rows.append({"run": d.name, "variant": vid, "decision": r["decision"], "note": r.get("note", ""), "revise_request": r.get("revise_request", ""),
                         "unsure": r.get("unsure", False), "texts": r.get("texts"), "module": man.get("module"), "brief": man.get("brief"),
                         "warnings_shown": r.get("warnings_shown"), "config_sha": r.get("config_sha"), "ts": r["ts"]})
    return rows


def agreement(rows):
    """How useful the warnings were: on flagged items, did the person reject or ask for a revision?"""
    def flagged(w):
        return bool(w and (w.get("brand_hits") or (w.get("hook_match") in ("partly", "no"))))

    def not_accepted(subset):
        return sum(r["decision"] != "kabul" for r in subset)

    with_warning = [r for r in rows if flagged(r["warnings_shown"])]
    without = [r for r in rows if not flagged(r["warnings_shown"])]
    return {"n": len(rows), "uyarili": len(with_warning), "uyarili_ve_insan_kabul_etmedi": not_accepted(with_warning),
            "uyarisiz": len(without), "uyarisiz_ve_insan_kabul_etmedi": not_accepted(without)}

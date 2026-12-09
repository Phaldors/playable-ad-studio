"""Every model-dependent part of the studio, scored with one command.

    python -m studio.evals                      # score the recorded answers (seconds, no models, no browser)
    python -m studio.evals --live               # ask the models again for the evaluations that can be re-run (critic, repair), then score
    python -m studio.evals --live repair        # only one
    python -m studio.evals --update-baseline    # accept the current numbers as the reference

Every metric is a share in 0..1 where higher is better. A metric below its reference (experiments/evals/baseline.json) is a regression: exit code 1.
In a live run one case of slack is allowed, because the models are not perfectly repeatable. An evaluation without its data is reported as skipped, never as passed."""
from __future__ import annotations

import argparse
import collections
import json
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "experiments"
OUT = EXP / "evals"
CRITIC_MODEL = "qwen3-vl:8b-instruct"
REPAIR_MODEL = "gemma4:26b"


class Skip(Exception):
    pass


def _load(path: Path):
    if not path.exists():
        raise Skip(f"no recorded answers ({path.relative_to(ROOT) if path.is_relative_to(ROOT) else path})")
    text = path.read_text(encoding="utf-8")
    return [json.loads(x) for x in text.splitlines() if x.strip()] if path.suffix == ".jsonl" else json.loads(text)


def share(hits: int, n: int) -> dict:
    if not n:
        raise Skip("no cases")
    return {"value": round(hits / n, 4), "hits": hits, "n": n}


# ---------------------------------------------------------------- scoring (pure: answers in, metrics out)
def score_critic(rows: list[dict]) -> dict:
    good = [r for r in rows if r["label"]]
    bad = [r for r in rows if not r["label"]]
    return {"good_pictures_accepted": share(sum(r["ok"] is True for r in good), len(good)),
            "wrong_pictures_caught": share(sum(r["ok"] is False for r in bad), len(bad))}


def score_repair(rows: list[dict]) -> dict:
    margin = [r for r in rows if r.get("margin") is not None]
    return {"fixed": share(sum(r["status"] == "fixed" for r in rows), len(rows)),
            "colour_fixed_with_margin": share(sum(r["status"] == "fixed" and r["margin"] for r in margin), len(margin))}


def score_vlm_qa(rows: list[dict]) -> dict:
    flagged = {id(r): r["result"]["verdict"] != "PASS" for r in rows}
    clean = [r for r in rows if r["label"] == "clean"]
    bad = [r for r in rows if r["label"] != "clean"]
    return {"clean_screens_passed": share(sum(not flagged[id(r)] for r in clean), len(clean)),
            "broken_screens_flagged": share(sum(flagged[id(r)] for r in bad), len(bad))}


JUDGE_WORDS = {"yes": "evet", "partly": "kismen", "no": "hayir", "none": "yok", "violation": "var", "unsure": "emin_degil", "accept": "kabul", "revise": "revize", "reject": "ret"}


def score_judge(answers: dict, labels: list[dict]) -> dict:
    """Agreement with the human labels per question, with the share a judge that always gives the most common label would reach."""
    judge = {r["id"]: r["judge"] for r in answers["rows"] if r["judge"]}
    human = {d["id"]: d["answers"] for d in labels}
    ids = sorted(set(human) & set(judge))
    out = {}
    for q in ("hook_clear", "tone_fit", "brand_ok", "mechanic_fit", "verdict"):
        m = share(sum(human[i][q] == JUDGE_WORDS.get(judge[i][q]) for i in ids), len(ids))
        m["always_majority"] = round(collections.Counter(human[i][q] for i in ids).most_common(1)[0][1] / len(ids), 4)
        out[q] = m
    return out


def theme_run_row(flow: dict, manifest: dict, run: str) -> dict | None:
    """One recorded theme-to-ad run (theme_flow.json + manifest.json of the run) as a row. None for a run that never reached the critic."""
    first = {x["tag"]: x["ok"] for x in flow.get("critic", []) if "tag" in x and x.get("round") == 0}
    if not first:
        return None
    later = {x["tag"] for x in flow["critic"] if x.get("round", 0) > 0 and x.get("ok") is True}
    flagged = {x["tag"] for x in flow["critic"] if "needs_a_look" in x}
    return {"run": run, "module": flow.get("module", "cannon_smash"), "theme": flow["theme"], "sprites": len(first),
            "accepted_first_try": sum(v is True for v in first.values()), "accepted_after_redraw": len(later), "flagged": len(flagged),
            "gates_passed": bool(manifest.get("theme_flow", {}).get("passed")), "sec": flow.get("sec")}


def score_theme(rows: list[dict]) -> dict:
    sprites = sum(r["sprites"] for r in rows)
    return {"runs_with_a_passing_variant": share(sum(r["gates_passed"] for r in rows), len(rows)),
            "sprites_accepted_first_try": share(sum(r["accepted_first_try"] for r in rows), sprites),
            "sprites_accepted_in_the_end": share(sum(r["accepted_first_try"] + r["accepted_after_redraw"] for r in rows), sprites)}


def record_theme_runs(runs_dir: Path = ROOT / "runs", names: list[str] | None = None) -> list[dict]:
    """Collect the rows of every theme run under runs/ (or the named ones) into experiments/evals/theme_runs.json."""
    rows = []
    for d in sorted(runs_dir.iterdir()):
        flow, man = d / "theme_flow.json", d / "manifest.json"
        if (names and d.name not in names) or not flow.exists() or not man.exists():
            continue
        row = theme_run_row(json.loads(flow.read_text()), json.loads(man.read_text()), d.name)
        if row:
            rows.append(row)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "theme_runs.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False) + "\n")
    return rows


def score_style(rows: list[dict]) -> dict:
    from .stylemetric import auc
    base = [r["distance"] for r in rows if r["variant"] == "base" and r["distance"] is not None]
    lora = [r["distance"] for r in rows if r["variant"] == "lora" and r["distance"] is not None]
    return {"separates_lora_from_base_auc": {"value": round(auc(base, lora), 4), "n": len(base) + len(lora)}}


# ---------------------------------------------------------------- live runs
def live_critic() -> list[dict]:
    from . import artcritic
    here = EXP / "013-art-critic"
    rows = []
    for c in _load(here / "cases.json"):
        rows.append({**c, **artcritic.judge(CRITIC_MODEL, (here / c["image"]).read_bytes(), c["requirement"])})
    return rows


def live_repair(log=print) -> list[dict]:
    from playwright.sync_api import sync_playwright

    from . import gates
    from .agent_fix import repair
    from .checks import check_playable
    from .config import validate_config
    from .llm import OllamaLLM
    from .render import render_html
    from .repaircases import cases, gate_has_margin, has_margin
    rows = []
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        try:
            for c in cases():
                r = repair(c["config"], c["brand_rules"], OllamaLLM(REPAIR_MODEL), lambda p, m, b: check_playable(browser, p, m, b), Path(tmp) / c["id"], log=lambda *_: None)
                changed = [p for step in r["trace"] if step.get("outcome") == "fixed" for p in (x.get("path") for x in step.get("patch") or [])]
                colour = bool(c["pair"]) or c["kind"] == "gate"
                margin = False if colour else None
                if colour and r["status"] == "fixed":
                    if c["kind"] == "gate":
                        final = Path(tmp) / f"{c['id']}_final.html"
                        final.write_text(render_html(validate_config(r["config"])[0]))
                        margin = gate_has_margin(gates.check_file(browser, final)["details"])
                    else:
                        margin = has_margin(c, r["config"]["theme"])
                rows.append({"id": c["id"], "kind": c["kind"], "status": r["status"], "steps": r["steps"], "sec": r["sec"], "failed_before": r["trace"][0]["failed"],
                             "changed": changed, "margin": margin})
                log(f"  {c['id']}: {r['status']} ({r['steps']} step)")
        finally:
            browser.close()
    return rows


EVALS = {
    # name: (what it measures, recorded answers -> metrics, live run or None)
    "critic": ("art critic on labelled sprites", lambda: score_critic(_load(EXP / "013-art-critic" / "results.json")[CRITIC_MODEL]["rows"]), (live_critic, score_critic)),
    "repair": ("repair agent on planted faults", lambda: score_repair(_load(OUT / "repair_recorded.json")), (live_repair, score_repair)),
    "vlm_qa": ("vision QA on broken screens (frozen run, experiment 012)", lambda: score_vlm_qa(_load(EXP / "012-vlm-qa-accuracy" / "results" / "raw_A.jsonl")), None),
    "judge": ("ad judge against human labels (frozen run, experiment 007)", lambda: score_judge(_load(EXP / "007-golden-set" / "data" / "judge__qwen3-vl_32b-instruct.json"),
                                                                                              _load(EXP / "007-golden-set" / "labels" / "labels.jsonl")), None),
    "theme": ("theme to ad on real runs of the developed games (record with --record-theme)", lambda: score_theme(_load(OUT / "theme_runs.json")), None),
    "style": ("style metric, with and without the LoRA (experiment 010)", lambda: score_style(_load(EXP / "010-flagship-lora" / "results.json")["rows"]), None),
}


def compare(results: dict, baseline: dict) -> list[str]:
    """Regressions: metrics below their reference. Live results get one case of slack."""
    bad = []
    for name, res in results.items():
        for metric, m in (res.get("metrics") or {}).items():
            ref = (baseline.get(name) or {}).get(metric)
            if ref is None:
                continue
            slack = 1 / m["n"] if res.get("live") else 0
            if m["value"] < ref - slack - 1e-9:
                bad.append(f"{name}.{metric}: {m['value']:.2f} < {ref:.2f}")
    return bad


def run(live: list[str] | None = None, names: list[str] | None = None, log=print) -> dict:
    results = {}
    for name in names or list(EVALS):
        title, recorded, again = EVALS[name]
        entry = {"title": title, "live": False}
        t0 = time.time()
        try:
            if live is not None and again and (not live or name in live):
                log(f"[{name}] asking the model again")
                rows = again[0]()
                OUT.mkdir(parents=True, exist_ok=True)
                (OUT / f"latest_{name}.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))
                entry.update(metrics=again[1](rows), live=True, sec=round(time.time() - t0))
            else:
                entry["metrics"] = recorded()
        except Skip as e:
            entry["skipped"] = str(e)
        except OSError as e:                      # Ollama or Chrome not running: say so, do not score
            entry["skipped"] = f"could not run: {e}"
        results[name] = entry
    return results


def report(results: dict, baseline: dict, regressions: list[str]) -> str:
    lines = ["# Evaluation report", "", f"{time.strftime('%Y-%m-%d %H:%M')} · higher is better · reference: experiments/evals/baseline.json", "",
             "| Evaluation | Metric | Now | Reference | n | Source |", "| --- | --- | --- | --- | --- | --- |"]
    for name, res in results.items():
        if "skipped" in res:
            lines.append(f"| {name} | skipped: {res['skipped']} | | | | |")
            continue
        for metric, m in res["metrics"].items():
            ref = (baseline.get(name) or {}).get(metric)
            note = f" (always-majority {m['always_majority']:.2f})" if "always_majority" in m else ""
            lines.append(f"| {name} | {metric} | {m['value']:.2f}{note} | {'—' if ref is None else f'{ref:.2f}'} | {m['n']} | {'live' if res['live'] else 'recorded'} |")
    lines += ["", "**Regressions:** " + ("; ".join(regressions) if regressions else "none")]
    weak = [f"{n}.{k}" for n, r in results.items() for k, m in (r.get("metrics") or {}).items() if "always_majority" in m and m["value"] <= m["always_majority"]]
    if weak:
        lines.append("**No better than always answering the most common label:** " + ", ".join(weak))
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--live", nargs="*", choices=[n for n, e in EVALS.items() if e[2]], help="re-ask the models (all re-runnable ones, or the names given)")
    ap.add_argument("--only", nargs="+", choices=list(EVALS))
    ap.add_argument("--update-baseline", action="store_true")
    ap.add_argument("--record-theme", nargs="*", metavar="RUN", help="collect the theme runs under runs/ (or the named ones) into experiments/evals/theme_runs.json first")
    a = ap.parse_args(argv)
    if a.record_theme is not None:
        print(f"recorded {len(record_theme_runs(names=a.record_theme or None))} theme runs")
    results = run(a.live, a.only)
    base_path = OUT / "baseline.json"
    baseline = json.loads(base_path.read_text()) if base_path.exists() else {}
    if a.update_baseline:
        for name, res in results.items():
            if "metrics" in res:
                baseline[name] = {k: m["value"] for k, m in res["metrics"].items()}
        OUT.mkdir(parents=True, exist_ok=True)
        base_path.write_text(json.dumps(baseline, indent=1) + "\n")
    regressions = compare(results, baseline)
    text = report(results, baseline, regressions)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "report.md").write_text(text)
    print(text)
    return 1 if regressions else 0


if __name__ == "__main__":
    sys.exit(main())

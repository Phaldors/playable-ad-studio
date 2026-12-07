"""Measurement report: time, tokens, errors, human accept rate, golden-set agreement and manual-vs-tool timing, all from files that already exist.

`python -m studio.metrics` prints it, `GET /api/metrics` serves it. Nothing here is estimated: a number with no source file is reported as None and the panel says so.
Cost: the models run locally (Ollama, mflux), so the money cost is 0 and the honest cost measures are seconds and tokens. Energy is not measured.
Manual-vs-tool timing: the tool side comes from run manifests; the manual side comes ONLY from `experiments/timing/manual.json` (a person with a stopwatch, see docs/TIMING.md).
It is a one-person measurement (n is shown) and says so."""
from __future__ import annotations

import json
import re
import statistics
from pathlib import Path

from .abresults import wilson
from .decisions import load_rows

ROOT = Path(__file__).resolve().parent.parent
GOLDEN_OUT = ROOT / "experiments" / "007-golden-set" / "data" / "analyze_out.txt"
MANUAL = ROOT / "experiments" / "timing" / "manual.json"


def _manifests(runs_dir: Path):
    for d in sorted(runs_dir.glob("*")):
        if d.name.startswith(("_", ".")) or not d.is_dir():
            continue
        p = d / "manifest.json"
        if p.exists():
            try:
                m = json.loads(p.read_text())
            except (OSError, json.JSONDecodeError):
                continue
            if isinstance(m, dict) and not m.get("demo"):
                yield d.name, m


def _med(xs: list[float]) -> float | None:
    return round(statistics.median(xs), 1) if xs else None


def run_stats(runs_dir: Path) -> dict:
    brief_sec, tokens, per_variant = [], [], []
    attempts_n = first_try = failed_runs = tpl_runs = brief_runs = err_total = 0
    phases: dict[str, list[float]] = {}
    for _name, m in _manifests(runs_dir):
        if m.get("status") not in ("ok", "done"):
            failed_runs += 1
        err_total += len(m.get("errors") or [])
        vs = m.get("variants") or []
        sec = m.get("sec")
        if m.get("template_run"):
            tpl_runs += 1
            if isinstance(sec, (int, float)) and vs:
                per_variant.append(sec / len(vs))
            continue
        brief_runs += 1
        if isinstance(sec, (int, float)):
            brief_sec.append(float(sec))
        if isinstance(m.get("tokens"), (int, float)):
            tokens.append(m["tokens"])
        at = m.get("attempts") or []
        if at:
            attempts_n += 1
            first_try += bool(at[0].get("ok"))
        for k, v in (m.get("timing") or {}).items():
            if isinstance(v, (int, float)):
                phases.setdefault(k, []).append(v)
    return {
        "brief_runs": brief_runs, "template_runs": tpl_runs, "failed_runs": failed_runs, "errors_recorded": err_total,
        "brief_run_median_sec": _med(brief_sec), "template_sec_per_variant_median": _med(per_variant),
        "tokens_total": int(sum(tokens)), "tokens_per_brief_run_median": _med(tokens),
        "first_try_valid": {"k": first_try, "n": attempts_n, "pct": round(100 * first_try / attempts_n) if attempts_n else None},
        "phase_median_sec": {k: _med(v) for k, v in phases.items()},
        "money_cost": 0.0, "money_note": "local models (Ollama, mflux): no API cost; energy not measured",
    }


def accept_rate(runs_dir: Path) -> dict:
    rows = load_rows(runs_dir)
    n = len(rows)
    k = sum(1 for r in rows if r["decision"] == "kabul")
    lo, hi = wilson(k, n)
    by: dict[str, int] = {}
    for r in rows:
        by[r["decision"]] = by.get(r["decision"], 0) + 1
    return {"n": n, "accepted": k, "pct": round(100 * k / n) if n else None, "ci95": [round(100 * lo), round(100 * hi)] if n else None,
            "by_decision": by, "note": "latest decision per variant; few decisions, so the interval is wide" if n < 30 else ""}


def golden_set(path: Path = GOLDEN_OUT) -> dict:
    """Judge-vs-human agreement per question, read from the experiment's own output (nothing is recomputed here)."""
    if not path.exists():
        return {"source": None, "items": None, "questions": {}}
    out, cur, n_items = {}, None, None
    for line in path.read_text().splitlines():
        m = re.match(r"Model: (.+?) \| örnek: (\d+)", line)
        if m:
            n_items = int(m.group(2))
        m = re.match(r"== (\w+)\s*$", line)
        if m:
            cur = m.group(1)
            continue
        m = re.search(r"uyum: (\d+)/(\d+) = %(\d+)\s+\(GA %(\d+)–%(\d+)\).*?çoğunluk tabanı: (\d+)/\d+ = %(\d+).*?kappa: (-?[\d.]+)", line)
        if m and cur:
            k, n, pct, lo, hi, _bk, base, kappa = m.groups()
            out[cur] = {"agree_k": int(k), "n": int(n), "pct": int(pct), "ci95": [int(lo), int(hi)], "majority_baseline_pct": int(base), "kappa": float(kappa)}
            cur = None
    return {"source": str(path.relative_to(ROOT)), "items": n_items, "questions": out}


def manual_vs_tool(stats: dict, manual_path: Path = MANUAL) -> dict:
    """Pairs each measured manual task with the tool's median. No manual file means no comparison: the gap is stated, not filled."""
    if not manual_path.exists():
        return {"measured": False, "why": "no stopwatch data yet: fill experiments/timing/manual.json (protocol: docs/TIMING.md)"}
    try:
        rows = json.loads(manual_path.read_text())["tasks"]
    except (OSError, ValueError, KeyError):
        return {"measured": False, "why": "experiments/timing/manual.json is not valid (expected {\"tasks\": [...]})"}
    tool = stats.get("template_sec_per_variant_median")
    done = [r for r in rows if isinstance(r.get("manual_sec"), (int, float)) and r["manual_sec"] > 0]
    out = [{"task": r.get("task", "?"), "manual_sec": r["manual_sec"], "tool_sec": tool,
            "speedup": round(r["manual_sec"] / tool, 1) if tool else None, "who": r.get("who", "")} for r in done]
    return {"measured": bool(out), "n_tasks": len(out), "rows": out,
            "caveat": "one person, few tasks, the tool side is gates-included render time per variant; not a controlled study"}


def compute(runs_dir: Path | str) -> dict:
    runs_dir = Path(runs_dir)
    rs = run_stats(runs_dir)
    return {"runs": rs, "accept": accept_rate(runs_dir), "golden": golden_set(), "timing": manual_vs_tool(rs)}


def render(d: dict) -> str:
    r, a, g, t = d["runs"], d["accept"], d["golden"], d["timing"]
    ft = r["first_try_valid"]
    lines = [f"Runs: {r['brief_runs']} from a brief, {r['template_runs']} from a template, {r['failed_runs']} not ok, {r['errors_recorded']} errors recorded",
             f"Time: brief run median {r['brief_run_median_sec']} s; template {r['template_sec_per_variant_median']} s per variant (median)",
             f"Tokens: {r['tokens_total']} total, median {r['tokens_per_brief_run_median']} per brief run. Money: {r['money_cost']} ({r['money_note']})",
             f"First-try valid config: {ft['k']}/{ft['n']}" + (f" = {ft['pct']}%" if ft["pct"] is not None else "")]
    if a["n"]:
        lines.append(f"Human accept rate: {a['accepted']}/{a['n']} = {a['pct']}% (95% CI {a['ci95'][0]}–{a['ci95'][1]}) {a['note']}".rstrip())
    else:
        lines.append("Human accept rate: no decisions yet")
    if g["questions"]:
        lines.append(f"Golden set ({g['items']} items, judge vs human): " + "; ".join(f"{q} {v['pct']}% (baseline {v['majority_baseline_pct']}%, kappa {v['kappa']})" for q, v in g["questions"].items()))
    else:
        lines.append("Golden set: no result file")
    if t["measured"]:
        lines.append("Manual vs tool: " + "; ".join(f"{x['task']}: {x['manual_sec']} s vs {x['tool_sec']} s (x{x['speedup']})" for x in t["rows"]) + f". {t['caveat']}")
    else:
        lines.append("Manual vs tool: " + t["why"])
    return "\n".join(lines)


def main():
    print(render(compute(ROOT / "runs")))


if __name__ == "__main__":
    main()

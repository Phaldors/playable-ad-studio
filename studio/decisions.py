"""Human-decision report: `runs/*/decisions.jsonl` -> how well do the warnings predict the human's decision? (NOT a learning model)

Why not a model: there are very few decisions (21 on the day this was written: 3 accept / 9 reject / 9 revise). The report puts n and the 95% Wilson interval in
every table and says "not enough data to learn from" below MIN_PER_CLASS. The threshold is a rough safety margin, not a rule (at least 30 examples per class, at least 2 classes).
If a variant was decided more than once, ONLY THE LATEST decision counts (as in the UI)."""
from __future__ import annotations

import json
from pathlib import Path

MIN_PER_CLASS = 30


from .abresults import wilson   # single app (there used to be a copy here)


def load_rows(runs_dir: str | Path) -> list[dict]:
    rows = []
    for d in sorted(Path(runs_dir).glob("*")):
        p = d / "decisions.jsonl"
        if not p.exists():
            continue
        last: dict[str, dict] = {}
        for line in p.read_text().splitlines():
            if line.strip():
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(r, dict) or "variant" not in r or "decision" not in r:    # broken/old record should not drop the entire report
                    continue
                last[r["variant"]] = r
        man = json.loads((d / "manifest.json").read_text()) if (d / "manifest.json").exists() else {}
        rows += [{**r, "run": d.name, "module": man.get("module")} for r in last.values()]
    return rows


def _flag(w: dict | None) -> str:
    if not w:
        return "no warning data"
    if w.get("brand_hits"):
        return "forbidden phrase"
    return {"partly": "judge: partly", "no": "judge: hook does not match"}.get(w.get("hook_match"), "no warning")


def pct(k: int, n: int) -> str:
    lo, hi = wilson(k, n)
    return f"{k}/{n} = {100 * k / n:.0f}% ({100 * lo:.0f}–{100 * hi:.0f})" if n else "–"


def analyze(rows: list[dict]) -> dict:
    n = len(rows)
    by_dec: dict[str, int] = {}
    for r in rows:
        by_dec[r["decision"]] = by_dec.get(r["decision"], 0) + 1
    groups: dict[str, list[dict]] = {}
    for r in rows:
        groups.setdefault(_flag(r.get("warnings_shown")), []).append(r)
    not_accepted = lambda xs: sum(1 for r in xs if r["decision"] != "kabul")      # noqa: E731
    table = {g: {"n": len(xs), "not_accepted": not_accepted(xs)} for g, xs in sorted(groups.items())}
    small = [c for c, k in by_dec.items() if k < MIN_PER_CLASS]
    return {"n": n, "by_decision": by_dec, "by_warning": table, "enough_for_learning": len(by_dec) >= 2 and not small and n > 0,
            "classes_below_minimum": sorted(small), "min_per_class": MIN_PER_CLASS}


def to_markdown(res: dict) -> str:
    L = ["# Human decisions vs. warnings", "", f"Decisions (latest per variant): **{res['n']}** · " + ", ".join(f"{k}: {v}" for k, v in sorted(res["by_decision"].items())), "",
         "| warning shown | n | human did not accept (95% CI) |", "| --- | --- | --- |"]
    for g, v in res["by_warning"].items():
        L.append(f"| {g} | {v['n']} | {pct(v['not_accepted'], v['n'])} |")
    L += [""]
    if res["enough_for_learning"]:
        L.append(f"Each decision class has at least {res['min_per_class']} examples: a learned predictor could be tried (hold out whole runs, not single variants).")
    else:
        L.append(f"**Not enough data to learn from**: need at least {res['min_per_class']} decisions per class; classes below that: {', '.join(res['classes_below_minimum']) or 'n/a'}. "
                 "The table above is descriptive only; intervals are wide and the variants of one run are not independent.")
    return "\n".join(L) + "\n"


def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", default=str(Path(__file__).resolve().parent.parent / "runs"))
    a = ap.parse_args()
    print(to_markdown(analyze(load_rows(a.runs))))


if __name__ == "__main__":
    main()

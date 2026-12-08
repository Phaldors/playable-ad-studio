"""Human decision report: near final decision, ranges and 'insufficient data' rule."""
import json

import pytest

from studio.decisions import MIN_PER_CLASS, analyze, load_rows, to_markdown, wilson


def write(run_dir, decisions, module="memory"):
    run_dir.mkdir(parents=True)
    (run_dir / "manifest.json").write_text(json.dumps({"module": module}))
    (run_dir / "decisions.jsonl").write_text("\n".join(json.dumps(d) for d in decisions) + "\n")


def dec(v, d, w=None):
    return {"variant": v, "decision": d, "warnings_shown": w, "ts": "t"}


def test_only_latest_decision_per_variant_counts(tmp_path):
    write(tmp_path / "r1", [dec("v01", "ret"), dec("v01", "kabul"), dec("v02", "ret")])
    rows = load_rows(tmp_path)
    assert sorted((r["variant"], r["decision"]) for r in rows) == [("v01", "kabul"), ("v02", "ret")] and rows[0]["module"] == "memory"


def test_corrupt_lines_and_missing_files_are_skipped(tmp_path):
    (tmp_path / "r1").mkdir()
    (tmp_path / "r1" / "decisions.jsonl").write_text('{"variant": "v1", "decision": "kabul"}\nnot json\n')
    (tmp_path / "r2").mkdir()
    assert len(load_rows(tmp_path)) == 1


def test_groups_by_warning_and_counts_not_accepted():
    rows = [{"decision": "kabul", "warnings_shown": {"hook_match": "yes", "brand_hits": []}}, {"decision": "ret", "warnings_shown": {"hook_match": "no", "brand_hits": []}},
            {"decision": "revize", "warnings_shown": {"hook_match": "partly", "brand_hits": []}}, {"decision": "ret", "warnings_shown": {"hook_match": "yes", "brand_hits": ["x"]}},
            {"decision": "kabul", "warnings_shown": None}]
    t = analyze(rows)["by_warning"]
    assert t["no warning"] == {"n": 1, "not_accepted": 0} and t["judge: hook does not match"]["not_accepted"] == 1
    assert t["forbidden phrase"]["n"] == 1 and t["no warning data"]["n"] == 1 and t["judge: partly"]["not_accepted"] == 1


def test_small_data_is_declared_insufficient():
    rows = [{"decision": "kabul", "warnings_shown": None}] * 3 + [{"decision": "ret", "warnings_shown": None}] * 9
    res = analyze(rows)
    assert not res["enough_for_learning"] and set(res["classes_below_minimum"]) == {"kabul", "ret"}
    assert "Not enough data to learn from" in to_markdown(res)


def test_enough_data_is_recognised():
    rows = [{"decision": d, "warnings_shown": None} for d in ("kabul", "ret") for _ in range(MIN_PER_CLASS)]
    res = analyze(rows)
    assert res["enough_for_learning"] and "could be tried" in to_markdown(res)


def test_wilson_known_value_and_empty():
    lo, hi = wilson(5, 10)
    assert lo == pytest.approx(0.2366, abs=0.003) and hi == pytest.approx(0.7634, abs=0.003)
    assert wilson(0, 0) == (0.0, 0.0)


def test_real_runs_report_runs(tmp_path):
    # Runs without crashing in the real working directory as well (if any)
    from pathlib import Path
    runs = Path(__file__).resolve().parents[1] / "runs"
    if runs.exists():
        assert isinstance(analyze(load_rows(runs))["n"], int)

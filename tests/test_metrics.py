"""Measurement report (studio/metrics.py): numbers come from files; missing sources are stated, never filled."""
import json

from studio import metrics


def _run(tmp, name, **m):
    d = tmp / name
    d.mkdir()
    (d / "manifest.json").write_text(json.dumps({"status": "ok", **m}))
    return d


def test_run_stats_separates_brief_and_template_and_first_try(tmp_path):
    _run(tmp_path, "a", sec=100, tokens=400, attempts=[{"ok": False}, {"ok": True}], variants=[{}])
    _run(tmp_path, "b", sec=120, tokens=600, attempts=[{"ok": True}], variants=[{}])
    _run(tmp_path, "c", sec=60, template_run={"x": 1}, variants=[{}, {}, {}])
    _run(tmp_path, "_skip", sec=1)
    s = metrics.run_stats(tmp_path)
    assert (s["brief_runs"], s["template_runs"]) == (2, 1)
    assert s["brief_run_median_sec"] == 110.0 and s["template_sec_per_variant_median"] == 20.0
    assert s["first_try_valid"] == {"k": 1, "n": 2, "pct": 50} and s["tokens_total"] == 1000


def test_accept_rate_uses_latest_decision(tmp_path):
    d = _run(tmp_path, "r", variants=[])
    rows = [{"variant": "v0", "decision": "ret"}, {"variant": "v0", "decision": "kabul"}, {"variant": "v1", "decision": "revize"}]
    (d / "decisions.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
    a = metrics.accept_rate(tmp_path)
    assert (a["n"], a["accepted"], a["pct"]) == (2, 1, 50)


def test_manual_timing_is_not_invented(tmp_path):
    assert metrics.manual_vs_tool({}, tmp_path / "none.json")["measured"] is False
    p = tmp_path / "m.json"
    p.write_text(json.dumps({"tasks": [{"task": "t", "manual_sec": 240}, {"task": "bad", "manual_sec": None}]}))
    r = metrics.manual_vs_tool({"template_sec_per_variant_median": 24.0}, p)
    assert r["n_tasks"] == 1 and r["rows"][0]["speedup"] == 10.0 and "one person" in r["caveat"]


def test_golden_set_parses_real_output():
    g = metrics.golden_set()
    if g["source"]:
        assert g["questions"]["brand_ok"]["kappa"] == 1.0 and g["items"] == 42

"""A/B result analysis: known statistical values and honesty rules (no verdict if sample is insufficient)."""
import math

import pytest

from studio.abresults import analyze, load_csv, required_n_per_arm, to_markdown, two_prop_z, wilson


def test_two_prop_z_known_value():
    z, p = two_prop_z(100, 1000, 130, 1000)          # by hand: pooled .115, SE .014266, z 2.103, p .0354
    assert z == pytest.approx(2.103, abs=0.002) and p == pytest.approx(0.0354, abs=0.001)


def test_equal_rates_give_p_one():
    z, p = two_prop_z(100, 1000, 100, 1000)
    assert z == 0 and p == pytest.approx(1.0)


def test_wilson_known_value():
    lo, hi = wilson(50, 100)
    assert (lo, hi) == (pytest.approx(0.4038, abs=0.002), pytest.approx(0.5962, abs=0.002))
    assert wilson(0, 0) == (0.0, 0.0)


def test_required_n_textbook():
    assert 3800 < required_n_per_arm(0.10, 0.20) < 4000       # %10 -> %12, 0.8 power, alpha .05: ~3841 (textbook value)


ROWS = {"control": {"impressions": 10000, "clicks": 1000}, "cta": {"impressions": 10000, "clicks": 1200}, "hook": {"impressions": 10000, "clicks": 1010}}


def test_significant_and_not_significant_arms():
    r = {a["id"]: a for a in analyze(ROWS)["arms"]}
    assert r["cta"]["verdict"].startswith("higher") and r["cta"]["p_adj"] < 0.05
    assert r["hook"]["verdict"] == "no detectable difference"
    assert r["cta"]["abs_diff"] == pytest.approx(0.02) and r["cta"]["rel_diff"] == pytest.approx(0.2)


def test_bonferroni_is_applied():
    r = {a["id"]: a for a in analyze(ROWS)["arms"]}
    assert r["cta"]["p_adj"] == pytest.approx(min(1, r["cta"]["p"] * 2))


def test_small_sample_gives_no_verdict():
    rows = {"control": {"impressions": 400, "clicks": 40}, "cta": {"impressions": 400, "clicks": 80}}
    a = analyze(rows)["arms"][1]
    assert a["verdict"] == "insufficient sample"                      # no judgment even if the difference appears large


def test_too_few_successes_gives_no_verdict():
    rows = {"control": {"impressions": 50000, "clicks": 10}, "cta": {"impressions": 50000, "clicks": 12}}
    assert analyze(rows)["arms"][1]["verdict"] == "insufficient sample"


def test_validation_errors():
    with pytest.raises(ValueError):
        analyze({"cta": {"impressions": 10, "clicks": 1}})            # no control arm
    with pytest.raises(ValueError):
        analyze({"control": {"impressions": 10, "clicks": 20}, "a": {"impressions": 10, "clicks": 1}})   # click > impression
    with pytest.raises(ValueError):
        analyze(ROWS, metric="nope")
    with pytest.raises(ValueError):
        analyze({"control": {"impressions": 10}, "a": {"impressions": 10}})                              # column missing


def test_csv_and_markdown(tmp_path):
    p = tmp_path / "r.csv"
    p.write_text("id,impressions,clicks\ncontrol,10000,1000\ncta,10000,1200\n")
    rows = load_csv(p)
    md = to_markdown(analyze(rows, {"variants": [{"id": "cta", "axis": "cta", "hypothesis": "h"}]}))
    assert "higher than control" in md and "chosen before looking" in md and "per arm" in md and math.isfinite(rows["cta"]["clicks"])

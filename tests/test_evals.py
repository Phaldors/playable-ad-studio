"""The evaluation harness (studio/evals.py): scoring, the regression rule, skipped data, and that every planted repair fault really is a fault."""
import json

import pytest

from studio import evals as E
from studio import repaircases as R
from studio.config import validate_config


def test_scores_count_the_right_things():
    critic = E.score_critic([{"label": True, "ok": True}, {"label": True, "ok": None}, {"label": False, "ok": False}, {"label": False, "ok": True}])
    assert critic["good_pictures_accepted"]["value"] == 0.5 and critic["wrong_pictures_caught"]["value"] == 0.5
    rep = E.score_repair([{"status": "fixed", "margin": True}, {"status": "fixed", "margin": False}, {"status": "gave_up", "margin": False}, {"status": "fixed", "margin": None}])
    assert rep["fixed"] == {"value": 0.75, "hits": 3, "n": 4}
    assert rep["colour_fixed_with_margin"] == {"value": 0.3333, "hits": 1, "n": 3}      # "fixed" alone is not enough


def test_judge_is_shown_against_the_majority_answer():
    labels = [{"id": i, "answers": {q: "evet" for q in ("hook_clear", "tone_fit", "brand_ok", "mechanic_fit", "verdict")}} for i in ("a", "b")]
    yes = {q: "yes" for q in ("hook_clear", "tone_fit", "brand_ok", "mechanic_fit", "verdict")}
    out = E.score_judge({"rows": [{"id": "a", "judge": yes}, {"id": "b", "judge": {**yes, "tone_fit": "no"}}]}, labels)
    assert out["tone_fit"]["value"] == 0.5 and out["tone_fit"]["always_majority"] == 1.0
    text = E.report({"judge": {"metrics": out, "live": False}}, {}, [])
    assert "No better than always answering the most common label" in text and "judge.tone_fit" in text


def test_a_drop_is_a_regression_and_a_live_run_gets_one_case_of_slack():
    res = {"x": {"live": False, "metrics": {"m": {"value": 0.9, "n": 10}}}}
    assert E.compare(res, {"x": {"m": 0.9}}) == [] and E.compare(res, {"x": {"m": 1.0}}) == ["x.m: 0.90 < 1.00"]
    res["x"]["live"] = True
    assert E.compare(res, {"x": {"m": 1.0}}) == [] and E.compare(res, {"x": {"m": 1.0 + 0.11}}) != []


def test_missing_data_is_skipped_not_passed(tmp_path, monkeypatch):
    monkeypatch.setattr(E, "EXP", tmp_path)
    monkeypatch.setattr(E, "OUT", tmp_path / "evals")
    res = E.run()
    assert all("skipped" in r and "metrics" not in r for r in res.values())
    assert "skipped" in E.report(res, {}, [])


def test_command_exits_1_on_regression_and_writes_the_report(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(E, "EXP", tmp_path)
    monkeypatch.setattr(E, "OUT", tmp_path / "evals")
    (tmp_path / "evals").mkdir()
    (tmp_path / "evals" / "repair_recorded.json").write_text(json.dumps([{"status": "fixed", "margin": True}, {"status": "gave_up", "margin": None}]))
    assert E.main(["--only", "repair", "--update-baseline"]) == 0
    assert E.main(["--only", "repair"]) == 0
    (tmp_path / "evals" / "repair_recorded.json").write_text(json.dumps([{"status": "gave_up", "margin": True}, {"status": "gave_up", "margin": None}]))
    assert E.main(["--only", "repair"]) == 1
    assert "repair.fixed" in (tmp_path / "evals" / "report.md").read_text()


@pytest.mark.parametrize("case", [c for c in R.cases() if c["kind"] != "gate"], ids=lambda c: c["id"])
def test_every_planted_fault_is_rejected_by_the_validator(case):
    cfg, errs = validate_config(case["config"], case["brand_rules"])
    assert cfg is None and errs


@pytest.mark.parametrize("case", [c for c in R.cases() if c["kind"] == "gate"], ids=lambda c: c["id"])
def test_every_gate_fault_is_valid_but_fails_in_the_browser(case, tmp_path):
    from playwright.sync_api import sync_playwright

    from studio.checks import check_playable
    from studio.render import render_html
    cfg, errs = validate_config(case["config"])
    assert not errs
    f = tmp_path / "a.html"
    f.write_text(render_html(cfg))
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        result = check_playable(b, f, cfg.module, [])
        b.close()
    assert not result["ok"] and any(g.startswith("G6") for g in result["failed"]), result["failed"]


def test_margin_means_clearly_above_the_threshold():
    assert not R.gate_has_margin({"G6_kontrast[p]": "buton/çevre 1.6, yazı/buton 9.0", "G6_kontrast[l]": "buton/çevre 7.0, yazı/buton 9.0"})
    assert R.gate_has_margin({"G6_kontrast[p]": "buton/çevre 2.4, yazı/buton 9.0"})
    assert not R.gate_has_margin({})


@pytest.mark.parametrize("theme", [
    {"bg": "#1b2a49", "fg": "#ffffff", "cta_bg": "#22345a", "cta_fg": "#ffffff"},       # the case the agent gave up on
    {"bg": "#d9f1ff", "fg": "#0a1a40", "cta_bg": "#bfe3f8", "cta_fg": "#0a1a40"},
    {"bg": "#777777", "fg": "#000000", "cta_bg": "#7a7a7a", "cta_fg": "#888888"},
])
def test_applying_the_contrast_tip_for_the_button_satisfies_both_rules(theme):
    import re

    from studio.config import MIN_CTA_BG_CONTRAST, MIN_TEXT_CONTRAST, contrast
    from studio.tools import contrast_feedback
    tip = next(x for x in contrast_feedback(theme) if x.startswith("theme.cta_bg"))
    new = {**theme, **{k: v for k, v in re.findall(r"theme\.(cta_bg|cta_fg) (#[0-9a-f]{6})", tip.split("in one patch: ")[1])}}
    assert contrast(new["cta_bg"], new["bg"]) >= MIN_CTA_BG_CONTRAST and contrast(new["cta_fg"], new["cta_bg"]) >= MIN_TEXT_CONTRAST


def test_a_theme_run_is_scored_from_its_recorded_critic_trace(tmp_path, monkeypatch):
    flow = {"module": "match3", "theme": "pirates", "sec": 400, "critic": [
        {"round": 0, "tag": "t0", "ok": True}, {"round": 0, "tag": "t1", "ok": False}, {"round": 0, "tag": "t2", "ok": False},
        {"round": 1, "tag": "t1", "ok": True}, {"tag": "t2", "needs_a_look": "x"}]}
    row = E.theme_run_row(flow, {"theme_flow": {"passed": ["v00"]}}, "r1")
    assert (row["sprites"], row["accepted_first_try"], row["accepted_after_redraw"], row["flagged"], row["gates_passed"]) == (3, 1, 1, 1, True)
    assert E.theme_run_row({"theme": "x", "critic": []}, {}, "r2") is None                     # no critic ran: nothing to score
    metrics = E.score_theme([row, {**row, "gates_passed": False, "accepted_first_try": 3, "accepted_after_redraw": 0, "flagged": 0}])
    assert metrics["runs_with_a_passing_variant"]["value"] == 0.5
    assert metrics["sprites_accepted_first_try"]["hits"] == 4 and metrics["sprites_accepted_in_the_end"]["hits"] == 5 and metrics["sprites_accepted_in_the_end"]["n"] == 6
    runs = tmp_path / "runs" / "r1"
    runs.mkdir(parents=True)
    (runs / "theme_flow.json").write_text(json.dumps(flow))
    (runs / "manifest.json").write_text(json.dumps({"theme_flow": {"passed": []}}))
    monkeypatch.setattr(E, "OUT", tmp_path / "evals")
    assert [r["gates_passed"] for r in E.record_theme_runs(tmp_path / "runs")] == [False]
    assert json.loads((tmp_path / "evals" / "theme_runs.json").read_text())[0]["run"] == "r1"

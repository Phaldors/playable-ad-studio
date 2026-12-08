"""LangGraph orchestrator: paths and tools with a fake LLM (without Ollama)."""
import copy
import json

import pytest

from studio.brief import Brief
from studio.config import contrast
from studio.example import EXAMPLES
from studio.orchestrator import run
from studio.tools import adjust_for_contrast, contrast_feedback

BRIEF = Brief(game_name="Fruit Match", genre="puzzle", audience="adults", tone="calm", core_mechanic="Flip cards to find pairs.",
              cta_text="PLAY NOW", brand_rules=["gambling"], max_variants=3)


def good():
    c = copy.deepcopy(EXAMPLES["memory"])
    c.pop("seed")
    c["texts"].update(title="Fruit Match", cta="PLAY NOW")
    return c


class FakeLLM:
    def __init__(self, drafts, module="memory"):
        self.drafts, self.module, self.calls = list(drafts), module, []

    def pick_module(self, brief):
        return {"module": self.module, "reason": "test", "sec": 0.0, "tokens": 0}

    def draft_config(self, brief, module, history):
        self.calls.append(copy.deepcopy(history))
        d = self.drafts.pop(0) if self.drafts else self.drafts_last
        self.drafts_last = d
        return {"raw": copy.deepcopy(d), "text": json.dumps(d), "sec": 0.0, "tokens": 1}


def ok_checker(path, module, brand):
    return {"ok": True, "failed": []}


def run_with(tmp_path, llm, **kw):
    return run(BRIEF, llm, tmp_path, checker=kw.pop("checker", ok_checker), log=lambda *_: None, **kw)


def test_happy_path_writes_all_outputs(tmp_path):
    m = run_with(tmp_path, FakeLLM([good()]))
    assert m["status"] == "ok" and len(m["attempts"]) == 1 and m["module"] == "memory"
    from pathlib import Path
    out = Path(m["out"])
    assert (out / "index.html").exists() and (out / "config.json").exists() and (out / "manifest.json").exists()
    assert len(m["variants"]) == 3 and len(list((out / "variants").glob("v*.html"))) == 3
    assert json.loads((out / "manifest.json").read_text())["status"] == "ok"


def test_contrast_violation_is_auto_fixed_without_a_repair_round(tmp_path):
    """2026-11-05: contrast violation is fixed deterministically instead of feedback loop to LLM (model was looping between CTA background/text)."""
    from studio.config import contrast
    bad = good()
    bad["theme"]["cta_fg"] = "#2ecc70"  # CTA background is almost the same as #2ecc71
    llm = FakeLLM([bad])
    m = run_with(tmp_path, llm)
    assert m["status"] == "ok" and [a["ok"] for a in m["attempts"]] == [True]
    t = m["config"]["theme"]
    assert contrast(t["cta_fg"], t["cta_bg"]) >= 4.5 and contrast(t["cta_bg"], t["bg"]) >= 3.0


def test_repair_loop_still_feeds_back_non_fixable_errors(tmp_path):
    bad = good()
    bad["texts"]["hook"] = "Win at gambling"
    llm = FakeLLM([bad, good()])
    m = run_with(tmp_path, llm)
    assert m["status"] == "ok" and [a["ok"] for a in m["attempts"]] == [False, True] and "forbidden" in llm.calls[1][0][1]


def test_gives_up_after_max_repairs(tmp_path):
    bad = good()
    bad["texts"]["hook"] = "Win at gambling"          # unfixable violation: prohibited expression
    m = run_with(tmp_path, FakeLLM([bad]), max_repairs=2)
    assert m["status"] == "config_failed" and len(m["attempts"]) == 3 and m["variants"] == []


def test_brand_rule_violation_is_rejected_then_fixed(tmp_path):
    bad = good()
    bad["texts"]["hook"] = "Win at gambling"
    m = run_with(tmp_path, FakeLLM([bad, good()]))
    assert m["status"] == "ok" and "forbidden" in " ".join(m["attempts"][0]["errors"])


def test_cta_and_title_text_are_set_from_the_brief(tmp_path):
    bad = good()
    bad["texts"]["cta"] = "INSTALL"
    bad["texts"]["title"] = "Something else"
    m = run_with(tmp_path, FakeLLM([bad]))
    assert m["status"] == "ok" and len(m["attempts"]) == 1 and m["config"]["texts"]["cta"] != "INSTALL" and m["config"]["texts"]["title"] != "Something else"


def test_module_selection_failure_stops_pipeline(tmp_path):
    m = run_with(tmp_path, FakeLLM([good()], module=None))
    assert m["status"] == "module_failed" and m["attempts"] == []


def test_gate_failure_stops_before_variants(tmp_path):
    m = run_with(tmp_path, FakeLLM([good()]), checker=lambda p, mod, b: {"ok": False, "failed": ["G8"]})
    assert m["status"] == "gates_failed" and m["variants"] == [] and m["gates"]["failed"] == ["G8"]


def test_unparseable_json_counts_as_attempt(tmp_path):
    class Broken(FakeLLM):
        def draft_config(self, brief, module, history):
            r = super().draft_config(brief, module, history)
            if len(self.calls) == 1:
                r["raw"], r["parse_error"] = None, "boom"
            return r
    m = run_with(tmp_path, Broken([good(), good()]))
    assert m["status"] == "ok" and "JSON" in m["attempts"][0]["errors"][0]


# ---- tools ----
@pytest.mark.parametrize("color,against,minimum", [("#2ecc70", "#2ecc71", 4.5), ("#888888", "#1b2a49", 4.5), ("#ffb703", "#fff4e0", 3.0)])
def test_adjust_for_contrast_reaches_minimum(color, against, minimum):
    assert contrast(adjust_for_contrast(color, against, minimum), against) >= minimum


def test_contrast_feedback_lists_all_violations_with_fixes():
    theme = {"bg": "#1b2a49", "fg": "#223355", "cta_bg": "#1c2b4a", "cta_fg": "#1d2c4b"}
    fb = contrast_feedback(theme)
    assert len(fb) == 3 and all("try" in f for f in fb)


def test_contrast_feedback_ignores_invalid_theme():
    assert contrast_feedback({"bg": "red"}) == [] and contrast_feedback(None) == []


# ---- with real gates (without Ollama) ----
def test_real_gates_end_to_end_with_fake_llm(tmp_path):
    brief = BRIEF.model_copy(update={"max_variants": 2})
    m = run(brief, FakeLLM([good()]), tmp_path, log=lambda *_: None)
    assert m["status"] == "ok", m["gates"]
    assert [v["ok"] for v in m["variants"]] == [True, True], m["variants"]


def test_client_preferences_override_llm_and_lock_variant_axes(tmp_path):
    """Areas locked from the menu override LLM selection; locked axis does not change in variants; LLM module selection is skipped for the preferred module."""
    brief = BRIEF.model_copy(update={"preferred_module": "memory", "preferred_style": "chunky", "preferred_scene": "space", "preferred_font": "fantasy", "preferred_character": "knight", "sound": False, "max_variants": 8})
    llm = FakeLLM([good()], module="sort")                    # If LLM sort chose: prefer memory
    m = run(brief, llm, tmp_path, checker=ok_checker, log=lambda *_: None)
    assert m["status"] == "ok" and m["module"] == "memory"
    cfg = m["config"]
    assert (cfg["style"], cfg["scene"], cfg["font"], cfg["character"], cfg["sound"]) == ("chunky", "space", "fantasy", "knight", False)
    from pathlib import Path
    for v in m["variants"]:
        vc = json.loads((Path(m["out"]) / "variants" / f"{v['id']}.config.json").read_text())
        assert (vc["style"], vc["scene"], vc["character"]) == ("chunky", "space", "knight"), v["id"]
        assert not ({"style", "scene", "character"} & set(v["axes"]))


def test_g6_cta_contrast_failure_is_retried_with_other_cta_tones(tmp_path):
    """Regression (2026-11-05): when CTA color blended with scene (G6_contrast), production ended with 'gates_failed'. Now tone shifts are tested; the first passing color is used."""
    calls = []

    def checker(path, module, brand):
        import re as _r
        html = path.read_text()
        calls.append(_r.search(r"--cta-bg:(#[0-9a-fA-F]{6})", html).group(1).lower())
        ok = len(calls) >= 3                                              # first two tones are not enough, third passes
        return {"ok": ok, "failed": [] if ok else ["G6_kontrast[p]", "G6_kontrast[l]"]}
    m = run_with(tmp_path, FakeLLM([good()]), checker=checker)
    assert m["status"] == "ok" and len(set(calls)) >= 3 and m["gates"]["ok"]
    assert m["config"]["theme"]["cta_bg"].lower() == calls[-1]                  # config used = previous tone


def test_other_gate_failures_are_not_retried(tmp_path):
    n = []

    def checker(path, module, brand):
        n.append(1)
        return {"ok": False, "failed": ["G7_boyut[p]"]}
    m = run_with(tmp_path, FakeLLM([good()]), checker=checker)
    assert m["status"] == "gates_failed" and len(n) == 1


def test_manifest_records_stage_timing_and_tokens_and_report_shows_them(tmp_path):
    from pathlib import Path

    from studio.pipeline import build_report
    m = run_with(tmp_path, FakeLLM([good()]))
    assert set(m["timing"]) >= {"pick_module", "draft", "render_check", "variants"} and all(v >= 0 for v in m["timing"].values())
    assert m["tokens"] == 1                                            # FakeLLM reports 1 token for each draft
    man = json.loads((Path(m["out"]) / "manifest.json").read_text())
    assert man["timing"] == m["timing"]
    rep = build_report(Path(m["out"]), "en")
    assert "Time per stage" in rep and "config draft" in rep


def test_timing_accumulates_over_repair_rounds(tmp_path):
    bad = good(); bad["texts"]["hook"] = ""
    m = run_with(tmp_path, FakeLLM([bad, good()]))
    assert m["status"] == "ok" and len(m["attempts"]) == 2 and m["tokens"] == 2

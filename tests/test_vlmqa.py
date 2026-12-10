"""VLM Visual QA logic (studio/vlmqa.py): offline checks that pin the behaviour moved out of the endpoint."""
import random

from studio import vlmqa


def _old_combine(ap, al):
    """The inline logic the endpoint used before it moved into studio/vlmqa.py (reference oracle)."""
    sp = max(0, min(100, int(ap.get("score", 85))))
    sl = max(0, min(100, int(al.get("score", 85))))
    score = round((sp + sl) / 2)
    p_ok = bool(ap.get("ok", sp >= 75))
    l_ok = bool(al.get("ok", sl >= 75))
    cta_ok = bool(ap.get("cta_ok", True)) and bool(al.get("cta_ok", True))
    clr_ok = bool(ap.get("clarity_ok", True)) and bool(al.get("clarity_ok", True))
    verdict = "PASS" if (p_ok and l_ok and score >= 78) else ("WARN" if score >= 58 else "FAIL")
    return score, verdict, p_ok, l_ok, cta_ok, clr_ok


def _answer(rng):
    a = {}
    for k, gen in (("score", lambda: rng.choice([0, 40, 57, 58, 74, 75, 77, 78, 85, 96, 120, -5, "70"])),
                   ("ok", lambda: rng.choice([True, False])),
                   ("cta_ok", lambda: rng.choice([True, False])),
                   ("clarity_ok", lambda: rng.choice([True, False]))):
        if rng.random() < 0.8:
            a[k] = gen()
    return a


def test_combine_matches_the_logic_it_replaced():
    rng = random.Random(12)
    for _ in range(400):
        ap, al = _answer(rng), _answer(rng)
        r = vlmqa.combine(ap, al)
        score, verdict, p_ok, l_ok, cta_ok, clr_ok = _old_combine(ap, al)
        assert (r["score"], r["verdict"], r["portrait_ok"], r["landscape_ok"]) == (score, verdict, p_ok, l_ok), (ap, al)
        assert [c["status"] for c in r["checks"]] == ["pass" if cta_ok else "warn", "pass" if clr_ok else "warn",
                                                      "pass" if p_ok else "fail", "pass" if l_ok else "fail"]
        assert [c["name"] for c in r["checks"]] == ["CTA Visibility", "First-3s Clarity", "Portrait 9:16", "Landscape 16:9"]


def test_empty_answers_read_as_a_pass():
    """Documents the pass-leaning defaults experiment 012 measures: no keys at all -> PASS 85."""
    r = vlmqa.combine({}, {})
    assert r["score"] == 85 and r["verdict"] == "PASS" and r["checks"][0]["detail"] == "CTA visible"


def test_suggestions_are_capped_and_summary_names_both_scores():
    r = vlmqa.combine({"score": 60, "ok": False, "suggestion": " bigger CTA "}, {"score": 90, "suggestion": "x"})
    assert r["suggestions"] == ["bigger CTA", "x"] and "(60/100)" in r["summary"] and "check flagged orientation" in r["summary"]


def test_pick_model_prefers_gemma_then_any_vision_model():
    assert vlmqa.pick_model(["qwen3-coder:30b", "qwen3-vl:32b", "gemma4:26b"]) == "gemma4:26b"
    assert vlmqa.pick_model(["qwen3-coder:30b", "qwen3-vl:8b"]) == "qwen3-vl:8b"
    assert vlmqa.pick_model(["qwen3-coder:30b", "gpt-oss:20b"]) is None


def test_prompt_keeps_the_questions_and_the_score_hint():
    p = vlmqa.prompt("Phone Portrait (9:16)", "Gem Rush", "match3", "Match gems!", "PLAY")
    assert "Phone Portrait (9:16)" in p and "Gem Rush" in p and "82-96" in p and "STRICT JSON" in p


def test_audit_config_wires_capture_ask_and_combine(monkeypatch):
    from studio.config import validate_config
    from studio.example import EXAMPLES
    calls = []
    monkeypatch.setattr(vlmqa, "capture", lambda html: ("P", "L"))
    monkeypatch.setattr(vlmqa, "audit_one", lambda model, img, orient, *a: calls.append((model, img, orient)) or {"score": 90})
    cfg, err = validate_config(EXAMPLES["match3"])
    assert not err
    r = vlmqa.audit_config(cfg, "gemma4:26b")
    assert [c[1] for c in calls] == ["P", "L"] and "9:16" in calls[0][2] and "16:9" in calls[1][2]
    assert r["score"] == 90 and r["verdict"] == "WARN"      # gemma4 is held to 93 (experiments 013/014); the old threshold was 78


def test_pass_score_is_calibrated_per_model_family():
    assert vlmqa.pass_score_for("gemma4:26b") == 93
    assert vlmqa.pass_score_for("qwen3-vl:8b") == vlmqa.PASS_SCORE_DEFAULT == 78       # an unmeasured model keeps the old threshold
    assert vlmqa.combine({"score": 92}, {"score": 94})["verdict"] == "PASS"            # mean 93, old rule
    assert vlmqa.combine({"score": 92}, {"score": 94}, 94)["verdict"] == "WARN"


def test_studio_card_states_the_measured_recall_of_experiment_012(home_source):
    """The UI note quotes recall per defect type; it must match the stored raw answers of experiment 012."""
    import json
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    rows = [json.loads(x) for x in (root / "experiments" / "012-vlm-qa-accuracy" / "results" / "raw_A.jsonl").read_text(encoding="utf-8").splitlines()]
    home = home_source
    note = home[home.index('id="twVlmNote"'):][:700]
    for label, word in (("missing", "missing"), ("clipped", "off-screen"), ("covered", "covered"), ("low_contrast", "washed-out"), ("tiny", "tiny")):
        rs = [r for r in rows if r["label"] == label]
        k = sum(vlmqa.combine({k_: v for k_, v in r["p"].items() if not k_.startswith("_")}, {k_: v for k_, v in r["l"].items() if not k_.startswith("_")}, vlmqa.pass_score_for("gemma4:26b"))["verdict"] != "PASS" for r in rs)
        assert f"{word} ({k}/{len(rs)})" in note, (label, k, len(rs))

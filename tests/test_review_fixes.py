"""Regression tests for the 11 findings of the code review (each designed to fail BEFORE the fix)."""
import copy
import io
import json
import threading

import pytest
from PIL import Image

from studio import abresults, assets, decisions, perf, profiles, variants
from studio.ab import export_ab, make_ab_variants
from studio.brandkit import BrandKitError, apply_to_brief, to_brief_fields
from studio.example import EXAMPLES
from studio.variants import I18N

BRIEF = {"game_name": "Gleam", "genre": "match", "audience": "all", "tone": "playful", "core_mechanic": "tap stars", "cta_text": "PLAY FREE"}


# 1) language is not a global state shared between threads
def test_language_is_a_parameter_not_global_state():
    assert not hasattr(variants, "_LANG")
    results, errors = {}, []
    barrier = threading.Barrier(2)

    def run(lang):
        try:
            base = copy.deepcopy(EXAMPLES["memory"]); base["font"] = "comic"; base["texts"]["hook"] = I18N[lang]["hooks"]["memory"][0]; base["texts"]["cta"] = I18N[lang]["cta"][0]
            barrier.wait()
            vs = []
            for seed in range(25):
                vs += make_ab_variants(base, axes=["cta", "hook"], seed=seed, language=lang)[1:]
            results[lang] = vs
        except Exception as e:  # noqa: BLE001
            errors.append(e)

    ts = [threading.Thread(target=run, args=(l,)) for l in ("tr", "de")]
    [t.start() for t in ts]; [t.join() for t in ts]
    assert not errors
    for lang, vs in results.items():
        for v in vs:
            t = v["config"]["texts"]
            assert t["cta"] in I18N[lang]["cta"] and t["hook"] in I18N[lang]["hooks"]["memory"], (lang, t)     # text from another language did not leak


def test_apply_default_language_is_english():
    cfg = copy.deepcopy(EXAMPLES["memory"])
    variants._apply(cfg, "cta", __import__("random").Random(1))
    assert cfg["texts"]["cta"] in variants.CTA_TEXTS


# 2) 'forbidden' cannot be a string
def test_forbidden_must_be_a_list_of_strings():
    for bad in ("casino", ["ok", ""], ["ok", 5], {"a": 1}):
        with pytest.raises(BrandKitError, match="forbidden"):
            to_brief_fields({"colors": ["#1b2a49"], "forbidden": bad})
    assert to_brief_fields({"colors": ["#1b2a49"], "forbidden": [" casino ", "gambling"]})["brand_rules"] == ["casino", "gambling"]


# 3) logo package: verify first, then create; same logo does not reopen package
@pytest.fixture
def kitdir(tmp_path, monkeypatch):
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")
    d = tmp_path / "kit"; d.mkdir()
    b = io.BytesIO(); Image.new("RGBA", (80, 40), (200, 30, 30, 255)).save(b, "PNG"); (d / "logo.png").write_bytes(b.getvalue())
    return d


KIT = {"name": "Acme", "colors": ["#1b2a49", "#ffb703"], "logo": "logo.png", "owner": "Acme Games", "rights_confirmed": True}


def test_no_orphan_pack_when_the_brief_is_invalid(kitdir):
    with pytest.raises(Exception):
        apply_to_brief({**BRIEF, "language": "xx"}, KIT, kitdir)
    assert assets.list_packs() == []


def test_same_logo_reuses_the_same_pack_and_slug(kitdir):
    a = apply_to_brief(BRIEF, KIT, kitdir); b = apply_to_brief(BRIEF, KIT, kitdir)
    assert a.asset_pack == b.asset_pack and len(assets.list_packs()) == 1


# 4, 5) A/B result analysis
def test_verdict_needs_enough_failures_too():
    rows = {"control": {"impressions": 1000, "clicks": 995}, "a": {"impressions": 1000, "clicks": 990}}
    assert abresults.analyze(rows)["arms"][1]["verdict"] == "insufficient sample"                  # only 5 and 10 failures


def test_zero_denominator_arm_is_insufficient_not_an_error():
    rows = {"control": {"impressions": 5000, "clicks": 500, "installs": 100}, "a": {"impressions": 5000, "clicks": 0, "installs": 0}}
    arm = abresults.analyze(rows, metric="cvr")["arms"][1]
    assert arm["verdict"] == "insufficient sample" and arm["rate"] == 0.0
    with pytest.raises(ValueError, match="control"):
        abresults.analyze({"control": {"impressions": 5000, "clicks": 0, "installs": 0}, "a": rows["a"]}, metric="cvr")


# 6) MRAID 2.0 calls do not count as 3.0
def test_mraid2_calls_are_not_flagged_as_mraid3():
    base = "<script>var m=window.mraid; if(m.getState()==='loading'){m.addEventListener('ready',function(){});}"
    ok = profiles.check_profile(base + "m.supports('sms'); m.getMaxSize(); m.getScreenSize();</script>", "applovin")
    assert next(r for r in ok if "MRAID 2.0" in r["check"])["status"] == "pass"
    bad = profiles.check_profile(base + "m.unload();</script>", "applovin")
    assert next(r for r in bad if "MRAID 2.0" in r["check"])["status"] == "unverified"


# 7) first frame is discarded BEFORE sorting
def test_first_frame_is_dropped_before_sorting():
    assert perf._frames([50.0, 16.0, 17.0, 16.0, 18.0]) == [16.0, 16.0, 17.0, 18.0]                # 50 (first) was dropped, the smallest frame STAYED
    assert perf._frames([10.0, 20.0]) == [10.0, 20.0]


# 8, 10) decision report is resilient to broken lines; single wilson
def test_decisions_skip_malformed_records(tmp_path):
    d = tmp_path / "r1"; d.mkdir(); (d / "manifest.json").write_text(json.dumps({"module": "memory"}))
    lines = ["{}", "[]", '"text"', "5", '{"variant": "v1"}', '{"variant": "v2", "decision": "kabul"}', "not json"]
    (d / "decisions.jsonl").write_text("\n".join(lines) + "\n")
    rows = decisions.load_rows(tmp_path)
    assert [r["variant"] for r in rows] == ["v2"]


def test_single_wilson_implementation():
    assert decisions.wilson is abresults.wilson


# 9) skipped axes are listed in the manifest and the README
def test_skipped_axes_are_reported(tmp_path):
    base = copy.deepcopy(EXAMPLES["memory"])
    man = export_ab(base, tmp_path / "ab.zip", axes=["cta", "palette", "scene"], lock={"palette"}, language="en")
    reasons = {s["axis"]: s["reason"] for s in man["skipped_axes"]}
    assert "palette" in reasons and "locked" in reasons["palette"] and "scene" not in reasons
    import zipfile
    readme = zipfile.ZipFile(tmp_path / "ab.zip").read("README.md").decode()
    assert "Axes NOT included" in readme and "palette" in readme


def test_axis_with_no_valid_value_is_reported_as_skipped():
    base = copy.deepcopy(EXAMPLES["sort"]); base["font"] = "comic"; base["texts"]["hook"] = I18N["tr"]["hooks"]["sort"][0]; base["texts"]["cta"] = I18N["tr"]["cta"][0]
    skipped = []
    make_ab_variants(base, axes=["emojis"], language="tr", skipped=skipped)
    assert skipped and skipped[0]["axis"] == "emojis" and "40 tries" in skipped[0]["reason"]


def test_sample_size_advice_does_not_crash_for_rates_near_one():
    rows = {"control": {"impressions": 100000, "clicks": 99500}, "a": {"impressions": 100000, "clicks": 99000}}
    res = abresults.analyze(rows)
    assert any("not possible" in n for n in res["notes"])
    with pytest.raises(ValueError, match="not possible"):
        abresults.required_n_per_arm(0.95, 0.10)
    assert abresults.required_n_per_arm(0.10, 0.20) > 3000

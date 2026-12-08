"""A/B export (single axis rule) and gate descriptor: no browser required."""
import copy
import json
import zipfile

import pytest

from studio.ab import export_ab, make_ab_variants
from studio.example import EXAMPLES
from studio.explain import explain, explain_failures

PREFIX = {"palette": ("theme",), "cta": ("texts.cta",), "hook": ("texts.hook",), "style": ("style",), "scene": ("scene",), "character": ("character",),
          "audio": ("music", "sfx"), "tutorial": ("juice",), "emojis": ("params",), "difficulty": ("params", "difficulty")}


@pytest.mark.parametrize("module", ["tap_score", "memory", "match3", "bottle_sort"])
def test_each_variant_changes_only_its_own_axis(module):
    vs = make_ab_variants(copy.deepcopy(EXAMPLES[module]), seed=3)
    assert vs[0]["id"] == "control" and not vs[0]["diff"]
    assert len(vs) >= 6
    for v in vs[1:]:
        assert v["diff"], v["id"]
        assert all(k.startswith(PREFIX[v["axis"]]) for k in v["diff"]), (v["axis"], list(v["diff"]))


def test_locked_axes_are_skipped():
    vs = make_ab_variants(copy.deepcopy(EXAMPLES["tap_score"]), lock={"palette", "scene"})
    assert not {"palette", "scene"} & {v["axis"] for v in vs}


def test_unknown_axis_rejected():
    with pytest.raises(ValueError):
        make_ab_variants(copy.deepcopy(EXAMPLES["tap_score"]), axes=["nope"])


def test_export_zip_contents(tmp_path):
    out = tmp_path / "ab.zip"
    man = export_ab(copy.deepcopy(EXAMPLES["memory"]), out, axes=["cta", "hook", "style"])
    z = zipfile.ZipFile(out)
    names = set(z.namelist())
    assert {"control.html", "cta.html", "hook.html", "style.html", "manifest.json", "README.md"} <= names
    m = json.loads(z.read("manifest.json"))
    assert [r["id"] for r in m["variants"]] == ["control", "cta", "hook", "style"] and m == json.loads(json.dumps(man))
    assert len({r["sha256"] for r in m["variants"]}) == 4                      # all different files
    assert b"<html" in z.read("cta.html").lower()
    assert "ONE axis" in z.read("README.md").decode()


def test_explain_known_and_unknown_gate():
    e = explain("G6_kontrast[p]", "buton/çevre 2.1, yazı/buton 5.1")
    assert e["orientation"] == "portrait" and "2.1:1" in e["measured"]
    assert "stand out" in e["cause"]
    u = explain("Gzz_yok[l]")
    assert "No explanation" in u["cause"]                                       # no fake description


def test_explain_merges_orientations_and_info():
    ex = explain_failures(["G6_kontrast[p]", "G6_kontrast[l]", "info_G6_siki_3to1[p]"])
    assert len(ex) == 2
    g6 = next(e for e in ex if e["gate"] == "G6_kontrast")
    assert g6["orientation"] == "portrait, landscape"


def test_new_info_gates_have_specific_explanations():
    for key, word in (("info_G18_metin_tasmiyor[p]", "translations"), ("info_G19_viewports", "screen sizes"), ("info_G20_renk_koru[l]", "colour blindness")):
        e = explain(key)
        assert word in e["cause"] and "No explanation" not in e["cause"], key
    assert explain("info_G6_siki_3to1[p]")["cause"].startswith("A stricter")           # old info gate remains in general description

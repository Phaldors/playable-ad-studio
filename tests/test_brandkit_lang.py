"""Brand kit, language support, and text overflow gate (G18, info)."""
import copy
import hashlib
import json

import pytest

from studio.brandkit import BrandKitError, apply_to_brief, theme_from_colors, to_brief_fields
from studio.brief import Brief, locked_axes
from studio.config import font_charset, validate_config
from studio.example import EXAMPLES
from studio.orchestrator import _slug, apply_autofix, validate_draft
from studio.variants import I18N, LANGUAGES, make_variants

BRIEF = {"game_name": "Gleam", "genre": "match", "audience": "all", "tone": "playful", "core_mechanic": "tap stars", "cta_text": "PLAY FREE"}


def test_theme_from_colors_always_passes_contrast():
    for cols in (["#1b2a49", "#ffb703", "#2ecc71"], ["#ffffff", "#fefefe"], ["#777777"], ["#ff00ff", "#00ff00", "#ffff00"]):
        theme, _ = theme_from_colors({"colors": cols})
        raw = copy.deepcopy(EXAMPLES["tap_score"]); raw["theme"] = theme
        cfg, err = validate_config(raw)
        assert cfg is not None, (cols, err)


def test_brand_primary_becomes_background_when_it_already_works():
    theme, fixes = theme_from_colors({"colors": ["#1b2a49", "#ffb703", "#2ecc71"]})
    assert theme["bg"] == "#1b2a49" and theme["accent"] == "#ffb703" and theme["cta_bg"] == "#2ecc71"
    assert fixes == []                                                   # brand colors not changed


def test_low_contrast_kit_is_adjusted_and_reported():
    kit = {"primary": "#888888", "text": "#8a8a8a", "colors": ["#888888", "#898989"]}
    fields = to_brief_fields(kit)
    assert fields["adjusted"]                                            # deviation exists for readability and is stated


def test_short_hex_and_bad_inputs():
    assert theme_from_colors({"colors": ["#123"]})[0]["bg"] == "#112233"
    with pytest.raises(BrandKitError):
        theme_from_colors({"colors": ["red"]})
    with pytest.raises(BrandKitError):
        theme_from_colors({})
    with pytest.raises(BrandKitError):
        to_brief_fields({"colors": ["#123456"], "font": "comic-sans"})


def test_apply_to_brief_precedence_and_palette_lock():
    kit = {"colors": ["#1b2a49", "#ffb703"], "forbidden": ["casino"], "font": "chunky", "tone": "bold", "language": "tr"}
    b = apply_to_brief({**BRIEF, "brand_rules": ["free money"]}, kit)
    assert b.brand_theme and b.preferred_font == "chunky" and b.language == "tr"
    assert b.tone == "playful"                                           # a field written in the brief wins over the kit
    assert sorted(b.brand_rules) == ["casino", "free money"]
    assert "palette" in locked_axes(b)


def test_brand_theme_overrides_llm_theme_in_draft():
    b = apply_to_brief(BRIEF, {"colors": ["#1b2a49", "#ffb703", "#2ecc71"]})
    raw = copy.deepcopy(EXAMPLES["tap_score"]); raw["theme"] = {"bg": "#ffffff", "fg": "#000000", "accent": "#ff0000", "cta_bg": "#0000ff", "cta_fg": "#ffffff"}
    raw["texts"] = {**raw["texts"], "title": b.game_name, "cta": b.cta_text}
    cfg, err = validate_draft(b, "tap_score", raw)
    assert cfg is not None, err
    assert cfg.theme.bg == "#1b2a49"


def test_default_brief_slug_is_unchanged():
    b = Brief.model_validate(BRIEF)
    old = f"gleam-{hashlib.sha256(json.dumps({k: v for k, v in json.loads(b.model_dump_json()).items() if k not in ('language', 'brand_theme', 'store_url')}, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()[:6]}"
    assert _slug(b) == old
    assert _slug(Brief.model_validate({**BRIEF, "language": "tr"})) != _slug(b)


def test_i18n_tables_complete_and_valid():
    modules = {"tap_score", "memory", "catch", "sort", "runner", "drag_drop", "match3", "bottle_sort"}
    for lang, t in I18N.items():
        assert set(t["hooks"]) == modules, lang
        assert len(t["cta"]) == 5
        for c in t["cta"]:
            assert 1 <= len(c) <= 20, c
        for m, hs in t["hooks"].items():
            assert len(hs) == 5
            for h in hs:
                assert 1 <= len(h) <= 60, h
        chars = {ord(ch) for s in t["cta"] + [h for hs in t["hooks"].values() for h in hs] for ch in s if ord(ch) >= 0x20}
        assert any(not chars - font_charset(f) for f in ("rounded", "chunky", "fantasy", "comic", "scifi")), f"{lang}: hiçbir gömülü font tüm harfleri karşılamıyor"


@pytest.mark.parametrize("lang", ["tr", "es", "de"])
def test_variants_use_only_target_language_texts(lang):
    base = copy.deepcopy(EXAMPLES["memory"]); base["texts"]["hook"] = I18N[lang]["hooks"]["memory"][0]; base["texts"]["cta"] = I18N[lang]["cta"][0]
    base["font"] = "comic"
    vs = make_variants(base, 15, seed=2, language=lang)
    hooks = {v["config"]["texts"]["hook"] for v in vs}; ctas = {v["config"]["texts"]["cta"] for v in vs}
    assert len(hooks) > 1
    assert hooks <= set(I18N[lang]["hooks"]["memory"]) and ctas <= set(I18N[lang]["cta"])
    make_variants(base, 3, language="en")                                # state leak: next English call is English


def test_sort_emoji_axis_not_used_for_other_languages():
    base = copy.deepcopy(EXAMPLES["sort"]); base["texts"]["hook"] = I18N["tr"]["hooks"]["sort"][0]; base["texts"]["cta"] = I18N["tr"]["cta"][0]
    base["font"] = "comic"
    for v in make_variants(base, 12, seed=1, language="tr"):
        assert v["config"]["params"]["a_label"] == base["params"]["a_label"]      # English box label not mixed


def test_unknown_language_falls_back_to_english():
    vs = make_variants(copy.deepcopy(EXAMPLES["memory"]), 6, seed=1, language="xx")
    assert {v["config"]["texts"]["cta"] for v in vs} - {EXAMPLES["memory"]["texts"]["cta"]} <= {"PLAY FREE", "PLAY NOW", "INSTALL FREE", "TRY IT NOW", "JOIN THE FUN"}


def test_autofix_switches_font_for_turkish_letters():
    b = Brief.model_validate({**BRIEF, "language": "tr", "game_name": "Yıldız Şöleni", "cta_text": "ÜCRETSİZ OYNA"})
    raw = copy.deepcopy(EXAMPLES["tap_score"]); raw["font"] = "rounded"
    raw["texts"] = {"title": "Yıldız Şöleni", "hook": "Ne kadar hızlısın?", "win": "Harikasın!", "cta": "ÜCRETSİZ OYNA"}
    fixes = apply_autofix(b, raw)
    assert raw["font"] in ("fantasy", "comic") and any(f.startswith("font") for f in fixes)
    cfg, err = validate_draft(b, "tap_score", raw)
    assert cfg is not None, err


def test_preferred_font_is_not_overridden_by_autofix():
    b = Brief.model_validate({**BRIEF, "game_name": "Yıldız Şöleni", "preferred_font": "rounded", "cta_text": "OYNA"})
    raw = copy.deepcopy(EXAMPLES["tap_score"]); raw["font"] = "rounded"; raw["texts"] = {"title": "Yıldız Şöleni", "hook": "Hızlı ol!", "win": "Süper!", "cta": "OYNA"}
    apply_autofix(b, raw)
    assert raw["font"] == "rounded"                                       # customer preference is preserved; validation error is returned explicitly
    assert validate_draft(b, "tap_score", raw)[0] is None


def test_languages_constant():
    assert LANGUAGES == ["en", "tr", "es", "de"]


@pytest.mark.parametrize("lang", ["tr", "es", "de"])
def test_ab_cta_axis_uses_translated_texts(lang):
    from studio.ab import make_ab_variants
    base = copy.deepcopy(EXAMPLES["memory"]); base["font"] = "comic"; base["texts"]["cta"] = I18N[lang]["cta"][0]; base["texts"]["hook"] = I18N[lang]["hooks"]["memory"][0]
    vs = {v["axis"]: v for v in make_ab_variants(base, axes=["cta", "hook"], seed=5, language=lang)[1:]}
    assert vs["cta"]["config"]["texts"]["cta"] in I18N[lang]["cta"] and vs["cta"]["config"]["texts"]["cta"] != base["texts"]["cta"]
    assert vs["hook"]["config"]["texts"]["hook"] in I18N[lang]["hooks"]["memory"]


def _check(raw, tmp_path):
    from playwright.sync_api import sync_playwright
    from studio import gates
    from studio.render import render_html
    cfg, err = validate_config(raw)
    assert cfg is not None, err
    f = tmp_path / "a.html"; f.write_text(render_html(cfg))
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        r = gates.check_file(b, f)
        b.close()
    return r


def test_g18_flags_overflowing_text_and_passes_normal(tmp_path):
    ok = _check(copy.deepcopy(EXAMPLES["memory"]), tmp_path)
    assert ok["flat"]["info_G18_metin_tasmiyor[p]"] and ok["flat"]["info_G18_metin_tasmiyor[l]"]
    long = copy.deepcopy(EXAMPLES["memory"]); long["texts"] = {**long["texts"], "title": "W" * 40, "hook": "W" * 60, "cta": "W" * 20}
    bad = _check(long, tmp_path)
    assert not (bad["flat"]["info_G18_metin_tasmiyor[p]"] and bad["flat"]["info_G18_metin_tasmiyor[l]"]), bad["details"]


# ---- logo ----
def _png(path, size=(80, 40)):
    from PIL import Image
    Image.new("RGBA", size, (200, 30, 30, 255)).save(path, "PNG")


@pytest.fixture
def kitdir(tmp_path, monkeypatch):
    from studio import assets
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")
    d = tmp_path / "kit"; d.mkdir(); _png(d / "logo.png")
    return d


def test_logo_needs_explicit_rights_and_owner(kitdir):
    kit = {"colors": ["#1b2a49", "#ffb703"], "logo": "logo.png"}
    with pytest.raises(BrandKitError, match="rights_confirmed"):
        apply_to_brief(BRIEF, kit, kitdir)
    with pytest.raises(BrandKitError, match="rights_confirmed"):
        apply_to_brief(BRIEF, {**kit, "owner": "Acme", "rights_confirmed": "yes"}, kitdir)       # only real true


def test_logo_goes_into_its_own_pack_with_logo_role(kitdir):
    from studio import assets
    kit = {"name": "Acme", "colors": ["#1b2a49", "#ffb703"], "logo": "logo.png", "owner": "Acme Games", "rights_confirmed": True}
    b = apply_to_brief(BRIEF, kit, kitdir)
    assert b.asset_pack and assets.summary(b.asset_pack)["images"].get("logo") == 1
    from studio.brief import pack_locked_axes
    assert "emojis" not in pack_locked_axes(b)                       # only package containing logo does not lock emoji axis


def test_logo_path_must_stay_inside_kit_dir(kitdir, tmp_path):
    _png(tmp_path / "secret.png")
    kit = {"colors": ["#1b2a49"], "logo": "../secret.png", "owner": "A", "rights_confirmed": True}
    with pytest.raises(BrandKitError, match="kit klasörü"):
        apply_to_brief(BRIEF, kit, kitdir)
    with pytest.raises(BrandKitError, match="bulunamadı|kit klasörü"):
        apply_to_brief(BRIEF, {**kit, "logo": "missing.png"}, kitdir)


def test_logo_conflicts_with_explicit_asset_pack(kitdir):
    kit = {"colors": ["#1b2a49"], "logo": "logo.png", "owner": "A", "rights_confirmed": True}
    with pytest.raises(BrandKitError, match="asset_pack"):
        apply_to_brief({**BRIEF, "asset_pack": "x-1234"}, kit, kitdir)


def test_bad_logo_file_is_rejected(kitdir):
    (kitdir / "bad.png").write_bytes(b"not an image")
    kit = {"colors": ["#1b2a49"], "logo": "bad.png", "owner": "A", "rights_confirmed": True}
    with pytest.raises(BrandKitError, match="logo"):
        apply_to_brief(BRIEF, kit, kitdir)


def test_brand_theme_must_be_a_complete_valid_theme():
    good = {"bg": "#1b2a49", "fg": "#ffffff", "accent": "#ffb703", "cta_bg": "#2ecc71", "cta_fg": "#08210f"}
    assert Brief.model_validate({**BRIEF, "brand_theme": good}).brand_theme["bg"] == "#1b2a49"
    for bad in ({"bg": "#1b2a49"}, {**good, "bg": "red"}, {**good, "fg": 5}, "not a dict", [], {**good, "bg": "javascript:alert(1)"}):
        with pytest.raises(Exception):
            Brief.model_validate({**BRIEF, "brand_theme": bad})
    extra = Brief.model_validate({**BRIEF, "brand_theme": {**good, "extra": "<script>"}}).brand_theme
    assert set(extra) == set(good)                                              # unknown keys are not stored

"""Localization of in-game system text (studio/modules/i18n.js)."""
import copy
import re
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from studio.brief import Brief
from studio.config import validate_config
from studio.example import EXAMPLES
from studio.orchestrator import validate_draft
from studio.render import render_html

STUDIO = Path(__file__).resolve().parent.parent / "studio"


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        yield b
        b.close()


def _page(browser, lang, module="tap_score"):
    raw = copy.deepcopy(EXAMPLES[module]); raw["language"] = lang
    cfg, err = validate_config(raw)
    assert cfg is not None, err
    pg = browser.new_page(viewport={"width": 390, "height": 844})
    pg.set_content(render_html(cfg)); pg.wait_for_timeout(300)
    return pg


def test_language_field_default_and_validation():
    cfg, _ = validate_config(copy.deepcopy(EXAMPLES["tap_score"]))
    assert cfg.language == "en"
    raw = copy.deepcopy(EXAMPLES["tap_score"]); raw["language"] = "xx"
    assert validate_config(raw)[0] is None


def test_draft_takes_language_from_brief():
    b = Brief.model_validate({"game_name": "G", "genre": "g", "audience": "a", "tone": "t", "core_mechanic": "m", "cta_text": "PLAY FREE", "language": "de"})
    raw = copy.deepcopy(EXAMPLES["tap_score"]); raw["texts"] = {**raw["texts"], "title": "G", "cta": "PLAY FREE"}
    cfg, err = validate_draft(b, "tap_score", raw)
    assert cfg is not None, err
    assert cfg.language == "de"


def test_tables_are_complete_and_consistent(browser):
    pg = _page(browser, "en")
    tab = pg.evaluate("I18n.table")
    pg.close()
    assert set(tab) == {"tr", "es", "de"}
    keys = set(tab["tr"])
    for lang, t in tab.items():
        assert set(t) == keys, (lang, set(t) ^ keys)
        for k, v in t.items():
            assert v.strip(), (lang, k)
            assert ("{n}" in k) == ("{n}" in v), (lang, k)          # the placeholder is kept in every language


def test_every_ingame_literal_is_translatable(browser):
    """All English constant strings given to Art.lose / say / Art.text must be in the table (if new text is added without translation, this test fails)."""
    pg = _page(browser, "en"); keys = set(pg.evaluate("Object.keys(I18n.table.tr)")); pg.close()
    pats = [r"Art\.lose\(\s*(['\"])((?:(?!\1).)+)\1", r"\bsay\(\s*(['\"])((?:(?!\1).)+)\1", r"Art\.text\(\s*[^,;]+,\s*[^,;]+,\s*(['\"])([A-Za-z][^'\"]*)\1"]
    missing = []
    for f in (STUDIO / "modules").glob("*.js"):                                  # only modules in the repo; local plugins carry their own translations
        if f.name == "i18n.js":
            continue
        src = f.read_text()
        for pat in pats:
            for m in re.finditer(pat, src):
                lit = m.group(2)
                if re.search(r"[A-Za-z]{3}", lit) and lit not in keys and lit not in ("+1",):
                    missing.append((f.name, lit))
    for k in ("Nice!", "Great!", "Awesome!", "Amazing!", "Unstoppable!"):          # PRAISE table is outside the call format
        assert k in keys
    assert not missing, missing


@pytest.mark.parametrize("lang,lose,say", [("tr", "Canların bitti!", "Neredeyse bitti!"), ("es", "¡Sin vidas!", "¡Casi lo logras!"), ("de", "Keine Leben mehr!", "Fast geschafft!")])
def test_runtime_strings_follow_language(browser, lang, lose, say):
    pg = _page(browser, lang)
    pg.evaluate("Art.lose('Out of lives!')")
    assert pg.evaluate("document.getElementById('hook').textContent") == lose
    assert pg.evaluate("I18n.t('Almost there!')") == say
    assert pg.evaluate("I18n.t('So close! {n} more to go', 3)").count("3") == 1
    pg.close()


def test_english_unchanged_and_unknown_keys_fall_back(browser):
    pg = _page(browser, "en")
    pg.evaluate("Art.lose('Out of lives!')")
    assert pg.evaluate("document.getElementById('hook').textContent") == "Out of lives!"
    assert pg.evaluate("I18n.t('Something new')") == "Something new"
    pg.close()
    tr = _page(browser, "tr")
    assert tr.evaluate("I18n.t('Something new')") == "Something new"      # if no translation, English is shown, no error
    tr.close()


def test_memory_hud_word_is_translated(browser):
    pg = _page(browser, "tr", "memory")
    assert "hamle" in pg.evaluate("document.getElementById('score').textContent")
    pg.close()

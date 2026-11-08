"""Built-in mascot sprites: embedded for the chosen character only, offline, used in the HUD and on the end screen, SVG fallback intact."""
import copy

import pytest

from studio.config import validate_config
from studio.example import EXAMPLES
from studio.mascots import MOODS, sprites_for
from studio.render import render_html


def _cfg(character):
    raw = copy.deepcopy(EXAMPLES["tap_score"]); raw["character"] = character
    cfg, err = validate_config(raw); assert not err, err
    return cfg


@pytest.mark.parametrize("name", ["blob", "cat", "bear", "fox", "robot", "alien", "knight"])
def test_every_builtin_character_has_all_moods(name):
    sp = sprites_for(name)
    assert set(sp) == set(MOODS) and all(v.startswith("data:image/webp;base64,") for v in sp.values())


def test_only_chosen_character_is_embedded_and_size_is_small():
    html = render_html(_cfg("cat"))
    assert html.count('id="ad-mascot"') == 1 and len(sprites_for("cat")["idle"]) < 40_000
    assert render_html(_cfg("none")).count('id="ad-mascot"') == 0
    assert sprites_for("none") == {} and sprites_for("../x") == {} and sprites_for("pack") == {}


def test_sprite_in_hud_and_svg_fallback(tmp_path):
    from playwright.sync_api import sync_playwright
    html = render_html(_cfg("fox"))
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        pg = b.new_page(viewport={"width": 390, "height": 844}); pg.set_content(html); pg.wait_for_timeout(500)
        assert pg.evaluate("!!document.querySelector('#mascot img.mx-img') && document.body.classList.contains('has-sprite')")
        no_sprite = html.replace('id="ad-mascot"', 'id="ad-mascot-off"')       # sprite data missing: the SVG drawing is used instead
        pg2 = b.new_page(viewport={"width": 390, "height": 844}); pg2.set_content(no_sprite); pg2.wait_for_timeout(500)
        assert pg2.evaluate("!!document.querySelector('#mascot svg') && !document.body.classList.contains('has-sprite')")
        b.close()

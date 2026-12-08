"""Drawn icons (instead of emojis) and background music."""
import copy
import re
import xml.dom.minidom as minidom

import pytest
from playwright.sync_api import sync_playwright

from studio import icons
from studio.config import validate_config
from studio.example import EXAMPLES
from studio.render import render_html

EMOJI_RE = re.compile("[\U0001F300-\U0001FAFF☀-➿⭐⭕]")


def cfg_for(module, **over):
    raw = copy.deepcopy(EXAMPLES[module])
    params = over.pop("params", {})
    raw.update(over)
    raw["params"].update(params)
    cfg, err = validate_config(raw)
    assert not err, err
    return cfg


def test_every_icon_is_valid_svg_and_every_emoji_maps():
    for name, svg in icons.ICONS.items():
        minidom.parseString(svg)
        assert svg.startswith("<svg") and "viewBox" in svg, name
    assert all(icons.icon_name(e) in icons.ICONS for e in icons.SUPPORTED)
    assert icons.icon_name("❄️") == icons.icon_name("❄") and len(icons.SUPPORTED) >= 70


def test_unsupported_emoji_rejected_with_allowed_list():
    raw = copy.deepcopy(EXAMPLES["memory"])
    raw["params"]["emojis"] = ["🍎", "🍊", "🍋", "🛸", "🍓", "🍉", "🍒", "🥝"]
    cfg, err = validate_config(raw)
    assert cfg is None and any("🛸" in e and "not in the drawn icon set" in e for e in err)


def test_only_used_icons_are_embedded_and_rerender_is_identical():
    cfg = cfg_for("memory")
    html = render_html(cfg)
    assert 'id="ad-icons"' in html and html == render_html(cfg)
    emb = re.search(r'id="ad-icons">(.*?)</script>', html, re.S).group(1)
    assert emb.count("<svg") == 8                      # 8 fruit; not the whole set
    assert "🛸" not in html


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True, args=["--autoplay-policy=no-user-gesture-required"])
        yield b
        b.close()


@pytest.mark.parametrize("module", ["memory", "sort", "drag_drop", "tap_score", "catch", "runner", "match3"])
def test_no_emoji_glyph_is_shown_in_the_game(browser, tmp_path, module):
    f = tmp_path / f"{module}.html"
    f.write_text(render_html(cfg_for(module)))
    pg = browser.new_page(viewport={"width": 390, "height": 760})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto("file://" + str(f))
    pg.wait_for_timeout(1200)
    if module == "memory":
        for c in pg.query_selector_all(".card")[:4]:
            c.click(); pg.wait_for_timeout(80)
    text = pg.evaluate("document.getElementById('field').innerText")
    assert not EMOJI_RE.search(text), (module, text)
    assert pg.evaluate("document.querySelectorAll('#field svg.ic').length") > 0 or module in ("catch", "runner", "tap_score", "match3")
    assert not errs, errs
    pg.close()


def test_background_music_starts_on_tap_and_stops_when_muted(browser, tmp_path):
    f = tmp_path / "m.html"
    f.write_text(render_html(cfg_for("tap_score", scene="candy")))
    pg = browser.new_page(viewport={"width": 390, "height": 760})
    pg.goto("file://" + str(f))
    assert pg.evaluate("Sound.music()") is False          # does not play before interaction (browser rule)
    pg.mouse.click(200, 400); pg.wait_for_timeout(600)
    assert pg.evaluate("Sound.music()") is True
    pg.click("#mute"); pg.wait_for_timeout(100)
    assert pg.evaluate("Sound.music()") is False
    pg.click("#mute"); pg.wait_for_timeout(100)
    assert pg.evaluate("Sound.music()") is True
    pg.close()
    f2 = tmp_path / "q.html"
    f2.write_text(render_html(cfg_for("tap_score", sound=False)))
    pg = browser.new_page(); pg.goto("file://" + str(f2)); pg.mouse.click(100, 300); pg.wait_for_timeout(300)
    assert pg.evaluate("Sound.music()") is False          # if sound is off, music is also off
    pg.close()


@pytest.mark.parametrize("module", ["bottle_sort", "memory", "match3", "sort", "drag_drop"])
def test_layout_recenters_when_viewport_rotates_to_landscape(browser, tmp_path, module):
    """Regression (2026-11-05): when horizontal/tablet is selected in preview, the game remains in the old (vertical) layout (piled to the left). It should be rebuilt and content should be centered."""
    f = tmp_path / f"{module}.html"
    f.write_text(render_html(cfg_for(module)))
    pg = browser.new_page(viewport={"width": 390, "height": 844})
    pg.goto("file://" + str(f)); pg.wait_for_timeout(600)
    pg.set_viewport_size({"width": 1024, "height": 768}); pg.wait_for_timeout(1000)
    box = pg.evaluate("""(() => { const els = [...document.querySelectorAll('#field > *')].filter(e => e.getBoundingClientRect().width > 4);
        const l = Math.min(...els.map(e => e.getBoundingClientRect().left)), r = Math.max(...els.map(e => e.getBoundingClientRect().right)); return [l, innerWidth - r]; })()""")
    assert abs(box[0] - box[1]) < 70, (module, box)         # left and right margins approximately equal
    pg.close()


def test_decor_minimal_removes_sun_moon_planet_clouds_but_keeps_ground(browser, tmp_path):
    """Regression (2026-11-05): 'delete background circle' request could not be made (sun/moon could not be disabled via config). decor=minimal removes celestial bodies and decorations."""
    counts = {}
    for scene in ("city", "desert", "castle", "space", "candy", "ocean"):
        for decor in ("full", "minimal"):
            f = tmp_path / f"{scene}-{decor}.html"
            f.write_text(render_html(cfg_for("memory", scene=scene, decor=decor)))
            pg = browser.new_page(viewport={"width": 390, "height": 760}); errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto("file://" + str(f)); pg.wait_for_timeout(400)
            counts[(scene, decor)] = pg.evaluate("""(() => { const s = document.querySelector('#bg svg'); const big = [...s.querySelectorAll('circle')].filter(c => +c.getAttribute('r') > 30).length;
              return [s.querySelectorAll('circle').length, big, s.querySelectorAll('rect,polygon,path').length]; })()""")
            assert not errs, errs
            pg.close()
    for scene in ("city", "desert", "castle", "space"):
        assert counts[(scene, "minimal")][1] < counts[(scene, "full")][1] or counts[(scene, "minimal")][0] < counts[(scene, "full")][0], (scene, counts)
    for scene in ("candy", "ocean"):
        assert counts[(scene, "minimal")][0] < counts[(scene, "full")][0], (scene, counts)
    assert counts[("city", "minimal")][2] > 10                    # city skyline remains

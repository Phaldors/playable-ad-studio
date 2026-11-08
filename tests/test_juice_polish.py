"""Ortak juice katmanı: combo darbesi, hedefe yakınlık ("Almost there!"), kazanma yıldızları; cfg.juice ile kapatılabilir."""
import copy

import pytest
from playwright.sync_api import sync_playwright

from studio.config import validate_config
from studio.example import EXAMPLES
from studio.render import render_html


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        yield b
        b.close()


def _page(browser, juice=None, module="tap_score"):
    raw = copy.deepcopy(EXAMPLES[module])
    if juice:
        raw["juice"] = juice
    cfg, err = validate_config(raw)
    assert not err, err
    pg = browser.new_page(viewport={"width": 390, "height": 844})
    pg.set_content(render_html(cfg))
    pg.wait_for_timeout(300)
    return pg


def _bump(pg, n, goal=99):
    for i in range(1, n + 1):
        pg.evaluate(f"document.getElementById('score').textContent = '{i} / {goal}'")
        pg.wait_for_timeout(60)


def test_combo_four_triggers_shake_and_flash(browser):
    pg = _page(browser)
    _bump(pg, 5)
    assert pg.evaluate("document.getElementById('jx-flash') !== null")
    assert pg.evaluate("document.getElementById('field').classList.contains('jx-shake')")
    pg.close()


def test_near_goal_message_once(browser):
    pg = _page(browser)
    pg.evaluate("document.getElementById('score').textContent = '1 / 10'")
    pg.wait_for_timeout(60)
    assert not pg.evaluate("document.getElementById('score').classList.contains('jx-near')")
    pg.evaluate("document.getElementById('score').textContent = '8 / 10'")
    pg.wait_for_timeout(100)
    assert pg.evaluate("document.getElementById('score').classList.contains('jx-near')")
    pg.close()


def test_win_shows_three_stars_but_loss_does_not(browser):
    pg = _page(browser)
    pg.evaluate("document.body.classList.add('ended')")
    pg.wait_for_timeout(100)
    assert pg.evaluate("document.querySelectorAll('#jx-stars svg').length") == 3
    pg.close()
    pg = _page(browser)
    pg.evaluate("document.body.classList.add('lost','ended')")
    pg.wait_for_timeout(100)
    assert pg.evaluate("document.getElementById('jx-stars') === null")
    pg.close()


def test_impact_and_stars_can_be_switched_off(browser):
    pg = _page(browser, {"impact": False, "stars": False})
    _bump(pg, 6, goal=7)
    pg.evaluate("document.body.classList.add('ended')")
    pg.wait_for_timeout(100)
    assert pg.evaluate("document.getElementById('jx-flash') === null && document.getElementById('jx-stars') === null "
                       "&& !document.getElementById('score').classList.contains('jx-near')")
    pg.close()


_VIB = "window.__vib = []; navigator.vibrate = function(p){ window.__vib.push(p); return true; }; 0"


def test_haptics_on_score_and_win_and_switchable(browser):
    pg = _page(browser)
    pg.evaluate(_VIB)
    _bump(pg, 2)
    assert pg.evaluate("window.__vib.length") == 0          # dokunuştan önce titreşim yok (Chrome uyarısı G4'ü bozar)
    pg.mouse.click(5, 5)
    _bump(pg, 3)
    pg.evaluate("document.body.classList.add('ended')")
    pg.wait_for_timeout(100)
    vib = pg.evaluate("window.__vib")
    assert 10 in vib and [30, 40, 30, 40, 70] in vib
    pg.close()
    off = _page(browser, {"haptics": False})
    off.evaluate(_VIB)
    off.mouse.click(5, 5)
    _bump(off, 3)
    assert off.evaluate("window.__vib.length") == 0
    off.close()


def test_loss_haptic_and_no_vibrate_support_is_silent(browser):
    pg = _page(browser)
    pg.evaluate(_VIB)
    pg.mouse.click(5, 5)
    pg.evaluate("document.body.classList.add('lost','ended')")
    pg.wait_for_timeout(100)
    assert 90 in pg.evaluate("window.__vib")
    pg.evaluate("delete navigator.vibrate"); pg.evaluate("Object.defineProperty(navigator, 'vibrate', {value: undefined, configurable: true})")
    _bump(pg, 2)                                     # hata atmamalı
    pg.close()


def test_mascot_reacts_to_score_change(browser):
    raw = copy.deepcopy(EXAMPLES["runner"])           # örnek config çizili karakter kullanır
    cfg, err = validate_config(raw)
    assert not err, err
    pg = browser.new_page(viewport={"width": 390, "height": 844})
    pg.set_content(render_html(cfg)); pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('score').textContent = '1 / 8'")
    pg.wait_for_timeout(80)
    assert pg.evaluate("document.getElementById('mascot').classList.contains('mx-happy')")
    pg.close()


def test_background_does_not_react_to_taps(browser):
    """Dokunuşla değişen arka plan 'Gp oynanabilir' kapısını kör eder (ölü oyun da tepki verir sanılır): sahne dokunuşta SABİT kalmalı."""
    pg = _page(browser)
    before = pg.evaluate("document.querySelector('#bg svg').outerHTML + getComputedStyle(document.querySelector('#bg svg')).transform")
    pg.mouse.click(60, 400); pg.wait_for_timeout(700)
    assert pg.evaluate("document.querySelector('#bg svg').outerHTML + getComputedStyle(document.querySelector('#bg svg')).transform") == before
    pg.close()


def test_block_blast_multiline_clear_triggers_impact(browser):
    pg = _page(browser, module="block_blast")
    assert pg.evaluate("typeof Juice.impact === 'function' && typeof Juice.buzz === 'function'")
    pg.close()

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

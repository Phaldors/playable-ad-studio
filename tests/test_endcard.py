"""End card (icon + game name): appears on win and loss, does not cover CTA, does not overflow screen, is closable, does not appear if logo exists."""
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


def page(browser, vw=390, vh=844, module="tap_score", juice=None, title=None):
    raw = copy.deepcopy(EXAMPLES[module])
    if juice:
        raw["juice"] = juice
    if title:
        raw["texts"] = {**raw["texts"], "title": title}
    cfg, err = validate_config(raw)
    assert cfg is not None, err
    pg = browser.new_page(viewport={"width": vw, "height": vh}); pg.set_content(render_html(cfg)); pg.wait_for_timeout(400)
    return pg


def end(pg, lost=False):
    pg.evaluate("document.body.classList.add(" + ("'lost'," if lost else "") + "'ended')"); pg.wait_for_timeout(700)


@pytest.mark.parametrize("lost", [False, True])
def test_card_shows_title_and_icon_on_win_and_loss(browser, lost):
    pg = page(browser); assert pg.evaluate("document.getElementById('jx-end') === null")        # not present during game
    end(pg, lost)
    assert pg.evaluate("document.querySelector('#jx-end .jx-name').textContent") == EXAMPLES["tap_score"]["texts"]["title"]
    assert pg.evaluate("document.querySelector('#jx-end .jx-ico').innerHTML.length") > 20       # drawn icon (svg) or initial
    pg.close()


@pytest.mark.parametrize("vw,vh", [(390, 844), (844, 390), (320, 568), (768, 1024)])
def test_card_never_covers_the_cta_and_stays_on_screen(browser, vw, vh):
    pg = page(browser, vw, vh, title="A Rather Long Game Title Indeed")
    end(pg)
    r = pg.evaluate("""(() => { const c = document.getElementById('cta').getBoundingClientRect(), e = document.getElementById('jx-end').getBoundingClientRect();
        return {cta: [c.left, c.top, c.right, c.bottom], card: [e.left, e.top, e.right, e.bottom], w: innerWidth, h: innerHeight}; })()""")
    c, e = r["cta"], r["card"]
    overlap = not (e[2] <= c[0] or e[0] >= c[2] or e[3] <= c[1] or e[1] >= c[3])
    assert not overlap, r
    assert e[0] >= -0.5 and e[2] <= r["w"] + 0.5 and e[3] <= r["h"] + 0.5, r
    assert pg.evaluate("getComputedStyle(document.getElementById('jx-end')).pointerEvents") == "none"
    pg.close()


def test_card_does_not_block_the_cta_tap(browser):
    pg = page(browser); end(pg)
    r = pg.evaluate("""(() => { const c = document.getElementById('cta').getBoundingClientRect(), t = document.elementFromPoint(c.left + c.width / 2, c.top + c.height / 2); return t === document.getElementById('cta') || document.getElementById('cta').contains(t); })()""")
    assert r
    pg.close()


def test_switch_off_and_logo_suppress_the_card(browser):
    off = page(browser, juice={"endcard": False}); end(off)
    assert off.evaluate("document.getElementById('jx-end') === null"); off.close()
    pg = page(browser)
    pg.evaluate("Assets.has = function(r){ return r === 'logo'; }")                              # artist logo exists: assets.js shows it, this card does not appear
    end(pg)
    assert pg.evaluate("document.getElementById('jx-end') === null"); pg.close()


def test_card_appears_only_once(browser):
    pg = page(browser); end(pg)
    pg.evaluate("document.body.classList.remove('ended'); document.body.classList.add('ended')"); pg.wait_for_timeout(300)
    assert pg.evaluate("document.querySelectorAll('#jx-end').length") == 1
    pg.close()

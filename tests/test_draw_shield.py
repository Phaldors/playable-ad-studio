"""Draw Shield: schema, seeded plan, physics (no drawing loses, drawing a roof wins, flat roof partially), ink budget, drawing with real pointer, idle stillness, i18n, variants."""
import copy

import pytest
from playwright.sync_api import sync_playwright

from studio.config import validate_config
from studio.example import EXAMPLES
from studio.render import render_html
from studio.variants import make_variants


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        yield b
        b.close()


def page(browser, vw=390, vh=844, seed=None, manual=True, juice=None, language=None, **params):
    raw = copy.deepcopy(EXAMPLES["draw_shield"]); raw["params"].update(params)
    if seed is not None:
        raw["seed"] = seed
    raw["juice"] = juice if juice is not None else {"hand": False}
    if language:
        raw["language"] = language
    cfg, err = validate_config(raw)
    assert cfg is not None, err
    pg = browser.new_page(viewport={"width": vw, "height": vh}); pg.set_content(render_html(cfg)); pg.wait_for_timeout(350)
    if manual:
        pg.evaluate("window.__ad.manual(true)")
    return pg


def tent(pg, k=0.27, top=0.2, drop=0.09):
    h = pg.evaluate("window.__ad.hero()"); W = pg.evaluate("window.__ad.W"); H = pg.evaluate("window.__ad.H")
    return [[h["x"] - W * k, h["y"] - H * (top - drop)], [h["x"], h["y"] - H * top], [h["x"] + W * k, h["y"] - H * (top - drop)]]


def test_schema_rules():
    base = copy.deepcopy(EXAMPLES["draw_shield"])
    for bad in ({"count": 2}, {"count": 11}, {"gap_ms": 300}, {"ink": 50}, {"ink": 400}, {"hero": ["🐱", "🐶"]}, {"hazard": ["🐱"]}, {"hero": ["🥇"]}, {"count": 10, "gap_ms": 1400}):
        raw = copy.deepcopy(base); raw["params"].update(bad)
        assert validate_config(raw)[0] is None, bad


def test_plan_is_deterministic(browser):
    a, b = page(browser, seed=3), page(browser, seed=3)
    for p in (a, b):
        p.evaluate("window.__ad.stroke([[5,5]]); window.__ad.sim(4000)")
    assert a.evaluate("window.__ad.hazards()") == b.evaluate("window.__ad.hazards()")             # same seed, same trajectory
    c = page(browser, seed=4); c.evaluate("window.__ad.stroke([[5,5]]); window.__ad.sim(4000)")
    assert c.evaluate("window.__ad.hazards()") != a.evaluate("window.__ad.hazards()")
    for p in (a, b, c):
        p.close()


@pytest.mark.parametrize("seed", range(8))
def test_drawing_nothing_always_loses(browser, seed):
    pg = page(browser, seed=seed)
    pg.evaluate("window.__ad.stroke([[5, 5]]); window.__ad.sim(14000)")                           # small dot in the corner: no shield
    assert pg.evaluate("window.__ad.over()") and not pg.evaluate("window.__ad.solved()")
    pg.close()


@pytest.mark.parametrize("seed", range(8))
def test_the_intended_tent_shield_always_wins(browser, seed):
    pg = page(browser, seed=seed)
    pg.evaluate(f"window.__ad.stroke({tent(pg)}); window.__ad.sim(14000)")
    assert pg.evaluate("window.__ad.solved()") and pg.evaluate("window.__ad.safe()") == 6
    pg.close()


def test_a_poor_shield_is_not_always_enough(browser):
    wins = 0
    for seed in range(8):
        pg = page(browser, seed=seed)
        h = pg.evaluate("window.__ad.hero()"); W = pg.evaluate("window.__ad.W"); H = pg.evaluate("window.__ad.H")
        pg.evaluate(f"window.__ad.stroke({[[h['x'] - W * 0.3, h['y'] - H * 0.2], [h['x'] + W * 0.3, h['y'] - H * 0.2]]}); window.__ad.sim(14000)")
        wins += pg.evaluate("window.__ad.solved()")
        pg.close()
    assert 0 < wins < 8, wins                                                                     # flat roof sometimes enough sometimes not: requires skill


def test_ink_budget_is_enforced(browser):
    pg = page(browser, ink=100)
    total = pg.evaluate("window.__ad.inkLeft()")
    assert total == pytest.approx(390, abs=1)
    pg.evaluate("window.__ad.stroke([[0, 300], [390, 300], [0, 330], [390, 330], [0, 360], [390, 360]])")   # ~2300 px requested
    assert pg.evaluate("window.__ad.inkLeft()") < 1
    pg.close()


def test_nothing_moves_before_the_first_stroke_ends(browser):
    pg = page(browser, manual=False)
    a = pg.screenshot(); pg.wait_for_timeout(1800)
    assert a == pg.screenshot() and not pg.evaluate("window.__ad.started()")
    assert all(h["st"] == "wait" for h in pg.evaluate("window.__ad.hazards()"))
    pg.close()


def test_real_pointer_drawing_works_and_starts_the_fall(browser):
    pg = page(browser, manual=False)
    pts = tent(pg)
    box = pg.evaluate("(() => { const r = document.querySelector('.ds-ink').getBoundingClientRect(); return [r.left, r.top]; })()")
    pg.mouse.move(box[0] + pts[0][0], box[1] + pts[0][1]); pg.mouse.down()
    for a, b in zip(pts, pts[1:]):
        for t in range(1, 11):
            pg.mouse.move(box[0] + a[0] + (b[0] - a[0]) * t / 10, box[1] + a[1] + (b[1] - a[1]) * t / 10)
    assert not pg.evaluate("window.__ad.started()")                                                # does not start until finger is lifted
    pg.mouse.up(); pg.wait_for_timeout(300)
    assert pg.evaluate("window.__ad.started()") and pg.evaluate("window.__ad.inkLeft()") < 858 - 200
    pg.wait_for_timeout(9000)                                                                       # real-time loop also wins with the roof
    assert pg.evaluate("window.__ad.solved()")
    pg.close()


def test_canvas_blocks_browser_scrolling_for_touch_drawing(browser):
    pg = page(browser)
    assert pg.evaluate("getComputedStyle(document.querySelector('.ds-ink')).touchAction") == "none"        # page should not scroll on a real phone
    pg.close()


def test_losing_shows_message_and_translation(browser):
    pg = page(browser, language="tr")
    pg.evaluate("window.__ad.stroke([[5, 5]]); window.__ad.sim(14000)"); pg.wait_for_timeout(700)
    assert pg.evaluate("document.body.classList.contains('lost')") and pg.evaluate("document.getElementById('hook').textContent") == "Kahraman vuruldu!"
    pg.close()


@pytest.mark.parametrize("vw,vh", [(320, 568), (844, 390), (768, 1024)])
def test_layout_fits(browser, vw, vh):
    pg = page(browser, vw, vh)
    r = pg.evaluate("(() => { const h = document.querySelector('.ds-hero').getBoundingClientRect(); return [h.left, h.top, h.right, h.bottom, innerWidth, innerHeight, document.scrollingElement.scrollWidth]; })()")
    assert r[0] >= 0 and r[2] <= r[4] and r[3] <= r[5] and r[6] <= r[4] + 1, r
    pg.close()


def test_variants_are_valid_and_vary():
    vs = make_variants(copy.deepcopy(EXAMPLES["draw_shield"]), 15, seed=3)
    assert len(vs) == 15 and len({str(v["config"]["params"]) for v in vs}) > 3
    assert all(validate_config(v["config"])[0] is not None for v in vs)

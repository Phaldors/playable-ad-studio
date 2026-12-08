"""Odd One Out module: schema rules, seeded turn plan, gameplay (correct/wrong touch, growth, win/loss), variants. Built-in gate tests run separately with SPEC.example."""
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


def page(browser, vw=390, vh=844, juice=None, **params):
    raw = copy.deepcopy(EXAMPLES["odd_one"]); raw["params"].update(params)
    if juice:
        raw["juice"] = juice
    cfg, err = validate_config(raw)
    assert cfg is not None, err
    pg = browser.new_page(viewport={"width": vw, "height": vh}); pg.set_content(render_html(cfg)); pg.wait_for_timeout(500)
    return pg


def click(pg, y, x):
    r = pg.evaluate(f"window.__ad.rect({y},{x})"); pg.mouse.click(r["x"], r["y"]); pg.wait_for_timeout(60)


def wrong_cell(pg):
    o = pg.evaluate("window.__ad.odd()"); s = pg.evaluate("window.__ad.side()")
    return (0, 0) if o != [0, 0] else (0, s - 1)


def test_schema_rules():
    base = copy.deepcopy(EXAMPLES["odd_one"])
    for bad in ({"rounds": 3}, {"lives": 1}, {"start": 2}, {"max_side": 7}, {"pairs": [["🍎", "🍏"]]}, {"pairs": [["🍎"], ["🍊", "🍋"]]}, {"pairs": [["🍎", "🍎"], ["🍊", "🍋"]]}, {"start": 4, "max_side": 4, "pairs": [["🍎", "🍏"], ["🍊", "🍋"], ["🍇", "🍒"], ["🔵", "🟣"], ["🟢", "🟡"], ["🔴", "🟠"]]}):
        raw = copy.deepcopy(base); raw["params"].update(bad)
        assert validate_config(raw)[0] is None, bad
    raw = copy.deepcopy(base); raw["params"].update(start=4, max_side=4)
    assert validate_config(raw)[0] is not None
    raw = copy.deepcopy(base); raw["params"]["max_side"] = 3; raw["params"]["start"] = 4
    assert validate_config(raw)[0] is None                                                     # max_side >= start


def test_plan_is_deterministic_and_grows_every_two_rounds(browser):
    a, b = page(browser), page(browser)
    pa, pb = a.evaluate("window.__ad.plan()"), b.evaluate("window.__ad.plan()")
    assert pa == pb and len(pa) == 6
    assert [p["side"] for p in pa] == [3, 3, 4, 4, 5, 5]                                        # start 3, +1 in both rounds, max max_side 5
    assert all(0 <= p["at"] < p["side"] ** 2 and p["base"] != p["odd"] for p in pa)
    other = copy.deepcopy(EXAMPLES["odd_one"]); other["seed"] = 99
    c = browser.new_page(); c.set_content(render_html(validate_config(other)[0])); c.wait_for_timeout(400)
    assert c.evaluate("window.__ad.plan()") != pa                                               # different seed different game
    for p in (a, b, c):
        p.close()


def test_exactly_one_cell_differs_and_grid_matches_side(browser):
    pg = page(browser)
    side = pg.evaluate("window.__ad.side()")
    html = pg.evaluate("[...document.querySelectorAll('.od-c')].map(e => e.innerHTML)")
    assert len(html) == side * side and len(set(html)) == 2
    counts = sorted(html.count(h) for h in set(html))
    assert counts == [1, side * side - 1]
    pg.close()


def test_solving_every_round_wins(browser):
    pg = page(browser)
    for _ in range(6):
        o = pg.evaluate("window.__ad.odd()"); click(pg, o[0], o[1]); pg.wait_for_timeout(560)
    assert pg.evaluate("window.__ad.solved()") and pg.evaluate("document.getElementById('score').textContent") == "6 / 6"
    assert pg.evaluate("document.getElementById('cta').classList.contains('pulse')") and pg.evaluate("window.__ad.lives()") == 3
    pg.close()


def test_wrong_taps_cost_lives_then_lose(browser):
    pg = page(browser, lives=2)
    y, x = wrong_cell(pg)
    click(pg, y, x); assert pg.evaluate("window.__ad.lives()") == 1 and not pg.evaluate("window.__ad.over()")
    click(pg, y, x); assert pg.evaluate("window.__ad.lives()") == 0 and pg.evaluate("window.__ad.over()")
    assert pg.evaluate("document.body.classList.contains('lost')")
    o = pg.evaluate("window.__ad.odd()"); click(pg, o[0], o[1])
    assert not pg.evaluate("window.__ad.solved()")                                              # no score after losing
    pg.close()


def test_taps_are_ignored_while_the_next_round_loads(browser):
    pg = page(browser)
    o = pg.evaluate("window.__ad.odd()")
    click(pg, o[0], o[1])                                                                       # correct: 480 ms transition starts
    y, x = (0, 0)
    pg.evaluate(f"window.__ad.tap({y}, {x})")                                                   # wrong touch during transition does not count
    assert pg.evaluate("window.__ad.lives()") == 3 and pg.evaluate("window.__ad.found()") == 1
    pg.close()


def test_idle_page_does_not_change_before_first_tap(browser):
    pg = page(browser, juice={"hand": False})                                                   # tutorial hand disappears after 1.4s (by design, permitted); main rule: the game itself does not move
    a = pg.screenshot(); pg.wait_for_timeout(1800); b = pg.screenshot()
    assert a == b
    pg.close()


@pytest.mark.parametrize("vw,vh", [(320, 568), (844, 390), (768, 1024)])
def test_board_fits_inside_the_viewport(browser, vw, vh):
    pg = page(browser, vw, vh, start=4, max_side=6)
    for _ in range(5):
        r = pg.evaluate("(() => { const b = document.querySelector('.od-board').getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom, innerWidth, innerHeight, document.scrollingElement.scrollWidth]; })()")
        assert r[0] >= -0.5 and r[2] <= r[4] + 0.5 and r[3] <= r[5] + 0.5 and r[6] <= r[4] + 1, r
        o = pg.evaluate("window.__ad.odd()"); click(pg, o[0], o[1]); pg.wait_for_timeout(560)
    pg.close()


def test_variants_are_valid_and_vary():
    vs = make_variants(copy.deepcopy(EXAMPLES["odd_one"]), 15, seed=4)
    assert len(vs) == 15
    assert len({str(v["config"]["params"]) for v in vs}) > 3
    for v in vs:
        assert validate_config(v["config"])[0] is not None

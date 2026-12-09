"""Match-3: swap by swiping (drag-and-drop), tap-tap fallback, and swallowing of fake clicks. With real mouse dragging."""
import copy

import pytest
from playwright.sync_api import sync_playwright

from studio.config import validate_config
from studio.example import EXAMPLES
from studio.render import render_html

# (0,2)<->(1,2) move makes a 4-match on top row (same board as test_new_mechanics.M3_FOUR)
BOARD = [[0, 0, 1, 0, 2], [2, 3, 0, 3, 1], [1, 2, 3, 2, 3], [3, 1, 2, 1, 2], [2, 3, 1, 3, 1]]


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        yield b
        b.close()


def _page(browser, tmp_path, w=390, h=844, board=BOARD):
    raw = copy.deepcopy(EXAMPLES["match3"])
    raw["params"]["ice"] = 0
    raw["juice"] = {"hand": False}
    cfg, err = validate_config(raw)
    assert not err, err
    f = tmp_path / "m3drag.html"
    f.write_text(render_html(cfg))
    pg = browser.new_page(viewport={"width": w, "height": h})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f.as_uri())
    pg.wait_for_timeout(300)
    pg.evaluate(f"__ad.setKinds({board})")
    return pg, errs


def _settle(pg):
    """Wait until the board has finished animating, however slowly a loaded machine runs it (a fixed wait was flaky)."""
    pg.wait_for_timeout(300)
    pg.wait_for_function("!__ad.busy()", timeout=20000)
    pg.wait_for_timeout(300)


def _drag(pg, cell, dx, dy, steps=5):
    p = pg.evaluate(f"__ad.rect({cell[0]},{cell[1]})")
    pg.mouse.move(p["x"], p["y"]); pg.mouse.down()
    pg.mouse.move(p["x"] + dx / 2, p["y"] + dy / 2, steps=steps)
    pg.mouse.move(p["x"] + dx, p["y"] + dy, steps=steps)
    pg.mouse.up()


def _size(pg):
    r0, r1 = pg.evaluate("__ad.rect(0,0)"), pg.evaluate("__ad.rect(0,1)")
    return r1["x"] - r0["x"]


def test_dragging_a_tile_down_swaps_it_and_spends_one_move(browser, tmp_path):
    pg, errs = _page(browser, tmp_path)
    m0 = pg.evaluate("__ad.moves()")
    _drag(pg, (0, 2), 0, _size(pg) * 0.8)
    pg.wait_for_function(f"__ad.moves() < {m0} && __ad.score() > 0 && __ad.boosters().length > 0", timeout=20000)   # wait for the result, not for a fixed time: a loaded machine animates slower
    pg.wait_for_timeout(600)                                 # a second, wrongly counted move would show up here
    assert pg.evaluate("__ad.moves()") == m0 - 1            # move counted once (fake click did not double count)
    assert pg.evaluate("__ad.score()") > 0
    assert [b["b"] for b in pg.evaluate("__ad.boosters()")] == ["col"]
    assert not errs, errs
    pg.close()


@pytest.mark.parametrize("cell,dx,dy,partner", [((1, 2), 0, -1, (0, 2)), ((0, 2), 0, 1, (1, 2)), ((0, 1), 1, 0, (0, 2)), ((0, 3), -1, 0, (0, 2)), ((1, 1), 1, 0, (1, 2)), ((2, 2), 0, -1, (1, 2))])
def test_a_swipe_in_every_direction_gives_exactly_the_same_result_as_tapping_the_two_tiles(browser, tmp_path, cell, dx, dy, partner):
    """Same board, same two pieces: swipe and tap-tap must yield the same number of moves and the same board (whether valid or invalid)."""
    pg, errs = _page(browser, tmp_path)
    s = _size(pg)
    _drag(pg, cell, dx * s * 0.8, dy * s * 0.8)
    _settle(pg)
    swiped = (pg.evaluate("__ad.moves()"), pg.evaluate("__ad.kinds()"), pg.evaluate("__ad.score()"))
    pg.close()
    pg, errs2 = _page(browser, tmp_path)
    pg.evaluate(f"__ad.tap({cell[0]},{cell[1]})"); pg.evaluate(f"__ad.tap({partner[0]},{partner[1]})")
    _settle(pg)
    tapped = (pg.evaluate("__ad.moves()"), pg.evaluate("__ad.kinds()"), pg.evaluate("__ad.score()"))
    pg.close()
    assert swiped == tapped
    assert not errs and not errs2


def test_a_short_drag_does_not_swap_and_a_tap_still_selects(browser, tmp_path):
    pg, errs = _page(browser, tmp_path)
    m0 = pg.evaluate("__ad.moves()")
    _drag(pg, (0, 2), 0, _size(pg) * 0.1)                    # below threshold: no swap, it selects like a normal tap
    pg.wait_for_timeout(500)
    assert pg.evaluate("__ad.moves()") == m0
    assert pg.evaluate("document.querySelectorAll('.tile.sel').length") == 1
    pg.close()


def test_an_invalid_swipe_swaps_back_and_costs_no_move(browser, tmp_path):
    pg, errs = _page(browser, tmp_path)
    before = pg.evaluate("__ad.kinds()")
    m0 = pg.evaluate("__ad.moves()")
    _drag(pg, (4, 0), _size(pg) * 0.8, 0)                   # (4,0)<->(4,1): no match
    pg.wait_for_timeout(1100)
    assert pg.evaluate("__ad.moves()") == m0
    assert pg.evaluate("__ad.kinds()") == before
    assert not errs, errs
    pg.close()


def test_swiping_off_the_board_edge_does_nothing(browser, tmp_path):
    pg, errs = _page(browser, tmp_path)
    m0 = pg.evaluate("__ad.moves()")
    _drag(pg, (0, 0), -_size(pg) * 0.9, 0)                   # left edge: no neighbor
    _drag(pg, (0, 0), 0, -_size(pg) * 0.9)                   # top edge
    pg.wait_for_timeout(600)
    assert pg.evaluate("__ad.moves()") == m0 and not pg.evaluate("__ad.busy()")
    assert not errs, errs
    pg.close()


def test_the_old_tap_tap_way_still_works(browser, tmp_path):
    pg, errs = _page(browser, tmp_path)
    m0 = pg.evaluate("__ad.moves()")
    pg.evaluate("__ad.tap(0,2)"); pg.evaluate("__ad.tap(1,2)")
    pg.wait_for_timeout(1000)
    assert pg.evaluate("__ad.moves()") == m0 - 1
    pg.close()


def test_touch_scrolling_is_disabled_on_the_board(browser, tmp_path):
    pg, _ = _page(browser, tmp_path)
    assert pg.evaluate("getComputedStyle(document.getElementById('field')).touchAction") == "none"
    pg.close()

"""Duration model: every game must have a model (don't forget when adding new games), direction/consistency, and comparison with REAL bot in three new games.
What bot comparison validates: that the model correctly counts the GAME'S MANDATORY WAITS (transitions, hazard schedule). Human spends 0.6/1.0 sec per action
DOES NOT VALIDATE: bot uses the same assumption as latency. Therefore, output remains a 'prediction'."""
import copy
import time

import pytest
from playwright.sync_api import sync_playwright

from studio.config import validate_config
from studio.duration import A_FAST, A_TYP, MODELS, TARGET_S, estimate, table
from studio.example import EXAMPLES
from studio.registry import BUILTIN_INFO
from studio.render import render_html


def test_every_example_game_has_a_duration_model():
    missing = sorted((set(EXAMPLES) & set(BUILTIN_INFO)) - set(MODELS))   # local (git-ignored) plugin modules are out of scope
    assert not missing, f"duration model missing for: {missing} (add one in studio/duration.py)"


def test_estimates_are_ordered_and_positive():
    for m, c in EXAMPLES.items():
        if m not in BUILTIN_INFO:
            continue
        e = estimate(c)
        assert 0 < e["fast_s"] <= e["typical_s"], (m, e)
        assert e["within_target"] == (e["fast_s"] <= TARGET_S)


def test_unknown_module_has_an_explicit_note_not_a_guess():
    e = estimate({"module": "brand_new", "params": {}})
    assert e["fast_s"] is None and "no duration model" in e["note"]


def test_more_work_takes_longer():
    a, b = copy.deepcopy(EXAMPLES["memory"]), copy.deepcopy(EXAMPLES["memory"])
    b["params"]["pairs"] = a["params"]["pairs"] + 2
    assert estimate(b)["typical_s"] > estimate(a)["typical_s"]
    c, d = copy.deepcopy(EXAMPLES["odd_one"]), copy.deepcopy(EXAMPLES["odd_one"])
    d["params"]["rounds"] = c["params"]["rounds"] + 2
    assert estimate(d)["fast_s"] > estimate(c)["fast_s"]
    e, f = copy.deepcopy(EXAMPLES["draw_shield"]), copy.deepcopy(EXAMPLES["draw_shield"])
    f["params"]["gap_ms"] = e["params"]["gap_ms"] + 400
    assert estimate(f)["fast_s"] > estimate(e)["fast_s"]


def test_table_lists_every_game_and_states_the_limits():
    t = table(EXAMPLES)
    assert all(f"| {m} |" in t for m in EXAMPLES) and "not measurements" in t and f"{A_FAST} s" in t and f"{A_TYP} s" in t


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        yield b
        b.close()


def bot_time(b, mod, delay):
    raw = copy.deepcopy(EXAMPLES[mod]); raw["juice"] = {"hand": False}
    pg = b.new_page(viewport={"width": 390, "height": 844}); pg.set_content(render_html(validate_config(raw)[0])); pg.wait_for_timeout(500)
    t0 = time.perf_counter()
    if mod == "odd_one":
        for _ in range(raw["params"]["rounds"]):
            pg.wait_for_timeout(int(delay * 1500))
            o = pg.evaluate("window.__ad.odd()"); r = pg.evaluate(f"window.__ad.rect({o[0]},{o[1]})"); pg.mouse.click(r["x"], r["y"]); pg.wait_for_timeout(520)
    elif mod == "gate_rush":
        for k in pg.evaluate("window.__ad.best()"):
            pg.wait_for_timeout(int(delay * 1000)); r = pg.evaluate(f"window.__ad.rect({k})"); pg.mouse.click(r["x"], r["y"]); pg.wait_for_timeout(520)
    else:
        h = pg.evaluate("window.__ad.hero()"); W = pg.evaluate("window.__ad.W"); H = pg.evaluate("window.__ad.H")
        pg.wait_for_timeout(int(delay * 2000))
        pg.evaluate(f"window.__ad.stroke({[[h['x'] - W * 0.27, h['y'] - H * 0.11], [h['x'], h['y'] - H * 0.2], [h['x'] + W * 0.27, h['y'] - H * 0.11]]})")
    while not pg.evaluate("window.__ad.solved()") and time.perf_counter() - t0 < 40:
        pg.wait_for_timeout(50)
    t = time.perf_counter() - t0; won = pg.evaluate("window.__ad.solved()"); pg.close()
    assert won
    return t


@pytest.mark.parametrize("mod", ["odd_one", "gate_rush", "draw_shield"])
def test_model_matches_a_real_bot_on_the_games_forced_waits(browser, mod):
    e = estimate(EXAMPLES[mod])
    fast, typ = bot_time(browser, mod, A_FAST), bot_time(browser, mod, A_TYP)
    assert fast == pytest.approx(e["fast_s"], rel=0.2), (mod, fast, e)
    assert typ == pytest.approx(e["typical_s"], rel=0.2), (mod, typ, e)

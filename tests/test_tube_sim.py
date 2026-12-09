"""The pure-Python replica used by experiment 010 must generate exactly the puzzles the real game generates."""
import copy
import itertools
import sys
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "experiments" / "010-difficulty-predictor"))
import sim  # noqa: E402
from studio.config import validate_config  # noqa: E402
from studio.example import EXAMPLES  # noqa: E402
from studio.render import render_html  # noqa: E402


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        yield b
        b.close()


@pytest.mark.parametrize("colors,capacity,empty", list(itertools.product((3, 4, 5), (3, 4), (1, 2))))
def test_python_generator_matches_the_real_game(browser, colors, capacity, empty):
    for seed in (0, 1, 2, 7, 13, 42, 99, 1234):
        raw = copy.deepcopy(EXAMPLES["bottle_sort"])
        raw["seed"] = seed
        raw["params"].update(colors=colors, capacity=capacity, empty=empty, pours=0, intro=0)   # the replica covers the full puzzle
        cfg, err = validate_config(raw)
        assert not err, err
        page = browser.new_page()
        page.set_content(render_html(cfg))
        page.wait_for_timeout(100)
        real = page.evaluate("window.__ad.tubes()")
        page.close()
        mine = sim.Game(colors, capacity, empty).generate(seed)
        assert [list(t) for t in mine] == real, (colors, capacity, empty, seed)

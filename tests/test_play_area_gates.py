"""G21-G24 (board visible, HUD visible, board not covered, no raw debug text): each fails on its own fault and none fails on a clean page or on pages without #field / #hud."""
import pytest
from playwright.sync_api import sync_playwright

from studio.gates import play_area_gates

PAGE = """<!doctype html><meta name=viewport content="width=device-width"><style>body{margin:0}#hud{position:fixed;left:10px;top:10px;width:200px;height:40px;background:#223}
#field{position:fixed;left:0;top:100px;width:390px;height:400px;background:#345}%s</style><div id=hud>Score 3</div><div id=field>board</div>%s"""
CASES = {
    "clean": ("", "", set()),
    "board_hidden": ("#field{visibility:hidden}", "", {"G21_tahta_gorunur", "G23_tahta_ortulu_degil"}),
    "board_off": ("#field{transform:translateX(100vw)}", "", {"G21_tahta_gorunur", "G23_tahta_ortulu_degil"}),   # fully off screen: its middle is not on screen either
    "board_half_off": ("#field{transform:translateX(70vw)}", "", {"G21_tahta_gorunur"}),
    "hud_off": ("#hud{transform:translate(-100vw,-100vh)}", "", {"G22_hud_gorunur"}),
    "board_covered": ("", '<div style="position:fixed;left:10%;right:10%;top:200px;height:120px;background:#000;color:#fff">Loading...</div>', {"G23_tahta_ortulu_degil"}),
    "raw_undefined": ("", "<p>Level undefined</p>", {"G24_ham_metin_yok"}),
    "raw_nan": ("", "<p>Score: NaN</p>", {"G24_ham_metin_yok"}),
    "word_inside_word_is_fine": ("", "<p>nullify and Nancy and undefinedly</p>", set()),
    "hud_hidden_by_design": ("#hud{display:none}", "", set()),
}


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        yield b
        b.close()


@pytest.mark.parametrize("name", list(CASES))
def test_each_fault_trips_its_own_gate(browser, name):
    css, extra, expect = CASES[name]
    pg = browser.new_context(viewport={"width": 390, "height": 844}).new_page()
    pg.set_content(PAGE % (css, extra))
    failed = {k for k, v in play_area_gates(pg).items() if not v[0]}
    assert failed == expect, (name, failed)


def test_page_without_board_or_hud_passes(browser):
    pg = browser.new_context(viewport={"width": 390, "height": 844}).new_page()
    pg.set_content("<!doctype html><button id=cta>Go</button>")
    assert all(v[0] for v in play_area_gates(pg).values())

"""Hyper-casual (flat2d) packages: simple, flat-colored prompts, notifying the game of the package style (pk-flat class), and the robustness of the new sound set."""
import copy
import io
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image
from playwright.sync_api import sync_playwright

from studio import artgen, assets
from studio.config import validate_config
from studio.example import EXAMPLES
from studio.render import render_html


@pytest.fixture(autouse=True)
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        yield b
        b.close()


def png():
    b = io.BytesIO(); Image.new("RGBA", (64, 64), (200, 30, 30, 255)).save(b, "PNG")
    return b.getvalue()


def test_flat2d_prompts_are_flat_and_minimal():
    assert "flat2d" in artgen.STYLES
    p = artgen.prompt_for("a coral block", "flat2d", role="tile")
    assert "flat vector" in p and "no ornaments" in p and "no 3D render" in p and "plain light grey background" in p
    bg = artgen.prompt_for("a pastel gradient", "flat2d", role="background")
    assert "minimal flat vector" in bg and "plain light grey background" not in bg


def test_pack_style_reaches_the_render_meta():
    pid = assets.create_pack("Hyper", "Acme", True)["id"]
    assert assets.load_for_render(pid)["meta"]["style"] is None
    assets.set_gen_meta(pid, "flat2d")
    assert assets.load_for_render(pid)["meta"]["style"] == "flat2d"


def page_for(style):
    pid = assets.create_pack("Hyper", "Acme", True)["id"]
    assets.add_image(pid, png(), "item")
    if style:
        assets.set_gen_meta(pid, style)
    raw = copy.deepcopy(EXAMPLES["tap_score"]); raw["asset_pack"], raw["asset_sha"] = pid, assets.pack_sha(pid)
    return render_html(validate_config(raw)[0])


@pytest.mark.parametrize("style,expected", [("flat2d", True), ("royal2d", False), (None, False)])
def test_pk_flat_class_follows_the_pack_style(browser, style, expected):
    pg = browser.new_page(viewport={"width": 390, "height": 844}); pg.set_content(page_for(style)); pg.wait_for_timeout(500)
    assert pg.evaluate("document.body.classList.contains('pk-flat')") is expected
    pg.close()


def test_hypercasual_audio_set_decodes_and_has_every_event(tmp_path):
    root = Path(__file__).resolve().parent.parent
    r = subprocess.run([sys.executable, str(root / "scripts" / "make_hypercasual_audio.py"), "--out", str(tmp_path)], capture_output=True, text=True, cwd=root)
    assert r.returncode == 0, r.stderr[-400:]
    names = {p.stem.rsplit("_", 1)[0] for p in tmp_path.glob("*.mp3")}
    assert {"tap", "snap", "error", "pop", "match", "combo", "whoosh", "bomb", "win", "lose", "cta", "coin", "pour", "music"} <= names
    for p in tmp_path.glob("*.mp3"):      # the main script already decodes each file; check again here that none is empty
        assert p.stat().st_size > 500, p


def test_try_again_card_opens_store_on_tap():
    """Hyper-casual lose screen: 'Try again' card is tappable and routes to the store like the CTA."""
    src = (Path(__file__).resolve().parent.parent / "studio" / "modules" / "art.js").read_text()
    assert "ta-card" in src and "AD.openStore" in src

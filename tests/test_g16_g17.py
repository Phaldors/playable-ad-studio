"""G16 (CTA tıklamasında tam bir mraid.open) ve G17 (config) kapıları."""
import copy
import json

import pytest
from playwright.sync_api import sync_playwright

from studio.checks import check_g17, check_playable
from studio.config import validate_config
from studio.example import EXAMPLES
from studio.render import render_html


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        yield b
        b.close()


def html_for(module="tap_score", **patch):
    raw = copy.deepcopy(EXAMPLES[module])
    for k, v in patch.items():
        d = raw
        *path, last = k.split("__")
        for q in path:
            d = d[q]
        d[last] = v
    cfg, err = validate_config(raw)
    assert not err, err
    return render_html(cfg)


# ---- G17 (tarayıcısız) ----
@pytest.mark.parametrize("module", list(EXAMPLES))
def test_g17_passes_for_every_module(module):
    ok, detail = check_g17(html_for(module))
    assert ok, detail


def test_g17_roundtrips_html_special_chars_in_texts():
    ok, detail = check_g17(html_for(texts__title="A </b> & <i>"))
    assert ok, detail


def test_g17_rejects_missing_config_block():
    ok, detail = check_g17("<html><body>config yok</body></html>")
    assert not ok and "ad-config" in detail


def test_g17_rejects_broken_json():
    h = html_for().replace('{"module"', '{module', 1)
    ok, detail = check_g17(h)
    assert not ok and "JSON" in detail


def test_g17_rejects_embedded_config_that_breaks_contrast_rule():
    h = html_for()
    ok, detail = check_g17(h.replace('"cta_fg": "#08210f"', '"cta_fg": "#2ecc70"'))
    assert not ok and "contrast" in detail


def test_g17_rejects_hand_edited_html_outside_config():
    ok, detail = check_g17(html_for().replace('<div id="bg"></div>', '<div id="bg"></div><!-- elle eklendi -->', 1))
    assert not ok and "birebir" in detail


def test_g17_applies_brand_rules():
    ok, detail = check_g17(html_for(texts__hook="Get free money"), brand_rules=["free money"])
    assert not ok and "forbidden" in detail


# ---- G16 (tarayıcılı) ----
def _run(browser, tmp_path, html, module="tap_score"):
    f = tmp_path / "a.html"
    f.write_text(html)
    return check_playable(browser, f, module)


def test_g16_and_g17_pass_in_full_check(browser, tmp_path):
    r = _run(browser, tmp_path, html_for())
    assert r["ok"], r["failed"]
    assert r["flat"]["G16_tek_cagri[p]"] and r["flat"]["G16_tek_cagri[l]"] and r["flat"]["G17_config"]
    assert not any(k.startswith("info_G3d_tek") for k in r["flat"])


def test_g16_catches_double_open(browser, tmp_path):
    """SDK'ya ek olarak CTA'ya ikinci bir mraid.open işleyicisi eklenirse G16 düşmeli (G3d tek başına geçer)."""
    dup = html_for().replace("</script>\n</body>", "document.getElementById('cta').addEventListener('click',function(){ window.mraid.open('https://example.com/x'); });\n</script>\n</body>")
    r = _run(browser, tmp_path, dup)
    assert any(k.startswith("G16") for k in r["failed"]), r["failed"]
    assert not any(k.startswith("G3d") for k in r["failed"])


def test_g16_catches_no_open(browser, tmp_path):
    h = html_for()
    a = h.index('<script id="ad-sdk">')
    b = h.index("</script>", a) + len("</script>")
    r = _run(browser, tmp_path, h[:a] + h[b:])
    assert any(k.startswith("G16") for k in r["failed"]) and any(k.startswith("G3d") for k in r["failed"])

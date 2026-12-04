"""Üretilen playable, spike 003'te doğrulanan kapı denetleyicisinden (G1-G14) geçmeli."""
import pytest
from playwright.sync_api import sync_playwright

from studio import gates
from studio.config import validate_config
from studio.example import EXAMPLE, EXAMPLES
from studio.render import render_html


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        yield b
        b.close()


@pytest.mark.parametrize("module", list(EXAMPLES))
def test_base_config_passes_all_gates(browser, tmp_path, module):
    cfg, err = validate_config(EXAMPLES[module])
    assert not err
    f = tmp_path / "ad.html"
    f.write_text(render_html(cfg))
    c = gates.check_file(browser, f)
    failed = [k for k, v in c["flat"].items() if not v]
    assert c["all_pass_strict"], f"kalan kapılar: {failed}; ayrıntı: { {k: c['details'].get(k) for k in failed} }"
    assert c["flat"]["info_G3d_tek_cagri[p]"], "CTA tıklamasında tam bir mraid.open beklenir"


def _check(browser, tmp_path, html):
    f = tmp_path / "mut.html"
    f.write_text(html)
    c = gates.check_file(browser, f)
    return c, [k for k, v in c["flat"].items() if not v]


def test_gates_catch_missing_sdk(browser, tmp_path):
    """Duyarlılık: SDK bloğu silinirse G3d düşmeli (testin boş geçmediğini gösterir)."""
    cfg, _ = validate_config(EXAMPLE)
    html = render_html(cfg)
    a, b = html.index('<script id="ad-sdk">'), html.index("</script>", html.index('<script id="ad-sdk">')) + len("</script>")
    c, failed = _check(browser, tmp_path, html[:a] + html[b:])
    assert any(k.startswith("G3d") for k in failed), failed


def test_gates_catch_dead_game(browser, tmp_path):
    """Duyarlılık: hedef tıklama işleyicisi kaldırılırsa Gp (oynanabilirlik) düşmeli."""
    cfg, _ = validate_config(EXAMPLE)
    html = render_html(cfg).replace("el.addEventListener('click', function(){ hit(rec); });", "")
    c, failed = _check(browser, tmp_path, html)
    assert any(k.startswith("Gp") for k in failed), failed


def _variant_params():
    """(module, variant) çiftleri: her varyant ayrı test, işçilere dengeli dağılır."""
    from studio.variants import make_variants
    out = []
    for module in EXAMPLES:
        for i, v in enumerate(make_variants(EXAMPLES[module], 15, seed=3)):
            out.append(pytest.param(module, v, id=f"{module}-{i:02d}"))
    return out


@pytest.mark.parametrize("module,v", _variant_params())
def test_variant_passes_gates(browser, tmp_path, module, v):
    cfg, err = validate_config(v["config"])
    assert not err
    f = tmp_path / f"{v['id']}.html"
    f.write_text(render_html(cfg))
    c = gates.check_file(browser, f)
    failed = [k for k, ok in c["flat"].items() if not ok and not k.startswith("info_")]   # info_* (ör. sıkı 3:1 kontrast) bilgi kapısı: üretimi durdurmaz (2026-11-05)
    assert not failed and c["flat"]["info_G3d_tek_cagri[p]"], (v["axes"], failed)


def test_gates_catch_dead_memory(browser, tmp_path):
    cfg, _ = validate_config(EXAMPLES["memory"])
    html = render_html(cfg).replace("el.addEventListener('click', function(){ flip(c); });", "")
    c, failed = _check(browser, tmp_path, html)
    assert any(k.startswith("Gp") for k in failed), failed


def test_gates_catch_dead_catch(browser, tmp_path):
    cfg, _ = validate_config(EXAMPLES["catch"])
    html = render_html(cfg).replace("setBasket(e.clientX - field.getBoundingClientRect().left); start(); });", "});")
    c, failed = _check(browser, tmp_path, html)
    assert any(k.startswith("Gp") for k in failed), failed

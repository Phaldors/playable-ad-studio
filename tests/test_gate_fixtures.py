"""Kapı denetleyicisinin kendi doğrulaması: iyi fixture geçmeli, her bozuk fixture beklenen kapıda kalmalı."""
import pytest
from playwright.sync_api import sync_playwright

from studio import gates
from studio.fixtures import VARIANTS


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        yield b
        b.close()


def _hit(expect, failed):
    base, _, suf = expect.partition("[")  # "G5[l]" -> G5 ile başlayıp [l] ile biten; "G7" -> G7 ile başlayan
    return any(f.startswith(base) and (not suf or f.endswith("[" + suf)) for f in failed)


@pytest.mark.parametrize("name", list(VARIANTS))
def test_fixture_fails_exactly_where_expected(browser, tmp_path, name):
    html, expect = VARIANTS[name]
    f = tmp_path / f"{name}.html"
    f.write_text(html)
    r = gates.check_file(browser, f)
    failed = sorted(k for k, v in r["flat"].items() if not v and not k.startswith("info_"))
    if name == "good":
        assert not failed, {k: r["details"][k] for k in failed}
    else:
        missing = [e for e in expect if not _hit(e, failed)]
        assert not missing, f"{name}: beklenen kapı(lar) düşmedi {missing}; düşenler {failed}"


def test_mute_button_is_not_counted_as_game_reaction(browser, tmp_path):
    """Regresyon (2026-11-05): ses düğmesi (#mute) tıklanabilir aday sayılıyor, ikonu değiştiği için durgun oyun 'tepki veriyor' görünüyordu (Gp kapısı ve playtest işaretleri)."""
    from studio.config import validate_config
    from studio.example import EXAMPLES
    from studio.render import render_html
    cfg, _ = validate_config(EXAMPLES["memory"])
    html = render_html(cfg).replace("card.addEventListener('click', function(){ flip(c); });", "").replace("el.addEventListener('click', function(){ flip(c); });", "")
    f = tmp_path / "static_memory.html"
    f.write_text(html)
    c = gates.check_file(browser, f)
    assert not c["flat"]["Gp_oynanabilir[p]"], "tepkisiz oyun Gp'den geçmemeli (ses düğmesi tepki sayılmamalı)"

"""G19 (çoklu ekran boyutu) ve G20 (renk körlüğü) bilgi kapıları: kasıtlı bozuk fixture'larla YAKALADIKLARI kanıtlanır, sağlam fixture geçer."""
import pytest
from playwright.sync_api import sync_playwright

from studio import gates
from studio.fixtures import GOOD


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        yield b
        b.close()


def check(browser, tmp_path, html):
    f = tmp_path / "a.html"; f.write_text(html)
    return gates.check_file(browser, f)


def test_good_fixture_passes_both(browser, tmp_path):
    r = check(browser, tmp_path, GOOD)
    assert r["flat"]["info_G19_viewports"], r["details"]["info_G19_viewports"]
    assert r["flat"]["info_G20_renk_koru[p]"] and r["flat"]["info_G20_renk_koru[l]"]


def test_g19_flags_a_cta_that_only_overflows_on_small_phones(browser, tmp_path):
    html = GOOD.replace("width:70%;height:14%;max-height:20vmin", "width:360px;height:14%;max-height:20vmin")
    r = check(browser, tmp_path, html)
    assert not r["flat"]["info_G19_viewports"] and "320x568" in r["details"]["info_G19_viewports"] and "outside the frame" in r["details"]["info_G19_viewports"]
    assert r["flat"]["G5_cta_cerceve_icinde[p]"] and r["flat"]["G5_cta_cerceve_icinde[l]"]       # G19 olmadan bu hata görünmezdi: ana iki boyutta geçiyor


def test_g19_flags_horizontal_scroll(browser, tmp_path):
    html = GOOD.replace("</style>", "body{overflow:visible!important} #wide{width:700px;height:10px;position:absolute;top:0;left:0;background:#fff}</style>").replace("</body>", '<div id="wide"></div></body>')
    r = check(browser, tmp_path, html)
    assert not r["flat"]["info_G19_viewports"] and "horizontal scroll" in r["details"]["info_G19_viewports"]


def test_g20_flags_red_cta_that_passes_normal_contrast_but_not_for_protanopia(browser, tmp_path):
    html = GOOD.replace("background:#1b2a49", "background:#281414").replace("background:#2ecc71;color:#08210f", "background:#960000;color:#ffffff")
    r = check(browser, tmp_path, html)
    assert r["flat"]["G6_kontrast[p]"]                                       # normal görüşte G6'dan geçer (1.9:1 ≥ 1.6)
    assert not r["flat"]["info_G20_renk_koru[p]"] and "protan" in r["details"]["info_G20_renk_koru[p]"]


def test_g19_viewport_list_covers_small_tall_tablet_and_landscape():
    assert (320, 568) in gates.EXTRA_VIEWPORTS and (768, 1024) in gates.EXTRA_VIEWPORTS and (667, 375) in gates.EXTRA_VIEWPORTS and (1024, 768) in gates.EXTRA_VIEWPORTS

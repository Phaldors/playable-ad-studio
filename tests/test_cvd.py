"""Color blindness simulation (math for G20 info gate): known values and expected directions. Browser not required."""
import pytest

from studio.gates import CVD, contrast, cvd_contrasts, simulate_cvd


@pytest.mark.parametrize("kind", list(CVD))
def test_neutral_colours_are_preserved(kind):
    assert simulate_cvd((255, 255, 255), kind) == pytest.approx((255, 255, 255), abs=1)
    assert simulate_cvd((0, 0, 0), kind) == (0, 0, 0)
    g = simulate_cvd((128, 128, 128), kind)
    assert max(g) - min(g) <= 3                                     # remains gray (matrices row sum ~1)


def test_pure_red_loses_most_brightness_for_protan():
    r = simulate_cvd((255, 0, 0), "protan")
    assert r == pytest.approx((109, 95, 0), abs=3)                  # Machado 2009 severity 1.0, linear RGB
    assert simulate_cvd((255, 0, 0), "deutan")[0] > r[0]            # red darkens less in deuteranopia


def test_blue_changes_under_tritan():
    assert simulate_cvd((0, 0, 255), "tritan") != (0, 0, 255)


def test_red_on_dark_loses_contrast_for_protan():
    bg = (20, 20, 30)
    normal = contrast((255, 0, 0), bg)
    c = cvd_contrasts((255, 0, 0), bg, (255, 255, 255))
    assert normal == pytest.approx(4.57, abs=0.05)
    assert c["protan"][0] < normal - 1.0                            # red CTA weakens significantly in protanopia on dark backgrounds
    assert c["protan"][0] == pytest.approx(2.86, abs=0.1)


def test_good_theme_stays_above_thresholds():
    c = cvd_contrasts((46, 204, 113), (27, 42, 73), (17, 17, 17))   # default sample theme: green CTA, navy background, dark text
    assert all(a >= 1.6 and b >= 2.0 for a, b in c.values())

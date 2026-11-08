"""Ağ profilleri: resmi kurallar geçti/kaldı verir; üçüncü taraf kuralları ASLA geçti/kaldı vermez (yalnız 'unverified')."""
import copy

import pytest

from studio.config import validate_config
from studio.example import EXAMPLES
from studio.profiles import MB, SRC, check_profile, summarize, to_markdown
from studio.render import render_html

OK = "<html><head><script>var m=window.mraid; if(m.getState()==='loading'){m.addEventListener('ready',function(){});} document.getElementById('cta');</script></head><body><div id=cta></div></body></html>"


def st(rows, text):
    return next(r["status"] for r in rows if text in r["check"])


def test_clean_minimal_page_passes_official_checks():
    for n in ("applovin", "unity"):
        rows = check_profile(OK, n)
        assert st(rows, "5 MB") == "pass" and st(rows, "external") == "pass" and st(rows, "ready") == "pass"


def test_oversize_and_external_resources_fail():
    big = OK + "x" * (5 * MB)
    assert st(check_profile(big, "applovin"), "5 MB") == "fail"
    ext = OK.replace("<div id=cta>", '<img src="https://cdn.example.org/a.png"><div id=cta>')
    assert st(check_profile(ext, "unity"), "external") == "fail"
    assert st(check_profile(OK.replace("example.com", "example.com") + 'url(https://x.y/z.png)', "applovin"), "external") == "fail"


def test_store_placeholder_url_is_not_counted_as_external():
    assert st(check_profile(OK + '<a href="https://example.com/store">', "applovin"), "external") == "pass"


def test_missing_ready_wait_fails():
    assert st(check_profile("<html><body>hi</body></html>", "applovin"), "ready") == "fail"


def test_unity_unsupported_mraid_features_are_found():
    for f in ("expand", "resize", "useCustomClose", "storePicture", "sms", "tel", "calendar"):
        rows = check_profile(OK + f"<script>mraid.{f}();</script>", "unity")
        assert st(rows, "unsupported") == "fail", f
    assert st(check_profile(OK, "unity"), "unsupported") == "pass"


def test_unity_viewability_and_script_tag():
    assert st(check_profile(OK, "unity"), "viewability") == "fail"
    assert st(check_profile(OK + "<script>mraid.addEventListener('viewableChange',function(){})</script>", "unity"), "viewability") == "pass"
    assert st(check_profile(OK + '<script src="mraid.js"></script>', "unity"), "MRAID script tag") == "fail"


def test_mintegral_third_party_rules_are_never_pass_or_fail():
    rows = check_profile(OK + "<script>window.install=function(){};gameReady();</script>", "mintegral")
    third = [r for r in rows if r["confidence"] == "third_party" and "5 MB" not in r["check"]]
    assert third and all(r["status"] == "unverified" for r in third)
    assert any("present" in r["detail"] for r in third) and any("absent" in r["detail"] for r in third)


def test_applovin_store_click_rule_is_flagged_unverified():
    assert st(check_profile(OK, "applovin"), "store click") == "unverified"


def test_unknown_profile_and_markdown():
    with pytest.raises(ValueError):
        check_profile(OK, "nope")
    md = to_markdown("unity", check_profile(OK, "unity"))
    assert "not an ad-network approval" in md and SRC["unity"] in md


@pytest.mark.parametrize("module", ["memory", "tap_score", "match3"])
def test_real_builds_against_applovin_and_the_known_unity_gap(module):
    raw = copy.deepcopy(EXAMPLES[module]); raw["store_url"] = "https://apps.apple.com/app/id123456789"
    html = render_html(validate_config(raw)[0])
    ap = summarize(check_profile(html, "applovin"))
    assert not ap["fail"], ap
    un = summarize(check_profile(html, "unity"))
    # BİLİNEN AÇIK (belgelenmiş): SDK bloğu viewableChange dinlemiyor. Giderilince bu beklenti güncellenmeli.
    assert un["fail"] == ["handles viewability: starts when viewable, pauses when hidden"], un


def test_placeholder_store_url_is_reported_and_real_one_passes():
    cfg, _ = validate_config(copy.deepcopy(EXAMPLES["memory"]))
    ph = check_profile(render_html(cfg), "applovin")
    assert st(ph, "real store URL") == "fail" and next(r for r in ph if "real store" in r["check"])["confidence"] == "own"
    raw = copy.deepcopy(EXAMPLES["memory"]); raw["store_url"] = "https://apps.apple.com/app/id123456789"
    ok = check_profile(render_html(validate_config(raw)[0]), "applovin")
    assert st(ok, "real store URL") == "pass" and not summarize(ok)["fail"]

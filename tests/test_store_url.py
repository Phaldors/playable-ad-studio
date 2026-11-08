"""store_url: doğrulama, SDK'ya güvenli gömme, CTA'nın tam bu adresi açması, brief/CLI/arayüz akışı, eski run adlarının değişmemesi."""
import copy
import hashlib
import json

import pytest
from playwright.sync_api import sync_playwright

from studio.brief import Brief
from studio.config import validate_config
from studio.example import EXAMPLES
from studio.orchestrator import _slug, validate_draft
from studio.render import render_html
from studio.sdk import check_store_url

URL = "https://apps.apple.com/app/id123456789?mt=8"


@pytest.mark.parametrize("ok", ["", "https://play.google.com/store/apps/details?id=com.a.b", URL, "market://details?id=com.a.b", "itms-apps://itunes.apple.com/app/id1"])
def test_accepts_store_addresses(ok):
    assert check_store_url(ok) == ok


@pytest.mark.parametrize("bad", ["http://a.b/x", "javascript:alert(1)", "data:text/html,x", "ftp://a.b/x", "https://a", "https://a.b/x y", "https://a.b/x'y", 'https://a.b/x"y',
                                 "https://a.b/<script>", "https://a.b/x\\y", "https://" + "a" * 300, "//a.b/x", "file:///etc/passwd"])
def test_rejects_unsafe_addresses(bad):
    with pytest.raises(ValueError):
        check_store_url(bad)


def test_whitespace_is_trimmed():
    assert check_store_url("  " + URL + "\n") == URL


def test_config_and_brief_validate_store_url():
    raw = copy.deepcopy(EXAMPLES["memory"]); raw["store_url"] = "javascript:alert(1)"
    cfg, err = validate_config(raw)
    assert cfg is None and any("store_url" in e for e in err)
    with pytest.raises(Exception):
        Brief.model_validate({"game_name": "G", "genre": "g", "audience": "a", "tone": "t", "core_mechanic": "m", "cta_text": "GO", "store_url": "http://x.y/z"})


def test_render_embeds_the_url_and_removes_the_placeholder():
    raw = copy.deepcopy(EXAMPLES["memory"]); raw["store_url"] = URL
    html = render_html(validate_config(raw)[0])
    assert URL in html and "example.com/store" not in html
    default = render_html(validate_config(copy.deepcopy(EXAMPLES["memory"]))[0])
    assert "example.com/store" in default                                       # boşsa yer tutucu (geriye uyumlu)


def test_cta_opens_exactly_the_configured_url():
    raw = copy.deepcopy(EXAMPLES["memory"]); raw["store_url"] = URL
    html = render_html(validate_config(raw)[0])
    from studio.gates import MRAID_STUB
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True); ctx.add_init_script(MRAID_STUB)
        pg = ctx.new_page(); pg.set_content(html); pg.wait_for_timeout(500)
        pg.evaluate("window.__mraid.calls.length = 0")
        c = pg.evaluate("(() => { const r = document.getElementById('cta').getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; })()")
        pg.touchscreen.tap(*c); pg.wait_for_timeout(300)
        calls = pg.evaluate("window.__mraid.calls")
        b.close()
    opens = [x for x in calls if x["fn"] == "open"]
    assert len(opens) == 1 and opens[0]["url"] == URL, calls


def test_draft_takes_store_url_from_brief_and_old_slugs_are_unchanged():
    base = {"game_name": "Gleam", "genre": "match", "audience": "all", "tone": "playful", "core_mechanic": "tap stars", "cta_text": "PLAY FREE"}
    b = Brief.model_validate({**base, "store_url": URL})
    raw = copy.deepcopy(EXAMPLES["tap_score"]); raw["texts"] = {**raw["texts"], "title": "Gleam", "cta": "PLAY FREE"}
    cfg, err = validate_draft(b, "tap_score", raw)
    assert cfg is not None, err
    assert cfg.store_url == URL
    plain = Brief.model_validate(base)
    old = f"gleam-{hashlib.sha256(json.dumps({k: v for k, v in json.loads(plain.model_dump_json()).items() if k not in ('language', 'brand_theme', 'store_url')}, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()[:6]}"
    assert _slug(plain) == old and _slug(b) != _slug(plain)


def test_home_form_has_store_url_field():
    from pathlib import Path
    html = (Path(__file__).resolve().parents[1] / "review" / "home.html").read_text()
    assert 'id="store_url"' in html and "store_url: $('store_url')" in html

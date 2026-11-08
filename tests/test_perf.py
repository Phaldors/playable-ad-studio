"""Performans sondası: yapısal çıktı ve kasıtlı takılan sayfanın uyarı vermesi. Gerçek oyunların geçmesi ZORUNLU DEĞİL (zamanlama yüke bağlı; sonda danışma niteliğinde)."""
import copy

import pytest
from playwright.sync_api import sync_playwright

from studio.config import validate_config
from studio.example import EXAMPLES
from studio.perf import probe
from studio.render import render_html


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        yield b
        b.close()


JANKY = """<!doctype html><meta name=viewport content="width=device-width"><body style="margin:0"><div id=a style="width:50px;height:50px;background:red"></div>
<script>setInterval(function(){ var t=Date.now(); while(Date.now()-t<120){} }, 200); (function(){ var t=Date.now(); while(Date.now()-t<300){} })();</script>"""
IDLE = """<!doctype html><meta name=viewport content="width=device-width"><body style="margin:0"><div style="width:50px;height:50px;background:red"></div>"""


def test_janky_page_is_flagged(browser, tmp_path):
    f = tmp_path / "j.html"; f.write_text(JANKY)
    r = probe(browser, f, throttle=2, seconds=2)
    assert r["verdict"] == "warn" and r["reasons"] and r["long_tasks"] >= 1 and r["longest_task_ms"] > 100


def test_idle_page_is_ok(browser, tmp_path):
    f = tmp_path / "i.html"; f.write_text(IDLE)
    r = probe(browser, f, throttle=2, seconds=2)
    assert r["verdict"] == "ok" and r["long_tasks"] == 0 and r["frames"] > 20


def test_probe_reports_fields_for_a_real_game(browser, tmp_path):
    cfg, _ = validate_config(copy.deepcopy(EXAMPLES["tap_score"]))
    f = tmp_path / "g.html"; f.write_text(render_html(cfg))
    r = probe(browser, f, seconds=2)
    for k in ("frames", "fps_avg", "p50_ms", "p95_ms", "max_ms", "long_tasks", "longest_task_ms", "load_long_task_ms", "verdict", "reasons", "advisory", "throttle"):
        assert k in r
    assert r["frames"] > 5 and r["throttle"] == 4.0

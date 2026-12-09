"""In asset pack production: embedding, modules using pack images, character expressions, background, audio, G17 bias, missing role fallback, orchestrator locks, report."""
import copy
import io
import json
import sys
import wave
from pathlib import Path

import pytest
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from studio import assets, gates  # noqa: E402
from studio.brief import Brief  # noqa: E402
from studio.checks import check_g17  # noqa: E402
from studio.config import validate_config  # noqa: E402
from studio.example import EXAMPLES  # noqa: E402
from studio.render import render_html  # noqa: E402

COUNTER = """
(function(){ window.__aud = { osc: 0, buf: 0, dec: 0 }; var AC = window.AudioContext; if(!AC){ return; }
  var co = AC.prototype.createOscillator, cb = AC.prototype.createBufferSource, dd = AC.prototype.decodeAudioData;
  AC.prototype.createOscillator = function(){ window.__aud.osc++; return co.apply(this, arguments); };
  AC.prototype.createBufferSource = function(){ window.__aud.buf++; return cb.apply(this, arguments); };
  AC.prototype.decodeAudioData = function(){ window.__aud.dec++; return dd.apply(this, arguments); }; })();
"""


def png(color, size=(96, 96), mode="RGBA"):
    b = io.BytesIO()
    Image.new(mode, size, color).save(b, "PNG")
    return b.getvalue()


def wav(ms=60):
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(b"\x00\x00" * int(8 * ms))
    return b.getvalue()


@pytest.fixture(autouse=True)
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True, args=["--autoplay-policy=no-user-gesture-required"])
        yield b
        b.close()


def full_pack():
    p = assets.create_pack("Acme Art", "Acme Games", True)
    pid = p["id"]
    for mood, col in (("idle", (200, 30, 30, 255)), ("happy", (30, 200, 30, 255)), ("sad", (30, 30, 200, 255))):
        assets.add_image(pid, png(col), "character", [mood], "Fox")
    for col in ((255, 220, 0, 255), (255, 140, 0, 255)):
        assets.add_image(pid, png(col), "item")
    assets.add_image(pid, png((90, 90, 90, 255)), "hazard")
    assets.add_image(pid, png((120, 70, 20, 255)), "obstacle")
    for i in range(6):
        assets.add_image(pid, png((40 * i, 255 - 40 * i, 128, 255)), "tile", [], f"T{i}")
    assets.add_image(pid, png((20, 60, 120, 255), (400, 700), "RGB"), "background")
    assets.add_image(pid, png((255, 255, 255, 255), (200, 80)), "logo")
    for ev in ("pop", "win", "music"):
        assets.add_audio(pid, wav(), ev)
    return pid


def cfg_for(module, pid, **over):
    raw = copy.deepcopy(EXAMPLES[module])
    raw.update(asset_pack=pid, asset_sha=assets.pack_sha(pid), character="pack", **over)
    cfg, err = validate_config(raw)
    assert not err, err
    return cfg


def open_page(browser, tmp_path, cfg, name="p"):
    f = tmp_path / f"{name}.html"
    f.write_text(render_html(cfg))
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    ctx.add_init_script(COUNTER)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    page.goto(f.as_uri())
    page.wait_for_timeout(500)
    return page, errs, f


def test_embedding_credit_and_g17(tmp_path):
    pid = full_pack()
    html = render_html(cfg_for("tap_score", pid))
    assert 'id="ad-assets"' in html and "Acme Games" in html and "rights declared by the uploader" in html and html.count("data:image/webp;base64,") >= 10
    assert check_g17(html)[0]
    assets.update_asset(pid, assets.get_pack(pid)["assets"][0]["id"], tags=["wow"])           # pack changed after production
    assert not check_g17(html)[0]                                                              # G17: HTML can no longer be produced exactly from config+package
    raw = copy.deepcopy(EXAMPLES["tap_score"]); raw.update(asset_pack=pid, asset_sha="eski", character="pack")
    cfg, err = validate_config(raw)
    assert cfg is None and any("changed after" in e for e in err)


def test_validation_of_pack_fields():
    raw = copy.deepcopy(EXAMPLES["tap_score"])
    assert validate_config({**raw, "asset_pack": "yok-var-mi"})[0] is None
    assert validate_config({**raw, "character": "pack"})[0] is None                            # 'pack' character without a pack
    pid = assets.create_pack("Bos", "X", True)["id"]
    cfg, err = validate_config({**raw, "asset_pack": pid, "character": "pack"})
    assert cfg is None and any("character" in e for e in err)
    with pytest.raises(Exception):
        Brief(game_name="X", genre="g", audience="a", tone="t", core_mechanic="m", cta_text="GO", asset_pack="yok-var-mi")


@pytest.mark.parametrize("module,probe", [
    ("tap_score", "document.querySelectorAll('.target.sprite img').length"),
    ("memory", "document.querySelectorAll('.card .cfr img').length"),
    ("sort", "document.querySelectorAll('.sitem img').length"),
    ("drag_drop", "document.querySelectorAll('.dpiece img').length"),
    ("match3", "document.querySelectorAll('.tile img').length"),
])
def test_modules_use_pack_images_instead_of_emoji(browser, tmp_path, module, probe):
    pid = full_pack()
    page, errs, _ = open_page(browser, tmp_path, cfg_for(module, pid), module)
    assert page.evaluate(probe) >= 3 and not errs, (module, errs)
    page.context.close()


def test_runner_and_catch_use_obstacle_item_hazard_and_character(browser, tmp_path):
    pid = full_pack()
    page, errs, _ = open_page(browser, tmp_path, cfg_for("runner", pid), "runner")
    assert page.evaluate("document.querySelectorAll('#rplayer img').length") == 1
    page.touchscreen.tap(195, 300)
    page.wait_for_timeout(2600)
    assert page.evaluate("document.querySelectorAll('.robs img').length") >= 1 and not errs
    page.context.close()
    page, errs, _ = open_page(browser, tmp_path, cfg_for("catch", pid), "catch")
    page.touchscreen.tap(195, 300)
    page.wait_for_timeout(2500)
    assert page.evaluate("document.querySelectorAll('#basket img').length") == 1 and page.evaluate("document.querySelectorAll('.item img').length") >= 1 and not errs
    page.context.close()


def test_background_logo_and_character_moods(browser, tmp_path):
    pid = full_pack()
    page, errs, _ = open_page(browser, tmp_path, cfg_for("tap_score", pid))
    assert page.evaluate("document.querySelectorAll('#bg img').length") == 1 and page.evaluate("document.body.classList.contains('has-scene')")
    idle_src = page.evaluate("document.querySelector('#mascot img').src")
    page.evaluate("document.querySelector('.target').click()")
    page.wait_for_timeout(250)
    happy_src = page.evaluate("document.querySelector('#mascot img').src")
    assert happy_src != idle_src                                                           # visual with 'happy' tag when score increases
    page.wait_for_timeout(1200)
    assert page.evaluate("document.querySelector('#mascot img').src") == idle_src          # then returns to idle
    page.context.close()
    # win: logo and hero
    page, errs, _ = open_page(browser, tmp_path, cfg_for("bottle_sort", pid), "bs")
    for i, j in page.evaluate("window.__ad.solve()"):
        for t in (i, j):
            r = page.evaluate(f"window.__ad.rect({t})"); page.touchscreen.tap(r["x"], r["y"]); page.wait_for_timeout(60)
    page.wait_for_timeout(900)
    assert page.evaluate("!!document.querySelector('#brandlogo img')") and page.evaluate("!!document.querySelector('#hero img')") and not errs
    page.context.close()


def test_pack_audio_replaces_synthesized_sound_and_falls_back(browser, tmp_path):
    pid = full_pack()
    page, errs, _ = open_page(browser, tmp_path, cfg_for("tap_score", pid))
    page.evaluate("document.querySelector('.target').click()")                                                  # first movement opens sound, packet sounds are resolved
    page.wait_for_timeout(600)
    assert page.evaluate("window.__aud.dec") >= 3                                         # pop, win, music resolved
    osc0 = page.evaluate("window.__aud.osc")
    page.evaluate("Sound.play('pop')"); page.wait_for_timeout(150)
    assert page.evaluate("window.__aud.osc") == osc0, "paketteki 'pop' sesi varken sentez çalmamalı"
    page.evaluate("Sound.play('coin')"); page.wait_for_timeout(150)
    assert page.evaluate("window.__aud.osc") > osc0, "pakette olmayan olay sentez sese dönmeli"
    assert not errs
    page.context.close()


def test_missing_roles_fall_back_to_drawn_icons_and_report_warns(browser, tmp_path):
    p = assets.create_pack("Az Tile", "X", True)
    pid = p["id"]
    assets.add_image(pid, png((1, 2, 3, 255)), "tile")                                    # memory requires 6 pairs, only 1 tile
    page, errs, _ = open_page(browser, tmp_path, cfg_for("memory", pid, character="none") if False else validate_config({**copy.deepcopy(EXAMPLES["memory"]), "asset_pack": pid, "asset_sha": assets.pack_sha(pid)})[0], "mem")
    assert page.evaluate("document.querySelectorAll('.card .cfr img').length") == 0 and page.evaluate("document.querySelectorAll('.card .cfr svg.ic').length") > 0 and not errs
    page.context.close()
    cov = assets.coverage(pid, "memory", {"pairs": 6})
    assert cov["missing"] == [("tile", 6, 1)]


def test_gates_pass_with_pack(browser, tmp_path):
    pid = full_pack()
    f = tmp_path / "g.html"
    f.write_text(render_html(cfg_for("tap_score", pid)))
    c = gates.check_file(browser, f)
    assert c["all_pass"], [k for k, v in c["flat"].items() if not v and not k.startswith("info_")]


def test_orchestrator_applies_pack_locks_variants_and_report(tmp_path):
    from studio.pipeline import run_pipeline

    class FakeLLM:
        def pick_module(self, brief): return {"module": "memory", "reason": "t", "sec": 0, "tokens": 0}
        def draft_config(self, brief, module, history):
            c = copy.deepcopy(EXAMPLES["memory"]); c.pop("seed"); c["texts"].update(title="Fruit Match", cta="PLAY NOW")
            return {"raw": c, "text": json.dumps(c), "sec": 0, "tokens": 1}

    pid = full_pack()
    brief = Brief(game_name="Fruit Match", genre="p", audience="a", tone="t", core_mechanic="m", cta_text="PLAY NOW", max_variants=6, asset_pack=pid)
    m = run_pipeline(brief, FakeLLM(), tmp_path / "runs", judge=False, checker=lambda p, mod, b: {"ok": True, "failed": []}, log=lambda *_: None)
    assert m["status"] == "ok"
    cfg = m["config"]
    assert cfg["asset_pack"] == pid and cfg["asset_sha"] == assets.pack_sha(pid) and cfg["character"] != "pack"
    for v in m["variants"]:
        assert not ({"emojis", "character", "scene"} & set(v["axes"])), v
    rep = (Path(m["out"]) / "report.md").read_text()
    assert "Sanatçı varlık paketi: Acme Art (Acme Games)" in rep and "hak" in rep.lower()


def test_match3_pack_tiles_are_clickable(browser, tmp_path):
    """Regression: pack tiles used the sprite-strip class `.spr` (pointer-events:none), so with an artist pack nothing could be tapped; the playability gate caught it."""
    pid = full_pack()
    page, errs, _ = open_page(browser, tmp_path, cfg_for("match3", pid), "m3")
    assert page.evaluate("[...document.querySelectorAll('.tile')].every(t => getComputedStyle(t).pointerEvents !== 'none')") and not errs
    page.wait_for_timeout(3000)   # the example config plays its opening match first; taps are ignored while it runs
    page.evaluate("document.querySelector('.tile').dispatchEvent(new PointerEvent('pointerdown', {bubbles: true}))")
    at = page.evaluate("window.__ad.rect(1, 1)")   # not the tile that just got the synthetic pointerdown: that one would read the move as a swipe
    page.mouse.click(at["x"], at["y"]); page.wait_for_timeout(300)
    assert page.evaluate("document.querySelectorAll('.tile.sel').length") >= 1
    page.context.close()

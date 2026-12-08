"""Sprite strips (animated entity): loading validation, old package summary remains unchanged, plays after first touch in game, reduced movement, gates."""
import copy
import hashlib
import io
import json

import pytest
from PIL import Image
from playwright.sync_api import sync_playwright

from studio import assets, gates
from studio.config import validate_config
from studio.example import EXAMPLES
from studio.render import render_html

COLORS = [(230, 40, 40, 255), (40, 200, 60, 255), (40, 80, 230, 255), (240, 210, 30, 255)]


def strip(frames=4, fw=64, fh=64, colors=COLORS):
    im = Image.new("RGBA", (fw * frames, fh))
    for i in range(frames):
        im.paste(Image.new("RGBA", (fw, fh), colors[i % len(colors)]), (i * fw, 0))
    b = io.BytesIO(); im.save(b, "PNG")
    return b.getvalue()


def png(size=(64, 64), color=(200, 30, 30, 255)):
    b = io.BytesIO(); Image.new("RGBA", size, color).save(b, "PNG")
    return b.getvalue()


@pytest.fixture(autouse=True)
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        yield b
        b.close()


def new_pack():
    return assets.create_pack("Acme", "Acme Games", True)["id"]


def test_strip_is_stored_with_frames_and_fps():
    pid = new_pack()
    a = assets.add_image(pid, strip(4), "item", frames=4, fps=8)
    assert a["frames"] == 4 and a["fps"] == 8 and a["w"] == 256 and a["fw"] == 64
    row = assets.load_for_render(pid)["images"]["item"][0]
    assert row["frames"] == 4 and row["fps"] == 8


@pytest.mark.parametrize("kw,msg", [({"frames": 3}, "tam bölünmeli"), ({"frames": 0}, "kare sayısı"), ({"frames": 49}, "kare sayısı"), ({"frames": True}, "kare sayısı"),
                                    ({"frames": 4, "fps": 0}, "fps"), ({"frames": 4, "fps": 31}, "fps")])
def test_invalid_strip_parameters_are_rejected(kw, msg):
    pid = new_pack()
    data = strip(4) if kw.get("frames") != 3 else strip(4)               # 256 px / 3 indivisible
    with pytest.raises(assets.AssetError, match=msg):
        assets.add_image(pid, data, "item", **kw)


def test_tiny_frames_rejected():
    with pytest.raises(assets.AssetError, match="8x8"):
        assets.add_image(new_pack(), strip(4, 4, 4), "item", frames=4)


def test_large_strip_is_scaled_down_keeping_frame_divisibility():
    pid = new_pack()
    a = assets.add_image(pid, strip(10, 600, 300), "item", frames=10)           # item limit 512: square 600x300 -> ~512x256
    assert a["w"] % 10 == 0 and a["fw"] <= 512 and a["h"] <= 512 and a["w"] // 10 == a["fw"]


def test_static_images_unchanged_and_pack_sha_ignores_frames_for_static_packs():
    pid = new_pack()
    a = assets.add_image(pid, png(), "item")
    assert "frames" not in a
    p = assets._read(pid)
    old = hashlib.sha256(json.dumps(sorted((x["id"], x["sha"], x["role"], tuple(x["tags"]), x["label"]) for x in p["assets"])).encode()).hexdigest()[:12]
    assert assets.pack_sha(pid) == old                                         # summary of old packages (G17, recorded runs) is not corrupted


def test_pack_sha_changes_when_frames_or_fps_change():
    pid = new_pack()
    assets.add_image(pid, strip(4), "item", frames=4, fps=8)
    s1 = assets.pack_sha(pid)
    p = assets._read(pid); p["assets"][0]["fps"] = 12; assets._write(pid, p)
    s2 = assets.pack_sha(pid)
    p["assets"][0]["frames"] = 2; assets._write(pid, p)
    assert len({s1, s2, assets.pack_sha(pid)}) == 3                          # fps and frame count enter the summary: if the game changes, G17 catches it


def build_html(frames=4):
    pid = new_pack()
    assets.add_image(pid, strip(frames), "item", frames=frames, fps=10)
    raw = copy.deepcopy(EXAMPLES["tap_score"]); raw["asset_pack"], raw["asset_sha"] = pid, assets.pack_sha(pid)
    cfg, err = validate_config(raw)
    assert cfg is not None, err
    return render_html(cfg)


def test_sprites_render_paused_before_first_touch_and_play_after(browser):
    pg = browser.new_page(viewport={"width": 390, "height": 844}); pg.set_content(build_html()); pg.wait_for_timeout(1500)
    n = pg.evaluate("document.querySelectorAll('.spr').length")
    assert n >= 1
    assert pg.evaluate("getComputedStyle(document.querySelector('.spr')).animationPlayState") == "paused"
    a = pg.evaluate("getComputedStyle(document.querySelector('.spr')).backgroundPositionX"); pg.wait_for_timeout(500)
    assert a == pg.evaluate("getComputedStyle(document.querySelector('.spr')).backgroundPositionX")      # square does not change when idle
    pg.mouse.click(10, 10); pg.wait_for_timeout(200)
    assert pg.evaluate("document.body.classList.contains('jx-touched')")
    seen = set()
    for _ in range(12):
        el = pg.evaluate("(() => { const s = document.querySelector('.spr'); return s ? getComputedStyle(s).backgroundPositionX : null; })()")
        if el:
            seen.add(el)
        pg.wait_for_timeout(45)
    assert len(seen) >= 2, seen                                                # squares progress after touch
    pg.close()


def test_reduced_motion_stops_the_animation(browser):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
    pg = ctx.new_page(); pg.set_content(build_html()); pg.wait_for_timeout(800); pg.mouse.click(10, 10); pg.wait_for_timeout(300)
    assert pg.evaluate("getComputedStyle(document.querySelector('.spr')).animationName") == "none"
    ctx.close()


def test_sprite_build_passes_the_gates(browser, tmp_path):
    f = tmp_path / "s.html"; f.write_text(build_html())
    r = gates.check_file(browser, f)
    assert r["all_pass"], {k: r["details"][k] for k, v in r["flat"].items() if not v and not k.startswith("info_")}


def test_single_frame_image_stays_a_plain_img(browser):
    pid = new_pack(); assets.add_image(pid, png(), "item")
    raw = copy.deepcopy(EXAMPLES["tap_score"]); raw["asset_pack"], raw["asset_sha"] = pid, assets.pack_sha(pid)
    html = render_html(validate_config(raw)[0])
    pg = browser.new_page(); pg.set_content(html); pg.wait_for_timeout(500)
    assert pg.evaluate("document.querySelectorAll('.spr').length") == 0
    pg.close()

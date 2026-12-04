"""Unit and integration tests for local AI asset generation (studio.artgen, pipeline hook, Studio UI job endpoints)."""
from __future__ import annotations

import json
import shlex
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from studio import artgen, assets
from studio.brief import Brief


def _draw_sprite(path: Path, fg_rgb: tuple[int, int, int], bg_rgb: tuple[int, int, int] = (230, 230, 230), size: int = 256) -> Path:
    im = Image.new("RGB", (size, size), bg_rgb)
    d = ImageDraw.Draw(im)
    m = size // 4
    d.ellipse((m, m, size - m, size - m), fill=fg_rgb)
    im.save(path, "PNG")
    return path


def _draw_scene(path: Path, size: tuple[int, int] = (512, 384)) -> Path:
    im = Image.new("RGB", size, (30, 40, 80))
    d = ImageDraw.Draw(im)
    d.rectangle((0, size[1] // 2, size[0], size[1]), fill=(60, 150, 90))
    d.ellipse((40, 30, 140, 130), fill=(250, 220, 120))
    im.save(path, "PNG")
    return path


def test_prompt_styles_and_background():
    p_royal = artgen.prompt_for("ruby gem", "royal2d", role="tile")
    assert "hand-painted 2D" in p_royal and "no glossy plastic" in p_royal
    p_jelly = artgen.prompt_for("fox hero", "jelly2d", role="character")
    assert artgen.TRIGGER in p_jelly and "no 3D plastic" in p_jelly
    p_bg = artgen.prompt_for("sunlit meadow", "royal2d", role="background")
    assert "background scene" in p_bg and "plain light grey background" not in p_bg
    with pytest.raises(ValueError):
        artgen.prompt_for("gem", "nonexistent")


def test_contrast_gate_accepts_high_and_rejects_low(tmp_path):
    bright = artgen.key_out(Image.open(_draw_sprite(tmp_path / "bright.png", (245, 210, 60))))
    ok_hi, st_hi = artgen.quality(bright, role="tile", bg_hex="#2c1d4d", min_contrast=2.5)
    assert ok_hi is True and st_hi["contrast"] >= 2.5

    dark_purple = artgen.key_out(Image.open(_draw_sprite(tmp_path / "dark.png", (50, 32, 85))))
    ok_lo, st_lo = artgen.quality(dark_purple, role="tile", bg_hex="#2c1d4d", min_contrast=2.5)
    assert ok_lo is False and st_lo["contrast"] < 2.5


def test_background_quality_gate(tmp_path):
    flat = Image.new("RGB", (512, 384), (120, 120, 120))
    ok_flat, st_flat = artgen.quality(flat, role="background")
    assert ok_flat is False and st_flat["std"] < 12.0

    small = Image.new("RGB", (128, 128), (120, 120, 120))
    ok_small, _ = artgen.quality(small, role="background")
    assert ok_small is False

    scene = Image.open(_draw_scene(tmp_path / "scene.png"))
    ok_scene, st_scene = artgen.quality(scene, role="background")
    assert ok_scene is True and st_scene["std"] >= 12.0

    # smooth seamless texture (measured std 4-7 on real FLUX output) must pass; a flat fill with faint noise must not
    import random
    rnd = random.Random(1)
    tex = Image.new("RGB", (512, 384))
    tex.putdata([(170 + rnd.randint(-9, 9), 50 + rnd.randint(-9, 9), 40 + rnd.randint(-9, 9)) for _ in range(512 * 384)])
    ok_tex, st_tex = artgen.quality(tex, role="background")
    assert ok_tex is True and 3.0 <= st_tex["std"] < 12.0, st_tex
    faint = Image.new("RGB", (512, 384), (170, 50, 40))
    faint.putdata([(170 + rnd.randint(-1, 1), 50, 40) for _ in range(512 * 384)])
    assert artgen.quality(faint, role="background")[0] is False


def test_import_into_pack_with_fake_generator_and_retry(tmp_path, monkeypatch):
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")
    pk = assets.create_pack("Test AI Pack", "local-artgen", True)

    def fake_gen(subject, out, lora=None, seed=1, style="royal2d", role="tile", **_kw):
        if role == "background":
            return _draw_scene(out)
        # Seed 1 produces low-contrast purple on #2c1d4d; seed 2 produces bright gold
        fg = (50, 32, 85) if seed == 1 else (245, 210, 60)
        return _draw_sprite(out, fg)

    rep = artgen.import_into_pack(
        pk["id"],
        {"tile:0": "gold star gem", "character:idle": "friendly fox", "background": "meadow scene"},
        workdir=tmp_path / "work",
        seeds=(1, 2),
        style="royal2d",
        bg_hex="#2c1d4d",
        min_contrast=2.5,
        generator=fake_gen,
        log=lambda _m: None,
    )
    assert rep["tile:0"]["imported"] is True
    assert rep["character:idle"]["imported"] is True
    assert rep["background"]["imported"] is True

    loaded = assets.get_pack(pk["id"])
    roles = {a["role"] for a in loaded["assets"]}
    assert roles == {"tile", "character", "background"}
    char = [a for a in loaded["assets"] if a["role"] == "character"][0]
    assert "idle" in char["tags"]


def test_subjects_for_brief():
    b_puz = Brief(game_name="Gem Rush", genre="match-3 puzzle", core_mechanic="swap gems", audience="casual", tone="bright", cta_text="Play")
    s_puz = artgen.subjects_for_brief(b_puz)
    assert "tile:0" in s_puz and "background" in s_puz and "character:idle" in s_puz

    b_arc = Brief(game_name="Sky Runner", genre="arcade runner", core_mechanic="dodge crates", audience="casual", tone="bright", cta_text="Play")
    s_arc = artgen.subjects_for_brief(b_arc)
    assert "obstacle" in s_arc and "hazard" in s_arc and "background" in s_arc


def test_server_artgen_status_and_job_submit(tmp_path, monkeypatch):
    from review import jobs, server

    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")
    pk = assets.create_pack("UI Artgen Pack", "local-artgen", True)

    fake_script = tmp_path / "fake_artgen.py"
    fake_script.write_text("import sys; print('Artgen complete: 1/1 imported'); sys.exit(0)\n", encoding="utf-8")
    monkeypatch.setenv("STUDIO_ARTGEN_CMD", f"{shlex.quote(sys.executable)} {shlex.quote(str(fake_script))}")

    mgr = jobs.JobManager(tmp_path / "runs")
    monkeypatch.setattr(server, "RUNS", tmp_path / "runs")
    monkeypatch.setattr(server, "manager", lambda: mgr)

    httpd = server.ThreadingHTTPServer(("127.0.0.1", 0), server.H)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    try:
        base = f"http://127.0.0.1:{port}"
        st = json.loads(urllib.request.urlopen(f"{base}/api/artgen/status", timeout=5).read())
        assert "ready" in st and "royal2d" in st["styles"]

        req = urllib.request.Request(
            f"{base}/api/pack/{pk['id']}/generate",
            data=json.dumps({"subjects": {"tile:0": "ruby gem"}, "style": "royal2d", "bg_hex": "#2c1d4d"}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        res = json.loads(urllib.request.urlopen(req, timeout=5).read())
        assert res["ok"] is True and res["id"]

        # Poll job until done
        for _ in range(40):
            j = json.loads(urllib.request.urlopen(f"{base}/api/job/{res['id']}", timeout=5).read())
            if j["status"] in ("done", "failed"):
                break
            time.sleep(0.05)
        assert j["status"] == "done" and "1/1 imported" in j["log"]

        # Invalid hex rejected with 400
        bad_req = urllib.request.Request(
            f"{base}/api/pack/{pk['id']}/generate",
            data=json.dumps({"subjects": {"tile:0": "ruby gem"}, "style": "royal2d", "bg_hex": "not-a-hex"}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with pytest.raises(urllib.error.HTTPError) as exc:
            urllib.request.urlopen(bad_req, timeout=5)
        assert exc.value.code == 400
    finally:
        httpd.shutdown()


def test_job_manager_passes_generate_assets_flag(tmp_path):
    """JobManager._run forwards generate_assets and asset_style to the pipeline CLI."""
    import sys
    import time
    from review.jobs import JobManager

    echo = tmp_path / "echo_args.py"
    echo.write_text("import sys; print('ARGS:', ' '.join(sys.argv[1:]))\n", encoding="utf-8")
    mgr = JobManager(tmp_path / "runs", cmd=[sys.executable, str(echo)])
    brief = {"game_name": "Viking Match", "genre": "match-3", "audience": "adults",
             "tone": "epic", "cta_text": "PLAY", "max_variants": 2,
             "preferred_module": "match3", "core_mechanic": "Swap gems"}
    job = mgr.submit(brief, {"generate_assets": True, "asset_style": "royal2d", "no_judge": True})
    for _ in range(50):
        cur = mgr.get(job["id"])
        if cur["status"] in ("done", "failed"):
            break
        time.sleep(0.05)
    log = (mgr.dir / job["id"] / "log.txt").read_text(encoding="utf-8")
    assert "--generate-assets" in log
    assert "--asset-style royal2d" in log

"""Unit and integration tests for local AI asset generation (studio.artgen, pipeline hook, Studio UI job endpoints)."""
from __future__ import annotations

import io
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


# ---------------------------------------------------------------- stage 2: regenerate one sprite that stage 1 could not repair
def _png(im: Image.Image) -> bytes:
    import io
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


def _flat_bg_sprite(path: Path, size: int = 384, empty: bool = False) -> Path:
    """What FLUX returns: a subject on a flat light-grey backdrop (key_out removes the backdrop). `empty` = a failed generation, backdrop only."""
    im = Image.new("RGB", (size, size), (230, 230, 230))
    if not empty:
        ImageDraw.Draw(im).ellipse((110, 110, 274, 274), fill=(200, 60, 70))
    im.save(path, "PNG")
    return path


def _opaque_original(tmp_path, monkeypatch):
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")
    pk = assets.create_pack("Regen Pack", "t", True)
    a = assets.add_image(pk["id"], _png(Image.new("RGB", (256, 256), (20, 160, 20))), "item", [], "green block")   # opaque: stage 1 cannot repair it
    return pk, a


def test_prompt_asks_for_no_shadow_only_when_requested_and_never_for_backgrounds():
    assert "no cast shadow" in artgen.prompt_for("ruby gem", "royal2d", role="tile", no_shadow=True)
    assert "no cast shadow" in artgen.prompt_for("ruby gem", "raw", role="tile", no_shadow=True)
    assert "no cast shadow" not in artgen.prompt_for("ruby gem", "royal2d", role="tile")
    assert "no cast shadow" not in artgen.prompt_for("sunny meadow", "royal2d", role="background", no_shadow=True)


def test_regenerate_replaces_an_unrepairable_sprite_with_the_first_clean_candidate(tmp_path, monkeypatch):
    from studio import assetfix
    pk, a = _opaque_original(tmp_path, monkeypatch)
    sha0 = assets.pack_sha(pk["id"])
    seen = []

    def fake_gen(subject, out, lora, seed=1, style="royal2d", role="tile", no_shadow=False, **_kw):
        seen.append((seed, no_shadow))
        return _flat_bg_sprite(out, empty=(seed == 101))            # first candidate is an empty generation and must be rejected

    rep = artgen.regenerate_asset(pk["id"], a["id"], "ruby gem", workdir=tmp_path / "w", generator=fake_gen, log=lambda *_: None)
    assert not rep["replaced"] and rep["pending"] == 1 and rep["problems_before"] >= 1
    assert seen == [(101, True), (102, True), (103, True)]           # unusual seeds, shadow-free prompt
    assert rep["tried"][1]["left"] == ["too_different"]              # clean red ball vs a green block: not the same sprite
    assert assets.pack_sha(pk["id"]) == sha0                         # nothing was swapped in: the only clean candidate (text-only) is not clearly the same sprite
    pend = assets.list_pending(pk["id"])
    assert len(pend) == 1 and pend[0]["id"] == a["id"] and pend[0]["cands"][0]["seed"] == 103
    rec = assets.accept_pending(pk["id"], a["id"], 103)              # the user picks it
    assert rec["alpha"] is True and rec["fixed"][0] == "regenerated" and assets.has_backup(pk["id"], a["id"])
    assert assets.list_pending(pk["id"]) == []
    path, _ = assets.asset_path(pk["id"], a["id"])
    with Image.open(path) as im:
        assert assetfix.analyze(im, "item")["issues"] == []          # the new sprite passes every stage 1 check
    assert assets.pack_sha(pk["id"]) != sha0
    back = assets.restore_image(pk["id"], a["id"])                   # the opaque original comes back, flag included
    assert back["alpha"] is False and assets.pack_sha(pk["id"]) == sha0


def test_pending_candidates_can_be_discarded_and_leave_the_pack_untouched(tmp_path, monkeypatch):
    pk, a = _opaque_original(tmp_path, monkeypatch)
    sha0 = assets.pack_sha(pk["id"])
    im = Image.new("RGBA", (64, 64), (200, 60, 70, 255))
    assets.save_pending(pk["id"], a["id"], [(7, 0.61, im), (8, 0.55, im)])
    assert assets.pack_sha(pk["id"]) == sha0 and [c["seed"] for c in assets.list_pending(pk["id"])[0]["cands"]] == [7, 8]
    assert assets.pending_image_path(pk["id"], a["id"], 7).exists()
    assets.discard_pending(pk["id"], a["id"])
    assert assets.list_pending(pk["id"]) == []
    with pytest.raises(assets.AssetError):
        assets.pending_image_path(pk["id"], a["id"], 7)


def test_regenerate_keeps_the_original_when_no_candidate_is_good_enough(tmp_path, monkeypatch):
    pk, a = _opaque_original(tmp_path, monkeypatch)
    sha0 = assets.pack_sha(pk["id"])
    rep = artgen.regenerate_asset(pk["id"], a["id"], "ruby gem", workdir=tmp_path / "w", seeds=(101, 102),
                                  generator=lambda s, out, lora, **kw: _flat_bg_sprite(out, empty=True), log=lambda *_: None)
    assert rep["replaced"] is False and len(rep["tried"]) == 2
    assert assets.pack_sha(pk["id"]) == sha0 and not assets.has_backup(pk["id"], a["id"])


def test_regenerate_refuses_audio_and_background_assets(tmp_path, monkeypatch):
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")
    pk = assets.create_pack("Regen Refuse", "t", True)
    bg = assets.add_image(pk["id"], _png(Image.new("RGB", (512, 384), (30, 40, 80))), "background", [], "scene")
    with pytest.raises(assets.AssetError):
        artgen.regenerate_asset(pk["id"], bg["id"], "x", generator=lambda *a, **k: None)


def test_job_manager_forwards_replace_and_uses_fresh_seeds(tmp_path, monkeypatch):
    echo = tmp_path / "echo_args.py"
    echo.write_text("import sys; print('ARGS:', ' '.join(sys.argv[1:]))\n", encoding="utf-8")
    monkeypatch.setenv("STUDIO_ARTGEN_CMD", f"{shlex.quote(sys.executable)} {shlex.quote(str(echo))}")
    from review.jobs import JobManager
    mgr = JobManager(tmp_path / "runs")
    job = mgr.submit_artgen("some-pack", {"item": "ruby gem"}, style="royal2d", seeds=3, replace="0123456789", seed_base=100)
    for _ in range(80):
        if mgr.get(job["id"])["status"] in ("done", "failed"):
            break
        time.sleep(0.05)
    log = (mgr.dir / job["id"] / "log.txt").read_text(encoding="utf-8")
    assert "--replace 0123456789" in log and "--seeds 101,102,103" in log
    with pytest.raises(ValueError):
        mgr.submit_artgen("p", {"item": "a", "tile": "b"}, replace="0123456789")      # replace needs exactly one subject
    with pytest.raises(ValueError):
        mgr.submit_artgen("p", {"item": "a"}, replace="not-an-id")


def test_regeneration_starts_from_the_original_picture_then_loosens_then_goes_text_only(tmp_path, monkeypatch):
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")
    pk = assets.create_pack("Dust", "t", True)
    sp = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    ImageDraw.Draw(sp).ellipse([60, 60, 200, 200], fill=(200, 60, 70, 255))
    a = assets.add_image(pk["id"], _png(sp), "item", [], "red ball")                  # a normal transparent sprite: the img2img schedule applies
    calls = []

    def fake_gen(subject, out, lora=None, seed=1, style="royal2d", role="tile", no_shadow=False, init=None, init_strength=0.0, **_kw):
        calls.append((seed, init_strength, bool(init) and Path(init).exists()))
        return _flat_bg_sprite(out, empty=True)                      # every candidate is rejected so all three attempts run

    artgen.regenerate_asset(pk["id"], a["id"], "ruby gem", workdir=tmp_path / "w", generator=fake_gen, log=lambda *_: None)
    assert calls == [(101, 0.6, True), (102, 0.4, True), (103, 0.0, False)]
    calls.clear()
    artgen.regenerate_asset(pk["id"], a["id"], "ruby gem", workdir=tmp_path / "w2", generator=fake_gen, log=lambda *_: None, reference=False)
    assert [c[1] for c in calls] == [0.0, 0.0, 0.0]                  # reference=False is the old text-only behaviour


def test_an_opaque_original_goes_to_the_edit_model_to_drop_its_backdrop(tmp_path, monkeypatch):
    pk, a = _opaque_original(tmp_path, monkeypatch)
    seen = []

    def fake_gen(subject, out, lora=None, seed=1, style="royal2d", role="tile", no_shadow=False, init=None, init_strength=0.0, edit=None, remove_bg=False, steps=None):
        seen.append(("edit" if edit else "text", remove_bg))
        return _flat_bg_sprite(out, empty=True)

    artgen.regenerate_asset(pk["id"], a["id"], "green block", workdir=tmp_path / "w", generator=fake_gen, log=lambda *_: None)
    assert seen == [("edit", True), ("edit", True), ("text", False)]
    assert "remove the background" in artgen.edit_prompt("green block", "royal2d", remove_bg=True)


def test_similarity_prefers_the_candidate_that_looks_like_the_original_and_the_best_valid_one_wins(tmp_path, monkeypatch):
    def ball(colour, box):
        im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
        ImageDraw.Draw(im).ellipse(box, fill=(*colour, 255))
        return im
    ref = ball((200, 60, 70), [40, 40, 216, 216])
    same = artgen.similarity(ball((205, 65, 75), [30, 30, 226, 226]), ref)
    other = artgen.similarity(ball((30, 120, 220), [30, 30, 226, 226]), ref)
    wide = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    ImageDraw.Draw(wide).rectangle([10, 100, 246, 150], fill=(200, 60, 70, 255))
    flat = artgen.similarity(wide, ref)
    assert same["score"] > 0.85 > other["score"] and same["score"] > flat["score"] > 0
    # cut-off original (left part missing): a complete ball covers it fully when aligned on the uncut side
    cut = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    cut.alpha_composite(ball((200, 60, 70), [40, 40, 216, 216]), (-80, 0))
    assert artgen.similarity(ball((200, 60, 70), [40, 40, 216, 216]), cut, ["left"])["iou"] > 0.8
    # best-of-N: the first valid candidate is dissimilar, the second is close -> the second is installed
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")
    pk = assets.create_pack("Best", "t", True)
    a = assets.add_image(pk["id"], _png(ball((200, 60, 70), [40, 40, 216, 216])), "item", [], "red ball")
    def fake_gen(subject, out, lora=None, seed=1, style="royal2d", role="tile", no_shadow=False, **_kw):
        im = Image.new("RGB", (384, 384), (230, 230, 230))
        d = ImageDraw.Draw(im)
        (d.rectangle((60, 150, 320, 230), fill=(200, 60, 70)) if seed == 101 else d.ellipse((110, 110, 274, 274), fill=(200, 60, 70)))
        im.save(out)
        return out
    rep = artgen.regenerate_asset(pk["id"], a["id"], "red ball", workdir=tmp_path / "w", generator=fake_gen, log=lambda *_: None)
    assert rep["replaced"] and rep["seed"] == 102 and rep["similarity"]["score"] > rep["tried"][0]["similarity"]["score"]


def test_the_generation_style_is_recorded_in_the_pack_and_preferred_for_regeneration(tmp_path, monkeypatch):
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")
    pk = assets.create_pack("Styled", "t", True)
    assert assets.gen_style(pk["id"]) is None
    def fake_gen(subject, out, lora=None, seed=1, style="royal2d", role="tile", **_kw):
        return _draw_sprite(out, (200, 60, 70))
    artgen.import_into_pack(pk["id"], {"tile": "ruby"}, workdir=tmp_path / "w", seeds=(1,), style="jelly2d", generator=fake_gen)
    assert assets.gen_style(pk["id"]) == "jelly2d"
    assert assets.get_pack(pk["id"])["id"] == pk["id"]                            # the extra key does not disturb the pack record


def test_the_init_picture_keeps_the_original_centred_on_a_flat_colour_far_from_it():
    sp = Image.new("RGBA", (300, 300), (0, 0, 0, 0))
    ImageDraw.Draw(sp).rectangle([0, 0, 120, 300], fill=(230, 230, 235, 255))       # light sprite touching the edge (cut off)
    init = artgen.make_init(sp)
    assert init.size == (512, 512) and init.mode == "RGB"
    assert init.getpixel((2, 2)) == (24, 24, 24)                                    # light subject: a dark backdrop
    assert init.getpixel((256, 256)) != (24, 24, 24)                                # the subject sits in the middle with a margin around it
    assert init.getpixel((256, 10)) == (24, 24, 24)


def test_defect_words_are_stripped_from_a_label_before_it_becomes_a_prompt():
    assert artgen.clean_subject("gem cut off at the edge") == "gem"
    assert artgen.clean_subject("towel with dust specks") == "towel"
    assert artgen.clean_subject("shirt cream on cream (low contrast)") == "shirt"
    assert artgen.clean_subject("a red apple") == "a red apple"
    assert artgen.clean_subject("jeans opaque square (no transparency)") == "jeans"


def test_a_cut_off_original_starts_loose_and_a_candidate_that_keeps_the_cut_is_rejected(tmp_path, monkeypatch):
    from studio import assetfix
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")
    pk = assets.create_pack("Cut", "t", True)
    disc = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    ImageDraw.Draw(disc).ellipse([100, 80, 460, 440], fill=(220, 60, 70, 255))
    cut = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    cut.alpha_composite(disc, (-150, 0))                                          # the left part is outside the picture
    buf = io.BytesIO()
    cut.save(buf, "PNG")
    a = assets.add_image(pk["id"], buf.getvalue(), "item", [], "red ball")
    assert "cut_off" in [i["id"] for i in assetfix.analyze(Image.open(assets.asset_path(pk["id"], a["id"])[0]), "item")["issues"]]
    seen = []

    def fake_gen(subject, out, lora=None, seed=1, style="royal2d", role="tile", no_shadow=False, init=None, init_strength=0.0, edit=None, steps=None):
        seen.append("edit" if edit else ("img2img" if init else "text"))
        bg = Image.new("RGB", (512, 512), (236, 236, 236))
        full = Image.new("RGB", (512, 512), (236, 236, 236))
        ImageDraw.Draw(full).ellipse([100, 100, 412, 412], fill=(220, 60, 70))
        keep_cut = ImageDraw.Draw(bg)
        keep_cut.pieslice([-150, 100, 262, 412], -90, 90, fill=(220, 60, 70))      # half a ball: a straight edge on the left, inside the frame
        (bg if edit or init else full).save(out)
        return out

    rep = artgen.regenerate_asset(pk["id"], a["id"], "red ball", workdir=tmp_path / "w", generator=fake_gen, log=lambda *_: None)
    assert seen == ["edit", "edit", "edit"]                                        # a cut-off original only ever goes to the edit model
    assert [t["left"] for t in rep["tried"]][:2] == [["flat_cut"], ["flat_cut"]]   # attempts that copied the cut are rejected
    assert not rep["replaced"] and rep["tried"][2]["left"] == ["flat_cut"] and assets.list_pending(pk["id"]) == []   # nothing usable: the original stays


def test_style_loras_are_picked_only_for_styles_that_need_them_and_only_if_present(tmp_path, monkeypatch):
    monkeypatch.setattr(artgen, "LORA_DIR", tmp_path)
    assert artgen.default_lora("jelly2d") is None                                  # not installed here
    (tmp_path / "jelly.safetensors").write_bytes(b"x")
    assert artgen.default_lora("jelly2d") == tmp_path / "jelly.safetensors" and artgen.default_lora("2d") == tmp_path / "jelly.safetensors"
    assert artgen.default_lora("royal2d") is None and artgen.default_lora("raw") is None
    assert artgen.default_lora("3d") is None                                       # jelly3d.safetensors is missing


def test_edit_prompt_and_colour_matching():
    p = artgen.edit_prompt("a red apple", "jelly2d")
    assert p.startswith("jellycrit style 2D game sprite of a red apple") and "complete the cut-off part" in p and "no cast shadow" in p
    assert "jellycrit" not in artgen.edit_prompt("a red apple", "royal2d")
    ref = Image.new("RGBA", (64, 64), (230, 40, 70, 255))
    drift = Image.new("RGBA", (64, 64), (240, 110, 150, 255))                  # the edit model made it pinker
    fixed = artgen.match_colors(drift, ref)
    r, g, b, a = fixed.getpixel((5, 5))
    assert abs(r - 230) <= 12 and abs(g - 40) > 20 and g < 110 and a == 255     # pulled toward the reference, within the gain limit
    empty = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    assert artgen.match_colors(empty, ref).getpixel((0, 0)) == (0, 0, 0, 0)    # nothing opaque: unchanged


def test_flux_worker_keeps_the_model_between_requests_and_survives_a_bad_request(tmp_path):
    from studio import flux_worker
    loads, saved = [], []

    class Img:
        def save(self, path):
            saved.append(path)

    class Model:
        def __init__(self, kind):
            self.kind = kind

        def generate_image(self, **kw):
            assert ("image_paths" in kw) == (self.kind == "edit")
            return Img()

    def loader(kind, lora):
        loads.append((kind, lora))
        return Model(kind)

    base = {"prompt": "p", "seed": 1, "steps": 2, "width": 64, "height": 64, "guidance": 3.0}
    lines = [json.dumps({**base, "kind": "edit", "image": "a.png", "out": "1.png", "lora": None}),
             json.dumps({**base, "kind": "edit", "image": "a.png", "out": "2.png", "lora": None}),
             "{not json",
             json.dumps({**base, "kind": "txt2img", "out": "3.png", "lora": None})]
    out = io.StringIO()
    flux_worker.main(inp=io.StringIO("\n".join(lines) + "\n"), out=out, worker=flux_worker.Worker(loader))
    replies = [json.loads(x) for x in out.getvalue().splitlines()]
    assert [r["ok"] for r in replies] == [True, True, False, True]
    assert loads == [("edit", None), ("txt2img", None)]                 # the second edit reused the loaded model
    assert saved == ["1.png", "2.png", "3.png"]


def test_generate_falls_back_to_the_one_shot_cli_when_the_worker_cannot_run(tmp_path, monkeypatch):
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    (fake_bin / "mflux-generate-flux2").write_text("")
    monkeypatch.setattr(artgen, "mflux_ready", lambda: (True, str(fake_bin / "mflux-generate-flux2")))
    monkeypatch.setattr(artgen, "_WORKER", None)
    monkeypatch.setattr(artgen, "_sock_path", lambda: str(tmp_path / "none.sock"))     # never reach a real worker that may be running on this machine
    ran = []
    monkeypatch.setattr(artgen.subprocess, "run", lambda cmd, check=True: ran.append(cmd))      # no python next to the fake binary: the worker cannot start
    artgen.generate("ruby gem", tmp_path / "o.png", seed=5)
    assert len(ran) == 1 and "--prompt" in ran[0]
    monkeypatch.setenv("PA_FLUX_WORKER", "0")
    assert artgen._worker(str(fake_bin / "python")) is None


def test_a_naturally_flat_object_is_not_mistaken_for_a_copied_cut():
    assert artgen._copied_cut(["left"], ["left"]) is True            # straight on the cut side only: the cut was copied
    assert artgen._copied_cut(["left"], ["left", "right"]) is False  # a cube: flat on both sides
    assert artgen._copied_cut(["top"], ["bottom"]) is False


def test_a_defect_free_but_very_different_edit_result_is_not_installed(tmp_path, monkeypatch):
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")
    pk = assets.create_pack("Diff", "t", True)
    sp = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    ImageDraw.Draw(sp).ellipse([40, 40, 216, 216], fill=(200, 60, 70, 255))
    a = assets.add_image(pk["id"], _png(sp), "item", [], "red ball")

    def fake_gen(subject, out, lora=None, seed=1, style="royal2d", role="tile", no_shadow=False, **_kw):
        im = Image.new("RGB", (384, 384), (230, 230, 230))
        ImageDraw.Draw(im).rectangle((150, 60, 190, 330), fill=(30, 120, 220))        # a clean sprite, but a blue bar
        im.save(out)
        return out
    rep = artgen.regenerate_asset(pk["id"], a["id"], "red ball", workdir=tmp_path / "w", generator=fake_gen, log=lambda *_: None)
    assert [t["left"] for t in rep["tried"]][:2] == [["too_different"], ["too_different"]]
    assert rep["tried"][2]["ok"] is True                                     # the text-only last resort is exempt from the check


def test_the_shared_worker_serves_several_clients_in_turn_and_exits_when_idle(tmp_path):
    from studio import flux_worker
    import tempfile
    sock = str(Path(tempfile.mkdtemp(prefix="pw")) / "w.sock")         # unix socket paths are limited to ~100 characters; pytest's tmp_path is longer
    loads = []

    class Fake(flux_worker.Worker):
        def handle(self, req):
            loads.append(req["seed"])
            if req["seed"] == 13:
                raise RuntimeError("boom")
            return {"ok": True, "out": req["out"]}

    t = threading.Thread(target=flux_worker.serve, args=(sock, 3.0, Fake(lambda *a: None)), daemon=True)
    t.start()
    for _ in range(100):
        if Path(sock).exists():
            break
        time.sleep(0.05)
    for who in range(2):                                              # two separate clients (two jobs), one server
        c = artgen.FluxWorker(python="unused", sock=sock)
        c.request({"seed": who, "out": f"o{who}.png"})
        if who == 1:
            with pytest.raises(RuntimeError, match="boom"):
                c.request({"seed": 13, "out": "x.png"})
        c.close()
    assert loads == [0, 1, 13]
    t.join(timeout=15)
    assert not t.is_alive() and not Path(sock).exists()               # idle timeout: the model would be freed here


def test_completion_tells_a_finished_object_from_a_copied_cut():
    def ball(w):
        im = Image.new("RGBA", (400, 400), (0, 0, 0, 0))
        ImageDraw.Draw(im).ellipse([20, 100, 20 + w, 300], fill=(200, 60, 70, 255))
        return im
    cut = Image.new("RGBA", (400, 400), (0, 0, 0, 0))
    ImageDraw.Draw(cut).pieslice([-80, 100, 120, 300], -90, 90, fill=(200, 60, 70, 255))      # right half of a 200 px ball
    assert artgen.completion(ball(200), cut, ["left"]) > 1.5                                   # a whole ball is twice as wide
    assert 0.9 < artgen.completion(cut, cut, ["left"]) < 1.1                                   # copying the cut adds nothing
    assert artgen.completion(ball(200), cut, ["left", "top"]) is None


def test_hue_drift_is_corrected_but_a_different_colour_is_left_alone():
    def disc(rgb):
        im = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
        ImageDraw.Draw(im).ellipse([10, 10, 118, 118], fill=(*rgb, 255))
        return im
    green, cyan = disc((30, 190, 90)), disc((30, 190, 190))          # cyan is ~40 degrees from this green
    fixed = artgen.shift_hue(cyan, green)
    h_ref, h_fix, h_cyan = artgen._mean_hue(green), artgen._mean_hue(fixed), artgen._mean_hue(cyan)
    assert abs(h_fix - h_ref) < 6 < abs(h_cyan - h_ref)
    red = disc((220, 40, 40))                                        # red vs green is not drift: unchanged
    assert artgen.shift_hue(red, green) is red
    assert artgen._mean_hue(disc((128, 128, 128))) is None            # grey has no hue to match


def test_a_candidate_that_only_copies_the_cut_is_rejected_even_when_it_is_a_little_longer(tmp_path, monkeypatch):
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")
    pk = assets.create_pack("Copy", "t", True)
    cut = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    ImageDraw.Draw(cut).ellipse([-150, 80, 262, 440], fill=(220, 60, 70, 255))                # a ball whose left part is outside the frame
    a = assets.add_image(pk["id"], _png(cut), "item", [], "red ball")
    seen = []

    def fake_gen(subject, out, lora=None, seed=1, style="royal2d", role="tile", no_shadow=False, edit=None, **_kw):
        seen.append(seed)
        im = Image.new("RGB", (512, 512), (236, 236, 236))
        d = ImageDraw.Draw(im)
        if seed < 103:
            d.pieslice([-100, 100, 312, 420], -90, 90, fill=(220, 60, 70))                   # a half ball, straight on the left: the cut copied
        else:
            d.ellipse([100, 100, 412, 412], fill=(220, 60, 70))
        im.save(out)
        return out
    rep = artgen.regenerate_asset(pk["id"], a["id"], "red ball", workdir=tmp_path / "w", generator=fake_gen, log=lambda *_: None)
    assert [t["ok"] for t in rep["tried"]][:2] == [False, False] and rep["tried"][0]["left"] in (["flat_cut"], ["not_completed"])


def test_a_cut_off_original_offers_two_valid_candidates_and_never_installs_one(tmp_path, monkeypatch):
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")
    pk = assets.create_pack("Choice", "t", True)
    cut = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    ImageDraw.Draw(cut).ellipse([-150, 80, 262, 440], fill=(220, 60, 70, 255))
    a = assets.add_image(pk["id"], _png(cut), "item", [], "red ball")
    sha0 = assets.pack_sha(pk["id"])

    def fake_gen(subject, out, lora=None, seed=1, style="royal2d", role="tile", no_shadow=False, **_kw):
        im = Image.new("RGB", (512, 512), (236, 236, 236))
        ImageDraw.Draw(im).ellipse([100, 100, 412, 412], fill=(220, 60, 70))                 # a whole ball every time: both are valid
        im.save(out)
        return out
    rep = artgen.regenerate_asset(pk["id"], a["id"], "red ball", workdir=tmp_path / "w", generator=fake_gen, log=lambda *_: None)
    assert not rep["replaced"] and rep["pending"] == 2 and len(rep["tried"]) == 2          # stops once two valid candidates exist
    assert assets.pack_sha(pk["id"]) == sha0

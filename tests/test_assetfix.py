"""Stage 1 of automatic asset fixing (studio/assetfix.py): deterministic sprite clean-up with before/after measurement."""
import io

import pytest
from PIL import Image, ImageDraw, ImageFilter

from studio import assetfix, assets

BG = "#2c1d4d"


def sprite(size=512, body=0.55, shadow=False, specks=False, offset=(0, 0), color=(220, 60, 70, 255), cut=False):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r = int(size * body / 2)
    cx, cy = size // 2 + offset[0], size // 2 + offset[1]
    if shadow:
        sh = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse([cx - r * 1.25, cy + r * 0.55, cx + r * 1.25, cy + r * 1.15], fill=(0, 0, 0, 110))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)
    if specks:
        for x, y in [(40, 40), (470, 60), (60, 450)]:
            d.ellipse([x - 12, y - 12, x + 12, y + 12], fill=color)
    if cut:
        d.rectangle([0, 0, 40, size], fill=color)
    return im


def ids(res):
    return [i["id"] for i in res["issues"]]


def test_a_clean_sprite_is_left_alone():
    res = assetfix.fix_image(sprite(), "item", BG)
    assert ids(res["before"]) == [] and res["changed"] is False and res["applied"] == []


@pytest.mark.parametrize("kind,kwargs,issue", [
    ("shadow", dict(shadow=True), "shadow"),
    ("specks", dict(specks=True), "fragments"),
    ("tiny", dict(body=0.18), "framing"),
    ("off-centre", dict(body=0.4, offset=(120, 100)), "framing"),
    ("dark on dark", dict(color=(40, 34, 70, 255)), "low_contrast"),
])
def test_each_repairable_problem_is_found_fixed_and_remeasured(kind, kwargs, issue):
    res = assetfix.fix_image(sprite(**kwargs), "item", BG)
    assert issue in ids(res["before"]), kind
    assert res["changed"] and issue in res["applied"], kind
    assert issue not in [i["id"] for i in res["remaining"]], kind          # the re-measurement agrees
    assert len(res["remaining"]) < len(res["before"]["issues"])


def test_a_fix_never_makes_things_worse_and_the_original_is_kept_when_nothing_improves():
    # a sprite with only an unfixable problem: nothing is applied, the image is returned unchanged
    cut = sprite(cut=True)
    res = assetfix.fix_image(cut, "item", BG)
    assert "cut_off" in ids(res["before"]) and "cut_off" in [i["id"] for i in res["remaining"]]
    assert res["changed"] is False and res["applied"] == []
    assert res["image"].tobytes() == cut.convert("RGBA").tobytes()


def test_opaque_images_are_reported_not_touched():
    res = assetfix.fix_image(Image.new("RGB", (128, 128), (10, 200, 10)), "item", BG)
    assert ids(res["before"]) == ["no_alpha"] and res["changed"] is False


def test_loose_pieces_remove_a_detached_shadow_but_keep_a_real_second_part():
    body = sprite(body=0.5)
    leaf = Image.new("RGBA", body.size, (0, 0, 0, 0))                                   # a real second part (about 10% of the body): must stay
    ImageDraw.Draw(leaf).ellipse([330, 60, 420, 130], fill=(30, 160, 60, 255))
    body.alpha_composite(leaf)
    assert assetfix.drop_fragments(body).getchannel("A").getextrema() == body.getchannel("A").getextrema()
    assert "fragments" not in ids(assetfix.analyze(body, "item", BG))


def test_pack_scan_apply_backup_and_restore(tmp_path, monkeypatch):
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")
    pk = assets.create_pack("Fix Pack", "t", True)
    buf = io.BytesIO()
    sprite(shadow=True).save(buf, "PNG")
    good = io.BytesIO()
    sprite().save(good, "PNG")
    a1 = assets.add_image(pk["id"], buf.getvalue(), "item", [], "shadowed")
    a2 = assets.add_image(pk["id"], good.getvalue(), "item", [], "clean")
    sha0 = assets.pack_sha(pk["id"])

    scan = assetfix.scan_pack(assets, pk["id"], BG)
    by = {r["id"]: r for r in scan["assets"]}
    assert by[a1["id"]]["changed"] and by[a1["id"]]["after_preview"].startswith("data:image/png")
    assert not by[a2["id"]]["changed"] and scan["fixable"] == 1
    assert assets.pack_sha(pk["id"]) == sha0                                           # scan writes nothing

    out = assetfix.apply_fixes(assets, pk["id"], [a1["id"], a2["id"]], BG)
    assert [f["id"] for f in out["fixed"]] == [a1["id"]] and out["failed"][0]["id"] == a2["id"]
    assert out["pack_sha"] != sha0                                                      # G17 will flag ads built with the old pack
    assert assets.has_backup(pk["id"], a1["id"]) and not assets.has_backup(pk["id"], a2["id"])
    assert assets.get_pack(pk["id"])["assets"][0]["fixed"] == ["shadow"]

    restored = assets.restore_image(pk["id"], a1["id"])
    assert "fixed" not in restored and not assets.has_backup(pk["id"], a1["id"])
    assert assets.pack_sha(pk["id"]) == sha0                                            # back to the exact original bytes


# ---------------------------------------------------------------- stage 3: 3D models
def make_glb(mins, maxs, node=None, indices=36, extra_nodes=None) -> bytes:
    """A minimal binary glTF whose JSON describes one mesh (geometry bytes are not needed: only accessor bounds are read)."""
    import json
    import struct
    j = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}],
         "nodes": [dict(node or {}, mesh=0)] + (extra_nodes or []),
         "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}],
         "accessors": [{"count": 8, "type": "VEC3", "componentType": 5126, "min": list(mins), "max": list(maxs)},
                       {"count": indices, "type": "SCALAR", "componentType": 5123}]}
    body = json.dumps(j).encode()
    body += b" " * (-len(body) % 4)
    return b"glTF" + struct.pack("<II", 2, 20 + len(body)) + struct.pack("<I", len(body)) + b"JSON" + body


def test_glb_dimensions_include_node_transforms():
    assert assetfix.glb_info(make_glb((0, 0, 0), (1, 2, 3)))["dims"] == (1.0, 2.0, 3.0)
    assert assetfix.glb_info(make_glb((0, 0, 0), (1, 1, 1), node={"scale": [2, 2, 2]}))["dims"] == (2.0, 2.0, 2.0)
    s = 2 ** -0.5                                                       # 90 degrees about X: depth becomes height
    assert assetfix.glb_info(make_glb((0, 0, 0), (1, 2, 3), node={"rotation": [s, 0, 0, s]}))["dims"] == (1.0, 3.0, 2.0)


def test_a_wide_machine_is_reported_as_auto_fitted_to_its_slot():
    res = assetfix.analyze_glb(make_glb((0, 0, 0), (1.56, 2.17, 1.5)), "machine_3d")      # the demo machine
    assert [i["id"] for i in res["issues"]] == ["oversize"] and res["issues"][0]["auto"] is True
    assert res["stats"]["fit_scale"] == 0.885 and res["stats"]["fit_dims"][0] <= 1.38 and res["stats"]["fit_dims"][2] <= 1.38


def test_a_model_that_already_fits_has_no_findings():
    assert assetfix.analyze_glb(make_glb((0, 0, 0), (1.0, 2.0, 1.0)), "machine_3d")["issues"] == []


def test_flat_and_heavy_and_unreadable_models():
    flat = assetfix.analyze_glb(make_glb((0, 0, 0), (2, 0.001, 2)), "cash_3d")
    assert "flat" in [i["id"] for i in flat["issues"]] and flat["stats"]["fit_scale"] < 1000            # sized by footprint, no 1000x blow-up
    heavy = assetfix.analyze_glb(make_glb((0, 0, 0), (1, 2, 1), indices=3 * 20001), "machine_3d")
    assert any(i["id"] == "heavy" and i["auto"] is False for i in heavy["issues"])
    for bad in (b"not a glb at all", b"glTF" + b"\x00" * 30):
        assert [i["id"] for i in assetfix.analyze_glb(bad, "machine_3d")["issues"]] == ["bad_glb"]


def test_pack_scan_lists_3d_models(tmp_path, monkeypatch):
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")
    pk = assets.create_pack("Model Pack", "t", True)
    m = assets.add_model3d(pk["id"], make_glb((0, 0, 0), (1.56, 2.17, 1.5)), "machine_3d", [], "wide washer")
    scan = assetfix.scan_pack(assets, pk["id"], BG)
    assert scan["scanned"] == 0 and [x["id"] for x in scan["models"]] == [m["id"]]
    assert scan["models"][0]["issues"][0]["id"] == "oversize"


def test_render_data_carries_the_slot_table_only_when_the_pack_has_models(tmp_path, monkeypatch):
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")
    pk = assets.create_pack("Slots Pack", "t", True)
    assert assets.load_for_render(pk["id"])["slots3d"] == {}
    assets.add_model3d(pk["id"], make_glb((0, 0, 0), (1, 1, 1)), "machine_3d", [], "m")
    data = assets.load_for_render(pk["id"])
    assert data["slots3d"] == assets.SLOTS_3D and assetfix.SLOTS_3D is assets.SLOTS_3D


def test_a_wide_model_can_be_baked_to_its_slot_and_then_reads_as_clean():
    raw = make_glb((0, 0, 0), (1.56, 2.17, 1.5))                       # the wide washer: width-limited
    assert [i["id"] for i in assetfix.analyze_glb(raw, "machine_3d")["issues"]] == ["oversize"]
    fixed, scale = assetfix.fit_glb(raw, "machine_3d")
    assert scale < 0.9 and fixed[:4] == b"glTF"
    info = assetfix.glb_info(fixed)
    assert info["dims"][0] <= assets.SLOTS_3D["machine_3d"][0] + 0.01 and info["dims"][2] <= assets.SLOTS_3D["machine_3d"][2] + 0.01
    assert assetfix.analyze_glb(fixed, "machine_3d")["issues"] == []   # nothing left to flag
    assert assetfix.fit_glb(fixed, "machine_3d") is None               # running it twice changes nothing
    assert assetfix.fit_glb(raw, "prop_3d") is None                    # a role without a slot is left alone


def test_model_repair_keeps_the_original_and_restore_puts_it_back(tmp_path, monkeypatch):
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")
    pk = assets.create_pack("Model Fix", "t", True)
    raw = make_glb((0, 0, 0), (1.56, 2.17, 1.5))
    m = assets.add_model3d(pk["id"], raw, "machine_3d", [], "wide washer")
    scan = assetfix.scan_pack(assets, pk["id"], BG)
    assert scan["models_fixable"] == 1 and scan["models"][0]["repairable"] and not scan["models"][0]["has_backup"]
    res = assetfix.apply_fixes(assets, pk["id"], [m["id"]], BG)
    assert [f["id"] for f in res["fixed"]] == [m["id"]] and not res["failed"]
    path, _ = assets.asset_path(pk["id"], m["id"])
    assert path.read_bytes() != raw
    after = assetfix.scan_pack(assets, pk["id"], BG)
    assert after["models_fixable"] == 0 and after["models"][0]["has_backup"] and after["models"][0]["issues"] == []
    assert assetfix.apply_fixes(assets, pk["id"], [m["id"]], BG)["failed"][0]["error"] == "nothing to improve"
    assets.restore_image(pk["id"], m["id"])
    assert path.read_bytes() == raw and not assets.has_backup(pk["id"], m["id"])
    assets.replace_model3d(pk["id"], m["id"], assetfix.fit_glb(raw, "machine_3d")[0])
    assets.delete_asset(pk["id"], m["id"])
    assert not list((tmp_path / "assets" / pk["id"]).glob("*.orig.glb"))      # deleting the model removes its backup too


def _with_pieces(color, soft=True):
    """A blue body with four small loose pieces of `color`; soft = translucent edges like a glow."""
    im = sprite(size=512, body=0.5, color=(40, 80, 200, 255))
    d = ImageDraw.Draw(im)
    for x, y in [(70, 80), (440, 70), (60, 430), (450, 440)]:
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=color)
    return im.filter(ImageFilter.GaussianBlur(1.2)) if soft else im


def test_bright_coloured_sparkles_are_kept_but_grey_or_white_specks_are_removed():
    """Calibrated on the real packs: the dungeon sprite's yellow sparkles are art, the jelly tiles' grey/white loose pieces are not."""
    sparkles = _with_pieces((255, 225, 90, 255))
    assert "fragments" not in ids(assetfix.analyze(sparkles, "item", BG))
    assert assetfix.drop_fragments(sparkles).getchannel("A").tobytes() == sparkles.getchannel("A").tobytes()
    specks = _with_pieces((235, 235, 235, 255))
    assert "fragments" in ids(assetfix.analyze(specks, "item", BG))
    cleaned = assetfix.drop_fragments(specks)
    assert cleaned.getchannel("A").getpixel((70, 80)) == 0 and cleaned.getchannel("A").getpixel((256, 256)) == 255


def _png(im):
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


def test_verified_repair_keeps_a_repair_that_breaks_nothing_and_reverts_one_that_does(tmp_path, monkeypatch):
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")
    pk = assets.create_pack("Verify", "t", True)
    a1 = assets.add_image(pk["id"], _png(sprite(shadow=True)), "item", [], "ball")
    a2 = assets.add_image(pk["id"], _png(sprite(specks=True, color=(60, 200, 90, 255))), "item", [], "leaf")
    path1, _ = assets.asset_path(pk["id"], a1["id"])
    original1 = path1.read_bytes()
    # 1) a repair that breaks nothing stays; the gate runner is called before and after with the pack attached
    seen = []
    ok = assetfix.apply_fixes_verified(assets, pk["id"], [a1["id"]], BG, {"module": "x"}, gate_fn=lambda c: seen.append(c["asset_pack"]) or {"G1"})
    assert seen == [pk["id"], pk["id"]] and [f["id"] for f in ok["fixed"]] == [a1["id"]]
    assert ok["verify"] == {"before": ["G1"], "after": ["G1"], "new": [], "reverted": False}
    repaired1 = path1.read_bytes()
    assert repaired1 != original1
    # 2) a repair that makes a new gate fail is undone exactly, and the earlier repair of the other asset is not touched
    calls = iter([{"G1"}, {"G1", "G6_kontrast[l]"}])
    bad = assetfix.apply_fixes_verified(assets, pk["id"], [a2["id"]], BG, {"module": "x"}, gate_fn=lambda c: next(calls))
    assert bad["fixed"] == [] and "G6_kontrast[l]" in bad["failed"][0]["error"] and bad["verify"]["reverted"] and bad["verify"]["new"] == ["G6_kontrast[l]"]
    assert path1.read_bytes() == repaired1
    assert not assets.has_backup(pk["id"], a2["id"]) and not assets.get_pack(pk["id"])["assets"][1].get("fixed")
    # 3) a failure that was already there before the repair is not blamed on it
    pre = assetfix.apply_fixes_verified(assets, pk["id"], [a2["id"]], BG, {"module": "x"}, gate_fn=lambda c: {"G9"})
    assert [f["id"] for f in pre["fixed"]] == [a2["id"]] and not pre["verify"]["reverted"]


def test_a_cut_edge_is_a_flat_line_but_a_round_or_stepped_subject_is_not():
    disc = sprite(body=0.6)
    assert assetfix.flat_edges(disc) == []                                       # a round sprite touches each extreme only briefly
    cut_inside = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    cut_inside.alpha_composite(disc, (-150, 0))                                 # shifted so the left part is gone, then re-framed inside the picture
    reframed = assetfix.reframe(cut_inside)
    assert "left" in assetfix.flat_edges(reframed) and "right" not in assetfix.flat_edges(reframed)
    assert assetfix.touched_sides(cut_inside) == ["left"] and assetfix.touched_sides(disc) == []


def test_a_sprite_much_smaller_than_its_role_peers_is_flagged_and_brought_to_their_size(tmp_path, monkeypatch):
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")
    pk = assets.create_pack("Sizes", "t", True)
    for i in range(4):
        assets.add_image(pk["id"], _png(sprite(body=0.84, color=(200 + i * 10, 60, 70, 255))), "item", [], f"peer {i}")
    odd = assets.add_image(pk["id"], _png(sprite(body=0.42, color=(60, 160, 90, 255))), "item", [], "small one")
    assert assetfix.role_targets(assets, pk["id"]) == {"item": 0.84}
    scan = assetfix.scan_pack(assets, pk["id"], None)
    flagged = [a for a in scan["assets"] if a["issues"]]
    assert [a["id"] for a in flagged] == [odd["id"]] and flagged[0]["issues"][0]["id"] == "size_outlier" and flagged[0]["changed"]
    assert assetfix.apply_fixes(assets, pk["id"], [odd["id"]], None)["fixed"][0]["applied"] == ["size_outlier"]
    path, _ = assets.asset_path(pk["id"], odd["id"])
    with Image.open(path) as im:
        assert abs(assetfix.analyze(im, "item", None, 0.84)["stats"]["cover"] - 0.84) <= 0.02
    assert not [a for a in assetfix.scan_pack(assets, pk["id"], None)["assets"] if a["issues"] and not a["has_backup"]]
    # fewer than four peers: nothing to compare against, so nothing is flagged
    pk2 = assets.create_pack("Few", "t", True)
    for i, b in enumerate((0.84, 0.84, 0.42)):
        assets.add_image(pk2["id"], _png(sprite(body=b)), "item", [], f"s{i}")
    assert assetfix.role_targets(assets, pk2["id"]) == {} and not any(a["issues"] for a in assetfix.scan_pack(assets, pk2["id"], None)["assets"])


def make_textured_glb(tex_px=(2048, 1024), dims=(1.0, 2.0, 0.6)) -> bytes:
    """A binary glTF whose binary chunk holds a mesh stub plus one embedded PNG texture (and a view after it, to prove the offsets are rebuilt)."""
    tex = Image.new("RGB", tex_px)
    ImageDraw.Draw(tex).rectangle([0, 0, tex_px[0] // 2, tex_px[1]], fill=(200, 40, 40))
    png = io.BytesIO()
    tex.save(png, "PNG")
    pngb = png.getvalue()
    pad = b"\x00" * (-len(pngb) % 4)
    tail = bytes(range(16))
    binary = bytes(12) + pngb + pad + tail
    j = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}],
         "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}],
         "accessors": [{"count": 8, "type": "VEC3", "componentType": 5126, "min": [0, 0, 0], "max": list(dims)},
                       {"count": 36, "type": "SCALAR", "componentType": 5123}],
         "buffers": [{"byteLength": len(binary)}],
         "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": 12}, {"buffer": 0, "byteOffset": 12, "byteLength": len(pngb)},
                         {"buffer": 0, "byteOffset": 12 + len(pngb) + len(pad), "byteLength": len(tail)}],
         "images": [{"bufferView": 1, "mimeType": "image/png"}], "textures": [{"source": 0}]}
    return assetfix._pack_glb(j, binary)


def test_oversized_textures_are_found_and_shrunk_without_disturbing_the_rest_of_the_file():
    raw = make_textured_glb()
    assert assetfix.glb_textures(raw) == [(0, 2048, 1024)]
    assert "big_textures" in [i["id"] for i in assetfix.analyze_glb(raw, "prop_3d")["issues"]]
    fixed, n = assetfix.shrink_textures(raw)
    assert n == 1 and assetfix.glb_textures(fixed) == [(0, 1024, 512)] and len(fixed) < len(raw)
    assert assetfix.glb_info(fixed)["dims"] == assetfix.glb_info(raw)["dims"]                 # geometry untouched
    j, binary = assetfix._glb_parts(fixed)
    last = j["bufferViews"][2]
    assert binary[last["byteOffset"]:last["byteOffset"] + last["byteLength"]] == bytes(range(16))   # the view after the texture moved with it
    assert j["buffers"][0]["byteLength"] == len(binary)
    assert assetfix.shrink_textures(fixed) is None and assetfix.analyze_glb(fixed, "prop_3d")["issues"] == []
    assert assetfix.repair_glb(fixed, "prop_3d") is None
    both, applied = assetfix.repair_glb(make_textured_glb(dims=(3.0, 2.0, 1.0)), "machine_3d")
    assert applied == ["big_textures", "oversize"] and assetfix.glb_textures(both) == [(0, 1024, 512)]


def test_contrast_is_judged_against_the_packs_own_background_when_no_colour_is_given(tmp_path, monkeypatch):
    from studio import assets
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")
    pk = assets.create_pack("Back", "t", True)
    assert assetfix.pack_backdrop(assets, pk["id"]) is None
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), (200, 200, 200)).save(buf, "PNG")
    assets.add_image(pk["id"], buf.getvalue(), "background", [], "grey wall")
    assert assetfix.pack_backdrop(assets, pk["id"]) == "#c8c8c8"
    sp = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    ImageDraw.Draw(sp).ellipse([40, 40, 216, 216], fill=(205, 205, 205, 255))             # light sprite on a light wall
    b2 = io.BytesIO()
    sp.save(b2, "PNG")
    assets.add_image(pk["id"], b2.getvalue(), "item", [], "pale ball")
    rows = assetfix.scan_pack(assets, pk["id"])["assets"]
    assert any(i["id"] == "low_contrast" for r in rows for i in r["issues"])


def _heavy_sphere_glb(n=160):
    """A textured UV sphere (about 2*n*n triangles) with positions, normals, UVs and a PNG texture, as a binary glTF."""
    import numpy as np
    lat, lon = np.meshgrid(np.linspace(0, np.pi, n + 1), np.linspace(0, 2 * np.pi, n + 1), indexing="ij")
    pos = np.stack([np.sin(lat) * np.cos(lon), np.cos(lat), np.sin(lat) * np.sin(lon)], -1).reshape(-1, 3).astype("<f4")
    uv = np.stack([lon / (2 * np.pi), lat / np.pi], -1).reshape(-1, 2).astype("<f4")
    idx = []
    for i in range(n):
        for k in range(n):
            a = i * (n + 1) + k
            idx += [a, a + n + 1, a + 1, a + 1, a + n + 1, a + n + 2]
    idx = np.array(idx, dtype="<u4")
    buf = io.BytesIO()
    Image.new("RGB", (32, 32), (200, 80, 40)).save(buf, "PNG")
    parts = [pos.tobytes(), pos.tobytes(), uv.tobytes(), idx.tobytes(), buf.getvalue()]
    binary, views, off = b"", [], 0
    for p_ in parts:
        binary += b"\x00" * (-len(binary) % 4)
        views.append({"buffer": 0, "byteOffset": len(binary), "byteLength": len(p_)})
        binary += p_
    j = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}],
         "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}, "indices": 3, "material": 0}]}],
         "materials": [{"pbrMetallicRoughness": {"baseColorTexture": {"index": 0}}}], "textures": [{"source": 0}], "images": [{"bufferView": 4, "mimeType": "image/png"}],
         "accessors": [{"bufferView": 0, "componentType": 5126, "count": len(pos), "type": "VEC3", "min": pos.min(0).tolist(), "max": pos.max(0).tolist()},
                       {"bufferView": 1, "componentType": 5126, "count": len(pos), "type": "VEC3"},
                       {"bufferView": 2, "componentType": 5126, "count": len(uv), "type": "VEC2"},
                       {"bufferView": 3, "componentType": 5125, "count": len(idx), "type": "SCALAR"}],
         "bufferViews": views, "buffers": [{"byteLength": len(binary)}]}
    return assetfix._pack_glb(j, binary)


def test_a_heavy_textured_model_is_simplified_and_stays_a_valid_smaller_file():
    pytest.importorskip("meshoptimizer")
    raw = _heavy_sphere_glb()
    info = assetfix.glb_info(raw)
    assert info["tris"] > assetfix.HEAVY_TRIS * 2
    res = assetfix.analyze_glb(raw, "character_3d")
    assert any(i["id"] == "heavy" and i["fixable"] for i in res["issues"])
    out, rep = assetfix.simplify_glb(raw)
    after = assetfix.glb_info(out)
    assert after["tris"] <= assetfix.HEAVY_TRIS * 1.15 and rep["after"] == after["tris"] and len(out) < len(raw) * 0.6
    assert all(abs(a - b) < 0.05 for a, b in zip(after["dims"], info["dims"]))              # the silhouette is kept
    j, binary = assetfix._glb_parts(out)
    assert len(j["accessors"]) == 4 and len(j["bufferViews"]) == 5                           # nothing orphaned is left behind
    assert set(j["meshes"][0]["primitives"][0]["attributes"]) == {"POSITION", "NORMAL", "TEXCOORD_0"}
    uv = assetfix._read_accessor(j, binary, j["meshes"][0]["primitives"][0]["attributes"]["TEXCOORD_0"])
    assert uv.min() >= -1e-4 and uv.max() <= 1 + 1e-4                                        # texture coordinates are intact
    assert assetfix.glb_textures(out)[0][1:] == (32, 32)                                     # the texture survived the rebuild
    # glTF structure a viewer relies on: every accessor lies inside its buffer view, every index points at a real vertex, views are 4-byte aligned
    pr = j["meshes"][0]["primitives"][0]
    nverts = j["accessors"][pr["attributes"]["POSITION"]]["count"]
    for acc in j["accessors"]:
        bv = j["bufferViews"][acc["bufferView"]]
        need = acc["count"] * assetfix._NCOMP[acc["type"]] * {5126: 4, 5125: 4, 5123: 2}[acc["componentType"]]
        assert need <= bv["byteLength"] and bv["byteOffset"] + bv["byteLength"] <= len(binary) and bv["byteOffset"] % 4 == 0
    assert assetfix._read_accessor(j, binary, pr["indices"]).max() < nverts
    assert all(j["accessors"][v]["count"] == nverts for v in pr["attributes"].values())
    assert assetfix.simplify_glb(out) is None                                                # already light: nothing to do
    rep2 = assetfix.repair_glb(raw, "character_3d")
    assert "heavy" in rep2[1]

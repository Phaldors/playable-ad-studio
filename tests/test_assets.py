"""Asset packs: upload security, labeling, budget, rights statement, version summary. Uploads are treated as untrusted input."""
import io
import sys
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from studio import assets  # noqa: E402


@pytest.fixture(autouse=True)
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")
    return tmp_path


def png(w=64, h=48, color=(200, 30, 30, 255), mode="RGBA"):
    b = io.BytesIO()
    Image.new(mode, (w, h), color if mode == "RGBA" else color[:3]).save(b, "PNG")
    return b.getvalue()


def pack(**kw):
    return assets.create_pack(kw.get("name", "Acme Candy"), kw.get("owner", "Acme Games"), kw.get("rights", True))


def test_pack_requires_name_owner_and_rights_declaration():
    with pytest.raises(assets.AssetError, match="onaylamalısın"):
        assets.create_pack("X", "Y", False)
    with pytest.raises(assets.AssetError, match="gerekli"):
        assets.create_pack("", "Y", True)
    p = pack()
    assert p["id"].startswith("acme-candy-") and assets.list_packs()[0]["owner"] == "Acme Games"


def test_image_is_reencoded_resized_and_tagged():
    p = pack()
    a = assets.add_image(p["id"], png(1200, 900), "character", ["Happy", " idle "], "Fox")
    assert a["mime"] == "image/webp" and max(a["w"], a["h"]) <= 384 and a["alpha"] and a["tags"] == ["happy", "idle"] and a["label"] == "Fox"
    path, mime = assets.asset_path(p["id"], a["id"])
    im = Image.open(path)
    assert im.format == "WEBP" and not im.info.get("exif")


def test_rejects_svg_garbage_wrong_role_and_oversize():
    p = pack()
    svg = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'
    with pytest.raises(assets.AssetError, match="SVG"):
        assets.add_image(p["id"], svg, "item")
    with pytest.raises(assets.AssetError, match="okunamadı|SVG|kabul"):
        assets.add_image(p["id"], b"not an image at all", "item")
    with pytest.raises(assets.AssetError, match="rol"):
        assets.add_image(p["id"], png(), "hacker")
    with pytest.raises(assets.AssetError, match="büyük"):
        assets.add_image(p["id"], b"x" * (assets.LIMITS["image_bytes"] + 1), "item")
    with pytest.raises(assets.AssetError, match="etiket"):
        assets.add_image(p["id"], png(), "item", ["<script>"])
    assert assets.get_pack(p["id"])["assets"] == []                     # rejected files were not saved


def test_filenames_never_reach_the_filesystem_and_ids_are_validated():
    p = pack()
    a = assets.add_image(p["id"], png(), "item", label="../../etc/passwd")
    assert a["label"] == "../../etc/passwd".replace("<", "") or "/" in a["label"]      # label is text only; not used in file path
    assert all(f.parent == assets.ASSETS_DIR / p["id"] for f in (assets.ASSETS_DIR / p["id"]).iterdir())
    for bad in ("../x", "A/B", "", "x" * 80):
        with pytest.raises(assets.AssetError):
            assets.get_pack(bad)
    with pytest.raises(assets.AssetError):
        assets.asset_path(p["id"], "../../etc/passwd")


def test_audio_magic_bytes_and_size():
    p = pack()
    wav = b"RIFF" + (36).to_bytes(4, "little") + b"WAVE" + b"\x00" * 40
    a = assets.add_audio(p["id"], wav, "pop", ["soft"], "Pop")
    assert a["mime"] == "audio/wav" and a["role"] == "pop"
    assert assets.add_audio(p["id"], b"ID3" + b"\x00" * 30, "win")["mime"] == "audio/mpeg"
    for bad, msg in ((b"\x00" * 50, "yalnız MP3"), (wav, "olayı")):
        with pytest.raises(assets.AssetError, match=msg):
            assets.add_audio(p["id"], bad, "pop" if msg != "olayı" else "explode")
    with pytest.raises(assets.AssetError, match="büyük"):
        assets.add_audio(p["id"], b"OggS" + b"\x00" * assets.LIMITS["audio_bytes"], "music")


def test_pack_budget_and_asset_count_limits(monkeypatch):
    monkeypatch.setitem(assets.LIMITS, "pack_bytes", 6000)
    p = pack()
    b = io.BytesIO()
    Image.effect_noise((128, 128), 80).convert("RGB").save(b, "PNG")      # noise: does not compress, WebP remains large
    with pytest.raises(assets.AssetError):
        for _ in range(10):
            assets.add_image(p["id"], b.getvalue(), "tile")
    monkeypatch.setitem(assets.LIMITS, "pack_bytes", 3_000_000)
    monkeypatch.setitem(assets.LIMITS, "max_assets", 2)
    q = pack(name="Other")
    assets.add_image(q["id"], png(), "item")
    assets.add_image(q["id"], png(), "item")
    with pytest.raises(assets.AssetError, match="en çok 2"):
        assets.add_image(q["id"], png(), "item")


def test_update_delete_and_sha_changes_when_tags_change():
    p = pack()
    a = assets.add_image(p["id"], png(), "item", ["gold"])
    s1 = assets.pack_sha(p["id"])
    assets.update_asset(p["id"], a["id"], role="tile", tags=["gem"], label="Gem")
    assert assets.get_pack(p["id"])["assets"][0]["role"] == "tile" and assets.pack_sha(p["id"]) != s1
    with pytest.raises(assets.AssetError):
        assets.update_asset(p["id"], a["id"], role="nonsense")
    assets.delete_asset(p["id"], a["id"])
    assert assets.get_pack(p["id"])["assets"] == []
    assets.delete_pack(p["id"])
    assert assets.list_packs() == []


def test_load_for_render_embeds_data_uris_and_summary():
    p = pack()
    assets.add_image(p["id"], png(), "character", ["idle"], "Fox")
    assets.add_image(p["id"], png(color=(0, 0, 200, 255)), "tile", [], "Gem")
    assets.add_audio(p["id"], b"OggS" + b"\x00" * 40, "win")
    d = assets.load_for_render(p["id"])
    assert d["images"]["character"][0]["src"].startswith("data:image/webp;base64,") and d["audio"]["win"][0].startswith("data:audio/ogg;base64,")
    s = assets.summary(p["id"])
    assert s["images"] == {"character": 1, "tile": 1} and s["audio"] == {"win": 1} and s["characters"] == ["Fox"] and "Acme Games" in s["text"]


def test_render_budget_is_enforced(monkeypatch):
    p = pack()
    assets.add_image(p["id"], png(300, 300), "item")
    monkeypatch.setitem(assets.LIMITS, "render_bytes", 10)
    with pytest.raises(assets.AssetError, match="sınır"):
        assets.load_for_render(p["id"])


def test_list_packs_has_cover_field():
    pack()
    assert assets.list_packs()[0]["cover"] is None

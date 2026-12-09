"""Art slots of the four puzzle flagships: a swapped picture must reach the built game, in the right place."""
import copy
import io

import pytest
from PIL import Image

from studio import artslots, assets
from studio.config import validate_config
from studio.example import EXAMPLES
from studio.render import render_html


def _png(colour) -> bytes:
    buf = io.BytesIO()
    Image.new("RGBA", (96, 96), colour).save(buf, "PNG")
    return buf.getvalue()


@pytest.fixture
def pack(monkeypatch, tmp_path):
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path)
    made = assets.create_pack("Shared", "studio", True)["id"]
    for i in range(8):
        assets.add_image(made, _png((20 * i, 90, 90, 255)), "tile", [f"t{i}"], f"tile {i}")
    return made


@pytest.mark.parametrize("module", sorted(artslots.FLAGSHIPS))
def test_a_tile_is_replaced_in_place_and_the_ad_carries_it(pack, module):
    before = [a for a in assets.get_pack(pack)["assets"]]
    done = artslots.change(module, pack, "tile.2", _png((250, 10, 200, 255)))
    after = assets.get_pack(done["pack"])["assets"]
    assert done["pack"] != pack and len(after) == len(before) and assets.get_pack(pack)["assets"] == before
    assert [a["tags"] for a in after] == [a["tags"] for a in before]              # same order, same names
    assert [a["id"] != b["id"] for a, b in zip(after, before, strict=True)] == [i == 2 for i in range(8)]
    cfg, errors = validate_config({**copy.deepcopy(EXAMPLES[module]), "asset_pack": done["pack"]})
    assert not errors, errors
    assert assets.load_for_render(done["pack"])["images"]["tile"][2]["src"] in render_html(cfg)


@pytest.mark.parametrize("module", sorted(artslots.FLAGSHIPS))
def test_other_slots_fill_and_empty(pack, module):
    for slot, _, _ in artslots.slots_of(module, pack):
        if slot.startswith("tile."):
            continue
        done = artslots.change(module, pack, slot, _png((10, 200, 10, 255)))
        assert next(s for s in done["slots"] if s["slot"] == slot)["asset"], slot
        emptied = artslots.change(module, done["pack"], slot, None)
        assert not next(s for s in emptied["slots"] if s["slot"] == slot)["asset"], slot
        break


def test_a_tile_cannot_be_removed_and_is_not_offered_without_a_set(pack):
    with pytest.raises(assets.AssetError):
        artslots.change("match3", pack, "tile.0", None)
    assert not [s for s, _, _ in artslots.slots_of("match3") if s.startswith("tile.")]

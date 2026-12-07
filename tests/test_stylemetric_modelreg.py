"""Style consistency metric (studio/stylemetric.py) and model registry (studio/modelreg.py), on synthetic pictures and tiny files."""
import random

import pytest
from PIL import Image, ImageDraw

from studio import modelreg, stylemetric as sm


def sprite(rnd, outline=True, sat=230, hue=None):
    """Synthetic 'polished' sprite: saturated rounded disc, dark outline, white highlight."""
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    hue = rnd.randrange(0, 255) if hue is None else hue
    col = Image.new("HSV", (1, 1), (hue, sat, 230)).convert("RGB").getpixel((0, 0))
    r = rnd.randrange(80, 100)
    d.ellipse((128 - r, 128 - r, 128 + r, 128 + r), fill=col + (255,), outline=(20, 20, 20, 255) if outline else col + (255,), width=10 if outline else 1)
    d.ellipse((100, 90, 130, 110), fill=(255, 255, 255, 255))
    return im


def test_consistent_sprite_passes_and_flat_washed_out_one_fails():
    rnd = random.Random(1)
    ref = sm.reference([sprite(rnd) for _ in range(16)])
    assert sm.score(sprite(rnd), ref)["consistent"]
    bad = sm.score(sprite(rnd, outline=False, sat=40), ref)
    assert not bad["consistent"] and bad["worst_property"] in sm.FEATURES and bad["distance"] > ref["threshold"]


def test_reference_refuses_tiny_sets_and_empty_sprite_is_inconsistent():
    rnd = random.Random(2)
    with pytest.raises(ValueError):
        sm.reference([sprite(rnd) for _ in range(3)])
    ref = sm.reference([sprite(rnd) for _ in range(10)])
    assert sm.score(Image.new("RGBA", (64, 64), (0, 0, 0, 0)), ref)["consistent"] is False


def test_auc_basics():
    assert sm.auc([3, 4], [1, 2]) == 1.0 and sm.auc([1, 2], [1, 2]) == 0.5 and sm.auc([1], [2]) == 0.0


def test_registry_tracks_changed_and_missing_files(tmp_path):
    w = tmp_path / "w.safetensors"
    w.write_bytes(b"abc")
    reg = tmp_path / "models.json"
    e = modelreg.add("t1", w, base="b", trigger="x", reg=reg)
    assert e["sha256"] == modelreg.sha256(w) and modelreg.provenance(w, reg) == "t1"
    assert modelreg.verify(reg, home=tmp_path)[0]["state"] == "ok"
    w.write_bytes(b"abd")
    assert modelreg.verify(reg, home=tmp_path)[0]["state"] == "changed"
    with pytest.raises(ValueError):
        modelreg.add("t1", w, base="b", reg=reg)               # same id, different weights: refused
    w.unlink()
    assert modelreg.verify(reg, home=tmp_path)[0]["state"] == "missing"

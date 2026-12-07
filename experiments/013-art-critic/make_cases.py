"""Builds cases.json and the pictures in cases/ from sprites generated earlier on this machine (run once; the result is committed).

label true = the picture shows the requirement, false = it does not. kind: correct | defect (a real generation fault) | swapped (a good picture with another requirement)."""
import json
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
PIRATE = HERE.parents[1] / "runs" / "_theme" / "1796681126"
DAY = Path.home() / "pa_lora" / "cannon_art"

STAR = "a square toy block with one white five-pointed star on it"
SKULL = "a square toy block with a white skull and crossbones on it"
CANDY = "a glass jar filled with round candies"
COINS = "a glass jar filled with coins"
CRATE = "a square wooden crate block with metal corners"
METAL = "a square block of grey-blue stone or metal with rivets"
CHEST = "a wooden treasure chest"
PALM = "a palm tree"
OAK = "a leafy green tree"
BLOSSOM = "a tree with pink blossoms"

cases = []


def add(src: Path, name: str, requirement: str, label: bool, kind: str):
    out = HERE / "cases" / f"{name}.jpg"
    if not out.exists():
        Image.open(src).convert("RGB").resize((384, 384), Image.LANCZOS).save(out, quality=90)
    cases.append({"image": f"cases/{name}.jpg", "requirement": requirement, "label": label, "kind": kind})


for i in range(6):
    add(PIRATE / f"cs_face{i}_1.png", f"p_face{i}", SKULL, False, "defect")          # a stray letter A is painted above the skull
    add(DAY / f"face{i}_1.png", f"d_face{i}", STAR, True, "correct")
    add(DAY / f"face{i}_1.png", f"d_face{i}", SKULL, False, "swapped")
for i in range(1, 6):
    add(DAY / f"jar{i}_1.png", f"d_jar{i}", CANDY, True, "correct")
    add(DAY / f"jar{i}_1.png", f"d_jar{i}", COINS, False, "swapped")
    add(PIRATE / f"cs_jar{i}_1.png", f"p_jar{i}", COINS, True, "correct")
add(PIRATE / "cs_stone_1.png", "p_crate", CRATE, True, "correct")
add(PIRATE / "cs_stone_1.png", "p_crate", METAL, False, "swapped")
add(DAY / "stone_1.png", "d_stone", METAL, True, "correct")
add(DAY / "stone_1.png", "d_stone", CRATE, False, "swapped")
add(PIRATE / "cs_tree0_1.png", "p_chest", CHEST, True, "correct")
add(PIRATE / "cs_tree0_1.png", "p_chest", PALM, False, "swapped")
add(PIRATE / "cs_tree1_1.png", "p_palm", PALM, True, "correct")
add(PIRATE / "cs_tree1_1.png", "p_palm", CHEST, False, "swapped")
add(DAY / "tree0_1.png", "d_oak", OAK, True, "correct")
add(DAY / "tree0_1.png", "d_oak", BLOSSOM, False, "swapped")
add(DAY / "tree1_1.png", "d_blossom", BLOSSOM, True, "correct")
add(DAY / "tree1_1.png", "d_blossom", PALM, False, "swapped")
(HERE / "cases.json").write_text(json.dumps(cases, indent=1))
print(len(cases), {k: sum(c["kind"] == k for c in cases) for k in ("correct", "defect", "swapped")})

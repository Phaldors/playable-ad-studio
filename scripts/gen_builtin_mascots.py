"""Generates the built-in mascot set with local FLUX: 7 characters x 4 poses (idle, happy, sad, wow), full body, one consistent design each.
Each character goes into a temporary asset pack (assets are listed in pack.json), then export_builtin_mascots() resizes the four poses to 256 px WebP
into studio/assets/mascots/<name>/ (one set for every style). Usage: PYTHONPATH=. python scripts/gen_builtin_mascots.py WORKDIR [name ...]"""
import json
import os
import subprocess
import sys
from pathlib import Path

from PIL import Image

from studio import assets

CHARS = {
    "fox": "a cheeky orange fox mascot, white chest and tail tip, big amber eyes, bushy tail, small green scarf",
    "cat": "a cute ginger kitten mascot, orange stripes, big green eyes, golden bell on a red collar, long curled tail",
    "bear": "a chubby honey-brown bear cub mascot, round ears, cream muzzle, big brown eyes, red bandana",
    "robot": "a cute chunky little robot mascot, rounded mint-teal and cream body, big dark screen face with two large glowing orange round eyes, small antenna with a glowing yellow bulb, round chest panel with a glowing star, stubby arms and legs with gold rivets",
    "alien": "a cute little green alien mascot, big shiny black eyes, two antennae with golden glowing tips, tiny silver jumpsuit",
    "knight": "a chibi knight mascot, shiny silver helmet with two small horns and a golden crown crest on top (helmet design identical in every pose), big blue eyes, small round shield and tiny sword, red cape",
    "blob": "a cute jelly slime blob mascot, glossy sky blue body, sparkly big eyes, rosy cheeks, tiny sprout on top",
}
POSES = {
    "idle": "calm friendly smile, relaxed pose",
    "happy": "jumping with both arms up, big open joyful smile, eyes closed in a happy curve",
    "sad": "drooping head, worried teary eyes, small frown, slumped shoulders",
    "wow": "amazed wide open eyes and open mouth, hands on cheeks, tiny stars around",
}
TAIL = "full body standing, 2D mobile game character"
OUT = Path(__file__).resolve().parent.parent / "studio" / "assets" / "mascots"


def generate(name: str, work: Path) -> str:
    pack = assets.create_pack(f"mascot work {name}", "local-artgen", True, "temporary pack for the built-in mascot set")["id"]
    spec = {f"character:{m}": f"{CHARS[name]}, {TAIL}, {p}" for m, p in POSES.items()}
    sp = work / f"{name}.json"
    sp.write_text(json.dumps(spec))
    subprocess.run([sys.executable, "-m", "studio.artgen", "--pack", pack, "--spec", str(sp), "--style", "royal2d", "--workdir", str(work / name), "--seeds", os.environ.get("GEN_SEEDS", "1,2,3")], check=True)
    return pack


def export(name: str, pack: str, size: int = 256) -> None:
    d = assets._dir(pack)
    got = {}
    for a in assets.get_pack(pack)["assets"]:
        if a["role"] == "character":
            got[a["tags"][0]] = d / a["file"]
    if set(got) != set(POSES):
        raise SystemExit(f"{name}: poses {sorted(got)} are not all of {sorted(POSES)}; not exporting")
    t = OUT / name
    t.mkdir(parents=True, exist_ok=True)
    for m, f in got.items():
        im = Image.open(f).convert("RGBA")
        im.thumbnail((size, size))
        im.save(t / f"{m}.webp", "WEBP", quality=88, method=6)
    print("exported", name)


if __name__ == "__main__":
    work = Path(sys.argv[1])
    work.mkdir(parents=True, exist_ok=True)
    for n in (sys.argv[2:] or CHARS):
        export(n, generate(n, work))

"""Makes several candidates for one pose of a built-in mascot (one seed each) and writes a contact sheet to choose from; --pick N installs candidate N.
Usage: PYTHONPATH=. python scripts/regen_mascot_pose.py WORKDIR NAME POSE --seeds 11,12,13,14            (generate + sheet)
       PYTHONPATH=. python scripts/regen_mascot_pose.py WORKDIR NAME POSE --pick 12                        (install the candidate made with seed 12)"""
import argparse
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image

from studio import assets

spec = importlib.util.spec_from_file_location("g", Path(__file__).with_name("gen_builtin_mascots.py"))
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)


def cand(work: Path, name: str, pose: str, seed: int) -> Path:
    p = work / f"{name}_{pose}_{seed}.webp"
    if p.exists():
        return p
    pack = assets.create_pack(f"pose work {name} {pose} {seed}", "local-artgen", True, "temporary")["id"]
    sp = work / f"{name}_{pose}_{seed}.json"
    sp.write_text(json.dumps({"character:" + pose: f"{g.CHARS[name]}, {g.TAIL}, {g.POSES[pose]}"}))
    subprocess.run([sys.executable, "-m", "studio.artgen", "--pack", pack, "--spec", str(sp), "--style", "royal2d", "--workdir", str(work / f"w_{name}_{pose}_{seed}"), "--seeds", str(seed)], check=False)
    a = [x for x in assets.get_pack(pack)["assets"] if x["role"] == "character"]
    if a:
        Image.open(assets._dir(pack) / a[0]["file"]).convert("RGBA").save(p, "WEBP", quality=92)
    assets.delete_pack(pack)
    return p


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("work"), ap.add_argument("name"), ap.add_argument("pose")
    ap.add_argument("--seeds"), ap.add_argument("--pick", type=int)
    a = ap.parse_args()
    work = Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    if a.pick:
        f = work / f"{a.name}_{a.pose}_{a.pick}.webp"
        im = Image.open(f).convert("RGBA")
        im.thumbnail((256, 256))
        im.save(g.OUT / a.name / f"{a.pose}.webp", "WEBP", quality=88, method=6)
        print("installed", f.name)
    else:
        seeds = [int(s) for s in a.seeds.split(",")]
        fs = [(s, cand(work, a.name, a.pose, s)) for s in seeds]
        fs = [(s, f) for s, f in fs if f.exists()]
        sheet = Image.new("RGB", (len(fs) * 260, 270), (75, 59, 140))
        for i, (s, f) in enumerate(fs):
            im = Image.open(f).convert("RGBA")
            im.thumbnail((256, 256))
            sheet.paste(im, (i * 260 + 2, 2), im)
        sheet.save(work / f"{a.name}_{a.pose}_sheet.png")
        print("seeds on sheet, left to right:", [s for s, _ in fs])

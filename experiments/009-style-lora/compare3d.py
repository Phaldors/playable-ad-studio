"""Held-out comparison for the 3D-style LoRA (same 4 subjects as compare.py)."""
import json, sys, time
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from studio import artgen
OUT = Path.home() / "pa_lora" / "cmp3d"; OUT.mkdir(exist_ok=True)
LORA = Path.home() / "pa_lora" / "jelly3d.safetensors"
SUBJ = ["a smiling pineapple", "a treasure chest", "a cute mushroom", "a golden key"]
res = []
for i, s in enumerate(SUBJ):
    for tag, lora in (("base3d", None), ("lora3d", LORA)):
        t = time.time()
        p = artgen.generate(s, OUT / f"{i}_{tag}.png", lora, seed=1, style="3d")
        rgba = artgen.key_out(Image.open(p)); rgba.save(OUT / f"{i}_{tag}_keyed.png")
        ok, st = artgen.quality(rgba)
        res.append({"subject": s, "variant": tag, "ok": ok, "secs": round(time.time() - t, 1), **st}); print(res[-1], flush=True)
(OUT / "results.json").write_text(json.dumps(res, indent=1))

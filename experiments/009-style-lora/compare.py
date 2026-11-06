"""Held-out comparison: same prompts/seeds with and without the style LoRA; keyed out + quality gate for both."""
import json, sys, time
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from studio import artgen

OUT = Path.home() / "pa_lora" / "cmp"
LORA = Path.home() / "pa_lora" / "jelly.safetensors"
SUBJ = ["a smiling pineapple", "a treasure chest", "a cute mushroom", "a golden key"]      # none of these is in the training set
res = []
for i, s in enumerate(SUBJ):
    for tag, lora in (("base", None), ("lora", LORA)):
        t = time.time()
        p = artgen.generate(s, OUT / f"{i}_{tag}.png", lora, seed=1)
        rgba = artgen.key_out(Image.open(p)); rgba.save(OUT / f"{i}_{tag}_keyed.png")
        ok, st = artgen.quality(rgba)
        res.append({"subject": s, "variant": tag, "ok": ok, "secs": round(time.time() - t, 1), **st})
        print(res[-1], flush=True)
(OUT / "results.json").write_text(json.dumps(res, indent=1))

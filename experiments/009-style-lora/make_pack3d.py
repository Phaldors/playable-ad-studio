"""Generate the full 'Jelly 3D' pack (tile/item/hazard/obstacle/character moods) with the 3D-style LoRA, keyed + quality-gated, imported into an asset pack."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from studio import artgen, assets

LORA = Path.home() / "pa_lora" / "jelly3d.safetensors"
pack = assets.create_pack("Jelly 3D", "Phaldors (own LoRA)", True, "3D-render style sprites generated with a style LoRA trained on our own Three.js renders; base FLUX.2-klein-base-4B (Apache 2.0).")
S = {}
for i, t in enumerate(["a red apple", "a blue gem", "a purple plum", "a green four leaf clover", "an orange", "a yellow lemon", "a pink frosted cupcake", "a strawberry"]): S[f"tile:{i}"] = t
for i, t in enumerate(["a gold coin", "a yellow star", "a red heart", "a cyan diamond"]): S[f"item:{i}"] = t
for i, t in enumerate(["a black bomb with a lit fuse", "a spiky purple sea urchin"]): S[f"hazard:{i}"] = t
for i, t in enumerate(["a green cactus", "a grey rock"]): S[f"obstacle:{i}"] = t
for mood, face in (("idle", "a calm neutral face"), ("happy", "a big happy smile"), ("sad", "a sad crying face with tears"), ("wow", "a surprised open mouth")):
    S[f"character:{mood}"] = f"a cute round orange cat mascot with {face}"
rep = artgen.import_into_pack(pack["id"], S, LORA, Path.home() / "pa_lora" / "pack3d_work", seeds=(1, 2, 3, 4), style="3d")
print(json.dumps({"pack": pack["id"], "report": rep}, indent=1))
(Path.home() / "pa_lora" / "pack3d_id.txt").write_text(pack["id"])

"""Generate a tile pack with the style LoRA and import it into an artist asset pack (keyed, quality-gated)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from studio import artgen, assets

LORA = Path.home() / "pa_lora" / "jelly.safetensors"
pack = assets.create_pack("LoRA Jelly Tiles", "Phaldors (own LoRA)", True, "Sprites generated with a style LoRA trained on our own drawn Jelly Critters pack; base model FLUX.2-klein-base-4B (Apache 2.0).")
subjects = {"tile:1": "a red apple", "tile:2": "a blue gem", "tile:3": "a purple plum", "tile:4": "a green four leaf clover", "tile:5": "an orange"}
rep = artgen.import_into_pack(pack["id"], subjects, LORA, Path.home() / "pa_lora" / "pack_work", seeds=(1, 2, 3))
print(json.dumps({"pack": pack["id"], "report": rep}, indent=1))
(Path.home() / "pa_lora" / "pack_id.txt").write_text(pack["id"])

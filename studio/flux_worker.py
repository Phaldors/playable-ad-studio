"""Persistent FLUX worker: runs in the mflux virtualenv and keeps the model loaded between requests.

Protocol (JSON lines): one request per stdin line, one reply per stdout line.
  request: {"kind": "txt2img"|"edit", "prompt", "seed", "steps", "width", "height", "guidance", "out", "lora": path|null,
            "init": path|null, "init_strength": float, "image": path|null}
  reply:   {"ok": true, "out": path} or {"ok": false, "error": "..."}
Only the standard library is imported here at module level; mflux is imported lazily so the file can be unit-tested with a fake backend.
Only ONE model is kept in memory: asking for another kind or LoRA drops the old one first.
"""
from __future__ import annotations

import json
import sys

MODEL = "flux2-klein-base-4b"


def _load(kind: str, lora: str | None):
    from mflux.models.common.config.model_config import ModelConfig
    from mflux.models.flux2.variants import Flux2Klein, Flux2KleinEdit
    cls = Flux2KleinEdit if kind == "edit" else Flux2Klein
    kw = {"model_config": ModelConfig.from_name(MODEL)}
    if lora:
        kw.update(lora_paths=[lora], lora_scales=[1.0])
    return cls(**kw)


class Worker:
    def __init__(self, loader=_load):
        self.loader, self.key, self.model = loader, None, None

    def handle(self, req: dict) -> dict:
        kind, lora = req["kind"], req.get("lora")
        key = (kind, lora)
        if key != self.key:
            self.model = None                      # free the old weights before loading the new ones
            self.model = self.loader(kind, lora)
            self.key = key
        common = dict(seed=int(req["seed"]), prompt=req["prompt"], num_inference_steps=int(req["steps"]), width=int(req["width"]),
                      height=int(req["height"]), guidance=float(req["guidance"]))
        if kind == "edit":
            img = self.model.generate_image(image_paths=[req["image"]], **common)
        elif req.get("init") and float(req.get("init_strength") or 0) > 0:
            img = self.model.generate_image(image_path=req["init"], image_strength=float(req["init_strength"]), **common)
        else:
            img = self.model.generate_image(**common)
        img.save(path=req["out"])
        return {"ok": True, "out": req["out"]}


def main(inp=None, out=None, worker: Worker | None = None) -> int:
    inp, w = inp or sys.stdin, worker or Worker()
    if out is None:
        out, sys.stdout = sys.stdout, sys.stderr   # stray prints from the model code must not corrupt the reply channel
    for line in inp:
        line = line.strip()
        if not line:
            continue
        try:
            reply = w.handle(json.loads(line))
        except Exception as e:  # noqa: BLE001 - one bad request must not kill the loaded model
            reply = {"ok": False, "error": repr(e)[:300]}
        out.write(json.dumps(reply) + "\n")
        out.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

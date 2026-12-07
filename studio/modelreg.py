"""Model and LoRA registry: which weights made which picture, and whether they are still the same weights.

`models.json` (next to the experiments) lists every adapter with its SHA-256, base model, trigger word, training data and config, and the experiment that measured it.
The weights live outside the repo (`~/pa_lora`, hundreds of MB), so the registry is how a result stays tied to the exact file that produced it:
`verify()` recomputes the hash and reports a changed or missing file. Generated assets can store the registry id (`provenance(path)`), not just a path.

CLI:  python -m studio.modelreg            list + verify every entry
      python -m studio.modelreg add <id> <path> --base flux2-klein-base-4b --trigger pkflag --experiment experiments/010-flagship-lora [--steps 950] [--data-n 79]"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "experiments" / "models.json"


def sha256(path: Path | str, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while b := f.read(chunk):
            h.update(b)
    return h.hexdigest()


def load(reg: Path = REGISTRY) -> dict:
    return json.loads(reg.read_text()) if reg.exists() else {"models": {}}


def add(mid: str, path: Path | str, *, base: str, kind: str = "lora", trigger: str = "", experiment: str = "", steps: int | None = None,
        data_n: int | None = None, rank: int | None = None, note: str = "", reg: Path = REGISTRY) -> dict:
    p = Path(path).expanduser()
    if not p.exists():
        raise FileNotFoundError(p)
    data = load(reg)
    if mid in data["models"] and data["models"][mid]["sha256"] != sha256(p):
        raise ValueError(f"'{mid}' is already registered with different weights: use a new id (a result must stay tied to one file)")
    try:
        shown = "~/" + str(p.resolve().relative_to(Path.home()))
    except ValueError:
        shown = str(p)
    entry = {"kind": kind, "base_model": base, "file": shown, "sha256": sha256(p), "bytes": p.stat().st_size, "trigger": trigger, "experiment": experiment,
             "steps": steps, "train_images": data_n, "rank": rank, "note": note, "registered": time.strftime("%Y-%m-%d")}
    data["models"][mid] = {k: v for k, v in entry.items() if v not in (None, "")}
    reg.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    return data["models"][mid]


def verify(reg: Path = REGISTRY, home: Path | None = None) -> list[dict]:
    """One row per entry: ok | missing | changed. `home` replaces ~ (tests)."""
    home = home or Path.home()
    rows = []
    for mid, e in load(reg)["models"].items():
        p = home / e["file"][2:] if e["file"].startswith("~/") else Path(e["file"])
        if not p.exists():
            rows.append({"id": mid, "state": "missing", "file": e["file"]})
        else:
            rows.append({"id": mid, "state": "ok" if sha256(p) == e["sha256"] else "changed", "file": e["file"]})
    return rows


def provenance(path: Path | str, reg: Path = REGISTRY) -> str | None:
    """Registry id of a weights file (by hash), or None when it is not registered."""
    h = sha256(path)
    return next((mid for mid, e in load(reg)["models"].items() if e["sha256"] == h), None)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd")
    a = sub.add_parser("add")
    a.add_argument("id")
    a.add_argument("path")
    a.add_argument("--base", required=True)
    a.add_argument("--trigger", default="")
    a.add_argument("--experiment", default="")
    a.add_argument("--steps", type=int)
    a.add_argument("--data-n", type=int)
    a.add_argument("--rank", type=int)
    a.add_argument("--note", default="")
    args = ap.parse_args()
    if args.cmd == "add":
        print(json.dumps(add(args.id, args.path, base=args.base, trigger=args.trigger, experiment=args.experiment, steps=args.steps, data_n=args.data_n, rank=args.rank, note=args.note), indent=1))
        return
    for r in verify():
        print(f"{'✓' if r['state'] == 'ok' else '✗'} {r['id']}: {r['state']} ({r['file']})")


if __name__ == "__main__":
    main()

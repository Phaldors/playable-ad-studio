"""cannon_smash.js = three.min.js + matter.min.js (both MIT, separate files) + logic (cannon_smash.logic.js) + 3D game source (cannon_smash.src.js). Registry only reads <name>.js; this script merges the two.
Usage: python scripts/build_cannon_smash.py   (rerun when source changes; tests/test_cannon_smash.py checks freshness)"""
from pathlib import Path

PARTS = ("three.min.js", "GLTFLoader.js", "matter.min.js", "cannon_smash.logic.js", "cannon_smash.src.js")
D = Path(__file__).resolve().parent.parent / "studio" / "ext_modules" / "cannon_smash"


def build() -> str:
    return "\n".join((D / n).read_text() for n in PARTS)


if __name__ == "__main__":
    (D / "cannon_smash.js").write_text(build())
    print("cannon_smash.js", len(build()), "bayt")

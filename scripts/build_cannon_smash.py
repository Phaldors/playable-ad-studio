"""cannon_smash.js = three.min.js + matter.min.js (ikisi MIT, ayrı dosyalar) + mantık (cannon_smash.logic.js) + 3D oyun kaynağı (cannon_smash.src.js). Registry yalnız <ad>.js okur; bu betik ikisini birleştirir.
Kullanım: python scripts/build_cannon_smash.py   (kaynak değişince yeniden çalıştır; tests/test_cannon_smash.py güncelliği denetler)"""
from pathlib import Path

PARTS = ("three.min.js", "matter.min.js", "cannon_smash.logic.js", "cannon_smash.src.js")
D = Path(__file__).resolve().parent.parent / "studio" / "ext_modules" / "cannon_smash"


def build() -> str:
    return "\n".join((D / n).read_text() for n in PARTS)


if __name__ == "__main__":
    (D / "cannon_smash.js").write_text(build())
    print("cannon_smash.js", len(build()), "bayt")

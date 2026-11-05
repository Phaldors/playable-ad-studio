"""Yönlendirme: fixture'lar studio/fixtures.py'de. Dosyaya yazmak için: python make_fixtures.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from studio.fixtures import GOOD, VARIANTS  # noqa: E402,F401

OUT = Path(__file__).parent / "fixtures"
OUT.mkdir(exist_ok=True)

if __name__ == "__main__":
    for name, (html, _) in VARIANTS.items():
        (OUT / f"{name}.html").write_text(html)
    print(len(VARIANTS), "fixture yazıldı:", ", ".join(VARIANTS))

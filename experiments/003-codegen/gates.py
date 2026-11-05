"""Yönlendirme: kapı denetleyicisi studio/gates.py'ye taşındı (2026-11-04). Spike 003 betikleri `import gates` ile çalışmaya devam eder.
Not: taşıma sonrası kapı kodu değişti (cursor:grab, G16 bilgi kapısı); spike 003 sonuçları eski sürümle üretilmişti."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import studio.gates as _g  # noqa: E402

sys.modules[__name__] = _g

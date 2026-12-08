"""Redirect: the gate checker moved to studio/gates.py (2026-11-04). Spike 003 scripts continue to work with `import gates`.
Note: gate code changed after migration (cursor:grab, G16 info gate); spike 003 results were produced with the old version."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import studio.gates as _g  # noqa: E402

sys.modules[__name__] = _g

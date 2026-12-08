"""Redirect: the fixed SDK block is in studio/sdk.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import studio.sdk as _s  # noqa: E402

sys.modules[__name__] = _s

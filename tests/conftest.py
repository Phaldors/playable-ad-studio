import pytest
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@pytest.fixture
def home_source():
    """The studio page as the browser gets it: home.html plus the stylesheet and script split out of it."""
    from pathlib import Path
    d = Path(__file__).resolve().parents[1] / "review"
    return "\n".join((d / n).read_text(encoding="utf-8") for n in ("home.html", "static/home.css", "static/home.js"))


# Fast tier: `pytest -m "not slow"`. Slow = the real-time browser matrix. One variant per module and the base-config gate runs stay in the fast tier.
SLOW_FILES = {"test_new_mechanics.py", "test_gate_fixtures.py"}


# Frozen games: only the developed ones are worked on. Their tests still run in the full suite but not in the fast tier (they carry `slow` too).
FROZEN_MODULES = ("draw_shield", "gate_rush", "odd_one", "pin_pull", "tap_away", "laundry_rush", "tidy_sort", "tap_score", "memory", "catch", "runner", "drag_drop", "sort")
FROZEN_FILES = {"test_draw_shield.py", "test_gate_rush.py", "test_odd_one.py"}
_FROZEN_ID = re.compile(r"\[(?:[^\]]*-)?(" + "|".join(FROZEN_MODULES) + r")(?:-[^\]]*)?\]$")


def pytest_collection_modifyitems(items):
    for item in items:
        matrix = item.name.startswith("test_variant_passes_gates[") and not item.name.endswith("-00]")
        frozen = item.path.name in FROZEN_FILES or bool(_FROZEN_ID.search(item.name))
        if frozen:
            item.add_marker(pytest.mark.frozen)
        if matrix or frozen or item.path.name in SLOW_FILES:
            item.add_marker(pytest.mark.slow)

import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@pytest.fixture
def home_source():
    """The studio page as the browser gets it: home.html plus the stylesheet and script split out of it."""
    from pathlib import Path
    d = Path(__file__).resolve().parents[1] / "review"
    return "\n".join((d / n).read_text(encoding="utf-8") for n in ("home.html", "static/home.css", "static/home.js"))

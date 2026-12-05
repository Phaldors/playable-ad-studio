"""First-frame thumbnails of the variants of a run: `runs/<run>/thumbs/<variant>.jpg`, made once, in one Chrome, on first open of the run page.

Why images and not live previews: a grid of 30 running playables (30 iframes with timers, audio and animation loops) is heavy and noisy; one picture per variant is enough to tell them apart, and the real playable opens on demand."""
from __future__ import annotations

import re
import threading
from pathlib import Path

VAR_ID = re.compile(r"^v\d{2,3}$")
WIDTH, HEIGHT, SCALE = 390, 844, 0.5          # phone portrait; saved at half size (195 x 422)
SETTLE_MS = 1000                              # let the first frame and the start animation draw
_RUNNING: set[str] = set()
_LOCK = threading.Lock()


def thumb_path(run_dir: Path, vid: str) -> Path:
    return Path(run_dir) / "thumbs" / f"{vid}.jpg"


def missing(run_dir: Path) -> list[str]:
    d = Path(run_dir) / "variants"
    ids = sorted(p.stem for p in d.glob("v*.html") if VAR_ID.match(p.stem)) if d.exists() else []
    return [v for v in ids if not thumb_path(run_dir, v).exists()]


def make(run_dir: Path, ids: list[str] | None = None) -> int:
    """Renders the missing thumbnails (or `ids`) of a run. Returns how many were written. One broken variant never stops the rest."""
    run_dir = Path(run_dir)
    todo = [v for v in (ids if ids is not None else missing(run_dir)) if VAR_ID.match(v) and (run_dir / "variants" / f"{v}.html").exists()]
    if not todo:
        return 0
    from playwright.sync_api import sync_playwright
    (run_dir / "thumbs").mkdir(exist_ok=True)
    done = 0
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        try:
            ctx = browser.new_context(viewport={"width": WIDTH, "height": HEIGHT}, device_scale_factor=SCALE)
            for vid in todo:
                page = ctx.new_page()
                try:
                    page.goto((run_dir / "variants" / f"{vid}.html").resolve().as_uri(), wait_until="load", timeout=15000)
                    page.wait_for_timeout(SETTLE_MS)
                    tmp = thumb_path(run_dir, vid).with_suffix(".tmp.jpg")
                    page.screenshot(path=str(tmp), type="jpeg", quality=72)
                    tmp.replace(thumb_path(run_dir, vid))
                    done += 1
                except Exception:  # noqa: BLE001
                    pass
                finally:
                    page.close()
        finally:
            browser.close()
    return done


def start_background(run_dir: Path) -> int:
    """Starts `make` in a thread unless one already runs for this run. Returns how many thumbnails are still missing."""
    run_dir = Path(run_dir)
    todo = missing(run_dir)
    if not todo:
        return 0
    with _LOCK:
        if run_dir.name in _RUNNING:
            return len(todo)
        _RUNNING.add(run_dir.name)

    def work():
        try:
            make(run_dir, todo)
        finally:
            with _LOCK:
                _RUNNING.discard(run_dir.name)
    threading.Thread(target=work, daemon=True).start()
    return len(todo)

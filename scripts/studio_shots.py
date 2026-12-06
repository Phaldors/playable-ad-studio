"""Takes the four Studio pictures used in the README (docs/img/studio_v3_*.jpg) from a running studio, light theme, English.
Usage: python scripts/studio_shots.py [http://localhost:8767] [run-id]   (needs Chrome; the studio must be running with some runs and decisions)
The pictures show whatever the studio holds, so run it against the runs you want to show."""
import json
import sys
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8767").rstrip("/")
OUT = Path(__file__).resolve().parent.parent / "docs" / "img"
W, H = 1440, 900


def runs():
    with urllib.request.urlopen(BASE + "/api/runs") as r:
        return json.load(r)


def pick_run():
    rs = [r for r in runs() if r.get("passed") and not any(w in (r["id"] + " " + (r.get("game") or "")).lower() for w in ("demo", "test", "sample"))]
    return (sys.argv[2] if len(sys.argv) > 2 else max(rs, key=lambda r: (r.get("variants") or 0, r.get("mtime") or 0))["id"])


def save(pg, name):
    pg.screenshot(path=str(OUT / f"studio_v3_{name}.jpg"), type="jpeg", quality=84)
    print("wrote", name)


with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    pg = b.new_page(viewport={"width": W, "height": H})
    pg.add_init_script("if (location.hostname) { localStorage.setItem('studio_theme', 'light'); localStorage.setItem('pas_how', '1'); }")
    pg.goto(f"{BASE}/?lang=en#gen")
    pg.wait_for_selector(".tplg .tpn")
    pg.wait_for_function("[...document.querySelectorAll('.tplg img')].every(i => i.complete && i.naturalWidth > 0)", timeout=30000)
    pg.wait_for_timeout(600)
    save(pg, "create")
    pg.goto(f"{BASE}/?lang=en#run/{pick_run()}")
    pg.reload()
    pg.wait_for_selector(".rw-card")
    pg.wait_for_function("[...document.querySelectorAll('.rw-card img')].every(i => i.complete && i.naturalWidth > 0)", timeout=30000)
    pg.wait_for_timeout(800)
    save(pg, "run")
    pg.goto(f"{BASE}/?lang=en#ai")
    pg.reload()
    pg.wait_for_function("document.querySelectorAll('#aiPack option').length > 1")
    pg.evaluate("(() => { const s = document.getElementById('aiPack'); const o = [...s.options].find(x => /royal 2d arcade/i.test(x.text)); if (o) { s.value = o.value; aiLoadGallery(); } })()")
    pg.wait_for_function("[...document.querySelectorAll('#aiGal img')].length > 0 && [...document.querySelectorAll('#aiGal img')].every(i => i.complete && i.naturalWidth > 0)", timeout=30000)
    pg.wait_for_timeout(800)
    save(pg, "ai_art")
    pg.goto(f"{BASE}/?lang=en#ana")
    pg.reload()
    pg.wait_for_selector("#anaMod .atbl")
    pg.wait_for_timeout(1000)
    save(pg, "insights")
    b.close()

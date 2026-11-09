"""Contact sheet of every drawn icon: python scripts/icons_sheet.py [style] -> runs/audit/icons_<style>.png (uses the real art.css outline rules)"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from studio.icons import ICONS  # noqa: E402

style = sys.argv[1] if len(sys.argv) > 1 else "jelly"
css = (ROOT / "studio" / "modules" / "art.css").read_text()
cells = "".join(f'<div class=c><div class=i>{svg.replace("<svg ", "<svg class=ic ", 1)}</div><span>{n}</span></div>' for n, svg in ICONS.items())
html = f'<!doctype html><meta charset=utf-8><style>{css}body{{margin:0;background:#4a7bd8;color:#fff;font:11px sans-serif}}.g{{display:grid;grid-template-columns:repeat(13,1fr);gap:6px;padding:10px}}.c{{text-align:center}}.i{{width:78px;height:78px;margin:auto}}.i svg{{width:78px;height:78px}}</style><body class="st-{style}" style="--ol:{"#0c0c1e" if style == "chunky" else "rgba(22,14,60,.88)"};--ow:{5 if style == "chunky" else 3.6}"><div class=g>{cells}</div>'
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True); pg = b.new_page(viewport={"width": 1400, "height": 640}); pg.set_content(html); pg.wait_for_timeout(300)
    pg.screenshot(path=ROOT / "runs" / "audit" / f"icons_{style}.png", full_page=True); b.close()

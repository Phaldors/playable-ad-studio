"""Denetim: her oyun için dikey (başlangıç + birkaç dokunuştan sonra) ve yatay ekran görüntüsü, modül başına tek kontak sayfası.
Kullanım: python scripts/audit_shots.py [stil]   Çıktı: runs/audit/<modül>.png"""
import copy, sys
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from studio.config import validate_config  # noqa: E402
from studio.example import EXAMPLES  # noqa: E402
from studio.render import render_html  # noqa: E402

style = sys.argv[1] if len(sys.argv) > 1 else None
OUT = ROOT / "runs" / "audit"; OUT.mkdir(parents=True, exist_ok=True)


def shot(b, html, w, h, taps):
    pg = b.new_page(viewport={"width": w, "height": h}); pg.set_content(html); pg.wait_for_timeout(900)
    a = OUT / "_a.png"; pg.screenshot(path=a)
    for k in range(taps):
        pg.mouse.click(w * (0.3 + 0.13 * (k % 5)), h * (0.45 + 0.07 * (k % 4))); pg.wait_for_timeout(350)
    pg.wait_for_timeout(500); c = OUT / "_b.png"; pg.screenshot(path=c); pg.close()
    return Image.open(a).copy(), Image.open(c).copy()


with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    for m, base in EXAMPLES.items():
        raw = copy.deepcopy(base)
        if style: raw["style"] = style
        cfg, err = validate_config(raw); assert not err, err
        html = render_html(cfg)
        p1, p2 = shot(b, html, 390, 844, 8); l1, _ = shot(b, html, 844, 390, 0)
        sheet = Image.new("RGB", (390 * 2 + 844 + 40, 844 + 20), (30, 30, 30))
        sheet.paste(p1, (10, 10)); sheet.paste(p2, (410, 10)); sheet.paste(l1, (810 + 10, 10))
        sheet.save(OUT / f"{m}.png"); print(m, flush=True)
    b.close()

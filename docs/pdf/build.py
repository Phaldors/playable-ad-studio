from pathlib import Path
from playwright.sync_api import sync_playwright
src = Path(__file__).with_name("rehber.html").resolve()
out = Path(__file__).with_name("PlayableAdStudio_Anlatim_Rehberi.pdf")
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    pg = b.new_page(); pg.goto(src.as_uri()); pg.wait_for_timeout(300)
    pg.pdf(path=str(out), format="A4", print_background=True, display_header_footer=True, margin={"top": "18mm", "bottom": "18mm", "left": "16mm", "right": "16mm"},
           header_template="<div></div>",
           footer_template='<div style="font-size:8px;color:#778;width:100%;text-align:center;font-family:Arial">Playable Ad Studio · Anlatım Rehberi · <span class="pageNumber"></span> / <span class="totalPages"></span></div>')
    b.close()
print(out, out.stat().st_size // 1024, "KB")

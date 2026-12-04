"""Writes the playable demos served by GitHub Pages: docs/play/<module>.html and docs/play/index.html.

Each demo is re-rendered with the current game templates from a finished local run (its saved config,
including the art pack the run used, which is embedded into the single HTML file). When that run is not
on this machine the built-in example config is used instead. No local plugin modules. Every page must
pass the gate suite before it is written.

Run: python scripts/build_pages.py
"""
import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from playwright.sync_api import sync_playwright  # noqa: E402

from studio.checks import check_playable  # noqa: E402
from studio.config import validate_config  # noqa: E402
from studio.example import EXAMPLES  # noqa: E402
from studio.render import render_html  # noqa: E402

OUT = ROOT / "docs" / "play"
DEMOS = [  # (module, title, what it is, how it was made, local run folder with the flagship config)
    ("match3", "Match-3 · Gem Rush", "Swipe gems to line up three or more. Boosters, crates, a goal and a move limit.",
     "Gems and mascot drawn by local FLUX.2. Passes 21 automated checks in headless Chrome.", "gem-rush-demo-v2-4915a7"),
    ("block_blast", "Block Blast", "Drag pieces onto the grid and clear lines before the board fills up.",
     "Pieces drawn by local FLUX.2; line-clear laser effect. Difficulty checked with a simulated agent.", "block-blast-flagship-584a65"),
    ("bottle_sort", "Bottle Sort · Magic Sort", "Pour colours between tubes until every tube holds one colour.",
     "Tubes and symbols from local FLUX.2; undo and a completion effect. Passes the same automated checks.", "magic-sort-flagship-1bef75"),
    ("merge_up", "Merge Up · Cozy Bakery", "Slide and merge matching treats to reach the target.",
     "Pastry tiles drawn by local FLUX.2; shockwave effect and a progress HUD.", "cozy-bakery-merge-b5aa6f"),
]


TITLES = {"match3": "Gem Rush", "block_blast": "Block Blast", "bottle_sort": "Magic Sort", "merge_up": "Cozy Bakery"}   # in-game titles for the public demos


def load_config(module, run):
    mf = ROOT / "runs" / run / "manifest.json"
    cfg = json.loads(mf.read_text(encoding="utf-8"))["config"] if mf.exists() else json.loads(json.dumps(EXAMPLES[module]))
    cfg.setdefault("texts", {})["title"] = TITLES[module]
    return cfg

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Playable Ad Studio: playable demos</title>
<style>
:root{color-scheme:dark}
*{box-sizing:border-box}
body{margin:0;font:16px/1.5 -apple-system,Helvetica,Arial,sans-serif;background:#0d1117;color:#e6edf3}
main{max-width:1180px;margin:0 auto;padding:36px 20px 56px}
h1{font-size:28px;margin:0 0 6px} p.lead{color:#9aa7b8;margin:0 0 30px;max-width:720px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:20px}
.demo{display:flex;flex-direction:column;align-items:center;text-align:center}
.phone{position:relative;width:270px;height:540px;border-radius:30px;border:7px solid #2b3340;background:#000;overflow:hidden;box-shadow:0 10px 30px #0008}
.phone img,.phone iframe{position:absolute;left:0;top:0;width:390px;height:780px;transform:scale(.6769);transform-origin:0 0;border:0}
.phone button{position:absolute;inset:0;width:100%;height:100%;border:0;background:#0003;color:#fff;font:600 18px inherit;cursor:pointer;display:flex;align-items:flex-end;justify-content:center;padding-bottom:26px}
.phone button span{background:#8f7ad1;border-radius:24px;padding:9px 22px}
.phone button:hover span{background:#a590e6}
.demo h2{font-size:19px;margin:16px 0 4px} .demo p{margin:0;color:#9aa7b8;font-size:14px;max-width:270px}
.demo p.how{margin-top:8px;font-size:12.5px;color:#8b95a5} .demo a.full{margin-top:10px;font-size:13px;color:#8f7ad1}
small{display:block;margin-top:38px;color:#8b95a5} small a{color:#8f7ad1}
</style></head><body><main>
<h1>Playable Ad Studio: try the playables</h1>
<p class="lead">Each one is a single offline HTML file produced by the pipeline from a validated config. On a computer, press Play inside the phone; on a phone, Play opens the game full screen. Sound starts after your first tap.</p>
<div class="grid">
__CARDS__
</div>
<small>Unedited renders from the pipeline with local FLUX.2 art. Difficulty was tuned with a simulated agent, not human playtests. Source and write-up:
<a href="https://github.com/Phaldors/playable-ad-studio">github.com/Phaldors/playable-ad-studio</a>.</small>
</main>
<script>
document.querySelectorAll('.phone button').forEach(function(btn){
  btn.addEventListener('click', function(){
    var href = btn.getAttribute('data-href');
    if(window.matchMedia('(pointer:coarse)').matches || innerWidth < 700){ location.href = href; return; }
    var f = document.createElement('iframe'); f.src = href; f.setAttribute('allow', 'autoplay');
    btn.parentNode.replaceChildren(f);
  });
});
</script></body></html>
"""

CARD = """<div class="demo">
<div class="phone"><img src="__M__.jpg" alt="__T__ first frame" loading="lazy"><button data-href="__M__.html" aria-label="Play __T__"><span>▶ Play</span></button></div>
<h2>__T__</h2><p>__B__</p><p class="how">__H__</p><a class="full" href="__M__.html">Open full screen ↗</a>
</div>"""


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cards = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        for module, title, blurb, how, run in DEMOS:
            cfg, err = validate_config(load_config(module, run))
            assert not err, (module, err)
            f = OUT / f"{module}.html"
            f.write_text(render_html(cfg), encoding="utf-8")
            c = check_playable(browser, f, module)
            assert c["ok"], (module, c["failed"])
            pg = browser.new_page(viewport={"width": 390, "height": 780}, device_scale_factor=1)   # first-frame poster for the landing page
            pg.goto(f.as_uri()); pg.wait_for_timeout(1500)
            pg.screenshot(path=str(OUT / f"{module}.jpg"), type="jpeg", quality=80)
            pg.close()
            print(module, "OK", f"{f.stat().st_size // 1024} KB", flush=True)
            cards.append(CARD.replace("__M__", module).replace("__T__", html.escape(title)).replace("__B__", html.escape(blurb)).replace("__H__", html.escape(how)))
        browser.close()
    (OUT / "index.html").write_text(PAGE.replace("__CARDS__", "\n".join(cards)), encoding="utf-8")
    print("wrote", OUT / "index.html")


if __name__ == "__main__":
    main()

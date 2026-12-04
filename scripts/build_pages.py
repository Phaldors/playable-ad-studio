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
DEMOS = [  # (module, title, blurb, local run folder with the flagship config)
    ("match3", "Match-3", "Swipe gems to line up three or more. Boosters, combos, a goal and a move limit.", "gem-rush-demo-v2-4915a7"),
    ("block_blast", "Block Blast", "Drag pieces onto the grid and clear lines before the board fills up.", "block-blast-flagship-584a65"),
    ("bottle_sort", "Bottle Sort", "Pour colours between tubes until every tube holds one colour.", "magic-sort-flagship-1bef75"),
    ("merge_up", "Merge Up", "Slide and merge matching tiles to reach the target.", "cozy-bakery-merge-b5aa6f"),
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
:root{{color-scheme:light dark}}
body{{margin:0;font:16px/1.5 -apple-system,Helvetica,Arial,sans-serif;background:#0d1117;color:#e6edf3}}
main{{max-width:880px;margin:0 auto;padding:32px 20px 56px}}
h1{{font-size:26px;margin:0 0 6px}} p.lead{{color:#9aa7b8;margin:0 0 28px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:16px}}
a.card{{display:block;background:#161b22;border:1px solid #30363d;border-radius:12px;padding:18px;color:inherit;text-decoration:none}}
a.card:hover{{border-color:#8f7ad1}} a.card b{{display:block;font-size:18px;margin-bottom:6px}}
a.card span{{color:#9aa7b8;font-size:14px}} a.card i{{display:block;margin-top:12px;font-style:normal;color:#8f7ad1;font-weight:600}}
small{{display:block;margin-top:28px;color:#8b95a5}} small a{{color:#8f7ad1}}
</style></head><body><main>
<h1>Playable Ad Studio: try the playables</h1>
<p class="lead">Each one is a single offline HTML file produced by the pipeline from a validated config. Best on a phone; sound starts after your first tap.</p>
<div class="grid">
{cards}
</div>
<small>Unedited renders from the pipeline with local FLUX.2 art. Source and write-up:
<a href="https://github.com/Phaldors/playable-ad-studio">github.com/Phaldors/playable-ad-studio</a>.</small>
</main></body></html>
"""


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cards = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        for module, title, blurb, run in DEMOS:
            cfg, err = validate_config(load_config(module, run))
            assert not err, (module, err)
            f = OUT / f"{module}.html"
            f.write_text(render_html(cfg), encoding="utf-8")
            c = check_playable(browser, f, module)
            assert c["ok"], (module, c["failed"])
            print(module, "OK", f"{f.stat().st_size // 1024} KB", flush=True)
            cards.append(f'<a class="card" href="{module}.html"><b>{html.escape(title)}</b><span>{html.escape(blurb)}</span><i>Play →</i></a>')
        browser.close()
    (OUT / "index.html").write_text(PAGE.format(cards="\n".join(cards)), encoding="utf-8")
    print("wrote", OUT / "index.html")


if __name__ == "__main__":
    main()

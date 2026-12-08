"""Generates variants for all modules, passes them through gates, and writes a single-file playable gallery.

Usage: python scripts/build_gallery.py [variant_count=15] [seed=3]
Output: runs/gallery/index.html (self-contained; opens in browser), runs/gallery/<module>/vNN.html, runs/gallery/results.json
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
from studio.variants import make_variants  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 15
SEED = int(sys.argv[2]) if len(sys.argv) > 2 else 3
OUT = ROOT / "runs" / "gallery"
OUT.mkdir(parents=True, exist_ok=True)

results = {}
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    for module, base in EXAMPLES.items():
        (OUT / module).mkdir(exist_ok=True)
        rows = []
        for v in make_variants(base, N, seed=SEED):
            cfg, err = validate_config(v["config"])
            assert not err, err
            page = render_html(cfg)
            f = OUT / module / f"{v['id']}.html"
            f.write_text(page)
            c = check_playable(browser, f, module)
            rows.append({"id": v["id"], "axes": v["axes"], "diff": v["diff"], "html": page, "failed": c["failed"], "ok": c["ok"]})
            print(module, v["id"], "OK" if rows[-1]["ok"] else f"KALAN {rows[-1]['failed']}", flush=True)
        results[module] = rows
    browser.close()

(OUT / "results.json").write_text(json.dumps({m: [{k: v for k, v in r.items() if k != "html"} for r in rs] for m, rs in results.items()},
                                             ensure_ascii=False, indent=1))


def card(r):
    diff = "".join(f"<li><code>{html.escape(k)}</code>: {html.escape(json.dumps(a[0], ensure_ascii=False))} → "
                   f"{html.escape(json.dumps(a[1], ensure_ascii=False))}</li>" for k, a in list(r["diff"].items())[:6]) or "<li>ana config</li>"
    badge = '<span class="ok">tüm kapılar ✓</span>' if r["ok"] else f'<span class="bad">kalan: {html.escape(", ".join(r["failed"][:4]))}</span>'
    axes = " ".join(f'<span class="chip">{a}</span>' for a in r["axes"]) or '<span class="chip">temel</span>'
    return (f'<div class="card"><div class="frame"><iframe sandbox="allow-scripts" loading="lazy" srcdoc="{html.escape(r["html"], quote=True)}"></iframe></div>'
            f'<div class="meta"><b>{r["id"]}</b> {badge}<div>{axes}</div><ul>{diff}</ul></div></div>')


tabs = "".join(f'<button data-m="{m}">{m} ({sum(r["ok"] for r in rs)}/{len(rs)})</button>' for m, rs in results.items())
sections = "".join(f'<section id="s-{m}" hidden><div class="grid">{"".join(card(r) for r in rs)}</div></section>' for m, rs in results.items())
page = f"""<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Playable Ad Studio Galeri</title>
<style>
:root{{--bg:#fafafa;--fg:#1a1a1a;--card:#fff;--line:#e2e2e2;--ok:#1b7f3b;--bad:#b3261e;--chip:#eef1f6}}
@media (prefers-color-scheme:dark){{:root{{--bg:#16181d;--fg:#eceef2;--card:#1f232b;--line:#333843;--ok:#5ad17c;--bad:#ff8a80;--chip:#2a2f3a}}}}
body{{margin:0;padding:16px;background:var(--bg);color:var(--fg);font:14px/1.4 -apple-system,Helvetica,Arial,sans-serif}}
h1{{font-size:20px;margin:0 0 4px}} p.sub{{margin:0 0 12px;opacity:.75}}
nav{{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:12px}} nav button,#rot{{border:1px solid var(--line);background:var(--card);color:var(--fg);
 padding:6px 10px;border-radius:8px;cursor:pointer;font:inherit}} nav button.on{{outline:2px solid var(--fg)}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:14px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:10px}}
.frame{{width:195px;height:422px;margin:0 auto;overflow:hidden;border-radius:10px;border:1px solid var(--line)}}
.land .frame{{width:422px;height:195px}} .land .grid{{grid-template-columns:repeat(auto-fill,minmax(440px,1fr))}}
iframe{{width:390px;height:844px;border:0;transform:scale(.5);transform-origin:0 0}}
.land iframe{{width:844px;height:390px}}
.meta{{margin-top:8px;font-size:12px}} .meta ul{{margin:4px 0 0;padding-left:16px}} .ok{{color:var(--ok)}} .bad{{color:var(--bad)}}
.chip{{background:var(--chip);border-radius:6px;padding:1px 6px;margin-right:3px;display:inline-block}} code{{font-size:11px}}
</style></head><body>
<h1>Playable Ad Studio: varyant galerisi</h1>
<p class="sub">Her kart bir varyant. Dokunarak/tıklayarak oyna. Rozet, G1-G14, tek-çağrı ve (sürükleme modüllerinde) G15 sonucu. Varyantlar yalnız JSON farkıyla üretildi.</p>
<nav>{tabs}<button id="rot">yatay / dikey</button></nav>
{sections}
<script>
var tabs=document.querySelectorAll('nav button[data-m]'),secs=document.querySelectorAll('section');
function show(m){{secs.forEach(function(s){{s.hidden=s.id!=='s-'+m;}});tabs.forEach(function(b){{b.classList.toggle('on',b.dataset.m===m);}});}}
tabs.forEach(function(b){{b.onclick=function(){{show(b.dataset.m);}};}});show(tabs[0].dataset.m);
document.getElementById('rot').onclick=function(){{document.body.classList.toggle('land');
 document.querySelectorAll('iframe').forEach(function(f){{var s=f.srcdoc;f.srcdoc='';f.srcdoc=s;}});}};
</script></body></html>"""
(OUT / "index.html").write_text(page)
tot = sum(len(rs) for rs in results.values())
good = sum(r["ok"] for rs in results.values() for r in rs)
print(f"\nGaleri: {OUT / 'index.html'}  ({good}/{tot} varyant tüm kapılardan geçti)")

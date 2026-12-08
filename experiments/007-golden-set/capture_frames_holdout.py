"""Frame capture for multi-frame judge. Same protocol for each labeled item (without judge seeing):
  frame 0 = current first frame; then 3 rounds of automatic 'test player': ~1.5s interaction per round, screenshot at end of round (frames 1-3).
Interaction: tapping clickable items (same as candidate list in the gates), tapping center of area; dragging pieces to slots for drag_drop,
dragging basket left-right for catch (real touch events). Usage: python capture_frames.py  -> data/frames/<id>_<k>.png"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from playwright.sync_api import sync_playwright  # noqa: E402
from studio import gates  # noqa: E402
from studio.checks import touch_drag  # noqa: E402

HERE = Path(__file__).parent
DATA = HERE / "data"
(DATA / "frames").mkdir(exist_ok=True)
pub = {i["id"]: i for i in json.loads((DATA / "items_public.json").read_text())}
ids = [json.loads(l)["id"] for l in (HERE / "labels" / "hook_match.jsonl").read_text().splitlines() if l.strip()]
HOLD = [i["id"] for i in json.loads((DATA / "items_public.json").read_text())][42:]   # validation: only g43-g60 (single difference)
ids = [i for i in ids if i in HOLD]

CANDS = """() => { const out=[], seen=new Set(), cta=document.getElementById('cta');
  for (const e of document.querySelectorAll('body *')) {
    if (cta && (e===cta || cta.contains(e))) continue;
    const r=e.getBoundingClientRect(); if (r.width<8||r.height<8) continue;
    const cx=r.x+r.width/2, cy=r.y+r.height/2; if (cx<0||cy<0||cx>=innerWidth||cy>=innerHeight) continue;
    const s=getComputedStyle(e); if (s.visibility==='hidden'||s.display==='none') continue;
    const clickable = ['button','a','canvas'].includes(e.tagName.toLowerCase()) || e.hasAttribute('onclick') || typeof e.onclick==='function' || s.cursor==='pointer';
    if (!clickable) continue;
    const key=Math.round(cx/8)+','+Math.round(cy/8); if (seen.has(key)) continue; seen.add(key); out.push([cx,cy]); if (out.length>=8) break; }
  return out; }"""


def play_round(page, module, rnd):
    if module == "drag_drop":
        n = page.evaluate("window.__ad.n")
        for i in range(n):
            if rnd == 0 and i >= 2 or rnd == 1 and i >= 3:   # a few pieces per round: progress should appear between frames
                break
            idx = i + (rnd * 2 if rnd else 0)
            if idx >= n:
                break
            sym = page.evaluate(f"window.__ad.sym({idx})")
            j = next((k for k in range(n) if page.evaluate(f"window.__ad.slotSym({k})") == sym), None)
            if j is not None:
                a, b = page.evaluate(f"window.__ad.rect({idx})"), page.evaluate(f"window.__ad.slotRect({j})")
                touch_drag(page, a["x"], a["y"], b["x"], b["y"])
    elif module == "catch":
        box = page.evaluate("(() => { const r = document.getElementById('field').getBoundingClientRect(); return {x: r.left + r.width / 2, y: r.top + r.height / 2}; })()")
        w = page.evaluate("innerWidth")
        touch_drag(page, box["x"], box["y"], 40 if rnd % 2 == 0 else w - 40, box["y"], steps=10)
        page.wait_for_timeout(500)
        touch_drag(page, 40 if rnd % 2 == 0 else w - 40, box["y"], w / 2, box["y"], steps=10)
    else:
        pts = [tuple(c) for c in page.evaluate(CANDS)]
        vw, vh = page.evaluate("innerWidth"), page.evaluate("innerHeight")
        pts += [(vw / 2, vh * 0.45)]
        for px, py in (pts * 2)[:10]:
            page.touchscreen.tap(min(max(px, 1), vw - 1), min(max(py, 1), vh - 1)); page.wait_for_timeout(150)
    page.wait_for_timeout(300)


with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    for n, iid in enumerate(ids, 1):
        module = pub[iid]["ad"]["module"]
        page, errs, _, closer = gates.make_page_factory(b)(390, 844)
        try:
            page.goto((DATA / "html" / f"{iid}.html").resolve().as_uri(), wait_until="load")
            page.wait_for_timeout(900)
            for rnd in range(3):
                play_round(page, module, rnd)
                page.screenshot(path=str(DATA / "frames" / f"{iid}_{rnd + 1}.png"))
        finally:
            closer()
        print(n, iid, module, "hata:", errs[:1], flush=True)
    b.close()

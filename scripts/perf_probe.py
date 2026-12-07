"""Measures how responsive a playable is on a slow phone: loads it in headless Chrome with the CPU slowed down (default 6x), taps the board a few times with a real mouse
and reports load time, long main-thread tasks (> 50 ms) and the worst tap-to-next-frame delay (Event Timing). A rough probe, not a device test: the real phone is the judge.
Usage: PYTHONPATH=. python scripts/perf_probe.py GAME [--pack PACK_ID] [--character NAME] [--cpu 6]"""
import argparse
import copy
import json

from playwright.sync_api import sync_playwright

from studio.config import validate_config
from studio.example import EXAMPLES
from studio.render import render_html

OBS = """
window.__lt = []; window.__ev = [];
new PerformanceObserver(l => l.getEntries().forEach(e => window.__lt.push(Math.round(e.duration)))).observe({type:'longtask', buffered:true});
new PerformanceObserver(l => l.getEntries().forEach(e => window.__ev.push({n:e.name, d:Math.round(e.duration), delay:Math.round(e.processingStart - e.startTime)}))).observe({type:'event', durationThreshold:16, buffered:true});
"""


def probe(game: str, pack: str = "", character: str = "fox", cpu: float = 6, taps: int = 8, style: str = "polished") -> dict:
    raw = copy.deepcopy(EXAMPLES[game])
    raw["style"] = style
    raw["character"] = "pack" if pack and character == "pack" else (character if not pack else "none")
    if pack:
        raw["asset_pack"] = pack
    cfg, errs = validate_config(raw)[:2]
    if cfg is None:
        return {"error": errs}
    html = render_html(cfg)
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        pg = b.new_page(viewport={"width": 390, "height": 844}, has_touch=False)
        cdp = pg.context.new_cdp_session(pg)
        cdp.send("Emulation.setCPUThrottlingRate", {"rate": cpu})
        import time
        t0 = time.time()
        pg.set_content(html, wait_until="load")
        pg.evaluate(OBS)                                  # buffered observers also report what happened during load
        pg.wait_for_timeout(1500)
        load = round((time.time() - t0) * 1000)
        box = pg.evaluate("(()=>{const r=(document.querySelector('#field')||document.body).getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()")
        for i in range(taps):
            x = box[0] + box[2] * (0.2 + 0.6 * ((i * 37) % 10) / 10)
            y = box[1] + box[3] * (0.35 + 0.4 * ((i * 53) % 10) / 10)
            pg.mouse.click(x, y)
            pg.wait_for_timeout(700)
        ev = pg.evaluate("window.__ev"); lt = pg.evaluate("window.__lt")
        b.close()
    return {"game": game, "pack": bool(pack), "kb": round(len(html) / 1000), "load_ms": load, "long_tasks": sorted(lt, reverse=True)[:6], "worst_event_ms": max([e["d"] for e in ev] or [0]), "worst_input_delay_ms": max([e["delay"] for e in ev] or [0])}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("game"), ap.add_argument("--pack", default=""), ap.add_argument("--character", default="fox"), ap.add_argument("--cpu", type=float, default=6)
    a = ap.parse_args()
    print(json.dumps(probe(a.game, a.pack, a.character, a.cpu)))

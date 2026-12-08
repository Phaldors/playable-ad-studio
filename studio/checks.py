"""Gate package for templated playables: spike 003's G1-G14 checker + the module-specific G15 (touch dragging).

G15 = (1) computed touch-action:none on draggable elements, (2) real touch-event dragging through CDP produces a result.
G15 applies only to templates with dragging (drag_drop, catch); these modules provide the `window.__ad` interface (piece/slot positions).
It cannot be applied to free-form HTML: which element is draggable is unknown."""
import json
import re
from pathlib import Path

from . import gates
from .config import validate_config
from .render import render_html

VIEWPORTS = {"p": (390, 844), "l": (844, 390)}
G15_MODULES = {"drag_drop", "catch"}


def touch_drag(page, x0, y0, x1, y1, steps=8):
    """Real touch events (CDP): touchStart -> touchMove... -> touchEnd."""
    cdp = page.context.new_cdp_session(page)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x0, "y": y0}]})
    for i in range(1, steps + 1):
        cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x0 + (x1 - x0) * i / steps, "y": y0 + (y1 - y0) * i / steps}]})
        page.wait_for_timeout(16)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    page.wait_for_timeout(120)


def _touch_action_none(page, selector):
    """On real phones, the browser takes over scrolling and cancels dragging; emulation does not catch this, so style is checked."""
    bad = page.evaluate("(sel) => Array.from(document.querySelectorAll(sel)).filter(e => getComputedStyle(e).touchAction !== 'none').length", selector)
    return bad == 0


def _g15_drag_drop(page):
    if not _touch_action_none(page, ".dpiece"):
        return False, "sürüklenen parçalarda touch-action:none yok (gerçek cihazda sürükleme iptal olur)"
    n = page.evaluate("window.__ad.n")
    total = page.evaluate("window.__ad.total || window.__ad.n")      # total pieces including decoys
    for i in range(total):
        sym = page.evaluate(f"window.__ad.sym({i})")
        j = next((k for k in range(n) if page.evaluate(f"window.__ad.slotSym({k})") == sym), None)
        if j is None:
            if total > n:
                continue                                              # decoy piece: expected not to fit any slot
            return False, f"parça {i} için yuva yok"
        a, b = page.evaluate(f"window.__ad.rect({i})"), page.evaluate(f"window.__ad.slotRect({j})")
        touch_drag(page, a["x"], a["y"], b["x"], b["y"])
    score = page.evaluate("window.__ad.score()")
    return score == n, f"{score}/{n} parça dokunmatik sürüklemeyle yerleşti"


def _g15_catch(page):
    if not _touch_action_none(page, "#field"):
        return False, "oyun alanında touch-action:none yok (gerçek cihazda sürükleme iptal olur)"
    left = lambda: page.evaluate("document.getElementById('basket').getBoundingClientRect().left")  # noqa: E731
    box = page.evaluate("(() => { const r = document.getElementById('field').getBoundingClientRect(); return {x: r.left + r.width / 2, y: r.top + r.height / 2}; })()")
    before = left()
    touch_drag(page, box["x"], box["y"], 40, box["y"])
    mid = left()
    touch_drag(page, 40, box["y"], page.evaluate("innerWidth") - 40, box["y"])
    after = left()
    ok = mid < before - 50 and after > mid + 50
    return ok, f"sepet x: {before:.0f} → {mid:.0f} → {after:.0f}"


def check_g15(browser, html_path, module):
    """{'G15_touch_drag[p]': (ok, detail), 'G15_touch_drag[l]': ...}; empty dictionary for inapplicable modules."""
    if module not in G15_MODULES:
        return {}
    fn = {"drag_drop": _g15_drag_drop, "catch": _g15_catch}[module]
    out = {}
    for tag, (vw, vh) in VIEWPORTS.items():
        page, errors, _, closer = gates.make_page_factory(browser)(vw, vh)
        try:
            page.goto(Path(html_path).resolve().as_uri(), wait_until="load")
            page.wait_for_timeout(300)
            ok, detail = fn(page)
            if errors:
                ok, detail = False, f"{detail}; sayfa hatası: {errors[:1]}"
        except Exception as e:  # noqa: BLE001
            ok, detail = False, f"hata: {repr(e)[:120]}"
        finally:
            closer()
        out[f"G15_touch_drag[{tag}]"] = (ok, detail)
    return out


CONFIG_RE = re.compile(r'<script type="application/json" id="ad-config">(.*?)</script>', re.S)


def check_g17(html, brand_rules=None):
    """G17 config: passes embedded config schema and pre-render rules, is reproduced exactly from HTML config.

    The last condition ensures that the HTML has not been manually modified outside of the config (no drift) and that the config truly defines the game being played.
    (ok, detail).
    """
    m = CONFIG_RE.search(html)
    if not m:
        return False, "ad-config bloğu yok"
    try:
        raw = json.loads(m.group(1).replace("<\\/", "</"))
    except json.JSONDecodeError as e:
        return False, f"config JSON'u çözümlenemedi: {e}"
    cfg, errors = validate_config(raw, brand_rules)
    if errors:
        return False, "; ".join(errors[:3])
    if render_html(cfg) != html:
        return False, "HTML, gömülü config'ten birebir üretilemiyor (config dışında değişiklik var)"
    return True, f"{cfg.module}: şema, kurallar ve yeniden üretim tamam"


def check_playable(browser, html_path, module, brand_rules=None):
    """G1-G14 + G16 (full mraid.open on CTA click) + G17 (config) + (if any) G15. {'flat', 'details', 'ok', 'failed'}"""
    c = gates.check_file(browser, html_path)
    flat, details = {}, {}
    for k, v in c["flat"].items():
        nk = k.replace("info_G3d_tek_cagri", "G16_tek_cagri")  # info gate promoted to a blocking gate
        flat[nk], details[nk] = v, c["details"].get(k)
    for k, (ok, detail) in check_g15(browser, html_path, module).items():
        flat[k], details[k] = ok, detail
    flat["G17_config"], details["G17_config"] = check_g17(Path(html_path).read_text(), brand_rules)
    failed = [k for k, v in flat.items() if not v and not k.startswith("info_")]   # info_* is an info gate (e.g. tight 3:1 contrast): enters report, does not stop production
    return {"flat": flat, "details": details, "failed": failed, "ok": not failed}

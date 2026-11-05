"""Şablonlu playable'lar için kapı paketi: spike 003'ün G1-G14 denetleyicisi + modüle özel G15 (dokunmatik sürükleme).

G15 = (1) sürüklenen öğelerde hesaplanmış touch-action:none, (2) CDP ile gerçek dokunma olayları sürüklemesi sonuç veriyor.
G15 yalnızca sürükleme içeren şablonlarda (drag_drop, catch) uygulanır; bu modüller `window.__ad` arayüzünü sağlar
(parça/yuva konumları). Serbest HTML için uygulanamaz: hangi öğenin sürüklenebilir olduğu bilinmez.
"""
import json
import re
from pathlib import Path

from . import gates
from .config import validate_config
from .render import render_html

VIEWPORTS = {"p": (390, 844), "l": (844, 390)}
G15_MODULES = {"drag_drop", "catch"}


def touch_drag(page, x0, y0, x1, y1, steps=8):
    """Gerçek dokunma olayları (CDP): touchStart -> touchMove... -> touchEnd."""
    cdp = page.context.new_cdp_session(page)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x0, "y": y0}]})
    for i in range(1, steps + 1):
        cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x0 + (x1 - x0) * i / steps, "y": y0 + (y1 - y0) * i / steps}]})
        page.wait_for_timeout(16)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    page.wait_for_timeout(120)


def _touch_action_none(page, selector):
    """Gerçek telefonda tarayıcı kaydırmayı devralıp sürüklemeyi iptal eder; emülasyon bunu yakalamaz, bu yüzden stil denetlenir."""
    bad = page.evaluate("(sel) => Array.from(document.querySelectorAll(sel)).filter(e => getComputedStyle(e).touchAction !== 'none').length", selector)
    return bad == 0


def _g15_drag_drop(page):
    if not _touch_action_none(page, ".dpiece"):
        return False, "sürüklenen parçalarda touch-action:none yok (gerçek cihazda sürükleme iptal olur)"
    n = page.evaluate("window.__ad.n")
    total = page.evaluate("window.__ad.total || window.__ad.n")      # yem parçalar (decoys) dahil toplam parça
    for i in range(total):
        sym = page.evaluate(f"window.__ad.sym({i})")
        j = next((k for k in range(n) if page.evaluate(f"window.__ad.slotSym({k})") == sym), None)
        if j is None:
            if total > n:
                continue                                              # yem parça: hiçbir yuvaya uymaması beklenir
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
    """{'G15_touch_drag[p]': (ok, detay), 'G15_touch_drag[l]': ...}; uygulanamayan modüllerde boş sözlük."""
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
    """G17 config: gömülü config şemadan ve render öncesi kurallardan geçiyor, HTML config'ten birebir yeniden üretiliyor.

    Son koşul, HTML'in config dışında elle değiştirilmediğini (sürüklenme yok) ve config'in gerçekten oynanan oyunu
    tanımladığını garanti eder. (ok, detay).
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
    """G1-G14 + G16 (CTA tıklamasında tam bir mraid.open) + G17 (config) + (varsa) G15. {'flat', 'details', 'ok', 'failed'}"""
    c = gates.check_file(browser, html_path)
    flat, details = {}, {}
    for k, v in c["flat"].items():
        nk = k.replace("info_G3d_tek_cagri", "G16_tek_cagri")  # bilgi kapısı zorunlu kapıya yükseltildi
        flat[nk], details[nk] = v, c["details"].get(k)
    for k, (ok, detail) in check_g15(browser, html_path, module).items():
        flat[k], details[k] = ok, detail
    flat["G17_config"], details["G17_config"] = check_g17(Path(html_path).read_text(), brand_rules)
    failed = [k for k, v in flat.items() if not v and not k.startswith("info_")]   # info_* bilgi kapısıdır (ör. sıkı 3:1 kontrast): rapora girer, üretimi durdurmaz
    return {"flat": flat, "details": details, "failed": failed, "ok": not failed}

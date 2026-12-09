"""Playable gate checker (G1-G14; later gates G15-G17 in checks.py and informational G18-G20 below). Playwright + system Chrome.

Canonical location: studio/gates.py (moved from spike 003 on 2026-11-04). experiments/003-codegen/gates.py is a thin redirect.
Changed after the move (after spike 003 results): cursor:grab counts as clickable; the info_G3d_tek_cagri informational gate was added.

Assumption added to the contract: the CTA button carries id="cta" (written in the generator prompt).
Non-automated gates: G11 (timer starts after the first interaction) -> manual; G13 only when WebGL is used, and it is only a static try/catch search (Cannon Smash's real fallback is tested in tests/test_cannon_smash.py).
G12 also measures Web Audio sources now (2026-11-06). Gate and detail keys are in Turkish for historical reasons (e.g. G6_kontrast = contrast); renaming them would break
recorded results, so they stay as they are."""
import io
import re
import time
from pathlib import Path

from PIL import Image

MRAID_STUB = """
(function(){
  var L={}, state='loading'; window.__mraid={calls:[]}; var viewable=(window.__viewableInit!==false);
  window.__audioStarts=0;   // G12: Web Audio sources started before the first touch (oscillator / buffer source)
  try{ var _st=AudioScheduledSourceNode.prototype.start; AudioScheduledSourceNode.prototype.start=function(){ window.__audioStarts++; return _st.apply(this,arguments); }; }catch(e){}
  window.__mut=0; try{ new MutationObserver(function(l){window.__mut+=l.length;}).observe(document,{subtree:true,childList:true,attributes:true,characterData:true}); }catch(e){}
  window.mraid={
    getState:function(){return state;}, getVersion:function(){return '2.0';},
    addEventListener:function(e,f){(L[e]=L[e]||[]).push(f); if(e==='ready'&&state==='default'){setTimeout(f,0);}},
    removeEventListener:function(e,f){L[e]=(L[e]||[]).filter(function(x){return x!==f;});}, isViewable:function(){return viewable;}, getPlacementType:function(){return 'inline';},
    open:function(u){window.__mraid.calls.push({fn:'open',url:String(u)});}, close:function(){}, expand:function(){},
    useCustomClose:function(){}, getExpandProperties:function(){return {width:innerWidth,height:innerHeight};},
    setExpandProperties:function(){}, getScreenSize:function(){return {width:innerWidth,height:innerHeight};},
    getMaxSize:function(){return {width:innerWidth,height:innerHeight};}
  };
  window.__mraid.fire=function(e){var a=Array.prototype.slice.call(arguments,1); if(e==='viewableChange'){viewable=!!a[0];} (L[e]||[]).slice().forEach(function(f){try{f.apply(null,a);}catch(x){}});};   // tests: fires the visibility event
  setTimeout(function(){state='default';(L.ready||[]).forEach(function(f){try{f();}catch(e){}});},150);
})();
"""

VIEWPORTS = {"portrait": (390, 844), "landscape": (844, 390)}
MAX_BYTES = 5 * 1024 * 1024


PTOP_JS = "() => { const e=document.getElementById('rplayer'); return e ? e.getBoundingClientRect().top : null; }"


def lum(c):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(c[0]) + 0.7152 * ch(c[1]) + 0.0722 * ch(c[2])


def contrast(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


# Color blindness simulation (Machado, Oliveira, Fernandes 2009, severity 1.0; on linear RGB). Limit: measures only the LUMINANCE contrast of the simulated colors;
# colors separated by tone but with same brightness already drop in G6, the actual info added here is the loss of brightness in red/blue tones (e.g. red CTA on dark background).
CVD = {
    "protan": ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216), (-0.003882, -0.048116, 1.051998)),
    "deutan": ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.011820, 0.042940, 0.968881)),
    "tritan": ((1.255528, -0.076749, -0.178779), (-0.078411, 0.930809, 0.147602), (0.004733, 0.691367, 0.303900)),
}


def simulate_cvd(rgb, kind):
    lin = [(v / 255 / 12.92) if v / 255 <= 0.04045 else (((v / 255) + 0.055) / 1.055) ** 2.4 for v in rgb[:3]]
    out = []
    for row in CVD[kind]:
        x = max(0.0, min(1.0, sum(r * c for r, c in zip(row, lin))))
        out.append(round(255 * (12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055)))
    return tuple(out)


def cvd_contrasts(fill, surround, text):
    """{type: (button/environment, text/button)} for three types of color blindness."""
    return {k: (contrast(simulate_cvd(fill, k), simulate_cvd(surround, k)), contrast(simulate_cvd(text, k), simulate_cvd(fill, k))) for k in CVD}


def parse_rgb(s):
    m = re.match(r"rgba?\(\s*(\d+)[, ]+(\d+)[, ]+(\d+)(?:[, /]+([\d.]+))?", s or "")
    if not m:
        return None, 0
    return (int(m[1]), int(m[2]), int(m[3])), float(m[4]) if m[4] is not None else 1.0


def median_color(img, boxes):
    px = []
    for (x0, y0, x1, y1) in boxes:
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(img.width, x1), min(img.height, y1)
        if x1 > x0 and y1 > y0:
            px.extend(img.crop((x0, y0, x1, y1)).convert("RGB").getdata())
    if not px:
        return None
    return tuple(sorted(p[i] for p in px)[len(px) // 2] for i in range(3))


def diff_ratio(a, b, tol=24):
    pa, pb = a.convert("RGB").getdata(), b.convert("RGB").getdata()
    n = sum(1 for x, y in zip(pa, pb) if max(abs(x[0] - y[0]), abs(x[1] - y[1]), abs(x[2] - y[2])) > tol)
    return n / max(len(pa), 1)


def static_gates(html):
    g = {}
    size = len(html.encode())
    g["G1_boyut"] = (size <= MAX_BYTES, f"{size} bayt")
    cleaned = re.sub(r"https?://example\.com/store", "", html)
    cleaned = re.sub(r"https?://www\.w3\.org/\d+/\w+", "", cleaned)  # svg/xlink namespaces
    ext = re.findall(r"""(?:src|href)\s*=\s*["']\s*https?://[^"']+|url\(\s*["']?https?://|@import\s+["']?https?://|(?:fetch|XMLHttpRequest|WebSocket|import)\s*\(\s*["']https?://""", cleaned)
    g["G2s_harici_kaynak_yok"] = (not ext, f"{len(ext)} harici referans" if ext else "")
    # alias (m = window.mraid; m.open(...)) can be used: only mraid reference + search for one .open( call;
    # the authoritative gate is dynamic G3d (real mraid.open call observed on click)
    g["G3s_mraid_open"] = (bool(re.search(r"\bmraid\b", html) and re.search(r"\.open\(", html)), "")
    g["G3s_ready_bekliyor"] = (bool(re.search(r"getState\(\)|addEventListener\(\s*['\"]ready", html)), "")
    uses_webgl = bool(re.search(r"webgl|WebGLRenderingContext", html, re.I))
    g["G13_webgl_yedek"] = ((not uses_webgl) or ("try" in html and "catch" in html), "WebGL kullanılmıyor" if not uses_webgl else "")
    return g


INSIDE_MIN = 0.9                       # share of the board / HUD box that must lie on the screen
RAW_WORDS = r"(undefined|NaN|null|\[object Object\])"


def play_area_gates(page):
    """G21 board visible and on screen, G22 HUD on screen, G23 nothing covers the middle of the board, G24 no raw debug word (undefined, NaN, null, [object Object]) in the visible text."""
    m = page.evaluate("""([raw]) => {
      const vw = innerWidth, vh = innerHeight;
      const info = (e) => { if (!e) return null; const r = e.getBoundingClientRect(), s = getComputedStyle(e);
        const w = Math.max(0, Math.min(r.right, vw) - Math.max(r.left, 0)), h = Math.max(0, Math.min(r.bottom, vh) - Math.max(r.top, 0));
        return { shown: s.display !== 'none', vis: s.visibility !== 'hidden' && s.display !== 'none' && parseFloat(s.opacity) > 0, frac: r.width * r.height > 0 ? (w * h) / (r.width * r.height) : 0 }; };
      const f = document.getElementById('field'), hud = document.getElementById('hud');
      let own = true;
      if (f) { const r = f.getBoundingClientRect(); const t = document.elementFromPoint(Math.min(Math.max(r.left + r.width / 2, 0), vw - 1), Math.min(Math.max(r.top + r.height / 2, 0), vh - 1)); own = !!t && (t === f || f.contains(t)); }
      const hit = (document.body.innerText || '').match(new RegExp('(^|[^A-Za-z0-9_])' + raw + '($|[^A-Za-z0-9_])'));
      return { field: info(f), hud: info(hud), own, raw: hit ? hit[2] : null }; }""", [RAW_WORDS])
    res = {}
    f, h = m["field"], m["hud"]
    res["G21_tahta_gorunur"] = (True, "#field yok") if not f else (f["vis"] and f["frac"] >= INSIDE_MIN, f"görünür={f['vis']}, ekranda=%{f['frac'] * 100:.0f}")
    res["G22_hud_gorunur"] = (True, "#hud yok ya da bilerek gizli") if not h or not h["shown"] else (h["vis"] and h["frac"] >= INSIDE_MIN, f"görünür={h['vis']}, ekranda=%{h['frac'] * 100:.0f}")
    res["G23_tahta_ortulu_degil"] = (m["own"], "tahtanın ortası başka bir öğenin altında" if not m["own"] else "")
    res["G24_ham_metin_yok"] = (not m["raw"], f"görünen metinde '{m['raw']}'" if m["raw"] else "")
    return res


def dynamic_gates(page_factory, html_path, orient):
    vw, vh = VIEWPORTS[orient]
    res = {}
    page, errors, blocked, closer = page_factory(vw, vh)
    try:
        t0 = time.time()
        page.goto(Path(html_path).resolve().as_uri(), wait_until="load", timeout=15000)
        load_ms = int((time.time() - t0) * 1000)
        page.wait_for_timeout(700)
        res["G4_yukleniyor_hatasiz"] = (not errors, "; ".join(errors[:2]))
        res["G14_yuklenme_suresi"] = (load_ms <= 3000, f"{load_ms} ms")
        res["G2d_harici_istek_yok"] = (not blocked, f"{len(blocked)} engellenen istek: {blocked[:2]}" if blocked else "")

        # G21-G24 (added 2026-12-10, experiment 013): faults the CTA gates do not look at. Thresholds come from the 216 real variants in runs/ (field and HUD were always 100% inside the screen;
        # a HUD that is display:none by design is skipped). A page without #field or #hud (hand-written or older ads) passes these gates: there is nothing to measure.
        res.update(play_area_gates(page))

        box = page.evaluate("""() => { const e=document.getElementById('cta'); if(!e) return null;
            const r=e.getBoundingClientRect(), s=getComputedStyle(e);
            return {x:r.x,y:r.y,w:r.width,h:r.height,color:s.color,bg:s.backgroundColor,
                    vis:s.visibility!=='hidden'&&s.display!=='none'&&parseFloat(s.opacity)>0}; }""")
        if not box:
            for k in ("G5_cta_cerceve_icinde", "G6_kontrast", "G7_boyut", "G8_ortulu_degil", "G10_ilk_dokunus", "G3d_cta_open", "Gp_oynanabilir"):
                res[k] = (False, "#cta yok")
            return res
        x, y, w, h = box["x"], box["y"], box["w"], box["h"]
        inside = box["vis"] and x >= -0.5 and y >= -0.5 and x + w <= vw + 0.5 and y + h <= vh + 0.5 and w > 0 and h > 0
        res["G5_cta_cerceve_icinde"] = (bool(inside), f"x={x:.0f} y={y:.0f} w={w:.0f} h={h:.0f}")
        res["G7_boyut"] = (w / vw >= 0.25 and h / vh >= 0.05, f"{w / vw:.2f}x{h / vh:.2f}")

        pts = [(x + w / 2, y + h / 2), (x + w * 0.15, y + h * 0.5), (x + w * 0.85, y + h * 0.5), (x + w / 2, y + h * 0.2), (x + w / 2, y + h * 0.8)]
        ok_pts = [page.evaluate("([px,py]) => { const t=document.elementFromPoint(px,py); const c=document.getElementById('cta'); return !!(t && c && (t===c||c.contains(t))); }", [min(max(px, 0), vw - 1), min(max(py, 0), vh - 1)]) for px, py in pts]
        res["G8_ortulu_degil"] = (all(ok_pts), f"{sum(ok_pts)}/5 nokta")

        shot_a = Image.open(io.BytesIO(page.screenshot()))
        xi, yi, wi, hi = int(x), int(y), int(w), int(h)
        ring_in = [(xi + 3, yi + 3, xi + wi - 3, yi + 6), (xi + 3, yi + hi - 6, xi + wi - 3, yi + hi - 3)]
        ring_out = [(xi, yi - 10, xi + wi, yi - 4), (xi, yi + hi + 4, xi + wi, yi + hi + 10), (xi - 10, yi, xi - 4, yi + hi), (xi + wi + 4, yi, xi + wi + 10, yi + hi)]
        fill, surround = median_color(shot_a, ring_in), median_color(shot_a, ring_out)
        tcol, ta = parse_rgb(box["color"])
        bgcol, bga = parse_rgb(box["bg"])
        fill_for_text = bgcol if (bgcol and bga > 0.9) else fill
        c1 = contrast(fill, surround) if fill and surround else 0
        c2 = contrast(tcol, fill_for_text) if tcol and fill_for_text else 0
        # threshold: 3:1 for WCAG large text and UI components (CTA text is large/bold). I initially used 4.5 for text;
        # reduced to 3.0 after seeing pilot results (note: threshold set based on pilot data, will be specified in README)
        # G6 (net defect): upper limit of "low contrast" class in spike 002 (button/surroundings <= 1.6) and text/button < 2.0.
        # info_G6_siki: strict 3:1 (button/border and text/button). Split into two after pilot run: 1.6-3.0 is uncertain
        # region (was also excluded in spike 002); both views are reported, decision is not made by looking at threshold results.
        res["G6_kontrast"] = (c1 >= 1.6 and c2 >= 2.0, f"buton/çevre {c1:.1f}, yazı/buton {c2:.1f}")
        res["info_G6_siki_3to1"] = (c1 >= 3.0 and c2 >= 3.0, "")
        # G20 (info): can the CTA background be distinguished from its surroundings and the CTA text from its background in all three types of color blindness (with G6 net-defect thresholds: 1.6 / 2.0)
        if fill and surround and tcol and fill_for_text:
            cv = cvd_contrasts(fill, surround, tcol) if fill_for_text == fill else {k: (a, contrast(simulate_cvd(tcol, k), simulate_cvd(fill_for_text, k))) for k, (a, _) in cvd_contrasts(fill, surround, tcol).items()}
            worst = min(cv.items(), key=lambda kv: min(kv[1][0] / 1.6, kv[1][1] / 2.0))
            res["info_G20_renk_koru"] = (all(a >= 1.6 and b >= 2.0 for a, b in cv.values()), f"en zayıf {worst[0]}: buton/çevre {worst[1][0]:.1f}, yazı/buton {worst[1][1]:.1f}")
        else:
            res["info_G20_renk_koru"] = (False, "renk ölçülemedi")
        # G18 (info): does title/hook/CTA/score text fit in the box and not overflow the screen (for long translations)
        over = page.evaluate("""() => { const bad=[]; for (const id of ['title','hook','cta','score']) { const e=document.getElementById(id); if(!e) continue;
            const r=e.getBoundingClientRect(); if (r.width<1) continue; if (e.scrollWidth > e.clientWidth+2 || e.scrollHeight > e.clientHeight+2 || r.left < -1 || r.right > innerWidth+1) bad.push(id); } return bad; }""")
        res["info_G18_metin_tasmiyor"] = (not over, ",".join(over))

        # G12 (audio): no Web Audio source should start and no audio/video element should be playing BEFORE the first touch (previously only media elements were checked; games use Web Audio)
        aud0 = page.evaluate("window.__audioStarts||0")
        media0 = page.evaluate("Array.from(document.querySelectorAll('audio,video')).some(m=>!m.paused)")
        res["G12_ses_ilk_etkilesimde_sessiz"] = (aud0 == 0 and not media0, f"dokunuştan önce başlayan ses kaynağı={aud0}, oynayan medya öğesi={media0}")
        # G10: first touch is somewhere other than CTA; store should not open
        tx, ty = vw * 0.5, min(vh * 0.3, y - 10) if y > 30 else vh * 0.3
        page.evaluate("window.__mraid.calls.length=0")
        url0 = page.url
        page.touchscreen.tap(tx, max(ty, 5))
        page.wait_for_timeout(350)
        n_open = page.evaluate("window.__mraid.calls.length")
        res["G10_ilk_dokunus"] = (n_open == 0 and page.url == url0, f"open={n_open}")
        # playability (Gp, v2): measure the change baseline when idle (without touching), then clickable elements in DOM and
        # touch grid points (two turns, for sequential games). Input response: DOM mutation or pixel change
        # must explicitly exceed the idle baseline. Since auto-animated games (runner) change when idle, they are compared with the baseline.
        for _ in range(8):                                   # the ad's own opening move (about 0.7-1.5 s) is not 'idle': let the DOM settle (300 ms quiet, until 1.5 s at most) before measuring the baseline
            q0 = page.evaluate("window.__mut||0"); page.wait_for_timeout(300)
            if page.evaluate("window.__mut||0") == q0 or page.evaluate("performance.now()") > 1500:
                break
        small = lambda im: im.resize((max(vw // 2, 1), max(vh // 2, 1)))
        m0 = page.evaluate("window.__mut||0")
        i0 = small(Image.open(io.BytesIO(page.screenshot())))
        page.wait_for_timeout(800)
        i1 = small(Image.open(io.BytesIO(page.screenshot())))
        idle_mut = (page.evaluate("window.__mut||0") - m0)
        idle_diff = diff_ratio(i0, i1)
        cands = page.evaluate("""() => { const out=[], seen=new Set(), cta=document.getElementById('cta');
            for (const e of document.querySelectorAll('body *')) {
              if (e.id==='mute' || (cta && (e===cta || cta.contains(e)))) continue;
              const r=e.getBoundingClientRect(); if (r.width<8||r.height<8) continue;
              const cx=r.x+r.width/2, cy=r.y+r.height/2; if (cx<0||cy<0||cx>=innerWidth||cy>=innerHeight) continue;
              const s=getComputedStyle(e); if (s.pointerEvents==='none' || (e.closest && e.closest('#mute'))) continue; if (s.visibility==='hidden'||s.display==='none') continue;
              const tag=e.tagName.toLowerCase();
              const clickable = ['button','a','input','select','summary','canvas'].includes(tag) || e.getAttribute('role')==='button'
                                || e.hasAttribute('onclick') || typeof e.onclick==='function' || s.cursor==='pointer' || s.cursor==='grab';  // grab: draggable elements (2026-11-04)
              if (!clickable) continue;
              const key=Math.round(cx/8)+','+Math.round(cy/8); if (seen.has(key)) continue; seen.add(key);
              out.push([cx,cy]); if (out.length>=30) break; }
            return out; }""")
        grid = [(vw * gx, max(min(vh * gy, y - 8) if y > 20 else vh * gy, 5)) for gx in (0.2, 0.5, 0.8) for gy in (0.25, 0.4, 0.55)]
        pts = [tuple(c) for c in cands] + grid
        p_idle = page.evaluate(PTOP_JS)
        ptop = [] if p_idle is not None else None            # auto-animated game (runner): is the player moving vertically? (stationary on ground when idle)
        m1 = page.evaluate("window.__mut||0")
        score0 = page.evaluate("(document.getElementById('score')||{}).textContent")
        t0 = time.time()
        a0 = small(Image.open(io.BytesIO(page.screenshot())))
        for _ in range(2):
            for px, py in pts:
                page.touchscreen.tap(min(max(px, 1), vw - 1), min(max(py, 1), vh - 1))
                page.wait_for_timeout(110)
                if ptop is not None:
                    ptop.append(page.evaluate(PTOP_JS))
        page.wait_for_timeout(300)
        dur = time.time() - t0
        a1 = small(Image.open(io.BytesIO(page.screenshot())))
        tap_mut = page.evaluate("window.__mut||0") - m1
        tap_diff = diff_ratio(a0, a1)
        expected_mut = idle_mut / 0.8 * dur
        reacts = (tap_mut > 1.5 * expected_mut + 3) or (tap_diff > 0.005 and tap_diff > 1.5 * idle_diff)
        if not reacts and page.evaluate("(document.getElementById('score')||{}).textContent") != score0:
            reacts = True                                    # continuous moving games (targets drift): touch changed score = clear response
        if not reacts and ptop:
            reacts = (max(ptop + [p_idle]) - min(ptop + [p_idle])) > 6   # physical response: player jumped with touch
        res["Gp_oynanabilir"] = (reacts, f"{len(cands)} öğe+9 ızgara; boşta mut={idle_mut} piksel=%{idle_diff * 100:.2f}; "
                                          f"dokunuşla mut={tap_mut} (beklenen {expected_mut:.0f}) piksel=%{tap_diff * 100:.2f}")
        # G3 dynamic: mraid.open should be called when CTA is touched
        page.evaluate("window.__mraid.calls.length=0")
        # CTA may move when the game ends (moved to center): re-measure just before touch (2026-11-04)
        page.wait_for_timeout(1200)
        cb = page.evaluate("() => { const r=document.getElementById('cta').getBoundingClientRect(); return [r.x+r.width/2, r.y+r.height/2]; }")
        page.touchscreen.tap(min(max(cb[0], 1), vw - 1), min(max(cb[1], 1), vh - 1))
        page.wait_for_timeout(350)
        calls = page.evaluate("window.__mraid.calls")
        n_open_cta = sum(1 for c in calls if c["fn"] == "open")
        res["G3d_cta_open"] = (n_open_cta >= 1, f"{len(calls)} çağrı")
        res["info_G3d_tek_cagri"] = (n_open_cta == 1, f"{n_open_cta} mraid.open çağrısı")
    finally:
        closer()
    return res


EXTRA_VIEWPORTS = [(320, 568), (768, 1024), (667, 375)]   # smallest/oldest phone, tablet vertical, small horizontal (cost: each size is a page load; the suite got 2x slower in 6 sizes)


def viewport_gate(page_factory, html_path):
    """G19 (info): in screen sizes other than the two main orientations, is the CTA in frame, not obscured and large enough; does the title/hook/CTA text not overflow and is the page not horizontally scrollable.
    (ok, detail): detail states failed sizes and reasons. SINGLE page is reused (size changes, reloads): no context opening cost.
    Notch/safe area is NOT TESTED: the page does not use `viewport-fit=cover`, in which case the browser/WebView places content inside the safe area (no overflow). If the Ad SDK
    forces the page with `cover`, this rule changes; in that case, `env(safe-area-inset-*)` paddings should be added (known limit, not verified on real device)."""
    bad = []
    page, errors, blocked, closer = page_factory(*EXTRA_VIEWPORTS[0])
    try:
        for vw, vh in EXTRA_VIEWPORTS:
            try:
                page.set_viewport_size({"width": vw, "height": vh})
                page.goto(Path(html_path).resolve().as_uri(), wait_until="load", timeout=15000)
                page.wait_for_timeout(300)
                r = page.evaluate("""() => { const c=document.getElementById('cta'); if(!c) return {why:['no #cta']}; const b=c.getBoundingClientRect();
                    const why=[]; if (b.left < -0.5 || b.top < -0.5 || b.right > innerWidth+0.5 || b.bottom > innerHeight+0.5) why.push('CTA outside the frame');
                    const cx=b.left+b.width/2, cy=b.top+b.height/2, t=document.elementFromPoint(cx, cy); if(!(t && (t===c || c.contains(t)))) why.push('CTA covered');
                    if (b.width/innerWidth < 0.2 || b.height/innerHeight < 0.04) why.push('CTA too small');
                    for (const id of ['title','hook','cta','score']) { const e=document.getElementById(id); if(!e) continue; const q=e.getBoundingClientRect(); if(q.width<1) continue;
                      if (e.scrollWidth > e.clientWidth+2 || e.scrollHeight > e.clientHeight+2 || q.left < -1 || q.right > innerWidth+1) why.push(id+' overflows'); }
                    if (document.scrollingElement.scrollWidth > innerWidth+1) why.push('horizontal scroll'); return {why}; }""")
                if r["why"]:
                    bad.append(f"{vw}x{vh}: " + ", ".join(r["why"]))
            except Exception as e:  # noqa: BLE001
                bad.append(f"{vw}x{vh}: crash {repr(e)[:60]}")
    finally:
        closer()
    return (not bad, "; ".join(bad))


def make_page_factory(browser):
    def factory(vw, vh):
        ctx = browser.new_context(viewport={"width": vw, "height": vh}, is_mobile=True, has_touch=True, device_scale_factor=1)
        ctx.add_init_script(MRAID_STUB)
        errors, blocked = [], []

        def route(r):
            u = r.request.url
            if u.startswith(("file:", "data:", "about:", "blob:")):
                r.continue_()
            else:
                blocked.append(u[:80])
                r.abort()
        ctx.route("**/*", route)
        page = ctx.new_page()
        page.on("pageerror", lambda e: errors.append(f"pageerror: {str(e)[:100]}"))
        page.on("console", lambda m: errors.append(f"console: {m.text[:100]}") if m.type == "error" else None)
        return page, errors, blocked, ctx.close
    return factory


def check_file(browser, html_path):
    html = Path(html_path).read_text(errors="replace")
    out = {"static": static_gates(html), "portrait": {}, "landscape": {}}
    factory = make_page_factory(browser)
    for orient in ("portrait", "landscape"):
        try:
            out[orient] = dynamic_gates(factory, html_path, orient)
        except Exception as e:  # noqa: BLE001
            out[orient] = {"G4_yukleniyor_hatasiz": (False, f"çökme: {repr(e)[:120]}")}
    flat = dict(out["static"])
    for orient in ("portrait", "landscape"):
        for k, v in out[orient].items():
            key = f"{k}[{orient[0]}]"
            flat[key] = v
    try:
        flat["info_G19_viewports"] = viewport_gate(factory, html_path)
    except Exception as e:  # noqa: BLE001
        flat["info_G19_viewports"] = (False, f"çökme: {repr(e)[:100]}")
    out["flat"] = {k: bool(v[0]) for k, v in flat.items()}
    out["details"] = {k: v[1] for k, v in flat.items()}
    out["all_pass"] = all(v for k, v in out["flat"].items() if not k.startswith("info_"))
    out["all_pass_strict"] = all(out["flat"].values())  # including info_G6_siki_3to1
    return out

"""VLM Visual QA: the audit used by /api/tweak/vlm-qa, shared with experiment 012.

Two screenshots (9:16 and 16:9, no padding) are shown to a local vision model; its two JSON answers are
combined into a score, a PASS / WARN / FAIL verdict and four check rows. The model is advisory only.
"""
import base64
import io
import json
import tempfile
import urllib.request
from pathlib import Path
from .endpoints import OLLAMA_URL as _OLLAMA

PORTRAIT = (390, 806)
LANDSCAPE = (806, 390)
OLLAMA_CHAT = _OLLAMA + "/api/chat"


def pick_model(models):
    """Best installed local vision model, or None."""
    vlm = next((m for m in models if "gemma4" in m), None)
    if not vlm:
        vlm = next((m for m in models if "qwen3-vl" in m or "qwen2.5vl" in m or "vl" in m.lower() or "llava" in m or "vision" in m.lower()), None)
    return vlm


def capture(html):
    """Render the playable and return (portrait_b64, landscape_b64) PNGs, resized with zero padding."""
    from PIL import Image
    from playwright.sync_api import sync_playwright
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tf:
        tf.write(html)
        tmp_path = Path(tf.name)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chrome", headless=True)
            p1 = browser.new_page(viewport={"width": PORTRAIT[0], "height": PORTRAIT[1]})
            p1.goto(tmp_path.as_uri(), wait_until="load")
            p1.wait_for_timeout(550)
            im_p = Image.open(io.BytesIO(p1.screenshot(type="png"))).convert("RGB")
            p1.close()
            p2 = browser.new_page(viewport={"width": LANDSCAPE[0], "height": LANDSCAPE[1]})
            p2.goto(tmp_path.as_uri(), wait_until="load")
            p2.wait_for_timeout(550)
            im_l = Image.open(io.BytesIO(p2.screenshot(type="png"))).convert("RGB")
            p2.close()
            browser.close()
    finally:
        tmp_path.unlink(missing_ok=True)
    return png_b64(im_p, PORTRAIT), png_b64(im_l, LANDSCAPE)


def png_b64(im, size):
    """Resize cleanly with ZERO padding so the VLM never mistakes canvas margin for ad empty space."""
    im.thumbnail(size)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def prompt(orient, title, module, hook, cta):
    return (
        f"You are a Mobile Game UA Creative Director auditing ONE {orient} playable ad screenshot. "
        f"Game: {title} | Mechanic: {module} | Hook: {hook} | CTA: {cta}. "
        "Evaluate ONLY what is visible inside this screenshot: "
        "1) Is the CTA button visible, high-contrast, and not clipped or overlapping gameplay? "
        "2) Is the first-3-second goal clear? "
        "3) Does the layout fill the viewport cleanly without clipped elements or broken alignment? "
        "Be fair and accurate: if elements are cleanly arranged and playable, mark ok=true and score 82-96. "
        "Return STRICT JSON ONLY: "
        '{"score": 0-100, "ok": true|false, "cta_ok": true|false, "cta_detail": "short observation", '
        '"clarity_ok": true|false, "clarity_detail": "short observation", '
        '"layout_detail": "short factual layout observation", '
        '"suggestion": "1 concrete improvement or empty string if great"}'
    )


def prompt_strict(orient, title, module, hook, cta):
    """Condition B of experiment 012: no score prior, an explicit defect checklist, and a yes/no per defect so a missing answer cannot read as a pass.
    Not the production prompt until experiment 012 shows it is better (see experiments/012-vlm-qa-accuracy/README.md)."""
    return (
        f"You are a strict QA reviewer of ONE {orient} playable ad screenshot. Game: {title} | Mechanic: {module} | Hook: {hook} | CTA: {cta}. "
        "Look for these defects, one by one, and answer each with true or false: "
        "(a) clipped: any text, button or object is cut off by the screen edge or by another element; "
        "(b) missing: the CTA button, the hook text or the main play area is absent; "
        "(c) covered: one element sits on top of another and hides it; "
        "(d) tiny: text or a button is so small it would be hard to read or tap on a phone; "
        "(e) low_contrast: text or a button is hard to read against its background. "
        "Do not assume the ad is fine. Report a defect whenever you can point at it. "
        "Return STRICT JSON ONLY: "
        '{"clipped": true|false, "missing": true|false, "covered": true|false, "tiny": true|false, "low_contrast": true|false, '
        '"score": 0-100, "ok": true|false, "cta_ok": true|false, "cta_detail": "short", "clarity_ok": true|false, "clarity_detail": "short", '
        '"layout_detail": "short factual observation", "suggestion": "1 concrete fix or empty string"}'
    )


def prompt_regions(orient, title, module, hook, cta):
    """Condition V2 of experiment 014: narrow yes/no questions about regions of the screen (true = a problem), no score prior.
    Not the production prompt unless experiment 014 shows it is better (see experiments/014-vlm-qa-heldout/README.md)."""
    return (
        f"You are a strict QA reviewer of ONE {orient} playable ad screenshot. Game: {title} | Mechanic: {module} | Hook: {hook} | CTA: {cta}. "
        "Answer each question with true (a problem) or false (fine), looking only at what is visible: "
        "board_not_whole: the main play area (the board or field of the game) is hidden, cut off by the screen edge, or much smaller than the screen allows; "
        "hud_not_whole: the title / score bar at the top is cut off by the screen edge or missing; "
        "board_covered: something sits on top of the play area and hides part of it; "
        "error_text: there is text that looks like a code error (for example undefined, NaN, null, [object Object]); "
        "other_problem: anything else that looks broken. "
        "Do not assume the ad is fine. Return STRICT JSON ONLY: "
        '{"board_not_whole": true|false, "hud_not_whole": true|false, "board_covered": true|false, "error_text": true|false, "other_problem": true|false, '
        '"score": 0-100, "ok": true|false, "cta_ok": true|false, "cta_detail": "short", "clarity_ok": true|false, "clarity_detail": "short", '
        '"layout_detail": "short factual observation", "suggestion": "1 concrete fix or empty string"}'
    )


DEFECT_KEYS = ("clipped", "missing", "covered", "tiny", "low_contrast")
REGION_KEYS = ("board_not_whole", "hud_not_whole", "board_covered", "error_text", "other_problem")


def audit_one(model, img_b64, orient, title, module, hook, cta, prompt_fn=prompt):
    """Ask the model about one screenshot; returns its raw JSON answer (a dict)."""
    rq = urllib.request.Request(
        OLLAMA_CHAT,
        data=json.dumps({
            "model": model,
            "messages": [{"role": "user", "content": prompt_fn(orient, title, module, hook, cta), "images": [img_b64]}],
            "stream": False,
            "think": False,
            "format": "json",
            "options": {"temperature": 0.2, "num_predict": 240},
        }).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(rq, timeout=75) as rsp:
        ro = json.loads(rsp.read().decode("utf-8"))
    return json.loads(((ro.get("message") or {}).get("content") or "{}").strip())


PASS_SCORE_DEFAULT = 78
PASS_SCORE = {"gemma4": 93}    # lowest mean score a PASS needs, per model family; calibrated on experiments 013/014 (clean ads score 93-95 with gemma4 and this prompt, faulty ones usually lower)


def pass_score_for(model):
    """The PASS threshold for a model: the calibrated one for a family that was measured, otherwise the old 78 (an unmeasured model is not held to another model's scale)."""
    return next((v for k, v in PASS_SCORE.items() if k in (model or "")), PASS_SCORE_DEFAULT)


def combine(ap, al, pass_score=PASS_SCORE_DEFAULT):
    """Turn the two raw answers (portrait, landscape) into the endpoint's result fields. Answers from `prompt_strict` carry one boolean per defect: any `true`
    makes that orientation not ok (the production prompt has no such keys, so its behaviour is unchanged)."""
    for a in (ap, al):
        if any(a.get(k) is True for k in DEFECT_KEYS + REGION_KEYS):
            a["ok"] = False
            a["score"] = min(int(a.get("score", 85)), 70)
    sp = max(0, min(100, int(ap.get("score", 85))))
    sl = max(0, min(100, int(al.get("score", 85))))
    score = round((sp + sl) / 2)
    p_ok = bool(ap.get("ok", sp >= 75))
    l_ok = bool(al.get("ok", sl >= 75))
    cta_ok = bool(ap.get("cta_ok", True)) and bool(al.get("cta_ok", True))
    clr_ok = bool(ap.get("clarity_ok", True)) and bool(al.get("clarity_ok", True))
    verdict = "PASS" if (p_ok and l_ok and score >= pass_score) else ("WARN" if score >= 58 else "FAIL")
    checks = [
        {"name": "CTA Visibility", "status": "pass" if cta_ok else "warn", "detail": str(ap.get("cta_detail") or al.get("cta_detail") or "CTA visible")},
        {"name": "First-3s Clarity", "status": "pass" if clr_ok else "warn", "detail": str(ap.get("clarity_detail") or al.get("clarity_detail") or "Clear gameplay goal")},
        {"name": "Portrait 9:16", "status": "pass" if p_ok else "fail", "detail": str(ap.get("layout_detail") or f"Score {sp}/100")},
        {"name": "Landscape 16:9", "status": "pass" if l_ok else "fail", "detail": str(al.get("layout_detail") or f"Score {sl}/100")},
    ]
    suggestions = [s for s in (str(ap.get("suggestion") or "").strip(), str(al.get("suggestion") or "").strip()) if s]
    summary = (
        f"Portrait 9:16 ({sp}/100) and Landscape 16:9 ({sl}/100) audited independently."
        if (p_ok and l_ok) else
        f"Portrait 9:16 ({sp}/100) · Landscape 16:9 ({sl}/100) — check flagged orientation."
    )
    return {
        "score": score,
        "verdict": verdict,
        "portrait_ok": p_ok,
        "landscape_ok": l_ok,
        "summary": summary,
        "checks": checks,
        "suggestions": suggestions[:3],
    }


def audit_config(cfg, model):
    """Full audit of a validated AdConfig: render, capture both orientations, ask the model twice, combine."""
    from studio import render as R
    b64_p, b64_l = capture(R.render_html(cfg))
    args = (cfg.texts.title, cfg.module, cfg.texts.hook, cfg.texts.cta)
    ap = audit_one(model, b64_p, "Phone Portrait (9:16)", *args)
    al = audit_one(model, b64_l, "Phone Landscape (16:9)", *args)
    return combine(ap, al, pass_score_for(model))


def describe_sprite(model, png_bytes: bytes) -> str:
    """One short noun phrase for a sprite ('a red apple with a green leaf'), used as the FLUX prompt when a pack label is missing or only names a defect."""
    img = base64.b64encode(png_bytes).decode("ascii")
    rq = urllib.request.Request(
        OLLAMA_CHAT,
        data=json.dumps({
            "model": model,
            "messages": [{"role": "user", "images": [img], "content":
                          "Name the single object in this game sprite as a short noun phrase of at most 8 words (e.g. 'a red apple with a green leaf'). "
                          "Do not mention shadows, backgrounds, cropping or image quality. Return STRICT JSON: {\"subject\": \"...\"}"}],
            "stream": False, "think": False, "format": "json", "options": {"temperature": 0.1, "num_predict": 60},
        }).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(rq, timeout=60) as rsp:
        ro = json.loads(rsp.read().decode("utf-8"))
    return " ".join(str(json.loads(((ro.get("message") or {}).get("content") or "{}").strip()).get("subject") or "").split())[:80]

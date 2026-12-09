"""The Tweaker's text helpers on a local LLM (Ollama): repair an ad after visual QA, write A/B hook variants, expand an image prompt."""
from __future__ import annotations

import json
import urllib.request
from .endpoints import OLLAMA_URL as _OLLAMA

GENERATE_URL = _OLLAMA + "/api/generate"
PROMPT_MODEL = "gemma4:26b"
LANGUAGES = {"en": "English", "tr": "Turkish", "es": "Spanish", "de": "German"}
STYLES = ("polished", "jelly", "chunky")
FLOOR_WORDS = ("floor", "tile", "brick", "marble", "wood", "zemin", "fayans", "parke", "tuğla", "tugla", "mermer", "grass", "çim", "ground", "stone", "taş")


def pick_chat_model(models: list[str]) -> str | None:
    """gemma4 first, then any qwen that is not an embedding model, then whatever is installed."""
    return (next((m for m in models if "gemma4" in m), None)
            or next((m for m in models if "qwen" in m and "embed" not in m), None)
            or (models[0] if models else None))


def _generate(model: str, prompt: str, *, temperature: float, max_tokens: int, timeout: int, as_json: bool) -> str:
    body = {"model": model, "prompt": prompt, "stream": False, "think": False,
            **({"format": "json"} if as_json else {}),
            "options": {"temperature": temperature, "num_predict": max_tokens}}
    request = urllib.request.Request(GENERATE_URL, data=json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return str(json.loads(response.read().decode("utf-8")).get("response") or "")


def _generate_json(model: str, prompt: str, *, temperature: float, max_tokens: int) -> dict:
    raw = _generate(model, prompt, temperature=temperature, max_tokens=max_tokens, timeout=45, as_json=True)
    return json.loads((raw or "{}").strip())


# --- repair after visual QA -------------------------------------------------

def _fix_prompt(config: dict, audit: dict, texts: dict, params: dict) -> str:
    language = LANGUAGES.get(str(config.get("language") or "en").lower(), "English")
    return (
        "You are a senior Mobile Game UA & Playable Ad Optimizer. "
        "A Visual QA audit found issues with this playable ad. Propose concrete, safe AdConfig fixes that immediately improve first-3-second clarity, "
        "CTA impact, visual contrast, and onboarding simplicity.\n"
        f"Language: {language}\n"
        f"Current texts: {json.dumps(texts, ensure_ascii=False)}\n"
        f"Current style: {config.get('style', 'polished')}\n"
        f"Current params: {json.dumps(params)}\n"
        f"Visual QA summary: {audit.get('summary', '')}\n"
        f"Visual QA checks: {json.dumps(audit.get('checks', []), ensure_ascii=False)}\n"
        f"Visual QA suggestions: {json.dumps(audit.get('suggestions', []), ensure_ascii=False)}\n\n"
        "Return STRICT JSON ONLY with this exact schema:\n"
        '{"hook": "clear action-oriented hook <=36 chars in target language", '
        '"cta": "punchy high-converting CTA <=18 chars in target language", '
        '"win": "short win text <=24 chars in target language", '
        '"style": "polished"|"jelly"|"chunky", '
        '"params": {optional small numeric tweaks ONLY for keys already in Current params, e.g. lower mystery or clearer count}, '
        '"changes": ["short bullet 1 describing what was improved", "short bullet 2", "short bullet 3"]}'
    )


def _patched_texts(texts: dict, answer: dict) -> dict:
    patched = dict(texts)
    for key, limit in (("hook", 40), ("cta", 20), ("win", 28)):
        if answer.get(key):
            patched[key] = str(answer[key]).strip()[:limit]
    return patched


def _patched_params(params: dict, answer: dict) -> dict:
    """Only numeric changes to parameters the config already has, keeping each one's integer or decimal type."""
    patched = dict(params)
    if isinstance(answer.get("params"), dict):
        for key, value in answer["params"].items():
            if key in params and isinstance(value, (int, float)):
                patched[key] = int(round(value)) if isinstance(params[key], int) else round(float(value), 2)
    return patched


def fix_config(model: str, config: dict, audit: dict) -> dict:
    """{"patch": ..., "changes": [...]} that always still validates as an AdConfig."""
    from .config import AdConfig
    from .tweaker import normalise_config

    texts = dict(config.get("texts") or {})
    params = dict(config.get("params") or {})
    theme = dict(config.get("theme") or {})
    answer = _generate_json(model, _fix_prompt(config, audit, texts, params), temperature=0.45, max_tokens=420)

    style = str(answer.get("style") or config.get("style") or "polished")
    if style not in STYLES:
        style = config.get("style") or "polished"
    patch = {"texts": _patched_texts(texts, answer), "style": style, "params": _patched_params(params, answer), "theme": theme}

    candidate = {**normalise_config(config), "texts": patch["texts"], "style": style, "params": patch["params"]}
    try:
        AdConfig.model_validate(candidate)
    except Exception:  # noqa: BLE001  -- a parameter went out of bounds: keep the old parameters, keep the text fixes
        patch["params"] = dict(params)
        AdConfig.model_validate({**candidate, "params": patch["params"]})

    changes = [str(c).strip() for c in (answer.get("changes") or []) if str(c).strip()][:4]
    return {"patch": patch, "changes": changes or ["Updated hook & CTA for clearer first-3-second onboarding"]}


# --- A/B hook variants ------------------------------------------------------

def ad_hooks(model: str, config: dict, language: str) -> list[dict]:
    """Up to four copy variants, each field cut to what fits on screen."""
    label = LANGUAGES.get(language, "English")
    texts = config.get("texts") or {}
    prompt = (
        "You are a top-performing Mobile Game User Acquisition (UA) Copywriter. "
        f"Generate 4 high-converting playable ad A/B copy variants in {label} for this game:\n"
        f"- Game Title: {texts.get('title', 'Puzzle Game')}\n"
        f"- Mechanic: {config.get('module', 'puzzle')}\n"
        f"- Current Hook: {texts.get('hook', '')}\n"
        f"- Current CTA: {texts.get('cta', 'PLAY NOW')}\n"
        "Create 4 distinct psychological UA angles: Curiosity, Challenge, Urgency, Satisfaction.\n"
        "STRICT RULES:\n"
        f"- Write hook, cta, and win_text natively and idiomatically in {label} (no literal awkward translations).\n"
        "- Keep hook <= 36 characters (short, punchy, fits 1 line on mobile).\n"
        "- Keep cta <= 18 characters (uppercase or punchy action, fits button without wrapping).\n"
        "- Keep win_text <= 24 characters.\n"
        "- Return STRICT JSON ONLY:\n"
        '{"variants": [{"angle": "Curiosity"|"Challenge"|"Urgency"|"Satisfaction", "hook": "...", "cta": "...", "win_text": "...", "rationale": "6-10 word UA reason"}]}'
    )
    answer = _generate_json(model, prompt, temperature=0.72, max_tokens=520)
    return [{
        "angle": str(item.get("angle") or "UA Angle")[:20],
        "hook": str(item.get("hook") or "")[:40].strip(),
        "cta": str(item.get("cta") or "PLAY NOW")[:20].strip(),
        "win_text": str(item.get("win_text") or "YOU WIN!")[:28].strip(),
        "rationale": str(item.get("rationale") or "")[:90].strip(),
    } for item in (answer.get("variants") or [])[:4] if isinstance(item, dict)]


# --- image prompt -----------------------------------------------------------

def _art_brief(idea: str, role: str) -> tuple[str, str]:
    """(rules for the model, prompt to use when no model answers) for one picture role."""
    if role == "background" and any(word in idea.lower() for word in FLOOR_WORDS):
        return (
            "This is a 3D top-down repeating floor texture for a casual mobile game. "
            "You MUST enforce: strictly flat top-down 90 degree overhead view, seamless tileable texture, "
            "even flat studio lighting, stylized casual mobile game material, no perspective, no objects, no furniture, no shadows, no text.",
            f"strictly flat top-down 90 degree overhead seamless tileable floor texture, {idea}, stylized casual mobile game floor material, "
            "even flat lighting, no perspective, no objects, no shadows, no text")
    if role == "background":
        return ("This is a full-screen 2D mobile game background scene with a clean open center for gameplay, vibrant hand-painted casual game art, "
                "soft depth, no UI, no text.",
                f"hand-painted casual mobile game background scene, {idea}, clean open center for gameplay, vibrant warm lighting, no UI, no text")
    if role == "character":
        return ("This is a friendly stylized casual mobile game mascot portrait bust, expressive face, vibrant highlights, crisp silhouette, "
                "clean background, no text.",
                f"friendly stylized casual mobile game mascot portrait bust, {idea}, expressive face, vibrant studio highlights, crisp silhouette, no text")
    return ("This is a single centered isolated mobile game icon/prop, glossy stylized casual game art, crisp silhouette, vibrant colors, "
            "clean solid background, no text.",
            f"isolated centered single stylized casual mobile game {role} icon, {idea}, glossy highlights, crisp silhouette, clean background, no text")


def enhance_prompt(idea: str, role: str, style: str) -> tuple[str, str]:
    """(English image prompt, which engine wrote it). Falls back to a template when Ollama is not available."""
    rules, fallback = _art_brief(idea, role)
    instructions = (
        "You are a senior mobile game art director writing prompts for FLUX.2 image generation. "
        "Convert the user's short idea (which may be in Turkish or English) into ONE concise, vivid, production-ready English image prompt (25-45 words). "
        f"Target style: {style}. Role rules: {rules} "
        "Output ONLY the final English prompt text — no quotes, no explanation, no markdown."
    )
    try:
        raw = _generate(PROMPT_MODEL, f"{instructions}\n\nUser idea: {idea}\nFinal FLUX.2 prompt:", temperature=0.4, max_tokens=110, timeout=25, as_json=False)
    except Exception:  # noqa: BLE001
        return fallback, "Template Enhancer"
    text = raw.strip().strip('"').strip("'").replace("\n", " ")
    return (text, f"Ollama ({PROMPT_MODEL})") if len(text) > 15 else (fallback, "Template Enhancer")

"""Brief -> single file HTML playable (Ollama). Contract: CTA id="cta", MRAID 2.0, embedded resources, no external network."""
import json
import re
import time
import urllib.request

from sdk import inject

URL = "http://localhost:11434"

SYSTEM = """You are an expert HTML5 playable-ad developer for mobile games.
Output EXACTLY ONE complete HTML file inside a single ```html code block and nothing else (no explanations).

HARD REQUIREMENTS
1. Single self-contained file. All CSS and JS inline. NO external URLs of any kind (no CDN, fonts, images, scripts, audio). Draw graphics with CSS, canvas, inline SVG or emoji only.
2. Under 150 KB. Include <meta name="viewport" content="width=device-width, initial-scale=1, user-scalable=no">.
3. Must work in BOTH portrait (390x844) and landscape (844x390): use responsive layout, never let content overflow or get cut off by the screen edges.
4. The game must be genuinely interactive: the player must be able to play the short mechanic from the brief with taps/clicks. Show visible feedback (score, animation or state change) right after a tap.
5. A large call-to-action button with id="cta" must be ALWAYS visible at the bottom of the screen: at least 40% of the screen width and 8% of the screen height, high contrast text on a solid contrasting color, fully inside the viewport and never covered by any other element (keep the game area above it).
6. Store click: the CTA click handler must call mraid.open('https://example.com/store'). The MRAID API may not be ready at load: if (mraid.getState() === 'loading') wait for mraid.addEventListener('ready', init) and only then use MRAID; otherwise call init() immediately. If window.mraid is undefined, use a harmless fallback object.
7. The very first tap anywhere in the ad must NEVER open the store or navigate. Only the CTA button opens the store. No auto-redirect, no auto-click.
8. No sound before the first user interaction (prefer no audio at all). No network calls (fetch/XHR/WebSocket). No alert/confirm/prompt.
9. Avoid WebGL; use plain DOM or 2D canvas."""


SYSTEM_SDK = SYSTEM.replace(
    SYSTEM[SYSTEM.index("6. Store click"):SYSTEM.index("7. The very first tap")],
    "6. Store click: do NOT write any MRAID or store-opening code and do not call window.open. A fixed SDK block is added to your file "
    "automatically: it wires the element with id=\"cta\" to open the store. Do not attach click handlers to #cta that open anything. "
    "If you need to wait for the ad container, use AD.onReady(function(){...}).\n")


def user_prompt(b):
    return (f"Create a playable ad.\nGame name: {b['game']}\nCore mechanic: {b['mechanic']}\n"
            f"Tone: {b['tone']}\nCTA button text: {b['cta']}\n"
            "Follow every hard requirement. Return only the HTML code block.")


def extract_html(text):
    m = re.search(r"```(?:html)?\s*\n(.*?)```", text, re.S | re.I)
    if m:
        return m.group(1).strip()
    m = re.search(r"(<!DOCTYPE html.*?</html>)", text, re.S | re.I)
    return m.group(1).strip() if m else None


def post(path, body, timeout=1800):
    req = urllib.request.Request(URL + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=timeout))


def generate(model, brief, seed=1, temperature=0.4, num_predict=9000, sdk=False):
    body = {"model": model, "stream": False, "think": False, "keep_alive": "30m",
            "options": {"temperature": temperature, "seed": seed, "num_ctx": max(20000, num_predict + 4000), "num_predict": num_predict},
            "messages": [{"role": "system", "content": SYSTEM_SDK if sdk else SYSTEM}, {"role": "user", "content": user_prompt(brief)}]}
    t0 = time.time()
    try:
        r = post("/api/chat", body)
    except urllib.error.HTTPError as e:  # some models reject the 'think' parameter
        if e.code != 400:
            raise
        body.pop("think")
        r = post("/api/chat", body)
    dt = time.time() - t0
    text = r["message"]["content"]
    ev, evd = r.get("eval_count", 0), r.get("eval_duration", 0) or 1
    html = extract_html(text)
    if sdk and html:
        html = inject(html)
    return {"html": html, "raw_chars": len(text), "thinking_chars": len(r["message"].get("thinking") or ""),
            "sec": round(dt, 1), "tokens": ev, "tok_per_sec": round(ev / (evd / 1e9), 1),
            "truncated": r.get("done_reason") == "length"}

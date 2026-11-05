"""Spike 002: VLM yargıç karşılaştırması (Ollama).

Kullanım:
  python run_judge.py <veri_klasörü> <split: dev|test> <model> [tekrar=3] [prompt=v2]

Her koşu results/<model>__<split>__<prompt>.json dosyasına yazılır ve model kimliği
(özet/digest, boyut, değişiklik tarihi) kaydedilir.
"""
import base64
import json
import sys
import time
import urllib.request
from pathlib import Path

DATA, SPLIT, MODEL = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
REPEATS = int(sys.argv[4]) if len(sys.argv) > 4 else 3
VARIANT = sys.argv[5] if len(sys.argv) > 5 else "v2"
URL = "http://localhost:11434"

P1 = (
    "This is a frame from a mobile game advertisement. "
    "Is there a clearly visible, readable call-to-action button (for example 'Install', 'Play', 'Download') "
    "that a player could notice and tap? Answer strictly as JSON."
)
P2 = (
    "This is a frame from a mobile game advertisement. Inspect the call-to-action (CTA) button "
    "(for example 'Install', 'Play', 'Download') step by step and answer each check separately, as JSON:\n"
    "- cta_present: is there any CTA button in the frame?\n"
    "- fully_inside_frame: is the ENTIRE button, including all its edges, inside the image? "
    "False if any part is cut off by an image edge.\n"
    "- not_covered: is the button free from any overlay, popup or banner on top of it?\n"
    "- strong_contrast: does the button stand out strongly from the background, and does its text stand out "
    "strongly from the button color? False if the button looks faint, washed out or blends into the background.\n"
    "- large_enough: is the button at least about 25% of the image width and clearly big enough to tap with a thumb? "
    "False for small or tiny buttons.\n"
    "- text_readable: can you read the button text without effort?\n"
    "Be strict: answer false when in doubt."
)
P3 = (
    "This is a frame from a mobile game advertisement. Inspect the call-to-action (CTA) button "
    "(for example 'Install', 'Play', 'Download') and answer each check separately, as JSON:\n"
    "- cta_present: is there a CTA button visible in the frame? A popup, dialog or banner that hides the "
    "button does not count as a CTA.\n"
    "- fully_inside_frame: is the ENTIRE button inside the image? False if any part is cut off by an image edge.\n"
    "- not_covered: is the button free from any overlay, popup or banner on top of it?\n"
    "- strong_contrast: can the button be clearly told apart from the background, and its text from the button "
    "color? Moderate contrast counts as true. False only if the button looks faint, washed out or blends into the "
    "background.\n"
    "- large_enough: is the button roughly a quarter of the image width or wider? Moderately sized buttons count as "
    "true. False only if the button is clearly small or tiny.\n"
    "- text_readable: can you read the button text?\n"
    "Answer false only when the problem is clearly visible; otherwise answer true."
)
FIELDS = ["cta_present", "fully_inside_frame", "not_covered", "strong_contrast", "large_enough", "text_readable"]
SCHEMA1 = {"type": "object", "properties": {"cta_clear": {"type": "boolean"}, "reason": {"type": "string"}},
           "required": ["cta_clear", "reason"]}
SCHEMA2 = {"type": "object", "properties": {**{f: {"type": "boolean"} for f in FIELDS}, "reason": {"type": "string"}},
           "required": FIELDS + ["reason"]}
PROMPT, SCHEMA = {"v1": (P1, SCHEMA1), "v2": (P2, SCHEMA2), "v3": (P3, SCHEMA2)}[VARIANT]


def post(path, body, timeout=300):
    req = urllib.request.Request(URL + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=timeout))


def identity():
    tags = {m["name"]: m for m in json.load(urllib.request.urlopen(URL + "/api/tags"))["models"]}
    m = tags.get(MODEL) or tags.get(MODEL + ":latest") or {}
    info = post("/api/show", {"model": MODEL})
    return {"model": MODEL, "digest": m.get("digest"), "size": m.get("size"), "modified_at": m.get("modified_at"),
            "details": m.get("details"), "capabilities": info.get("capabilities")}


def ask(b64):
    body = {"model": MODEL, "stream": False, "think": False, "format": SCHEMA, "keep_alive": "30m",
            "options": {"temperature": 0.2, "num_ctx": 8192},
            "messages": [{"role": "user", "content": PROMPT, "images": [b64]}]}
    try:
        return post("/api/chat", body)
    except urllib.error.HTTPError as e:  # bazı modeller 'think' parametresini reddeder
        if e.code == 400:
            body.pop("think")
            return post("/api/chat", body)
        raise


truth = [r for r in json.loads((DATA / "truth.json").read_text()) if r["split"] == SPLIT]
ident = identity()
print("model kimliği:", json.dumps(ident, ensure_ascii=False), flush=True)
rows = []
t_start = time.time()
for i, case in enumerate(truth):
    b64 = base64.b64encode((DATA / "images" / case["file"]).read_bytes()).decode()
    for rep in range(REPEATS):
        t0 = time.time()
        try:
            out = json.loads(ask(b64)["message"]["content"])
            err = None
        except Exception as e:  # noqa: BLE001
            out, err = {}, repr(e)
        pred = None
        if out:
            pred = out.get("cta_clear") if VARIANT == "v1" else all(bool(out.get(f)) for f in FIELDS)
        rows.append({"file": case["file"], "class": case["class"], "truth": case["cta_clear"], "rep": rep,
                     "pred": pred, "checks": {f: out.get(f) for f in FIELDS} if VARIANT != "v1" else None,
                     "sec": round(time.time() - t0, 2), "err": err})
    if (i + 1) % 20 == 0:
        print(f"  {i + 1}/{len(truth)} görsel, {time.time() - t_start:.0f} sn", flush=True)

res = DATA / "results"
res.mkdir(exist_ok=True)
fn = res / f"{MODEL.replace(':', '_').replace('/', '_')}__{SPLIT}__{VARIANT}.json"
fn.write_text(json.dumps({"identity": ident, "prompt": VARIANT, "repeats": REPEATS, "split": SPLIT, "rows": rows},
                         indent=1, ensure_ascii=False))
print("yazıldı:", fn, f"({time.time() - t_start:.0f} sn)")

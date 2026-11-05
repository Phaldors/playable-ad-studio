"""Spike 006: yargıç (qwen3-vl:32b-instruct + prompt v2) gerçek üretilmiş playable karelerinde.
Prompt, şema ve çağrı biçimi spike 002 ile birebir aynıdır (experiments/002-vlm-judge/run_judge.py); karar için dondurulmuştur.
Kullanım: python run_judge.py [model=qwen3-vl:32b-instruct]   Çıktı: data/results__<model>.json (artımlı)"""
import base64
import json
import sys
import time
import urllib.request
from pathlib import Path

DATA = Path(__file__).parent / "data"
MODEL = sys.argv[1] if len(sys.argv) > 1 else "qwen3-vl:32b-instruct"
URL = "http://localhost:11434"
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
FIELDS = ["cta_present", "fully_inside_frame", "not_covered", "strong_contrast", "large_enough", "text_readable"]
SCHEMA = {"type": "object", "properties": {**{f: {"type": "boolean"} for f in FIELDS}, "reason": {"type": "string"}},
          "required": FIELDS + ["reason"]}


def post(path, body, timeout=300):
    req = urllib.request.Request(URL + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=timeout))


def ask(b64):
    body = {"model": MODEL, "stream": False, "think": False, "format": SCHEMA, "keep_alive": "30m",
            "options": {"temperature": 0.2, "num_ctx": 8192}, "messages": [{"role": "user", "content": P2, "images": [b64]}]}
    try:
        return post("/api/chat", body)
    except urllib.error.HTTPError as e:
        if e.code == 400:
            body.pop("think")
            return post("/api/chat", body)
        raise


tags = {m["name"]: m for m in json.load(urllib.request.urlopen(URL + "/api/tags"))["models"]}
ident = {"model": MODEL, "digest": (tags.get(MODEL) or {}).get("digest")}
print("model kimliği:", ident, flush=True)
truth = json.loads((DATA / "truth.json").read_text())
out = DATA / f"results__{MODEL.replace(':', '_').replace('/', '_')}.json"
rows, t0 = [], time.time()
for i, case in enumerate(truth):
    b64 = base64.b64encode((DATA / "images" / case["file"]).read_bytes()).decode()
    t = time.time()
    try:
        o, err = json.loads(ask(b64)["message"]["content"]), None
    except Exception as e:  # noqa: BLE001
        o, err = {}, repr(e)
    pred = all(bool(o.get(f)) for f in FIELDS) if o else None
    rows.append({**case, "pred": pred, "checks": {f: o.get(f) for f in FIELDS}, "reason": o.get("reason"), "sec": round(time.time() - t, 2), "err": err})
    if (i + 1) % 10 == 0 or i + 1 == len(truth):
        out.write_text(json.dumps({"identity": ident, "prompt": "v2", "rows": rows}, indent=1, ensure_ascii=False))
        print(f"  {i + 1}/{len(truth)} kare, {time.time() - t0:.0f} sn", flush=True)
print("bitti", out)

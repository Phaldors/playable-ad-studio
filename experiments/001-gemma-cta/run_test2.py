"""Gemma4 CTA test, with prompt variants. v1 = general question, v2 = concrete criteria."""
import base64
import json
import sys
import time
import urllib.request
from pathlib import Path

DIR, MODEL, VARIANT, REPEATS = Path(sys.argv[1]), sys.argv[2], sys.argv[3], int(sys.argv[4])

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
FIELDS = ["cta_present", "fully_inside_frame", "not_covered", "strong_contrast", "large_enough", "text_readable"]
SCHEMA1 = {"type": "object", "properties": {"cta_clear": {"type": "boolean"}, "reason": {"type": "string"}},
           "required": ["cta_clear", "reason"]}
SCHEMA2 = {"type": "object", "properties": {**{f: {"type": "boolean"} for f in FIELDS}, "reason": {"type": "string"}},
           "required": FIELDS + ["reason"]}
PROMPT, SCHEMA = (P1, SCHEMA1) if VARIANT == "v1" else (P2, SCHEMA2)

truth = json.loads((DIR / "truth.json").read_text())
rows = []
for case in truth:
    b64 = base64.b64encode((DIR / case["file"]).read_bytes()).decode()
    for _ in range(REPEATS):
        body = {"model": MODEL, "stream": False, "think": False, "format": SCHEMA, "options": {"temperature": 0.2},
                "messages": [{"role": "user", "content": PROMPT, "images": [b64]}]}
        req = urllib.request.Request("http://localhost:11434/api/chat", json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
        t0 = time.time()
        try:
            out = json.loads(json.load(urllib.request.urlopen(req, timeout=300))["message"]["content"])
            err = None
        except Exception as e:  # noqa: BLE001
            out, err = {}, repr(e)
        if VARIANT == "v1":
            pred = out.get("cta_clear")
        else:
            pred = all(out.get(f) for f in FIELDS) if out else None
        rows.append({"file": case["file"], "truth": case["cta_clear"], "pred": pred,
                     "checks": {f: out.get(f) for f in FIELDS} if VARIANT == "v2" else None,
                     "sec": round(time.time() - t0, 1), "err": err})

tag = f"{DIR.name}_{VARIANT}"
(DIR / f"results_{tag}.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False))
valid = [r for r in rows if r["pred"] is not None]
ok = [r for r in valid if r["pred"] == r["truth"]]
print(f"== {tag}: doğruluk {len(ok)}/{len(valid)} (hata {len(rows) - len(valid)}), ort {sum(r['sec'] for r in valid) / max(len(valid), 1):.1f} sn")
for label, val in (("net CTA", True), ("kusurlu CTA", False)):
    sub = [r for r in valid if r["truth"] is val]
    print(f"   {label}: {sum(r['pred'] == r['truth'] for r in sub)}/{len(sub)}")
# summary per file (via repetitions)
by = {}
for r in valid:
    by.setdefault(r["file"], []).append(r)
for f, rs in by.items():
    mark = "✓" if all(x["pred"] == x["truth"] for x in rs) else ("~" if any(x["pred"] == x["truth"] for x in rs) else "✗")
    fails = ""
    if VARIANT == "v2":
        fl = sorted({k for x in rs for k, v in x["checks"].items() if v is False})
        fails = " yanlışlar: " + ",".join(fl) if fl else ""
    print(f"   {mark} {f} (gerçek={'net' if rs[0]['truth'] else 'kusurlu'}){fails}")

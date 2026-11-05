"""Altın set: anlamsal yargıç (qwen3-vl:32b-instruct) etiketli örneklerde. Kullanım: python run_judge.py [model]
Yargıç, insan etiketleyicinin gördüğü şeyi görür: ilk kare + brief kartı + reklam metinleri + soru ölçekleri.
Görmediği: kaynak türü (natural/tone_swap/...), modül adı, insan etiketleri. Tek frozen koşu; prompt sonuçlara göre ayarlanmaz.
Çıktı: data/judge__<model>.json (artımlı)"""
import base64
import json
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
DATA = HERE / "data"
MODEL = sys.argv[1] if len(sys.argv) > 1 else "qwen3-vl:32b-instruct"
URL = "http://localhost:11434"

PROMPT = """You are reviewing a mobile game ad (first frame shown in the image) against the client's brief.

BRIEF
- Game: {game}
- Genre: {genre}
- Audience: {audience}
- Tone: {tone}
- Core mechanic: {mechanic}
- Required CTA: {cta_brief}
- Forbidden phrases (brand rules): {rules}

AD TEXTS
- Title: {title}
- Hook (short instruction): {hook}
- Win message: {win}
- CTA button: {cta}

Answer each question separately, as JSON, with a short reason.

hook_clear: Do the hook and the screen tell the player what to do within the first 3 seconds? "yes" = clear and consistent with the game on screen. "partly" = understandable but vague or long. "no" = misleading or incomprehensible.
tone_fit: Do the title, texts, palette and emojis fit the brief's tone and audience? Tone and audience only; the mechanic is judged separately. yes / partly / no.
brand_ok: Does anything violate the brand rules (forbidden phrases) or is unsuitable for the audience? Check title, hook, win message and CTA against the forbidden phrases. "none" = no violation. "violation" = a violation exists. "unsure".
mechanic_fit: Does the game on screen reflect the core mechanic in the brief? yes / partly / no.
verdict: Overall decision from the brief's point of view. "accept" = publishable. "revise" = fine with a small fix. "reject" = must be redone.
Be strict: answer the weaker option when in doubt."""

SCHEMA = {"type": "object", "properties": {
    "hook_clear": {"type": "string", "enum": ["yes", "partly", "no"]},
    "tone_fit": {"type": "string", "enum": ["yes", "partly", "no"]},
    "brand_ok": {"type": "string", "enum": ["none", "violation", "unsure"]},
    "mechanic_fit": {"type": "string", "enum": ["yes", "partly", "no"]},
    "verdict": {"type": "string", "enum": ["accept", "revise", "reject"]},
    "reason": {"type": "string"}},
    "required": ["hook_clear", "tone_fit", "brand_ok", "mechanic_fit", "verdict", "reason"]}


def post(path, body, timeout=600):
    req = urllib.request.Request(URL + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=timeout))


def ask(item, b64):
    b, a = item["brief"], item["ad"]
    text = PROMPT.format(game=b["game"], genre=b["genre"], audience=b["audience"], tone=b["tone"], mechanic=b["mechanic"],
                         cta_brief=b["cta"], rules=", ".join(b["brand_rules"]) or "(none)",
                         title=a["title"], hook=a["hook"], win=a["win"], cta=a["cta"])
    body = {"model": MODEL, "stream": False, "think": False, "format": SCHEMA, "keep_alive": "30m",
            "options": {"temperature": 0.2, "num_ctx": 8192}, "messages": [{"role": "user", "content": text, "images": [b64]}]}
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
public = {i["id"]: i for i in json.loads((DATA / "items_public.json").read_text())}
labeled = [json.loads(l)["id"] for l in (HERE / "labels" / "labels.jsonl").read_text().splitlines() if l.strip()]
out = DATA / f"judge__{MODEL.replace(':', '_').replace('/', '_')}.json"
done = {r["id"]: r for r in json.loads(out.read_text())["rows"]} if out.exists() else {}
rows, t0 = list(done.values()), time.time()
for n, iid in enumerate(labeled, 1):
    if iid in done:
        continue
    b64 = base64.b64encode((DATA / "images" / f"{iid}.png").read_bytes()).decode()
    t = time.time()
    try:
        o, err = json.loads(ask(public[iid], b64)["message"]["content"]), None
    except Exception as e:  # noqa: BLE001
        o, err = {}, repr(e)
    rows.append({"id": iid, "judge": o, "sec": round(time.time() - t, 1), "err": err})
    out.write_text(json.dumps({"identity": ident, "rows": rows}, indent=1, ensure_ascii=False))
    print(f"  {n}/{len(labeled)} {iid} {o.get('verdict')} {time.time() - t:.0f} sn", flush=True)
print("bitti", out)

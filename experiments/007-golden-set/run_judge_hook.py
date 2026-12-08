"""Gold set, second experiment: hook–game alignment (single question). Judge sees the same input as a human: first frame + game name + title + hook.
Does not see: brief mechanic, brand rules, source type, human label. Single frozen run. Output: data/judge_hook__<model>.json"""
import base64, json, sys, time, urllib.request
from pathlib import Path

HERE = Path(__file__).parent
DATA = HERE / "data"
MODEL = sys.argv[1] if len(sys.argv) > 1 else "qwen3-vl:32b-instruct"
URL = "http://localhost:11434"
PROMPT = """This is the first frame of a mobile game ad (image).
Game: {game}
Title shown in the ad: {title}
Hook (the short instruction shown to the player): {hook}

Question: Can the player do what the hook says, or play the game the hook describes, in the game shown on screen?
"yes" = the hook describes exactly this game and its core action.
"partly" = it partly fits or is vague.
"no" = the hook describes a different game or action (for example the hook says "jump" but this is a matching game), or says nothing about what to do.
Ignore brand rules, tone and visual quality. Judge only whether the hook fits the game. Be strict: answer the weaker option when in doubt."""
SCHEMA = {"type": "object", "properties": {"hook_match": {"type": "string", "enum": ["yes", "partly", "no"]}, "reason": {"type": "string"}},
          "required": ["hook_match", "reason"]}


def post(path, body, timeout=600):
    req = urllib.request.Request(URL + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=timeout))


def ask(item, b64):
    b, a = item["brief"], item["ad"]
    body = {"model": MODEL, "stream": False, "think": False, "format": SCHEMA, "keep_alive": "30m", "options": {"temperature": 0.2, "num_ctx": 8192},
            "messages": [{"role": "user", "content": PROMPT.format(game=b["game"], title=a["title"], hook=a["hook"]), "images": [b64]}]}
    try:
        return post("/api/chat", body)
    except urllib.error.HTTPError as e:
        if e.code == 400:
            body.pop("think"); return post("/api/chat", body)
        raise


tags = {m["name"]: m for m in json.load(urllib.request.urlopen(URL + "/api/tags"))["models"]}
ident = {"model": MODEL, "digest": (tags.get(MODEL) or {}).get("digest")}
print("model kimliği:", ident, flush=True)
public = {i["id"]: i for i in json.loads((DATA / "items_public.json").read_text())}
ids = [json.loads(l)["id"] for l in (HERE / "labels" / "hook_match.jsonl").read_text().splitlines() if l.strip()]
out = DATA / f"judge_hook__{MODEL.replace(':', '_').replace('/', '_')}.json"
rows = []
for n, iid in enumerate(ids, 1):
    b64 = base64.b64encode((DATA / "images" / f"{iid}.png").read_bytes()).decode()
    t = time.time()
    try:
        o, err = json.loads(ask(public[iid], b64)["message"]["content"]), None
    except Exception as e:  # noqa: BLE001
        o, err = {}, repr(e)
    rows.append({"id": iid, "judge": o, "sec": round(time.time() - t, 1), "err": err})
    out.write_text(json.dumps({"identity": ident, "rows": rows}, indent=1, ensure_ascii=False))
    print(f"  {n}/{len(ids)} {iid} {o.get('hook_match')} {time.time() - t:.0f} sn", flush=True)
print("bitti", out)

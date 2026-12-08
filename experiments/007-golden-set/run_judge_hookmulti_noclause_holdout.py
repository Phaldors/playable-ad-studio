"""Gold set, third experiment: hook–game alignment, MULTI-FRAME, ABLATION (no relaxing "plausible action" sentence). Judge sees 4 frames (first frame + 3 game frames with automatic test player; see capture_frames.py) + game name + title + hook.
Does not see: brief mechanic, brand rules, source type, human label. Single frozen run. Output: data/judge_hookmulti_noclause_holdout__<model>.json"""
import base64, json, sys, time, urllib.request
from pathlib import Path

HERE = Path(__file__).parent
DATA = HERE / "data"
MODEL = sys.argv[1] if len(sys.argv) > 1 else "qwen3-vl:32b-instruct"
URL = "http://localhost:11434"
PROMPT = """These are 4 frames, in time order, from one mobile game ad. Frame 1 is the first frame; frames 2-4 were captured while an automatic tester tapped or dragged on the screen (so you can see what happens when the player interacts).
Game: {game}
Title shown in the ad: {title}
Hook (the short instruction shown to the player): {hook}

Question: Can the player do what the hook says, or play the game the hook describes, in the game shown in these frames?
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
    body = {"model": MODEL, "stream": False, "think": False, "format": SCHEMA, "keep_alive": "30m", "options": {"temperature": 0.2, "num_ctx": 16384},
            "messages": [{"role": "user", "content": PROMPT.format(game=b["game"], title=a["title"], hook=a["hook"]), "images": b64}]}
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
HOLD = [i for i in json.loads((DATA / "items_public.json").read_text())][42:]
ids = [i for i in ids if i in {h["id"] for h in HOLD}]   # validation: only g43-g60 (single difference)
out = DATA / f"judge_hookmulti_noclause_holdout__{MODEL.replace(':', '_').replace('/', '_')}.json"
rows = []
for n, iid in enumerate(ids, 1):
    paths = [DATA / "images" / f"{iid}.png"] + [DATA / "frames" / f"{iid}_{k}.png" for k in (1, 2, 3)]
    b64 = [base64.b64encode(p.read_bytes()).decode() for p in paths]
    t = time.time()
    try:
        o, err = json.loads(ask(public[iid], b64)["message"]["content"]), None
    except Exception as e:  # noqa: BLE001
        o, err = {}, repr(e)
    rows.append({"id": iid, "judge": o, "sec": round(time.time() - t, 1), "err": err})
    out.write_text(json.dumps({"identity": ident, "rows": rows}, indent=1, ensure_ascii=False))
    print(f"  {n}/{len(ids)} {iid} {o.get('hook_match')} {time.time() - t:.0f} sn", flush=True)
print("bitti", out)

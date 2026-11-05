"""Orkestratör testi: brief -> modül seçimi -> strict-schema config (+ en fazla 2 doğrulama-geri-bildirimli onarım).

Kullanım: python orch.py <model> [onarım=2]   Çıktı: out/<model>/results.json
Notlar: iki aşama (1: modül, 2: config). Şema Ollama `format` parametresiyle verilir; doğrulama studio.config ile yapılır.
"""
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from studio.config import MODULES, Texts, Theme, validate_config  # noqa: E402

URL = "http://localhost:11434"
HERE = Path(__file__).parent

MODULE_DOC = {
    "tap_score": "targets appear on screen and the player taps them to score",
    "memory": "face-down cards; flip two at a time to find matching pairs",
    "catch": "objects fall; the player slides a basket sideways to catch good ones and avoid bad ones",
    "sort": "tap an item, then tap the box (one of two categories) it belongs to",
    "runner": "a character runs automatically; the player taps to jump over obstacles",
    "drag_drop": "the player drags pieces with a finger and drops them onto matching slots",
    "match3": "5x5 board; swap adjacent tiles to line up 3+ of the same kind within limited moves",
}

RULES = """RULES (your JSON is validated; violations are rejected):
- Colors are '#rrggbb' hex strings. theme.fg on theme.bg contrast >= 4.5. theme.cta_fg on theme.cta_bg contrast >= 4.5.
  theme.cta_bg vs theme.bg contrast >= 3.0 (the button must stand out from the page background). Dark text on a light button or
  white text on a dark button usually works. accent is used for tappable targets and may be any visible color.
- texts: title <= 40 chars (use the game name), hook <= 60 chars (a short instruction), win <= 40 chars (a short success message),
  cta <= 20 chars (use the CTA text from the brief exactly). Never use words listed in the brand rules.
- Emoji fields contain only emoji (no letters or digits), each <= 8 characters.
- difficulty keyframes (when the module uses them): first keyframe t=0, t strictly increasing, at most 6; make later keyframes harder
  (faster spawn, shorter lifetime/fall time) but keep values inside the allowed ranges.
- runner: spawn_ms of every keyframe must be >= params.jump_ms + 200 (otherwise unjumpable).
- match3: goal must be <= moves * 30.
- memory: emojis must contain at least `pairs` entries. sort: a_emojis and b_emojis must not overlap.
Return ONLY the JSON object."""


def config_model(module):
    P, K = MODULES[module]
    fields = {"module": (Literal[module], module), "theme": (Theme, ...), "texts": (Texts, ...), "params": (P, ...)}
    if K is not None:
        fields["difficulty"] = (list[K], Field(min_length=1, max_length=6))
    from pydantic import create_model
    return create_model(f"Cfg_{module}", **fields)


def call(model, messages, schema, num_predict=3000):
    body = {"model": model, "stream": False, "think": False, "keep_alive": "30m", "format": schema, "messages": messages,
            "options": {"temperature": 0.2, "seed": 1, "num_ctx": 10000, "num_predict": num_predict}}
    t0 = time.time()
    for attempt in range(2):
        req = urllib.request.Request(URL + "/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
        try:
            r = json.load(urllib.request.urlopen(req, timeout=1800))
            break
        except urllib.error.HTTPError as e:
            if e.code == 400 and "think" in body:
                body.pop("think")  # bazı modeller 'think' parametresini reddeder
                continue
            raise
    msg = r["message"]
    return {"text": msg["content"], "thinking_chars": len(msg.get("thinking") or ""), "sec": time.time() - t0,
            "tokens": r.get("eval_count", 0), "truncated": r.get("done_reason") == "length"}


def brief_text(b):
    return (f"Game name: {b['game']}\nGenre: {b['genre']}\nAudience: {b['audience']}\nTone: {b['tone']}\n"
            f"Core mechanic: {b['mechanic']}\nCTA text: {b['cta']}\nBrand rules (forbidden words): {', '.join(b['brand_rules']) or 'none'}")


def pick_module(model, b):
    schema = {"type": "object", "properties": {"module": {"type": "string", "enum": list(MODULE_DOC)}, "reason": {"type": "string"}},
              "required": ["module", "reason"]}
    catalog = "\n".join(f"- {k}: {v}" for k, v in MODULE_DOC.items())
    msgs = [{"role": "system", "content": "You choose which playable-ad mechanic module best fits a brief. Modules:\n" + catalog +
             "\nAnswer with JSON: {\"module\": <name>, \"reason\": <one short sentence>}."},
            {"role": "user", "content": brief_text(b)}]
    r = call(model, msgs, schema, num_predict=400)
    try:
        r["module"] = json.loads(r["text"])["module"]
    except Exception:  # noqa: BLE001
        r["module"] = None
    return r


def make_config(model, b, module, repairs):
    cm = config_model(module)
    schema = cm.model_json_schema()
    system = (f"You configure a playable ad using the '{module}' mechanic ({MODULE_DOC[module]}).\n"
              f"Produce a JSON config matching this JSON schema:\n{json.dumps(schema)}\n\n{RULES}")
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": brief_text(b)}]
    attempts, total_sec, total_tok, think, trunc = [], 0.0, 0, 0, False
    cfg = None
    for i in range(repairs + 1):
        r = call(model, msgs, schema)
        total_sec += r["sec"]; total_tok += r["tokens"]; think += r["thinking_chars"]; trunc = trunc or r["truncated"]
        try:
            raw = json.loads(r["text"])
            raw["seed"] = 1
            raw["module"] = module  # modül 1. aşamada seçildi; şemada varsayılanlı alan zorunlu sayılmadığı için model yazmayabilir
            raw.setdefault("difficulty", [])
            cfg, errors = validate_config(raw, b["brand_rules"])
        except Exception as e:  # noqa: BLE001
            raw, cfg, errors = None, None, [f"JSON çözümlenemedi: {repr(e)[:80]}"]
        attempts.append({"ok": cfg is not None, "errors": errors})
        if cfg is not None:
            return {"cfg": cfg.model_dump(), "attempts": attempts, "sec": total_sec, "tokens": total_tok, "thinking_chars": think, "truncated": trunc}
        msgs += [{"role": "assistant", "content": r["text"]},
                 {"role": "user", "content": "The JSON was rejected:\n- " + "\n- ".join(errors[:6]) + "\nReturn the corrected complete JSON object only."}]
    return {"cfg": None, "attempts": attempts, "sec": total_sec, "tokens": total_tok, "thinking_chars": think, "truncated": trunc}


def main():
    model = sys.argv[1]
    repairs = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    briefs = json.loads((HERE / "briefs.json").read_text())
    out = HERE / "out" / model.replace(":", "_").replace("/", "_")
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for b in briefs:
        print(f"[{model}] {b['id']}", flush=True)
        pm = pick_module(model, b)
        module = pm["module"] if pm["module"] in MODULE_DOC else None
        row = {"id": b["id"], "gold": b["gold"], "alt": b["alt"], "pred": module, "pick_sec": pm["sec"], "pick_thinking": pm["thinking_chars"]}
        if module:
            row.update(make_config(model, b, module, repairs))
        else:
            row.update(cfg=None, attempts=[{"ok": False, "errors": ["modül seçilemedi"]}], sec=0, tokens=0, thinking_chars=0, truncated=False)
        c = row["cfg"]
        if c:
            row["cta_fidelity"] = c["texts"]["cta"] == b["cta"]
            row["title_fidelity"] = c["texts"]["title"] == b["game"]
        rows.append(row)
        print(f"  pred={module} gold={b['gold']} deneme={[a['ok'] for a in row['attempts']]} {row['sec'] + pm['sec']:.0f} sn", flush=True)
        (out / "results.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()

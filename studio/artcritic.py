"""Art critic: a local vision model checks one generated sprite against what it had to show.

judge() returns {ok, seen, letters, problem}. The model describes the picture before it decides, and written text in a sprite is always a rejection.
Accuracy is measured in experiments/013-art-critic; a verdict is advice for a retry, never an approval."""
import base64
import json
import urllib.request

from .vlmqa import OLLAMA_CHAT

SCHEMA = {"type": "object", "required": ["seen", "letters", "matches", "problem"],
          "properties": {"seen": {"type": "string"}, "letters": {"type": "boolean"}, "matches": {"type": "boolean"}, "problem": {"type": "string"}}}

PROMPT = ("You inspect one sprite of a mobile game before it is used. It has to show: {requirement}.\n"
          "seen: describe what the picture really shows, including every symbol on it.\n"
          "letters: true if any letter, number or written text appears anywhere in the picture.\n"
          "matches: true only if the picture shows what it has to show. Be strict about the kind of object and the symbol on it; ignore art style and colour.\n"
          "problem: if something is wrong, one short sentence saying what must change; otherwise an empty string.\n"
          "Answer as JSON.")


def judge(model: str, png: bytes, requirement: str, timeout: int = 300) -> dict:
    body = {"model": model, "stream": False, "think": False, "keep_alive": "10m", "format": SCHEMA,
            "messages": [{"role": "user", "content": PROMPT.format(requirement=requirement), "images": [base64.b64encode(png).decode("ascii")]}],
            "options": {"temperature": 0.0, "seed": 1, "num_predict": 400}}
    req = urllib.request.Request(OLLAMA_CHAT, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        content = (json.load(r).get("message") or {}).get("content") or ""
    return verdict(content)


def verdict(content: str) -> dict:
    """The model's JSON turned into a decision. An unreadable answer is "unknown" (ok=None): it neither passes nor triggers a retry."""
    try:
        j = json.loads(content)
        letters, matches = j["letters"], j["matches"]
        if not isinstance(letters, bool) or not isinstance(matches, bool):
            raise ValueError("not boolean")
    except (ValueError, KeyError, TypeError):
        return {"ok": None, "seen": "", "letters": None, "problem": "unreadable answer"}
    problem = str(j.get("problem") or "").strip()[:200]
    if letters and not problem:
        problem = "remove all letters and numbers"
    return {"ok": matches and not letters, "seen": str(j.get("seen") or "")[:200], "letters": letters, "problem": "" if matches and not letters else problem}

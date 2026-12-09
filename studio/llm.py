"""The orchestrator's LLM client (Ollama). Interface: pick_module(brief), draft_config(brief, module, history) and revise_config(brief, module, current, request, history) (M4 human revision)."""
import json
import os
import time
import urllib.error
import urllib.request
from typing import Literal

from pydantic import Field, create_model

from .brief import Brief
from .config import EXTERNAL, MODULES, DecorName, JuiceSpec, MusicName, SfxName, Texts, Theme
from .endpoints import OLLAMA_URL as _OLLAMA

URL = _OLLAMA

MODULE_DOC = {
    "tap_score": "targets appear on screen and the player taps them to score",
    "memory": "face-down cards; flip two at a time to find matching pairs",
    "catch": "objects fall; the player slides a basket sideways to catch good ones and avoid bad ones",
    "sort": "tap an item, then tap the box (one of two categories) it belongs to",
    "runner": "a character runs automatically; the player taps to jump over obstacles",
    "drag_drop": "the player drags pieces with a finger and drops them onto matching slots",
    "match3": "5x5 board; swap adjacent tiles to line up 3+ of the same kind within limited moves",
    "bottle_sort": "tubes filled with layers of colored liquid; tap a tube, then another to pour the top color; goal: every tube holds a single color (magic sort / water sort puzzle)",
}

RULES = """RULES (your JSON is validated; violations are rejected):
- style: 'polished' = rich, glossy, faceted-jewel look with gold-trimmed UI; 'chunky' = bold dark outlines, round squishy shapes, clean bright look; 'jelly' = one bright saturated palette (sky-blue panels, thick white frames, cream tiles) like casual match games. Choose from the brief's tone and visual style words (default polished).\n- scene: background scene that fits the theme: candy (sweets, cute), space (sci-fi, cosmic), forest (nature, animals), ocean (sea), desert (adventure, runner), castle (fantasy, kingdom), city (urban, modern), none (plain). Pick colors (theme.bg) that suit the scene.\n- character: mascot shown next to the title and celebrating at the end: cat/bear/fox (animals, cute), robot/alien (sci-fi, space), knight (fantasy, castle), blob (generic puzzle), none.\n- font: pick the typeface that fits the theme: 'rounded' friendly/candy/kids, 'chunky' bold hyper-casual, 'fantasy' kingdom/castle/medieval, 'scifi' space/tech, 'comic' action/comic. rounded, chunky and scifi lack the Turkish letters ğ ş İ (fantasy and comic have them); the texts must only use letters the font has.
- Colors are '#rrggbb' hex strings. theme.fg on theme.bg contrast >= 4.5. theme.cta_fg on theme.cta_bg contrast >= 4.5.
  theme.cta_bg vs theme.bg contrast >= 3.0 (the button must stand out from the page background). Dark text on a light button or
  white text on a dark button usually works. accent is used for tappable targets and may be any visible color.
- texts: title <= 40 chars (use the game name), hook <= 60 chars (a short instruction), win <= 40 chars (a short success message),
  cta <= 20 chars (use the CTA text from the brief exactly). Never use words listed in the brand rules.
- Emoji fields: each item is ONE emoji chosen ONLY from this drawn-icon set (each is shown as a themed illustration, so pick ones that fit the game theme): __EMOJIS__
- music: the background music is GENERATED from a spec, there are no ready-made tracks. Use 'auto' (generated from the scene; the default), 'off' (no music), or an object {mood, tempo 60-160, mode, root 0-11, lead, bass, groove, melody_density 0-1, drums 0-1, progression: 4 degrees 0-6}. mode: major|minor|dorian|lydian|phrygian|harmonic_minor|major_pent|minor_pent|blues. lead: pluck|bell|sine|triangle|square|saw. bass: triangle|sine|square|saw. groove: straight|swing|syncopated|sparse|driving. Match it to the brief and tone: calm/relaxing = tempo 70-95, sine/bell lead, lydian/major_pent, sparse groove, low drums; cheerful/casual = 105-125, pluck/triangle, major/major_pent, straight or swing; energetic/competitive = 125-150, square/saw lead, driving or syncopated, drums 0.7+; spooky/mysterious = 80-100, minor/phrygian/harmonic_minor, bell/sine, sparse. Write a short mood label. Use an object only when the brief or a reviewer asks about the music, otherwise 'auto'.
- sfx: sound-effect set, one of arcade (default), soft, retro, bubble.
- juice: game-feel layer {hand (tutorial hand showing the right move), hand_delay_ms 600-4000, combo, combo_window_ms 1000-5000, praise}. Leave the defaults unless the brief or a reviewer asks (for example 'no tutorial hand' = hand false, 'show the hint sooner' = smaller hand_delay_ms).
- decor: 'full' (default) or 'minimal'. 'minimal' removes the background decorations (sun, moon, planet, clouds, bubbles) and keeps the ground silhouettes: use it when a reviewer asks to remove a circle, sun, moon, planet, cloud or bubble from the background.
- difficulty keyframes (when the module uses them): first keyframe t=0, t strictly increasing, at most 6; make later keyframes harder
  (faster spawn, shorter lifetime/fall time) but keep values inside the allowed ranges.
- runner extras (all optional): coins (0-60 percent; gold coins above obstacles, collected by a well-timed jump), flyers (0-40 percent flying obstacles: the player must NOT jump when they come), flyer (emoji), double_jump (true: a second tap in the air jumps again, easier). More flyers = harder.
- runner: spawn_ms of every keyframe must be >= params.jump_ms + 200 (otherwise unjumpable). The jump must also be long enough for the obstacle size and speed: very slow, large obstacles with a short jump_ms (500-600) are rejected; prefer jump_ms >= 650 with size_vmin <= 12.
- tap_score: optional bombs (0-35 percent bomb targets; tapping one costs a life), bomb (emoji), golden (0-20 percent gold targets worth +3), drift (0-30 moving speed, 0 = still), lives (1-5, only used with bombs). More bombs, drift and fewer lives = harder.
- catch: optional lives (0-5; with lives > 0 a bad item costs a life instead of a point and zero lives = loss) and golden (0-20 percent gold stars worth +3 that fall faster).
- drag_drop extras (all optional): timer (0-60 seconds, 0 = none; starts at the first touch; a wrong drop costs 2 s; zero = loss), moving (0-10, slots sway sideways), decoys (0-3 extra pieces that fit no slot; emojis must then hold at least count + decoys distinct entries). More timer pressure, movement and decoys = harder.
- memory extras (optional): moves (0 = unlimited; otherwise each pair attempt costs one, need moves >= pairs + 2) and peek_ms (0-3000: all cards shown briefly at the start). sort extras (optional): lives (0-5, wrong bin costs a life) and timer (0-60 s, starts at the first tap).
- match3: goal must be <= moves * 30. Optional ice (0-12 frosted cells that must all be broken by matching on them; ice <= moves * 2; more ice = harder) and boosters (true: 4-in-a-row = line clear, 5 = color bomb, L/T = 3x3 bomb).
- bottle_sort: colors 3-5, capacity 3-4, empty tubes 1-2 (fewer empty tubes and more colors = harder), scheme 0-3 picks the color palette. No emoji or color fields.
- memory: emojis must contain at least `pairs` entries. sort: a_emojis and b_emojis must not overlap.
Return ONLY the JSON object."""
from .icons import SUPPORTED as _ICON_SET  # noqa: E402

RULES = RULES.replace("__EMOJIS__", " ".join(_ICON_SET))
MODULE_DOC.update({n: sp.doc for n, sp in EXTERNAL.items()})
if any(sp.rules for sp in EXTERNAL.values()):
    RULES = RULES.replace("Return ONLY the JSON object.", "".join(f"- {n}: {sp.rules}\n" for n, sp in EXTERNAL.items() if sp.rules) + "Return ONLY the JSON object.")


def config_model(module: str):
    P, K = MODULES[module]
    fields = {"module": (Literal[module], module), "style": (Literal["polished", "chunky", "jelly"], "polished"), "font": (Literal["rounded", "chunky", "fantasy", "scifi", "comic"], "rounded"), "scene": (Literal["none", "candy", "space", "forest", "ocean", "desert", "castle", "city"], "none"), "character": (Literal["none", "blob", "cat", "bear", "fox", "robot", "alien", "knight"], "none"), "music": (MusicName, "auto"), "sfx": (SfxName, "arcade"), "decor": (DecorName, "full"), "juice": (JuiceSpec, JuiceSpec()), "sound": (bool, True), "theme": (Theme, ...), "texts": (Texts, ...), "params": (P, ...)}
    if K is not None:
        fields["difficulty"] = (list[K], Field(min_length=1, max_length=6))
    return create_model(f"Cfg_{module}", **fields)


_LANG_NAME = {"en": "English", "tr": "Turkish", "es": "Spanish", "de": "German"}


def brief_text(b: Brief) -> str:
    return (f"Game name: {b.game_name}\nGenre: {b.genre}\nAudience: {b.audience}\nTone: {b.tone}\nCore mechanic: {b.core_mechanic}\n"
            f"CTA text: {b.cta_text}\nBrand rules (forbidden words): {', '.join(b.brand_rules) or 'none'}"
            + (f"\nVisual style words: {b.visual_style}" if b.visual_style else "")
            + (f"\nLanguage: write the player-facing texts (hook, win) in {_LANG_NAME[b.language]}; keep game title and CTA exactly as given" if b.language != "en" else "")
            + (("\n" + __import__("studio.assets", fromlist=["summary"]).summary(b.asset_pack)["text"]) if b.asset_pack else "")
            + "".join(f"\nClient requires {k}: {v}" for k, v in (("style", b.preferred_style), ("scene", b.preferred_scene), ("font", b.preferred_font), ("character", b.preferred_character)) if v))


def _call(model, messages, schema, num_predict=3000):
    body = {"model": model, "stream": False, "think": False, "keep_alive": "30m", "format": schema, "messages": messages,
            "options": {"temperature": 0.2, "seed": 1, "num_ctx": 10000, "num_predict": num_predict}}
    t0 = time.time()
    for _ in range(2):
        req = urllib.request.Request(URL + "/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
        try:
            r = json.load(urllib.request.urlopen(req, timeout=1800))
            break
        except urllib.error.HTTPError as e:
            if e.code == 400 and "think" in body:
                body.pop("think")
                continue
            raise
    return {"text": r["message"]["content"], "sec": round(time.time() - t0, 1), "tokens": r.get("eval_count", 0),
            "truncated": r.get("done_reason") == "length"}


class OllamaLLM:
    def __init__(self, model="gemma4:26b"):
        self.model = model

    def pick_module(self, brief: Brief) -> dict:
        schema = {"type": "object", "properties": {"module": {"type": "string", "enum": list(MODULE_DOC)}, "reason": {"type": "string"}},
                  "required": ["module", "reason"]}
        catalog = "\n".join(f"- {k}: {v}" for k, v in MODULE_DOC.items())
        msgs = [{"role": "system", "content": "You choose which playable-ad mechanic module best fits a brief. Modules:\n" + catalog +
                 "\nAnswer with JSON: {\"module\": <name>, \"reason\": <one short sentence>}."},
                {"role": "user", "content": brief_text(brief)}]
        r = _call(self.model, msgs, schema, num_predict=400)
        try:
            j = json.loads(r["text"])
            r["module"], r["reason"] = j["module"], j.get("reason", "")
        except Exception:  # noqa: BLE001
            r["module"], r["reason"] = None, ""
        return r

    def draft_config(self, brief: Brief, module: str, history: list[tuple[str, str]], rag_context: str = "") -> dict:
        """history: [(previous response text, feedback)] ; if empty, first attempt."""
        schema = config_model(module).model_json_schema()
        system = (f"You configure a playable ad using the '{module}' mechanic ({MODULE_DOC[module]}).\n"
                  f"Produce a JSON config matching this JSON schema:\n{json.dumps(schema)}\n\n{RULES}")
        user_msg = brief_text(brief) + (f"\n\n{rag_context}" if rag_context else "")
        msgs = [{"role": "system", "content": system}, {"role": "user", "content": user_msg}]
        for text, feedback in history:
            msgs += [{"role": "assistant", "content": text}, {"role": "user", "content": feedback}]
        r = _call(self.model, msgs, schema, num_predict=int(os.environ.get("STUDIO_DRAFT_TOKENS", 3000)))     # reasoning models (gpt-oss) may fill limit with thinking tokens: increased in experiments
        try:
            r["raw"] = json.loads(r["text"])
        except Exception as e:  # noqa: BLE001
            r["raw"], r["parse_error"] = None, repr(e)[:80]
        return r

    def revise_config(self, brief: Brief, module: str, current: dict, request: str, history: list[tuple[str, str]], others: dict | None = None) -> dict:
        """Applies human revision request to current config. Response: {feasible, explanation, config}. Module is fixed (game type does not change)."""
        env = create_model(f"Revise_{module}", feasible=(bool, ...), explanation=(str, ...), config=(config_model(module), ...))
        schema = env.model_json_schema()
        system = (f"You revise an existing playable-ad config ('{module}' mechanic: {MODULE_DOC[module]}) according to a human reviewer's request. "
                  "The request may be written in Turkish.\n"
                  "The mechanic module is FIXED: you cannot change the game type. Change only what the request needs and keep every other field "
                  "identical to the current config. If the request cannot be satisfied inside this mechanic with the allowed fields (for example it asks for "
                  "a different kind of game, new artwork or new rules), set feasible=false, explain briefly in 'explanation', and return the current config "
                  "unchanged. If it can be satisfied, set feasible=true and explain in one short sentence what you changed.\n"
                  "The request may refer to other variants by id (for example 'use the sound of v01'); their full configs are listed under OTHER VARIANTS. "
                  "Then copy ONLY the requested aspect from that variant's config: sound/music/audio -> fields music, sfx and sound; colors/palette -> theme; "
                  "title/hook/win/CTA text -> texts; scene/background -> scene; character/mascot -> character; style/look -> style; font -> font; "
                  "difficulty -> difficulty (and the matching params); icons/emojis -> the emoji fields in params. Keep everything else identical to the current config.\n"
                  f"Return JSON matching this JSON schema:\n{json.dumps(schema)}\n\n{RULES}")
        oth = ("\n\nOTHER VARIANTS (configs of the variants the request mentions):\n" + "\n".join(f"{vid}: {json.dumps(c, ensure_ascii=False)}" for vid, c in others.items())) if others else ""
        user = f"{brief_text(brief)}\n\nCURRENT CONFIG:\n{json.dumps(current, ensure_ascii=False)}{oth}\n\nREVIEWER REQUEST:\n{request}"
        msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        for text, feedback in history:
            msgs += [{"role": "assistant", "content": text}, {"role": "user", "content": feedback}]
        r = _call(self.model, msgs, schema, num_predict=3500)
        try:
            j = json.loads(r["text"])
            r["feasible"], r["explanation"], r["raw"] = bool(j["feasible"]), str(j.get("explanation", "")), j["config"]
        except Exception as e:  # noqa: BLE001
            r["feasible"], r["explanation"], r["raw"], r["parse_error"] = None, "", None, repr(e)[:80]
        return r

    def fix_config(self, brief: Brief | None, module: str, current: dict, observation: dict, history: list[tuple[str, str]]) -> dict:
        """Gate-repair agent step (studio/agent_fix.py): shown the failed gates + tool output, answers with a SMALL patch, never a rewrite.
        Response: {explanation, patch: [{path, value_json}]}; patch is None when the answer cannot be parsed."""
        schema = {"type": "object", "properties": {"explanation": {"type": "string"},
                  "patch": {"type": "array", "items": {"type": "object", "properties": {"path": {"type": "string"}, "value_json": {"type": "string"}},
                                                         "required": ["path", "value_json"]}}}, "required": ["explanation", "patch"]}
        system = (f"You repair a playable-ad config ('{module}' mechanic: {MODULE_DOC.get(module, '')}) that failed automatic quality gates.\n"
                  "You are shown the failed gates with their measurements, and the current config. Find which config field causes the failure and change ONLY that.\n"
                  "Answer with JSON {\"explanation\": <one short sentence>, \"patch\": [{\"path\": <dotted path of an EXISTING field, e.g. theme.cta_bg or params.rows>, "
                  "\"value_json\": <the new value encoded as JSON text, e.g. \"\\\"#14206b\\\"\" for a string or \"5\" for a number>}]}.\n"
                  "Rules: never change module, seed or asset_pack; do not invent fields; colors are '#rrggbb'; a button needs strong contrast against the surface around it "
                  "(CTA vs surround >= 1.6) and its text needs >= 2.0 against the button; keep the change as small as possible so the look stays the same.")
        user = (f"{brief_text(brief) + chr(10) + chr(10) if brief else ''}CURRENT CONFIG:\n{json.dumps(current, ensure_ascii=False)}\n\n"
                f"OBSERVATION:\n{json.dumps(observation, ensure_ascii=False)}")
        msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        for text, feedback in history:
            msgs += [{"role": "assistant", "content": text}, {"role": "user", "content": feedback}]
        r = _call(self.model, msgs, schema, num_predict=800)
        try:
            j = json.loads(r["text"])
            r["explanation"], r["patch"] = str(j.get("explanation", "")), list(j["patch"])
        except Exception as e:  # noqa: BLE001
            r["explanation"], r["patch"], r["parse_error"] = "", None, repr(e)[:80]
        return r

"""Theme to ad: one plain sentence in, a reviewed-ready run of one of the developed games out.

    python -m studio.themeflow request.json --out runs        # request.json: {"theme": "pirate island at sunset", "module": "cannon_smash"}

The game is one of GAMES: Cannon Smash (default), Match-3, Block Blast, Magic Sort (bottle_sort) and Merge Up. Each has its own plan fields and picture slots.

Steps, each logged and recorded in <run>/theme_flow.json:
1. plan     the local LLM turns the sentence (any language) into art descriptions and ad texts
2. art      local FLUX.2 klein generates every picture (the base model; the flagship style LoRA only with PA_THEME_LORA=1); a sprite that fails the quality gate is retried with a new seed
3. critic   a local vision model checks every sprite against what it had to show; the agent rewrites that part of the plan, draws again and keeps the new
            picture only if the critic accepts it (otherwise the old one stays and is flagged for the person)
4. pack     the pictures become an asset pack with the tags the game reads
5. render   template run: normal, easy and hard levels, each checked by the gates
6. repair   the repair agent works on variants that failed; a fix is added as a new variant
A person still approves in Studio. The critic checks content (right object, no painted text), not taste (accuracy: experiments/013-art-critic)."""
import argparse
import io
import json
import os
import re
import time
import urllib.request
from pathlib import Path
from typing import Callable, NamedTuple

from PIL import Image, ImageEnhance

from . import artgen, assets

ROOT = Path(__file__).resolve().parent.parent
MODULE = "cannon_smash"
LORA = Path.home() / "pa_lora" / "flagship.safetensors"
USE_LORA = os.environ.get("PA_THEME_LORA", "0") == "1"      # off by default (decided 2026-12-10): experiment 010 could not show a benefit. PA_THEME_LORA=1 draws the sprites with the flagship LoRA again
MAX_TRIES = 3
MAX_THEME = 200

SPRITE = "pkflag style polished 2D mobile game sprite, glossy painted look, bold dark outline, rich saturated colours, centered, plain light grey background, "
COLORS = ["sunny yellow", "coral red", "azure blue", "tangerine orange", "mint green", "violet"]       # same order as COL in cannon_smash.src.js

PLAN_FIELDS = {            # field -> (max chars, what the model is asked for)
    "title": (28, "short ad title for this theme"),
    "hook": (45, "short instruction to the player, e.g. what to smash"),
    "win": (30, "short success message"),
    "backdrop": (160, "far background landscape of the theme: land features, plants, buildings, time of day, sky"),
    "ground": (110, "material of the ground seen from directly above"),
    "emblem": (50, "one simple symbol painted on a toy block"),
    "filling": (50, "small round things that fill a glass jar, plural, without colour words"),
    "block": (80, "a heavy square block of a hard material fitting the theme, with its details"),
    "decor_a": (80, "one standing scenery object beside the play area"),
    "decor_b": (80, "a different standing scenery object"),
}


class ThemeError(RuntimeError):
    pass


# ---------------------------------------------------------------- 1. plan
def plan_theme(theme: str, call: Callable, game: "Game | None" = None) -> dict:
    """call(messages, schema) -> {"text": json}. Returns the cleaned plan; raises ThemeError when the model gives no usable answer."""
    game = game or GAMES[MODULE]
    fields = game.fields
    schema = {"type": "object", "properties": {k: {"type": "string"} for k in fields}, "required": list(fields)}
    system = (f"You are the art director of a casual mobile game ad: {game.pitch}. "
              "Given a theme, describe the pictures and write the ad texts. Always answer in English. Describe only original, generic things: "
              "never name a brand, game, film, studio, artist or existing character. Picture descriptions are short noun phrases without style words.\n"
              + "\n".join(f"- {k} (max {n} chars): {d}" for k, (n, d) in fields.items()))
    messages = [{"role": "system", "content": system}, {"role": "user", "content": f"Theme: {theme}"}]
    problem = ""
    for _ in range(2):
        r = call(messages, schema)
        try:
            j = json.loads(r["text"])
            out = {}
            for k, (n, _d) in fields.items():
                v = re.sub(r"\s+", " ", str(j[k])).strip().strip(".\"' ")
                if k in game.single:
                    v = re.split(r",|;|\band\b|\bwith\b", v)[0].strip()
                if k in game.strip:          # these follow other words in the prompt: "white A skull" paints a letter A
                    v = re.sub(r"^(a|an|the|one)\s+", "", v, flags=re.I)
                if len(v) > n:
                    v = v[:n].rsplit(" ", 1)[0].rstrip(",;: ")
                if not v:
                    raise ValueError(f"{k} is empty")
                out[k] = v
            return out
        except (ValueError, KeyError, TypeError) as e:
            problem = str(e)[:120]
            messages += [{"role": "assistant", "content": r.get("text", "")[:1000]}, {"role": "user", "content": f"Invalid: {problem}. Return every field."}]
    raise ThemeError(f"the model did not return a usable plan ({problem})")


# ---------------------------------------------------------------- 2. art
def slots(plan: dict) -> list[dict]:
    """Every picture of the pack. kind: backdrop | ground (generated without the sprite LoRA) | sprite (keyed, quality-gated)."""
    out = [{"tag": "cs_backdrop", "kind": "backdrop", "w": 1536, "h": 448,
            "prompt": f"wide panoramic hand-painted 2D mobile game background, {plan['backdrop']}, plain sky in the upper half, soft atmospheric depth, no text, no characters, no watermark, no 3D"},
           {"tag": "cs_ground", "kind": "ground", "w": 512, "h": 512,
            "prompt": f"orthographic flat 2D seamless texture, {plan['ground']}, seen from directly above, soft painted details, even flat lighting edge to edge, no perspective, no horizon, no shadows, no text"}]

    def sprite(tag, subject, side, field, need):
        out.append({"tag": tag, "kind": "sprite", "w": 512, "h": 512, "side": side, "prompt": SPRITE + subject, "field": field, "need": need})
    for i, c in enumerate(COLORS):
        sprite(f"cs_face{i}", f"a glossy {c} rounded square block with a small white {plan['emblem']} emblem, flat front view", 160, "emblem", f"a square toy block with this symbol on it: {plan['emblem']}")
    sprite("cs_stone", f"{plan['block']}, a square block with bevelled edges, flat front view", 192, "block", plan["block"])
    for i in range(1, 6):
        sprite(f"cs_jar{i}", f"a tall clear glass jar filled with {COLORS[i]} {plan['filling']}, small white lid with a gold knob, flat front view", 256, "filling", f"a glass jar filled with {plan['filling']}")
    sprite("cs_tree0", f"a single {plan['decor_a']}, full object, side view", 256, "decor_a", plan["decor_a"])
    sprite("cs_tree1", f"a single {plan['decor_b']}, full object, side view", 256, "decor_b", plan["decor_b"])
    return out


class Game(NamedTuple):
    module: str
    pitch: str                  # what the art director is told the game is
    fields: dict                # plan field -> (max chars, what the model is asked for)
    slots: Callable             # plan -> every picture of the pack
    strip: frozenset            # fields that follow other words in a prompt: a leading article is removed
    tiles: int = 0              # how many tile pictures the game reads (0 = none generated)
    single: frozenset = frozenset()      # fields that must be ONE object: a model that answers with a list ("a coin, a skull and a key") gets cut to the first item


def _scene(tag, plan, role="background"):
    """The background every flagship takes: generated without the sprite LoRA, kept as one wide picture."""
    return {"tag": tag, "kind": "scene", "role": role, "tags": [], "w": 768, "h": 512, "need": "",
            "prompt": f"wide hand-painted 2D mobile game background, {plan['backdrop']}, soft atmospheric depth, calm uncluttered centre, no text, no characters, no watermark, no border"}


def _tile(module, i, tag_word, prompt, field, need):
    return {"tag": f"{module}_tile{i}", "kind": "sprite", "role": "tile", "tags": [tag_word], "w": 512, "h": 512, "side": 256, "prompt": SPRITE + prompt, "field": field, "need": need}


_COMMON = {"title": (28, "short ad title for this theme"), "hook": (26, "short instruction to the player in 3 to 5 words, it must fit one line on a phone"), "win": (30, "short success message"),
           "backdrop": (160, "far background scene of the theme: land features, plants, buildings, time of day, sky")}
GEM_COLORS = [("ruby", "ruby red"), ("sapphire", "sapphire blue"), ("emerald", "emerald green"), ("topaz", "topaz yellow"), ("amethyst", "amethyst violet")]
BLOCK_COLORS = [("coral", "coral red"), ("azure", "azure blue"), ("sun", "sunny yellow"), ("mint", "mint green"), ("violet", "violet"), ("tangerine", "tangerine orange")]


def match3_slots(plan: dict) -> list[dict]:
    return [_scene("match3_background", plan)] + [
        _tile("match3", i, w, f"a single glossy {c} {plan['gem']}, rounded toy piece, flat front view", "gem", f"one {plan['gem']} game piece") for i, (w, c) in enumerate(GEM_COLORS)]


def block_blast_slots(plan: dict) -> list[dict]:
    return [_scene("block_blast_background", plan)] + [
        _tile("block_blast", i, w, f"a single glossy {c} square building block made of {plan['block']}, flat front view, fills the whole square", "block", f"a square building block made of {plan['block']}")
        for i, (w, c) in enumerate(BLOCK_COLORS)]


def merge_up_slots(plan: dict) -> list[dict]:
    return [_scene("merge_up_background", plan)] + [
        _tile("merge_up", i, f"level{i + 1}", f"a single {plan[f'level{i + 1}']}, full object, flat front view", f"level{i + 1}", plan[f"level{i + 1}"]) for i in range(5)]


def bottle_sort_slots(plan: dict) -> list[dict]:
    return [_scene("bottle_sort_background", plan),
            {"tag": "bottle_sort_bottle", "kind": "sprite", "role": "item", "tags": ["bottle"], "w": 512, "h": 512, "side": 256, "field": "bottle", "need": f"a glass bottle: {plan['bottle']}",
             "prompt": SPRITE + f"a tall empty clear glass tube with straight parallel sides and a small flat lid, {plan['bottle']}, no narrow neck, flat front view"}]


def cannon_slots(plan: dict) -> list[dict]:
    return slots(plan)


GAMES = {
    "cannon_smash": Game("cannon_smash", "a cannon shoots a tower of toy blocks and glass jars", PLAN_FIELDS, cannon_slots, frozenset({"emblem", "filling", "decor_a", "decor_b"})),
    "match3": Game("match3", "the player swaps neighbouring gems to line up three of the same kind", {**_COMMON, "gem": (50, "what ONE match piece is: a single object, never a list, no colour words, e.g. a cut gem, a sweet, a seashell")},
                   match3_slots, frozenset({"gem"}), 5, frozenset({"gem"})),
    "block_blast": Game("block_blast", "the player drops blocky pieces on a grid to fill and clear rows", {**_COMMON, "block": (50, "ONE material the building blocks are made of, never a list, e.g. candy jelly, carved wood, glowing crystal")},
                        block_blast_slots, frozenset({"block"}), 6, frozenset({"block"})),
    "merge_up": Game("merge_up", "the player merges touching twins to grow them into the next, more valuable item",
                     {**_COMMON, **{f"level{i}": (50, f"merge level {i} item" + (", the smallest and plainest" if i == 1 else ", a bigger more valuable version of the previous one") + ", singular, no colour words") for i in range(1, 6)}},
                     merge_up_slots, frozenset(f"level{i}" for i in range(1, 6)), 5, frozenset(f"level{i}" for i in range(1, 6))),
    "bottle_sort": Game("bottle_sort", "the player pours coloured liquid between glass bottles until every bottle holds one colour", {**_COMMON, "bottle": (80, "the decoration and glass tint of the tall straight-sided glass tube in this theme; never its shape")},
                        bottle_sort_slots, frozenset({"bottle"}), 0),
}


def flux(prompt: str, path: Path, seed: int, lora: Path | None, w: int, h: int) -> Path:
    """One picture through the shared mflux worker (the model stays loaded between pictures)."""
    ready, info = artgen.mflux_ready()
    if not ready:
        raise ThemeError(info)
    job = {"kind": "txt2img", "prompt": prompt, "seed": seed, "steps": 30, "width": w, "height": h, "guidance": 3.0, "out": str(path),
           "lora": str(lora) if lora else None, "init": None, "init_strength": 0.0}
    if not artgen._via_worker(str(Path(info).with_name("python")), job):
        raise ThemeError("the image worker did not accept the job")
    return path


def crop_subject(rgba: Image.Image, side: int) -> Image.Image:
    """Keyed sprite cropped to its subject, longest side = `side`."""
    rgba = rgba.crop(rgba.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox())
    k = side / max(rgba.size)
    return rgba.resize((max(1, round(rgba.width * k)), max(1, round(rgba.height * k))), Image.LANCZOS)


def fade_top(im: Image.Image, start: float = 0.12, end: float = 0.50) -> Image.Image:
    """Transparent sky at the top so the picture blends into the game sky instead of ending in a hard edge."""
    im = im.convert("RGBA")
    w, h = im.size
    col = Image.new("L", (1, h))
    for y in range(h):
        col.putpixel((0, y), int(255 * max(0.0, min(1.0, (y / h - start) / (end - start)))))
    im.putalpha(col.resize((w, h)))
    return im


def sky_strip(backdrop: Image.Image) -> Image.Image:
    """The game sky of this theme: the median colour of each row in the upper part of the backdrop, held below the horizon."""
    rgb = backdrop.convert("RGB")
    w, h = rgb.size
    top = rgb.crop((0, 0, w, max(1, int(h * 0.3)))).resize((64, 40), Image.BOX)
    out = Image.new("RGB", (8, 64))
    for y in range(64):
        row = [top.getpixel((x, min(y, 39))) for x in range(64)]
        colour = tuple(sorted(p[i] for p in row)[32] for i in range(3))
        out.paste(colour, (0, y, 8, y + 1))
    return out


def webp(im: Image.Image, quality: int) -> bytes:
    b = io.BytesIO()
    im.save(b, format="WEBP", quality=quality)
    return b.getvalue()


def draw(s: dict, work: Path, generate: Callable, seed: int) -> tuple[list[dict], dict, Path]:
    """(pack pictures, report row, raw file) for one slot. A sprite that never passes the quality gate keeps its last attempt and is flagged."""
    t0 = time.time()
    row = {"tag": s["tag"], "prompt": s["prompt"], "tries": 0, "ok": True}
    for attempt in range(MAX_TRIES if s["kind"] == "sprite" else 1):
        use = seed + attempt * 101
        path = generate(s["prompt"], work / f"{s['tag']}_{use}.png", use, LORA if (s["kind"] == "sprite" and USE_LORA) else None, s["w"], s["h"])
        row.update(tries=attempt + 1, seed=use)
        raw = Image.open(path)
        if s["kind"] != "sprite":
            break
        rgba = artgen.key_out(raw)
        ok, stats = artgen.quality(rgba)
        row.update(ok=bool(ok), quality=stats)
        if ok:
            break
    role, tags = s.get("role", "item"), s.get("tags")
    if s["kind"] == "backdrop":
        pictures = [{"tag": "cs_sky", "data": webp(sky_strip(raw), 90)}, {"tag": s["tag"], "data": webp(fade_top(raw).resize((1280, 373), Image.LANCZOS), 82)}]
    elif s["kind"] == "scene":
        pictures = [{"tag": s["tag"], "role": role, "tags": tags or [], "data": webp(raw.convert("RGB").resize((s["w"], s["h"]), Image.LANCZOS), 80)}]
    elif s["kind"] == "ground":
        pictures = [{"tag": s["tag"], "data": webp(ImageEnhance.Color(raw.convert("RGB").resize((384, 384), Image.LANCZOS)).enhance(0.8), 80)}]
    else:
        if rgba.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox() is None:
            raise ThemeError(f"{s['tag']}: the generated picture is empty after removing the background")
        pictures = [{"tag": s["tag"], "role": role, "tags": tags or [s["tag"]], "data": webp(crop_subject(rgba, s["side"]), 86)}]
    row["sec"] = round(time.time() - t0, 1)
    return pictures, row, Path(path)


def make_art(plan: dict, work: Path, generate: Callable, seed: int = 1, log: Callable = print, game: "Game | None" = None) -> tuple[dict, list[dict]]:
    """(drawn, report): drawn[tag] = {slot, pictures, raw}."""
    work.mkdir(parents=True, exist_ok=True)
    todo, drawn, report = (game or GAMES[MODULE]).slots(plan), {}, []
    for n, s in enumerate(todo, 1):
        pictures, row, raw = draw(s, work, generate, seed)
        drawn[s["tag"]] = {"slot": s, "pictures": pictures, "raw": raw}
        report.append(row)
        log(f"[sanat] {n}/{len(todo)} {s['tag']} {'✓' if row['ok'] else '! kalite kapısından geçmedi'}" + (f" ({row['tries']} deneme)" if row["tries"] > 1 else ""))
    return drawn, report


# ---------------------------------------------------------------- 3. critic
def clean_part(field: str, value: str, fields: dict | None = None) -> str:
    """A rewritten plan field, cleaned like a planned one. "" when unusable: the image model paints every word, so "no letters" would draw letters."""
    v = re.sub(r"\s+", " ", str(value or "")).strip().strip(".\"' ")
    v = re.sub(r"^(a|an|the|one)\s+", "", v, flags=re.I)
    if re.search(r"\b(no|not|without|avoid|remove|letters?|text|words?)\b", v, flags=re.I):
        return ""
    return v if 0 < len(v) <= (fields or PLAN_FIELDS)[field][0] else ""


def critique(plan: dict, drawn: dict, work: Path, generate: Callable, critic, free_art: Callable, seed: int, rounds: int = 2, log: Callable = print, game: "Game | None" = None) -> list[dict]:
    """Checks every sprite; redraws the rejected ones per plan field. Replaces entries of `drawn` only with accepted pictures. Returns the trace."""
    def look(entry):
        return critic.judge(entry["raw"].read_bytes(), entry["slot"]["need"])

    game = game or GAMES[MODULE]
    sprites = [t for t, e in drawn.items() if e["slot"]["kind"] == "sprite"]
    verdicts = {t: look(drawn[t]) for t in sprites}
    trace = [{"round": 0, "tag": t, **v} for t, v in verdicts.items()]
    bad = [t for t in sprites if verdicts[t]["ok"] is False]
    log(f"[eleştirmen] {len(sprites) - len(bad)}/{len(sprites)} kabul" + (f", reddedilen: {', '.join(bad)}" if bad else ""))
    current = dict(plan)
    for r in range(1, rounds + 1):
        if not bad:
            break
        fields = {}
        for t in bad:
            fields.setdefault(drawn[t]["slot"]["field"], t)               # one rewrite per field: the six block faces share one cause
        for field, t in fields.items():
            new = clean_part(field, critic.rewrite(current[field], verdicts[t]["seen"], verdicts[t]["problem"]), game.fields)
            trace.append({"round": r, "field": field, "problem": verdicts[t]["problem"], "before": current[field], "after": new or current[field]})
            log(f"[eleştirmen] {field}: {verdicts[t]['problem'][:80]} → “{new or current[field]}”")
            current[field] = new or current[field]                        # unusable rewrite: only the seed changes
        critic.close()                                                    # the vision model and the image model are not kept in memory together
        redrawn = {}
        try:
            for s in game.slots(current):
                if s["tag"] in bad:
                    pictures, _row, raw = draw(s, work, generate, seed + 1000 * r)
                    redrawn[s["tag"]] = {"slot": s, "pictures": pictures, "raw": raw}
                    log(f"[eleştirmen] {s['tag']} yeniden çizildi")
        finally:
            free_art()
        for t, entry in redrawn.items():
            entry["slot"] = {**entry["slot"], "need": drawn[t]["slot"]["need"]}       # judged against the ORIGINAL requirement, never the rewritten one
            v = look(entry)
            trace.append({"round": r, "tag": t, **v})
            verdicts[t] = v
            if v["ok"]:
                drawn[t] = entry
        still = [t for t in bad if verdicts[t]["ok"] is not True]
        log(f"[eleştirmen] tur {r}: {len(bad) - len(still)}/{len(bad)} düzeldi")
        bad = still
    critic.close()
    for t in bad:
        trace.append({"tag": t, "needs_a_look": verdicts[t]["problem"]})
    return trace


# ---------------------------------------------------------------- 4. pack
def build_pack(theme: str, pictures: list[dict]) -> str:
    pid = assets.create_pack(f"Theme: {theme}"[:60], "studio", True, ("generated locally: FLUX.2 klein + flagship LoRA (experiments/models.json)" if USE_LORA else "generated locally: FLUX.2 klein, no LoRA"))["id"]
    for p in pictures:
        assets.add_image(pid, p["data"], p.get("role", "item"), p.get("tags", [p["tag"]]), p["tag"])
    return pid


# ---------------------------------------------------------------- the whole flow
def run(theme: str, out_root: Path | str = ROOT / "runs", *, call: Callable, generate: Callable = flux, template_run: Callable, repair: Callable,
        free_llm: Callable = lambda: None, free_art: Callable = lambda: None, critic=None, seed: int = 1, work: Path | None = None, log: Callable = print, module: str = MODULE) -> dict:
    """The five steps with every model-dependent part injected. Returns the manifest (with `out`)."""
    theme = re.sub(r"\s+", " ", str(theme or "")).strip()
    if not 3 <= len(theme) <= MAX_THEME:
        raise ThemeError(f"the theme must be 3..{MAX_THEME} characters")
    if module not in GAMES:
        raise ThemeError(f"theme to ad works for {', '.join(GAMES)}, not '{module}'")
    game = GAMES[module]
    t0, timing = time.time(), {}

    def timed(name, fn, *a):
        s = time.time()
        r = fn(*a)
        timing[name] = round(time.time() - s, 1)
        return r

    log(f"[tema] {theme}")
    plan = timed("plan", plan_theme, theme, call, game)
    log(f"[tema] plan hazır: {plan['title']} · {plan['backdrop']}")
    free_llm()                                       # the LLM and the image model are not kept in memory together
    work = Path(work or Path(out_root) / "_theme" / f"{int(t0)}")
    try:
        drawn, art = timed("art", make_art, plan, work, generate, seed, log, game)
    finally:
        free_art()
    review = timed("critic", critique, plan, drawn, work, generate, critic, free_art, seed, 2, log, game) if critic else []
    flagged = [x["tag"] for x in review if "needs_a_look" in x]
    pictures = [p for e in drawn.values() for p in e["pictures"]]
    pid = timed("pack", build_pack, theme, pictures)
    log(f"[paket] {pid}: {len(pictures)} görsel, {sum(len(p['data']) for p in pictures) // 1000} KB")
    spec = {"module": module, "base": {"title": plan["title"], "hook": plan["hook"], "win": plan["win"], "asset_pack": pid}, "matrix": {"difficulty": [0.7, 1.3]}, "limit": 3, "seed": seed}
    man = timed("render", template_run, spec, out_root)
    out = Path(man["out"])
    repairs = []
    s = time.time()
    for v in [v for v in man["variants"] if v["ok"] is False]:
        log(f"[ajan] {v['id']} onarılıyor: {', '.join(v['failed'][:3])}")
        rec = repair(out, v["id"])
        repairs.append({"variant": v["id"], "failed": v["failed"], "status": rec["status"], "new_variant": rec.get("new_variant"), "steps": rec.get("steps")})
        log(f"[ajan] {v['id']}: {rec['status']}" + (f" → {rec['new_variant']}" if rec.get("new_variant") else ""))
    timing["repair"] = round(time.time() - s, 1)
    saved = json.loads((out / "manifest.json").read_text())
    passed = [v["id"] for v in saved["variants"] if v["ok"]]
    saved["status"] = "ok" if passed else "gates_failed"
    saved["errors"] = [] if passed else ["no variant passed the gates, also after repair"]
    saved["theme_flow"] = {"theme": theme, "module": module, "pack": pid, "passed": passed, "art_to_check": flagged}
    saved["sec"] = round(time.time() - t0, 1)
    saved["timing"] = timing
    (out / "manifest.json").write_text(json.dumps(saved, ensure_ascii=False, indent=1))
    (out / "theme_flow.json").write_text(json.dumps({"theme": theme, "module": module, "plan": plan, "pack": pid, "art": art, "critic": review, "repairs": repairs, "timing": timing, "sec": saved["sec"]}, ensure_ascii=False, indent=1))
    saved["out"] = str(out)
    return saved


# ---------------------------------------------------------------- real parts
def _unload(model: str) -> None:
    from .llm import URL
    try:
        urllib.request.urlopen(urllib.request.Request(URL + "/api/generate", json.dumps({"model": model, "keep_alive": 0}).encode(), {"Content-Type": "application/json"}), timeout=60).read()
    except OSError:
        pass


def _close_art() -> None:
    if artgen._WORKER is not None:
        artgen._WORKER.close()
        artgen._WORKER = None


class VisionCritic:
    """artcritic.judge plus the rewrite step, both on one local vision model."""

    def __init__(self, model: str):
        self.model = model

    def judge(self, png: bytes, need: str) -> dict:
        from .artcritic import judge
        return judge(self.model, png, need)

    def rewrite(self, part: str, seen: str, problem: str) -> str:
        from .llm import _call
        ask = (f"An image generator was asked to draw: \"{part}\". A checker saw: \"{seen}\" and reported: \"{problem}\".\n"
               "Rewrite the request as one short noun phrase so the picture comes out right. Say only what must be visible. "
               "Never say what to avoid: the generator paints every word it reads.")
        r = _call(self.model, [{"role": "user", "content": ask}], {"type": "object", "properties": {"subject": {"type": "string"}}, "required": ["subject"]}, num_predict=200)
        try:
            return str(json.loads(r["text"])["subject"])
        except (ValueError, KeyError, TypeError):
            return ""

    def close(self) -> None:
        _unload(self.model)


def _repair(run_dir: Path, vid: str, model: str) -> dict:
    from playwright.sync_api import sync_playwright

    from .agent_fix import fix_variant
    from .checks import check_playable
    from .llm import OllamaLLM
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        try:
            return fix_variant(run_dir, vid, OllamaLLM(model), lambda p, m, b: check_playable(browser, p, m, b))
        finally:
            browser.close()


def main():
    ap = argparse.ArgumentParser(description="Theme to ad for one of the developed games. Prints `Rapor: <run>/report.md` for the job queue.")
    ap.add_argument("request", help='JSON file: {"theme": "...", "module": "cannon_smash"}')
    ap.add_argument("--out", default=str(ROOT / "runs"))
    ap.add_argument("--model", default="gemma4:26b")
    ap.add_argument("--critic-model", default="qwen3-vl:8b-instruct", help='vision model that checks the sprites; "" turns the critic off')
    a = ap.parse_args()
    req = json.loads(Path(a.request).read_text())
    from . import templaterun
    from .llm import _call
    ready, info = artgen.mflux_ready()               # fail before spending a model call
    if not ready or (USE_LORA and not LORA.exists()):
        raise SystemExit(info if not ready else f"style LoRA not found: {LORA}")
    try:
        man = run(req.get("theme"), a.out, module=req.get("module") or MODULE, call=lambda m, s: _call(a.model, m, s, num_predict=900), template_run=templaterun.run,
                  repair=lambda d, v: _repair(d, v, a.model), free_llm=lambda: _unload(a.model), free_art=_close_art, critic=VisionCritic(a.critic_model) if a.critic_model else None)
    except ThemeError as e:
        raise SystemExit(f"Theme error: {e}") from None
    out = Path(man["out"])
    from .pipeline import build_report
    (out / "report.md").write_text(build_report(out, "en"), encoding="utf-8")
    try:                                              # the Studio list shows these pictures; without them a new run looks empty until the page is first opened
        from .thumbs import make as make_thumbnails
        make_thumbnails(out)
    except Exception as e:  # noqa: BLE001
        print(f"thumbnails not made: {e}")
    print(f"Rapor: {out}/report.md")


if __name__ == "__main__":
    main()

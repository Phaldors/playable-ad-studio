"""Theme to ad: one plain sentence in, a reviewed-ready Cannon Smash run out.

    python -m studio.themeflow request.json --out runs        # request.json: {"theme": "pirate island at sunset"}

Steps, each logged and recorded in <run>/theme_flow.json:
1. plan     the local LLM turns the sentence (any language) into art descriptions and ad texts
2. art      local FLUX.2 klein generates every picture (sprites with the flagship style LoRA); a sprite that fails the quality gate is retried with a new seed
3. pack     the pictures become an asset pack with the tags the game reads
4. render   template run: base + palette variants, each checked by the gates
5. repair   the repair agent works on variants that failed; a fix is added as a new variant
A person still approves in Studio. The pictures are not judged for taste or theme fit here."""
import argparse
import io
import json
import re
import time
import urllib.request
from pathlib import Path
from typing import Callable

from PIL import Image, ImageEnhance

from . import artgen, assets

ROOT = Path(__file__).resolve().parent.parent
MODULE = "cannon_smash"
LORA = Path.home() / "pa_lora" / "flagship.safetensors"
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
def plan_theme(theme: str, call: Callable) -> dict:
    """call(messages, schema) -> {"text": json}. Returns the cleaned plan; raises ThemeError when the model gives no usable answer."""
    schema = {"type": "object", "properties": {k: {"type": "string"} for k in PLAN_FIELDS}, "required": list(PLAN_FIELDS)}
    system = ("You are the art director of a casual mobile game ad: a cannon shoots a tower of toy blocks and glass jars. "
              "Given a theme, describe the pictures and write the ad texts. Always answer in English. Describe only original, generic things: "
              "never name a brand, game, film, studio, artist or existing character. Picture descriptions are short noun phrases without style words.\n"
              + "\n".join(f"- {k} (max {n} chars): {d}" for k, (n, d) in PLAN_FIELDS.items()))
    messages = [{"role": "system", "content": system}, {"role": "user", "content": f"Theme: {theme}"}]
    problem = ""
    for _ in range(2):
        r = call(messages, schema)
        try:
            j = json.loads(r["text"])
            out = {}
            for k, (n, _d) in PLAN_FIELDS.items():
                v = re.sub(r"\s+", " ", str(j[k])).strip().strip(".\"' ")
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

    def sprite(tag, subject, side):
        out.append({"tag": tag, "kind": "sprite", "w": 512, "h": 512, "side": side, "prompt": SPRITE + subject})
    for i, c in enumerate(COLORS):
        sprite(f"cs_face{i}", f"a glossy {c} rounded square block with a small white {plan['emblem']} emblem, flat front view", 160)
    sprite("cs_stone", f"{plan['block']}, a square block with bevelled edges, flat front view", 192)
    for i in range(1, 6):
        sprite(f"cs_jar{i}", f"a tall clear glass jar filled with {COLORS[i]} {plan['filling']}, small white lid with a gold knob, flat front view", 256)
    sprite("cs_tree0", f"a single {plan['decor_a']}, full object, side view", 256)
    sprite("cs_tree1", f"a single {plan['decor_b']}, full object, side view", 256)
    return out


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


def make_art(plan: dict, work: Path, generate: Callable, seed: int = 1, log: Callable = print) -> tuple[list[dict], list[dict]]:
    """(pictures, report). pictures: [{tag, data}] ready for the pack. A sprite that never passes keeps its last attempt and is flagged in the report."""
    work.mkdir(parents=True, exist_ok=True)
    todo, pictures, report = slots(plan), [], []
    for n, s in enumerate(todo, 1):
        t0 = time.time()
        row = {"tag": s["tag"], "prompt": s["prompt"], "tries": 0, "ok": True}
        for attempt in range(MAX_TRIES if s["kind"] == "sprite" else 1):
            use = seed + attempt * 101
            path = generate(s["prompt"], work / f"{s['tag']}_{use}.png", use, LORA if s["kind"] == "sprite" else None, s["w"], s["h"])
            row.update(tries=attempt + 1, seed=use)
            raw = Image.open(path)
            if s["kind"] != "sprite":
                break
            rgba = artgen.key_out(raw)
            ok, stats = artgen.quality(rgba)
            row.update(ok=bool(ok), quality=stats)
            if ok:
                break
        if s["kind"] == "backdrop":
            pictures.append({"tag": "cs_sky", "data": webp(sky_strip(raw), 90)})
            pictures.append({"tag": s["tag"], "data": webp(fade_top(raw).resize((1280, 373), Image.LANCZOS), 82)})
        elif s["kind"] == "ground":
            tex = ImageEnhance.Color(raw.convert("RGB").resize((384, 384), Image.LANCZOS)).enhance(0.8)
            pictures.append({"tag": s["tag"], "data": webp(tex, 80)})
        else:
            if rgba.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox() is None:
                raise ThemeError(f"{s['tag']}: the generated picture is empty after removing the background")
            pictures.append({"tag": s["tag"], "data": webp(crop_subject(rgba, s["side"]), 86)})
        row["sec"] = round(time.time() - t0, 1)
        report.append(row)
        log(f"[sanat] {n}/{len(todo)} {s['tag']} {'✓' if row['ok'] else '! kalite kapısından geçmedi'}" + (f" ({row['tries']} deneme)" if row["tries"] > 1 else ""))
    return pictures, report


# ---------------------------------------------------------------- 3. pack
def build_pack(theme: str, pictures: list[dict]) -> str:
    pid = assets.create_pack(f"Theme: {theme}"[:60], "studio", True, "generated locally: FLUX.2 klein + flagship LoRA (experiments/models.json)")["id"]
    for p in pictures:
        assets.add_image(pid, p["data"], "item", [p["tag"]], p["tag"])
    return pid


# ---------------------------------------------------------------- the whole flow
def run(theme: str, out_root: Path | str = ROOT / "runs", *, call: Callable, generate: Callable = flux, template_run: Callable, repair: Callable,
        free_llm: Callable = lambda: None, free_art: Callable = lambda: None, seed: int = 1, work: Path | None = None, log: Callable = print) -> dict:
    """The five steps with every model-dependent part injected. Returns the manifest (with `out`)."""
    theme = re.sub(r"\s+", " ", str(theme or "")).strip()
    if not 3 <= len(theme) <= MAX_THEME:
        raise ThemeError(f"the theme must be 3..{MAX_THEME} characters")
    t0, timing = time.time(), {}

    def timed(name, fn, *a):
        s = time.time()
        r = fn(*a)
        timing[name] = round(time.time() - s, 1)
        return r

    log(f"[tema] {theme}")
    plan = timed("plan", plan_theme, theme, call)
    log(f"[tema] plan hazır: {plan['title']} · {plan['backdrop']}")
    free_llm()                                       # the LLM and the image model are not kept in memory together
    work = Path(work or Path(out_root) / "_theme" / f"{int(t0)}")
    try:
        pictures, art = timed("art", make_art, plan, work, generate, seed, log)
    finally:
        free_art()
    pid = timed("pack", build_pack, theme, pictures)
    log(f"[paket] {pid}: {len(pictures)} görsel, {sum(len(p['data']) for p in pictures) // 1000} KB")
    spec = {"module": MODULE, "base": {"title": plan["title"], "hook": plan["hook"], "win": plan["win"], "asset_pack": pid}, "matrix": {"palette": "auto"}, "limit": 4, "seed": seed}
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
    saved["theme_flow"] = {"theme": theme, "pack": pid, "passed": passed}
    saved["sec"] = round(time.time() - t0, 1)
    saved["timing"] = timing
    (out / "manifest.json").write_text(json.dumps(saved, ensure_ascii=False, indent=1))
    (out / "theme_flow.json").write_text(json.dumps({"theme": theme, "plan": plan, "pack": pid, "art": art, "repairs": repairs, "timing": timing, "sec": saved["sec"]}, ensure_ascii=False, indent=1))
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
    ap = argparse.ArgumentParser(description="Theme to Cannon Smash ad. Prints `Rapor: <run>/report.md` for the job queue.")
    ap.add_argument("request", help='JSON file: {"theme": "..."}')
    ap.add_argument("--out", default=str(ROOT / "runs"))
    ap.add_argument("--model", default="gemma4:26b")
    a = ap.parse_args()
    req = json.loads(Path(a.request).read_text())
    from . import templaterun
    from .llm import _call
    ready, info = artgen.mflux_ready()               # fail before spending a model call
    if not ready or not LORA.exists():
        raise SystemExit(info if not ready else f"style LoRA not found: {LORA}")
    try:
        man = run(req.get("theme"), a.out, call=lambda m, s: _call(a.model, m, s, num_predict=900), template_run=templaterun.run,
                  repair=lambda d, v: _repair(d, v, a.model), free_llm=lambda: _unload(a.model), free_art=_close_art)
    except ThemeError as e:
        raise SystemExit(f"Theme error: {e}") from None
    out = Path(man["out"])
    from .pipeline import build_report
    (out / "report.md").write_text(build_report(out, "en"), encoding="utf-8")
    print(f"Rapor: {out}/report.md")


if __name__ == "__main__":
    main()

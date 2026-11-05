"""Ana config'ten JSON farkıyla varyant türetir (LLM yok, deterministik). Brief başına en fazla 15 varyant."""
from __future__ import annotations

import copy
import json
import random

from .config import EXTERNAL, validate_config

MAX_VARIANTS = 15

PALETTES = [  # hepsi şemanın kontrast kurallarından geçer (testte doğrulanır)
    {"bg": "#1b2a49", "fg": "#ffffff", "accent": "#ffb703", "cta_bg": "#2ecc71", "cta_fg": "#08210f"},
    {"bg": "#2d1b4e", "fg": "#ffffff", "accent": "#ff6bcb", "cta_bg": "#ffd23f", "cta_fg": "#2b1a00"},
    {"bg": "#0f3d3e", "fg": "#f4fff8", "accent": "#7bdff2", "cta_bg": "#ff7a59", "cta_fg": "#1a0a05"},
    {"bg": "#fff4e0", "fg": "#2b2118", "accent": "#e63946", "cta_bg": "#1d3557", "cta_fg": "#ffffff"},
    {"bg": "#101820", "fg": "#ffffff", "accent": "#fee715", "cta_bg": "#00c2a8", "cta_fg": "#001a16"},
    {"bg": "#e8f5ff", "fg": "#10304a", "accent": "#ff8c42", "cta_bg": "#0b5ed7", "cta_fg": "#ffffff"},
]
CTA_TEXTS = ["PLAY FREE", "PLAY NOW", "INSTALL FREE", "TRY IT NOW", "JOIN THE FUN"]
HOOKS = {
    "tap_score": ["Tap the stars fast!", "Can you beat 12?", "Quick! Don't miss them!", "Tap to pop!", "How fast are you?"],
    "memory": ["Find all the pairs!", "Test your memory!", "Can you match them all?", "Flip and match!", "Only 1% finish this!"],
    "catch": ["Slide to catch the stars!", "Catch them all!", "Avoid the bombs!", "Drag to move!", "How many can you catch?"],
    "sort": ["Tap an item, then its box!", "Sort them all!", "Can you sort them fast?", "Put each one in its place!", "Easy? Try it!"],
    "runner": ["Tap to jump!", "Don't hit the obstacles!", "How far can you run?", "Jump over everything!", "Think you're fast?"],
    "drag_drop": ["Drag each piece to its spot!", "Match them up!", "Can you place them all?", "Drag and drop!", "Find where each belongs!"],
    "match3": ["Swap to match 3!", "Match 3 or more!", "Can you clear the board?", "Make sweet combos!", "Only a few moves left!"],
    "bottle_sort": ["Sort the colors!", "Tap a tube, then pour!", "Can you sort them all?", "One color per tube!", "Pour to sort!"],
}
EMOJI_SETS = {
    "tap_score": [["⭐", "🌟"], ["🍎", "🍊", "🍋"], ["🎈", "🎉"], ["🐱", "🐶", "🐰"], ["💎", "🪙"]],
    "memory": [["🍎", "🍊", "🍋", "🍇", "🍓", "🍉", "🍒", "🥝"], ["🐱", "🐶", "🐰", "🦊", "🐼", "🐸", "🐵", "🦁"],
               ["⚽", "🏀", "🎾", "🏈", "⚾", "🎱", "🏐", "🏓"]],
    "catch": [  # (good, bad, basket)
        (["⭐", "🌟"], ["💣"], "🧺"), (["🍎", "🍊"], ["🪨"], "🛒"), (["💎", "🪙"], ["💣"], "👜"), (["🍬", "🍭"], ["🐛"], "🧺")],
    "sort": [  # (a_label, a_emojis, b_label, b_emojis)
        ("Fruit", ["🍎", "🍌", "🍇"], "Animals", ["🐱", "🐶", "🐰"]), ("Food", ["🍕", "🍔", "🍟"], "Sport", ["⚽", "🏀", "🎾"]),
        ("Warm", ["☀️", "🔥"], "Cold", ["❄️", "⛄"]), ("Land", ["🚗", "🚲", "🚌"], "Sky", ["✈️", "🚁", "🎈"])],
    "runner": [  # (player, obstacles)
        ("🏃", ["🌵", "🪨"]), ("🐕", ["🚧", "🪵"]), ("🦊", ["🌳", "🪨"]), ("🚴", ["🚧", "🌵"])],
    "drag_drop": [["🏠", "🚗", "🌳", "⭐", "🎈"], ["🍎", "🍌", "🍇", "🍓", "🍊"], ["🐱", "🐶", "🐰", "🐸", "🐼"], ["⚽", "🏀", "🎾", "🏈", "⚾"]],
    "match3": [["🔴", "🔵", "🟢", "🟡"], ["🍎", "🍊", "🍋", "🍇", "🍓"], ["💎", "🪙", "⭐", "🍀"], ["🍬", "🍭", "🍩", "🍪", "🧁"]],
    "bottle_sort": [0, 1, 2, 3],  # renk paleti numaraları (bottle_sort.js)
}
for _n, _sp in EXTERNAL.items():           # eklenti modüllerin hook'ları
    HOOKS[_n] = list(_sp.hooks) or ["Tap to play!", "Can you win?", "Give it a try!"]
DIFFICULTY_SCALES = [0.7, 1.0, 1.3]  # <1 daha kolay (yavaş), >1 daha zor
AXES = ["palette", "cta", "hook", "emojis", "difficulty", "style", "scene", "character", "audio", "tutorial"]
MODES = ["major", "minor", "dorian", "lydian", "phrygian", "harmonic_minor", "major_pent", "minor_pent", "blues"]
VOICES = ["pluck", "bell", "sine", "triangle", "square", "saw"]
GROOVES = ["straight", "swing", "syncopated", "sparse", "driving"]
PROGS = [[0, 3, 4, 2], [0, 5, 3, 4], [0, 4, 5, 3], [5, 3, 0, 4], [0, 2, 3, 4], [0, 3, 0, 4]]


def random_music(rng: random.Random) -> dict:
    """Varyasyon için sıfırdan üretilmiş müzik tarifi."""
    tempo = rng.randrange(70, 150, 5)
    mode = rng.choice(MODES)
    groove = rng.choice(GROOVES)
    mood = f"{'fast' if tempo >= 118 else 'slow' if tempo <= 88 else 'mid'} {mode.replace('_', ' ')} {groove}"
    return {"mood": mood[:40], "tempo": tempo, "mode": mode, "root": rng.randrange(12), "lead": rng.choice(VOICES), "bass": rng.choice(["triangle", "sine", "square", "saw"]),
            "groove": groove, "melody_density": round(rng.uniform(0.3, 0.9), 2), "drums": round(rng.uniform(0.0, 1.0), 2), "progression": list(rng.choice(PROGS))}
SFXS = ["arcade", "soft", "retro", "bubble"]


def _apply(cfg: dict, axis: str, rng: random.Random) -> None:
    m = cfg["module"]
    ext = EXTERNAL.get(m)
    if ext and ext.variation and ext.variation(cfg, axis, rng):
        return                                   # eklenti ekseni kendisi uyguladı
    if axis == "palette":
        cfg["theme"] = copy.deepcopy(rng.choice(PALETTES))
    elif axis == "cta":
        cfg["texts"]["cta"] = rng.choice(CTA_TEXTS)
    elif axis == "character":
        cfg["character"] = rng.choice([x for x in ["none", "blob", "cat", "bear", "fox", "robot", "alien", "knight"] if x != cfg.get("character", "none")])
    elif axis == "audio":           # fon müziği ve ses efekti seti birlikte değişir (sound=False ise eksen devre dışı: make_variants)
        cfg["music"] = random_music(rng)
        cfg["sfx"] = rng.choice([x for x in SFXS if x != cfg.get("sfx", "arcade")])
    elif axis == "tutorial":          # öğretici el A/B: açık (farklı gecikme) ya da kapalı
        j = cfg.setdefault("juice", {})
        cur = (j.get("hand", True), j.get("hand_delay_ms", 1400))
        opts = [(True, 800), (True, 1400), (True, 2600), (False, 1400)]
        j.update(dict(zip(("hand", "hand_delay_ms"), rng.choice([o for o in opts if o != cur]))))
    elif axis == "scene":
        cfg["scene"] = rng.choice([x for x in ["candy", "space", "forest", "ocean", "desert", "castle", "city"] if x != cfg.get("scene")])
    elif axis == "style":
        cfg["style"] = "chunky" if cfg.get("style", "polished") == "polished" else "polished"
    elif axis == "hook":
        cfg["texts"]["hook"] = rng.choice(HOOKS[m])
    elif axis == "emojis":
        if m not in EMOJI_SETS:
            return
        pick = rng.choice(EMOJI_SETS[m])
        if m == "catch":
            cfg["params"].update(good=list(pick[0]), bad=list(pick[1]), basket=pick[2])
        elif m == "sort":
            cfg["params"].update(a_label=pick[0], a_emojis=list(pick[1]), b_label=pick[2], b_emojis=list(pick[3]))
        elif m == "runner":
            cfg["params"].update(player=pick[0], obstacles=list(pick[1]))
        elif m == "bottle_sort":
            cfg["params"]["scheme"] = pick
        else:
            cfg["params"]["emojis"] = list(pick)
    elif axis == "difficulty":
        if ext:
            return
        s = rng.choice(DIFFICULTY_SCALES)
        if m == "memory":
            cfg["params"]["pairs"] = min(len(cfg["params"]["emojis"]), max(3, round(cfg["params"]["pairs"] * s)))
            cfg["params"]["flip_back_ms"] = min(1500, max(500, round(cfg["params"]["flip_back_ms"] / s)))
            return
        if m == "sort":
            cfg["params"]["count"] = min(10, max(4, round(cfg["params"]["count"] * s)))
            return
        if m == "drag_drop":
            cfg["params"]["count"] = min(len(set(cfg["params"]["emojis"])), 5, max(2, round(cfg["params"]["count"] * s)))
            return
        if m == "bottle_sort":
            pr = cfg["params"]
            pr["colors"] = min(5, max(3, round(pr["colors"] * s)))
            pr["empty"] = 2 if s < 1 else (1 if s > 1 else pr["empty"])
            return
        if m == "match3":
            pr = cfg["params"]
            pr["moves"] = min(20, max(5, round(pr["moves"] / s)))
            pr["goal"] = min(pr["goal"], pr["moves"] * 30)
            pr["ice"] = min(12, pr["moves"] * 2, round(pr.get("ice", 0) * s))
            return
        if m == "runner":
            need = max(800, cfg["params"]["jump_ms"] + 200)
            for k in cfg["difficulty"]:
                k["cross_ms"] = min(4000, max(1200, round(k["cross_ms"] / s)))
                k["spawn_ms"] = min(2500, max(need, round(k["spawn_ms"] / s)))
            return
        for k in cfg["difficulty"]:
            k["spawn_ms"] = min(2000, max(300 if m == "tap_score" else 400, round(k["spawn_ms"] / s)))
            if m == "tap_score":
                k["lifetime_ms"] = min(4000, max(700, round(k["lifetime_ms"] / s)))
                k["size_vmin"] = min(24, max(11, round(k["size_vmin"] / (s ** 0.5))))
            else:
                k["fall_ms"] = min(5000, max(1200, round(k["fall_ms"] / s)))


def _flatten(d, prefix=""):
    out = {}
    if isinstance(d, dict):
        for k, v in d.items():
            out.update(_flatten(v, f"{prefix}{k}."))
    elif isinstance(d, list) and d and isinstance(d[0], dict):
        for i, v in enumerate(d):
            out.update(_flatten(v, f"{prefix}{i}."))
    else:
        out[prefix[:-1]] = d
    return out


def diff(base: dict, other: dict) -> dict:
    a, b = _flatten(base), _flatten(other)
    return {k: [a.get(k), b.get(k)] for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)}


def make_variants(base: dict, n: int, seed: int = 0, brand_rules: list[str] | None = None, lock: set[str] | None = None) -> list[dict]:
    """[{id, axes, diff, config}]. Tabanın kendisi 'v00' olarak ilk sırada gelir; n toplam sayıdır (≤15)."""
    if not 1 <= n <= MAX_VARIANTS:
        raise ValueError(f"varyant sayısı 1..{MAX_VARIANTS} olmalı: {n}")
    cfg0, err = validate_config(base, brand_rules)
    if err:
        raise ValueError(f"ana config geçersiz: {err}")
    rng = random.Random(seed)
    out, seen = [{"id": "v00", "axes": [], "diff": {}, "config": copy.deepcopy(base)}], {json.dumps(base, sort_keys=True)}
    tries = 0
    while len(out) < n and tries < 500:
        tries += 1
        free = [a for a in AXES if a not in (lock or set()) and not (a == "audio" and base.get("sound") is False)]
        axes = rng.sample(free, min(len(free), rng.choice([1, 1, 2, 3])))
        cand = copy.deepcopy(base)
        for ax in axes:
            _apply(cand, ax, rng)
        key = json.dumps(cand, sort_keys=True)
        if key in seen or validate_config(cand, brand_rules)[0] is None:
            continue
        seen.add(key)
        out.append({"id": f"v{len(out):02d}", "axes": sorted(axes), "diff": diff(base, cand), "config": cand})
    return out

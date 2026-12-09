"""Derives variants from the main config with a JSON diff (no LLM, deterministic). At most 15 variants per brief."""
from __future__ import annotations

import copy
import json
import random

from .config import EXTERNAL, validate_config

MAX_VARIANTS = 15

PALETTES = [  # all pass the schema's contrast rules (verified in test)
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
    "bottle_sort": [0, 1, 2, 3],  # color palette numbers (bottle_sort.js)
}
for _n, _sp in EXTERNAL.items():           # plugin modules' hooks
    HOOKS[_n] = list(_sp.hooks) or ["Tap to play!", "Can you win?", "Give it a try!"]
DIFFICULTY_SCALES = [0.7, 1.0, 1.3]  # <1 is easier (slow), >1 is harder

# Multilingual variant texts (only cta and hook axes). If no translation for the language/module pair, that axis remains unchanged (we do not mix English sentences into foreign language ads).
# Limit: in-game system texts ("Nice!", "Out of moves!" etc.) remain English in templates; only title/hook/win/cta texts are localized.
I18N = {
    "tr": {"cta": ["ÜCRETSİZ OYNA", "ŞİMDİ OYNA", "ÜCRETSİZ YÜKLE", "HEMEN DENE", "EĞLENCEYE KATIL"],
           "hooks": {"tap_score": ["Yıldızlara hızlıca dokun!", "12'yi geçebilir misin?", "Çabuk! Kaçırma!", "Dokun ve patlat!", "Ne kadar hızlısın?"],
                     "memory": ["Tüm çiftleri bul!", "Hafızanı sına!", "Hepsini eşleştirebilir misin?", "Çevir ve eşleştir!", "Sadece %1'i bitirebiliyor!"],
                     "catch": ["Yıldızları yakalamak için kaydır!", "Hepsini yakala!", "Bombalardan kaçın!", "Sürükleyerek hareket et!", "Kaç tane yakalayabilirsin?"],
                     "sort": ["Bir nesneye, sonra kutusuna dokun!", "Hepsini ayır!", "Hızlıca ayırabilir misin?", "Her şeyi yerine koy!", "Kolay mı? Dene!"],
                     "runner": ["Zıplamak için dokun!", "Engellere çarpma!", "Ne kadar koşabilirsin?", "Her şeyin üstünden zıpla!", "Hızlı olduğunu mu sanıyorsun?"],
                     "drag_drop": ["Her parçayı yerine sürükle!", "Hepsini eşleştir!", "Hepsini yerleştirebilir misin?", "Sürükle ve bırak!", "Her biri nereye ait, bul!"],
                     "match3": ["3'lü eşleştirmek için kaydır!", "3 veya daha fazlasını eşleştir!", "Tahtayı temizleyebilir misin?", "Tatlı kombolar yap!", "Sadece birkaç hamle kaldı!"],
                     "bottle_sort": ["Renkleri ayır!", "Bir tüpe, sonra dökeceğin yere dokun!", "Hepsini ayırabilir misin?", "Her tüpte tek renk!", "Dök ve ayır!"]}},
    "es": {"cta": ["JUEGA GRATIS", "JUEGA YA", "INSTALA GRATIS", "PRUÉBALO YA", "¡ÚNETE YA!"],
           "hooks": {"tap_score": ["¡Toca las estrellas rápido!", "¿Puedes superar 12?", "¡Rápido! ¡No las pierdas!", "¡Toca para reventar!", "¿Qué tan rápido eres?"],
                     "memory": ["¡Encuentra todas las parejas!", "¡Pon a prueba tu memoria!", "¿Puedes emparejarlas todas?", "¡Voltea y empareja!", "¡Solo el 1% lo termina!"],
                     "catch": ["¡Desliza para atrapar estrellas!", "¡Atrápalas todas!", "¡Evita las bombas!", "¡Arrastra para moverte!", "¿Cuántas puedes atrapar?"],
                     "sort": ["¡Toca un objeto y luego su caja!", "¡Ordénalos todos!", "¿Puedes ordenarlos rápido?", "¡Pon cada uno en su lugar!", "¿Fácil? ¡Pruébalo!"],
                     "runner": ["¡Toca para saltar!", "¡No choques con los obstáculos!", "¿Hasta dónde puedes correr?", "¡Salta sobre todo!", "¿Crees que eres rápido?"],
                     "drag_drop": ["¡Arrastra cada pieza a su lugar!", "¡Empareja todo!", "¿Puedes colocarlas todas?", "¡Arrastra y suelta!", "¡Encuentra dónde va cada una!"],
                     "match3": ["¡Cambia para unir 3!", "¡Une 3 o más!", "¿Puedes limpiar el tablero?", "¡Haz combos dulces!", "¡Quedan pocos movimientos!"],
                     "bottle_sort": ["¡Ordena los colores!", "¡Toca un tubo y luego dónde verter!", "¿Puedes ordenarlos todos?", "¡Un color por tubo!", "¡Vierte para ordenar!"]}},
    "de": {"cta": ["KOSTENLOS SPIELEN", "JETZT SPIELEN", "KOSTENLOS LADEN", "JETZT TESTEN", "MACH MIT!"],
           "hooks": {"tap_score": ["Tippe schnell auf die Sterne!", "Schaffst du mehr als 12?", "Schnell! Verpass keinen!", "Tippen und platzen lassen!", "Wie schnell bist du?"],
                     "memory": ["Finde alle Paare!", "Teste dein Gedächtnis!", "Kannst du alle verbinden?", "Aufdecken und finden!", "Nur 1 % schaffen das!"],
                     "catch": ["Wische, um Sterne zu fangen!", "Fang sie alle!", "Weiche den Bomben aus!", "Ziehen zum Bewegen!", "Wie viele fängst du?"],
                     "sort": ["Tippe ein Objekt, dann seine Kiste!", "Sortiere alles!", "Schaffst du es schnell?", "Jedes an seinen Platz!", "Einfach? Probier's aus!"],
                     "runner": ["Tippe zum Springen!", "Weiche den Hindernissen aus!", "Wie weit kommst du?", "Spring über alles!", "Du bist schnell? Beweis es!"],
                     "drag_drop": ["Zieh jedes Teil an seinen Platz!", "Ordne alles zu!", "Schaffst du sie alle?", "Ziehen und ablegen!", "Finde den richtigen Platz!"],
                     "match3": ["Tausche für 3 Gleiche!", "Verbinde 3 oder mehr!", "Kannst du das Feld leeren?", "Süße Kombos erzeugen!", "Nur noch wenige Züge!"],
                     "bottle_sort": ["Sortiere die Farben!", "Tippe ein Röhrchen, dann das Ziel!", "Schaffst du alle?", "Eine Farbe pro Röhrchen!", "Gießen und sortieren!"]}},
}
LANGUAGES = ["en", *I18N]


def _ctas(lang: str) -> list[str]:
    return I18N[lang]["cta"] if lang in I18N else CTA_TEXTS


def _hooks(m: str, lang: str):
    """Hook list for module and language; None if no translation (axis does not change)."""
    if lang == "en":
        return HOOKS[m]
    return I18N.get(lang, {}).get("hooks", {}).get(m)

AXES = ["palette", "cta", "hook", "emojis", "difficulty", "style", "scene", "character", "audio", "tutorial"]
MODES = ["major", "minor", "dorian", "lydian", "phrygian", "harmonic_minor", "major_pent", "minor_pent", "blues"]
VOICES = ["pluck", "bell", "sine", "triangle", "square", "saw"]
GROOVES = ["straight", "swing", "syncopated", "sparse", "driving"]
PROGS = [[0, 3, 4, 2], [0, 5, 3, 4], [0, 4, 5, 3], [5, 3, 0, 4], [0, 2, 3, 4], [0, 3, 0, 4]]


def random_music(rng: random.Random) -> dict:
    """Music recipe generated from scratch for variation."""
    tempo = rng.randrange(70, 150, 5)
    mode = rng.choice(MODES)
    groove = rng.choice(GROOVES)
    mood = f"{'fast' if tempo >= 118 else 'slow' if tempo <= 88 else 'mid'} {mode.replace('_', ' ')} {groove}"
    return {"mood": mood[:40], "tempo": tempo, "mode": mode, "root": rng.randrange(12), "lead": rng.choice(VOICES), "bass": rng.choice(["triangle", "sine", "square", "saw"]),
            "groove": groove, "melody_density": round(rng.uniform(0.3, 0.9), 2), "drums": round(rng.uniform(0.0, 1.0), 2), "progression": list(rng.choice(PROGS))}
SFXS = ["arcade", "soft", "retro", "bubble"]


def _apply(cfg: dict, axis: str, rng: random.Random, lang: str = "en") -> None:
    """Language is explicitly a parameter: previously it was module-global state and had race conditions between threads (server is multi-threaded)."""
    m = cfg["module"]
    ext = EXTERNAL.get(m)
    if ext and ext.variation and ext.variation(cfg, axis, rng):
        return                                   # plugin axis applied itself
    if axis == "palette":
        cfg["theme"] = copy.deepcopy(rng.choice(PALETTES))
    elif axis == "cta":
        cfg["texts"]["cta"] = rng.choice(_ctas(lang))
    elif axis == "character":
        cfg["character"] = rng.choice([x for x in ["none", "blob", "cat", "bear", "fox", "robot", "alien", "knight"] if x != cfg.get("character", "none")])
    elif axis == "audio":           # background music and sound effect set change together (if sound=False, axis is disabled: make_variants)
        cfg["music"] = random_music(rng)
        cfg["sfx"] = rng.choice([x for x in SFXS if x != cfg.get("sfx", "arcade")])
    elif axis == "tutorial":          # tutorial hand A/B: on (different delay) or off
        j = cfg.setdefault("juice", {})
        cur = (j.get("hand", True), j.get("hand_delay_ms", 1400))
        opts = [(True, 800), (True, 1400), (True, 2600), (False, 1400)]
        j.update(dict(zip(("hand", "hand_delay_ms"), rng.choice([o for o in opts if o != cur]))))
    elif axis == "scene":
        cfg["scene"] = rng.choice([x for x in ["candy", "space", "forest", "ocean", "desert", "castle", "city"] if x != cfg.get("scene")])
    elif axis == "style":
        cfg["style"] = "chunky" if cfg.get("style", "polished") == "polished" else "polished"
    elif axis == "hook":
        hooks = _hooks(m, lang)
        if hooks:
            cfg["texts"]["hook"] = rng.choice(hooks)
    elif axis == "emojis":
        if m not in EMOJI_SETS or (m == "sort" and lang != "en"):      # sort box labels in English: do not mix with foreign language ads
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
            if pr.get("pours"):
                pr["pours"] = min(30, max(3, round(pr["pours"] * s)))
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


def make_variants(base: dict, n: int, seed: int = 0, brand_rules: list[str] | None = None, lock: set[str] | None = None, language: str = "en") -> list[dict]:
    """[{id, axes, diff, config}]. The base itself comes first as 'v00'; n is the total count (≤15)."""
    if not 1 <= n <= MAX_VARIANTS:
        raise ValueError(f"varyant sayısı 1..{MAX_VARIANTS} olmalı: {n}")
    cfg0, err = validate_config(base, brand_rules)
    if err:
        raise ValueError(f"ana config geçersiz: {err}")
    lang = language if language in LANGUAGES else "en"
    rng = random.Random(seed)
    out, seen = [{"id": "v00", "axes": [], "diff": {}, "config": copy.deepcopy(base)}], {json.dumps(base, sort_keys=True)}
    tries = 0
    while len(out) < n and tries < 500:
        tries += 1
        free = [a for a in AXES if a not in (lock or set()) and not (a == "audio" and base.get("sound") is False)]
        axes = rng.sample(free, min(len(free), rng.choice([1, 1, 2, 3])))
        cand = copy.deepcopy(base)
        for ax in axes:
            _apply(cand, ax, rng, lang)
        key = json.dumps(cand, sort_keys=True)
        if key in seen or validate_config(cand, brand_rules)[0] is None:
            continue
        seen.add(key)
        out.append({"id": f"v{len(out):02d}", "axes": sorted(axes), "diff": diff(base, cand), "config": cand})
    return out

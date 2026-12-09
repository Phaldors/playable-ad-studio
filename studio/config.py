"""Playable config schema (Pydantic) and pre-render rules.

The orchestrator (LLM) produces JSON that matches this schema; an invalid config is not rendered and the reasons are fed back."""
from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator

ModuleName = str  # built-in + studio/ext_modules/ plugins; validity checked in AdConfig validation (IMPLEMENTED)
FontName = Literal["rounded", "chunky", "fantasy", "scifi", "comic"]  # embedded OFL fonts (studio/assets/fonts); rounded=Fredoka, chunky=Lilita One, fantasy=Cinzel, scifi=Orbitron, comic=Bangers
SceneName = Literal["none", "candy", "space", "forest", "ocean", "desert", "castle", "city"]  # background scene (studio/modules/scenes.js); none = soft light floor
MusicMode = Literal["major", "minor", "dorian", "lydian", "phrygian", "harmonic_minor", "major_pent", "minor_pent", "blues"]
MusicVoice = Literal["pluck", "bell", "sine", "triangle", "square", "saw"]
MusicGroove = Literal["straight", "swing", "syncopated", "sparse", "driving"]


class MusicSpec(BaseModel):
    """Recipe for generated background music (no ready track): engine synthesizes while playing; same recipe + seed = same music."""
    mood: str = Field(max_length=40, default="")                 # short free tag (e.g. "calm ocean"); for human reading only
    tempo: int = Field(ge=60, le=160, default=110)                # BPM
    mode: MusicMode = "major_pent"
    root: int = Field(ge=0, le=11, default=0)                     # root note (semitones, C=0)
    lead: MusicVoice = "triangle"                                 # melody voice
    bass: Literal["triangle", "sine", "square", "saw"] = "triangle"
    groove: MusicGroove = "straight"                              # rhythm pattern
    melody_density: float = Field(ge=0.0, le=1.0, default=0.6)    # frequency of melody notes
    drums: float = Field(ge=0.0, le=1.0, default=0.5)             # drum energy (0 = no drums)
    progression: list[int] = Field(default_factory=lambda: [0, 3, 4, 2], min_length=4, max_length=4)   # chord degrees for 4 bars (0-6)

    @field_validator("progression")
    @classmethod
    def _prog(cls, v):
        if any(d < 0 or d > 6 for d in v):
            raise ValueError("progression degrees must be 0-6")
        return v


MusicName = Literal["auto", "pack", "off", "royal_harp", "cozy_ukulele", "dungeon_tension", "arcade_rush"] | MusicSpec   # auto = generated from scene and seed; pack = music in asset pack; off = no music; ready theme presets or explicit recipe
DecorName = Literal["full", "minimal"]   # background decorations: minimal = no sun/moon/planet/cloud/bubble
SfxName = Literal["arcade", "soft", "retro", "bubble"]   # sound effect set (studio/modules/sound.js)
CharacterName = Literal["none", "blob", "cat", "bear", "fox", "robot", "alien", "knight", "pack"]  # pack = character visuals in the artist pack (player/basket art in Runner and Catch; no longer offered as a mascot)  # original mascot (studio/modules/characters.js)
StyleName = Literal["polished", "chunky", "jelly"]  # visual language: polished = rich/bright jewel, chunky = thick outlines/bold (styles described with words, no company IP used)
IMPLEMENTED = {"tap_score", "memory", "catch", "sort", "runner", "drag_drop", "match3", "bottle_sort"}  # modules that pass the gates; add here when new ones are added

HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
MIN_TEXT_CONTRAST = 4.5  # CTA text / CTA background
MIN_CTA_BG_CONTRAST = 3.0  # CTA background / page background (the gates' strict 3:1 view)
MIN_TARGET_VMIN = 11  # ~43 px @ 390 px: finger-tappable lower limit
MIN_LIFETIME_MS = 700


def _lin(v: int) -> float:
    v /= 255
    return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4


def luminance(hex_color: str) -> float:
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def contrast(a: str, b: str) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


class Theme(BaseModel):
    bg: str
    fg: str  # text
    accent: str  # targets
    cta_bg: str
    cta_fg: str

    @field_validator("*")
    @classmethod
    def _hex(cls, v):
        if not HEX.match(v):
            raise ValueError(f"color must be '#rrggbb': {v!r}")
        return v.lower()

    @model_validator(mode="after")
    def _contrast(self):
        c1 = contrast(self.cta_fg, self.cta_bg)
        if c1 < MIN_TEXT_CONTRAST:
            raise ValueError(f"CTA text/background contrast {c1:.2f} < {MIN_TEXT_CONTRAST}")
        c2 = contrast(self.cta_bg, self.bg)
        if c2 < MIN_CTA_BG_CONTRAST:
            raise ValueError(f"CTA background/page contrast {c2:.2f} < {MIN_CTA_BG_CONTRAST}")
        c3 = contrast(self.fg, self.bg)
        if c3 < MIN_TEXT_CONTRAST:
            raise ValueError(f"text/page contrast {c3:.2f} < {MIN_TEXT_CONTRAST}")
        return self


class Texts(BaseModel):
    title: str = Field(min_length=1, max_length=40)
    hook: str = Field(min_length=1, max_length=60)
    win: str = Field(min_length=1, max_length=40)
    cta: str = Field(min_length=1, max_length=20)


def _check_emojis(v):
    from .icons import SUPPORTED, norm
    for e in v:
        if not e or len(e) > 8 or re.search(r"[A-Za-z0-9]", e):
            raise ValueError(f"an emoji is expected (no letters or digits, <= 8 characters): {e!r}")
        if norm(e) not in SUPPORTED:
            raise ValueError(f"emoji {e!r} is not in the drawn icon set; choose only from: {' '.join(SUPPORTED)}")
    return v


class Keyframe(BaseModel):  # tap_score
    t: int = Field(ge=0, le=30)  # seconds after first touch
    spawn_ms: int = Field(ge=300, le=2000)
    lifetime_ms: int = Field(ge=MIN_LIFETIME_MS, le=4000)
    size_vmin: int = Field(ge=MIN_TARGET_VMIN, le=24)


class CatchKeyframe(BaseModel):
    t: int = Field(ge=0, le=30)
    spawn_ms: int = Field(ge=400, le=2000)
    fall_ms: int = Field(ge=1200, le=5000)  # time to fall through the field: under 1.2 s is too fast for a person
    bad_pct: int = Field(ge=0, le=40)  # bad object percentage
    size_vmin: int = Field(ge=8, le=20)


class TapScoreParams(BaseModel):
    goal: int = Field(ge=5, le=50)
    emojis: list[str] = Field(min_length=1, max_length=6)
    bombs: int = Field(default=0, ge=0, le=35)      # bomb target percentage: touching loses health
    bomb: str = "💣"
    golden: int = Field(default=0, ge=0, le=20)     # gold target percentage: +3 points, short-lived
    drift: int = Field(default=0, ge=0, le=30)      # target drift speed (vmin/s); 0 = stationary
    lives: int = Field(default=3, ge=1, le=5)       # only meaningful if there are bombs
    _e = field_validator("emojis")(lambda cls, v: _check_emojis(v))
    _b = field_validator("bomb")(lambda cls, v: _check_emojis([v])[0])


class MemoryParams(BaseModel):
    pairs: int = Field(ge=3, le=8)
    flip_back_ms: int = Field(ge=500, le=1500)
    emojis: list[str] = Field(min_length=3, max_length=8)
    moves: int = Field(default=0, ge=0, le=40)       # 0 = unlimited; otherwise each card flip is 1 move, loss when finished
    peek_ms: int = Field(default=0, ge=0, le=3000)   # cards stay open for a short time at the start of the game
    _e = field_validator("emojis")(lambda cls, v: _check_emojis(v))

    @model_validator(mode="after")
    def _enough(self):
        if len(self.emojis) < self.pairs:
            raise ValueError(f"emojis ({len(self.emojis)}) must have at least pairs ({self.pairs}) entries")
        if self.moves and self.moves < self.pairs + 2:
            raise ValueError(f"moves ({self.moves}) must allow a win: moves >= pairs + 2 = {self.pairs + 2}")
        return self


class CatchParams(BaseModel):
    goal: int = Field(ge=5, le=40)
    good: list[str] = Field(min_length=1, max_length=4)
    bad: list[str] = Field(min_length=1, max_length=2)
    basket: str
    basket_vmin: int = Field(ge=14, le=36)
    lives: int = Field(default=0, ge=0, le=5)       # >0: bad object takes health (does not reduce score); loss when health ends. 0: old behavior (-1 score)
    golden: int = Field(default=0, ge=0, le=20)     # gold star percentage: +3 points, falls faster
    _g = field_validator("good", "bad")(lambda cls, v: _check_emojis(v))
    _b = field_validator("basket")(lambda cls, v: _check_emojis([v])[0])

RUNNER_MIN_TOLERANCE_MS = 100


def runner_jump_tolerance_ms(jump_ms: int, size_vmin: float, cross_ms: int, max_size_vmin: float) -> float:
    """Mirror of runner.js physics (2026-11-05): time the jump stays above the obstacle minus the collision window, worst case (narrow/portrait screen).
    Jump height H = max(2.2 * largest obstacle, 1.6 * player) ; collision box is middle 60% of obstacle and player ; player 12 vmin ; portrait field width 100 vmin.
    Result: total window (ms) in which the player can time the jump.
"""
    import math
    h = max(max_size_vmin * 2.2, 12 * 1.6)
    air = (jump_ms / 1000) * math.sqrt(max(0.0, 1 - 0.6 * size_vmin / h))
    window = 0.6 * (12 + size_vmin) / ((100 + size_vmin) / (cross_ms / 1000))
    return (air - window) * 1000



class BottleSortParams(BaseModel):
    """Bottle/tube sorting puzzle (magic sort / water sort style). Colors come from module's fixed palettes (scheme), LLM does not select colors:
    layer distinguishability and visibility against background is guaranteed in template. Solvability is guaranteed in JS via seed-based generation + solver."""
    colors: int = Field(ge=3, le=5)      # different number of colors = number of full tubes
    capacity: int = Field(ge=3, le=4)    # layer per tube
    empty: int = Field(ge=1, le=2)       # empty tube at start (few empty tubes = harder)
    scheme: int = Field(ge=0, le=3)      # color palette (same order as bottle_sort.js)
    liquid: int = Field(default=0, ge=0, le=1)      # 0 = package liquid pictures (if any), 1 = calm drawn liquid
    pours: int = Field(default=0, ge=0, le=30)   # 0 = the whole puzzle; N = start almost sorted, N pours from the end (short ad)
    intro: int = Field(default=0, ge=0, le=1)    # 1 = the ad plays one pour by itself first


class RunnerKeyframe(BaseModel):
    t: int = Field(ge=0, le=30)
    cross_ms: int = Field(ge=1200, le=4000)  # time for obstacle to cross the screen
    spawn_ms: int = Field(ge=800, le=2500)
    size_vmin: int = Field(ge=8, le=14)


class SortParams(BaseModel):
    count: int = Field(ge=4, le=10)
    a_label: str = Field(min_length=1, max_length=10)
    a_emojis: list[str] = Field(min_length=1, max_length=4)
    b_label: str = Field(min_length=1, max_length=10)
    b_emojis: list[str] = Field(min_length=1, max_length=4)
    lives: int = Field(default=0, ge=0, le=5)        # >0: wrong box takes health, loss when ends (0: free)
    timer: int = Field(default=0, ge=0, le=60)       # seconds; starts on first touch, loss when finished
    _a = field_validator("a_emojis", "b_emojis")(lambda cls, v: _check_emojis(v))

    @model_validator(mode="after")
    def _disjoint(self):
        if set(self.a_emojis) & set(self.b_emojis):
            raise ValueError("a_emojis and b_emojis must not share any emoji (the split would be ambiguous)")
        return self


class DragDropParams(BaseModel):
    count: int = Field(ge=2, le=5)
    emojis: list[str] = Field(min_length=2, max_length=8)
    timer: int = Field(default=0, ge=0, le=60)      # seconds; 0 = indefinite. starts when first piece is touched, wrong release -2 sec, loss when finished
    moving: int = Field(default=0, ge=0, le=10)     # horizontal oscillation intensity of slots (0 = fixed)
    decoys: int = Field(default=0, ge=0, le=3)      # number of extra pieces that do not fit any slot
    _e = field_validator("emojis")(lambda cls, v: _check_emojis(v))

    @model_validator(mode="after")
    def _enough(self):
        if len(set(self.emojis)) < self.count + self.decoys:
            raise ValueError(f"the number of distinct emojis ({len(set(self.emojis))}) must be at least count + decoys ({self.count + self.decoys})")
        return self


class RunnerParams(BaseModel):
    goal: int = Field(ge=5, le=30)
    player: str
    obstacles: list[str] = Field(min_length=1, max_length=3)
    jump_ms: int = Field(ge=500, le=900)
    coins: int = Field(default=0, ge=0, le=60)        # percentage of gold appearing above obstacle: collected with correct jump (+1)
    flyers: int = Field(default=0, ge=0, le=40)       # flying obstacle percentage: valid when on ground, hits when in air (jump!)
    flyer: str = "🚁"
    double_jump: bool = False                         # second touch in mid-air = second jump
    _p = field_validator("player")(lambda cls, v: _check_emojis([v])[0])
    _o = field_validator("obstacles")(lambda cls, v: _check_emojis(v))
    _f = field_validator("flyer")(lambda cls, v: _check_emojis([v])[0])


class Match3Params(BaseModel):
    kinds: list[str] = Field(min_length=3, max_length=5)
    moves: int = Field(ge=5, le=20)
    goal: int = Field(ge=90, le=600)
    ice: int = Field(default=0, ge=0, le=12)        # number of icy cells: game cannot be won until all are broken
    size: int = Field(default=5, ge=5, le=6)        # grid size (5x5 or 6x6)
    crates: int = Field(default=0, ge=0, le=8)      # double-layered wooden chest obstacle (breaks in 2 hits)
    boosters: bool = True                           # 4-tuple = row/column, 5-tuple = color bomb, L/T = 3x3 bomb
    intro: int = Field(default=0, ge=0, le=1)       # 1 = the ad plays the first match itself (no move used)
    _k = field_validator("kinds")(lambda cls, v: _check_emojis(v))

    @model_validator(mode="after")
    def _winnable(self):
        if len(set(self.kinds)) != len(self.kinds):
            raise ValueError("kinds must not repeat")
        if self.goal > self.moves * 30:
            raise ValueError(f"goal ({self.goal}) must be reachable at >= 3 tiles per move (30 points): goal <= moves*30 = {self.moves * 30}")
        if self.ice > self.moves * 2:
            raise ValueError(f"ice ({self.ice}) must be breakable in the available moves: ice <= moves*2 = {self.moves * 2}")
        if self.crates > self.moves:
            raise ValueError(f"crates ({self.crates}) must be breakable in the available moves: crates <= moves = {self.moves}")
        return self


MODULES = {  # module -> (params class, key frame class | None)
    "tap_score": (TapScoreParams, Keyframe),
    "memory": (MemoryParams, None),
    "catch": (CatchParams, CatchKeyframe),
    "sort": (SortParams, None),
    "runner": (RunnerParams, RunnerKeyframe),
    "drag_drop": (DragDropParams, None),
    "match3": (Match3Params, None),
    "bottle_sort": (BottleSortParams, None),
}


def _msgs(prefix, e: ValidationError):
    return "; ".join(f"{prefix}{'.'.join(str(p) for p in err['loc'])}: {err['msg']}" for err in e.errors())


class JuiceSpec(BaseModel):
    """Common "feel" layer (studio/modules/juice.js): tutorial hand, combo/praise, rising pitch."""
    hand: bool = True                                           # tutorial hand (shows correct move)
    hand_delay_ms: int = Field(ge=600, le=4000, default=1400)   # hand visibility delay before first touch
    combo: bool = True                                          # combo counter + rising pitch on consecutive success
    combo_window_ms: int = Field(ge=1000, le=5000, default=2200)
    praise: bool = True                                         # "Nice!/Great!/Awesome!" texts
    impact: bool = True                                         # combo>=4: screen shake + edge glow; "Almost there!" at 80% of target
    stars: bool = True                                          # 3 stars on CTA when winning
    rewards: bool = True                                        # when score increases, coin counter (+10) and halfway "Halfway!"
    endcard: bool = True                                        # game icon + name on end screen (if logo exists in artist pack, show that, this card does not appear)
    haptics: bool = True                                        # vibration (navigator.vibrate): score, combo hit, win/loss


class AdConfig(BaseModel):
    module: ModuleName
    store_url: str = ""                                          # store address (placeholder if empty; CTA opens this with mraid.open). studio/sdk.py check_store_url
    language: Literal["en", "tr", "es", "de"] = "en"            # language of in-game system texts (studio/modules/i18n.js); title/hook/win/cta are already in texts
    seed: int = Field(ge=0, lt=2**31)
    style: StyleName = "polished"
    font: FontName = "rounded"
    scene: SceneName = "none"
    character: CharacterName = "none"
    asset_pack: str = ""   # artist asset pack id (assets/<id>/); empty = built-in emoji/drawing
    asset_sha: str = ""    # package summary at generation: if package changes later, G17 catches it
    sound: bool = True  # synthesized sound effects (Web Audio); false = completely silent
    music: MusicName = "auto"
    sfx: SfxName = "arcade"
    decor: DecorName = "full"
    juice: JuiceSpec = Field(default_factory=JuiceSpec)
    theme: Theme
    texts: Texts
    params: dict
    difficulty: list[dict] = Field(default_factory=list, max_length=6)

    @field_validator("store_url")
    @classmethod
    def _store(cls, v):
        from .sdk import check_store_url
        return check_store_url(v)

    @model_validator(mode="after")
    def _rules(self):
        if self.module not in IMPLEMENTED:
            raise ValueError(f"module not implemented yet: {self.module} (available: {sorted(IMPLEMENTED)})")
        P, K = MODULES[self.module]
        try:
            self.params = P.model_validate(self.params).model_dump()
        except ValidationError as e:
            raise ValueError(_msgs("params.", e)) from None
        ext = EXTERNAL.get(self.module)
        if ext and ext.validate:
            ext.validate(self.params, self.difficulty)
        if K is None:
            if self.difficulty:
                raise ValueError(f"{self.module} does not use difficulty keyframes (difficulty must be empty)")
            return self
        if not self.difficulty:
            raise ValueError(f"{self.module} requires at least 1 difficulty keyframe")
        kfs = []
        for i, raw in enumerate(self.difficulty):
            try:
                kfs.append(K.model_validate(raw).model_dump())
            except ValidationError as e:
                raise ValueError(_msgs(f"difficulty.{i}.", e)) from None
        ts = [k["t"] for k in kfs]
        if ts[0] != 0 or ts != sorted(set(ts)):
            raise ValueError("difficulty: the first keyframe must have t=0 and t must be strictly increasing")
        if self.module == "runner":
            need = self.params["jump_ms"] + 200
            for i, k in enumerate(kfs):
                if k["spawn_ms"] < need:
                    raise ValueError(f"difficulty.{i}.spawn_ms: the gap between obstacles ({k['spawn_ms']} ms) is below jump time + 200 ms = {need} ms, so the obstacles cannot be jumped")
            for i, k in enumerate(kfs):
                tol = runner_jump_tolerance_ms(self.params["jump_ms"], k["size_vmin"], k["cross_ms"], max(x["size_vmin"] for x in kfs))
                if tol < RUNNER_MIN_TOLERANCE_MS:
                    raise ValueError(f"difficulty.{i}: the safe jump window is {tol:.0f} ms, it must be at least {RUNNER_MIN_TOLERANCE_MS} ms "
                                     f"(the player needs this much timing tolerance): increase params.jump_ms or decrease size_vmin")
        self.difficulty = kfs
        return self


FONT_CHOICES = ["rounded", "chunky", "fantasy", "scifi", "comic"]
_CHARSETS = {}


def font_charset(name: str) -> set:
    """Code points covered by the embedded font (generated by scripts/build_fonts.py)."""
    if not _CHARSETS:
        import json
        from pathlib import Path
        _CHARSETS.update({k: set(v) for k, v in json.loads((Path(__file__).parent / "assets/fonts/charsets.json").read_text()).items()})
    return _CHARSETS[name]


def validate_config(raw: dict, brand_rules: list[str] | None = None) -> tuple[AdConfig | None, list[str]]:
    """(config, errors). Errors are short and fixable; fed back to the orchestrator."""
    try:
        cfg = AdConfig.model_validate(raw)
    except ValidationError as e:
        return None, [(f"{'.'.join(str(p) for p in err['loc'])}: " if err["loc"] else "") + err["msg"].removeprefix("Value error, ")
                      for err in e.errors()]
    errors = []
    if cfg.asset_pack:
        from . import assets as _assets
        try:
            sm = _assets.summary(cfg.asset_pack)
            if cfg.asset_sha and cfg.asset_sha != _assets.pack_sha(cfg.asset_pack):
                errors.append(f"asset_pack: pack '{cfg.asset_pack}' changed after the config was produced (content or tags); regenerate")
            if cfg.character == "pack" and not sm["images"].get("character"):
                errors.append("character 'pack' needs a 'character' image in the pack")
        except _assets.AssetError as e:
            errors.append(f"asset_pack: {e}")
    elif cfg.character == "pack":
        errors.append("character 'pack' can only be used when an asset_pack is selected")
    banned = [w.lower() for w in (brand_rules or [])]
    text = " ".join(cfg.texts.model_dump().values()).lower()
    for w in banned:
        if w and w in text:
            errors.append(f"texts: forbidden phrase '{w}'")
    missing = sorted({ch for ch in " ".join(cfg.texts.model_dump().values()) if ord(ch) >= 0x20 and ord(ch) not in font_charset(cfg.font)})
    if missing:
        ok = [f for f in FONT_CHOICES if not set(missing) - font_charset(f)]
        errors.append(f"texts: font '{cfg.font}' lacks the letters {''.join(missing)!r}; change the text or pick font {ok or 'a system fallback'} (fantasy and comic contain all Turkish letters)")
    return (None, errors) if errors else (cfg, [])


# ---- external module plugins (studio/registry.py, docs/ADDING_A_MODULE.md): loaded at the END of built-in tables
from . import registry as _registry  # noqa: E402

EXTERNAL = _registry.load_external(set(MODULES))
for _n, _s in EXTERNAL.items():
    MODULES[_n] = (_s.params, _s.keyframe)
    IMPLEMENTED.add(_n)


_EXT_SIG: tuple = ()


def reload_external() -> dict:
    """Plugin modules reload without restarting the server (new, changed, deleted). Does not touch built-in tables; dictionaries are updated in place, so
    every module connected via `from .config import EXTERNAL, MODULES` sees the new content. Faulty plugins are skipped and returned in `errors`."""
    global _EXT_SIG
    builtin = set(MODULES) - set(EXTERNAL)
    _registry.LOAD_ERRORS.clear()
    fresh = _registry.load_external(builtin)
    for n in list(EXTERNAL):
        if n not in fresh:
            EXTERNAL.pop(n, None)
            MODULES.pop(n, None)
            IMPLEMENTED.discard(n)
    for n, s in fresh.items():
        EXTERNAL[n] = s
        MODULES[n] = (s.params, s.keyframe)
        IMPLEMENTED.add(n)
    _EXT_SIG = _registry.ext_signature()
    return {"modules": sorted(EXTERNAL), "errors": dict(_registry.LOAD_ERRORS)}


def reload_if_changed() -> bool:
    """Reloads if signature changed; returns: whether loaded. Cheap (only file times), called in menu and template requests."""
    if _registry.ext_signature() == _EXT_SIG:
        return False
    reload_external()
    from . import example, llm, variants
    for n, sp in EXTERNAL.items():                       # plugin copies of other tables
        variants.HOOKS[n] = list(sp.hooks) or ["Tap to play!", "Can you win?", "Give it a try!"]
        if sp.example:
            example.EXAMPLES[n] = sp.example
        llm.MODULE_DOC[n] = sp.doc
    for tbl in (variants.HOOKS, example.EXAMPLES, llm.MODULE_DOC):
        for n in [k for k in tbl if k not in EXTERNAL and k not in BUILTIN_NAMES]:
            tbl.pop(n, None)
    return True


_EXT_SIG = _registry.ext_signature()
BUILTIN_NAMES = frozenset(set(MODULES) - set(EXTERNAL))

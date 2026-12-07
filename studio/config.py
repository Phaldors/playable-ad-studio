"""Playable config schema (Pydantic) and pre-render rules.

The orchestrator (LLM) produces JSON that matches this schema; an invalid config is not rendered and the reasons are fed back."""
from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator

ModuleName = str  # yerleşik + studio/ext_modules/ eklentileri; geçerlilik AdConfig doğrulamasında (IMPLEMENTED) denetlenir
FontName = Literal["rounded", "chunky", "fantasy", "scifi", "comic"]  # gömülü OFL fontlar (studio/assets/fonts); rounded=Fredoka, chunky=Lilita One, fantasy=Cinzel, scifi=Orbitron, comic=Bangers
SceneName = Literal["none", "candy", "space", "forest", "ocean", "desert", "castle", "city"]  # arka plan sahnesi (studio/modules/scenes.js); none = yumuşak ışık zemini
MusicMode = Literal["major", "minor", "dorian", "lydian", "phrygian", "harmonic_minor", "major_pent", "minor_pent", "blues"]
MusicVoice = Literal["pluck", "bell", "sine", "triangle", "square", "saw"]
MusicGroove = Literal["straight", "swing", "syncopated", "sparse", "driving"]


class MusicSpec(BaseModel):
    """Üretilen fon müziğinin tarifi (hazır parça yok): motor bunu çalarken sentezler; aynı tarif + tohum = aynı müzik."""
    mood: str = Field(max_length=40, default="")                 # kısa serbest etiket (ör. "calm ocean"); yalnızca insan okuması için
    tempo: int = Field(ge=60, le=160, default=110)                # BPM
    mode: MusicMode = "major_pent"
    root: int = Field(ge=0, le=11, default=0)                     # ana ses (yarım ton, C=0)
    lead: MusicVoice = "triangle"                                 # melodi sesi
    bass: Literal["triangle", "sine", "square", "saw"] = "triangle"
    groove: MusicGroove = "straight"                              # ritim kalıbı
    melody_density: float = Field(ge=0.0, le=1.0, default=0.6)    # melodi notalarının sıklığı
    drums: float = Field(ge=0.0, le=1.0, default=0.5)             # davul enerjisi (0 = davul yok)
    progression: list[int] = Field(default_factory=lambda: [0, 3, 4, 2], min_length=4, max_length=4)   # 4 ölçülük akor dereceleri (0-6)

    @field_validator("progression")
    @classmethod
    def _prog(cls, v):
        if any(d < 0 or d > 6 for d in v):
            raise ValueError("progression degrees must be 0-6")
        return v


MusicName = Literal["auto", "pack", "off", "royal_harp", "cozy_ukulele", "dungeon_tension", "arcade_rush"] | MusicSpec   # auto = sahneden ve tohumdan üretilir; pack = varlık paketindeki music; off = müzik yok; hazır tema presetleri veya açık tarif
DecorName = Literal["full", "minimal"]   # arka plan süsleri: minimal = güneş/ay/gezegen/bulut/baloncuk yok
SfxName = Literal["arcade", "soft", "retro", "bubble"]   # ses efekti seti (studio/modules/sound.js)
CharacterName = Literal["none", "blob", "cat", "bear", "fox", "robot", "alien", "knight", "pack"]  # pack = sanatçı paketindeki karakter görselleri  # özgün maskot (studio/modules/characters.js)
StyleName = Literal["polished", "chunky", "jelly"]  # görsel dil: polished = zengin/parlak mücevher, chunky = kalın konturlu/tombul (stiller kelimelerle tarif edilir, şirket IP'si kullanılmaz)
IMPLEMENTED = {"tap_score", "memory", "catch", "sort", "runner", "drag_drop", "match3", "bottle_sort"}  # kapılardan geçen modüller; yenisi eklenince buraya

HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
MIN_TEXT_CONTRAST = 4.5  # CTA yazısı / CTA zemini
MIN_CTA_BG_CONTRAST = 3.0  # CTA zemini / sayfa zemini (kapıların sıkı 3:1 görünümü)
MIN_TARGET_VMIN = 11  # ~43 px @ 390 px: parmakla vurulabilir alt sınır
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
    fg: str  # metin
    accent: str  # hedefler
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
    t: int = Field(ge=0, le=30)  # ilk dokunuştan sonra saniye
    spawn_ms: int = Field(ge=300, le=2000)
    lifetime_ms: int = Field(ge=MIN_LIFETIME_MS, le=4000)
    size_vmin: int = Field(ge=MIN_TARGET_VMIN, le=24)


class CatchKeyframe(BaseModel):
    t: int = Field(ge=0, le=30)
    spawn_ms: int = Field(ge=400, le=2000)
    fall_ms: int = Field(ge=1200, le=5000)  # alandan düşme süresi: 1,2 sn altı insan için fazla hızlı
    bad_pct: int = Field(ge=0, le=40)  # kötü nesne yüzdesi
    size_vmin: int = Field(ge=8, le=20)


class TapScoreParams(BaseModel):
    goal: int = Field(ge=5, le=50)
    emojis: list[str] = Field(min_length=1, max_length=6)
    bombs: int = Field(default=0, ge=0, le=35)      # bomba hedefi yüzdesi: dokunan can kaybeder
    bomb: str = "💣"
    golden: int = Field(default=0, ge=0, le=20)     # altın hedef yüzdesi: +3 puan, kısa ömürlü
    drift: int = Field(default=0, ge=0, le=30)      # hedeflerin sürüklenme hızı (vmin/sn); 0 = durağan
    lives: int = Field(default=3, ge=1, le=5)       # yalnız bombalar varsa anlamlı
    _e = field_validator("emojis")(lambda cls, v: _check_emojis(v))
    _b = field_validator("bomb")(lambda cls, v: _check_emojis([v])[0])


class MemoryParams(BaseModel):
    pairs: int = Field(ge=3, le=8)
    flip_back_ms: int = Field(ge=500, le=1500)
    emojis: list[str] = Field(min_length=3, max_length=8)
    moves: int = Field(default=0, ge=0, le=40)       # 0 = sınırsız; yoksa her iki kart çevirme 1 hamle, bitince kayıp
    peek_ms: int = Field(default=0, ge=0, le=3000)   # oyun başında kartlar kısa süre açık kalır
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
    lives: int = Field(default=0, ge=0, le=5)       # >0: kötü nesne can götürür (puan düşürmez); canlar bitince kayıp. 0: eski davranış (-1 puan)
    golden: int = Field(default=0, ge=0, le=20)     # altın yıldız yüzdesi: +3 puan, daha hızlı düşer
    _g = field_validator("good", "bad")(lambda cls, v: _check_emojis(v))
    _b = field_validator("basket")(lambda cls, v: _check_emojis([v])[0])

RUNNER_MIN_TOLERANCE_MS = 100


def runner_jump_tolerance_ms(jump_ms: int, size_vmin: float, cross_ms: int, max_size_vmin: float) -> float:
    """runner.js fiziğinin aynası (2026-11-05): zıplamanın engel yüksekliğinin üstünde kaldığı süre - çarpışma penceresi, en kötü durumda (dar/portre ekran).
    Zıplama yüksekliği H = max(2.2 * en büyük engel, 1.6 * oyuncu) ; çarpışma kutusu engelin ve oyuncunun ortadaki %60'ı ; oyuncu 12 vmin ; portre alan genişliği 100 vmin.
    Sonuç: oyuncunun zıplamayı zamanlayabileceği toplam pencere (ms)."""
    import math
    h = max(max_size_vmin * 2.2, 12 * 1.6)
    air = (jump_ms / 1000) * math.sqrt(max(0.0, 1 - 0.6 * size_vmin / h))
    window = 0.6 * (12 + size_vmin) / ((100 + size_vmin) / (cross_ms / 1000))
    return (air - window) * 1000



class BottleSortParams(BaseModel):
    """Şişe/tüp ayıklama puzzle'ı (magic sort / water sort tarzı). Renkler modülün sabit paletlerinden gelir (scheme), LLM renk seçmez:
    katmanların ayırt edilebilirliği ve zemine karşı görünürlüğü şablonda garanti edilir. Çözülebilirlik JS'te tohumdan üretim + çözücüyle garanti edilir."""
    colors: int = Field(ge=3, le=5)      # farklı renk sayısı = dolu tüp sayısı
    capacity: int = Field(ge=3, le=4)    # tüp başına katman
    empty: int = Field(ge=1, le=2)       # başlangıçta boş tüp (az boş tüp = zor)
    scheme: int = Field(ge=0, le=3)      # renk paleti (bottle_sort.js ile aynı sıra)


class RunnerKeyframe(BaseModel):
    t: int = Field(ge=0, le=30)
    cross_ms: int = Field(ge=1200, le=4000)  # engelin ekranı geçme süresi
    spawn_ms: int = Field(ge=800, le=2500)
    size_vmin: int = Field(ge=8, le=14)


class SortParams(BaseModel):
    count: int = Field(ge=4, le=10)
    a_label: str = Field(min_length=1, max_length=10)
    a_emojis: list[str] = Field(min_length=1, max_length=4)
    b_label: str = Field(min_length=1, max_length=10)
    b_emojis: list[str] = Field(min_length=1, max_length=4)
    lives: int = Field(default=0, ge=0, le=5)        # >0: yanlış kutu can götürür, bitince kayıp (0: serbest)
    timer: int = Field(default=0, ge=0, le=60)       # saniye; ilk dokunuşta başlar, bitince kayıp
    _a = field_validator("a_emojis", "b_emojis")(lambda cls, v: _check_emojis(v))

    @model_validator(mode="after")
    def _disjoint(self):
        if set(self.a_emojis) & set(self.b_emojis):
            raise ValueError("a_emojis and b_emojis must not share any emoji (the split would be ambiguous)")
        return self


class DragDropParams(BaseModel):
    count: int = Field(ge=2, le=5)
    emojis: list[str] = Field(min_length=2, max_length=8)
    timer: int = Field(default=0, ge=0, le=60)      # saniye; 0 = süresiz. İlk parçaya dokununca başlar, yanlış bırakma -2 sn, bitince kayıp
    moving: int = Field(default=0, ge=0, le=10)     # yuvaların yatay salınım şiddeti (0 = sabit)
    decoys: int = Field(default=0, ge=0, le=3)      # hiçbir yuvaya uymayan fazladan parça sayısı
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
    coins: int = Field(default=0, ge=0, le=60)        # engelin üstünde altın çıkma yüzdesi: doğru zıplamayla toplanır (+1)
    flyers: int = Field(default=0, ge=0, le=40)       # uçan engel yüzdesi: yerdeyken geçer, havadayken çarpar (zıplama!)
    flyer: str = "🚁"
    double_jump: bool = False                         # havada ikinci dokunuş = ikinci zıplama
    _p = field_validator("player")(lambda cls, v: _check_emojis([v])[0])
    _o = field_validator("obstacles")(lambda cls, v: _check_emojis(v))
    _f = field_validator("flyer")(lambda cls, v: _check_emojis([v])[0])


class Match3Params(BaseModel):
    kinds: list[str] = Field(min_length=3, max_length=5)
    moves: int = Field(ge=5, le=20)
    goal: int = Field(ge=90, le=600)
    ice: int = Field(default=0, ge=0, le=12)        # buzlu kare sayısı: hepsi kırılmadan oyun kazanılmaz
    size: int = Field(default=5, ge=5, le=6)        # ızgara boyutu (5x5 veya 6x6)
    crates: int = Field(default=0, ge=0, le=8)      # çift katmanlı ahşap sandık engeli (2 vuruşta kırılır)
    boosters: bool = True                           # 4'lü = satır/sütun, 5'li = renk bombası, L/T = 3x3 bomba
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


MODULES = {  # modül -> (params sınıfı, anahtar kare sınıfı | None)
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
    """Ortak "his" katmanı (studio/modules/juice.js): öğretici el, combo/övgü, yükselen perde."""
    hand: bool = True                                           # öğretici el (doğru hamleyi gösterir)
    hand_delay_ms: int = Field(ge=600, le=4000, default=1400)   # ilk dokunuştan önce elin görünme gecikmesi
    combo: bool = True                                          # art arda başarıda combo sayacı + yükselen ses perdesi
    combo_window_ms: int = Field(ge=1000, le=5000, default=2200)
    praise: bool = True                                         # "Nice!/Great!/Awesome!" yazıları
    impact: bool = True                                         # combo>=4: sahne sarsıntısı + kenar parlaması; hedefin %80'inde "Almost there!"
    stars: bool = True                                          # kazanınca CTA üstünde 3 yıldız
    rewards: bool = True                                        # puan artınca madeni para sayacı (+10) ve yarı yolda "Halfway!"
    endcard: bool = True                                        # bitiş ekranında oyun ikonu + adı (sanatçı paketinde logo varsa o gösterilir, bu kart çıkmaz)
    haptics: bool = True                                        # titreşim (navigator.vibrate): puan, combo darbesi, kazanma/kaybetme


class AdConfig(BaseModel):
    module: ModuleName
    store_url: str = ""                                          # mağaza adresi (boşsa yer tutucu; CTA mraid.open ile bunu açar). studio/sdk.py check_store_url
    language: Literal["en", "tr", "es", "de"] = "en"            # oyun içi sistem yazılarının dili (studio/modules/i18n.js); title/hook/win/cta zaten texts içinde
    seed: int = Field(ge=0, lt=2**31)
    style: StyleName = "polished"
    font: FontName = "rounded"
    scene: SceneName = "none"
    character: CharacterName = "none"
    asset_pack: str = ""   # sanatçı varlık paketi kimliği (assets/<id>/); boş = yerleşik emoji/çizim
    asset_sha: str = ""    # üretim anındaki paket özeti: paket sonradan değişirse G17 yakalar
    sound: bool = True  # sentezlenen ses efektleri (Web Audio); false = tamamen sessiz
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
    """Gömülü fontun karşıladığı kod noktaları (scripts/build_fonts.py üretir)."""
    if not _CHARSETS:
        import json
        from pathlib import Path
        _CHARSETS.update({k: set(v) for k, v in json.loads((Path(__file__).parent / "assets/fonts/charsets.json").read_text()).items()})
    return _CHARSETS[name]


def validate_config(raw: dict, brand_rules: list[str] | None = None) -> tuple[AdConfig | None, list[str]]:
    """(config, hatalar). Hatalar kısa ve düzeltilebilir; orkestratöre geri beslenir."""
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


# ---- harici modül eklentileri (studio/registry.py, docs/ADDING_A_MODULE.md): yerleşik tabloların SONUNDA yüklenir
from . import registry as _registry  # noqa: E402

EXTERNAL = _registry.load_external(set(MODULES))
for _n, _s in EXTERNAL.items():
    MODULES[_n] = (_s.params, _s.keyframe)
    IMPLEMENTED.add(_n)


_EXT_SIG: tuple = ()


def reload_external() -> dict:
    """Eklenti modülleri sunucuyu yeniden başlatmadan yeniden yükler (yeni, değişen, silinen). Yerleşik tablolara dokunmaz; sözlükler yerinde güncellenir, böylece
    `from .config import EXTERNAL, MODULES` ile bağlanan her modül yeni içeriği görür. Hatalı eklenti atlanır ve `errors` içinde döner."""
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
    """İmza değiştiyse yeniden yükler; dönüş: yüklendi mi. Ucuz (yalnız dosya zamanları), menü ve şablon isteklerinde çağrılır."""
    if _registry.ext_signature() == _EXT_SIG:
        return False
    reload_external()
    from . import example, llm, variants
    for n, sp in EXTERNAL.items():                       # başka tabloların eklenti kopyaları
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

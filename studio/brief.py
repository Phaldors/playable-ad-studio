"""Brief schema (M0 contract §1): the orchestrator's input."""
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class Brief(BaseModel):
    game_name: str = Field(min_length=1, max_length=40)  # kurgusal oyun, telifsiz
    genre: str
    audience: str
    tone: str
    core_mechanic: str  # serbest metin; orkestratör bir modüle eşler
    cta_text: str = Field(min_length=1, max_length=20)
    brand_rules: list[str] = Field(default_factory=list)  # yasaklı ifadeler
    visual_style: str = ""  # serbest kelimelerle görsel tarif (örn. "rich glossy jewels" / "bold outlined hyper-casual"); şirket adı/IP kullanılmaz
    # Müşteri tercihleri (menüden kilitleme): boş = orkestratör seçer. Doluysa orkestratörde uygulanır ve o eksen varyantlarda değişmez.
    preferred_module: str = ""   # "" = orkestratör seçer; dolu = kilitli (kayıtlı bir modül adı)
    preferred_style: Literal["", "polished", "chunky", "jelly"] = ""
    preferred_scene: Literal["", "none", "candy", "space", "forest", "ocean", "desert", "castle", "city"] = ""
    preferred_font: Literal["", "rounded", "chunky", "fantasy", "scifi", "comic"] = ""
    preferred_character: Literal["", "none", "blob", "cat", "bear", "fox", "robot", "alien", "knight"] = ""
    sound: bool = True
    asset_pack: str = ""   # sanatçı varlık paketi kimliği (menüden); boşsa yerleşik görsel ve ses
    target_network: str = "applovin-like"
    store_url: str = ""                                # mağaza adresi (boşsa yer tutucu); config.store_url'e geçer
    language: Literal["en", "tr", "es", "de"] = "en"   # oyuncuya görünen metinlerin (hook, win; title/CTA brief'ten) dili
    brand_theme: dict | None = None                    # marka kitinden gelen tema (bg/fg/accent/cta_bg/cta_fg); doluysa LLM temayı ezmez, palette ekseni kilitlenir
    max_variants: int = Field(default=6, ge=1, le=15)

    @field_validator("brand_theme")
    @classmethod
    def _brand_theme(cls, v):
        """Marka teması tam 5 renk anahtarı ve #rrggbb değerleri taşımalı (serbest sözlük reddedilir)."""
        if v is None:
            return v
        from .config import Theme
        try:
            return Theme.model_validate(v).model_dump()
        except Exception as e:  # noqa: BLE001
            raise ValueError(f"brand_theme must have bg, fg, accent, cta_bg, cta_fg as #rrggbb: {str(e)[:120]}") from None

    @field_validator("store_url")
    @classmethod
    def _store(cls, v):
        from .sdk import check_store_url
        return check_store_url(v)

    @field_validator("preferred_module")
    @classmethod
    def _known_module(cls, v):
        from .config import IMPLEMENTED
        if v and v not in IMPLEMENTED:
            raise ValueError(f"unknown module '{v}' (registered: {sorted(IMPLEMENTED)})")
        return v

    @field_validator("asset_pack")
    @classmethod
    def _pack_exists(cls, v):
        if v:
            from . import assets
            try:
                assets.get_pack(v)
            except assets.AssetError as e:
                raise ValueError(f"asset pack '{v}': {e}") from None
        return v

    @classmethod
    def from_experiment(cls, b: dict, max_variants: int = 6) -> "Brief":
        """experiments/004-orchestrator/briefs.json biçiminden."""
        return cls(game_name=b["game"], genre=b["genre"], audience=b["audience"], tone=b["tone"], core_mechanic=b["mechanic"],
                   cta_text=b["cta"], brand_rules=b.get("brand_rules", []), max_variants=max_variants)


LOCKABLE = {"style": "preferred_style", "scene": "preferred_scene", "character": "preferred_character"}


def locked_axes(brief: "Brief") -> set[str]:
    """Varyant eksenlerinden kilitlenenler (font ve modül zaten varyant ekseni değil)."""
    out = {axis for axis, field in LOCKABLE.items() if getattr(brief, field)}
    if brief.brand_theme:
        out.add("palette")                             # marka renkleri varyantlarda değişmez
    return out


def pack_locked_axes(brief: "Brief") -> set[str]:
    """Varlık paketi varsa değişmemesi gereken varyant eksenleri: emoji (paket görselleri kullanılır), karakter ve sahne (paket sağlıyorsa)."""
    if not brief.asset_pack:
        return set()
    from . import assets
    sm = assets.summary(brief.asset_pack)
    out = {"emojis"} if any(sm["images"].get(r) for r in ("item", "tile", "hazard", "obstacle")) else set()   # yalnız logo/arka plan/karakter içeren paket emoji eksenini kilitlemez
    if sm["images"].get("character"):
        out.add("character")
    if sm["images"].get("background"):
        out.add("scene")
    return out

"""Brief schema (M0 contract §1): the orchestrator's input."""
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class Brief(BaseModel):
    game_name: str = Field(min_length=1, max_length=40)  # fictional game, royalty-free
    genre: str
    audience: str
    tone: str
    core_mechanic: str  # free text; orchestrator maps to a module
    cta_text: str = Field(min_length=1, max_length=20)
    brand_rules: list[str] = Field(default_factory=list)  # forbidden expressions
    visual_style: str = ""  # free-text visual description (e.g. "rich glossy jewels" / "bold outlined hyper-casual"); no company name/IP used
    # Customer preferences (locking from menu): empty = orchestrator chooses. If filled, it is applied in the orchestrator and that axis does not change in variants.
    preferred_module: str = ""   # "" = orchestrator selects; full = locked (a registered module name)
    preferred_style: Literal["", "polished", "chunky", "jelly"] = ""
    preferred_scene: Literal["", "none", "candy", "space", "forest", "ocean", "desert", "castle", "city"] = ""
    preferred_font: Literal["", "rounded", "chunky", "fantasy", "scifi", "comic"] = ""
    preferred_character: Literal["", "none", "blob", "cat", "bear", "fox", "robot", "alien", "knight"] = ""
    sound: bool = True
    asset_pack: str = ""   # artist asset pack id (from menu); if empty, built-in visual and sound
    target_network: str = "applovin-like"
    store_url: str = ""                                # store address (placeholder if empty); uses config.store_url
    language: Literal["en", "tr", "es", "de"] = "en"   # language of texts visible to the player (hook, win; title/CTA from brief)
    brand_theme: dict | None = None                    # theme from brand kit (bg/fg/accent/cta_bg/cta_fg); if present, LLM does not override the theme, palette axis is locked
    max_variants: int = Field(default=6, ge=1, le=15)

    @field_validator("brand_theme")
    @classmethod
    def _brand_theme(cls, v):
        """Brand theme must carry exactly 5 color keys and #rrggbb values (free dictionary is rejected)."""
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
        """From experiments/004-orchestrator/briefs.json format."""
        return cls(game_name=b["game"], genre=b["genre"], audience=b["audience"], tone=b["tone"], core_mechanic=b["mechanic"],
                   cta_text=b["cta"], brand_rules=b.get("brand_rules", []), max_variants=max_variants)


LOCKABLE = {"style": "preferred_style", "scene": "preferred_scene", "character": "preferred_character"}


def locked_axes(brief: "Brief") -> set[str]:
    """Locked from variant axes (font and module are not variant axes)."""
    out = {axis for axis, field in LOCKABLE.items() if getattr(brief, field)}
    if brief.brand_theme:
        out.add("palette")                             # brand colors do not change in variants
    return out


def pack_locked_axes(brief: "Brief") -> set[str]:
    """Variant axes that must not change if an asset pack exists: emoji (uses pack images), character, and scene (if provided by pack)."""
    if not brief.asset_pack:
        return set()
    from . import assets
    sm = assets.summary(brief.asset_pack)
    out = {"emojis"} if any(sm["images"].get(r) for r in ("item", "tile", "hazard", "obstacle")) else set()   # only package containing logo/background/character does not lock emoji axis
    if sm["images"].get("character"):
        out.add("character")
    if sm["images"].get("background"):
        out.add("scene")
    return out

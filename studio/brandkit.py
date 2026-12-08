"""Brand-kit import: colours + forbidden phrases + font + language -> Brief fields (deterministic, no LLM).

Kit JSON (everything optional except `colors` or `primary`):
  {"name": "...", "colors": ["#1b2a49", "#ffb703", "#2ecc71"]        # order: main, accent, CTA candidate (the rule below applies when no roles are given)
   "primary": "#..", "accent": "#..", "cta": "#..", "text": "#..",    # explicit roles (override `colors`)
   "font": "rounded|chunky|fantasy|scifi|comic", "forbidden": ["..."], "tone": "...", "language": "en|tr|es|de", "cta_text": ".."}
Without roles: background = main colour; text = white or dark (by contrast); accent = the colour farthest from the main one; CTA = the most saturated remaining colour.
The result goes through `auto_fix_theme`: the contrast rules (text, CTA) ALWAYS hold, so a brand colour may shift slightly and the `adjusted` list says so.
Logo: with "logo" (a file path relative to the kit file), "owner" and "rights_confirmed": true the logo goes into its own asset pack with the `logo` role (shown on the end
screen); without an EXPLICIT rights statement in the kit the logo is refused. Unsupported on purpose: uploading a brand font (only the 5 embedded licensed fonts),
importing images other than the logo (use the artist-pack flow)."""
from __future__ import annotations

import colorsys
import hashlib
import json
import re
from pathlib import Path

from .brief import Brief
from .tools import auto_fix_theme, contrast

HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
FONTS = ("rounded", "chunky", "fantasy", "scifi", "comic")


class BrandKitError(ValueError):
    pass


def _norm(c: str) -> str:
    c = c.strip()
    if re.match(r"^#[0-9a-fA-F]{3}$", c):                      # #abc -> #aabbcc
        c = "#" + "".join(ch * 2 for ch in c[1:])
    if not HEX.match(c):
        raise BrandKitError(f"geçersiz renk (beklenen #rrggbb): {c!r}")
    return c.lower()


def _sat(c: str) -> float:
    r, g, b = (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return colorsys.rgb_to_hsv(r, g, b)[1]


def theme_from_colors(kit: dict) -> tuple[dict, list[str]]:
    """(theme, corrections). If roles are explicitly provided, use them; otherwise, sequential `colors` are used."""
    cols = [_norm(c) for c in kit.get("colors", [])]
    primary = _norm(kit["primary"]) if kit.get("primary") else (cols[0] if cols else None)
    if not primary:
        raise BrandKitError("kitte 'primary' ya da en az bir 'colors' girdisi olmalı")
    rest = [c for c in cols if c != primary]
    accent = _norm(kit["accent"]) if kit.get("accent") else (max(rest, key=lambda c: contrast(c, primary)) if rest else ("#ffb703" if contrast("#ffb703", primary) > 2 else "#ffffff"))
    left = [c for c in rest if c != accent]
    cta = _norm(kit["cta"]) if kit.get("cta") else (max(left, key=_sat) if left else (accent if contrast(accent, primary) >= 3.1 else "#2ecc71"))
    text = _norm(kit["text"]) if kit.get("text") else max(("#ffffff", "#111111"), key=lambda x: contrast(x, primary))
    raw = {"bg": primary, "fg": text, "accent": accent, "cta_bg": cta, "cta_fg": max(("#ffffff", "#111111"), key=lambda x: contrast(x, cta))}
    fixed, fixes = auto_fix_theme(raw)
    return fixed, fixes


def load(path: str | Path) -> dict:
    kit = json.loads(Path(path).read_text())
    if not isinstance(kit, dict):
        raise BrandKitError("marka kiti bir JSON nesnesi olmalı")
    return kit


def to_brief_fields(kit: dict) -> dict:
    """Fields to be added to Kit -> Brief (+ 'adjusted': deviations from brand colors). Does not complete the Brief itself (game name, genre, etc., from client)."""
    theme, fixes = theme_from_colors(kit)
    out: dict = {"brand_theme": theme}
    if kit.get("forbidden"):
        if not isinstance(kit["forbidden"], list) or not all(isinstance(x, str) and x.strip() for x in kit["forbidden"]):
            raise BrandKitError("kit 'forbidden' must be a list of non-empty strings (a plain string would be split into single letters)")
        out["brand_rules"] = [x.strip() for x in kit["forbidden"]]
    if kit.get("font"):
        if kit["font"] not in FONTS:
            raise BrandKitError(f"font {kit['font']!r} desteklenmiyor; gömülü: {', '.join(FONTS)}")
        out["preferred_font"] = kit["font"]
    for k_kit, k_brief in (("tone", "tone"), ("language", "language"), ("cta_text", "cta_text")):
        if kit.get(k_kit):
            out[k_brief] = kit[k_kit]
    out["adjusted"] = fixes
    return out


def import_logo(kit: dict, kit_dir: str | Path) -> str:
    """Places the logo in the kit into a new asset package with the `logo` role; returns the package identity. Attribution and owner name are MANDATORY (no default)."""
    from . import assets
    if kit.get("rights_confirmed") is not True or not str(kit.get("owner") or "").strip():
        raise BrandKitError("logo için kitte 'owner' ve 'rights_confirmed': true gerekir (logoyu kullanma hakkın olduğunu açıkça beyan et)")
    f = (Path(kit_dir) / str(kit["logo"])).resolve()
    if not f.is_file() or Path(kit_dir).resolve() not in f.parents:
        raise BrandKitError(f"logo dosyası kit klasörü içinde bulunamadı: {kit['logo']!r}")
    data = f.read_bytes()
    tag = hashlib.sha256(data + str(kit["owner"]).encode()).hexdigest()[:8]
    name = f"{str(kit.get('name') or 'brand')[:40]} logo {tag}"
    try:
        for existing in assets.list_packs():                       # same logo + owner: do not open a new pack (a rerun does not change the brief/slug, duplicates do not pile up)
            if existing["name"] == name and existing["owner"] == str(kit["owner"]).strip()[:60]:
                return existing["id"]
        pack = assets.create_pack(name, kit["owner"], True, "created from a brand kit")
        assets.add_image(pack["id"], data, "logo", [], "brand logo")
    except assets.AssetError as e:
        raise BrandKitError(f"logo: {e}") from None
    return pack["id"]


def apply_to_brief(brief_data: dict, kit: dict, kit_dir: str | Path | None = None) -> Brief:
    """Merges the brief dictionary with the kit (fields explicitly given in brief come BEFORE the kit) and returns a validated Brief."""
    f = to_brief_fields(kit)
    f.pop("adjusted")
    if kit.get("logo"):
        if brief_data.get("asset_pack"):
            raise BrandKitError("kitte logo var ve brief'te asset_pack da var: logo kendi paketine konur; ikisinden birini kaldır")
        if kit_dir is None:
            raise BrandKitError("logo için kit klasörü gerekir")
    merged = {**f, **{k: v for k, v in brief_data.items() if v not in (None, "", [])}}
    if f.get("brand_rules") and brief_data.get("brand_rules"):
        merged["brand_rules"] = sorted(set(f["brand_rules"]) | set(brief_data["brand_rules"]))
    brief = Brief.model_validate(merged)                            # FIRST validate: do not create orphan asset package for invalid brief
    if kit.get("logo"):
        brief = Brief.model_validate({**merged, "asset_pack": import_logo(kit, kit_dir)})
    return brief

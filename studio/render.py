"""Config + game module + fixed SDK block -> single-file HTML."""
import base64
import html
import json
from pathlib import Path

from .colors import derived_css
from .config import EXTERNAL, AdConfig
from .sdk import SDK_BLOCK, STORE_URL

HERE = Path(__file__).parent / "modules"
FONTS = Path(__file__).parent / "assets" / "fonts"


def font_face_css(name: str) -> str:
    """Embeds selected font (OFL, minified, see `scripts/build_fonts.py`) as data: URI: single file, no external requests."""
    b64 = base64.b64encode((FONTS / f"{name}.woff2").read_bytes()).decode()
    return '@font-face{font-family:"AdFont";font-weight:700;font-style:normal;font-display:block;src:url(data:font/woff2;base64,' + b64 + ') format("woff2")}'


def render_html(cfg: AdConfig) -> str:
    base = (HERE / "base.html").read_text()
    mdir = EXTERNAL[cfg.module].dir if cfg.module in EXTERNAL else HERE       # plugin modules are read from their own folder
    module = (mdir / f"{cfg.module}.js").read_text()
    # Game starts when MRAID is ready AND ad is visible (Unity specification); immediately if no MRAID. Modules carry their own IIFE, wrapping does not change behavior.
    module = "window.AD.onReady(function(){\n" + module + "\n});"
    css_file = mdir / f"{cfg.module}.css"
    module_css = css_file.read_text() if css_file.exists() else ""
    art_css, art_js = (HERE / "art.css").read_text(), (HERE / "i18n.js").read_text() + "\n" + (HERE / "art.js").read_text() + "\n" + (HERE / "assets.js").read_text() + "\n" + (HERE / "icons.js").read_text() + "\n" + (HERE / "juice.js").read_text() + "\n" + (HERE / "scenes.js").read_text() + "\n" + (HERE / "characters.js").read_text() + "\n" + (HERE / "sound.js").read_text()
    config_json = json.dumps(cfg.model_dump(), ensure_ascii=False).replace("</", "<\\/")
    t = cfg.theme
    assets_json, credit = "", ""
    if cfg.asset_pack:
        from . import assets as _assets
        data = _assets.load_for_render(cfg.asset_pack)
        assets_json = '<script type="application/json" id="ad-assets">' + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + "</script>"
        credit = f"<!-- Art and sounds: {html.escape(data['meta']['owner'], quote=False).replace('--', '-')} (pack '{html.escape(data['meta']['name'], quote=False).replace('--', '-')}'); rights declared by the uploader -->"
    from .icons import collect_strings, icons_for
    icons = icons_for(collect_strings(cfg.model_dump().get("params", {})))
    if icons:
        assets_json += '<script type="application/json" id="ad-icons">' + json.dumps(icons, ensure_ascii=False, sort_keys=True).replace("</", "<\\/") + "</script>"
    from .mascots import sprites_for
    sp = sprites_for(cfg.character, cfg.style)
    if sp:
        assets_json += '<script type="application/json" id="ad-mascot">' + json.dumps(sp, sort_keys=True) + "</script>"
    out = base
    for key, val in {"__TITLE__": html.escape(cfg.texts.title), "__SDK__": SDK_BLOCK.replace(STORE_URL, cfg.store_url) if cfg.store_url else SDK_BLOCK, "__BG__": t.bg, "__FG__": t.fg,
                     "__ACCENT__": t.accent, "__CTA_BG__": t.cta_bg, "__CTA_FG__": t.cta_fg,
                     "__STYLE__": cfg.style, "__FONT_FACE__": font_face_css(cfg.font), "__DERIVED__": derived_css(t), "__ART_CSS__": art_css, "__ART_JS__": art_js, "__ASSETS__": assets_json, "__CREDIT__": credit, "__MODULE_CSS__": module_css, "__CONFIG__": config_json, "__MODULE__": module}.items():
        out = out.replace(key, val)
    return out

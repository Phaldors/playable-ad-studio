"""Painted 'jelly' match tiles as layered SVG (the 2.5D look used by casual match games is painted shading, not real 3D):
dark outline, vertical colour ramp (light top -> saturated mid -> dark bottom), inner shadow, glossy highlight, rim light, sparkle. Own shapes, no AI, no third-party art.
Rasterised in headless Chrome at 512 px with a transparent background and imported into an asset pack."""
import colorsys, io, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from studio import assets
OUT = HERE.parent / "tiles_out"; OUT.mkdir(exist_ok=True)

def sh(hexc, dl=0.0, ds=0.0):
    r, g, b = [int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    l = min(1, max(0, l + dl)); s = min(1, max(0, s + ds))
    r, g, b = colorsys.hls_to_rgb(h, l, s)
    return "#%02x%02x%02x" % (round(r * 255), round(g * 255), round(b * 255))

# shape path (in a 0..200 box, y down), optional extra facet polygons [(points, lightness delta)]
SHAPES = {
 "cube": ("M52 20 H148 Q180 20 180 52 V148 Q180 180 148 180 H52 Q20 180 20 148 V52 Q20 20 52 20Z", []),
 "shield": ("M30 28 Q100 10 170 28 V92 Q170 148 100 188 Q30 148 30 92Z", []),
 "star": ("M100 14 L123 71 L184 76 L137 116 L152 176 L100 143 L48 176 L63 116 L16 76 L77 71Z", []),
 "gem": ("M52 36 H148 L186 82 L100 184 L14 82Z", [("M52 36 H148 L186 82 H14Z", 0.12), ("M14 82 H186 L100 184Z", -0.1), ("M100 36 L100 82 M14 82 L100 184 L186 82", 0)]),
 "drop": ("M100 12 C132 62 172 92 172 128 C172 164 140 188 100 188 C60 188 28 164 28 128 C28 92 68 62 100 12Z", []),
 "heart": ("M100 182 C30 132 14 98 14 66 C14 36 38 18 64 18 C84 18 96 30 100 44 C104 30 116 18 136 18 C162 18 186 36 186 66 C186 98 170 132 100 182Z", []),
 "orb": ("M100 14 A86 86 0 1 1 99.9 14Z", []),
 "crown": ("M22 160 L14 66 L62 104 L100 36 L138 104 L186 66 L178 160 Q178 176 160 176 H40 Q22 176 22 160Z", []),
 "hexagon": ("M100 14 L176 56 V144 L100 186 L24 144 V56Z", []),
 # --- mücevher kesimleri (Gleamberry seti): yüzeyler açık/koyu üçgenler + çizgiler ---
 "g_round": ("M100 14 A86 86 0 1 1 99.9 14Z", [("M100 52 L128 64 L140 92 L128 120 L100 132 L72 120 L60 92 L72 64Z", 0.16), ("M100 14 L128 64 M100 14 L72 64 M186 100 L140 92 M14 100 L60 92 M100 186 L128 120 M100 186 L72 120 M164 38 L128 64 M36 38 L72 64 M164 162 L128 120 M36 162 L72 120", 0)]),
 "g_square": ("M52 20 H148 Q180 20 180 52 V148 Q180 180 148 180 H52 Q20 180 20 148 V52 Q20 20 52 20Z", [("M62 62 H138 V138 H62Z", 0.18), ("M20 20 L62 62 M180 20 L138 62 M20 180 L62 138 M180 180 L138 138", 0), ("M62 62 L138 138 M138 62 L62 138", 0)]),
 "g_pear": ("M100 12 C132 62 172 92 172 128 C172 164 140 188 100 188 C60 188 28 164 28 128 C28 92 68 62 100 12Z", [("M100 52 C118 84 140 102 140 128 C140 148 122 160 100 160 C78 160 60 148 60 128 C60 102 82 84 100 52Z", 0.16), ("M100 12 L100 52 M28 128 L60 128 M172 128 L140 128 M100 188 L100 160", 0)]),
 "g_heart": ("M100 182 C30 132 14 98 14 66 C14 36 38 18 64 18 C84 18 96 30 100 44 C104 30 116 18 136 18 C162 18 186 36 186 66 C186 98 170 132 100 182Z", [("M100 60 L128 74 L140 100 L100 150 L60 100 L72 74Z", 0.16), ("M100 44 L100 60 M14 66 L72 74 M186 66 L128 74 M100 182 L100 150", 0)]),
 "g_hex": ("M100 14 L176 56 V144 L100 186 L24 144 V56Z", [("M100 54 L142 78 V122 L100 146 L58 122 V78Z", 0.18), ("M100 14 L100 54 M176 56 L142 78 M176 144 L142 122 M100 186 L100 146 M24 144 L58 122 M24 56 L58 78", 0)]),
 "g_diamond": ("M52 36 H148 L186 82 L100 184 L14 82Z", [("M52 36 H148 L186 82 H14Z", 0.14), ("M14 82 H186 L100 184Z", -0.1), ("M100 36 L100 82 M14 82 L100 184 L186 82 M52 36 L72 82 M148 36 L128 82 M72 82 L100 184 M128 82 L100 184", 0)]),
}
GEMS = {"g_round": "#e0245e", "g_square": "#2f7bff", "g_pear": "#1fbf6e", "g_heart": "#ffb81c", "g_hex": "#a855f7", "g_diamond": "#19c7d6"}
COLORS = {"cube": "#e8283c", "shield": "#2f7bff", "star": "#ffc21a", "gem": "#20c46a", "drop": "#9b4dff", "heart": "#ff4f93", "orb": "#14c4a8", "crown": "#ff7a1a", "hexagon": "#18b8d8"}

def svg(kind, c):
    path, facets = SHAPES[kind]
    top, mid, bot, dk = sh(c, 0.18, -0.05), c, sh(c, -0.14), sh(c, -0.3)
    fac = "".join(f'<path d="{d}" fill="{"#fff" if dl > 0 else "#000"}" fill-opacity="{abs(dl) * 1.6 if dl else 0}" stroke="{dk}" stroke-opacity=".55" stroke-width="3" stroke-linejoin="round"/>' for d, dl in facets)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200" width="512" height="512">
<defs>
<linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{top}"/><stop offset=".5" stop-color="{mid}"/><stop offset="1" stop-color="{bot}"/></linearGradient>
<linearGradient id="gl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".9"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<clipPath id="cp"><path d="{path}"/></clipPath>
<filter id="inner" x="-20%" y="-20%" width="140%" height="140%"><feComponentTransfer in="SourceAlpha"><feFuncA type="table" tableValues="1 0"/></feComponentTransfer><feGaussianBlur stdDeviation="7"/><feOffset dx="0" dy="-7" result="o"/><feComposite in="o" in2="SourceAlpha" operator="in" result="s"/><feFlood flood-color="{dk}" flood-opacity=".75"/><feComposite in2="s" operator="in"/><feMerge><feMergeNode in="SourceGraphic"/><feMergeNode/></feMerge></filter>
<filter id="ds" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="5" stdDeviation="3" flood-color="#000" flood-opacity=".35"/></filter>
</defs>
<g filter="url(#ds)"><path d="{path}" fill="{dk}" stroke="{dk}" stroke-width="12" stroke-linejoin="round"/></g>
<path d="{path}" fill="url(#g)"/>
<g clip-path="url(#cp)">
<path d="{path}" fill="none" stroke="{dk}" stroke-opacity=".34" stroke-width="18" transform="translate(0 6)" style="mix-blend-mode:multiply"/>
<path d="{path}" fill="none" stroke="#fff" stroke-opacity=".55" stroke-width="5" transform="translate(4 5)" stroke-linejoin="round"/>
{fac}
<ellipse cx="68" cy="52" rx="44" ry="20" fill="url(#gl)" transform="rotate(-24 68 52)"/>
<circle cx="140" cy="140" r="4.5" fill="#fff" fill-opacity=".65"/>
</g>
<path d="{path}" fill="none" stroke="{dk}" stroke-width="5" stroke-linejoin="round"/>
</svg>'''

def main(make_pack=True, gems=False):
    imgs = []
    COL = GEMS if gems else COLORS
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        pg = b.new_page(viewport={"width": 512, "height": 512})
        for kind, col in COL.items():
            pg.set_content(f"<body style='margin:0;background:transparent'>{svg(kind, col)}</body>")
            png = pg.locator("svg").screenshot(omit_background=True)
            im = Image.open(io.BytesIO(png)).convert("RGBA"); im.save(OUT / (f"gem_{kind}.png" if gems else f"svg_{kind}.png")); imgs.append((kind, im))
    if make_pack:
        pack = assets.create_pack("Gleamberry Gems" if gems else "Jelly Gem Tiles", "Phaldors (painted SVG)", True, "Painted jelly match tiles generated from SVG gradients (our own shapes, no AI, no third-party art).")
        for kind, im in imgs:
            buf = io.BytesIO(); im.save(buf, "PNG"); assets.add_image(pack["id"], buf.getvalue(), "tile", tags=[], label=f"{COL[kind]} {kind}")
        (Path.home() / "pa_lora" / ("gems_pack_id.txt" if gems else "svgtiles_pack_id.txt")).write_text(pack["id"]); print(pack["id"], assets.summary(pack["id"])["images"])
    return imgs

if __name__ == "__main__":
    main("--no-pack" not in sys.argv, "--gems" in sys.argv)

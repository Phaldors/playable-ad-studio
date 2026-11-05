"""Tema renklerinden türetilmiş tonlar (parlak/jöle sanat kiti için). Saf Python, deterministik: render sırasında CSS değişkeni olarak yazılır."""
import colorsys


def _rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _hex(r, g, b):
    return "#{:02x}{:02x}{:02x}".format(*(max(0, min(255, round(v * 255))) for v in (r, g, b)))


def shade(hex_color: str, dl: float, ds: float = 0.0) -> str:
    """HSL açıklığını dl, doygunluğu ds kadar kaydır (örn. +0.2 daha parlak, -0.2 daha koyu)."""
    r, g, b = _rgb(hex_color)
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    return _hex(*colorsys.hls_to_rgb(h, max(0.0, min(1.0, l + dl)), max(0.0, min(1.0, s + ds))))


def derived_css(theme) -> str:
    """:root içine eklenecek türetilmiş değişkenler. theme: Theme (bg, fg, accent, cta_bg, cta_fg)."""
    t = theme
    v = {
        "bg-hi": shade(t.bg, 0.08), "bg-lo": shade(t.bg, -0.09),
        "acc-hi": shade(t.accent, 0.22, -0.05), "acc-lo": shade(t.accent, -0.16), "acc-deep": shade(t.accent, -0.30),
        "cta-hi": shade(t.cta_bg, 0.16, -0.04), "cta-lo": shade(t.cta_bg, -0.14), "cta-deep": shade(t.cta_bg, -0.28),
        "fg-lo": shade(t.fg, -0.12),
    }
    return ";".join(f"--{k}:{c}" for k, c in v.items())

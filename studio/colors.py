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


def _jelly_vars(bg_hex: str) -> dict:
    """`jelly` stili: tek canlı palet, tonu tema arka planından (marka rengi korunur); açık gökyüzü, doygun panel, koyu kontur."""
    import colorsys
    r, g, b = (int(bg_hex[i:i + 2], 16) / 255 for i in (1, 3, 5))
    h, _l, sat = colorsys.rgb_to_hls(r, g, b)
    if sat < 0.15:                      # gri/siyah tema: yine canlı bir ton (mavi) kullan
        h = 0.58
    def hx(hh, ss, ll):
        rr, gg, bb = colorsys.hls_to_rgb(hh % 1.0, ll, ss)
        return "#%02x%02x%02x" % (round(rr * 255), round(gg * 255), round(bb * 255))
    return {"jb1": hx(h, 0.95, 0.78), "jb2": hx(h, 0.95, 0.64), "jb3": hx(h, 0.82, 0.5), "jp1": hx(h, 0.95, 0.72), "jp2": hx(h, 0.9, 0.56), "jdk": hx(h, 0.7, 0.3), "jdeep": hx(h, 0.75, 0.33)}


def derived_css(theme) -> str:
    """:root içine eklenecek türetilmiş değişkenler. theme: Theme (bg, fg, accent, cta_bg, cta_fg)."""
    t = theme
    v = {
        "bg-hi": shade(t.bg, 0.08), "bg-lo": shade(t.bg, -0.09),
        "acc-hi": shade(t.accent, 0.22, -0.05), "acc-lo": shade(t.accent, -0.16), "acc-deep": shade(t.accent, -0.30),
        "cta-hi": shade(t.cta_bg, 0.16, -0.04), "cta-lo": shade(t.cta_bg, -0.14), "cta-deep": shade(t.cta_bg, -0.28),
        "fg-lo": shade(t.fg, -0.12),
    }
    r, g, b = _rgb(t.fg)
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b                       # açık yazı → koyu kontur, koyu yazı → açık kontur (okunurluk)
    v["title-stroke"] = "rgba(12,12,30,.7)" if lum > 0.5 else "rgba(255,255,255,.9)"
    v.update(_jelly_vars(t.bg))
    return ";".join(f"--{k}:{c}" for k, c in v.items())

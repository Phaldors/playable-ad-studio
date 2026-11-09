"""Drawn (vector) game icons: glossy drawings that match the theme instead of emoji. Single source of truth: ICONS (name) + EMOJI (emoji -> name).
Every icon has a 100x100 viewBox with the outline marked `class="o"` (CSS: polished = thin dark, chunky = thick black outline). Only the icons used in the config are
embedded in the HTML (single file, small size).
An unsupported emoji is rejected at config validation (the LLM is given the allowed list); at runtime a drawn gem is still shown as a fallback, an emoji never appears."""
from __future__ import annotations

import colorsys
import re


def _rgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def shade(c, dl, ds=0.0):
    """Lighten (dl > 0) or darken a #rrggbb colour in HSL; ds shifts saturation."""
    h, l, sat = colorsys.rgb_to_hls(*_rgb(c))
    r, g, b = colorsys.hls_to_rgb(h, max(0.0, min(1.0, l + dl)), max(0.0, min(1.0, sat + ds)))
    return "#%02x%02x%02x" % (round(r * 255), round(g * 255), round(b * 255))


def mix(a, b, t):
    ra, rb = _rgb(a), _rgb(b)
    return "#%02x%02x%02x" % tuple(round((x + (y - x) * t) * 255) for x, y in zip(ra, rb))


class B:
    def __init__(self, name: str):
        self.n, self.defs, self.body, self.gc = name, [], [], {}

    def g(self, k: str, hi: str, lo: str, cx=0.35, cy=0.28, r=0.85) -> str:
        i = f"{self.n}_{k}"
        self.defs.append(f'<radialGradient id="{i}" cx="{cx}" cy="{cy}" r="{r}"><stop offset="0" stop-color="{hi}"/><stop offset="1" stop-color="{lo}"/></radialGradient>')
        self.gc[f"url(#{i})"] = (hi, lo)
        return f"url(#{i})"

    def lg(self, k: str, hi: str, lo: str) -> str:
        i = f"{self.n}_{k}"
        self.defs.append(f'<linearGradient id="{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{hi}"/><stop offset="1" stop-color="{lo}"/></linearGradient>')
        self.gc[f"url(#{i})"] = (hi, lo)
        return f"url(#{i})"

    def p(self, d, fill, o=True, extra=""):
        self.body.append(f'<path d="{d}" fill="{fill}"{" class=o" if o else ""} {extra}/>'.replace("class=o", 'class="o"')); return self

    def c(self, cx, cy, r, fill, o=True):
        self.body.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"{" class=\"o\"" if o else ""}/>'); return self

    def e(self, cx, cy, rx, ry, fill, o=True, rot=0):
        t = f' transform="rotate({rot} {cx} {cy})"' if rot else ""
        self.body.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{fill}"{" class=\"o\"" if o else ""}{t}/>'); return self

    def r(self, x, y, w, h, rx, fill, o=True):
        self.body.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}"{" class=\"o\"" if o else ""}/>'); return self

    def gl(self, cx, cy, rx=9, ry=5, rot=-35, op=0.75):
        self.body.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="#fff" opacity="{op}" transform="rotate({rot} {cx} {cy})"/>'); return self

    def l(self, d, stroke, w=3):
        self.body.append(f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'); return self

    def raw(self, s):
        self.body.append(s); return self

    def _vol(self, el: str, k: int):
        """Paint one outlined shape with painted depth: a deep shadow core, a mid tone and a light zone built from offset copies of the shape (clipped to it, softly
        blurred), a thin bounce light on the lower-right inner edge, then the coloured outline on top. Returns None for shapes that stay flat (no fill, unknown fill)."""
        m = re.match(r"<(path|circle|ellipse|rect)\b(.*?)/>$", el, re.S)
        if not m or 'class="o"' not in el:
            return None
        tag, attrs = m.group(1), m.group(2)
        fm = re.search(r'\sfill="([^"]*)"', attrs)
        fill = fm.group(1) if fm else None
        if not fill or fill == "none":
            return None
        hexre = r"#[0-9a-fA-F]{6}"
        if fill in self.gc:
            hi, lo = self.gc[fill]
            if not (re.fullmatch(hexre, hi) and re.fullmatch(hexre, lo)):
                return None
            base = mix(hi, lo, 0.4)
        elif re.fullmatch(r"#[0-9a-fA-F]{6}", fill):
            base = fill; hi = shade(fill, 0.2, -0.04); lo = shade(fill, -0.2, 0.05)
        else:
            return None
        tm = re.search(r'\stransform="([^"]*)"', attrs)
        if tm:           # rotated or scaled shapes stay flat: the offset copies would be clipped wrongly
            return None
        rest = re.sub(r'\s(?:fill|transform|class)="[^"]*"', "", attrs)
        cid = f"{self.n}_c{k}"

        def mk(fillv, style="", extra=""):
            return f'<{tag}{rest} fill="{fillv}"{extra}' + (f' style="transform-box:fill-box;transform-origin:50% 50%;transform:{style}"' if style else "") + "/>"
        deep = shade(lo, -0.1, 0.1)
        out = (f'<clipPath id="{cid}">{mk("#000")}</clipPath>' + mk(deep) + f'<g clip-path="url(#{cid})"><g filter="url(#{self.n}_vb)">'
               + mk(lo, "translate(-2.5px,-3.5px) scale(.97)") + mk(base, "translate(-5px,-7px) scale(.88)") + "</g>"
               + f'<g filter="url(#{self.n}_vh)">' + mk(hi, "translate(-9px,-12px) scale(.6)") + "</g>"
               + mk("none", "translate(-3.2px,-3.6px)", f' stroke="{shade(base, 0.26, -0.05)}" stroke-width="3.6" opacity=".5"') + "</g>"
               + f'<{tag}{rest} class="o" fill="none"/>')
        return f'<g transform="{tm.group(1)}">{out}</g>' if tm else out

    def svg(self, depth: bool = False) -> str:
        if not depth:
            return '<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg">' + (f"<defs>{''.join(self.defs)}</defs>" if self.defs else "") + "".join(self.body) + "</svg>"
        flt = (f'<filter id="{self.n}_vb" filterUnits="userSpaceOnUse" x="-10" y="-10" width="120" height="120"><feGaussianBlur stdDeviation="2.4"/></filter>'
               f'<filter id="{self.n}_vh" filterUnits="userSpaceOnUse" x="-10" y="-10" width="120" height="120"><feGaussianBlur stdDeviation="3.6"/></filter>')
        body, k = [], 0
        for el in self.body:
            v = self._vol(el, k)
            body.append(v if v else el); k += 1 if v else 0
        return '<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg">' + f"<defs>{''.join(self.defs)}{flt}</defs>" + "".join(body) + "</svg>"

def leaf(b, x, y, s=1.0, rot=0, fill="#44c24f"):
    b.body.append(f'<path class="o" fill="{fill}" transform="translate({x} {y}) rotate({rot}) scale({s})" d="M0,0 C6,-16 24,-16 30,-6 C24,10 8,10 0,0z"/>')


def orb(name, hi, lo, extra=None):
    b = B(name); b.c(50, 52, 38, b.g("a", hi, lo)).gl(36, 34, 13, 7)
    return b


def ball(name, hi, lo, deco):
    b = B(name); b.c(50, 50, 38, b.g("a", hi, lo))
    deco(b); b.gl(35, 30, 12, 6); return b


# ---------------- meyveler ----------------
def apple():
    b = B("apple"); f = b.g("a", "#ff8a80", "#d8232a")
    b.p("M50,30 C34,18 10,28 12,54 C14,78 34,92 50,86 C66,92 86,78 88,54 C90,28 66,18 50,30z", f)
    b.p("M50,30 C50,22 52,14 58,8", "none", o=False); b.l("M50,30 C50,22 52,14 58,8", "#6b3f1d", 5)
    leaf(b, 54, 26, 0.9, -25); b.gl(30, 44, 8, 14, 20); return b


def orange():
    b = B("orange"); b.c(50, 56, 36, b.g("a", "#ffc266", "#f07a00")); leaf(b, 48, 22, 0.9, -20); b.c(50, 21, 3.5, "#7a4a20", False)
    b.gl(34, 42, 10, 6); b.raw('<g fill="#ffa940" opacity=".5"><circle cx="64" cy="66" r="2"/><circle cx="52" cy="72" r="2"/><circle cx="68" cy="52" r="2"/></g>'); return b


def lemon():
    b = B("lemon"); b.p("M8,50 C14,32 30,22 52,22 C74,22 88,34 92,50 C88,66 74,78 52,78 C30,78 14,68 8,50z", b.g("a", "#fff59a", "#f3c316"))
    b.e(10, 50, 6, 4, "#f3c316"); b.e(90, 50, 6, 4, "#e0a90e"); b.gl(38, 38, 14, 5, -18); return b


def banana():
    b = B("banana"); b.p("M18,24 C20,64 46,88 86,70 C90,66 90,60 84,60 C58,66 40,50 36,22 C34,16 20,16 18,24z", b.lg("a", "#fff08a", "#f2bb1d"))
    b.p("M18,24 C18,16 28,14 34,18 L36,24 L20,30z", "#6b4a1f"); b.l("M30,34 C36,56 52,66 72,66", "#fff6b8", 3); return b


def grapes():
    b = B("grapes"); f = b.g("a", "#c79bff", "#6a2fc9")
    for x, y in [(30, 40), (50, 40), (70, 40), (38, 58), (62, 58), (50, 76), (50, 58)]:
        b.c(x, y, 12, f)
    b.gl(26, 36, 4, 3, -30, .8); b.gl(46, 36, 4, 3, -30, .8); b.l("M50,28 C50,18 54,12 60,8", "#6b3f1d", 4); leaf(b, 54, 20, 0.8, -20); return b


def watermelon():
    b = B("watermelon"); b.p("M6,36 A44,44 0 0 0 94,36z", "#2f9e44"); b.p("M12,36 A38,38 0 0 0 88,36z", b.lg("a", "#ff8693", "#e0334f"))
    b.raw('<path d="M6,36 H94" class="o" fill="none"/>')
    for x, y in [(34, 48), (50, 56), (66, 48), (44, 66), (58, 66)]:
        b.e(x, y, 2.6, 4, "#2b1a1a", False, 15); 
    b.gl(26, 44, 6, 3, -20, .7); return b


def strawberry():
    b = B("strawberry"); b.p("M50,90 C20,70 12,44 18,34 C28,22 72,22 82,34 C88,44 80,70 50,90z", b.g("a", "#ff7a86", "#d41f3a"))
    for x, y in [(34, 44), (50, 40), (66, 44), (42, 58), (58, 58), (50, 72)]:
        b.e(x, y, 2, 3.2, "#ffe9a8", False)
    b.p("M30,28 L40,20 L50,28 L60,20 L70,28 L60,32 L50,26 L40,32z", "#3fbf4a"); b.gl(30, 40, 6, 9, 20); return b


def cherry():
    b = B("cherry"); f = b.g("a", "#ff6b78", "#b3122a"); b.l("M34,66 C36,40 50,22 66,14", "#5a3a1a", 4); b.l("M68,70 C66,44 62,26 66,14", "#5a3a1a", 4)
    b.c(32, 70, 17, f); b.c(68, 74, 17, f); b.gl(26, 62, 5, 3, -30, .85); b.gl(62, 66, 5, 3, -30, .85); leaf(b, 64, 16, 0.8, -10); return b


def kiwi():
    b = B("kiwi"); b.c(50, 50, 38, "#9c6a36"); b.c(50, 50, 31, b.g("a", "#c7f06a", "#5fae22", 0.5, 0.5, 0.7), False); b.c(50, 50, 9, "#f4f7d2", False)
    for k in range(10):
        import math
        a = k * 36 * math.pi / 180; b.e(round(50 + 19 * math.cos(a), 1), round(50 + 19 * math.sin(a), 1), 1.8, 3, "#2b2b1a", False, k * 36 + 90)
    b.gl(34, 32, 9, 4, -35, .5); return b


# ---------------- tatlılar / yiyecek ----------------
def candy():
    b = B("candy"); b.p("M6,34 L28,46 L28,54 L6,66 C10,56 10,44 6,34z", "#ff7bbf"); b.p("M94,34 L72,46 L72,54 L94,66 C90,56 90,44 94,34z", "#ff7bbf")
    b.e(50, 50, 28, 22, b.g("a", "#ffc2e2", "#ee3f9a"))
    b.raw('<path d="M36,32 C30,44 30,56 36,68 M50,28 C46,44 46,56 50,72 M64,32 C58,44 58,56 64,68" fill="none" stroke="#fff" stroke-width="4" opacity=".55" stroke-linecap="round"/>'); b.gl(38, 40, 8, 4, -25); return b


def lollipop():
    b = B("lollipop"); b.r(46, 52, 8, 44, 4, "#f3f3f3"); b.c(50, 38, 32, b.g("a", "#ffb0d7", "#ec3f95"))
    b.raw('<path d="M50,38 m0,0 a4,4 0 1 1 6,3 a9,9 0 1 1 -14,-8 a15,15 0 1 1 24,12 a22,22 0 1 1 -34,-18" fill="none" stroke="#fff" stroke-width="5" opacity=".8" stroke-linecap="round"/>'); b.gl(34, 22, 9, 4, -35); return b


def cupcake():
    b = B("cupcake"); b.p("M22,52 L30,90 H70 L78,52z", b.lg("c", "#ffb3d1", "#e04f8f")); b.raw('<path d="M36,56 L38,88 M50,56 V88 M64,56 L62,88" stroke="#fff" opacity=".4" stroke-width="3"/>')
    b.p("M16,54 C10,36 28,28 34,34 C34,18 66,18 66,34 C72,28 90,36 84,54z", b.g("a", "#fff1f6", "#ff9cc3")); b.c(50, 16, 8, "#e53935"); b.gl(40, 34, 9, 4, -20, .7); return b


def donut():
    b = B("donut"); b.c(50, 50, 40, b.g("a", "#e9b078", "#b7712d")); b.p("M50,14 C74,14 88,32 86,50 C84,70 66,84 50,84 C30,84 14,68 14,50 C14,30 30,14 50,14z", b.g("b", "#ff9ec8", "#e84a8f"), False)
    b.c(50, 50, 11, "#1b1f2a"); b.raw('<g stroke-linecap="round" stroke-width="4"><path d="M30,32 l7,-3" stroke="#fff"/><path d="M62,28 l7,3" stroke="#ffe24d"/><path d="M72,50 l7,2" stroke="#6ee7ff"/><path d="M26,56 l6,4" stroke="#7dff9a"/><path d="M60,74 l6,-4" stroke="#fff"/></g>'); b.gl(34, 28, 9, 4, -30, .6); return b


def cookie():
    b = B("cookie"); b.c(50, 50, 40, b.g("a", "#f1c27a", "#b9782f"))
    for x, y, r in [(36, 36, 6), (62, 34, 5), (68, 58, 6), (40, 64, 6), (54, 50, 4.5), (28, 52, 4)]:
        b.c(x, y, r, "#5a3216", False)
    b.p("M80,24 a40,40 0 0 1 8,22 l-10,0 a10,10 0 0 0 -4,-12z", "#b9782f", False); b.gl(32, 28, 10, 4, -30, .6); return b


def burger():
    b = B("burger"); b.p("M14,44 C14,16 86,16 86,44z", b.g("a", "#f3b45e", "#c9772b")); b.raw('<g fill="#fff3c9"><ellipse cx="36" cy="30" rx="3" ry="1.6"/><ellipse cx="54" cy="26" rx="3" ry="1.6"/><ellipse cx="68" cy="33" rx="3" ry="1.6"/></g>')
    b.p("M12,46 H88 L82,54 L70,50 L58,56 L44,50 L30,56 L18,52z", "#5cc84a"); b.r(12, 56, 76, 12, 6, "#7a3b1d"); b.p("M12,70 H88 C88,84 80,88 70,88 H30 C20,88 12,84 12,70z", b.g("b", "#f3b45e", "#c9772b")); b.gl(32, 26, 9, 4, -15, .55); return b


def pizza():
    b = B("pizza"); b.p("M50,92 L8,26 C34,10 66,10 92,26z", b.g("a", "#ffd86b", "#f0a21b")); b.p("M8,26 C34,10 66,10 92,26 L90,32 C64,18 36,18 10,32z", "#d9822b")
    b.c(36, 36, 6, "#d8352b"); b.c(62, 34, 6, "#d8352b"); b.c(50, 56, 6, "#d8352b"); b.c(50, 74, 3.5, "#d8352b"); b.gl(30, 28, 8, 3, -15, .5); return b


def fries():
    b = B("fries")
    for i, (x, t) in enumerate([(24, 14), (36, 8), (48, 12), (60, 6), (72, 14)]):
        b.r(x - 4, t, 9, 52, 3, "#ffd75e")
    b.p("M16,48 H84 L76,92 H24z", b.lg("a", "#ff6a5c", "#cc2b2b")); b.raw('<rect x="38" y="58" width="24" height="18" rx="6" fill="#fff" opacity=".85"/>'); return b


# ---------------- mücevher / şekil ----------------
def diamond():
    b = B("diamond"); f = b.lg("a", "#b6f3ff", "#1fa3e0")
    b.p("M26,16 H74 L94,40 L50,90 L6,40z", f); b.p("M6,40 H94 M26,16 L38,40 L50,16 L62,40 L74,16 M38,40 L50,90 L62,40", "none", False); b.l("M6,40 H94 M26,16 L38,40 L50,16 L62,40 L74,16 M38,40 L50,90 L62,40", "#e9fbff", 2.5)
    b.p("M26,16 L38,40 L50,16z", "#ffffff", False, 'opacity=".45"'); b.gl(30, 28, 6, 3, -35, .9); return b


def star(name="star", hi="#fff08a", lo="#ffb300"):
    b = B(name); b.p("M50,8 L62,36 L92,38 L68,57 L77,88 L50,70 L23,88 L32,57 L8,38 L38,36z", b.g("a", hi, lo)); b.gl(40, 34, 7, 3.5, -40, .85); return b


def glowstar():
    b = star("glowstar", "#fffbd0", "#ffc21a"); b.raw('<g fill="#fff" opacity=".95"><path d="M84,10 l2.6,6.4 6.4,2.6 -6.4,2.6 -2.6,6.4 -2.6,-6.4 -6.4,-2.6 6.4,-2.6z"/><path d="M14,70 l2,4.8 4.8,2 -4.8,2 -2,4.8 -2,-4.8 -4.8,-2 4.8,-2z"/></g>'); return b


def crystal():
    b = B("crystal"); b.p("M30,86 H70 L76,94 H24z", "#8a5a2b"); b.c(50, 46, 34, b.g("a", "#e2c8ff", "#7b3fd8"))
    b.raw('<path d="M30,40 C36,30 48,28 58,32" fill="none" stroke="#fff" stroke-width="3" opacity=".6" stroke-linecap="round"/>'); b.raw('<path d="M44,56 l4,-9 4,9 -4,3z M62,44 l2.4,-5 2.4,5 -2.4,2z" fill="#fff" opacity=".8"/>'); b.gl(34, 30, 10, 5, -35, .8); return b


def eye():
    b = B("eye"); b.c(50, 52, 38, b.g("a", "#7ec4ff", "#1f5fd0")); b.c(50, 52, 27, "#fff", False); b.c(50, 52, 18, "#2a7de1", False); b.c(50, 52, 9, "#0d2a5c", False); b.gl(40, 44, 4, 3, -30, .9); return b


def coin():
    b = B("coin"); b.c(50, 50, 40, b.g("a", "#fff0a0", "#f0a500")); b.c(50, 50, 29, "none"); b.raw('<circle cx="50" cy="50" r="29" fill="none" stroke="#c77f00" stroke-width="4"/>')
    b.raw('<path d="M50,32 L55,45 L69,46 L58,55 L62,69 L50,61 L38,69 L42,55 L31,46 L45,45z" fill="#fff3b0" stroke="#c77f00" stroke-width="2.5" stroke-linejoin="round"/>'); b.gl(34, 30, 9, 4, -35, .7); return b


def puzzle():
    b = B("puzzle"); b.p("M14,30 H38 C34,16 52,12 54,26 C52,28 52,30 54,30 H74 V50 C88,44 94,62 78,64 C78,64 74,62 74,64 V84 H14z", b.g("a", "#9ee86a", "#3ca62a")); b.gl(30, 44, 10, 4, -20, .6); return b


def barrier():
    b = B("barrier"); b.r(10, 26, 80, 26, 6, "#fff"); b.raw('<path d="M10,52 L10,40 L24,26 H44 L18,52z M36,52 L62,26 H80 L54,52z M72,52 L90,34 V52z" fill="#ff6a2b"/>')
    b.raw('<rect x="10" y="26" width="80" height="26" rx="6" fill="none" class="o"/>'); b.r(18, 52, 8, 38, 2, "#6a6f7a"); b.r(74, 52, 8, 38, 2, "#6a6f7a"); return b


def bomb():
    b = B("bomb"); b.l("M62,22 C70,12 78,14 82,8", "#8a6a3a", 4); b.c(46, 58, 34, b.g("a", "#6a6f84", "#171a26")); b.r(36, 18, 22, 12, 3, "#4a4f60"); b.gl(34, 44, 9, 5, -35, .6)
    b.raw('<g fill="#ffd23f"><path d="M82,8 l3,-7 3,7 7,3 -7,3 -3,7 -3,-7 -7,-3z" /></g>'); return b


def balloon():
    b = B("balloon"); b.p("M50,8 C78,8 86,32 78,54 C72,68 58,76 50,78 C42,76 28,68 22,54 C14,32 22,8 50,8z", b.g("a", "#ff9aa8", "#e0263f")); b.p("M44,78 L56,78 L50,86z", "#c01a30")
    b.l("M50,86 C44,92 56,94 50,98", "#8a8f9a", 2.5); b.gl(34, 28, 8, 12, 25, .65); return b


def house():
    b = B("house"); b.r(18, 44, 64, 46, 3, b.lg("a", "#ffe7b8", "#e9b36a")); b.p("M8,48 L50,12 L92,48z", b.lg("b", "#ff7b6b", "#c9372b")); b.r(42, 62, 16, 28, 3, "#7a4a2a"); b.r(24, 54, 12, 12, 2, "#8fd3ff"); b.r(64, 54, 12, 12, 2, "#8fd3ff"); return b


def basket():
    b = B("basket"); b.l("M24,44 C24,10 76,10 76,44", "#9a6a2f", 7); b.p("M10,44 H90 L80,88 C79,92 76,94 72,94 H28 C24,94 21,92 20,88z", b.lg("a", "#e5b374", "#b97c35"))
    b.raw('<path d="M26,54 L30,88 M42,54 L44,90 M58,54 L56,90 M74,54 L70,88 M14,62 H86 M17,76 H83" stroke="#8a5a22" stroke-width="3" fill="none" opacity=".7"/>'); return b


def cart():
    b = B("cart"); b.l("M6,16 H20 L30,62 H80 L90,28 H24", "#6a7080", 6); b.p("M24,30 H90 L80,62 H30z", b.lg("a", "#ffd28a", "#f09a2b")); b.c(38, 80, 9, "#3d4350"); b.c(72, 80, 9, "#3d4350"); return b


def bag():
    b = B("bag"); b.l("M34,34 C34,6 66,6 66,34", "#7a3b1d", 6); b.p("M16,34 H84 L90,92 H10z", b.lg("a", "#ff9a8a", "#d9473a")); b.raw('<circle cx="40" cy="48" r="3" fill="#fff" opacity=".8"/><circle cx="60" cy="48" r="3" fill="#fff" opacity=".8"/>'); b.gl(28, 56, 6, 12, 10, .45); return b


def card():
    b = B("card"); b.r(20, 8, 60, 84, 9, b.lg("a", "#ffffff", "#e2e6f0")); b.raw('<path d="M50,30 L56,46 L72,47 L60,57 L64,73 L50,64 L36,73 L40,57 L28,47 L44,46z" fill="#ff5c7a"/>'); return b


# ---------------- toplar ----------------
def _soccer(b):
    b.raw('<path d="M50,36 L63,45 L58,60 H42 L37,45z" fill="#222" /><path d="M50,36 V22 M63,45 L76,40 M58,60 L66,72 M42,60 L34,72 M37,45 L24,40" stroke="#222" stroke-width="3" fill="none"/>')


def soccer(): return ball("soccer", "#ffffff", "#cfd6e4", _soccer)
def basketball(): return ball("basketball", "#ffb067", "#e0661a", lambda b: b.raw('<path d="M12,50 H88 M50,12 V88 M22,22 C40,36 40,64 22,78 M78,22 C60,36 60,64 78,78" stroke="#3a1c08" stroke-width="3" fill="none"/>'))
def tennis(): return ball("tennis", "#f0ff8a", "#a6cf1e", lambda b: b.raw('<path d="M20,20 C44,36 44,64 20,80 M80,20 C56,36 56,64 80,80" stroke="#fff" stroke-width="4" fill="none"/>'))
def baseball(): return ball("baseball", "#ffffff", "#d9dde8", lambda b: b.raw('<path d="M26,18 C40,34 40,66 26,82 M74,18 C60,34 60,66 74,82" stroke="#d8352b" stroke-width="3" fill="none" stroke-dasharray="4 4"/>'))
def volley(): return ball("volley", "#fff7d0", "#e8c25a", lambda b: b.raw('<path d="M14,40 C40,30 60,40 86,62 M30,14 C34,40 54,60 84,66 M60,12 C54,40 30,60 14,60" stroke="#3a7bd5" stroke-width="3.5" fill="none"/>'))
def eightball(): return ball("eightball", "#6a6f84", "#10121a", lambda b: b.raw('<circle cx="50" cy="44" r="15" fill="#fff"/><text x="50" y="51" font-size="20" font-weight="900" text-anchor="middle" fill="#111" font-family="Arial">8</text>'))
def football(): 
    b = B("football"); b.e(50, 50, 42, 26, b.g("a", "#d6894f", "#8a4a1f"), True, -30); b.raw('<g transform="rotate(-30 50 50)" stroke="#fff" stroke-width="3" fill="none"><path d="M40,50 H60 M44,46 V54 M50,46 V54 M56,46 V54"/><path d="M26,36 C22,44 22,56 26,64 M74,36 C78,44 78,56 74,64"/></g>'); b.gl(36, 38, 9, 4, -35, .6); return b
def pingpong():
    b = B("pingpong"); b.r(44, 56, 12, 36, 5, "#c9893f"); b.c(50, 34, 28, b.g("a", "#ff7b6b", "#c9372b")); b.gl(38, 22, 10, 5, -35, .6); b.c(78, 78, 9, b.g("b", "#fff", "#dfe3ee")); return b


# ---------------- hayvan yüzleri ----------------
def _face(name, hi, lo, ears, eyes="#1b1b2a", muzzle=None, nose="#2a1a1a", extra=None, behind=None):
    b = B(name)
    if behind: behind(b)
    ears(b, b.g("e", hi, lo))
    b.c(50, 56, 34, b.g("a", hi, lo))
    if muzzle: b.e(50, 68, 17, 13, muzzle, False)
    if extra: extra(b)
    b.c(36, 50, 5, eyes, False).c(64, 50, 5, eyes, False); b.c(38, 48, 1.8, "#fff", False).c(66, 48, 1.8, "#fff", False)
    b.e(50, 62, 5, 3.6, nose, False); b.raw('<path d="M44,70 Q50,75 56,70" fill="none" stroke="#2a1a1a" stroke-width="2.6" stroke-linecap="round"/>'); b.gl(34, 36, 8, 4, -30, .45); return b


def cat():
    return _face("cat", "#ffcf8a", "#e08a2e", lambda b, f: (b.p("M16,46 L18,10 L44,28z", f), b.p("M84,46 L82,10 L56,28z", f), b.p("M22,34 L22,18 L36,28z", "#ff9fb0", False), b.p("M78,34 L78,18 L64,28z", "#ff9fb0", False)),
                 muzzle="#fff1dc", nose="#e0607e", extra=lambda b: b.raw('<path d="M22,58 H34 M22,64 H34 M66,58 H78 M66,64 H78" stroke="#2a1a1a" stroke-width="2" opacity=".5"/>'))


def dog():
    return _face("dog", "#e9c08a", "#a8723a", lambda b, f: (b.e(20, 48, 11, 24, "#7a4a22", True, 15), b.e(80, 48, 11, 24, "#7a4a22", True, -15)), muzzle="#fff0d6", extra=lambda b: b.e(36, 48, 9, 8, "#7a4a22", False))


def bear():
    return _face("bear", "#c98a52", "#8a5428", lambda b, f: (b.c(22, 26, 12, f), b.c(78, 26, 12, f), b.c(22, 26, 6, "#e9b88a", False), b.c(78, 26, 6, "#e9b88a", False)), muzzle="#f0cfa6")


def bunny():
    return _face("bunny", "#ffffff", "#d8dcea", lambda b, f: (b.e(34, 18, 9, 22, f, True, -6), b.e(66, 18, 9, 22, f, True, 6), b.e(34, 20, 4, 15, "#ffb3c6", False, -6), b.e(66, 20, 4, 15, "#ffb3c6", False, 6)), nose="#ff7b9a", muzzle="#f4f6fb")


def panda():
    return _face("panda", "#ffffff", "#d3d8e6", lambda b, f: (b.c(20, 28, 12, "#22232e"), b.c(80, 28, 12, "#22232e")), eyes="#fff", nose="#22232e", muzzle="#fff",
                 extra=lambda b: (b.e(35, 50, 9, 12, "#22232e", False, 20), b.e(65, 50, 9, 12, "#22232e", False, -20)))


def frog():
    """A wide, flat-topped head with two big eyes bulging on top, a very wide smile and nostrils: reads as a frog, not a bear."""
    b = B("frog"); g = b.g("a", "#a8f070", "#35a82a"); belly = b.g("m", "#f4ffd0", "#c4ec8c")
    b.p("M8,60 C8,38 26,30 50,30 C74,30 92,38 92,60 C92,82 72,92 50,92 C28,92 8,82 8,60z", g)
    b.e(50, 80, 28, 11, belly, False)
    for x in (28, 72):
        b.c(x, 28, 16, g); b.c(x, 28, 11.5, "#ffffff"); b.c(x + (2 if x < 50 else -2), 30, 6, "#1b1b2a", False); b.c(x + (4 if x < 50 else 0), 27, 2.2, "#fff", False)
    b.raw('<path d="M18,64 Q50,90 82,64" fill="#7a1f3d" stroke="#2a1a1a" stroke-width="3" stroke-linejoin="round"/><path d="M30,72 Q50,84 70,72 Q50,78 30,72z" fill="#ff8fa3" opacity=".85"/>')
    b.raw('<path d="M18,64 Q50,90 82,64" fill="none" stroke="#1f5f1a" stroke-width="3" stroke-linecap="round"/>')
    b.c(43, 50, 2.2, "#1f5f1a", False); b.c(57, 50, 2.2, "#1f5f1a", False)
    b.e(20, 62, 6, 3.6, "#ff8fa3", False); b.e(80, 62, 6, 3.6, "#ff8fa3", False); b.gl(30, 44, 10, 4, -20, .5); return b


def fox():
    return _face("fox", "#ff9a4a", "#d8541a", lambda b, f: (b.p("M14,48 L16,8 L46,28z", f), b.p("M86,48 L84,8 L54,28z", f), b.p("M22,34 L22,18 L36,28z", "#2a1a1a", False), b.p("M78,34 L78,18 L64,28z", "#2a1a1a", False)),
                 muzzle="#fff4e6", extra=lambda b: b.p("M16,60 C30,64 40,78 50,84 C60,78 70,64 84,60 C80,80 62,92 50,92 C38,92 20,80 16,60z", "#fff4e6", False))


def lion():
    return _face("lion", "#ffd27a", "#e0952a", lambda b, f: (b.c(24, 30, 9, "#ffbf5a"), b.c(76, 30, 9, "#ffbf5a")), muzzle="#fff0cf", behind=lambda b: b.c(50, 54, 46, b.g("m", "#c9782b", "#7a3f14")))


def monkey():
    return _face("monkey", "#c98a52", "#8a5428", lambda b, f: (b.c(14, 52, 12, f), b.c(86, 52, 12, f), b.c(14, 52, 6, "#f0cfa6", False), b.c(86, 52, 6, "#f0cfa6", False)), muzzle="#f0cfa6",
                  extra=lambda b: b.e(50, 50, 25, 20, "#f0cfa6", False))


def caterpillar():
    b = B("caterpillar"); f = b.g("a", "#b8f06a", "#4cae2a")
    for x in (78, 62, 46, 30): b.c(x, 66, 15, f)
    b.c(18, 56, 20, b.g("h", "#d6ff8a", "#5cc02a")); b.c(12, 52, 4, "#1b1b2a", False); b.c(26, 52, 4, "#1b1b2a", False); b.l("M10,64 Q18,70 26,64", "#1b1b2a", 2.6); b.l("M10,36 Q6,26 12,22 M24,36 Q28,26 22,20", "#1b1b2a", 2.6); return b


# ---------------- doğa / uzay ----------------
def tree():
    b = B("tree"); b.r(43, 62, 14, 32, 3, "#8a5a2b"); g = b.g("a", "#7fe06a", "#2f9e3a"); b.c(50, 34, 26, g); b.c(30, 52, 22, g); b.c(70, 52, 22, g); b.gl(40, 26, 8, 4, -30, .5); return b


def cactus():
    b = B("cactus"); f = b.lg("a", "#7fe06a", "#2f9e3a"); b.r(36, 14, 28, 80, 14, f); b.p("M36,50 H24 C14,50 14,30 24,30 V40 H36z", f); b.p("M64,60 H76 C86,60 86,38 76,38 V50 H64z", f)
    b.raw('<g stroke="#e9ffd9" stroke-width="2.4" stroke-linecap="round" opacity=".8"><path d="M44,30 v4 M56,44 v4 M44,60 v4 M56,74 v4"/></g>'); b.c(50, 12, 5, "#ff6a9a"); return b


def clover():
    b = B("clover"); f = b.g("a", "#7fe06a", "#2f9e3a")
    for x, y in [(34, 34), (66, 34), (34, 62), (66, 62)]: b.c(x, y, 19, f)
    b.l("M50,50 C54,70 56,84 66,94", "#2a7a2a", 5); b.gl(30, 28, 6, 3, -30, .6); return b


def rock():
    b = B("rock"); b.p("M8,78 L16,44 L36,22 L64,24 L88,46 L94,78 C82,90 22,92 8,78z", b.g("a", "#d4d9e3", "#6a7080"))
    b.raw('<path d="M36,22 L44,50 L16,44z" fill="#fff" opacity=".42"/><path d="M44,50 L64,24 L72,58z" fill="#fff" opacity=".2"/><path d="M44,50 L72,58 L94,78 C80,88 40,90 24,84z" fill="#2a3050" opacity=".22"/><path d="M36,22 L44,50 L72,58 L64,24 M44,50 L24,84 M72,58 L88,46" fill="none" stroke="#fff" opacity=".35" stroke-width="2"/>')
    b.raw('<path d="M18,78 C30,66 40,72 50,70" fill="none" stroke="#5bd46a" stroke-width="5" stroke-linecap="round" opacity=".9"/>'); return b


def log():
    b = B("log"); b.r(12, 28, 76, 46, 20, b.lg("a", "#c98a52", "#8a5428")); b.e(80, 51, 14, 23, "#e9c08a"); b.raw('<ellipse cx="80" cy="51" rx="9" ry="15" fill="none" stroke="#a8723a" stroke-width="2.5"/><ellipse cx="80" cy="51" rx="3.5" ry="6" fill="none" stroke="#a8723a" stroke-width="2.5"/>'); return b


def flame():
    b = B("flame"); b.p("M50,6 C58,26 82,34 82,62 C82,82 68,94 50,94 C32,94 18,82 18,62 C18,48 28,40 34,28 C38,36 42,38 44,36 C44,24 46,14 50,6z", b.lg("a", "#ffb02e", "#e63b1a"))
    b.p("M50,44 C56,56 66,60 66,72 C66,84 58,90 50,90 C42,90 34,84 34,72 C34,60 44,56 50,44z", b.lg("b", "#fff3a0", "#ffb02e"), False); return b


def snowflake():
    b = B("snowflake"); b.raw('<g stroke="#bfe9ff" stroke-width="6" stroke-linecap="round" fill="none">' + "".join(f'<g transform="rotate({a} 50 50)"><path d="M50,10 V90"/><path d="M50,26 L40,18 M50,26 L60,18 M50,74 L40,82 M50,74 L60,82"/></g>' for a in (0, 60, 120)) + '</g>'); b.c(50, 50, 7, "#fff", False); return b


def snowman():
    b = B("snowman"); f = b.g("a", "#ffffff", "#c9d6ea"); b.c(50, 70, 26, f); b.c(50, 34, 19, f); b.c(43, 31, 3, "#1b1b2a", False); b.c(57, 31, 3, "#1b1b2a", False); b.p("M50,36 L66,40 L50,43z", "#ff8a2b", False)
    b.r(34, 12, 32, 6, 2, "#3a3f55"); b.r(40, 0, 20, 14, 3, "#3a3f55"); b.c(50, 62, 2.6, "#1b1b2a", False); b.c(50, 74, 2.6, "#1b1b2a", False); b.r(32, 50, 36, 6, 3, "#e0263f"); return b


def sun():
    b = B("sun"); b.raw('<g stroke="#ffb300" stroke-width="7" stroke-linecap="round">' + "".join(f'<path transform="rotate({a} 50 50)" d="M50,6 V16"/>' for a in range(0, 360, 45)) + '</g>'); b.c(50, 50, 28, b.g("a", "#fff3a0", "#ffb300")); b.gl(40, 40, 9, 4, -35, .8); return b


def moon():
    b = B("moon"); b.p("M64,10 C34,14 20,42 30,68 C40,90 70,94 90,76 C60,80 44,56 52,30 C54,22 58,16 64,10z", b.g("a", "#fff8c9", "#f0c64a")); return b


def planet():
    b = B("planet"); b.c(50, 50, 28, b.g("a", "#ffb07a", "#d9531e")); b.raw('<ellipse cx="50" cy="52" rx="46" ry="12" fill="none" stroke="#7a2f12" stroke-width="9" transform="rotate(-20 50 50)" opacity=".5"/><ellipse cx="50" cy="52" rx="46" ry="12" fill="none" stroke="#ffe0a0" stroke-width="5" transform="rotate(-20 50 50)"/>'); b.gl(38, 38, 9, 4, -35, .7); return b


def rocket():
    b = B("rocket"); b.p("M50,4 C72,20 74,50 68,74 H32 C26,50 28,20 50,4z", b.lg("a", "#ffffff", "#c9d2e6")); b.p("M30,60 L10,82 L32,76z", "#e0263f"); b.p("M70,60 L90,82 L68,76z", "#e0263f"); b.c(50, 40, 10, b.g("w", "#bfe9ff", "#2a7de1")); b.p("M38,74 H62 L50,98z", "#ffb300", False); b.p("M50,74 L46,74 L50,88 L54,74z", "#fff3a0", False); return b


# ---------------- araçlar ----------------
def car():
    b = B("car"); b.p("M8,64 L14,46 C16,40 22,38 28,38 H60 C66,38 70,42 74,48 L88,52 C92,54 94,58 94,64z", b.lg("a", "#ff7b6b", "#c9372b")); b.p("M30,42 H58 L66,52 H24z", "#bfe9ff", False); b.c(28, 68, 10, "#2b2f3a"); b.c(28, 68, 4, "#9aa3b2", False); b.c(74, 68, 10, "#2b2f3a"); b.c(74, 68, 4, "#9aa3b2", False); b.gl(34, 54, 10, 3, -5, .4); return b


def bus():
    b = B("bus"); b.r(8, 22, 84, 54, 10, b.lg("a", "#ffe066", "#f0a500")); b.raw('<g fill="#bfe9ff"><rect x="14" y="30" width="16" height="16" rx="3"/><rect x="34" y="30" width="16" height="16" rx="3"/><rect x="54" y="30" width="16" height="16" rx="3"/><rect x="74" y="30" width="12" height="22" rx="3"/></g>'); b.c(28, 78, 9, "#2b2f3a"); b.c(72, 78, 9, "#2b2f3a"); return b


def bike():
    b = B("bike"); tire = "#2f3446"; red = "#e0263f"

    def stroke(d, col, w, ol="#16103c"):
        b.body.append(f'<path d="{d}" fill="none" stroke="{ol}" stroke-width="{w + 4.5}" stroke-linecap="round" stroke-linejoin="round"/><path d="{d}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>')
    for cx in (24, 76):
        b.body.append(f'<path class="o" fill-rule="evenodd" fill="{tire}" d="M{cx - 19},68 a19,19 0 1,0 38,0 a19,19 0 1,0 -38,0 z M{cx - 12.5},68 a12.5,12.5 0 1,0 25,0 a12.5,12.5 0 1,0 -25,0 z"/>')
        b.body.append(f'<path d="M{cx - 11},68 H{cx + 11} M{cx},57 V79 M{cx - 8},60 L{cx + 8},76 M{cx + 8},60 L{cx - 8},76" stroke="#aab2c8" stroke-width="1.3" fill="none"/>')
        b.c(cx, 68, 3.6, "#cfd6e8")
    stroke("M24,68 L40,40 H64 L76,68", red, 5.4); stroke("M40,40 L50,68 H24", red, 5.4); stroke("M64,40 L58,28 M52,28 H66", "#3a3f52", 4); stroke("M40,40 L36,30 M29,30 H43", "#3a3f52", 4)
    b.c(50, 68, 4.4, "#cfd6e8"); b.gl(44, 42, 8, 1.6, -18, .7); return b


def heli():
    b = B("heli"); b.raw('<path d="M10,14 H90" stroke="#4a5068" stroke-width="5" stroke-linecap="round"/><path d="M50,14 V30" stroke="#4a5068" stroke-width="5"/>')
    b.p("M68,48 L96,40 L98,50 L70,60z", b.lg("t", "#6fb6ff", "#2a62d6")); b.raw('<path d="M94,30 L100,30 L99,56 L94,52z" fill="#ff5c6a" class="o"/>')
    b.e(46, 52, 34, 24, b.g("a", "#8cd0ff", "#2a62d6")); b.p("M22,52 C22,40 34,34 48,36 V62 C34,64 22,62 22,52z", "#e8f8ff")
    b.p("M22,52 C22,40 34,34 48,36 V50 C38,50 28,52 22,52z", "#ffffff", False); b.l("M20,80 H72 M32,72 V80 M58,72 V80", "#4a5068", 5); b.gl(52, 38, 14, 4, 0, .55); return b


def plane():
    b = B("plane"); body = b.lg("a", "#ffffff", "#b9c4dd"); wing = b.lg("w", "#6fb6ff", "#2a62d6")
    b.p("M60,40 L88,16 L96,16 L82,50z", wing); b.p("M60,60 L88,84 L96,84 L82,50z", wing)
    b.p("M18,50 C18,40 30,36 50,36 H80 C92,36 98,44 98,50 C98,56 92,64 80,64 H50 C30,64 18,60 18,50z", body)
    b.p("M18,50 L8,34 H20 L32,44z", "#ff5c6a"); b.p("M18,50 L8,66 H20 L32,56z", "#e0364a")
    for x in (40, 52, 64):
        b.raw(f'<rect x="{x}" y="43" width="7" height="8" rx="3" fill="#5aa8ff" stroke="#2a62d6" stroke-width="1.2"/>')
    b.p("M80,38 C90,38 95,43 96,48 C90,45 84,45 78,46z", "#8cd0ff", False); b.gl(52, 41, 14, 3, 0, .6); return b


def trophy():
    b = B("trophy"); b.l("M24,22 C6,22 8,50 28,52 M76,22 C94,22 92,50 72,52", "#e0a000", 5); b.p("M24,10 H76 V36 C76,56 64,62 56,64 V76 H64 V88 H36 V76 H44 V64 C36,62 24,56 24,36z", b.lg("a", "#fff08a", "#f0a500")); return b


def runner_fig():
    b = B("runner"); skin = b.g("s", "#ffe0bd", "#e8a46a"); shirt = b.lg("h", "#8cc4ff", "#2a62d6"); pants = b.lg("p", "#3a4a8a", "#1b2450")
    b.raw(f'<rect class="o" x="34" y="62" width="14" height="30" rx="7" fill="{pants}" transform="rotate(34 41 64)"/><rect class="o" x="52" y="62" width="14" height="30" rx="7" fill="{pants}" transform="rotate(-24 59 64)"/>')
    b.e(22, 90, 11, 6, "#ff5c6a", True, 10); b.e(78, 88, 11, 6, "#ff5c6a", True, -12)
    b.raw(f'<rect class="o" x="62" y="38" width="12" height="28" rx="6" fill="{skin}" transform="rotate(-52 68 40)"/><rect class="o" x="24" y="36" width="12" height="28" rx="6" fill="{skin}" transform="rotate(48 30 38)"/>')
    b.r(36, 34, 32, 36, 15, shirt); b.raw('<path d="M44,34 H60 L58,44 H46z" fill="#fff" opacity=".35"/>')
    b.c(52, 22, 16, skin); b.p("M36,20 C36,6 68,6 68,20 C60,14 46,14 36,20z", "#5a3a22"); b.c(58, 24, 2.4, "#1b1b2a", False); b.c(46, 24, 2.4, "#1b1b2a", False)
    b.raw('<path d="M47,31 Q52,35 57,31" fill="none" stroke="#a8421e" stroke-width="2.4" stroke-linecap="round"/><ellipse cx="42" cy="29" rx="3.4" ry="2" fill="#ff8fa3" opacity=".7"/><ellipse cx="62" cy="29" rx="3.4" ry="2" fill="#ff8fa3" opacity=".7"/>'); b.gl(44, 14, 6, 3, -20, .55); return b


def orbs():
    return {"orb_red": orb("orb_red", "#ff9a9a", "#d81f2a"), "orb_orange": orb("orb_orange", "#ffcf8a", "#ee7a10"), "orb_yellow": orb("orb_yellow", "#fff59a", "#f0b800"),
            "orb_green": orb("orb_green", "#9af09a", "#25a83a"), "orb_blue": orb("orb_blue", "#9ac9ff", "#2060d8"), "orb_purple": orb("orb_purple", "#d6aaff", "#7a2fd0"),
            "orb_brown": orb("orb_brown", "#d6a07a", "#7a4a22"), "orb_white": orb("orb_white", "#ffffff", "#c9d0e0"), "orb_black": orb("orb_black", "#6a6f84", "#12141c")}


_BUILD = {
    "apple": apple, "orange": orange, "lemon": lemon, "banana": banana, "grapes": grapes, "watermelon": watermelon, "strawberry": strawberry, "cherry": cherry, "kiwi": kiwi,
    "candy": candy, "lollipop": lollipop, "cupcake": cupcake, "donut": donut, "cookie": cookie, "burger": burger, "pizza": pizza, "fries": fries,
    "diamond": diamond, "star": star, "glowstar": glowstar, "crystal": crystal, "eye": eye, "coin": coin, "puzzle": puzzle, "barrier": barrier, "bomb": bomb, "balloon": balloon,
    "house": house, "basket": basket, "cart": cart, "bag": bag, "card": card,
    "soccer": soccer, "basketball": basketball, "tennis": tennis, "baseball": baseball, "volley": volley, "eightball": eightball, "football": football, "pingpong": pingpong,
    "cat": cat, "dog": dog, "bear": bear, "bunny": bunny, "panda": panda, "frog": frog, "fox": fox, "lion": lion, "monkey": monkey, "caterpillar": caterpillar,
    "tree": tree, "cactus": cactus, "clover": clover, "rock": rock, "log": log, "flame": flame, "snowflake": snowflake, "snowman": snowman, "sun": sun, "moon": moon, "planet": planet, "rocket": rocket,
    "runner": runner_fig, "car": car, "bus": bus, "bike": bike, "heli": heli, "plane": plane, "trophy": trophy,
}
ICONS = {k: v().svg(depth=True) for k, v in _BUILD.items()}      # every icon is painted with depth (Builder._vol)
ICONS.update({k: v.svg(depth=True) for k, v in orbs().items()})

_E = {
    "🍎": "apple", "🍏": "apple", "🍊": "orange", "🍋": "lemon", "🍌": "banana", "🍇": "grapes", "🍉": "watermelon", "🍓": "strawberry", "🍒": "cherry", "🥝": "kiwi",
    "🍬": "candy", "🍭": "lollipop", "🧁": "cupcake", "🍩": "donut", "🍪": "cookie", "🍔": "burger", "🍕": "pizza", "🍟": "fries",
    "💎": "diamond", "⭐": "star", "🌟": "glowstar", "🔮": "crystal", "🧿": "eye", "🪙": "coin", "🧩": "puzzle", "🚧": "barrier", "💣": "bomb", "🎈": "balloon",
    "🏠": "house", "🧺": "basket", "🛒": "cart", "👜": "bag", "🃏": "card",
    "⚽": "soccer", "🏀": "basketball", "🎾": "tennis", "⚾": "baseball", "🏐": "volley", "🎱": "eightball", "🏈": "football", "🏓": "pingpong",
    "🐱": "cat", "🐶": "dog", "🐕": "dog", "🐻": "bear", "🐰": "bunny", "🐼": "panda", "🐸": "frog", "🦊": "fox", "🦁": "lion", "🐵": "monkey", "🐛": "caterpillar",
    "🌳": "tree", "🌵": "cactus", "🍀": "clover", "🪨": "rock", "🪵": "log", "🔥": "flame", "❄": "snowflake", "⛄": "snowman", "☀": "sun", "🌙": "moon", "🪐": "planet", "🚀": "rocket",
    "🚗": "car", "🏃": "runner", "🏃‍♂": "runner", "🚌": "bus", "🚲": "bike", "🚴": "bike", "🚁": "heli", "✈": "plane", "🏆": "trophy",
    "🔴": "orb_red", "🟠": "orb_orange", "🟡": "orb_yellow", "🟢": "orb_green", "🔵": "orb_blue", "🟣": "orb_purple", "🟤": "orb_brown", "⚪": "orb_white", "⚫": "orb_black",
}


def norm(e: str) -> str:
    return e.replace("️", "")


EMOJI = {norm(k): v for k, v in _E.items()}
SUPPORTED = sorted(set(EMOJI))


def icon_name(e: str) -> str | None:
    return EMOJI.get(norm(e))


def icons_for(strings) -> dict:
    """Config'te geçen emoji dizeleri -> {emoji: svg}. Yalnız kullanılanlar gömülür."""
    out = {}
    for s in strings:
        n = icon_name(s)
        if n:
            out[norm(s)] = ICONS[n]
    return out


def collect_strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from collect_strings(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            yield from collect_strings(v)

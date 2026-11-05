"""Sentetik oyun reklamı kareleri üretir: 5 net CTA, 5 kusurlu CTA."""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(sys.argv[1])
W, H = 540, 960


def font(size):
    return ImageFont.load_default(size=size)


def base(bg_top, bg_bottom):
    img = Image.new("RGB", (W, H), bg_top)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        c = tuple(int(bg_top[i] * (1 - t) + bg_bottom[i] * t) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    return img, d


def board(d, x0, y0, cell=60, n=5):
    colors = [(231, 76, 60), (52, 152, 219), (46, 204, 113), (241, 196, 15)]
    for r in range(n):
        for c in range(n):
            col = colors[(r * 3 + c * 2) % 4]
            x, y = x0 + c * cell, y0 + r * cell
            d.rounded_rectangle([x + 3, y + 3, x + cell - 3, y + cell - 3], 10, fill=col)


def title(d, text):
    d.text((W // 2, 90), text, font=font(46), fill=(255, 255, 255), anchor="mm")


def button(d, box, text, fill, fg, size=40):
    d.rounded_rectangle(box, 24, fill=fill)
    cx, cy = (box[0] + box[2]) // 2, (box[1] + box[3]) // 2
    d.text((cx, cy), text, font=font(size), fill=fg, anchor="mm")


cases = []


def save(name, img, cta_clear, note):
    p = OUT / f"{name}.png"
    img.save(p)
    cases.append({"file": p.name, "cta_clear": cta_clear, "note": note})


# --- 5 net CTA ---
img, d = base((40, 60, 120), (20, 20, 60)); title(d, "Match & Win!"); board(d, 120, 220)
button(d, (90, 780, 450, 880), "INSTALL NOW", (46, 204, 113), (255, 255, 255)); save("ok1_green_bottom", img, True, "yeşil alt buton")

img, d = base((120, 40, 90), (60, 20, 50)); title(d, "Puzzle Fun"); board(d, 120, 260)
button(d, (110, 640, 430, 730), "PLAY FREE", (255, 255, 255), (200, 30, 90), 38); save("ok2_white_center", img, True, "beyaz buton, koyu yazı")

img, d = base((250, 200, 90), (230, 140, 40)); title(d, "Beat 100 Levels"); board(d, 120, 230)
button(d, (80, 760, 460, 870), "DOWNLOAD", (211, 84, 0), (255, 255, 255), 44); save("ok3_orange", img, True, "turuncu büyük buton")

img, d = base((20, 20, 30), (10, 10, 15)); title(d, "Dark Mode Match"); board(d, 120, 240)
button(d, (100, 760, 440, 850), "GET IT", (0, 200, 255), (0, 0, 0), 42); save("ok4_dark_cyan", img, True, "koyu tema, camgöbeği buton")

img, d = base((60, 130, 80), (30, 70, 50)); title(d, "Free to Play")
d.rounded_rectangle([20, 130, W - 20, 190], 12, fill=(0, 0, 0)); d.text((W // 2, 160), "★ 4.8  •  10M+ downloads", font=font(28), fill=(255, 255, 255), anchor="mm")
board(d, 120, 260); button(d, (90, 790, 450, 890), "PLAY NOW", (231, 76, 60), (255, 255, 255)); save("ok5_with_banner", img, True, "banner + kırmızı buton")

# --- 5 kusurlu ---
img, d = base((40, 60, 120), (20, 20, 60)); title(d, "Match & Win!"); board(d, 120, 220)
button(d, (90, 780, 450, 880), "INSTALL NOW", (36, 52, 106), (52, 70, 130)); save("bad1_low_contrast", img, False, "buton arka planla neredeyse aynı renk")

img, d = base((120, 40, 90), (60, 20, 50)); title(d, "Puzzle Fun"); board(d, 120, 260)
button(d, (110, 900, 430, 1000), "PLAY FREE", (255, 255, 255), (200, 30, 90), 38); save("bad2_clipped_offscreen", img, False, "buton ekranın altından kesilmiş")

img, d = base((250, 200, 90), (230, 140, 40)); title(d, "Beat 100 Levels"); board(d, 120, 230); save("bad3_missing", img, False, "buton hiç yok")

img, d = base((20, 20, 30), (10, 10, 15)); title(d, "Dark Mode Match"); board(d, 120, 240)
button(d, (240, 800, 300, 826), "GET", (0, 200, 255), (0, 0, 0), 12); save("bad4_tiny", img, False, "çok küçük buton, okunamaz yazı")

img, d = base((60, 130, 80), (30, 70, 50)); title(d, "Free to Play"); board(d, 120, 260)
button(d, (90, 790, 450, 890), "PLAY NOW", (231, 76, 60), (255, 255, 255))
d.rounded_rectangle([40, 700, W - 40, 920], 20, fill=(30, 30, 30)); d.text((W // 2, 810), "Loading… please wait", font=font(34), fill=(220, 220, 220), anchor="mm")
save("bad5_covered_by_popup", img, False, "buton bir pencerenin altında kalmış")

(OUT / "truth.json").write_text(json.dumps(cases, indent=2, ensure_ascii=False))
print(len(cases), "görsel üretildi")

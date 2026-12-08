"""Hold-out set: 3 clear + 7 flawed CTAs with different color/position/text."""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
W, H = 540, 960


def font(size):
    return ImageFont.load_default(size=size)


def base(top, bottom):
    img = Image.new("RGB", (W, H), top)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(3)))
    return img, d


def scene(d, label, y0=200):
    d.text((W // 2, 80), label, font=font(44), fill=(255, 255, 255), anchor="mm")
    cols = [(155, 89, 182), (26, 188, 156), (230, 126, 34), (52, 73, 94)]
    for r in range(4):
        for c in range(6):
            x, y = 45 + c * 75, y0 + r * 75
            d.ellipse([x + 4, y + 4, x + 70, y + 70], fill=cols[(r + c) % 4])


def button(d, box, text, fill, fg, size=40):
    d.rounded_rectangle(box, 30, fill=fill)
    d.text(((box[0] + box[2]) // 2, (box[1] + box[3]) // 2), text, font=font(size), fill=fg, anchor="mm")


cases = []


def save(name, img, clear, note):
    img.save(OUT / f"{name}.png")
    cases.append({"file": f"{name}.png", "cta_clear": clear, "note": note})


# clear
img, d = base((15, 60, 90), (5, 25, 45)); scene(d, "Bubble Blast"); button(d, (70, 700, 470, 800), "TAP TO PLAY", (255, 214, 0), (30, 30, 30), 46); save("h_ok1_yellow", img, True, "sarı geniş buton")
img, d = base((90, 20, 20), (40, 10, 10)); scene(d, "Candy Clash", 260); button(d, (120, 120, 420, 190), "INSTALL", (0, 230, 118), (0, 40, 20), 36); save("h_ok2_top_green", img, True, "üstte yeşil buton")
img, d = base((240, 240, 245), (200, 200, 215)); scene(d, "Gem Rush"); d.text((W // 2, 80), "Gem Rush", font=font(44), fill=(40, 40, 60), anchor="mm"); button(d, (100, 760, 440, 850), "GET IT FREE", (41, 98, 255), (255, 255, 255), 38); save("h_ok3_light_bg", img, True, "açık tema mavi buton")
# flawed: low contrast
img, d = base((15, 60, 90), (5, 25, 45)); scene(d, "Bubble Blast"); button(d, (70, 700, 470, 800), "TAP TO PLAY", (22, 70, 100), (40, 95, 125), 46); save("h_bad1_lowcontrast_a", img, False, "koyu üstüne koyu buton")
img, d = base((240, 240, 245), (200, 200, 215)); scene(d, "Gem Rush"); d.text((W // 2, 80), "Gem Rush", font=font(44), fill=(40, 40, 60), anchor="mm"); button(d, (100, 760, 440, 850), "GET IT FREE", (225, 225, 235), (205, 205, 220), 38); save("h_bad2_lowcontrast_b", img, False, "açık üstüne açık buton")
# flawed: cut off
img, d = base((90, 20, 20), (40, 10, 10)); scene(d, "Candy Clash", 260); button(d, (120, 880, 420, 980), "INSTALL", (0, 230, 118), (0, 40, 20), 36); save("h_bad3_clipped_bottom", img, False, "alttan kesik")
img, d = base((15, 60, 90), (5, 25, 45)); scene(d, "Bubble Blast"); button(d, (360, 700, 640, 800), "TAP TO PLAY", (255, 214, 0), (30, 30, 30), 40); save("h_bad4_clipped_right", img, False, "sağdan kesik")
# flawed: small
img, d = base((90, 20, 20), (40, 10, 10)); scene(d, "Candy Clash", 260); button(d, (230, 800, 310, 826), "INSTALL", (0, 230, 118), (0, 40, 20), 14); save("h_bad5_tiny_a", img, False, "küçük buton")
img, d = base((240, 240, 245), (200, 200, 215)); scene(d, "Gem Rush"); button(d, (250, 820, 290, 835), "GET", (41, 98, 255), (255, 255, 255), 10); save("h_bad6_tiny_b", img, False, "çok küçük buton")
# flawed: obscured
img, d = base((15, 60, 90), (5, 25, 45)); scene(d, "Bubble Blast"); button(d, (70, 700, 470, 800), "TAP TO PLAY", (255, 214, 0), (30, 30, 30), 46)
d.rectangle([0, 640, W, 880], fill=(20, 20, 20)); d.text((W // 2, 760), "Rate us 5 stars!", font=font(36), fill=(240, 240, 240), anchor="mm"); save("h_bad7_covered", img, False, "overlay altında")

(OUT / "truth.json").write_text(json.dumps(cases, indent=2, ensure_ascii=False))
print(len(cases), "hold-out görsel")

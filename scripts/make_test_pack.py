"""Test asset pack generator: "Jelly Critters". Original, code-drawn sticker-style visuals + synthesized sounds (all produced in this repo; no third-party copyright).
Output: test-assets/jelly-critters/ (filenames carry role/tag; studio loading screen fills role and tag from names automatically).
Usage: .venv/bin/python scripts/make_test_pack.py"""
import math
import random
import struct
import subprocess
import wave
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "test-assets" / "jelly-critters"
FONT = next((ROOT / "studio" / "assets" / "fonts" / "src").glob("*Fredoka*.ttf"), None)
S = 1024


# ------------------------------------------------------------ visuals
CUR = [None]


def canvas():
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); CUR[0] = im
    return im, ImageDraw.Draw(im)


def blend_ellipse(box, rgba):
    """Semi-transparent ellipse: blended over the shape (only where the shape is solid), does not create transparent holes."""
    ov = Image.new("RGBA", CUR[0].size, (0, 0, 0, 0)); ImageDraw.Draw(ov).ellipse(box, fill=rgba)
    a = ImageChops.multiply(ov.getchannel("A"), CUR[0].getchannel("A")); ov.putalpha(a); CUR[0].alpha_composite(ov)


def sticker(im, size):
    """White thick border + soft shadow: sticker look."""
    a = im.getchannel("A")
    edge = a.filter(ImageFilter.MaxFilter(41)).filter(ImageFilter.GaussianBlur(2))
    white = Image.new("RGBA", im.size, (255, 255, 255, 255)); white.putalpha(edge)
    shadow = Image.new("RGBA", im.size, (40, 20, 70, 255)); shadow.putalpha(edge.filter(ImageFilter.GaussianBlur(18)).point(lambda v: int(v * 0.35)))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.alpha_composite(shadow, (0, 14)); out.alpha_composite(white); out.alpha_composite(im)
    bbox = out.getbbox(); out = out.crop(bbox)
    side = max(out.size); sq = Image.new("RGBA", (side, side), (0, 0, 0, 0)); sq.alpha_composite(out, ((side - out.width) // 2, (side - out.height) // 2))
    return sq.resize((size, size), Image.LANCZOS)


def hi(d, x, y, rx, ry, a=150):
    blend_ellipse((x - rx, y - ry, x + rx, y + ry), (255, 255, 255, a))


def star(d, cx, cy, R, r, fill, rot=-90):
    pts = [(cx + (R if i % 2 == 0 else r) * math.cos(math.radians(rot + i * 36)), cy + (R if i % 2 == 0 else r) * math.sin(math.radians(rot + i * 36))) for i in range(10)]
    d.polygon(pts, fill=fill)


def face(d, cx, cy, mood="idle", eye="#2a1a2e", s=1.0):
    ex, ey = 120 * s, -10 * s
    if mood == "happy":
        for sx in (-1, 1):
            d.arc((cx + sx * ex - 40 * s, cy + ey - 30 * s, cx + sx * ex + 40 * s, cy + ey + 40 * s), 200, 340, fill=eye, width=int(16 * s))
        d.pieslice((cx - 70 * s, cy + 30 * s, cx + 70 * s, cy + 150 * s), 0, 180, fill="#7a2230"); d.pieslice((cx - 40 * s, cy + 90 * s, cx + 40 * s, cy + 150 * s), 0, 180, fill="#ff8aa0")
        for sx in (-1, 1):
            blend_ellipse((cx + sx * 190 * s - 36 * s, cy + 50 * s, cx + sx * 190 * s + 36 * s, cy + 100 * s), (255, 120, 150, 150))
    elif mood == "sad":
        for sx in (-1, 1):
            d.ellipse((cx + sx * ex - 26 * s, cy + ey - 26 * s + 14, cx + sx * ex + 26 * s, cy + ey + 26 * s + 14), fill=eye); hi(d, cx + sx * ex - 8 * s, cy + ey - 8 * s + 14, 9 * s, 9 * s, 230)
            d.line((cx + sx * ex - 40 * s, cy + ey - 50 * s + sx * -14, cx + sx * ex + 40 * s, cy + ey - 50 * s + sx * 14), fill=eye, width=int(12 * s))
        d.arc((cx - 60 * s, cy + 80 * s, cx + 60 * s, cy + 160 * s), 200, 340, fill=eye, width=int(14 * s))
        d.ellipse((cx + ex + 10 * s, cy + 50 * s, cx + ex + 44 * s, cy + 112 * s), fill="#8fd3ff")
    elif mood == "wow":
        for sx in (-1, 1):
            d.ellipse((cx + sx * ex - 40 * s, cy + ey - 46 * s, cx + sx * ex + 40 * s, cy + ey + 46 * s), fill="#fff"); d.ellipse((cx + sx * ex - 20 * s, cy + ey - 24 * s, cx + sx * ex + 20 * s, cy + ey + 24 * s), fill=eye); hi(d, cx + sx * ex - 8 * s, cy + ey - 10 * s, 8 * s, 8 * s, 255)
        d.ellipse((cx - 36 * s, cy + 60 * s, cx + 36 * s, cy + 150 * s), fill="#7a2230")
    else:
        for sx in (-1, 1):
            d.ellipse((cx + sx * ex - 28 * s, cy + ey - 34 * s, cx + sx * ex + 28 * s, cy + ey + 34 * s), fill=eye); hi(d, cx + sx * ex - 8 * s, cy + ey - 12 * s, 9 * s, 9 * s, 230)
        d.arc((cx - 50 * s, cy + 40 * s, cx + 50 * s, cy + 110 * s), 20, 160, fill=eye, width=int(12 * s))


def fox(mood):
    im, d = canvas()
    d.polygon([(250, 470), (270, 130), (480, 330)], fill="#ff8a3d"); d.polygon([(774, 470), (754, 130), (544, 330)], fill="#ff8a3d")
    d.polygon([(300, 400), (302, 220), (410, 330)], fill="#3a1d2e"); d.polygon([(724, 400), (722, 220), (614, 330)], fill="#3a1d2e")
    d.ellipse((330, 700, 694, 960), fill="#ff8a3d"); d.ellipse((410, 760, 614, 940), fill="#fff1dd")
    d.ellipse((190, 260, 834, 800), fill="#ff9a4d")
    d.pieslice((190, 470, 834, 830), 0, 180, fill="#fff1dd")
    d.ellipse((470, 520, 554, 580), fill="#3a1d2e")
    hi(d, 340, 340, 90, 46, 90)
    face(d, 512, 470, mood)
    return sticker(im, 384)


def strawberry():
    im, d = canvas(); d.pieslice((240, 220, 784, 900), 0, 180, fill="#ff4b63"); d.polygon([(240, 560), (784, 560), (512, 940)], fill="#ff4b63"); d.ellipse((240, 230, 784, 700), fill="#ff4b63")
    for x, y in [(380, 430), (520, 400), (650, 450), (440, 560), (590, 580), (510, 720)]:
        d.ellipse((x - 14, y - 24, x + 14, y + 24), fill="#ffe9a8")
    for a in (-60, -30, 0, 30, 60):
        d.polygon([(512, 250), (512 + 150 * math.sin(math.radians(a)) - 40, 130 + abs(a)), (512 + 150 * math.sin(math.radians(a)) + 40, 130 + abs(a))], fill="#3fbf4a")
    hi(d, 360, 380, 60, 100, 120); return sticker(im, 256)


def lemon():
    im, d = canvas(); d.ellipse((150, 300, 874, 760), fill="#ffe14d"); d.polygon([(110, 530), (200, 450), (200, 610)], fill="#ffd21f"); d.polygon([(914, 530), (824, 450), (824, 610)], fill="#ffd21f")
    d.arc((260, 380, 764, 700), 200, 340, fill="#fff8b0", width=18); hi(d, 360, 400, 100, 36, 140)
    d.polygon([(600, 300), (700, 220), (680, 330)], fill="#3fbf4a"); return sticker(im, 256)


def grapes():
    im, d = canvas(); pts = [(380, 380), (512, 380), (644, 380), (440, 520), (584, 520), (512, 660), (512, 520), (512, 800)]
    for x, y in pts[:7]:
        d.ellipse((x - 78, y - 78, x + 78, y + 78), fill="#9b5de5")
    d.ellipse((434, 722, 590, 878), fill="#9b5de5")
    for x, y in pts:
        hi(d, x - 24, y - 26, 16, 12, 170)
    d.line((512, 300, 560, 200), fill="#6b3f1d", width=22); d.polygon([(560, 220), (700, 170), (650, 290)], fill="#3fbf4a"); return sticker(im, 256)


def cherry():
    im, d = canvas(); d.line((340, 640, 420, 300, 610, 180), fill="#6b3f1d", width=20, joint="curve"); d.line((690, 660, 640, 300, 610, 180), fill="#6b3f1d", width=20, joint="curve")
    d.ellipse((190, 540, 490, 840), fill="#e0263f"); d.ellipse((540, 560, 840, 860), fill="#e0263f"); hi(d, 280, 620, 40, 26, 190); hi(d, 630, 640, 40, 26, 190)
    d.polygon([(610, 190), (760, 150), (720, 270)], fill="#3fbf4a"); return sticker(im, 256)


def critter(kind):
    im, d = canvas()
    base = {"cat": "#ffb347", "dog": "#c98a52", "bunny": "#ffffff", "frog": "#8ee05a"}[kind]
    if kind == "cat":
        d.polygon([(220, 480), (250, 160), (470, 330)], fill=base); d.polygon([(804, 480), (774, 160), (554, 330)], fill=base); d.polygon([(290, 400), (290, 250), (400, 330)], fill="#ff9fb0"); d.polygon([(734, 400), (734, 250), (624, 330)], fill="#ff9fb0")
    if kind == "dog":
        d.ellipse((140, 280, 330, 720), fill="#8a5428"); d.ellipse((694, 280, 884, 720), fill="#8a5428")
    if kind == "bunny":
        d.ellipse((290, 40, 460, 520), fill=base); d.ellipse((564, 40, 734, 520), fill=base); d.ellipse((335, 120, 415, 460), fill="#ffb3c6"); d.ellipse((609, 120, 689, 460), fill="#ffb3c6")
    if kind == "frog":
        d.ellipse((220, 190, 420, 390), fill=base); d.ellipse((604, 190, 804, 390), fill=base); d.ellipse((270, 240, 370, 340), fill="#fff"); d.ellipse((654, 240, 754, 340), fill="#fff")
        d.ellipse((300, 270, 340, 320), fill="#1b1b2a"); d.ellipse((684, 270, 724, 320), fill="#1b1b2a")
    d.ellipse((170, 280, 854, 900), fill=base)
    if kind != "frog":
        d.ellipse((330, 560, 694, 860), fill="#fff1e0" if kind != "bunny" else "#f4f6fb")
        for sx in (-1, 1):
            d.ellipse((512 + sx * 150 - 50, 480 - 50 + 10, 512 + sx * 150 + 50, 480 + 50 + 10), fill="#1b1b2a"); hi(d, 512 + sx * 150 - 14, 480 - 14, 14, 14, 230)
        d.ellipse((462, 600, 562, 660), fill="#e0607e" if kind != "dog" else "#2a1a1a")
        d.arc((420, 620, 512, 720), 10, 170, fill="#2a1a1a", width=10); d.arc((512, 620, 604, 720), 10, 170, fill="#2a1a1a", width=10)
        if kind == "cat":
            for sy in (590, 640):
                d.line((200, sy, 340, sy + 14), fill="#2a1a1a", width=7); d.line((684, sy + 14, 824, sy), fill="#2a1a1a", width=7)
    else:
        for sx in (-1, 1):
            d.ellipse((512 + sx * 150 - 38, 560 - 38, 512 + sx * 150 + 38, 560 + 38), fill="#1b1b2a")
        d.arc((330, 560, 694, 800), 20, 160, fill="#2a5a1a", width=16); d.ellipse((470, 480, 490, 500), fill="#2a5a1a"); d.ellipse((534, 480, 554, 500), fill="#2a5a1a")
    hi(d, 350, 360, 80, 36, 90)
    return sticker(im, 256)


def item_star():
    im, d = canvas(); star(d, 512, 540, 400, 170, "#ffd23f"); star(d, 512, 540, 280, 118, "#ffe98a"); hi(d, 400, 380, 60, 26, 190); return sticker(im, 256)


def item_coin():
    im, d = canvas(); d.ellipse((120, 120, 904, 904), fill="#f0a500"); d.ellipse((190, 190, 834, 834), fill="#ffd23f"); d.ellipse((250, 250, 774, 774), outline="#f0a500", width=22)
    star(d, 512, 520, 190, 80, "#f0a500"); hi(d, 360, 330, 90, 36, 170); return sticker(im, 256)


def item_heart():
    im, d = canvas(); d.ellipse((140, 200, 540, 600), fill="#ff4b8b"); d.ellipse((484, 200, 884, 600), fill="#ff4b8b"); d.polygon([(160, 470), (864, 470), (512, 900)], fill="#ff4b8b"); hi(d, 290, 330, 70, 34, 190); return sticker(im, 256)


def item_gem():
    im, d = canvas(); d.polygon([(300, 200), (724, 200), (900, 420), (512, 900), (124, 420)], fill="#4cc9f0"); d.polygon([(124, 420), (900, 420), (512, 900)], fill="#2a9fd6")
    d.line((124, 420, 900, 420), fill="#d8f6ff", width=14); d.line((300, 200, 400, 420, 512, 200, 624, 420, 724, 200), fill="#d8f6ff", width=14); hi(d, 330, 300, 60, 24, 200); return sticker(im, 256)


def hazard_bomb():
    im, d = canvas(); d.ellipse((160, 280, 864, 984), fill="#2f3447"); d.rectangle((420, 200, 604, 320), fill="#555b73"); d.line((560, 220, 700, 130, 780, 150), fill="#a77b3a", width=22)
    star(d, 810, 130, 70, 28, "#ffd23f", -90); hi(d, 330, 460, 90, 50, 120)
    d.ellipse((380, 600, 440, 660), fill="#ff4b4b"); d.ellipse((584, 600, 644, 660), fill="#ff4b4b"); d.arc((420, 700, 604, 800), 200, 340, fill="#ff4b4b", width=14); return sticker(im, 256)


def hazard_spike():
    im, d = canvas()
    for k in range(12):
        a = math.radians(k * 30); d.polygon([(512 + 280 * math.cos(a - .18), 512 + 280 * math.sin(a - .18)), (512 + 450 * math.cos(a), 512 + 450 * math.sin(a)), (512 + 280 * math.cos(a + .18), 512 + 280 * math.sin(a + .18))], fill="#e0263f")
    d.ellipse((232, 232, 792, 792), fill="#ff5a6e"); hi(d, 400, 400, 80, 40, 150); d.ellipse((380, 470, 440, 530), fill="#2a1a1a"); d.ellipse((584, 470, 644, 530), fill="#2a1a1a"); d.line((380, 440, 450, 470), fill="#2a1a1a", width=14); d.line((644, 440, 574, 470), fill="#2a1a1a", width=14)
    return sticker(im, 256)


def obstacle_rock():
    im, d = canvas(); d.polygon([(130, 820), (210, 440), (400, 260), (640, 290), (840, 480), (900, 820)], fill="#9aa3b8"); d.polygon([(400, 260), (440, 520), (210, 440)], fill="#b9c1d3"); d.polygon([(640, 290), (700, 560), (840, 480)], fill="#7d869b")
    d.line((440, 520, 520, 700), fill="#6a7388", width=12); hi(d, 360, 360, 50, 22, 120); return sticker(im, 256)


def obstacle_cactus():
    im, d = canvas(); f = "#3fbf4a"
    d.rounded_rectangle((400, 150, 624, 900), 110, fill=f); d.rounded_rectangle((170, 380, 270, 700), 50, fill=f); d.rectangle((210, 600, 440, 700), fill=f); d.rounded_rectangle((754, 300, 854, 620), 50, fill=f); d.rectangle((590, 520, 800, 620), fill=f)
    d.ellipse((470, 100, 554, 180), fill="#ff6aa0")
    for y in (300, 450, 600, 750): d.line((470, y, 470, y + 30), fill="#e9ffd9", width=8); d.line((560, y + 40, 560, y + 70), fill="#e9ffd9", width=8)
    return sticker(im, 256)


def background():
    W, H = 1080, 1920; im = Image.new("RGB", (W, H)); px = im.load(); d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H; c = (int(96 * (1 - t) + 190 * t), int(70 * (1 - t) + 92 * t), int(176 * (1 - t) + 170 * t))
        d.line((0, y, W, y), fill=c)
    rnd = random.Random(7)
    for _ in range(26):
        x, y, r = rnd.randint(0, W), rnd.randint(0, int(H * .5)), rnd.randint(40, 120); d.ellipse((x - r * 1.6, y - r * .6, x + r * 1.6, y + r * .6), fill=(214, 196, 245))
        d.ellipse((x - r, y - r * 1.0, x + r * .6, y), fill=(214, 196, 245))
    for k, (col, base, amp) in enumerate([("#9a5fb5", 1400, 140), ("#7d47a0", 1560, 120), ("#5f3585", 1720, 100)]):
        pts = [(0, H)] + [(x, base + math.sin(x / 170 + k * 1.7) * amp * .5) for x in range(0, W + 40, 40)] + [(W, H)]
        d.polygon(pts, fill=col)
    for k in range(9):
        x = 80 + k * 120; y = 1500 + (k % 3) * 120; d.line((x, y, x, y + 160), fill="#fff", width=8); d.ellipse((x - 44, y - 44, x + 44, y + 44), fill="#ff5c8a"); d.ellipse((x - 24, y - 24, x + 24, y + 24), fill="#fff"); d.ellipse((x - 10, y - 10, x + 10, y + 10), fill="#ff5c8a")
    return im


def logo():
    im = Image.new("RGBA", (1024, 520), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((20, 40, 1004, 480), 140, fill="#ff5c8a"); d.rounded_rectangle((20, 40, 1004, 260), 140, fill="#ff7aa6"); d.rounded_rectangle((20, 40, 1004, 480), 140, outline="#ffffff", width=14)
    f = ImageFont.truetype(str(FONT), 190) if FONT else ImageFont.load_default()
    d.text((512, 190), "JELLY", font=f, fill="#ffffff", anchor="mm"); d.text((512, 350), "CRITTERS", font=ImageFont.truetype(str(FONT), 150) if FONT else f, fill="#fff3a0", anchor="mm")
    return im.resize((384, 195), Image.LANCZOS)


# ------------------------------------------------------------ sounds (pure Python, 22.05 kHz)
SR = 22050


def write_wav(path, samples):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(b"".join(struct.pack("<h", max(-32767, min(32767, int(s * 32767)))) for s in samples))


def mix(parts, total):
    out = [0.0] * int(SR * total)
    for start, snd, vol in parts:
        o = int(SR * start)
        for i, v in enumerate(snd):
            if o + i < len(out): out[o + i] += v * vol
    peak = max(1e-6, max(abs(x) for x in out)); return [x / max(1, peak / 0.9) for x in out]


def marimba(f, dur=0.5, vol=1.0):
    n = int(SR * dur); return [vol * math.exp(-i / SR * 7) * (math.sin(2 * math.pi * f * i / SR) + 0.35 * math.sin(2 * math.pi * f * 4 * i / SR) * math.exp(-i / SR * 14) + 0.12 * math.sin(2 * math.pi * f * 9.2 * i / SR) * math.exp(-i / SR * 30)) for i in range(n)]


def bell(f, dur=0.6, vol=1.0):
    n = int(SR * dur); return [vol * math.exp(-i / SR * 5) * (math.sin(2 * math.pi * f * i / SR) + 0.5 * math.sin(2 * math.pi * f * 2.76 * i / SR) * math.exp(-i / SR * 8) + 0.25 * math.sin(2 * math.pi * f * 5.4 * i / SR) * math.exp(-i / SR * 14)) for i in range(n)]


def sweep(f0, f1, dur, vol=1.0, shape="sine", decay=3):
    n = int(SR * dur); ph = 0.0; out = []
    for i in range(n):
        f = f0 + (f1 - f0) * i / n; ph += 2 * math.pi * f / SR; s = math.sin(ph) if shape == "sine" else (1.0 if math.sin(ph) > 0 else -1.0)
        out.append(vol * s * math.exp(-i / SR * decay) * min(1, i / (SR * 0.004)))
    return out


def noise(dur, vol=1.0, lp=0.3, decay=9, seed=1):
    rnd = random.Random(seed); n = int(SR * dur); y = 0.0; out = []
    for i in range(n):
        y += (rnd.uniform(-1, 1) - y) * lp; out.append(vol * y * math.exp(-i / SR * decay))
    return out


def make_audio():
    NOTE = lambda m: 440 * 2 ** ((m - 69) / 12)
    snd = {
        "tap": mix([(0, marimba(NOTE(79), .18), 1)], .2), "pop": mix([(0, sweep(900, 220, .12, 1, decay=22), 1), (0, noise(.08, .5, .5, 40), 1)], .15),
        "coin": mix([(0, bell(NOTE(88), .4), 1), (.07, bell(NOTE(95), .6), 1)], .7), "match": mix([(i * .07, marimba(NOTE(m), .4), 1) for i, m in enumerate([72, 76, 79, 84])], .8),
        "flip": mix([(0, noise(.07, .6, .6, 30, 3), 1), (0.01, marimba(NOTE(67), .1), .5)], .12), "error": mix([(0, sweep(220, 110, .22, 1, "square", 6), .5), (.09, sweep(165, 80, .22, 1, "square", 6), .4)], .35),
        "win": mix([(i * .1, marimba(NOTE(m), .7), 1) for i, m in enumerate([72, 76, 79, 84, 88])] + [(.55, bell(NOTE(96), 1.0), .9)], 1.6), "jump": mix([(0, sweep(300, 900, .2, 1, decay=5), 1)], .25),
        "land": mix([(0, sweep(150, 60, .12, 1, decay=20), 1), (0, noise(.08, .4, .2, 30, 4), 1)], .15), "whoosh": mix([(0, noise(.3, 1, .12, 5, 5), 1)], .32),
        "pour": mix([(0, noise(.4, .8, .15, 4, 6), 1), (0, sweep(400, 800, .38, .3, decay=3), 1)], .42), "snap": mix([(0, noise(.03, .8, .8, 60, 8), 1), (0, marimba(NOTE(84), .2), .8)], .25),
        "bomb": mix([(0, noise(.6, 1, .08, 5, 9), 1), (0, sweep(110, 35, .5, 1, decay=5), 1)], .65),
        "cta": mix([(0, bell(NOTE(91), .5), .9), (.12, bell(NOTE(96), .6), .8), (.26, bell(NOTE(100), .9), .7)], 1.2),
        "lose": mix([(i * .28, marimba(NOTE(m), .7), 1) for i, m in enumerate([67, 65, 62, 55])] + [(.84, sweep(220, 150, .5, .5, "sine", 3), 1)], 1.6),
    }
    for k, v in snd.items():
        write_wav(OUT / f"{k}.wav", v)
    # background music: 4 bars, 100 BPM (9.6 sec), C major pentatonic; converted to MP3 (size limit 300 KB)
    beat = 0.6; parts = []; rnd = random.Random(11)
    prog = [0, 5, 7, 4]; scale = [0, 2, 4, 7, 9]
    for bar, root in enumerate(prog):
        t0 = bar * 4 * beat; r = 48 + root
        for b in range(4):
            parts.append((t0 + b * beat, marimba(NOTE(r), .55, .9), 0.55))
            parts.append((t0 + b * beat, sweep(130, 45, .09, 1, decay=30), 0.5)) if b in (0, 2) else None
            parts.append((t0 + b * beat + beat / 2, noise(.03, .5, .7, 60, b + bar), 0.25))
        for k in range(8):
            if rnd.random() < .75:
                m = 72 + root + scale[rnd.randrange(5)] + (12 if rnd.random() < .2 else 0); parts.append((t0 + k * beat / 2, bell(NOTE(m), .45, .8), 0.32))
        for o in (0, 4, 7):
            parts.append((t0, marimba(NOTE(60 + root + o), 2.3, .5), 0.2))
    parts = [p for p in parts if p]
    music = mix(parts, 4 * 4 * beat)
    write_wav(OUT / "music.wav", music)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(OUT / "music.wav"), "-codec:a", "libmp3lame", "-b:a", "96k", str(OUT / "music.mp3")], check=True)
    (OUT / "music.wav").unlink()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.iterdir():
        if old.is_file(): old.unlink()
    for mood in ("idle", "happy", "sad", "wow"):
        fox(mood).save(OUT / f"character__{mood}.png")
    for n, fn in [("strawberry", strawberry), ("lemon", lemon), ("grapes", grapes), ("cherry", cherry)]:
        fn().save(OUT / f"tile__group-a__{n}.png")
    for n in ("cat", "dog", "bunny", "frog"):
        critter(n).save(OUT / f"tile__group-b__{n}.png")
    for n, fn in [("star", item_star), ("coin", item_coin), ("heart", item_heart), ("gem", item_gem)]:
        fn().save(OUT / f"item__{n}.png")
    hazard_bomb().save(OUT / "hazard__bomb.png"); hazard_spike().save(OUT / "hazard__spike.png")
    obstacle_rock().save(OUT / "obstacle__rock.png"); obstacle_cactus().save(OUT / "obstacle__cactus.png")
    background().save(OUT / "background__candy-hills.png"); logo().save(OUT / "logo__jelly-critters.png")
    make_audio()
    print(len(list(OUT.iterdir())), "dosya ->", OUT)


if __name__ == "__main__":
    main()

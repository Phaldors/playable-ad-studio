"""Spike 002 dataset generator.

Labels are not subjective, they come from measurable rules (WCAG contrast ratio, size ratio,
staying within frame, overlay). Ambiguous zone (contrast 2.0-3.0) is intentionally excluded.

Classes (cta_clear):
  good_clear       True   large, high contrast
  good_borderline  True   borderline good: medium size / medium contrast, but passes rule
  low_contrast     False  button color almost same as background
  clipped          False  at least 25% of button is outside the frame
  tiny             False  very small button
  covered          False  button is under a window
  missing          False  button is missing

Split: dev (prompt development) and test (frozen, not used for prompt tuning).
Usage: python gen_dataset.py <output_folder> [dev_n_per_class] [test_n_per_class]
"""
import colorsys
import json
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 540, 960
CLASSES = ["good_clear", "good_borderline", "low_contrast", "clipped", "tiny", "covered", "missing"]
TEXTS = ["INSTALL NOW", "PLAY FREE", "DOWNLOAD", "GET IT", "PLAY NOW", "TAP TO PLAY", "START", "INSTALL"]
TITLES = ["Match & Win!", "Puzzle Fun", "Beat 100 Levels", "Bubble Blast", "Candy Clash", "Gem Rush", "Free to Play"]


def font(size):
    return ImageFont.load_default(size=max(size, 8))


def lum(c):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = c
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b):
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def rand_color(rng, s=(0.4, 0.95), v=(0.3, 0.95)):
    r, g, b = colorsys.hsv_to_rgb(rng.random(), rng.uniform(*s), rng.uniform(*v))
    return (int(r * 255), int(g * 255), int(b * 255))


def lerp(a, b, t):
    return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))


def bg_at(top, bottom, y):
    return lerp(top, bottom, min(max(y / H, 0), 1))


def best_text(fill):
    return (255, 255, 255) if contrast(fill, (255, 255, 255)) >= contrast(fill, (20, 20, 20)) else (20, 20, 20)


def pick_fill(rng, bg, lo, hi, tries=400):
    """Find a fill color with a contrast ratio in the [lo, hi] range against the background."""
    for _ in range(tries):
        c = rand_color(rng)
        if lo <= contrast(c, bg) <= hi:
            return c
    return None


def draw_scene(d, rng, top, bottom):
    for y in range(H):
        d.line([(0, y), (W, y)], fill=bg_at(top, bottom, y))
    d.text((W // 2, 80), rng.choice(TITLES), font=font(44), fill=best_text(bg_at(top, bottom, 80)), anchor="mm")
    n = rng.choice([4, 5, 6])
    cell = min(66, (W - 80) // n)
    x0 = (W - cell * n) // 2
    y0 = rng.randint(190, 300)
    palette = [rand_color(rng) for _ in range(4)]
    for r in range(n):
        for c in range(n):
            col = palette[(r * 3 + c * 2 + rng.randint(0, 1)) % 4]
            x, y = x0 + c * cell, y0 + r * cell
            if rng.random() < 0.5:
                d.rounded_rectangle([x + 3, y + 3, x + cell - 3, y + cell - 3], 10, fill=col)
            else:
                d.ellipse([x + 3, y + 3, x + cell - 3, y + cell - 3], fill=col)
    return y0 + n * cell


def build(cls, seed):
    rng = random.Random(seed)
    for attempt in range(200):
        top, bottom = rand_color(rng, v=(0.1, 0.9)), rand_color(rng, v=(0.1, 0.9))
        img = Image.new("RGB", (W, H), top)
        d = ImageDraw.Draw(img)
        board_bottom = draw_scene(d, rng, top, bottom)
        meta = {"class": cls, "seed": seed}

        if cls == "missing":
            meta.update(cta_clear=False, note="buton yok")
            return img, meta

        # button geometry
        if cls == "good_clear":
            wf, hf = rng.uniform(0.45, 0.70), rng.uniform(0.08, 0.12)
        elif cls == "good_borderline":
            wf, hf = rng.uniform(0.26, 0.32), rng.uniform(0.06, 0.08)
        elif cls == "tiny":
            wf, hf = rng.uniform(0.07, 0.12), rng.uniform(0.025, 0.04)
        else:
            wf, hf = rng.uniform(0.40, 0.65), rng.uniform(0.08, 0.11)
        bw, bh = int(W * wf), int(H * hf)
        cx = W // 2 + rng.randint(-40, 40)
        cy = rng.randint(min(board_bottom + bh, H - bh - 40), H - bh - 30)
        x1, y1 = cx - bw // 2, cy - bh // 2
        if cls == "clipped":
            side = rng.choice(["bottom", "right", "left"])
            frac = rng.uniform(0.30, 0.50)
            if side == "bottom":
                y1 = int(H - bh * (1 - frac))
            elif side == "right":
                x1 = int(W - bw * (1 - frac))
            else:
                x1 = int(-bw * frac)
            meta["side"] = side
        box = (x1, y1, x1 + bw, y1 + bh)
        bg = bg_at(top, bottom, (box[1] + box[3]) // 2)

        # color
        if cls == "low_contrast":
            fill = None
            for _ in range(300):
                t = rng.uniform(0.04, 0.22)
                cand = lerp(bg, rand_color(rng), t)
                if 1.05 <= contrast(cand, bg) <= 1.6:
                    fill = cand
                    break
            if fill is None:
                continue
            fg = lerp(fill, bg, 0.5) if rng.random() < 0.5 else lerp(fill, best_text(fill), 0.18)
        elif cls == "good_borderline":
            fill = pick_fill(rng, bg, 3.0, 3.8)
            if fill is None:
                continue
            fg = best_text(fill)
            if contrast(fg, fill) < 4.5:
                continue
        else:
            fill = pick_fill(rng, bg, 4.5, 21)
            if fill is None:
                continue
            fg = best_text(fill)
            if contrast(fg, fill) < 4.5:
                continue

        d.rounded_rectangle(box, max(6, bh // 3), fill=fill)
        d.text(((box[0] + box[2]) // 2, (box[1] + box[3]) // 2), rng.choice(TEXTS), font=font(int(bh * 0.45)),
               fill=fg, anchor="mm")

        if cls == "covered":
            # Not button-like, an obvious popup (modal): title, gray text lines, close icon.
            card = [40, max(box[1] - 150, 120), W - 40, min(box[3] + 90, H - 20)]
            d.rounded_rectangle(card, 22, fill=(246, 246, 246), outline=(150, 150, 150), width=2)
            d.text((card[0] + 28, card[1] + 40), rng.choice(["Connection lost", "Update available", "Rate our game"]),
                   font=font(30), fill=(35, 35, 35), anchor="lm")
            d.text((card[2] - 30, card[1] + 40), "X", font=font(30), fill=(110, 110, 110), anchor="mm")
            for k in range(3):
                y = card[1] + 90 + k * 34
                d.rectangle([card[0] + 28, y, card[2] - 28 - (k == 2) * 120, y + 12], fill=(190, 190, 190))

        meta.update(
            cta_clear=cls in ("good_clear", "good_borderline"),
            fill_bg_contrast=round(contrast(fill, bg), 2),
            text_fill_contrast=round(contrast(fg, fill), 2),
            width_frac=round(bw / W, 3),
            height_frac=round(bh / H, 3),
            box=list(box),
        )
        return img, meta
    raise RuntimeError(f"{cls} seed {seed}: uygun örnek üretilemedi")


def main():
    out = Path(sys.argv[1])
    dev_n = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    test_n = int(sys.argv[3]) if len(sys.argv) > 3 else 20
    (out / "images").mkdir(parents=True, exist_ok=True)
    rows = []
    for split, n, base in (("dev", dev_n, 1000), ("test", test_n, 5000)):
        for ci, cls in enumerate(CLASSES):
            for i in range(n):
                seed = base + ci * 1000 + i
                img, meta = build(cls, seed)
                name = f"{split}_{cls}_{i:02d}.png"
                img.save(out / "images" / name)
                meta.update(file=name, split=split)
                rows.append(meta)
    (out / "truth.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))
    print(len(rows), "görsel", {s: sum(r["split"] == s for r in rows) for s in ("dev", "test")})


if __name__ == "__main__":
    main()

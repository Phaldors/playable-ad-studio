"""Style consistency metric and gate for generated sprites. No ML model: six measurable properties of the picture itself.

Why: a LoRA is supposed to make new sprites look like the pack they join. "Looks consistent" must be a number that can fail a build.
How: each keyed (RGBA) sprite becomes a 6-number vector. A reference set (the pack's existing sprites, or the LoRA training sprites) gives a mean and a spread per number.
A candidate's distance is the root-mean-square z-score against that reference; the gate threshold is calibrated from the reference itself
(the 95th percentile of leave-one-out distances, times a margin), so it is not a magic number. `experiments/010-flagship-lora/consistency.py` measures how well this separates
LoRA output from base-model output; that result, with its limits, is in that folder's README.

Properties (all on subject pixels, alpha > 40):
  sat        mean HSV saturation                      (rich saturated colours)
  val        mean HSV value                           (overall brightness)
  outline    share of the subject's edge band darker than 30% luminance   (bold dark outline)
  gloss      share of subject pixels that are near white and bright       (glossy highlights)
  hues       number of hue bins (of 12) holding at least 3% of pixels    (palette breadth)
  edge       mean gradient magnitude inside the subject                  (flat vs painted detail)
"""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageFilter

FEATURES = ("sat", "val", "outline", "gloss", "hues", "edge")
MARGIN = 1.25
MIN_REF = 8                      # fewer reference sprites than this and the spread is meaningless: the gate refuses to judge


def features(img: Image.Image) -> dict | None:
    """6-number description of one RGBA sprite, or None for an empty one."""
    rgba = img.convert("RGBA").resize((256, 256), Image.LANCZOS)
    a = np.asarray(rgba.getchannel("A"), dtype=np.float32)
    mask = a > 40
    n = int(mask.sum())
    if n < 200:
        return None
    hsv = np.asarray(rgba.convert("RGB").convert("HSV"), dtype=np.float32) / 255.0
    h, s, v = hsv[..., 0][mask], hsv[..., 1][mask], hsv[..., 2][mask]
    lum = np.asarray(rgba.convert("L"), dtype=np.float32) / 255.0
    m_img = Image.fromarray((mask * 255).astype("uint8"))
    inner = np.asarray(m_img.filter(ImageFilter.MinFilter(9))) > 0
    band = mask & ~inner                                   # the outer ~4 px ring of the subject
    outline = float((lum[band] < 0.30).mean()) if band.sum() else 0.0
    gloss = float(((s < 0.25) & (v > 0.90)).mean())
    hist, _ = np.histogram(h[s > 0.15], bins=12, range=(0, 1))
    hues = int((hist / max(1, hist.sum()) >= 0.03).sum()) if hist.sum() else 0
    gy, gx = np.gradient(lum)
    edge = float(np.hypot(gx, gy)[inner].mean()) if inner.sum() else 0.0
    return {"sat": float(s.mean()), "val": float(v.mean()), "outline": outline, "gloss": gloss, "hues": float(hues), "edge": edge}


def _mat(fs: list[dict]) -> np.ndarray:
    return np.array([[f[k] for k in FEATURES] for f in fs], dtype=np.float64)


def _dist(x: np.ndarray, mu: np.ndarray, sd: np.ndarray) -> float:
    return float(np.sqrt(np.mean(((x - mu) / sd) ** 2)))


def reference(images: list[Image.Image]) -> dict:
    """Mean, spread and gate threshold of a reference set. Raises ValueError when the set is too small to define a style."""
    fs = [f for f in (features(i) for i in images) if f]
    if len(fs) < MIN_REF:
        raise ValueError(f"need at least {MIN_REF} usable reference sprites, got {len(fs)}")
    X = _mat(fs)
    mu = X.mean(0)
    sd = np.maximum(X.std(0, ddof=1), 0.05 * np.maximum(np.abs(mu), 0.2))      # floor: a property that never varies must not make every candidate "infinitely far"
    loo = []
    for i in range(len(X)):
        rest = np.delete(X, i, 0)
        m2, s2 = rest.mean(0), np.maximum(rest.std(0, ddof=1), 0.05 * np.maximum(np.abs(rest.mean(0)), 0.2))
        loo.append(_dist(X[i], m2, s2))
    thr = float(np.percentile(loo, 95)) * MARGIN
    return {"n": len(fs), "mean": dict(zip(FEATURES, map(float, mu))), "sd": dict(zip(FEATURES, map(float, sd))), "threshold": round(thr, 3),
            "loo_median": round(float(np.median(loo)), 3)}


def score(img: Image.Image, ref: dict) -> dict:
    """Distance of one sprite to the reference style. `consistent` is the gate verdict."""
    f = features(img)
    if f is None:
        return {"distance": None, "consistent": False, "reason": "empty sprite"}
    mu = np.array([ref["mean"][k] for k in FEATURES])
    sd = np.array([ref["sd"][k] for k in FEATURES])
    x = np.array([f[k] for k in FEATURES])
    z = (x - mu) / sd
    d = float(np.sqrt(np.mean(z ** 2)))
    worst = FEATURES[int(np.argmax(np.abs(z)))]
    return {"distance": round(d, 3), "consistent": d <= ref["threshold"], "threshold": ref["threshold"], "worst_property": worst, "z": {k: round(float(v), 2) for k, v in zip(FEATURES, z)}}


def auc(pos: list[float], neg: list[float]) -> float:
    """P(random 'inconsistent' distance > random 'consistent' distance), ties count half. 0.5 = no separation, 1.0 = perfect."""
    if not pos or not neg:
        return float("nan")
    w = sum((p > q) + 0.5 * (p == q) for p in pos for q in neg)
    return w / (len(pos) * len(neg))

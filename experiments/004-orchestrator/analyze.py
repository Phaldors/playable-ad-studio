"""Orkestratör testi özeti. Kullanım: python analyze.py"""
import collections
import json
import math
from pathlib import Path

HERE = Path(__file__).parent


def wilson(k, n, z=1.96):
    if n == 0:
        return 0, 0, 0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0, c - h), min(1, c + h)


def pct(k, n):
    p, lo, hi = wilson(k, n)
    return f"{p * 100:3.0f}% [{lo * 100:.0f}-{hi * 100:.0f}] ({k}/{n})"


print(f"{'model':24s} {'modül (kesin)':>22s} {'modül (esnek)':>22s} {'ilk denemede geçerli':>24s} {'onarımla geçerli':>22s} {'CTA metni':>16s} {'sn/brief':>9s}")
rows_by = {}
for d in sorted((HERE / "out").iterdir()):
    f = d / "results.json"
    if not f.exists():
        continue
    rows = json.loads(f.read_text())
    rows_by[d.name] = rows
    n = len(rows)
    strict = sum(r["pred"] == r["gold"] for r in rows)
    lenient = sum(r["pred"] == r["gold"] or r["pred"] in r["alt"] for r in rows)
    first = sum(bool(r["attempts"][0]["ok"]) for r in rows)
    final = sum(r.get("cfg") is not None for r in rows)
    cta = sum(bool(r.get("cta_fidelity")) for r in rows if r.get("cfg"))
    sec = sum(r["sec"] + r["pick_sec"] for r in rows) / n
    print(f"{d.name:24s} {pct(strict, n):>22s} {pct(lenient, n):>22s} {pct(first, n):>24s} {pct(final, n):>22s} {pct(cta, final):>16s} {sec:9.0f}")
print("\nModel başına: ort. deneme sayısı, kesilen yanıt, ort. düşünme karakteri, kapılardan geçen (varsa)")
for name, rows in rows_by.items():
    att = sum(len(r["attempts"]) for r in rows) / len(rows)
    trunc = sum(bool(r.get("truncated")) for r in rows)
    think = sum(r.get("thinking_chars", 0) + r.get("pick_thinking", 0) for r in rows) // len(rows)
    g = HERE / "out" / name / "gates.json"
    gs = ""
    if g.exists():
        gj = json.loads(g.read_text())
        gs = f"kapılar G1-G17: {sum(x['ok'] for x in gj)}/{len(gj)}"
    print(f"{name:24s} deneme={att:.2f} kesilen={trunc} düşünme={think} {gs}")
print("\nİlk denemede en sık hatalar (model başına)")
for name, rows in rows_by.items():
    c = collections.Counter()
    for r in rows:
        for e in r["attempts"][0]["errors"]:
            c[e.split(":")[0][:40] + " | " + e.split(":", 1)[-1].strip()[:50]] += 1
    print(name, c.most_common(4))
print("\nModül seçim hataları")
for name, rows in rows_by.items():
    print(name, [(r["id"], r["gold"], r["pred"]) for r in rows if r["pred"] != r["gold"]])

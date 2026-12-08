"""Summary table (with Wilson 95% interval) from out/<model>/results.json files."""
import collections
import json
import math
from pathlib import Path

OUT = Path(__file__).parent / "out"
MODELS = ["gemma4_26b", "qwen3_30b-a3b", "qwen3_30b-a3b_cap20000", "qwen3-coder_30b", "gpt-oss_20b", "gpt-oss_20b_cap20000",
          "qwen3-vl_8b-instruct", "qwen3-vl_32b-instruct"]
GATES = ["G1", "G2s", "G2d", "G3s_mraid", "G3s_ready", "G3d", "G4", "G5", "G6_kontrast", "G7", "G8", "G10", "G12", "G13", "G14", "Gp"]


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


print(f"{'model':24s} {'HTML çıktı':>22s} {'kapılar tam (net-kusur G6)':>30s} {'tam (G6 sıkı 3:1)':>26s} {'sn/üretim':>10s} {'tok/s':>6s} {'kesilen':>8s} {'düşünme':>8s}")
rows_by_model = {}
for m in MODELS:
    f = OUT / m / "results.json"
    if not f.exists():
        continue
    rows = json.loads(f.read_text())
    rows_by_model[m] = rows
    n = len(rows)
    html = sum(1 for r in rows if r.get("has_html"))
    ok = sum(1 for r in rows if r.get("all_pass"))
    strict = sum(1 for r in rows if r.get("all_pass_strict"))
    sec = sum(r["sec"] for r in rows if "sec" in r) / max(n, 1)
    tps = [r["tok_per_sec"] for r in rows if r.get("tok_per_sec")]
    trunc = sum(1 for r in rows if r.get("truncated"))
    think = sum(r.get("thinking_chars", 0) for r in rows) // max(n, 1)
    print(f"{m:24s} {pct(html, n):>22s} {pct(ok, n):>30s} {pct(strict, n):>26s} {sec:10.0f} {sum(tps) / max(len(tps), 1):6.0f} {trunc:>8d} {think:>8d}")

print("\nHTML üreten playable'larda kapı bazlı KALMA sayısı (portrait ve landscape birleşik; payda = HTML sayısı)")
print(f"{'kapı':14s}" + "".join(f"{m[:20]:>22s}" for m in rows_by_model))
for g in GATES:
    line = f"{g:14s}"
    for m, rows in rows_by_model.items():
        withhtml = [r for r in rows if r.get("has_html")]
        fails = sum(1 for r in withhtml if any(not v for k, v in r["gates"].items() if k.startswith(g)))
        line += f"{fails:>12d}/{len(withhtml):<9d}"
    print(line)

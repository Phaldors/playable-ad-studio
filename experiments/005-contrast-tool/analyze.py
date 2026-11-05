"""Spike 005 özeti: A (araçsız) vs B (kontrast aracı) onarım başarısı; eşleştirilmiş."""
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


def sign_test(b_only, a_only):
    n = b_only + a_only
    if n == 0:
        return 1.0
    k = max(b_only, a_only)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k, n + 1)) / 2 ** n)


for d in sorted((HERE / "out").iterdir()):
    f = d / "results.json"
    if not f.exists():
        continue
    rows = json.loads(f.read_text())
    n = len(rows)
    need = [r for r in rows if not r["first_ok"]]
    print(f"\n=== {d.name}: {n} brief; ilk denemede geçerli {pct(n - len(need), n)}; onarım gereken {len(need)} "
          f"(bunların {sum(r['first_contrast_error'] for r in need)}'inde kontrast hatası)")
    if not need:
        continue

    def valid_after(r, cond, k):  # k onarım turundan sonra geçerli mi
        return any(a["ok"] for a in r[cond][:k])
    for k in (1, 2):
        a = sum(valid_after(r, "A", k) for r in need)
        b = sum(valid_after(r, "B", k) for r in need)
        b_only = sum(valid_after(r, "B", k) and not valid_after(r, "A", k) for r in need)
        a_only = sum(valid_after(r, "A", k) and not valid_after(r, "B", k) for r in need)
        print(f"  {k} onarım turu sonrası: A (araçsız) {pct(a, len(need))}   B (araçlı) {pct(b, len(need))}   "
              f"yalnız B {b_only}, yalnız A {a_only}, işaret testi p={sign_test(b_only, a_only):.3f}")
    for c in "AB":
        att = [len(r[c]) for r in need]
        sec = sum(x["sec"] for r in need for x in r[c]) / len(need)
        print(f"  {c}: ort. onarım turu {sum(att) / len(att):.2f}, onarım süresi {sec:.1f} sn/brief")
    left = [(r["id"], r["B"][-1]["errors"][:1]) for r in need if not r["B"][-1]["ok"]]
    print("  B'de çözülemeyenler:", left[:5])

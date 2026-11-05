"""results/*.json dosyalarından model karşılaştırma tablosu üretir.

Kullanım: python analyze.py <veri_klasörü> [split=test] [prompt=v2]

Metrikler (hepsi tekrarlar birleştirilerek, Wilson %95 güven aralığıyla):
  - kusurlu sınıflarda yakalama (recall): kusurlu CTA'ya 'iyi değil' demek
  - iyi sınıflarda yanlış alarm: iyi CTA'yı reddetmek
  - tutarlılık: aynı görselde tüm tekrarların aynı cevabı vermesi
"""
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

DATA = Path(sys.argv[1])
SPLIT = sys.argv[2] if len(sys.argv) > 2 else "test"
VARIANT = sys.argv[3] if len(sys.argv) > 3 else "v2"
DEFECTS = ["low_contrast", "clipped", "tiny", "covered", "missing"]
GOODS = ["good_clear", "good_borderline"]


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"),) * 3
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0, c - h), min(1, c + h)


def fmt(k, n):
    p, lo, hi = wilson(k, n)
    return f"{p * 100:4.0f}% [{lo * 100:.0f}-{hi * 100:.0f}] ({k}/{n})"


files = sorted((DATA / "results").glob(f"*__{SPLIT}__{VARIANT}.json"))
if not files:
    sys.exit("sonuç dosyası yok")

summary = []
for f in files:
    blob = json.loads(f.read_text())
    rows = blob["rows"]
    valid = [r for r in rows if r["pred"] is not None]
    by_class = defaultdict(list)
    for r in valid:
        by_class[r["class"]].append(r)

    def correct(cls_list):
        k = sum(r["pred"] == r["truth"] for c in cls_list for r in by_class[c])
        n = sum(len(by_class[c]) for c in cls_list)
        return k, n

    # tutarlılık
    per_img = defaultdict(list)
    for r in valid:
        per_img[r["file"]].append(r["pred"])
    consistent = sum(len(set(v)) == 1 for v in per_img.values())

    ident = blob["identity"]
    name = ident["model"]
    print(f"\n=== {name}  digest={str(ident.get('digest'))[:12]}  {SPLIT}/{VARIANT}  tekrar={blob['repeats']} ===")
    print(f"  geçersiz/hatalı çağrı: {len(rows) - len(valid)}/{len(rows)}  ort. süre: "
          f"{sum(r['sec'] for r in valid) / max(len(valid), 1):.2f} sn")
    for c in GOODS + DEFECTS:
        k, n = correct([c])
        label = "yanlış alarm ↓ (doğru kabul)" if c in GOODS else "yakalama"
        print(f"  {c:16s} doğru: {fmt(k, n)}   [{label}]")
    kd, nd = correct(DEFECTS)
    kg, ng = correct(GOODS)
    print(f"  KUSURLU toplam yakalama: {fmt(kd, nd)}")
    print(f"  İYİ toplam doğru kabul : {fmt(kg, ng)}")
    print(f"  tutarlılık (tekrarlar aynı): {consistent}/{len(per_img)}")
    summary.append((name, kd / max(nd, 1), kg / max(ng, 1)))

print("\n--- özet (yakalama | iyi-kabul) ---")
for name, rec, acc in summary:
    print(f"  {name:20s} yakalama {rec * 100:3.0f}%   iyi-kabul {acc * 100:3.0f}%")

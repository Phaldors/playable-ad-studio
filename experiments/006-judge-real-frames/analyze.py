"""Spike 006 özeti: yargıcın gerçek playable karelerinde yakalama / iyi-kabul oranları (Wilson %95)."""
import collections
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).parent
FILE = HERE / "data" / (sys.argv[1] if len(sys.argv) > 1 else "results__qwen3-vl_32b-instruct.json")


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


res = json.loads(FILE.read_text())
rows = [r for r in res["rows"] if r["pred"] is not None]
bad_calls = len(res["rows"]) - len(rows)
print(f"{res['identity']['model']} digest={res['identity']['digest'][:12]} prompt={res['prompt']}  kare={len(res['rows'])} geçersiz çağrı={bad_calls} "
      f"ort. süre={sum(r['sec'] for r in rows) / max(len(rows), 1):.1f} sn\n")
by = collections.defaultdict(list)
for r in rows:
    by[r["class"]].append(r)
print("Sınıf bazında (yakalama = kusurlu kareyi reddetme; iyi-kabul = iyi kareyi kabul)")
for cls in ["good", "low_contrast", "tiny", "clipped", "covered", "missing"]:
    rs = by.get(cls, [])
    ok = sum((r["pred"] is True) if cls == "good" else (r["pred"] is False) for r in rs)
    print(f"  {cls:13s} {'iyi-kabul' if cls == 'good' else 'yakalama ':9s} {pct(ok, len(rs))}")
bad = [r for r in rows if r["class"] != "good"]
good = by.get("good", [])
print(f"\n  KUSURLU toplam yakalama: {pct(sum(r['pred'] is False for r in bad), len(bad))}")
print(f"  İYİ toplam doğru kabul : {pct(sum(r['pred'] is True for r in good), len(good))}")
print("\nYönelim bazında")
for o in ("p", "l"):
    b = [r for r in bad if r["orient"] == o]
    g = [r for r in good if r["orient"] == o]
    print(f"  {o}: yakalama {pct(sum(r['pred'] is False for r in b), len(b))}   iyi-kabul {pct(sum(r['pred'] is True for r in g), len(g))}")
print("\nModül bazında")
for m in sorted({r["module"] for r in rows}):
    b = [r for r in bad if r["module"] == m]
    g = [r for r in good if r["module"] == m]
    print(f"  {m:10s} yakalama {pct(sum(r['pred'] is False for r in b), len(b)):24s} iyi-kabul {pct(sum(r['pred'] is True for r in g), len(g))}")
print("\nHangi alt kontrol kusuru yakaladı (kusur sınıfı × alt kontrol 'false' oranı)")
for cls in ["low_contrast", "tiny", "clipped", "covered", "missing"]:
    rs = by.get(cls, [])
    cells = "  ".join(f"{f.replace('_', ' ')[:12]}:{sum(r['checks'][f] is False for r in rs)}/{len(rs)}" for f in
                      ["cta_present", "fully_inside_frame", "not_covered", "strong_contrast", "large_enough", "text_readable"])
    print(f"  {cls:13s} {cells}")
print("\nKaçırılan kusurlar (kusurlu ama kabul edilen):")
for r in bad:
    if r["pred"] is True:
        print("  ", r["file"], "|", (r["reason"] or "")[:90])
print("\nYanlış alarm (iyi ama reddedilen):")
for r in good:
    if r["pred"] is False:
        failed = [f for f, v in r["checks"].items() if v is False]
        print("  ", r["file"], "|", failed, "|", (r["reason"] or "")[:80])

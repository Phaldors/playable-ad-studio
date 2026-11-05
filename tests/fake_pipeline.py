"""Test için sahte üretim hattı: studio.pipeline'ın günlük biçimini ve çıktı yapısını taklit eder (model/tarayıcı yok).
Kullanım: python tests/fake_pipeline.py <brief.json> --out <runs> [--model M] [--judge-model M] [--no-judge]
Brief game_name == "FAIL" ise hata verir; "SLOW" ise uzun bekler (iptal testi)."""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("brief")
ap.add_argument("--out", required=True)
ap.add_argument("--model")
ap.add_argument("--judge-model")
ap.add_argument("--no-judge", action="store_true")
ap.add_argument("--lang")
a = ap.parse_args()
b = json.loads(Path(a.brief).read_text())
name = b["game_name"]
delay = 0.25
print(f"[modül] {b.get('preferred_module') or 'memory'} (0.1 sn): test", flush=True)
time.sleep(delay)
if name == "FAIL":
    print("hata: orkestratör başarısız oldu", file=sys.stderr, flush=True)
    sys.exit(2)
if name == "SLOW":
    time.sleep(60)
print("[config] deneme 1: geçerli", flush=True)
time.sleep(delay)
print("[kapılar] G1-G17 tamam", flush=True)
slug = name.lower().replace(" ", "-") + "-" + hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest()[:6]
out = Path(a.out) / slug
(out / "variants").mkdir(parents=True, exist_ok=True)
n = int(b.get("max_variants", 3))
variants = []
for i in range(n):
    vid = f"v{i:02d}"
    print(f"[varyant] {vid} [] ✓", flush=True)
    time.sleep(0.05)
    (out / "variants" / f"{vid}.html").write_text(f"<html><body style='background:#123'><h1 id='title'>{name} {vid}</h1></body></html>")
    (out / "variants" / f"{vid}.config.json").write_text(json.dumps({"module": "memory", "texts": {"title": name, "hook": "Find pairs!", "win": "Win", "cta": b["cta_text"]}, "theme": {}}))
    variants.append({"id": vid, "axes": [] if i == 0 else ["palette"], "diff": {}, "ok": True, "failed": []})
cfg = {"module": b.get("preferred_module") or "memory", "style": b.get("preferred_style") or "polished", "scene": b.get("preferred_scene") or "none",
       "font": b.get("preferred_font") or "rounded", "character": b.get("preferred_character") or "none"}
(out / "manifest.json").write_text(json.dumps({"status": "ok", "brief": b, "module": cfg["module"], "model": a.model or "fake", "attempts": [{}], "config": cfg,
                                               "gates": {"ok": True, "failed": []}, "variants": variants, "sec": 1.0}))
(out / "brief.json").write_text(json.dumps(b))
if not a.no_judge:
    print("[hat] inceleme hazırlığı (yasaklı ifade + hakem)…", flush=True)
    time.sleep(delay)
    (out / "review").mkdir(exist_ok=True)
    (out / "review" / "review.json").write_text(json.dumps({"judge_model": "fake", "variants": [{"id": v["id"], "brand_hits": [], "judge": {"hook_match": "yes", "reason": "ok", "model": "fake"}, "frames": [], "stale": False} for v in variants]}))
    for v in variants:
        print(f"  {v['id']} hook_match=yes brand_hits=0 1 sn", flush=True)
(out / "report.md").write_text(f"# Rapor: {name}\n\n**Durum:** ok\n\n| id | kapılar |\n| --- | --- |\n" + "".join(f"| {v['id']} | ✓ |\n" for v in variants))
print(f"\nDurum: ok  modül: {cfg['module']}  toplam: 1 sn\nRapor: {out}/report.md", flush=True)

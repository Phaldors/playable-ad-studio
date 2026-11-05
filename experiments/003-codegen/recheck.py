"""Kaydedilmiş HTML'leri güncel kapı kurallarıyla yeniden denetler (üretimi tekrarlamaz).
Kullanım: python recheck.py <model_klasörü_adı>   (örn. gemma4_26b)"""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

import gates

d = Path(__file__).parent / "out" / sys.argv[1]
rows = json.loads((d / "results.json").read_text())
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    for r in rows:
        f = d / f"{r['brief']}.html"
        if r.get("has_html") and f.exists():
            c = gates.check_file(b, f)
            r.update(all_pass=c["all_pass"], all_pass_strict=c["all_pass_strict"], gates=c["flat"], details=c["details"])
    b.close()
(d / "results.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))
print(sys.argv[1], "yeniden denetlendi; tüm kapıları geçen:", sum(1 for r in rows if r.get("all_pass")), "/", len(rows))

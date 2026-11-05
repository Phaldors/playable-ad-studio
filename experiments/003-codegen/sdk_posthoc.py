"""Kaydedilmiş HTML'lere sabit SDK bloğunu sonradan ekleyip kapıları yeniden çalıştırır (üretim yok).
Kullanım: python sdk_posthoc.py <model_klasörü_adı>  ->  out/<ad>_sdkposthoc/ (HTML + results.json)
Not: model kendi MRAID kodunu da yazmışsa çift çağrı olur; info_G3d_tek_cagri bunu gösterir."""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

import gates
from sdk import inject

src = Path(__file__).parent / "out" / sys.argv[1]
dst = Path(__file__).parent / "out" / (sys.argv[1] + "_sdkposthoc")
dst.mkdir(exist_ok=True)
rows = json.loads((src / "results.json").read_text())
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    for r in rows:
        f = src / f"{r['brief']}.html"
        if r.get("has_html") and f.exists():
            out = dst / f"{r['brief']}.html"
            out.write_text(inject(f.read_text()))
            c = gates.check_file(b, out)
            r.update(all_pass=c["all_pass"], all_pass_strict=c["all_pass_strict"], gates=c["flat"], details=c["details"])
    b.close()
(dst / "results.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))
ok = sum(1 for r in rows if r.get("all_pass"))
once = sum(1 for r in rows if r.get("has_html") and r["gates"].get("info_G3d_tek_cagri[p]"))
print(sys.argv[1], f"SDK sonrası tüm kapıları geçen: {ok}/{len(rows)}")

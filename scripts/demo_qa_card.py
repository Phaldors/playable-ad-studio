"""Builds demo/final/qa.html from REAL gate results (demo/final/rev/gates.json, written by `python scripts/demo_qa_card.py run`).
Usage: python scripts/demo_qa_card.py run     # re-renders v00/v04 of the Gleamberry run with the current code, runs all gates, writes gates.json + qa.html
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT = ROOT / "demo" / "final"
LABELS = {
    "G1_boyut": "File size", "G2s_harici_kaynak_yok": "No external resources", "G2d_harici_istek_yok": "No external requests", "G3s_mraid_open": "MRAID store call present",
    "G3s_ready_bekliyor": "Waits for MRAID ready", "G3d_cta_open": "CTA opens the store", "G4_yukleniyor_hatasiz": "Loads without errors", "G5_cta_cerceve_icinde": "CTA inside the frame",
    "G6_kontrast": "CTA contrast", "G7_boyut": "CTA size", "G8_ortulu_degil": "CTA not covered", "G10_ilk_dokunus": "First tap stays in the ad", "G12_ses_ilk_etkilesimde_sessiz": "Silent until first touch",
    "G13_webgl_yedek": "WebGL fallback", "G14_yuklenme_suresi": "Load time", "Gp_oynanabilir": "Playable: reacts to touch", "G21_tahta_gorunur": "Board visible", "G22_hud_gorunur": "HUD visible", "G23_tahta_ortulu_degil": "Board not covered", "G24_ham_metin_yok": "No raw debug text", "info_G18_metin_tasmiyor": "Text fits",
    "info_G19_viewports": "Other screen sizes", "info_G20_renk_koru": "Colour-blind check", "info_G3d_tek_cagri": "Single store call", "info_G6_siki_3to1": "Strict 3:1 contrast",
}


def run():
    from playwright.sync_api import sync_playwright
    from studio import gates
    from studio.config import validate_config
    from studio.render import render_html
    R = ROOT / "runs" / "gleamberry-match-4fe87b" / "variants"; (OUT / "rev").mkdir(parents=True, exist_ok=True); res = {}
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        for v in ("v00", "v04"):
            c, err = validate_config(json.loads((R / f"{v}.config.json").read_text())); assert not err, err
            f = OUT / "rev" / f"{v}.html"; f.write_text(render_html(c))
            r = gates.check_file(b, str(f)); flat = r["flat"]
            res[v] = {"strict": r["all_pass_strict"], "ok": sum(1 for x in flat.values() if x), "n": len(flat), "flat": flat}
            print(v, "strict", r["all_pass_strict"], f"{res[v]['ok']}/{res[v]['n']}", [k for k, x in flat.items() if not x])
        b.close()
    (OUT / "rev" / "gates.json").write_text(json.dumps(res, indent=1)); build(res["v04"])


def build(r):
    groups = {}
    for k, ok in r["flat"].items():
        base = k.split("[")[0]; groups.setdefault(base, []).append(ok)
    items = []
    for base in sorted(groups, key=lambda x: (x.startswith("info_"), x)):
        ok = all(groups[base]); sides = "" if "[" not in "".join(k for k in r["flat"] if k.startswith(base + "[")) else " · portrait + landscape"
        items.append(f'<div class="it {"ok" if ok else "bad"}"><i>{"✓" if ok else "✕"}</i><b>{LABELS.get(base, base)}</b><small>{sides.strip(" ·") if sides else "once"}</small></div>')
    html = """<!doctype html><html><head><meta charset="utf-8"><title>qa</title><style>
html,body{margin:0;min-height:100vh;font-family:ui-rounded,"SF Pro Rounded",-apple-system,Helvetica,Arial,sans-serif;background:linear-gradient(180deg,#8fe0ff 0%,#47b0ff 48%,#2f7be8 100%) fixed;overflow:hidden}
#cap{position:absolute;left:50%;top:26px;transform:translateX(-50%);background:#fff;color:#17306b;font-weight:800;font-size:30px;line-height:1.15;padding:12px 28px;border-radius:34px;box-shadow:0 5px 0 #17489f,0 12px 20px rgba(10,30,100,.28);z-index:5;text-align:center;max-width:92vw}
.card{position:absolute;left:50%;top:50%;transform:translate(-50%,-46%);width:min(1120px,92vw);background:#fff;border:5px solid #fff;border-radius:26px;box-shadow:0 7px 0 #17489f,0 18px 28px rgba(10,30,100,.32);padding:26px 30px}
h2{margin:0;color:#17306b;font-size:34px;display:flex;gap:16px;align-items:center;flex-wrap:wrap}
.pill{animation:pp 1.1s ease-in-out infinite;background:#22b35f;color:#06301a;border-radius:999px;padding:4px 18px;font-size:26px;border:3px solid #fff;box-shadow:0 0 0 2px #16409a}
@keyframes pp{50%{transform:scale(1.05)}}
p{margin:6px 0 18px;color:#4e6aa3;font-size:19px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:10px 14px}
.it{display:flex;align-items:center;gap:10px;background:#f2f8ff;border:2px solid #b9d9ff;border-radius:14px;padding:8px 12px;opacity:0;transform:translateY(8px);transition:opacity .25s,transform .25s}
.it.show{opacity:1;transform:none}
.it i{font-style:normal;font-weight:900;width:28px;height:28px;border-radius:50%;display:flex;align-items:center;justify-content:center;color:#fff;font-size:18px;flex:none}
.it.ok i{background:#1f9d57}.it.bad i{background:#d6334a}
.it b{color:#17306b;font-size:19px;flex:1}.it small{color:#4e6aa3;font-size:13px;text-align:right;max-width:110px}
</style></head><body><div id="cap">Automated checks. Human decisions.</div>
<div class="card"><h2>Variant v04 after the revision <span class="pill">%OK% / %N% checks pass</span></h2>
<p>Real Chrome run of the revised variant: portrait + landscape, 17 gates, a playability check and informational checks.</p>
<div class="grid">%ITEMS%</div></div>
<script>var els=[].slice.call(document.querySelectorAll('.it')); els.forEach(function(e,i){ setTimeout(function(){ e.classList.add('show'); }, 250 + i * 70); });</script></body></html>"""
    (OUT / "qa.html").write_text(html.replace("%OK%", str(r["ok"])).replace("%N%", str(r["n"])).replace("%ITEMS%", "".join(items)))
    print("qa.html yazildi:", r["ok"], "/", r["n"])


if __name__ == "__main__":
    if sys.argv[1:] == ["run"]:
        run()
    else:
        build(json.loads((OUT / "rev" / "gates.json").read_text())["v04"])

"""Spike 008 analizi: oyun ilerlemesi, kusur yakalama, yanlış alarm, tekrar oynatma; FREEZE.json'daki hipotezlere karşı."""
import json, re
from pathlib import Path
DATA = Path(__file__).parent / "data"
R = [json.loads(l) for l in (DATA / "results.jsonl").read_text().splitlines() if l.strip()]
MODELS = sorted({r["model"] for r in R}, key=lambda m: ("8b" not in m, m))
short = lambda m: m.split(":")[1].split("-")[0]  # noqa: E731


def prog(s):
    m = re.match(r"\s*(\d+)\s*/\s*(\d+)", s or "")
    return int(m.group(1)) / int(m.group(2)) if m and int(m.group(2)) else None


games = [r for r in R if r["kind"] == "game"]
defects = [r for r in R if r["kind"] == "defect"]
names = sorted({r["name"] for r in games})
print(f"koşu sayısı: {len(R)} ({len(games)} oyun, {len(defects)} kusur)\n")
print("== OYUN İLERLEMESİ (skor metni a/b; sonuç; adım; süre)")
print(f"{'modül':12s}" + "".join(f"{short(m):>34s}" for m in MODELS))
for n in names:
    row = f"{n:12s}"
    for m in MODELS:
        r = next((x for x in games if x["model"] == m and x["name"] == n), None)
        row += f"{(r['outcome'] + ' ' + str(r['final_score']) + ' ' + str(r['steps']) + 'ad ' + str(round(r['sec'])) + 's') if r else '—':>34s}"
    print(row)
print()
for m in MODELS:
    g = [r for r in games if r["model"] == m]
    won = sum(r["outcome"] == "won" for r in g)
    ps = [p for p in (prog(r["final_score"]) for r in g) if p is not None]
    print(f"{short(m)}: kazanılan {won}/{len(g)}, ortalama ilerleme {100 * sum(ps) / max(len(ps), 1):.0f}%, ortalama süre {sum(r['sec'] for r in g) / max(len(g), 1):.0f} sn/oyun, hata {sum(r['outcome'] == 'error' for r in g)}")

print("\n== KUSUR YAKALAMA (beklenen araç bulgusu | bulunan araç bulguları | ajan iddiası sayısı)")
for n in sorted({r["name"] for r in defects}):
    row = f"{n:20s}"
    for m in MODELS:
        r = next((x for x in defects if x["model"] == m and x["name"] == n), None)
        if r:
            hit = (r["expected"] in r["tool_issues"]) if r["expected"] else None
            row += f"  {short(m)}: {'ARANDI-BULDU' if hit else ('KAÇIRDI' if hit is False else 'zor vaka')} araç={r['tool_issues']} iddia={len(r['agent_claims'])}"
    print(row)
easy = [r for r in defects if r["expected"]]
print()
for m in MODELS:
    e = [r for r in easy if r["model"] == m]
    print(f"{short(m)}: kolay kusurlarda araç bulgusu {sum(r['expected'] in r['tool_issues'] for r in e)}/{len(e)}")

print("\n== YANLIŞ ALARM (temiz 8 oyun: araç bulgusu)")
fp = [(r["model"], r["name"], r["tool_issues"]) for r in games if r["tool_issues"]]
print(f"araç bulgusu çıkan temiz koşu: {len(fp)}/{len(games)}", fp)

print("\n== TEKRAR OYNATMA (aynı son skor)")
rp = [r for r in R if r.get("replay")]
same = sum(1 for r in rp if r["replay"]["same_final_score"])
print(f"aynı skor: {same}/{len(rp)}" + "".join(f"\n  farklı: {r['model']} {r['kind']}/{r['name']} {r['replay']}" for r in rp if not r["replay"]["same_final_score"]))
ver = [(i, r) for r in R for i in (r.get("reproduced") or [])]
print(f"araç bulguları tekrar oynatmada yeniden üretildi: {sum(1 for i, _ in ver if i)}/{len(ver)}")

print("\n== AJAN İDDİALARI (doğrulanmamış; ilk 12)")
for r in R:
    for c in r["agent_claims"][:2]:
        print(f"  {short(r['model'])} {r['kind']}/{r['name']}: {c[:110]}")

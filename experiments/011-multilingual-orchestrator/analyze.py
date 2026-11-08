"""results.json -> results.md (tablolar + Wilson %95 aralıkları + dil kontrolü)."""
import json
import math
import re
from pathlib import Path

HERE = Path(__file__).parent
R = json.loads((HERE / "out/results.json").read_text())
STOP = {
    "en": "the a an and to of you your it is are can be find all in on at this that with for how fast do not don't more only just let's".split(),
    "tr": "ve bir bu için ile de da mi mı mu mü sen senin hepsini tüm her ne kadar kaç daha çok en gibi ama yok var oldu başla bul".split(),
    "es": "el la los las un una y de del que en con para por tu tus puedes todo todas más muy solo ya al se lo es".split(),
    "de": "der die das den dem ein eine und zu mit für du dein dich alle alles wie viele nur noch ist sind auf im nicht".split(),
}


def words(t):
    return re.findall(r"[a-zA-ZçğıöşüÇĞİÖŞÜáéíóúñ¿¡äöüßÄÖÜ']+", (t or "").lower())


def lang_of(text):
    w = words(text)
    hits = {l: sum(1 for x in w if x in S) for l, S in STOP.items()}
    best = max(hits.values())
    if best == 0:
        return "undetermined"
    top = [l for l, v in hits.items() if v == best]
    return top[0] if len(top) == 1 else "undetermined"


def wilson(k, n, z=1.96):
    if n == 0:
        return (0, 0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0, c - h), min(1, c + h))


def pct(k, n):
    lo, hi = wilson(k, n)
    return f"{k}/{n} = {100 * k / n:.0f}% ({100 * lo:.0f}–{100 * hi:.0f})" if n else "–"


L = ["# Results (experiment 011)", "", "95% Wilson intervals in brackets. n = number of briefs per language.", "",
     "| language | valid first try | valid ≤ 2 repairs | mean attempts | s / brief | module = gold | hook+win in target language | undetermined | other language |",
     "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
for lang in ["en", "tr", "es", "de"]:
    rows = [r for r in R.values() if r["lang"] == lang]
    n = len(rows)
    ok = [r for r in rows if r["status"] == "ok"]
    ft = sum(1 for r in rows if r.get("first_try"))
    att = sum(r.get("attempts", 0) for r in rows) / max(1, n)
    sec = sum(r["sec"] for r in rows) / max(1, n)
    mg = sum(1 for r in ok if r["module"] == r["gold"] or r["module"] in r["alt"])
    cls = [lang_of(f"{r.get('hook') or ''} {r.get('win') or ''}") for r in ok]
    L.append(f"| {lang} | {pct(ft, n)} | {pct(len(ok), n)} | {att:.2f} | {sec:.1f} | {pct(mg, len(ok))} | {pct(sum(1 for c in cls if c == lang), len(ok))} | "
             f"{sum(1 for c in cls if c == 'undetermined')} | {sum(1 for c in cls if c not in (lang, 'undetermined'))} |")
L += ["", "## Failures and repairs (all languages)", ""]
bad = [r for r in R.values() if r["status"] != "ok"]
L.append(f"- Runs that did not end `ok`: {len(bad)} " + (", ".join(f"{r['id']}:{r['lang']} ({r['status']})" for r in bad) if bad else ""))
errs = {}
for r in R.values():
    for e in r.get("errors", []):
        k = (e[0] if e else "")[:90]
        errs[k] = errs.get(k, 0) + 1
for k, v in sorted(errs.items(), key=lambda x: -x[1])[:8]:
    L.append(f"- {v}× first rejection: `{k}`")
L += ["", "## Samples to read by hand (first 3 per non-English language)", ""]
for lang in ["tr", "es", "de"]:
    for r in [r for r in R.values() if r["lang"] == lang and r["status"] == "ok"][:3]:
        L.append(f"- {lang} {r['id']}: hook «{r['hook']}» / win «{r['win']}» (font {r['font']})")
(HERE / "results.md").write_text("\n".join(L) + "\n")
print("\n".join(L))

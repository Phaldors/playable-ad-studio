"""Shrinks downloaded OFL fonts to embed in playable (fix to Bold, Latin + Latin Ext-A + punctuation), renames internal name to a neutral name
(Orbitron declares "Reserved Font Name"; modified version cannot be distributed with that name), preserves copyright/license records.
Usage: python -I scripts/build_fonts.py   Input: studio/assets/fonts/src/*.ttf (+OFL-*.txt)   Output: studio/assets/fonts/<key>.woff2 + COVERAGE.json"""
import json
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "studio/assets/fonts/src"
OUT = ROOT / "studio/assets/fonts"
# key -> (source file, variable axis setting | None, neutral internal name)
FONTS = {
    "rounded": ("Fredoka.ttf", {"wght": 700, "wdth": 100}, "Ad Rounded"),
    "chunky": ("LilitaOne.ttf", None, "Ad Chunky"),
    "fantasy": ("Cinzel.ttf", {"wght": 700}, "Ad Fantasy"),
    "scifi": ("Orbitron.ttf", {"wght": 700}, "Ad SciFi"),
    "comic": ("Bangers.ttf", None, "Ad Comic"),
}
UNICODES = list(range(0x20, 0x7F)) + list(range(0xA0, 0x100)) + list(range(0x100, 0x180)) + [0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2026, 0x20AC, 0x2122]
TURKISH = "çÇğĞıİöÖşŞüÜ"
cov = {}
chars = {}
for key, (fn, axes, name) in FONTS.items():
    f = TTFont(SRC / fn)
    if axes and "fvar" in f:
        avail = {a.axisTag for a in f["fvar"].axes}
        f = instancer.instantiateVariableFont(f, {k: v for k, v in axes.items() if k in avail})
    opts = subset.Options()
    opts.flavor = "woff2"; opts.layout_features = ["kern", "liga"]; opts.name_IDs = ["*"]; opts.notdef_outline = True; opts.drop_tables += ["DSIG"]
    sub = subset.Subsetter(opts); sub.populate(unicodes=UNICODES); sub.subset(f)
    names = f["name"]
    for rec in list(names.names):
        if rec.nameID in (1, 3, 4, 6, 16, 17, 21, 22):          # ad records are neutralized; 0 (copyright), 13/14 (license) are preserved
            names.removeNames(nameID=rec.nameID)
    for pid, eid, lid in ((3, 1, 0x409), (1, 0, 0)):
        names.setName(name, 1, pid, eid, lid); names.setName("Regular", 2, pid, eid, lid); names.setName(name + " Bold", 4, pid, eid, lid); names.setName(name.replace(" ", "") + "-Bold", 6, pid, eid, lid)
    out = OUT / f"{key}.woff2"
    f.flavor = "woff2"; f.save(out)
    cm = TTFont(out).getBestCmap()
    chars[key] = sorted(cm)
    cov[key] = {"kaynak": fn, "boyut_bayt": out.stat().st_size, "turkce_eksik": [ch for ch in TURKISH if ord(ch) not in cm], "glif_sayisi": len(cm)}
    print(key, out.stat().st_size, "bayt; Türkçe eksik:", cov[key]["turkce_eksik"] or "yok")
(OUT / "COVERAGE.json").write_text(json.dumps(cov, indent=1, ensure_ascii=False))
(OUT / "charsets.json").write_text(json.dumps(chars))

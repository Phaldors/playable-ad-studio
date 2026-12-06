"""Shrinks Inter (SIL OFL 1.1) for the studio UI: weights 400-700 kept as a variable axis, optical size pinned to text, Latin + Latin Extended-A + punctuation (covers Turkish).
Usage: python -I scripts/build_ui_font.py   Input: review/fonts/src/Inter.ttf (+ OFL-Inter.txt)   Output: review/fonts/inter.woff2"""
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

DIR = Path(__file__).resolve().parents[1] / "review" / "fonts"
UNICODES = (list(range(0x20, 0x7F)) + list(range(0xA0, 0x180))
            + [0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2026, 0x20AC, 0x2122, 0x2190, 0x2192, 0x2713, 0x2717, 0x00B7])
f = TTFont(DIR / "src" / "Inter.ttf", lazy=False)
opts = subset.Options()
opts.flavor = "woff2"; opts.layout_features = ["kern", "liga", "calt", "tnum", "case", "ccmp", "locl", "mark", "mkmk"]; opts.notdef_outline = True; opts.drop_tables += ["DSIG"]
sub = subset.Subsetter(opts); sub.populate(unicodes=UNICODES); sub.subset(f)
f = instancer.instantiateVariableFont(f, {"opsz": 14, "wght": (400, 700)})      # after subsetting: the other order trips over lazily loaded glyph variations
f.flavor = "woff2"; f.save(DIR / "inter.woff2")
cm = TTFont(DIR / "inter.woff2").getBestCmap()
print("inter.woff2", (DIR / "inter.woff2").stat().st_size, "bytes; Turkish missing:", [c for c in "çÇğĞıİöÖşŞüÜ" if ord(c) not in cm] or "none")

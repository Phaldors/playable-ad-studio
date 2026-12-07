"""010 with-vs-without: the SAME prompt and seed, once with the flagship LoRA and once without, on subjects that are NOT in the training set.

python experiments/010-flagship-lora/compare.py            # generate (base first, then LoRA: one model load each) and measure
python experiments/010-flagship-lora/compare.py --metrics-only

Measured per picture: the existing sprite quality gate (artgen.quality) and the style consistency distance to the TRAINING sprites (studio/stylemetric.py).
Frozen before the run (see README.md): subjects, seeds, prompt, LoRA scale 1.0, 30 steps. No picture is cherry-picked: the contact sheet shows every one."""
import json
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from studio import artgen, modelreg, stylemetric as sm  # noqa: E402

OUT = Path.home() / "pa_lora" / "cmp_flag"
LORA = Path.home() / "pa_lora" / "flagship.safetensors"
STYLE = "pkflag style polished 2D mobile game sprite, glossy painted look, bold dark outline, rich saturated colours, centered, plain light grey background, "
SUBJECTS = ["a cute mushroom", "a golden key", "a red potion bottle", "a lime green hexagon gem", "a purple cat mascot cheering", "a wooden barrel",
            "a blue shield with a star", "a pink cupcake"]       # none of these (or a near-synonym) is in data/*.txt
SEEDS = (1, 2)


def generate():
    OUT.mkdir(parents=True, exist_ok=True)
    for tag, lora in (("base", None), ("lora", LORA)):
        for i, s in enumerate(SUBJECTS):
            for seed in SEEDS:
                f = OUT / f"{i}_{seed}_{tag}.png"
                if not f.exists():
                    t = time.time()
                    artgen.generate(STYLE + s, f, lora, seed=seed, style="raw")
                    print(tag, s, seed, f"{time.time() - t:.0f}s", flush=True)


def reference_images():
    return [artgen.key_out(Image.open(p)) for p in sorted((HERE / "data").glob("*.png"))]


def measure():
    ref = sm.reference(reference_images())
    rows = []
    for i, s in enumerate(SUBJECTS):
        for seed in SEEDS:
            for tag in ("base", "lora"):
                rgba = artgen.key_out(Image.open(OUT / f"{i}_{seed}_{tag}.png"))
                rgba.save(OUT / f"{i}_{seed}_{tag}_keyed.png")
                ok, st = artgen.quality(rgba)
                sc = sm.score(rgba, ref)
                rows.append({"subject": s, "seed": seed, "variant": tag, "quality_ok": ok, "distance": sc["distance"], "consistent": sc["consistent"],
                             "worst_property": sc.get("worst_property")})
    by = {t: [r for r in rows if r["variant"] == t] for t in ("base", "lora")}
    summ = {"n_each": len(by["base"]), "reference_n": ref["n"], "threshold": ref["threshold"], "reference_loo_median": ref["loo_median"],
            "lora_registry_id": modelreg.provenance(LORA)}
    for t, rs in by.items():
        d = sorted(r["distance"] for r in rs if r["distance"] is not None)
        summ[t] = {"quality_pass": sum(r["quality_ok"] for r in rs), "consistent": sum(r["consistent"] for r in rs), "median_distance": round(d[len(d) // 2], 3) if d else None}
    summ["auc_base_farther_than_lora"] = round(sm.auc([r["distance"] for r in by["base"] if r["distance"] is not None], [r["distance"] for r in by["lora"] if r["distance"] is not None]), 3)
    (HERE / "results.json").write_text(json.dumps({"summary": summ, "rows": rows}, indent=1, ensure_ascii=False))
    sheet(rows)
    return summ


def sheet(rows):
    """Every picture, base on the left and LoRA on the right for each (subject, seed). Label = consistency distance; a red label failed the gate."""
    cell = 192
    W = 2 * cell * len(SEEDS)
    im = Image.new("RGB", (W, cell * len(SUBJECTS)), (235, 235, 235))
    d = ImageDraw.Draw(im)
    for i in range(len(SUBJECTS)):
        for si, seed in enumerate(SEEDS):
            for ti, tag in enumerate(("base", "lora")):
                r = next(x for x in rows if x["subject"] == SUBJECTS[i] and x["seed"] == seed and x["variant"] == tag)
                x0, y0 = (si * 2 + ti) * cell, i * cell
                t = Image.open(OUT / f"{i}_{seed}_{tag}_keyed.png").resize((cell, cell))
                im.paste(t, (x0, y0), t)
                d.text((x0 + 4, y0 + 4), f"{tag} d={r['distance']}", fill=(200, 0, 0) if not r["consistent"] else (0, 120, 0))
    im.save(HERE / "contact_sheet.jpg", quality=80)


if __name__ == "__main__":
    if "--metrics-only" not in sys.argv:
        generate()
    print(json.dumps(measure(), indent=1))

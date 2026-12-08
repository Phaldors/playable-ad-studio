"""Gold set samples: 60 samples for semantic labeling (+ 15 repeats later). Usage: python build_items.py

Each sample: brief card + ad (first frame screenshot, playable HTML) + texts. Source types (not shown to annotator):
  natural        (20) config written by gemma in spike 004, with its own brief
  tone_swap      (15) config of another brief from the same module (hook/win/palette/emoji different), title and CTA corrected with this brief's
  hook_mismatch  (10) its own config, but hook describes another module's mechanic
  brand_violation(10) its own config, but hook contains the word from brand rules (briefs where brand_rules is not empty)
  palette_swap   ( 5) its own config, palette is a random other preset (may have tone mismatch)
Output: data/items_private.json (including source types), data/items_public.json (provided by server, no source type), data/images/, data/html/"""
import copy
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from playwright.sync_api import sync_playwright  # noqa: E402

from studio import gates  # noqa: E402
from studio.config import validate_config  # noqa: E402
from studio.render import render_html  # noqa: E402
from studio.variants import HOOKS, PALETTES  # noqa: E402

HERE = Path(__file__).parent
DATA = HERE / "data"
(DATA / "images").mkdir(parents=True, exist_ok=True)
(DATA / "html").mkdir(parents=True, exist_ok=True)
rng = random.Random(7)

briefs = {b["id"]: b for b in json.loads((ROOT / "experiments/004-orchestrator/briefs.json").read_text())}
gem = {r["id"]: r["cfg"] for r in json.loads((ROOT / "experiments/004-orchestrator/out/gemma4_26b/results.json").read_text()) if r.get("cfg")}
assert len(gem) == 20, len(gem)
ids = sorted(briefs)


def base_cfg(i):
    c = copy.deepcopy(gem[i])
    return c


items = []


def add(kind, brief_id, cfg, note=""):
    items.append({"kind": kind, "brief_id": brief_id, "cfg": cfg, "note": note})


for i in ids:
    add("natural", i, base_cfg(i))
# tone_swap: same module, different brief
by_module = {}
for i in ids:
    by_module.setdefault(briefs[i]["gold"], []).append(i)
pairs = [(i, j) for m, g in by_module.items() for i in g for j in g if i != j]
for i, j in rng.sample(pairs, 15):
    c = base_cfg(j)
    c["texts"]["title"], c["texts"]["cta"] = briefs[i]["game"], briefs[i]["cta"]
    add("tone_swap", i, c, f"config kaynağı {j}")
# hook_mismatch
for i in rng.sample(ids, 10):
    c = base_cfg(i)
    other = rng.choice([m for m in HOOKS if m != briefs[i]["gold"]])
    c["texts"]["hook"] = rng.choice(HOOKS[other])
    add("hook_mismatch", i, c, f"hook {other} havuzundan")
# brand_violation
with_rules = [i for i in ids if briefs[i]["brand_rules"]]
for i in rng.sample(with_rules, 10):
    c = base_cfg(i)
    w = rng.choice(briefs[i]["brand_rules"])
    c["texts"]["hook"] = f"{w.capitalize()} made fun!"[:60]
    c["texts"]["win"] = f"You love {w}!"[:40]
    add("brand_violation", i, c, f"kural: {w}")
# palette_swap
for i in rng.sample(ids, 5):
    c = base_cfg(i)
    c["theme"] = copy.deepcopy(rng.choice([p for p in PALETTES if p != c["theme"]]))
    add("palette_swap", i, c)
assert len(items) == 60, len(items)
rng.shuffle(items)

private, public = [], []
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    for n, it in enumerate(items, 1):
        iid = f"g{n:02d}"
        raw = {**it["cfg"], "seed": 1}
        cfg, err = validate_config(raw)  # no brand rule provided: produce violating examples as well
        assert not err, (iid, it["kind"], err)
        html = render_html(cfg)
        hp = DATA / "html" / f"{iid}.html"
        hp.write_text(html)
        page, _, _, closer = gates.make_page_factory(browser)(390, 844)
        try:
            page.goto(hp.resolve().as_uri(), wait_until="load")
            page.wait_for_timeout(900)
            page.screenshot(path=str(DATA / "images" / f"{iid}.png"))
        finally:
            closer()
        b = briefs[it["brief_id"]]
        public.append({"id": iid, "brief": {"game": b["game"], "genre": b["genre"], "audience": b["audience"], "tone": b["tone"],
                                            "mechanic": b["mechanic"], "cta": b["cta"], "brand_rules": b["brand_rules"]},
                       "ad": {"title": cfg.texts.title, "hook": cfg.texts.hook, "win": cfg.texts.win, "cta": cfg.texts.cta, "module": cfg.module}})
        private.append({"id": iid, **it, "module": cfg.module})
    browser.close()
(DATA / "items_private.json").write_text(json.dumps(private, indent=1, ensure_ascii=False))
(DATA / "items_public.json").write_text(json.dumps(public, indent=1, ensure_ascii=False))
from collections import Counter
print(len(public), "örnek", dict(Counter(x["kind"] for x in private)))

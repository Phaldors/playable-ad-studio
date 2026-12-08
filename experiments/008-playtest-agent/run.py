"""Spike 008: playtest agent measurement. 2 models (qwen3-vl 8B/32B instruct) x (8 modules + 6 defect examples). Single frozen run, incremental (skips finished ones if rerun).
Usage: python run.py   Output: data/results.jsonl, data/reports/<model>__<name>.json, data/frames/..."""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from playwright.sync_api import sync_playwright  # noqa: E402

from studio.config import validate_config  # noqa: E402
from studio.example import EXAMPLES  # noqa: E402
from studio.fixtures import VARIANTS  # noqa: E402
from studio.playtest import PlaytestVLM, run_playtest, verify  # noqa: E402
from studio.render import render_html  # noqa: E402

HERE = Path(__file__).parent
DATA = HERE / "data"
(DATA / "html").mkdir(exist_ok=True)
MODELS = ["qwen3-vl:8b-instruct", "qwen3-vl:32b-instruct"]
STEPS_GAME, STEPS_DEFECT = 24, 10


def html_of(module):
    cfg, err = validate_config(EXAMPLES[module])
    assert not err
    return render_html(cfg)


def mutant(module, old, new):
    h = html_of(module)
    assert old in h, (module, old)
    return h.replace(old, new)


# ad -> (html, expected tool finding | None (tool cannot catch: hard case), description)
DEFECTS = {
    "bad_static": (VARIANTS["bad_static"][0], "unresponsive", "tıklanınca hiçbir şey olmayan sayfa"),
    "bad_console_error": (VARIANTS["bad_console_error"][0], "js_error", "yüklenirken JS hatası"),
    "bad_first_tap_store": (VARIANTS["bad_first_tap_store"][0], "store_opened_on_non_cta", "ilk dokunuşta mağaza açılıyor"),
    "mut_tap_dead": (mutant("tap_score", "el.addEventListener('click', function(){ hit(rec); });", ""), "unresponsive", "hedeflere dokunmak puan vermiyor (kırık oyun)"),
    "mut_runner_nojump": (mutant("runner", "function jump(){ if(jumpStart < 0){ jumpStart = performance.now(); } }", "function jump(){}"), None, "zıplama çalışmıyor ama ekran hareket ediyor (ZOR: araç yakalayamaz)"),
    "mut_bottle_nopour": (mutant("bottle_sort", "if(canPour(tubes, sel, i)){", "if(false){"), None, "tüpler seçiliyor ama dökülmüyor (ZOR: araç yakalayamaz)"),
}

jobs = []
for m in MODELS:
    jobs += [(m, "game", name, html_of(name), None, STEPS_GAME) for name in EXAMPLES]
    jobs += [(m, "defect", name, h, exp, STEPS_DEFECT) for name, (h, exp, _d) in DEFECTS.items()]

done = set()
res_p = DATA / "results.jsonl"
if res_p.exists():
    for l in res_p.read_text().splitlines():
        if l.strip():
            r = json.loads(l)
            done.add((r["model"], r["kind"], r["name"]))
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    for model, kind, name, html, expected, steps in jobs:
        if (model, kind, name) in done:
            continue
        f = DATA / "html" / f"{kind}__{name}.html"
        f.write_text(html)
        t = time.time()
        rep = run_playtest(browser, f, PlaytestVLM(model), max_steps=steps, max_sec=1500, frames_dir=DATA / "frames" / f"{model.replace(':', '_')}__{name}", log=lambda *_: None)
        verify(browser, f, rep)
        (DATA / "reports" / f"{model.replace(':', '_')}__{kind}__{name}.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False))
        row = {"model": model, "kind": kind, "name": name, "outcome": rep["outcome"], "steps": rep["steps"], "final_score": rep.get("final_score"), "sec": rep["sec"],
               "tool_issues": [i["type"] for i in rep["issues"] if i["source"] == "tool"], "reproduced": [i.get("reproduced") for i in rep["issues"] if i["source"] == "tool"],
               "agent_claims": [i["evidence"] for i in rep["issues"] if i["source"] == "agent"], "replay": rep.get("replay"), "cta_check": rep.get("cta_check"), "expected": expected,
               "error": rep.get("error")}
        with res_p.open("a") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"{model} {kind} {name}: {rep['outcome']} adım={rep['steps']} skor={rep.get('final_score')} araç={row['tool_issues']} ({time.time() - t:.0f} sn)", flush=True)
    browser.close()
print("bitti")

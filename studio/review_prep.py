"""M4 preparation: produces review data for an orchestrator output (runs/<game>-<digest>/) -> <run>/review/review.json (+ review/frames/).

For every variant:
  - rule-based warnings (certain): do the brief's forbidden phrases appear in the title/hook/win/CTA
  - hook-vs-game judge (WARNING only; it does not decide): 4 frames (first frame + 3 game frames from the automatic test player) + qwen3-vl:32b-instruct
The judge prompt is exactly the prompt frozen in the spike 007 ablation (multi-frame, no sentence); its test is `tests/test_review.py`.
Old-run warning: if the HTML was not produced from the current template (G17: it cannot be reproduced exactly from the config) it is marked `stale`; `--rerender` rewrites the HTML from the configs.
Usage: python -m studio.review_prep runs/<game>-<digest> [--no-judge] [--rerender] [--model qwen3-vl:32b-instruct]"""
import base64
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

from . import gates
from .checks import check_g17, touch_drag
from .config import validate_config
from .render import render_html

URL = "http://localhost:11434"
DEFAULT_MODEL = "qwen3-vl:32b-instruct"

# Frozen prompt (experiments/007-golden-set/run_judge_hookmulti_noclause.py). Changing it counts as a new experiment.
PROMPT = """These are 4 frames, in time order, from one mobile game ad. Frame 1 is the first frame; frames 2-4 were captured while an automatic tester tapped or dragged on the screen (so you can see what happens when the player interacts).
Game: {game}
Title shown in the ad: {title}
Hook (the short instruction shown to the player): {hook}

Question: Can the player do what the hook says, or play the game the hook describes, in the game shown in these frames?
"yes" = the hook describes exactly this game and its core action.
"partly" = it partly fits or is vague.
"no" = the hook describes a different game or action (for example the hook says "jump" but this is a matching game), or says nothing about what to do.
Ignore brand rules, tone and visual quality. Judge only whether the hook fits the game. Be strict: answer the weaker option when in doubt."""
SCHEMA = {"type": "object", "properties": {"hook_match": {"type": "string", "enum": ["yes", "partly", "no"]}, "reason": {"type": "string"}},
          "required": ["hook_match", "reason"]}

CANDS = """() => { const out=[], seen=new Set(), cta=document.getElementById('cta');
  for (const e of document.querySelectorAll('body *')) {
    if (e.id==='mute' || (cta && (e===cta || cta.contains(e)))) continue;
    const r=e.getBoundingClientRect(); if (r.width<8||r.height<8) continue;
    const cx=r.x+r.width/2, cy=r.y+r.height/2; if (cx<0||cy<0||cx>=innerWidth||cy>=innerHeight) continue;
    const s=getComputedStyle(e); if (s.pointerEvents==='none' || (e.closest && e.closest('#mute'))) continue; if (s.visibility==='hidden'||s.display==='none') continue;
    const clickable = ['button','a','canvas'].includes(e.tagName.toLowerCase()) || e.hasAttribute('onclick') || typeof e.onclick==='function' || s.cursor==='pointer';
    if (!clickable) continue;
    const key=Math.round(cx/8)+','+Math.round(cy/8); if (seen.has(key)) continue; seen.add(key); out.push([cx,cy]); if (out.length>=8) break; }
  return out; }"""


def brand_hits(texts: dict, rules: list[str]) -> list[dict]:
    """In which text field the forbidden expression (case-insensitive, word-bounded) occurs."""
    hits = []
    for rule in rules:
        pat = re.compile(r"\b" + re.escape(rule.lower()) + r"\b")
        for field in ("title", "hook", "win", "cta"):
            if pat.search(str(texts.get(field, "")).lower()):
                hits.append({"rule": rule, "field": field})
    return hits


def _play_round(page, module: str, rnd: int) -> None:
    if module == "drag_drop":
        n = page.evaluate("window.__ad.n")
        for idx in range(rnd * 2, min(n, rnd * 2 + 2)):
            sym = page.evaluate(f"window.__ad.sym({idx})")
            j = next((k for k in range(n) if page.evaluate(f"window.__ad.slotSym({k})") == sym), None)
            if j is not None:
                a, b = page.evaluate(f"window.__ad.rect({idx})"), page.evaluate(f"window.__ad.slotRect({j})")
                touch_drag(page, a["x"], a["y"], b["x"], b["y"])
    elif module == "catch":
        box = page.evaluate("(() => { const r = document.getElementById('field').getBoundingClientRect(); return {x: r.left + r.width / 2, y: r.top + r.height / 2}; })()")
        w = page.evaluate("innerWidth")
        edge = 40 if rnd % 2 == 0 else w - 40
        touch_drag(page, box["x"], box["y"], edge, box["y"], steps=10)
        page.wait_for_timeout(500)
        touch_drag(page, edge, box["y"], w / 2, box["y"], steps=10)
    else:
        vw, vh = page.evaluate("innerWidth"), page.evaluate("innerHeight")
        pts = [tuple(c) for c in page.evaluate(CANDS)] + [(vw / 2, vh * 0.45)]
        for px, py in (pts * 2)[:10]:
            page.touchscreen.tap(min(max(px, 1), vw - 1), min(max(py, 1), vh - 1))
            page.wait_for_timeout(150)
    page.wait_for_timeout(300)


def capture_frames(browser, html_path: Path, module: str, out_dir: Path, stem: str) -> list[Path]:
    """Frame 0 = first frame, 1-3 = after 3 rounds of interaction with the automated test player."""
    out_dir.mkdir(parents=True, exist_ok=True)
    page, _errs, _, closer = gates.make_page_factory(browser)(390, 844)
    paths = []
    try:
        page.goto(Path(html_path).resolve().as_uri(), wait_until="load")
        page.wait_for_timeout(900)
        p0 = out_dir / f"{stem}_0.png"
        page.screenshot(path=str(p0))
        paths.append(p0)
        for rnd in range(3):
            _play_round(page, module, rnd)
            p = out_dir / f"{stem}_{rnd + 1}.png"
            page.screenshot(path=str(p))
            paths.append(p)
    finally:
        closer()
    return paths


def _post(path: str, body: dict, timeout: int = 900) -> dict:
    req = urllib.request.Request(URL + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=timeout))


def judge_hook(frames: list[Path], game: str, title: str, hook: str, model: str = DEFAULT_MODEL) -> dict:
    body = {"model": model, "stream": False, "think": False, "format": SCHEMA, "keep_alive": "30m",
            "options": {"temperature": 0.2, "num_ctx": 16384},
            "messages": [{"role": "user", "content": PROMPT.format(game=game, title=title, hook=hook),
                          "images": [base64.b64encode(p.read_bytes()).decode() for p in frames]}]}
    try:
        r = _post("/api/chat", body)
    except urllib.error.HTTPError as e:
        if e.code != 400:
            raise
        body.pop("think")
        r = _post("/api/chat", body)
    return json.loads(r["message"]["content"])


def rerender(run_dir: Path) -> list[str]:
    """Rewrites index.html and variant HTMLs with the registered config using the UPDATED template (config does not change). Returns rewritten files."""
    run_dir = Path(run_dir)
    man = json.loads((run_dir / "manifest.json").read_text())
    rules = (man.get("brief") or {}).get("brand_rules", [])
    done = []
    targets = [(run_dir / "config.json", run_dir / "index.html")] + [(c, c.with_name(c.name.replace(".config.json", ".html")))
                                                                       for c in sorted((run_dir / "variants").glob("v*.config.json"))]
    for cfg_p, html_p in targets:
        if not cfg_p.exists():
            continue
        cfg, err = validate_config(json.loads(cfg_p.read_text()), rules)
        if err:
            raise ValueError(f"{cfg_p.name}: {err[:2]}")
        new = render_html(cfg)
        if not html_p.exists() or html_p.read_text() != new:
            html_p.write_text(new)
            done.append(html_p.name)
    if done:
        man["rerendered"] = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "files": done, "neden": "şablon değişti (başlık kutusu, bitiş karartması, emoji halkası); config aynı"}
        (run_dir / "manifest.json").write_text(json.dumps(man, indent=1, ensure_ascii=False))
    return done


def prepare(run_dir: Path, judge: bool = True, model: str = DEFAULT_MODEL, only: set | None = None, resume: bool = False) -> dict:
    """resume=True: variants judged successfully in the previous (incomplete) review.json are not judged again; progress is written to disk after each variant (complete=false)."""
    run_dir = Path(run_dir)
    man = json.loads((run_dir / "manifest.json").read_text())
    rules = man["brief"].get("brand_rules", [])
    game = man["brief"].get("game_name", "")
    variants = []
    old = {}
    if only is not None and (run_dir / "review" / "review.json").exists():  # only specified variants are processed, preparation for others is maintained
        old = {v["id"]: v for v in json.loads((run_dir / "review" / "review.json").read_text())["variants"]}
    done = {}
    rp = run_dir / "review" / "review.json"
    if resume and rp.exists():
        prev = json.loads(rp.read_text())
        if prev.get("judge_model") == (model if judge else None):          # results made with a different judge model are not reused
            done = {v["id"]: v for v in prev["variants"] if (not judge or (v.get("judge") and "error" not in v["judge"])) and not v.get("stale")}
    browser_ctx = None
    if judge:
        from playwright.sync_api import sync_playwright
        browser_ctx = sync_playwright().start()
        browser = browser_ctx.chromium.launch(channel="chrome", headless=True)
    try:
        for v in man["variants"]:
            if only is not None and v["id"] not in only:
                if v["id"] in old:
                    variants.append(old[v["id"]])
                continue
            if v["id"] in done:
                variants.append(done[v["id"]])
                print(f"  {v['id']} önceki hazırlık kullanıldı (resume)", flush=True)
                continue
            cfg = json.loads((run_dir / "variants" / f"{v['id']}.config.json").read_text())
            texts = cfg["texts"]
            ok17, _ = check_g17((run_dir / "variants" / f"{v['id']}.html").read_text(), rules)
            row = {"id": v["id"], "brand_hits": brand_hits(texts, rules), "judge": None, "frames": [], "stale": not ok17}
            if cfg.get("module") == "match3":
                try:
                    from . import sim_agent
                    p = cfg.get("params") or {}
                    spec = sim_agent.LevelSpec(
                        size=int(p.get("size", 5)), kinds=len(p.get("kinds") or [1, 2, 3, 4]),
                        moves=int(p.get("moves", 10)), goal=int(p.get("goal", 300)),
                        ice=int(p.get("ice", 0)), crates=int(p.get("crates", 0)),
                    )
                    sim = sim_agent.simulate_level(spec, episodes=60, train_episodes=80)
                    qp = next((x for x in sim["policies"] if x["policy"] == "qlearning"), sim["policies"][-1])
                    row["rl_sim"] = {
                        "win_rate_pct": qp["win_rate_pct"],
                        "near_miss_rate_pct": qp["near_miss_rate_pct"],
                        "avg_moves": qp["avg_moves"],
                        "verdict": sim["verdict"],
                    }
                except Exception:  # noqa: BLE001
                    pass
            elif cfg.get("module") == "block_blast":
                try:
                    from . import sim_agent
                    p = cfg.get("params") or {}
                    spec = sim_agent.BlockBlastSpec(
                        size=int(p.get("size", 7)), goal_lines=int(p.get("goal_lines", 4)),
                        prefill=float(p.get("prefill", 0.28)), slack=int(p.get("slack", 3)),
                    )
                    sim = sim_agent.simulate_block_blast(spec, episodes=60, train_episodes=80)
                    qp = next((x for x in sim["policies"] if x["policy"] == "qlearning"), sim["policies"][-1])
                    row["rl_sim"] = {
                        "win_rate_pct": qp["win_rate_pct"],
                        "near_miss_rate_pct": qp["near_miss_rate_pct"],
                        "avg_moves": qp["avg_moves"],
                        "verdict": sim["verdict"],
                    }
                except Exception:  # noqa: BLE001
                    pass
            elif cfg.get("module") == "bottle_sort":
                try:
                    from . import sim_agent
                    p = cfg.get("params") or {}
                    spec = sim_agent.BottleSortSpec(
                        colors=int(p.get("colors", 4)), capacity=int(p.get("capacity", 4)),
                        empty=int(p.get("empty", 2)), pours=int(p.get("pours", 0)),
                    )
                    sim = sim_agent.simulate_bottle_sort(spec, episodes=60, train_episodes=80)
                    qp = next((x for x in sim["policies"] if x["policy"] == "qlearning"), sim["policies"][-1])
                    row["rl_sim"] = {
                        "win_rate_pct": qp["win_rate_pct"],
                        "near_miss_rate_pct": qp["near_miss_rate_pct"],
                        "avg_moves": qp["avg_moves"],
                        "verdict": sim["verdict"],
                    }
                except Exception:  # noqa: BLE001
                    pass
            elif cfg.get("module") == "merge_up":
                try:
                    from . import sim_agent
                    p = cfg.get("params") or {}
                    spec = sim_agent.MergeUpSpec(
                        cols=int(p.get("cols", 4)), rows=int(p.get("rows", 4)),
                        items=int(p.get("items", 8)), target=int(p.get("target", 5)),
                        slack=int(p.get("slack", 3)),
                    )
                    sim = sim_agent.simulate_merge_up(spec, episodes=60, train_episodes=80)
                    qp = next((x for x in sim["policies"] if x["policy"] == "qlearning"), sim["policies"][-1])
                    row["rl_sim"] = {
                        "win_rate_pct": qp["win_rate_pct"],
                        "near_miss_rate_pct": qp["near_miss_rate_pct"],
                        "avg_moves": qp["avg_moves"],
                        "verdict": sim["verdict"],
                    }
                except Exception:  # noqa: BLE001
                    pass
            if judge:
                t = time.time()
                frames = capture_frames(browser, run_dir / "variants" / f"{v['id']}.html", cfg["module"], run_dir / "review" / "frames", v["id"])
                row["frames"] = [f"frames/{p.name}" for p in frames]
                try:
                    row["judge"] = {**judge_hook(frames, game, texts["title"], texts["hook"], model), "model": model}
                except Exception as e:  # noqa: BLE001
                    row["judge"] = {"error": repr(e)[:200]}
                print(f"  {v['id']} hook_match={row['judge'].get('hook_match')} brand_hits={len(row['brand_hits'])} {time.time() - t:.0f} sn", flush=True)
            variants.append(row)
            (run_dir / "review").mkdir(exist_ok=True)                     # progress: processed items are not lost if it crashes
            rp.write_text(json.dumps({"prepared": time.strftime("%Y-%m-%dT%H:%M:%S"), "judge_model": model if judge else None, "complete": False, "variants": variants}, indent=1, ensure_ascii=False))
    finally:
        if browser_ctx:
            browser.close()
            browser_ctx.stop()
    out = {"prepared": time.strftime("%Y-%m-%dT%H:%M:%S"), "judge_model": model if judge else None, "complete": True, "variants": variants}
    (run_dir / "review").mkdir(exist_ok=True)
    (run_dir / "review" / "review.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    return out


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    model = sys.argv[sys.argv.index("--model") + 1] if "--model" in sys.argv else DEFAULT_MODEL
    if "--model" in sys.argv:
        args.remove(model)
    if "--rerender" in sys.argv:
        print("yeniden yazıldı:", rerender(Path(args[0])) or "hiçbiri (zaten güncel)")
    res = prepare(Path(args[0]), judge="--no-judge" not in sys.argv, model=model)
    print("bitti", len(res["variants"]), "varyant")

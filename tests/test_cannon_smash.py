"""cannon_smash (3D cannon shot tower destruction): compiled file compatible with source, game logic rules, gates."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "studio" / "ext_modules" / "cannon_smash"


def test_built_file_matches_sources():
    built = (MOD / "cannon_smash.js").read_text()
    src = (MOD / "cannon_smash.src.js").read_text()
    parts = "\n".join((MOD / n).read_text() for n in ("three.min.js", "matter.min.js", "cannon_smash.logic.js", "cannon_smash.src.js"))
    assert built == parts and src in built, "cannon_smash.js eski: scripts/build_cannon_smash.py çalıştırın"


def test_only_jars_shatter_blocks_topple():
    src = (MOD / "cannon_smash.src.js").read_text()
    logic = (MOD / "cannon_smash.logic.js").read_text()
    assert "it.k === 'j'" in logic and "shatter" in logic   # only jar breaks; other blocks tip over with physics
    assert "var cur = anims; anims = [];" in src            # animations added from within an animation should not be lost


def test_example_config_passes_gates(tmp_path):
    import json
    spec = tmp_path / "spec.json"
    spec.write_text(json.dumps({"module": "cannon_smash", "base": {"title": "Cannon Smash", "style": "polished", "scene": "none", "character": "none"},
                                "matrix": {"difficulty": [1.0]}, "limit": 1, "seed": 1}))
    r = subprocess.run([sys.executable, "-W", "ignore", "-m", "studio.templaterun", str(spec), "--out", str(tmp_path / "runs")],
                       cwd=ROOT, capture_output=True, text=True, timeout=300)
    assert "1 passed the gates" in r.stdout, r.stdout[-800:] + r.stderr[-500:]


def test_rl_balance_uses_real_logic_and_orders_difficulty():
    import shutil

    import pytest
    if not shutil.which("node"):
        pytest.skip("node yok")
    from studio.ext_modules.cannon_smash.rl_balance import evaluate_balance
    base = {"towers": 2, "cols": 3, "rows": 5, "shots": 4, "goal": 70, "stone": 2, "bars": 1, "jars": 3}
    easy, hard = evaluate_balance(base, "auto", "easy"), evaluate_balance(base, "auto", "hard")
    assert easy["greedy_win_pct"] > hard["greedy_win_pct"] and easy["greedy_win_pct"] >= 80
    assert easy["random_win_pct"] <= easy["greedy_win_pct"]


def test_physics_is_deterministic_and_layouts_stand_still():
    import shutil

    import pytest
    if not shutil.which("node"):
        pytest.skip("node yok")
    js = r"""
const fs = require('fs'); global.Matter = require(%r);
eval(fs.readFileSync(%r, 'utf8') + ';global.CSLogic = CSLogic;');
const P = {towers: 2, cols: 3, rows: 5, shots: 4, goal: 70, stone: 2, bars: 1, jars: 3};
const run = (layout) => { const L = CSLogic.makeLayout({...P, layout}, CSLogic.rngOf(5)), w = new CSLogic.World(L);
  for (let i = 0; i < 90; i++) w.step(); const idle = w.cleared();                        // an untouched tower does not move in 90 steps
  const b = w.bestShot(6); w.hit(b.t, b.lx, b.ly); w.runToRest(420); return [idle, w.cleared(), Math.round(w.items[3].body.position.x * 1000)]; };
const out = [1, 2, 3, 4].map(l => JSON.stringify([run(l), run(l)]));
console.log(JSON.stringify(out.map(o => { const [a, b] = JSON.parse(o); return a[0] === 0 && JSON.stringify(a) === JSON.stringify(b); })));
""" % (str(MOD / "matter.min.js"), str(MOD / "cannon_smash.logic.js"))
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=120)
    assert r.stdout.strip().splitlines()[-1] == "[true,true,true,true]", r.stdout[-300:] + r.stderr[-300:]


def test_no_block_is_left_floating_and_layouts_stand_on_their_own():
    """Regression: sleeping physics bodies remained suspended in mid-air when unsupported (129 out of 180 shots); the middle block of the bridge layout was empty from the start."""
    import re
    import shutil
    import subprocess
    from pathlib import Path

    import pytest
    if not shutil.which("node"):
        pytest.skip("node yok")
    root = Path(__file__).resolve().parents[1]
    out = subprocess.run(["node", str(root / "tests" / "cannon_float.js"), str(root / "studio" / "ext_modules" / "cannon_smash")], capture_output=True, text=True, timeout=300).stdout
    assert [int(x) for x in re.findall(r"unstable at start (\d+)/60", out)] == [0, 0, 0, 0], out
    shots, floating = map(int, re.search(r"shots (\d+), shots leaving a floating block (\d+)", out).groups())
    assert shots >= 150 and floating <= shots * 0.03, out


def test_can_keep_firing_while_blocks_are_still_moving(tmp_path):
    """Regression: shooting was waiting for physics to stop completely; the second shot might not trigger at all due to shaking debris."""
    from playwright.sync_api import sync_playwright

    from studio.config import validate_config
    from studio.example import EXAMPLES
    from studio.render import render_html
    raw = {**EXAMPLES["cannon_smash"], "params": {**EXAMPLES["cannon_smash"]["params"], "goal": 100}}
    cfg, err = validate_config(raw)
    assert not err, err
    f = tmp_path / "cs.html"
    f.write_text(render_html(cfg))
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="chrome", headless=True, args=["--disable-renderer-backgrounding", "--disable-background-timer-throttling"])
        page = b.new_page(viewport={"width": 390, "height": 844})
        page.goto(f.as_uri())
        page.wait_for_timeout(1000)
        left = [page.evaluate("window.__ad.shotsLeft()")]
        for _ in range(3):
            page.evaluate("(() => { const s = window.__ad.best(); window.__ad.fire(s.x, s.y); })()")
            page.wait_for_timeout(3500)
            left.append(page.evaluate("window.__ad.shotsLeft()"))
        b.close()
    assert left == [4, 3, 2, 1], left


def test_without_webgl_there_is_no_crash_and_the_button_still_opens_the_store(tmp_path):
    from playwright.sync_api import sync_playwright

    from studio.config import validate_config
    from studio.example import EXAMPLES
    from studio.render import render_html
    cfg, err = validate_config(EXAMPLES["cannon_smash"])
    assert not err
    f = tmp_path / "a.html"
    f.write_text(render_html(cfg))
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        pg = b.new_page(viewport={"width": 390, "height": 760})
        pg.add_init_script("var g = HTMLCanvasElement.prototype.getContext;"
                           "HTMLCanvasElement.prototype.getContext = function(t){ return /webgl/i.test(t) ? null : g.apply(this, arguments); };"
                           "window.__opened = []; window.mraid = {getState: function(){ return 'default'; }, addEventListener: function(){}, removeEventListener: function(){},"
                           " isViewable: function(){ return true; }, open: function(u){ window.__opened.push(u); }};")
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f.as_uri())
        pg.wait_for_selector("#field.cs-nogl")
        pg.wait_for_timeout(1500)
        assert not pg.evaluate("document.body.classList.contains('ended') || document.getElementById('cta').classList.contains('pulse')")   # no fake win
        pg.click("#cta")
        assert len(pg.evaluate("window.__opened")) == 1
        assert not errs, errs
        b.close()

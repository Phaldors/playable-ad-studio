"""cannon_smash (3D cannon shot tower destruction): compiled file compatible with source, game logic rules, gates."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "studio" / "ext_modules" / "cannon_smash"


def test_built_file_matches_sources():
    built = (MOD / "cannon_smash.js").read_text()
    src = (MOD / "cannon_smash.src.js").read_text()
    parts = "\n".join((MOD / n).read_text() for n in ("three.min.js", "GLTFLoader.js", "matter.min.js", "cannon_smash.logic.js", "cannon_smash.src.js"))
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
    assert easy["random_win_pct"] > hard["random_win_pct"] and easy["greedy_win_pct"] >= 80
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
    assert left == [7, 6, 5, 4], left


def test_shots_follow_each_other_quickly_and_running_out_loses(tmp_path):
    """Real taps: a new shot does not wait for the previous ball to land, and an empty cannon with pieces left is a loss."""
    from playwright.sync_api import sync_playwright

    from studio.config import validate_config
    from studio.example import EXAMPLES
    from studio.render import render_html
    cfg, err = validate_config({**EXAMPLES["cannon_smash"], "params": {**EXAMPLES["cannon_smash"]["params"], "shots": 3}})
    assert not err, err
    f = tmp_path / "cs.html"
    f.write_text(render_html(cfg))
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="chrome", headless=True)
        page = b.new_page(viewport={"width": 390, "height": 760})
        page.goto(f.as_uri())
        page.wait_for_timeout(1000)
        for _ in range(3):
            page.mouse.click(20, 190)
            page.wait_for_timeout(230)
        assert page.evaluate("window.__ad.shotsLeft()") == 0
        page.wait_for_function("document.body.classList.contains('lost')", timeout=15000)
        assert not page.evaluate("window.__ad.solved()")
        b.close()


def test_opening_shot_is_free_silent_and_can_be_switched_off(tmp_path):
    from playwright.sync_api import sync_playwright

    from studio.config import validate_config
    from studio.example import EXAMPLES
    from studio.render import render_html
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="chrome", headless=True)
        for intro in (1, 0):
            cfg, err = validate_config({**EXAMPLES["cannon_smash"], "params": {**EXAMPLES["cannon_smash"]["params"], "intro": intro}})
            assert not err, err
            f = tmp_path / f"intro{intro}.html"
            f.write_text(render_html(cfg))
            page = b.new_page(viewport={"width": 390, "height": 760})
            page.goto(f.as_uri())
            page.wait_for_timeout(3500)
            assert (page.evaluate("window.__ad.cleared()") > 0) == bool(intro)
            assert page.evaluate("window.__ad.shotsLeft()") == 7 and page.evaluate("Sound.count()") == 0
            page.close()
        b.close()


def test_one_art_slot_can_be_swapped_without_touching_the_shared_pack(monkeypatch, tmp_path):
    import io

    from PIL import Image

    from studio import artslots, assets
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path)
    shared = assets.create_pack("Shared", "studio", True)["id"]
    buf = io.BytesIO()
    Image.new("RGBA", (64, 64), (200, 30, 30, 255)).save(buf, "PNG")
    first = artslots.change("cannon_smash", shared, "cs_face2", buf.getvalue())
    again = artslots.change("cannon_smash", first["pack"], "cs_face2", buf.getvalue())
    assert first["pack"] != shared and again["pack"] == first["pack"] and not assets.get_pack(shared)["assets"]
    assert len(assets.get_pack(again["pack"])["assets"]) == 1                      # replaced, not piled up
    assert not artslots.change("cannon_smash", again["pack"], "cs_face2", None)["slots"][7]["asset"]


def test_wide_patterns_stand_still_and_can_be_cleared():
    import shutil

    import pytest
    if not shutil.which("node"):
        pytest.skip("node yok")
    js = r"""
const fs = require('fs'); global.Matter = require(%r);
eval(fs.readFileSync(%r, 'utf8') + ';global.CSLogic = CSLogic;');
console.log(JSON.stringify([5, 6, 7, 8].map(layout => {
  const L = CSLogic.makeLayout({towers: 1, cols: 6, rows: 9, stone: 0, bars: 0, jars: 0, layout}, CSLogic.rngOf(5)), w = new CSLogic.World(L);
  w.items.forEach(i => Matter.Sleeping.set(i.body, false)); for (let i = 0; i < 120; i++) w.step(); const idle = w.cleared();
  for (let s = 0; s < 21 && w.cleared() < L.TOTAL; s++) { const b = w.bestShot(6); w.hit(b.t, b.lx, b.ly); w.runToRest(420); }
  return [idle, L.TOTAL - w.cleared()];
})));
""" % (str(MOD / "matter.min.js"), str(MOD / "cannon_smash.logic.js"))
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=200)
    assert r.stdout.strip().splitlines()[-1] == "[[0,0],[0,0],[0,0],[0,0]]", r.stdout[-300:] + r.stderr[-300:]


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


def test_a_jar_hit_by_the_ball_bursts_and_takes_its_neighbours():
    import shutil

    import pytest
    if not shutil.which("node"):
        pytest.skip("node yok")
    js = r"""
const fs = require('fs'); global.Matter = require(%r);
eval(fs.readFileSync(%r, 'utf8') + ';global.CSLogic = CSLogic;');
const P = {towers: 1, cols: 6, rows: 9, stone: 0, bars: 0, jars: 0, layout: 7};
const fresh = () => new CSLogic.World(CSLogic.makeLayout(P, CSLogic.rngOf(5)));
const ids = fresh().items.filter(i => i.k === 'c').map(i => i.id);
console.log(JSON.stringify(ids.map(id => { const w = fresh(), it = w.byId(id), c = w.center(it); w.hit(it.t, c.x, c.y); return w.cleared(); })));
""" % (str(MOD / "matter.min.js"), str(MOD / "cannon_smash.logic.js"))
    import json
    out = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr[-800:]
    gone = json.loads(out.stdout)                  # counted at the moment of the hit, before anything falls
    assert gone and min(gone) >= 3, gone


def test_nothing_is_left_hanging_when_the_world_goes_to_rest():
    """A piece that left the stand must be down, and the stand must really be still, before the physics stops."""
    import shutil

    import pytest
    if not shutil.which("node"):
        pytest.skip("node is not installed")
    d = ROOT / "studio" / "ext_modules" / "cannon_smash"
    js = r"""
const fs = require('fs'); global.Matter = require(%r);
eval(fs.readFileSync(%r, 'utf8') + ';global.CSLogic = CSLogic;');
const P = {towers: 1, cols: 6, rows: 9, shots: 10, goal: 100, stone: 0, bars: 0, jars: 0, intro: 1};
let shots = 0, hanging = 0;
for (const layout of [5, 7, 8]) for (let seed = 1; seed <= 4; seed++) {
  const w = new CSLogic.World(CSLogic.makeLayout({...P, layout}, CSLogic.rngOf(5))), rnd = CSLogic.rngOf(seed * 13);
  for (let i = 0; i < 8; i++) {
    const live = w.items.filter(it => !it.gone && !it.fell); if (!live.length) break;
    const it = live[Math.floor(rnd() * live.length)], c = w.center(it);
    w.hit(it.t, c.x, c.y); let n = 0; while (!w.atRest() && n < 1800) { w.step(); n++; } shots++;
    if (n < 1800) hanging += w.items.filter(x => x.fell && !x.gone && x.body.bounds.max.y < 1.2 * 40).length;
  }
  w.destroy();
}
console.log(JSON.stringify([shots, hanging]));
""" % (str(d / "matter.min.js"), str(d / "cannon_smash.logic.js"))
    out = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=300)
    assert out.returncode == 0, out.stderr[-500:]
    shots, hanging = json.loads(out.stdout.strip().splitlines()[-1])
    assert shots > 50 and hanging == 0


def test_pieces_that_left_the_stand_disappear_from_the_screen(tmp_path):
    from playwright.sync_api import sync_playwright

    from studio.config import validate_config
    from studio.example import EXAMPLES
    from studio.render import render_html
    cfg, err = validate_config(EXAMPLES["cannon_smash"])
    assert not err, err
    f = tmp_path / "cs.html"
    f.write_text(render_html(cfg))
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="chrome", headless=True, args=["--disable-renderer-backgrounding", "--disable-background-timer-throttling"])
        page = b.new_page(viewport={"width": 390, "height": 844})
        page.goto(f.as_uri())
        page.wait_for_timeout(3000)
        for _ in range(2):
            aim = page.evaluate("window.__ad.best()")
            page.evaluate("([x, y]) => window.__ad.fire(x, y)", [aim["x"], aim["y"]])
            page.wait_for_function("!window.__ad.busy()", timeout=60000)
            page.wait_for_function("window.__ad.leaving() === 0", timeout=15000)       # no new shot needed to finish the fall
        assert page.evaluate("window.__ad.cleared()") > 0
        b.close()

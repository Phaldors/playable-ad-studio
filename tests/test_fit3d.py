"""Assets.fit3d and Assets.fitShadow (studio/modules/assets.js) in a real browser, with the three.js build kept under experiments/."""
import functools
import http.server
import json
import threading
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from studio.assetfix import SLOTS_3D

ROOT = Path(__file__).resolve().parent.parent
THREE = "/experiments/009-style-lora/render3d/vendor/three.module.js"
PAGE = """<!doctype html><script id="ad-assets" type="application/json">%s</script>
<script>%s</script>
<script type="module">import * as THREE from '%s'; window.THREE = THREE; window.READY = true;</script>"""


@pytest.fixture(scope="module")
def page():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
    handler.log_message = lambda *a, **k: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    (ROOT / "runs").mkdir(exist_ok=True)
    html = ROOT / "runs" / "_fit3d_test.html"
    data = json.dumps({"images": {}, "audio": {}, "models": {"machine_3d": ["x"]}, "slots3d": SLOTS_3D, "meta": None})
    html.write_text(PAGE % (data, (ROOT / "studio/modules/assets.js").read_text().replace("</", "<\\/"), THREE))
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome")
        pg = b.new_page()
        pg.goto(f"http://127.0.0.1:{srv.server_port}/runs/_fit3d_test.html")
        pg.wait_for_function("window.READY === true")
        yield pg
        b.close()
    srv.shutdown()
    html.unlink(missing_ok=True)


def test_a_wide_model_is_fitted_by_its_widest_side_and_stands_on_the_floor(page):
    r = page.evaluate("""() => { const T = THREE, g = new T.Group(); const m = new T.Mesh(new T.BoxGeometry(3, 1, 1)); m.position.set(5, 7, -2); g.add(m);
      const out = Assets.fit3d(T, g, 'machine_3d'); const b = new T.Box3().setFromObject(g), c = new T.Vector3(); b.getCenter(c);
      return { out, min: b.min.toArray(), cx: c.x, cz: c.z }; }""")
    assert r["out"]["scale"] == pytest.approx(SLOTS_3D["machine_3d"][0] / 3, abs=1e-3)
    assert r["out"]["size"][0] == pytest.approx(SLOTS_3D["machine_3d"][0], abs=1e-3)
    assert r["min"][1] == pytest.approx(0, abs=1e-3) and abs(r["cx"]) < 1e-3 and abs(r["cz"]) < 1e-3


def test_a_role_without_a_slot_keeps_its_size(page):
    r = page.evaluate("""() => { const T = THREE, g = new T.Group(); g.add(new T.Mesh(new T.BoxGeometry(9, 9, 9))); return Assets.fit3d(T, g, 'prop_3d'); }""")
    assert r["scale"] == 1


def test_shadow_frustum_covers_every_caster_and_is_finer_than_the_fixed_box(page):
    r = page.evaluate("""() => { const T = THREE, scene = new T.Scene();
      const floor = new T.Mesh(new T.BoxGeometry(14, 0.2, 18)); floor.receiveShadow = true; scene.add(floor);
      const a = new T.Mesh(new T.BoxGeometry(1, 2, 1)); a.position.set(-6, 1, -8); a.castShadow = true; scene.add(a);
      const b = new T.Mesh(new T.BoxGeometry(1, 2, 1)); b.position.set(6, 1, 8); b.castShadow = true; scene.add(b);
      const sun = new T.DirectionalLight(0xffffff, 1); sun.position.set(7, 18, 10); sun.castShadow = true; scene.add(sun); scene.add(sun.target);
      sun.shadow.camera.left = -10; sun.shadow.camera.right = 10; sun.shadow.camera.top = 12; sun.shadow.camera.bottom = -12; sun.shadow.mapSize.set(1024, 1024);
      const fixedTexel = 24 / 1024, out = Assets.fitShadow(T, sun, scene), cam = sun.shadow.camera, inside = [];
      for (const m of [a, b, floor]) { const bx = new T.Box3().setFromObject(m); for (let i = 0; i < 8; i++) {
        const p = new T.Vector3(i & 1 ? bx.max.x : bx.min.x, i & 2 ? bx.max.y : bx.min.y, i & 4 ? bx.max.z : bx.min.z).applyMatrix4(cam.matrixWorldInverse);
        inside.push(p.x >= cam.left && p.x <= cam.right && p.y >= cam.bottom && p.y <= cam.top && -p.z >= cam.near && -p.z <= cam.far); } }
      return { out, fixedTexel, allInside: inside.every(Boolean), none: Assets.fitShadow(T, sun, new T.Scene()) }; }""")
    assert r["allInside"] and r["none"] is None
    assert r["out"]["texel"] < r["fixedTexel"] and r["out"]["size"] in (512, 1024, 2048)

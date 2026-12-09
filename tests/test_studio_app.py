"""Studio menu: production jobs (queue, cancel, error), brief validation, endpoints. Uses fake error (no model/browser)."""
import importlib.util
import json
import shlex
import sys
import threading
import time
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FAKE = f"{shlex.quote(sys.executable)} {shlex.quote(str(ROOT / 'tests' / 'fake_pipeline.py'))}"


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("STUDIO_PIPELINE_CMD", FAKE)
    spec = importlib.util.spec_from_file_location("studio_server", ROOT / "review" / "server.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.RUNS = tmp_path / "runs"
    mod.RUNS.mkdir()
    mod._MANAGER = None
    srv = ThreadingHTTPServer(("127.0.0.1", 0), mod.H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", mod
    srv.shutdown()


def get(u):
    return json.load(urllib.request.urlopen(u))


def post(u, body=None):
    req = urllib.request.Request(u, json.dumps(body or {}).encode(), {"Content-Type": "application/json"})
    try:
        return 200, json.load(urllib.request.urlopen(req))
    except urllib.error.HTTPError as e:
        return e.code, json.load(e)


BRIEF = {"game_name": "Test Game", "genre": "puzzle", "audience": "adults", "tone": "calm", "core_mechanic": "Flip cards to find pairs.", "cta_text": "PLAY NOW",
         "brand_rules": ["gambling"], "visual_style": "cute", "max_variants": 3}


def wait(base, jid, states, timeout=20):
    t = time.time()
    while time.time() - t < timeout:
        j = get(f"{base}/api/job/{jid}")
        if j["status"] in states:
            return j
        time.sleep(0.15)
    raise AssertionError(f"zaman aşımı: {get(f'{base}/api/job/{jid}')['status']}")


def test_pages_and_static_endpoints(app):
    base, _ = app
    assert b"Playable Ad" in urllib.request.urlopen(base + "/").read()
    assert b"Review" in urllib.request.urlopen(base + "/review").read()
    with urllib.request.urlopen(base + "/ui-font/inter.woff2") as r:                          # the UI font is served locally, never from the network
        assert r.headers["Content-Type"] == "font/woff2" and r.read(4) == b"wOF2"
    assert b"fonts.googleapis" not in urllib.request.urlopen(base + "/").read()
    o = get(base + "/api/options")
    assert set(o) == {"module", "visual_styles", "style", "scene", "font", "character"}
    assert [m["id"] for m in o["module"]] == ["match3", "bottle_sort", "block_blast", "cannon_smash", "merge_up"] and all(m["mechanic"] for m in o["module"])   # from the registry: tag + default mechanic
    assert len(o["visual_styles"]) >= 6 and all(v["words"] and "locks" in v for v in o["visual_styles"])
    assert [x["name_en"].split(" (")[0] for x in get(base + "/api/presets")][:4] == ["Magic Sort", "Gem Rush", "Merge Garden", "Block Blast"]   # only the developed games are offered
    s = get(base + "/api/status")
    assert {"ollama", "need", "running", "queued"} <= set(s)


def test_presets_are_valid_briefs():
    from studio.brief import Brief
    for p in json.loads((ROOT / "review" / "presets.json").read_text()):
        Brief.model_validate(p["brief"])


def test_generate_runs_job_and_run_appears_with_config_summary(app):
    base, _ = app
    code, r = post(base + "/api/generate", {"brief": {**BRIEF, "preferred_module": "bottle_sort", "preferred_style": "chunky", "preferred_scene": "space"}, "options": {"no_judge": False}})
    assert code == 200 and r["ok"]
    j = wait(base, r["id"], {"done", "failed"})
    assert j["status"] == "done" and j["run_id"].startswith("test-game-")
    assert "[modül] bottle_sort" in get(f"{base}/api/job/{r['id']}")["log"]
    runs = get(base + "/api/runs")
    assert runs[0]["module"] == "bottle_sort" and runs[0]["style"] == "chunky" and runs[0]["scene"] == "space" and runs[0]["variants"] == 3 and runs[0]["passed"] == 3
    assert b"Rapor" in urllib.request.urlopen(f"{base}/run/{j['run_id']}/report.md").read()
    assert get(f"{base}/api/run/{j['run_id']}/brief")["game_name"] == "Test Game"
    assert not any(x["id"] == "_jobs" for x in runs)                     # work folder does not count as run


def test_invalid_brief_is_rejected_with_details(app):
    base, _ = app
    code, r = post(base + "/api/generate", {"brief": {**BRIEF, "game_name": ""}})
    assert code == 400 and r["details"]
    code, r = post(base + "/api/generate", {"brief": {**BRIEF, "preferred_style": "wild"}})
    assert code == 400 and any("preferred_style" in d for d in r["details"])
    code, r = post(base + "/api/generate", {"brief": {**BRIEF, "max_variants": 99}})
    assert code == 400
    code, r = post(base + "/api/generate", {"brief": BRIEF, "options": {"model": "x; rm -rf /"}})
    assert code == 400 and "model" in r["error"]                          # command injection is blocked
    assert get(base + "/api/jobs") == []


def test_failed_job_reports_error(app):
    base, _ = app
    _, r = post(base + "/api/generate", {"brief": {**BRIEF, "game_name": "FAIL"}})
    j = wait(base, r["id"], {"done", "failed"})
    assert j["status"] == "failed" and "başarısız" in j["error"]


def test_queue_runs_one_at_a_time_and_cancel_works(app):
    base, mod = app
    _, slow = post(base + "/api/generate", {"brief": {**BRIEF, "game_name": "SLOW"}})
    wait(base, slow["id"], {"running"})
    _, q1 = post(base + "/api/generate", {"brief": {**BRIEF, "game_name": "Queued One"}})
    j = get(f"{base}/api/job/{q1['id']}")
    assert j["status"] == "queued" and j["position"] == 1
    assert get(base + "/api/status")["queued"] == 1
    assert post(base + f"/api/job/{q1['id']}/cancel")[1]["ok"] and get(f"{base}/api/job/{q1['id']}")["status"] == "cancelled"   # cancel the queued one
    assert post(base + f"/api/job/{slow['id']}/cancel")[1]["ok"]                                                                   # working cancellation (process is killed)
    assert wait(base, slow["id"], {"cancelled"})["status"] == "cancelled"
    _, nxt = post(base + "/api/generate", {"brief": BRIEF})                                                                         # queue is free after cancellation
    assert wait(base, nxt["id"], {"done"})["status"] == "done"


def test_log_offsets_and_id_validation(app):
    base, _ = app
    _, r = post(base + "/api/generate", {"brief": BRIEF})
    wait(base, r["id"], {"done"})
    full = get(f"{base}/api/job/{r['id']}")
    part = get(f"{base}/api/job/{r['id']}?offset={full['offset'] - 10}")
    assert full["log"].endswith(part["log"]) and len(part["log"]) <= 12
    for bad in ("..%2f..%2fetc", "zzzzzzzzzz", "ABCDEF0123"):
        with pytest.raises(urllib.error.HTTPError):
            urllib.request.urlopen(f"{base}/api/job/{bad}")
    assert post(base + "/api/job/not-a-job/cancel")[0] == 404


def test_interrupted_jobs_are_marked_on_restart(app, tmp_path):
    base, mod = app
    jdir = mod.RUNS / "_jobs" / "abcdef0123"
    jdir.mkdir(parents=True)
    (jdir / "job.json").write_text(json.dumps({"id": "abcdef0123", "status": "running", "created": 1.0, "brief": BRIEF, "options": {}}))
    mod._MANAGER = None
    assert [j["status"] for j in mod.manager().list() if j["id"] == "abcdef0123"] == ["interrupted"]


def test_concurrent_first_requests_create_a_single_manager_and_never_break(app):
    """Regression (2026-11-05): when /api/status and /api/jobs arrive simultaneously at page load, two job managers are born, resulting in half a job.json and KeyError('created')."""
    base, mod = app
    mod._MANAGER = None
    seen = []
    ts = [threading.Thread(target=lambda: seen.append(id(mod.manager()))) for _ in range(30)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert len(set(seen)) == 1
    _, r = post(base + "/api/generate", {"brief": {**BRIEF, "max_variants": 5}})
    bad = []
    t0 = time.time()
    while time.time() - t0 < 4:                                            # query continuously while job is running
        for u in (f"{base}/api/jobs", f"{base}/api/job/{r['id']}", f"{base}/api/status"):
            try:
                json.load(urllib.request.urlopen(u))
            except Exception as e:  # noqa: BLE001
                bad.append((u, repr(e)))
        if get(f"{base}/api/job/{r['id']}")["status"] == "done":
            break
    assert not bad, bad[:2]
    assert get(f"{base}/api/job/{r['id']}")["status"] == "done"


def test_run_id_is_parsed_regardless_of_output_directory_name(tmp_path, monkeypatch):
    """Regression (2026-11-05): run identity depended on the output folder being named 'runs'; successful jobs appeared as 'error' on servers started with another name."""
    monkeypatch.setenv("STUDIO_PIPELINE_CMD", FAKE)
    sys.path.insert(0, str(ROOT / "review"))
    import jobs
    out = tmp_path / "benim klasörüm"                       # name is empty or does not contain 'runs'
    out.mkdir()
    m = jobs.JobManager(out)
    j = m.submit(BRIEF, {})
    for _ in range(100):
        g = m.get(j["id"])
        if g["status"] in ("done", "failed"):
            break
        time.sleep(0.1)
    assert g["status"] == "done" and g["run_id"].startswith("test-game-"), g


def test_favicon_is_silent_and_final_log_is_complete(app):
    base, _ = app
    assert urllib.request.urlopen(base + "/favicon.ico").status == 204
    assert urllib.request.urlopen(base + "/apple-touch-icon.png").status == 204        # browsers ask for it by themselves: no 404 in the console
    _, r = post(base + "/api/generate", {"brief": BRIEF})
    j = wait(base, r["id"], {"done"})
    full = get(f"{base}/api/job/{r['id']}")
    assert "Rapor:" in full["log"] and "[varyant] v02" in full["log"]


# ---- asset library endpoints ----
def _raw_post(url, body: bytes):
    req = urllib.request.Request(url, body, {"Content-Type": "application/octet-stream"})
    try:
        return 200, json.load(urllib.request.urlopen(req))
    except urllib.error.HTTPError as e:
        return e.code, json.load(e)


def test_asset_library_api_end_to_end(app, tmp_path, monkeypatch):
    import io
    from PIL import Image
    from studio import assets as A
    monkeypatch.setattr(A, "ASSETS_DIR", tmp_path / "assets")
    base, _ = app
    roles = get(base + "/api/asset-roles")
    assert "character" in [r["id"] for r in roles["image_roles"]] and "win" in roles["audio_events"] and roles["moods"] == ["idle", "happy", "sad", "wow"]
    code, r = post(base + "/api/packs", {"name": "Acme Art", "owner": "Acme", "rights_confirmed": False})
    assert code == 400 and "onaylamalısın" in r["error"]                       # package is not opened without rights statement
    code, pk = post(base + "/api/packs", {"name": "Acme Art", "owner": "Acme", "rights_confirmed": True})
    assert code == 200
    b = io.BytesIO(); Image.new("RGBA", (50, 50), (255, 0, 0, 255)).save(b, "PNG")
    code, a = _raw_post(f"{base}/api/pack/{pk['id']}/upload?kind=image&role=character&tags=idle,fox&label=Fox", b.getvalue())
    assert code == 200 and a["role"] == "character" and a["tags"] == ["idle", "fox"]
    code, e = _raw_post(f"{base}/api/pack/{pk['id']}/upload?kind=image&role=item", b"<svg><script>alert(1)</script></svg>")
    assert code == 400 and "SVG" in e["error"]
    code, w = _raw_post(f"{base}/api/pack/{pk['id']}/upload?kind=audio&role=pop", b"RIFF\x24\x00\x00\x00WAVE" + b"\x00" * 30)
    assert code == 200 and w["mime"] == "audio/wav"
    assert get(base + "/api/packs")[0]["images"] == 1 and get(base + "/api/pack/" + pk["id"])["assets"][0]["label"] == "Fox"
    img = urllib.request.urlopen(f"{base}/asset/{pk['id']}/{a['id']}")
    assert img.headers["Content-Type"].startswith("image/webp") and img.headers["X-Content-Type-Options"] == "nosniff"
    code, u = post(f"{base}/api/pack/{pk['id']}/asset/{a['id']}", {"role": "item", "tags": ["gold"]})
    assert code == 200 and u["role"] == "item" and u["tags"] == ["gold"]
    assert post(f"{base}/api/pack/{pk['id']}/asset/{a['id']}", {"role": "hacker"})[0] == 400
    assert post(f"{base}/api/pack/{pk['id']}/asset/{a['id']}/delete")[0] == 200
    for bad in ("/asset/../../etc/passwd", "/api/pack/..%2fx", "/asset/x/zzzzzzzzzz"):
        try:
            urllib.request.urlopen(base + bad)
            raise AssertionError(bad)
        except urllib.error.HTTPError as err:
            assert err.code in (404, 400)
    assert post(f"{base}/api/pack/{pk['id']}/delete")[0] == 200 and get(base + "/api/packs") == []


def test_home_ui_module_lock_style_describe_own_assets_and_loading_screen(app, tmp_path, monkeypatch):
    """Interface: module is a locked choice only (or describe yourself), visual style presets + describe yourself, package loading/labeling, loading screen."""
    from PIL import Image
    from playwright.sync_api import sync_playwright
    from studio import assets as A
    monkeypatch.setattr(A, "ASSETS_DIR", tmp_path / "assets")
    base, mod = app
    Image.new("RGBA", (64, 64), (255, 0, 0, 255)).save(tmp_path / "fox.png")
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        pg = b.new_page(viewport={"width": 1280, "height": 1100})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(base + "/?lang=tr#gen")                                                                     # Create tab is no longer the opening tab
        pg.wait_for_selector("#module option >> nth=1", state="attached")
        pg.evaluate("setMode('brief')")                                                                                # Create opens in template mode; these checks are about the brief form
        pg.wait_for_function("document.getElementById('modhint').innerText.includes('kilitli')")   # onModule() runs after options are loaded
        assert not pg.is_visible("#core_mechanic")                                                # Studio v2: "describe yourself" option is missing, form opens with the first module
        assert pg.input_value("#module") == "match3"
        pg.select_option("#module", "match3")
        assert not pg.is_visible("#core_mechanic") and "kilitli" in pg.inner_text("#modhint")
        setstyle = lambda v: pg.evaluate("v => { document.getElementById('vstyle').value = v; onStyle(); }", v)   # noqa: E731  (style selector is in hidden container in Studio v2)
        setstyle("candy")
        assert pg.evaluate("document.getElementById('vsWrap').style.display") == "none" and pg.input_value("#preferred_scene") == "candy" and pg.input_value("#preferred_font") == "rounded"
        setstyle("")
        assert pg.evaluate("document.getElementById('vsWrap').style.display") != "none"
        pg.evaluate("document.getElementById('visual_style').value = 'my own cozy look'")
        # create + load + tag pack
        pg.click("#t-assets")
        pg.click("#newpack summary")
        pg.fill("#np_name", "UI Pack"); pg.fill("#np_owner", "Acme")
        pg.click('button:has-text("Paketi oluştur")'); pg.wait_for_timeout(400)
        assert "onaylamalısın" in pg.inner_text("#np_err")
        pg.check("#np_rights"); pg.click('button:has-text("Paketi oluştur")'); pg.wait_for_timeout(700)
        pg.set_input_files("#fileIn", [str(tmp_path / "fox.png")]); pg.wait_for_timeout(300)
        row = pg.query_selector(".stg")
        row.query_selector("select").select_option("character"); row.query_selector_all("input")[0].fill("happy, idle")
        pg.click("#upBtn"); pg.wait_for_timeout(1200)
        assert pg.eval_on_selector_all(".asset select", "e => e.map(x => x.value)") == ["character"]
        pack = A.list_packs()[0]
        assert A.get_pack(pack["id"])["assets"][0]["tags"] == ["happy", "idle"]
        # generate: provided brief and loading screen
        pg.click("#t-gen")
        for k, v in (("game_name", "UI Game"), ("cta_text", "GO"), ("genre", "puzzle"), ("audience", "all"), ("tone", "calm")):
            pg.fill("#" + k, v)
        pg.evaluate("v => { document.getElementById('asset_pack').value = v; onPack(); }", pack["id"])   # Studio v2: package selector is in a hidden container
        pg.click("#go"); pg.wait_for_timeout(500)
        assert pg.is_visible("#loading") and "üretiliyor" in pg.inner_text("#ltitle")
        pg.wait_for_selector("#lbox.done", timeout=30000)
        assert pg.inner_text("#ltitle") == "Hazır!" and pg.is_visible('#lbtn button:has-text("Önizle")')
        job = mod.manager().list()[0]
        br = job["brief"]
        assert br["preferred_module"] == "match3" and br["asset_pack"] == pack["id"] and br["visual_style"] == "my own cozy look" and "Swap neighbouring gems" in br["core_mechanic"]
        assert not errs, errs
        b.close()


def test_home_ui_english_default_toggle_and_no_emoji(app):
    """Site defaults to English; EN/TR button changes and remembers language; no emojis in UI (single icon set decision); logo + favicon."""
    from playwright.sync_api import sync_playwright
    base, _ = app
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        pg = b.new_page(viewport={"width": 1280, "height": 1000})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(base + "/#gen")
        pg.wait_for_selector("#module option >> nth=1", state="attached")
        pg.evaluate("setMode('brief')")                                                                                # Create opens in template mode; this check is about the brief form
        assert pg.inner_text("#t-gen") == "Create" and pg.inner_text("#go") == "Generate"
        opts = pg.eval_on_selector_all("#module option", "e => e.map(x => x.textContent)")
        assert not any("🔒" in o for o in opts) and any(o.strip() == "Match-3" for o in opts) and any(o.strip() == "Tube sort" for o in opts)
        pg.select_option("#module", "match3")
        assert "locked" in pg.inner_text("#modhint") and pg.inner_text("#modem") == ""
        assert pg.eval_on_selector("header .brand svg.lg", "e => e.getBoundingClientRect().width > 0")                  # logo loaded
        assert base and pg.evaluate("fetch('/logo.svg').then(r => r.headers.get('content-type'))") == "image/svg+xml"
        pg.click("#l-tr")
        assert pg.inner_text("#t-gen") == "Üret" and "kilitli" in pg.inner_text("#modhint")
        assert any("Kilitli".lower() not in o.lower() and "Eşleştir" in o or "Match-3" in o for o in pg.eval_on_selector_all("#module option", "e => e.map(x => x.textContent)"))
        pg.reload(); pg.wait_for_selector("#module option >> nth=1", state="attached")
        assert pg.inner_text("#t-gen") == "Üret"                                                   # preference remembered
        pg.click("#l-en")
        assert pg.inner_text("#t-gen") == "Create"
        assert not errs, errs
        b.close()


def test_delete_run_moves_to_trash_and_disappears_from_lists(app):
    """Old runs should not pile up in the list: delete -> moved to runs/_trash (no permanent deletion), removed from list and export."""
    base, mod = app
    for rid in ("old-aaa111", "keep-bbb222"):
        d = mod.RUNS / rid
        d.mkdir()
        (d / "manifest.json").write_text(json.dumps({"brief": {"game_name": rid}, "variants": [], "config": {}, "status": "ok"}))
    assert {r["id"] for r in get(base + "/api/runs")} == {"old-aaa111", "keep-bbb222"}
    code, r = post(base + "/api/run/old-aaa111/delete")
    assert code == 200 and r["ok"] and (mod.RUNS / "_trash" / r["trash"] / "manifest.json").exists()
    assert {x["id"] for x in get(base + "/api/runs")} == {"keep-bbb222"} and not (mod.RUNS / "old-aaa111").exists()
    assert post(base + "/api/run/old-aaa111/delete")[0] == 404                   # second time: none
    assert post(base + "/api/run/..%2Fx/delete")[0] in (404, 400)                # no path traversal
    assert (mod.RUNS / "keep-bbb222" / "manifest.json").exists()


def test_preview_handles_run_without_variants_and_has_tablet_landscape_devices(app):
    """Regression (2026-11-05): preview of the run standing at the gate gave 404. Now shows main game + reason; device: phone/tablet, portrait/landscape."""
    from playwright.sync_api import sync_playwright
    base, mod = app
    d = mod.RUNS / "demo-aaa111"
    d.mkdir()
    (d / "manifest.json").write_text(json.dumps({"brief": {"game_name": "Demo"}, "variants": [], "config": {}, "status": "gates_failed", "gates": {"ok": False, "failed": ["G6_kontrast[p]"]}}))
    (d / "index.html").write_text("<!doctype html><title>x</title><body>hello</body>")
    assert urllib.request.urlopen(base + "/run/demo-aaa111/index.html").read().startswith(b"<!doctype")
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        pg = b.new_page(viewport={"width": 1280, "height": 1000})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(base + "/#runs")
        pg.wait_for_selector("#runHideDemo")
        pg.wait_for_function("ALL_RUNS.length > 0")
        assert pg.locator(".run").count() == 0                                                         # demo/test runs are hidden by default
        pg.uncheck("#runHideDemo")
        pg.wait_for_selector(".run")
        pg.evaluate("preview('demo-aaa111')")                                                          # Studio card now opens Project Studio; preview modal opens from job list and loading screen
        pg.wait_for_selector("#pv")
        pg.wait_for_function("document.getElementById('pv').srcdoc.includes('hello')")                  # preview loaded with fetch + srcdoc (sandboxed iframe, no src)
        assert pg.get_attribute("#pv", "src") is None and pg.get_attribute("#pv", "sandbox") == "allow-scripts" and "G6_kontrast" in pg.inner_text("#mcontent")
        wh = lambda: pg.evaluate("(()=>{const r=document.getElementById('pwrap').getBoundingClientRect();return [r.width,r.height]})()")  # noqa: E731
        w, h = wh(); assert h > w                                   # phone portrait
        pg.click('.devs button[data-d="pl"]'); pg.wait_for_timeout(450); w, h = wh(); assert w > h * 1.5   # phone landscape
        pg.click('.devs button[data-d="tl"]'); pg.wait_for_timeout(450); w, h = wh(); assert w > h        # tablet landscape
        pg.click('.devs button[data-d="tp"]'); pg.wait_for_timeout(450); w, h = wh(); assert h > w        # tablet portrait
        assert pg.evaluate("document.getElementById('pv').style.width") == "768px"
        # review page: device selector
        d2 = mod.RUNS / "demo-aaa111"
        (d2 / "variants").mkdir()
        (d2 / "variants" / "v00.html").write_text("<body>v</body>")
        (d2 / "variants" / "v00.config.json").write_text("{}")
        (d2 / "manifest.json").write_text(json.dumps({"brief": {"game_name": "Demo"}, "variants": [{"id": "v00", "ok": True, "axes": [], "failed": []}], "config": {}, "status": "ok", "module": "memory", "attempts": []}))
        pg.goto(base + "/review?run=demo-aaa111")
        pg.wait_for_selector(".phone iframe")
        pg.select_option("#dev", "tl"); pg.wait_for_timeout(450)
        w, h = pg.evaluate("(()=>{const r=document.querySelector('.phone').getBoundingClientRect();return [r.width,r.height]})()")
        assert w > h and pg.evaluate("document.querySelector('.phone iframe').style.width") == "1024px"
        assert not errs, errs
        b.close()


def test_apply_revisions_endpoint_queues_a_revise_job_and_ui_reloads(app, monkeypatch):
    """Apply revisions: 400 if no pending revisions; if present, a job enters the queue, and the run is reloaded once finished."""
    monkeypatch.setenv("STUDIO_REVISE_CMD", f"{shlex.quote(sys.executable)} {shlex.quote(str(ROOT / 'tests' / 'fake_revise.py'))}")
    base, mod = app
    d = mod.RUNS / "rev-aaa111"
    d.mkdir()
    (d / "manifest.json").write_text(json.dumps({"brief": {"game_name": "Rev"}, "variants": [{"id": "v00", "ok": True, "axes": [], "failed": []}], "config": {}, "status": "ok", "module": "memory", "attempts": []}))
    assert post(base + "/api/run/rev-aaa111/revise")[0] == 400                       # nothing pending
    (d / "decisions.jsonl").write_text(json.dumps({"variant": "v00", "decision": "revize", "revise_request": "v01'deki sesi kullan", "ts": "2026-11-05T10:00:00"}) + "\n")
    code, r = post(base + "/api/run/rev-aaa111/revise")
    assert code == 200 and r["ok"] and r["pending"] == 1
    for _ in range(100):
        j = get(base + f"/api/job/{r['id']}?offset=0")
        if j["status"] in ("done", "failed"):
            break
        time.sleep(0.1)
    assert j["status"] == "done" and "revizyon" in j["log"] and j["run_id"] == "rev-aaa111" and j["kind"] == "revise"


def test_review_revise_needs_request_and_shows_apply_box_right_after_save(app):
    """Regression (2026-11-05): when request was written in the wrong box (Note), revision was never visible. Now: request is mandatory, if Note is filled it counts as a request, 'Apply Revisions' box appears immediately after recording."""
    from playwright.sync_api import sync_playwright
    base, mod = app
    d = mod.RUNS / "rv-aaa111"; (d / "variants").mkdir(parents=True)
    (d / "variants" / "v00.html").write_text("<body>v</body>"); (d / "variants" / "v00.config.json").write_text("{}")
    (d / "manifest.json").write_text(json.dumps({"brief": {"game_name": "Rv"}, "variants": [{"id": "v00", "ok": True, "axes": [], "failed": []}], "config": {}, "status": "ok", "module": "memory", "attempts": []}))
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True); pg = b.new_page(viewport={"width": 1280, "height": 900})
        pg.goto(base + "/review?run=rv-aaa111"); pg.wait_for_selector("#c-v00")
        pg.click('label:has(input[name="d-v00"][value="revize"]) span')
        assert pg.is_visible("#r-v00")
        pg.click("#sb-v00"); pg.wait_for_timeout(200)
        assert "first" in pg.inner_text("#re-v00") and not (d / "decisions.jsonl").exists()          # no request: not saved
        pg.fill("#n-v00", "change the music")                                                          # wrong box: the note counts as the request
        pg.click("#sb-v00"); pg.wait_for_selector("#revgo", timeout=5000)
        rec = json.loads((d / "decisions.jsonl").read_text().splitlines()[-1])
        assert rec["decision"] == "revize" and rec["revise_request"] == "change the music" and "1 revision" in pg.inner_text("#revwrap")
        b.close()


def test_upload_staging_fills_role_and_tags_from_file_names(app, tmp_path, monkeypatch):
    """Artist workflow ease: character__happy.png -> role character + label happy; tile__group-a__cat.png -> tile + group-a, cat; pop.wav -> sound event pop."""
    from PIL import Image
    from playwright.sync_api import sync_playwright
    from studio import assets as A
    monkeypatch.setattr(A, "ASSETS_DIR", tmp_path / "assets")
    base, mod = app
    p = A.create_pack("Name Guess", "Acme", True)
    Image.new("RGBA", (32, 32), (255, 0, 0, 255)).save(tmp_path / "character__happy.png")
    Image.new("RGBA", (32, 32), (0, 255, 0, 255)).save(tmp_path / "tile__group-a__cat.png")
    (tmp_path / "pop.wav").write_bytes(b"RIFF\x24\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x44\xac\x00\x00\x88\x58\x01\x00\x02\x00\x10\x00data\x00\x00\x00\x00")
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="chrome", headless=True); pg = b.new_page(viewport={"width": 1280, "height": 1000})
        pg.goto(base + "/?lang=en#assets"); pg.wait_for_selector(".pk"); pg.click(".pk"); pg.wait_for_selector("#fileIn", state="attached")
        pg.set_input_files("#fileIn", [str(tmp_path / n) for n in ("character__happy.png", "tile__group-a__cat.png", "pop.wav")]); pg.wait_for_timeout(300)
        rows = pg.eval_on_selector_all(".stg", "rs => rs.map(r => [r.querySelector('select').value, r.querySelectorAll('input')[0].value, r.querySelectorAll('input')[1].value])")
        assert rows == [["character", "happy", "happy"], ["tile", "group-a, cat", "cat"], ["pop", "", ""]], rows
        b.close()


def test_job_is_failed_when_the_pipeline_produced_no_playable(app, tmp_path, monkeypatch):
    """Regression (2026-11-05): when exiting with exit code 0 from the pipeline and manifest.status=config_failed, job appeared as 'done' (UI said 'Ready!' but no game existed)."""
    fake = tmp_path / "fail_pipeline.py"
    fake.write_text('''import json, sys
from pathlib import Path
out = Path(sys.argv[sys.argv.index("--out") + 1]); d = out / "x-abc123"; d.mkdir(parents=True, exist_ok=True)
(d / "manifest.json").write_text(json.dumps({"status": "config_failed", "errors": ["texts.title must be exactly 'X'"], "brief": {}, "variants": []}))
print("Durum: config_failed")
print("Rapor: " + str(d) + "/report.md")
''')
    monkeypatch.setenv("STUDIO_PIPELINE_CMD", f"{shlex.quote(sys.executable)} {shlex.quote(str(fake))}")
    base, mod = app
    mod._MANAGER = None
    brief = {"game_name": "X", "genre": "g", "audience": "a", "tone": "t", "core_mechanic": "m", "cta_text": "GO", "brand_rules": [], "max_variants": 2}
    code, r = post(base + "/api/generate", {"brief": brief, "options": {"no_judge": True}})
    assert code == 200
    for _ in range(100):
        j = get(base + f"/api/job/{r['id']}?offset=0")
        if j["status"] in ("done", "failed"):
            break
        time.sleep(0.1)
    assert j["status"] == "failed" and "config_failed" in j["error"] and "texts.title" in j["error"]


def test_server_listen_backlog_is_large(app):
    """The page fires ~20 requests at once on load; with the default backlog of 5 the overflow got connection resets and the lists stayed empty."""
    _, mod = app
    assert mod.Server.request_queue_size >= 64

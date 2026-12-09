"""Template run: a template plus a variant matrix, no brief and no LLM. The gate checker is a stub, so no browser is needed."""
import json
from pathlib import Path

import pytest

from studio import templaterun as T
from studio.config import validate_config
from studio.example import EXAMPLES


def _ok(path, module, brand):
    return {"ok": True, "failed": []}


def test_pools_and_auto_expand():
    p = T.pools("match3", "en")
    assert len(p["hook"]) == 5 and len(p["palette"]) == 6 and p["difficulty"] == [0.7, 1.0, 1.3]
    spec = T.normalise_spec({"module": "match3", "matrix": {"hook": "auto", "cta": "auto"}})
    assert spec["matrix"]["hook"] == p["hook"] and spec["limit"] == 30


@pytest.mark.parametrize("bad, text", [
    ({"module": "nope"}, "unknown template"),
    ({"module": "match3", "base": {"colour": "x"}}, "base may only"),
    ({"module": "match3", "matrix": {"speed": [1]}}, "matrix axes"),
    ({"module": "match3", "matrix": {"hook": list("abcdefghijklm")}}, "at most 12"),
    ({"module": "match3", "matrix": {"difficulty": [9]}}, "scales"),
    ({"module": "match3", "matrix": {"palette": [99]}}, "palette"),
    ({"module": "match3", "limit": 31}, "limit"),
    ({"module": "match3", "base": {"language": "xx"}}, "language"),
])
def test_bad_specs_are_refused_with_a_message(bad, text):
    with pytest.raises(T.SpecError, match=text):
        T.normalise_spec(bad)


def test_matrix_is_the_cartesian_product_and_base_is_v00():
    spec = T.normalise_spec({"module": "match3", "base": {"title": "Gem Rush", "cta": "PLAY NOW"},
                             "matrix": {"hook": ["Swap to match 3!", "Match 3 or more!"], "cta": ["PLAY FREE", "INSTALL FREE", "TRY IT NOW"], "palette": [0, 1]}})
    vs, skipped = T.expand(spec)
    assert skipped == [] and len(vs) == 1 + 2 * 3 * 2          # 12 combinations, none equal to the base (the base CTA is not in the list)
    assert vs[0]["id"] == "v00" and vs[0]["config"]["texts"]["title"] == "Gem Rush" and vs[0]["config"]["texts"]["cta"] == "PLAY NOW"
    assert len({json.dumps(v["config"], sort_keys=True) for v in vs}) == len(vs)
    assert all(validate_config(v["config"])[0] is not None for v in vs)
    assert {a for v in vs for a in v["axes"]} <= {"hook", "cta", "palette"}


def test_limit_takes_a_seeded_sample_and_is_repeatable():
    raw = {"module": "match3", "matrix": {"hook": "auto", "cta": "auto", "palette": "auto"}, "limit": 10, "seed": 5}
    a, _ = T.expand(T.normalise_spec(raw))
    b, _ = T.expand(T.normalise_spec(raw))
    c, _ = T.expand(T.normalise_spec({**raw, "seed": 6}))
    assert len(a) == 10 and [v["config"] for v in a] == [v["config"] for v in b]
    assert [v["config"] for v in a] != [v["config"] for v in c]


def test_difficulty_axis_changes_the_params():
    spec = T.normalise_spec({"module": "match3", "matrix": {"difficulty": [0.7, 1.3]}})
    vs, _ = T.expand(spec)
    assert len(vs) == 3 and {v["config"]["params"]["moves"] for v in vs} != {EXAMPLES["match3"]["params"]["moves"]}
    assert all("difficulty" in v["axes"] for v in vs[1:])


def test_plan_reports_count_without_rendering():
    p = T.plan({"module": "match3", "matrix": {"hook": "auto", "palette": "auto"}})
    assert p["count"] == 29                                   # 30 combinations are over the limit: 29 sampled plus the base; the sample has no copy of the base
    assert p["est_seconds"] == -(-p["count"] // T.default_workers(p["count"])) * 29 + 10 and p["axes"] == ["hook", "palette"]


def test_invalid_base_is_reported():
    with pytest.raises(T.SpecError, match="base settings"):
        T.expand(T.normalise_spec({"module": "match3", "base": {"theme": {"bg": "#000000", "fg": "#010101", "accent": "#020202", "cta_bg": "#030303", "cta_fg": "#040404"}}}))


def test_run_writes_a_manifest_the_studio_can_read(tmp_path):
    m = T.run({"module": "match3", "base": {"title": "Gem Rush"}, "matrix": {"cta": ["PLAY FREE", "TRY IT NOW"], "palette": [0, 2]}}, tmp_path, checker=_ok, log=lambda *_: None)
    out = tmp_path / m["out"].split("/")[-1]
    man = json.loads((out / "manifest.json").read_text())
    assert man["status"] == "ok" and man["template_run"] is True and man["module"] == "match3" and man["brief"]["game_name"] == "Gem Rush"
    assert [v["id"] for v in man["variants"]][0] == "v00" and all(v["ok"] for v in man["variants"])
    assert (out / "index.html").exists() and (out / "config.json").exists() and (out / "brief.json").exists()
    assert all((out / "variants" / f"{v['id']}.html").read_text().startswith("<!") for v in man["variants"])
    assert man["gates"] == {"ok": True, "failed": []} and man["tokens"] == 0


def test_a_failing_variant_is_recorded_and_a_failing_base_stops_the_run_status(tmp_path):
    def chk(path, module, brand):
        return {"ok": False, "failed": ["G6_kontrast[p]"]} if path.stem == "v01" else {"ok": True, "failed": []}
    m = T.run({"module": "match3", "matrix": {"palette": [1, 2]}}, tmp_path, checker=chk, log=lambda *_: None)
    assert m["status"] == "ok" and [v["ok"] for v in m["variants"]] == [True, False, True]
    m2 = T.run({"module": "match3", "base": {"title": "Other"}, "matrix": {}}, tmp_path, checker=lambda *a: {"ok": False, "failed": ["G1_boyut"]}, log=lambda *_: None)
    assert m2["status"] == "gates_failed"


def test_without_gate_checks_variants_are_marked_unchecked(tmp_path):
    m = T.run({"module": "match3", "matrix": {"cta": ["PLAY FREE", "TRY IT NOW"]}}, tmp_path, check_variants=False, log=lambda *_: None)
    assert m["status"] == "ok" and all(v["ok"] is None for v in m["variants"]) and m["gates"]["ok"] is None


# ---- API and job queue (a real subprocess, gates off, so no browser is needed)

def _server(tmp_path, monkeypatch):
    import threading
    from http.server import ThreadingHTTPServer

    from review import server
    runs = tmp_path / "runs"
    runs.mkdir()
    monkeypatch.setattr(server, "RUNS", runs)
    monkeypatch.setattr(server, "_MGR", None, raising=False)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), server.H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1], runs


def _post(port, path, body):
    import urllib.error
    import urllib.request
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())


def test_plan_endpoint_and_bad_spec(tmp_path, monkeypatch):
    srv, port, _ = _server(tmp_path, monkeypatch)
    try:
        code, out = _post(port, "/api/template-plan", {"spec": {"module": "match3", "matrix": {"hook": "auto", "palette": "auto"}}})
        assert code == 200 and out["count"] == 29 and out["est_seconds"] == -(-29 // T.default_workers(29)) * 29 + 10
        code, out = _post(port, "/api/template-plan", {"spec": {"module": "nope"}})
        assert code == 400 and "unknown template" in out["error"]
    finally:
        srv.shutdown()
        srv.server_close()


def test_pools_endpoint(tmp_path, monkeypatch):
    import urllib.request
    srv, port, _ = _server(tmp_path, monkeypatch)
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/template-pools?module=match3&language=tr") as r:
            d = json.loads(r.read().decode())
        assert d["max"] == 30 and len(d["pools"]["palette"]) == 6 and d["pools"]["cta"][0] == "ÜCRETSİZ OYNA"
    finally:
        srv.shutdown()
        srv.server_close()


def test_template_job_runs_end_to_end_and_appears_as_a_run(tmp_path, monkeypatch):
    import time
    import urllib.request
    srv, port, runs = _server(tmp_path, monkeypatch)
    try:
        code, out = _post(port, "/api/template-run", {"spec": {"module": "match3", "base": {"title": "Gem Rush"}, "matrix": {"cta": ["PLAY FREE", "TRY IT NOW"], "palette": [1]}}, "options": {"gates": False}})
        assert code == 200 and out["count"] == 3
        for _ in range(120):
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/job/{out['id']}") as r:
                job = json.loads(r.read().decode())
            if job["status"] in ("done", "failed"):
                break
            time.sleep(0.5)
        assert job["status"] == "done", job
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/runs") as r:
            rs = json.loads(r.read().decode())
        row = next(x for x in rs if x["id"] == job["run_id"])
        assert row["game"] == "Gem Rush" and row["variants"] == 3 and row["module"] == "match3"
    finally:
        srv.shutdown()
        srv.server_close()


def test_create_page_template_mode_generates_variants_from_the_ui(tmp_path, monkeypatch):
    """Create opens in template mode: plan updates live, 'Skip gate checks' + Generate yields a run with the planned variant count."""
    import urllib.request
    from playwright.sync_api import sync_playwright
    srv, port, runs = _server(tmp_path, monkeypatch)
    base = f"http://127.0.0.1:{port}"
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(channel="chrome", headless=True)
            pg = b.new_page(viewport={"width": 1280, "height": 1000})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(base + "/#gen")
            pg.wait_for_selector("#tplGrid > *")
            assert pg.is_visible("#tplMode") and not pg.is_visible("#briefMode")
            pg.fill("#tpl_title", "Gem Rush UI")
            pg.check("#tpl_nogates")
            pg.wait_for_function("document.getElementById('tplPlan').textContent.includes('no gate checks')")
            n = pg.evaluate("parseInt(document.getElementById('tplPlan').textContent)")
            assert 1 <= n <= 30
            pg.click("#tplGo")
            pg.wait_for_function("document.getElementById('lbox') && document.getElementById('lbox').className.includes('done')", timeout=90000)
            b.close()
        with urllib.request.urlopen(base + "/api/runs") as r:
            rs = json.loads(r.read().decode())
        row = next(x for x in rs if x["game"] == "Gem Rush UI")
        assert row["variants"] == n and not errs
    finally:
        srv.shutdown()
        srv.server_close()


def test_parallel_gate_checks_keep_order_and_results(tmp_path):
    """With several workers the checks overlap, but every variant keeps its own result and the manifest keeps spec order."""
    import threading
    import time
    live, peak, lock = [0], [0], threading.Lock()

    def chk(path, module, brand):
        with lock:
            live[0] += 1
            peak[0] = max(peak[0], live[0])
        time.sleep(0.05)
        with lock:
            live[0] -= 1
        return {"ok": "v03" not in str(path), "failed": ["G1_boyut"] if "v03" in str(path) else []}
    m = T.run({"module": "match3", "matrix": {"cta": ["PLAY FREE", "TRY IT NOW", "GET IT"], "palette": [1, 2]}}, tmp_path, checker=chk, workers=4, log=lambda *_: None)
    assert [v["id"] for v in m["variants"]] == sorted(v["id"] for v in m["variants"])
    assert [v["id"] for v in m["variants"] if v["ok"] is False] == ["v03"] and peak[0] > 1


def test_export_approved_zips_only_approved_variants_per_network(tmp_path, monkeypatch):
    """Batch export: approved ("kabul" from Review, "onay" from Studio) variants only, every network, with a report that shows gate status."""
    import io
    import urllib.error
    import urllib.request
    import zipfile
    srv, port, runs = _server(tmp_path, monkeypatch)
    base = f"http://127.0.0.1:{port}"
    try:
        m = T.run({"module": "match3", "base": {"title": "Batch Test"}, "matrix": {"palette": [1, 2]}}, runs, check_variants=False, log=lambda *_: None)
        rid = Path(m["out"]).name
        url = f"{base}/api/run/{rid}/export-approved"
        try:
            urllib.request.urlopen(url)
            raise AssertionError("expected 400 without approvals")
        except urllib.error.HTTPError as e:
            assert e.code == 400
        for vid, dec in (("v00", "onay"), ("v01", "red"), ("v02", "kabul")):
            if dec != "kabul":
                code, out = _post(port, "/api/tweak/decision", {"run_id": rid, "variant": vid, "decision": "approved" if dec == "onay" else "rejected"})
                assert code == 200, out
        (Path(m["out"]) / "decisions.jsonl").open("a").write(json.dumps({"variant": "v02", "decision": "kabul", "ts": "2026-12-05T10:00:00"}) + "\n")
        with urllib.request.urlopen(url) as r:
            z = zipfile.ZipFile(io.BytesIO(r.read()))
        names = z.namelist()
        assert "EXPORT_REPORT.md" in names
        assert any(n.startswith("applovin/") and "_v00_" in n for n in names) and any("_v02_" in n for n in names)
        assert not any("_v01_" in n for n in names)
        assert len([n for n in names if n != "EXPORT_REPORT.md"]) == 2 * 6
        assert "not checked" in z.read("EXPORT_REPORT.md").decode()
        with urllib.request.urlopen(f"{base}/api/run/{rid}/ledger") as r:                  # decisions made through the UI are chained (v02 was appended by hand, unchained, so the chain is reported broken there)
            led = json.loads(r.read().decode())
        assert led["chained"] == 2 and led["first_bad"] == 3 and not led["ok"]
        with urllib.request.urlopen(url + "?network=unity") as r:
            assert all(n.startswith("unity/") or n == "EXPORT_REPORT.md" for n in zipfile.ZipFile(io.BytesIO(r.read())).namelist())
    finally:
        srv.shutdown()
        srv.server_close()


def test_template_mode_brand_colours_become_the_base_theme_and_switch_the_palette_axis_off(tmp_path, monkeypatch):
    """Brand colours in template mode: v00 carries the (contrast-checked) brand theme, the palette axis is disabled, the plan counts without it."""
    from playwright.sync_api import sync_playwright
    srv, port, runs = _server(tmp_path, monkeypatch)
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(channel="chrome", headless=True)
            pg = b.new_page(viewport={"width": 1280, "height": 1000})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"http://127.0.0.1:{port}/#gen")
            pg.wait_for_selector("#tplGrid > *")
            pg.wait_for_selector("#ax_on_palette")
            pg.check("#ax_on_palette")
            pg.click("details.more > summary >> nth=0")                  # brand colours sit under "More settings"
            pg.check("#tpl_brand")
            pg.fill("#tpl_bk_pri", "#102030")
            pg.wait_for_function("window.TPL && TPL.theme && TPL.theme.bg === '#102030'")
            assert pg.is_disabled("#ax_on_palette") and not pg.is_checked("#ax_on_palette")
            spec = pg.evaluate("tplSpec()")
            assert spec["base"]["theme"]["bg"] == "#102030" and "palette" not in spec["matrix"]
            pg.uncheck("#tpl_brand")
            assert pg.evaluate("tplSpec().base.theme") is None and not pg.is_disabled("#ax_on_palette")
            b.close()
        assert not errs
    finally:
        srv.shutdown()
        srv.server_close()


def test_brand_theme_in_base_is_kept_by_every_variant_that_does_not_vary_the_palette():
    from studio.brandkit import to_brief_fields
    theme = to_brief_fields({"primary": "#102030", "accent": "#ffb703", "cta": "#2ecc71"})["brand_theme"]
    spec = T.normalise_spec({"module": "match3", "base": {"theme": theme}, "matrix": {"cta": ["PLAY FREE", "TRY IT NOW"], "hook": "auto"}})
    vs, _ = T.expand(spec)
    assert len(vs) > 3 and all(v["config"]["theme"] == theme for v in vs)


# ---- Run page (variant grid + inspector) and thumbnails

def test_thumbnail_endpoint_404_then_generated_once_and_served(tmp_path, monkeypatch):
    """No thumbnail yet -> 404 JSON; POST starts the one-time background job; then the jpeg is served and nothing is missing."""
    import time
    import urllib.error
    import urllib.request
    srv, port, runs = _server(tmp_path, monkeypatch)
    base = f"http://127.0.0.1:{port}"
    try:
        m = T.run({"module": "match3", "base": {"title": "Thumb Test"}, "matrix": {"palette": [1]}}, runs, check_variants=False, log=lambda *_: None)
        rid = Path(m["out"]).name
        try:
            urllib.request.urlopen(f"{base}/api/run/{rid}/thumb/v00.jpg")
            raise AssertionError("expected 404 before generation")
        except urllib.error.HTTPError as e:
            assert e.code == 404
        code, out = _post(port, f"/api/run/{rid}/thumbs", {})
        assert code == 200 and out["missing"] == 2
        deadline = time.time() + 60
        while time.time() < deadline and not (Path(m["out"]) / "thumbs" / "v01.jpg").exists():
            time.sleep(0.5)
        with urllib.request.urlopen(f"{base}/api/run/{rid}/thumb/v00.jpg") as r:
            assert r.headers["Content-Type"] == "image/jpeg" and r.read(3) == b"\xff\xd8\xff"
        time.sleep(0.5)
        code, out = _post(port, f"/api/run/{rid}/thumbs", {})
        assert out["missing"] == 0                                                          # made once, not again
    finally:
        srv.shutdown()
        srv.server_close()


def test_run_page_grid_filters_inspector_and_approval(tmp_path, monkeypatch):
    """#run/<id>: a card per variant, filter chips with counts, inspector follows selection, approving updates 'Export approved (N)' and the log is chained."""
    import urllib.request
    from playwright.sync_api import sync_playwright
    srv, port, runs = _server(tmp_path, monkeypatch)
    base = f"http://127.0.0.1:{port}"
    try:
        m = T.run({"module": "match3", "base": {"title": "Run Page"}, "matrix": {"palette": [1, 2]}}, runs, check_variants=False, log=lambda *_: None)
        rid = Path(m["out"]).name
        with sync_playwright() as p:
            b = p.chromium.launch(channel="chrome", headless=True)
            pg = b.new_page(viewport={"width": 1280, "height": 900})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"{base}/#run/{rid}")
            pg.wait_for_selector(".rw-card")
            n = pg.locator(".rw-card").count()
            assert n == m["variants"] if isinstance(m.get("variants"), int) else n >= 2
            assert "Run Page" in pg.inner_text("#rwTitle")
            assert pg.is_disabled("#rwExp") and "(0)" in pg.inner_text("#rwExp")
            pg.click("#rwBar .rw-f:has-text('Not checked')")                               # gates were skipped -> all unchecked
            assert pg.locator(".rw-card").count() == n
            pg.click("#rwBar .rw-f:has-text('Passed')")
            assert pg.locator(".rw-card").count() == 0 and "No variants match" in pg.inner_text("#rwGrid")
            pg.click("#rwBar .rw-f:has-text('All')")
            pg.locator(".rw-card").nth(1).click()
            assert pg.get_attribute("#rwFrame", "data-v") == "v01"
            pg.locator(".rw-card").nth(1).locator("button.a").click()
            pg.wait_for_function("document.getElementById('rwExp').textContent.includes('(1)')")
            assert not pg.is_disabled("#rwExp")
            pg.click("#rwBar .rw-f:has-text('Approved')")
            assert pg.locator(".rw-card").count() == 1
            pg.click("#p-run .rw-back")                                                     # leaving the page must stop the playing game (sound)
            assert pg.locator("#rwFrame").count() == 0
            pg.goto(f"{base}/#run/{rid}")
            pg.reload()                                                                     # the route survives a reload
            pg.wait_for_selector(".rw-card")
            assert "(1)" in pg.inner_text("#rwExp")
            b.close()
        with urllib.request.urlopen(f"{base}/api/run/{rid}/ledger") as r:
            assert json.loads(r.read().decode())["ok"]
        assert not errs
    finally:
        srv.shutdown()
        srv.server_close()


def test_run_page_keyboard_shortcuts(tmp_path, monkeypatch):
    """K moves to the next card and J to the previous (like the keys sit on the keyboard); A approves, R rejects; keys are ignored while typing in a field."""
    from playwright.sync_api import sync_playwright
    srv, port, runs = _server(tmp_path, monkeypatch)
    base = f"http://127.0.0.1:{port}"
    try:
        m = T.run({"module": "match3", "base": {"title": "Keys"}, "matrix": {"palette": [1, 2, 3]}}, runs, check_variants=False, log=lambda *_: None)
        rid = Path(m["out"]).name
        with sync_playwright() as p:
            b = p.chromium.launch(channel="chrome", headless=True)
            pg = b.new_page(viewport={"width": 1280, "height": 900})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"{base}/#run/{rid}")
            pg.wait_for_selector(".rw-card")
            first = pg.evaluate("RW.sel")
            pg.keyboard.press("k")
            pg.wait_for_function("(f) => RW.sel !== f", arg=first)
            second = pg.evaluate("RW.sel")
            pg.keyboard.press("j")
            pg.wait_for_function("(f) => RW.sel === f", arg=first)
            pg.keyboard.press("k")
            pg.wait_for_function("(f) => RW.sel === f", arg=second)
            pg.keyboard.press("a")
            pg.wait_for_function("document.getElementById('rwExp').textContent.includes('(1)')")
            pg.keyboard.press("r")                                                          # reject flips the same variant
            pg.wait_for_function("document.getElementById('rwExp').textContent.includes('(0)')")
            pg.click("#rwBar .rw-f:has-text('All')")
            pg.evaluate("document.body.insertAdjacentHTML('beforeend', '<input id=\"kb_probe\">')")
            pg.focus("#kb_probe")
            pg.keyboard.type("ajr")                                                         # typing must not approve or move
            assert pg.evaluate("RW.sel") == second and "(0)" in pg.inner_text("#rwExp")
            b.close()
        assert not errs
    finally:
        srv.shutdown()
        srv.server_close()


def test_template_preview_thumbnails_are_made_once_and_served(tmp_path, monkeypatch):
    """Create's template cards: 404 before, one picture per template after, served as jpeg; an unknown name is refused."""
    import urllib.error
    import urllib.request

    from studio import thumbs
    srv, port, runs = _server(tmp_path, monkeypatch)
    base = f"http://127.0.0.1:{port}"
    try:
        try:
            urllib.request.urlopen(f"{base}/api/template-thumb/match3.jpg")
            raise AssertionError("expected 404 before generation")
        except urllib.error.HTTPError as e:
            assert e.code == 404
        assert "match3" in thumbs.template_missing(runs)
        assert thumbs.make_templates(runs, ["match3", "not_a_template"]) == 1
        with urllib.request.urlopen(f"{base}/api/template-thumb/match3.jpg") as r:
            assert r.headers["Content-Type"] == "image/jpeg" and r.read(3) == b"\xff\xd8\xff"
        assert "match3" not in thumbs.template_missing(runs)
        code, out = _post(port, "/api/template-thumbs", {})
        assert code == 200 and "missing" in out
    finally:
        srv.shutdown()
        srv.server_close()


def test_edit_opens_in_the_run_page_saves_a_new_variant_and_returns_to_the_grid(tmp_path, monkeypatch):
    """Edit is a panel inside the run page (no modal): it opens on the selected variant, 'Save as new variant' adds a card after Back, and leaving stops the preview."""
    from playwright.sync_api import sync_playwright
    srv, port, runs = _server(tmp_path, monkeypatch)
    base = f"http://127.0.0.1:{port}"
    try:
        m = T.run({"module": "match3", "base": {"title": "Edit Test"}, "matrix": {"palette": [1, 2]}}, runs, check_variants=False, log=lambda *_: None)
        rid = Path(m["out"]).name
        with sync_playwright() as p:
            b = p.chromium.launch(channel="chrome", headless=True)
            pg = b.new_page(viewport={"width": 1280, "height": 900})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"{base}/#run/{rid}")
            pg.wait_for_selector(".rw-card")
            n = pg.locator(".rw-card").count()
            pg.locator(".rw-card").nth(1).click()
            pg.click("text=Edit this variant")
            pg.wait_for_selector("#twVar")
            assert pg.input_value("#twVar") == "v01" and not pg.is_visible("#rwGrid") and not pg.is_visible("#modal")
            pg.wait_for_function("document.getElementById('twTitle').value !== ''")
            pg.fill("#twTitle", "Edited Title")
            pg.evaluate("twSave(true)")
            pg.wait_for_function("document.getElementById('twSaveMsg').textContent.includes('Saved as')", timeout=30000)
            pg.click("#rwEdit .rw-back")
            pg.wait_for_function(f"document.querySelectorAll('.rw-card').length === {n + 1}", timeout=15000)
            assert pg.locator("#twFrame").count() == 0 and not pg.is_visible("#rwEdit")
            b.close()
        assert not errs, errs
    finally:
        srv.shutdown()
        srv.server_close()


def test_edit_panel_warns_about_unsaved_changes_and_keeps_details_collapsed(tmp_path, monkeypatch):
    """Sliders and RL auto-balance sit in a closed Details group; an untouched panel closes without a question, an edited one asks first and stays on cancel."""
    from playwright.sync_api import sync_playwright
    srv, port, runs = _server(tmp_path, monkeypatch)
    base = f"http://127.0.0.1:{port}"
    try:
        m = T.run({"module": "match3", "base": {"title": "Dirty Test"}, "matrix": {"palette": [1]}}, runs, check_variants=False, log=lambda *_: None)
        rid = Path(m["out"]).name
        with sync_playwright() as p:
            b = p.chromium.launch(channel="chrome", headless=True)
            pg = b.new_page(viewport={"width": 1280, "height": 900})
            errs, dialogs = [], []
            pg.on("pageerror", lambda e: errs.append(str(e)))

            def on_dialog(d):
                dialogs.append(d.message)
                d.dismiss() if len(dialogs) == 1 else d.accept()
            pg.on("dialog", on_dialog)
            pg.goto(f"{base}/#run/{rid}")
            pg.wait_for_selector(".rw-card")
            pg.click("text=Edit this variant")
            pg.wait_for_function("document.getElementById('twTitle') && document.getElementById('twTitle').value !== '' && document.querySelectorAll('#twParams input').length > 0")
            assert pg.evaluate("document.getElementById('twAdv').open") is False
            assert pg.evaluate("document.getElementById('twAdv').contains(document.getElementById('twRlBox'))")
            pg.wait_for_timeout(1500)                                                       # let the first preview and RL evaluation settle
            pg.click("#rwEdit .rw-back")                                                    # nothing changed: no question
            pg.wait_for_function("document.getElementById('rwEdit').style.display === 'none'")
            assert dialogs == []
            pg.click("text=Edit this variant")
            pg.wait_for_function("document.getElementById('twTitle') && document.getElementById('twTitle').value !== '' && document.querySelectorAll('#twParams input').length > 0")
            pg.wait_for_timeout(1500)
            pg.fill("#twTitle", "Changed")
            pg.click("#rwEdit .rw-back")                                                    # first dialog is dismissed: stay
            assert len(dialogs) == 1 and pg.is_visible("#rwEdit") and pg.input_value("#twTitle") == "Changed"
            pg.click("#rwEdit .rw-back")                                                    # second is accepted: leave
            pg.wait_for_function("document.getElementById('rwEdit').style.display === 'none'")
            assert len(dialogs) == 2 and "unsaved" in dialogs[0].lower()
            b.close()
        assert not errs, errs
    finally:
        srv.shutdown()
        srv.server_close()


def test_ab_compare_plays_one_phone_at_a_time(tmp_path, monkeypatch):
    """Compare opens with both phones stopped; tapping one plays it and freezes the other (so only one makes sound)."""
    from playwright.sync_api import sync_playwright
    srv, port, runs = _server(tmp_path, monkeypatch)
    base = f"http://127.0.0.1:{port}"
    try:
        m = T.run({"module": "match3", "base": {"title": "Compare Test"}, "matrix": {"palette": [1]}}, runs, check_variants=False, log=lambda *_: None)
        rid = Path(m["out"]).name
        with sync_playwright() as p:
            b = p.chromium.launch(channel="chrome", headless=True)
            pg = b.new_page(viewport={"width": 1280, "height": 900})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"{base}/#run/{rid}")
            pg.wait_for_selector(".rw-card")
            pg.click("#rwCmp")
            pg.wait_for_selector("#cmpOA")
            live = lambda k: pg.evaluate(f"!!document.getElementById('cmpF{k}').getAttribute('srcdoc')")
            assert not live("A") and not live("B") and pg.is_visible("#cmpOA") and pg.is_visible("#cmpOB")
            pg.click("#cmpOA")
            pg.wait_for_function("!!document.getElementById('cmpFA').getAttribute('srcdoc')")
            assert live("A") and not live("B") and not pg.is_visible("#cmpOA") and pg.is_visible("#cmpOB")
            pg.click("#cmpOB")
            pg.wait_for_function("!!document.getElementById('cmpFB').getAttribute('srcdoc')")
            assert live("B") and not live("A") and pg.is_visible("#cmpOA") and not pg.is_visible("#cmpOB")
            b.close()
        assert not errs, errs
    finally:
        srv.shutdown()
        srv.server_close()


def test_edit_panel_is_turkish_and_keeps_small_goal_values(tmp_path, monkeypatch):
    """In Turkish mode the edit panel's labels, buttons and hints are translated; a tap_score goal of 14 is not forced up to the match3 slider range (which the schema then refuses)."""
    from playwright.sync_api import sync_playwright
    srv, port, runs = _server(tmp_path, monkeypatch)
    base = f"http://127.0.0.1:{port}"
    try:
        m = T.run({"module": "tap_score", "base": {"title": "Tr Test"}, "matrix": {"palette": [1]}}, runs, check_variants=False, log=lambda *_: None)
        rid = Path(m["out"]).name
        with sync_playwright() as p:
            b = p.chromium.launch(channel="chrome", headless=True)
            pg = b.new_page(viewport={"width": 1280, "height": 900})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"{base}/?lang=tr#run/{rid}")
            pg.wait_for_selector(".rw-card")
            pg.evaluate("rwEdit()")
            pg.wait_for_function("document.getElementById('twTitle') && document.getElementById('twTitle').value !== '' && document.querySelectorAll('#twParams input').length > 0")
            pg.wait_for_timeout(1500)
            text = pg.inner_text("#twModal")
            for want in ("Önizlemeyi güncelle", "Varyant", "Dışa aktarma hedefi", "Kalite kontrolleri", "Ayrıntılar"):
                assert want in text, want
            for left in ("Update preview", "Export Target", "QA checks", "Pending review"):
                assert left not in text, left
            assert pg.get_attribute("#twDecNote", "placeholder") == "İnceleme notu (isteğe bağlı)"
            assert pg.evaluate("twCollectConfig().params.goal") == 14 and pg.inner_text("#twErr") == ""
            b.close()
        assert not errs, errs
    finally:
        srv.shutdown()
        srv.server_close()


def test_empty_runs_offer_a_sample_project(tmp_path, monkeypatch):
    """With no runs the Runs tab offers a sample project; one click starts a template run that ends as a normal run card."""
    from playwright.sync_api import sync_playwright
    srv, port, runs = _server(tmp_path, monkeypatch)
    base = f"http://127.0.0.1:{port}"
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(channel="chrome", headless=True)
            pg = b.new_page(viewport={"width": 1280, "height": 900})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"{base}/#runs")
            pg.wait_for_selector(".empty-card")
            pg.click(".empty-card >> text=Load a sample project")
            pg.wait_for_selector(".run", timeout=240000)
            assert "Sample" in pg.inner_text(".run")
            b.close()
        assert not errs, errs
    finally:
        srv.shutdown()
        srv.server_close()


@pytest.mark.parametrize("module", ["block_blast", "cannon_smash", "draw_shield", "gate_rush", "merge_up", "odd_one", "pin_pull", "tap_away"])
def test_difficulty_axis_gives_an_easier_and_a_harder_level_for_plugin_games(module):
    variants, skipped = T.expand(T.normalise_spec({"module": module, "matrix": {"difficulty": [0.7, 1.0, 1.3]}, "limit": 8}))
    assert not skipped and len(variants) == 3                      # base (= 1.0), easy, hard; none rejected by the config rules
    assert all(v["axes"] == ["difficulty"] for v in variants[1:])

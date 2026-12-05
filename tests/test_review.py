"""M4: inceleme arayüzü sunucusu + hazırlık (kural uyarıları, dondurulmuş hakem prompt'u)."""
import importlib.util
import json
import re
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from studio import review_prep

ROOT = Path(__file__).resolve().parents[1]


def _load_server():
    spec = importlib.util.spec_from_file_location("review_server", ROOT / "review" / "server.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_judge_prompt_is_identical_to_frozen_experiment():
    src = (ROOT / "experiments/007-golden-set/run_judge_hookmulti_noclause.py").read_text()
    frozen = re.search(r'PROMPT = """(.*?)"""', src, re.S).group(1)
    assert review_prep.PROMPT == frozen


def test_brand_hits_word_boundary_and_case():
    t = {"title": "Dino Dash", "hook": "Extinction made fun!", "win": "You love GAMBLING!", "cta": "PLAY"}
    hits = review_prep.brand_hits(t, ["extinction", "gambling", "drugs"])
    assert {(h["rule"], h["field"]) for h in hits} == {("extinction", "hook"), ("gambling", "win")}
    assert review_prep.brand_hits({"title": "Scarycat", "hook": "", "win": "", "cta": ""}, ["scary"]) == []  # kelime sınırı


@pytest.fixture
def served(tmp_path):
    runs = tmp_path / "runs"
    d = runs / "demo-abc123"
    (d / "variants").mkdir(parents=True)
    (d / "review" / "frames").mkdir(parents=True)
    cfg = {"module": "memory", "texts": {"title": "T", "hook": "Extinction made fun!", "win": "W", "cta": "GO"}, "theme": {}}
    (d / "manifest.json").write_text(json.dumps({"status": "ok", "brief": {"game_name": "G", "brand_rules": ["extinction"]}, "module": "memory", "model": "m",
                                                  "attempts": [{}], "gates": {"ok": True, "failed": []},
                                                  "variants": [{"id": "v00", "axes": [], "diff": {}, "ok": True, "failed": []},
                                                               {"id": "v01", "axes": [], "diff": {}, "ok": True, "failed": []}]}))
    for v in ("v00", "v01"):
        (d / "variants" / f"{v}.config.json").write_text(json.dumps(cfg))
        (d / "variants" / f"{v}.html").write_text("<html>ok</html>")
    (d / "review" / "review.json").write_text(json.dumps({"judge_model": "x", "variants": [
        {"id": "v00", "brand_hits": [{"rule": "extinction", "field": "hook"}], "judge": {"hook_match": "no", "reason": "r", "model": "x"}, "frames": ["frames/v00_0.png"]},
        {"id": "v01", "brand_hits": [], "judge": {"hook_match": "yes", "reason": "ok", "model": "x"}, "frames": []}]}))
    mod = _load_server()
    mod.RUNS = runs
    srv = ThreadingHTTPServer(("127.0.0.1", 0), mod.H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", d, mod
    srv.shutdown()


def _get(u):
    return json.load(urllib.request.urlopen(u))


def _post(u, body):
    req = urllib.request.Request(u, json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        return json.load(urllib.request.urlopen(req))
    except urllib.error.HTTPError as e:
        return {"http": e.code, **json.load(e)}


def test_run_listing_and_view(served):
    base, d, _ = served
    assert _get(base + "/api/runs")[0]["variants"] == 2
    v = _get(base + "/api/run/demo-abc123")
    assert v["prepared"] and v["variants"][0]["review"]["brand_hits"][0]["rule"] == "extinction"


def test_decision_is_appended_with_warnings_shown(served):
    base, d, _ = served
    r = _post(base + "/api/decide", {"run": "demo-abc123", "variant": "v00", "decision": "ret", "note": "yasaklı kelime"})
    assert r["ok"]
    _post(base + "/api/decide", {"run": "demo-abc123", "variant": "v00", "decision": "revize", "revise_request": "hook'u değiştir"})  # son kayıt geçerli, geçmiş korunur
    rows = [json.loads(x) for x in (d / "decisions.jsonl").read_text().splitlines()]
    assert len(rows) == 2 and rows[0]["warnings_shown"]["brand_hits"] and rows[0]["warnings_shown"]["hook_match"] == "no"
    assert _get(base + "/api/run/demo-abc123")["variants"][0]["decision"]["decision"] == "revize"


def test_invalid_input_rejected_and_no_path_traversal(served):
    base, d, _ = served
    assert _post(base + "/api/decide", {"run": "demo-abc123", "variant": "v00", "decision": "belki"}).get("http") == 400
    assert _post(base + "/api/decide", {"run": "../x", "variant": "v00", "decision": "ret"}).get("http") == 400
    assert _post(base + "/api/decide", {"run": "demo-abc123", "variant": "../v00", "decision": "ret"}).get("http") == 400
    for bad in ("/run/..%2f..%2fetc/variants/v00.html", "/run/demo-abc123/variants/..%2fmanifest.json", "/run/demo-abc123/frames/..%2f..%2fmanifest.json"):
        with pytest.raises(urllib.error.HTTPError):
            urllib.request.urlopen(served[0] + bad)
    assert not (d / "decisions.jsonl").exists()


def test_export_agreement(served):
    base, d, _ = served
    _post(base + "/api/decide", {"run": "demo-abc123", "variant": "v00", "decision": "ret"})
    _post(base + "/api/decide", {"run": "demo-abc123", "variant": "v01", "decision": "kabul"})
    a = _get(base + "/api/export")["uyari_uyumu"]
    assert a == {"n": 2, "uyarili": 1, "uyarili_ve_insan_kabul_etmedi": 1, "uyarisiz": 1, "uyarisiz_ve_insan_kabul_etmedi": 0}


def test_export_dialog_downloads_json_and_csv(tmp_path):
    """Dışa aktar yalnız özet göstermesin: JSON ve CSV dosyası indirilebilsin."""
    import importlib.util, json, threading
    from http.server import ThreadingHTTPServer
    from pathlib import Path
    from playwright.sync_api import sync_playwright
    root = Path(__file__).resolve().parent.parent
    spec = importlib.util.spec_from_file_location("studio_server_x", root / "review" / "server.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    mod.RUNS = tmp_path / "runs"; mod.RUNS.mkdir(); mod._MANAGER = None
    d = mod.RUNS / "demo-abc123"; d.mkdir()
    (d / "manifest.json").write_text(json.dumps({"brief": {"game_name": "D"}, "variants": [{"id": "v00", "ok": True, "axes": [], "failed": []}], "config": {}, "status": "ok", "module": "memory", "attempts": []}))
    (d / "decisions.jsonl").write_text(json.dumps({"variant": "v00", "decision": "kabul", "note": "güzel, \"iyi\"", "ts": "2026-11-05T10:00:00", "warnings_shown": None}) + "\n")
    srv = ThreadingHTTPServer(("127.0.0.1", 0), mod.H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True); pg = b.new_page(accept_downloads=True)
        pg.goto(f"http://127.0.0.1:{srv.server_address[1]}/review"); pg.wait_for_selector("#exp")
        pg.click("#exp"); pg.wait_for_selector("#xbody button")
        with pg.expect_download() as dj:
            pg.click('#xbody button:has-text("Download JSON")')
        data = json.loads(Path(dj.value.path()).read_text())
        assert data["rows"][0]["decision"] == "kabul" and data["uyari_uyumu"]["n"] == 1
        with pg.expect_download() as dc:
            pg.click('#xbody button:has-text("Download CSV")')
        txt = Path(dc.value.path()).read_text(encoding="utf-8-sig")
        assert txt.splitlines()[0].startswith("run,variant,decision") and '"güzel, ""iyi"""' in txt
        b.close()
    srv.shutdown()


def test_glb_preview_embeds_the_model_instead_of_fetching_it(served, tmp_path, monkeypatch):
    """The card iframe is sandboxed (opaque origin), so a fetch back to the server is blocked and the preview stays empty.
    The model must be embedded in the preview page itself."""
    import base64
    from studio import assets
    if not list((ROOT / "studio" / "ext_modules").glob("*/three.min.js")):
        pytest.skip("local three.js bundle (ext_modules) is not in the repository")
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")
    pk = assets.create_pack("Glb Pack", "t", True)
    glb = b"glTF" + bytes(range(60))
    a = assets.add_model3d(pk["id"], glb, "character_3d")
    base, _, _ = served
    html = urllib.request.urlopen(f"{base}/glb-preview/{pk['id']}/{a['id']}").read().decode()
    assert base64.b64encode(glb).decode() in html
    assert "fetch('/asset/" not in html


def test_host_guard_allows_only_configured_extra_hosts(served, monkeypatch):
    """Docker: the n8n container calls the studio as "studio:<port>". That Host is refused unless STUDIO_ALLOWED_HOSTS names it."""
    base, _, _ = served
    port = base.rsplit(":", 1)[1]

    def status(host):
        req = urllib.request.Request(base + "/api/runs", headers={"Host": f"{host}:{port}"})
        try:
            return urllib.request.urlopen(req).status
        except urllib.error.HTTPError as e:
            return e.code

    monkeypatch.delenv("STUDIO_ALLOWED_HOSTS", raising=False)
    assert status("studio") == 403 and status("evil.example") == 403
    monkeypatch.setenv("STUDIO_ALLOWED_HOSTS", "studio")
    assert status("studio") == 200 and status("evil.example") == 403


def test_asset_fix_endpoints_scan_apply_restore(served, tmp_path, monkeypatch):
    import io
    from PIL import Image, ImageDraw
    from studio import assets
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")
    pk = assets.create_pack("Fix API", "t", True)
    im = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse([200, 200, 312, 312], fill=(220, 60, 70, 255))          # tiny subject: a framing problem
    buf = io.BytesIO(); im.save(buf, "PNG")
    a = assets.add_image(pk["id"], buf.getvalue(), "item", [], "tiny")
    base, _, _ = served
    scan = _post(f"{base}/api/pack/{pk['id']}/fix-scan", {"bg_hex": "#2c1d4d"})
    assert scan["fixable"] == 1 and scan["assets"][0]["issues"][0]["id"] == "framing"
    bad = _post(f"{base}/api/pack/{pk['id']}/fix-scan", {"bg_hex": "not-a-colour"})      # an invalid colour is ignored, not an error
    assert bad["scanned"] == 1
    done = _post(f"{base}/api/pack/{pk['id']}/fix-apply", {"ids": [a["id"]], "bg_hex": "#2c1d4d"})
    assert done["fixed"][0]["applied"] == ["framing"]
    back = _post(f"{base}/api/pack/{pk['id']}/asset/{a['id']}/restore", {})
    assert back["id"] == a["id"] and "fixed" not in back
    # verify=true runs the gates of the real ad before and after, and undoes a repair that makes one fail (the gate runner is faked here)
    from studio import assetfix
    runs = iter([set(), {"G6_kontrast[p]"}])
    monkeypatch.setattr(assetfix, "gate_failures", lambda cfg: next(runs))
    undone = _post(f"{base}/api/pack/{pk['id']}/fix-apply", {"ids": [a["id"]], "bg_hex": "#2c1d4d", "verify": True, "config": {"module": "match3"}})
    assert undone["fixed"] == [] and undone["verify"]["reverted"] and undone["verify"]["new"] == ["G6_kontrast[p]"]
    assert not assets.has_backup(pk["id"], a["id"])


def test_regenerate_endpoint_queues_one_replace_job_with_fresh_seeds(served, tmp_path, monkeypatch):
    import io
    from PIL import Image
    from studio import assets
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")
    pk = assets.create_pack("Regen API", "t", True)
    buf = io.BytesIO(); Image.new("RGB", (64, 64), (10, 200, 10)).save(buf, "PNG")
    a = assets.add_image(pk["id"], buf.getvalue(), "tile", [], "green")
    base, _, mod = served
    queued = []

    class FakeMgr:
        def submit_artgen(self, pack_id, subjects, **kw):
            queued.append((pack_id, subjects, kw))
            return {"id": "abc1234567"}

    monkeypatch.setattr(mod, "manager", lambda: FakeMgr())
    r = _post(f"{base}/api/pack/{pk['id']}/asset/{a['id']}/regenerate", {"subject": "  a   shiny red apple ", "style": "royal2d", "bg_hex": "#2c1d4d"})
    assert r == {"ok": True, "id": "abc1234567"}
    pack_id, subjects, kw = queued[0]
    assert subjects == {"tile": "a shiny red apple"} and kw["replace"] == a["id"] and kw["seed_base"] == 100
    # a label that only names a defect is cleaned to the object; an empty one falls back to the local vision model, and to the role when there is none
    monkeypatch.setattr(mod, "ollama_status", lambda: {"ollama": False, "models": []})
    _post(f"{base}/api/pack/{pk['id']}/asset/{a['id']}/regenerate", {"subject": "green gem cut off at the edge"})
    _post(f"{base}/api/pack/{pk['id']}/asset/{a['id']}/regenerate", {"subject": "  "})
    assert [q[1] for q in queued[1:]] == [{"tile": "green gem"}, {"tile": "tile"}]


def test_pending_candidates_are_listed_served_accepted_or_discarded_over_http(served, tmp_path, monkeypatch):
    import io
    import urllib.request
    from PIL import Image
    from studio import assets
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")
    pk = assets.create_pack("Pending API", "t", True)
    buf = io.BytesIO(); Image.new("RGB", (64, 64), (10, 200, 10)).save(buf, "PNG")
    a = assets.add_image(pk["id"], buf.getvalue(), "tile", [], "green")
    base, _, _mod = served
    im = Image.new("RGBA", (64, 64), (200, 60, 70, 255))
    assets.save_pending(pk["id"], a["id"], [(11, 0.6, im), (12, 0.55, im)])
    got = json.loads(urllib.request.urlopen(f"{base}/api/pack/{pk['id']}/pending").read())
    assert got["pending"][0]["id"] == a["id"] and [c["seed"] for c in got["pending"][0]["cands"]] == [11, 12]
    png = urllib.request.urlopen(f"{base}/asset/{pk['id']}/{a['id']}/pending/11").read()
    assert png[:4] == b"\x89PNG"
    rec = _post(f"{base}/api/pack/{pk['id']}/asset/{a['id']}/accept", {"seed": 11})
    assert rec["fixed"][0] == "regenerated" and assets.list_pending(pk["id"]) == []
    assets.save_pending(pk["id"], a["id"], [(13, 0.5, im)])
    assert _post(f"{base}/api/pack/{pk['id']}/asset/{a['id']}/discard", {}) == {"ok": True} and assets.list_pending(pk["id"]) == []


def test_home_page_script_is_valid_javascript(tmp_path):
    """A syntax error in review/home.html leaves a blank page (it happened once), so parse the biggest inline script with node when available."""
    import re
    import shutil
    import subprocess
    from pathlib import Path
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    html = (Path(__file__).resolve().parent.parent / "review" / "home.html").read_text()
    js = max((m.group(1) for m in re.finditer(r"<script[^>]*>(.*?)</script>", html, re.S)), key=len)
    f = tmp_path / "home.js"
    f.write_text(js)
    r = subprocess.run([node, "--check", str(f)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[:400]


def test_upload_response_warns_about_a_flawed_sprite_and_stays_quiet_for_a_clean_one(served, tmp_path, monkeypatch):
    import io
    from PIL import Image, ImageDraw
    from studio import assets
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")
    pk = assets.create_pack("Upload warn", "t", True)
    base, _, _ = served

    def upload(im):
        buf = io.BytesIO()
        im.save(buf, "PNG")
        req = urllib.request.Request(f"{base}/api/pack/{pk['id']}/upload?kind=image&role=item&label=x", buf.getvalue(), {"Content-Type": "application/octet-stream"})
        return json.load(urllib.request.urlopen(req))

    ok = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    ImageDraw.Draw(ok).ellipse([130, 130, 382, 382], fill=(220, 60, 70, 255))
    assert upload(ok)["scan_issues"] == []
    tiny = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    ImageDraw.Draw(tiny).ellipse([230, 230, 282, 282], fill=(220, 60, 70, 255))
    assert [i["id"] for i in upload(tiny)["scan_issues"]] == ["framing"]
    assert upload(Image.new("RGB", (64, 64), (10, 200, 10)))["scan_issues"][0]["id"] == "no_alpha"

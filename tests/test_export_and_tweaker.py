"""Tests for Ad Network Export Packager, Live No-Code Tweaker API, and Music Theme Loops."""
import io
import json
import threading
import urllib.request
import zipfile
from http.server import ThreadingHTTPServer

from studio import export, render
from studio.config import AdConfig
from studio.example import EXAMPLES


def _sample_html(music: str = "royal_harp") -> str:
    cfg = AdConfig.model_validate({**EXAMPLES["match3"], "music": music})
    return render.render_html(cfg)


def test_export_all_six_networks_and_compliance():
    html = _sample_html()
    reports = export.check_all_networks(html, store_url="https://apps.apple.com/app/id123456")
    assert len(reports) == 6
    by_net = {r["network"]: r for r in reports}
    for net in ("applovin", "unity", "ironsource", "meta", "google", "mintegral"):
        assert by_net[net]["status"] == "pass", f"{net} failed: {by_net[net]}"
        assert by_net[net]["ok"] is True

    zbytes, zreps = export.export_all_zip(html, stem="royal_match", store_url="https://apps.apple.com/app/id123456")
    assert len(zreps) == 6
    with zipfile.ZipFile(io.BytesIO(zbytes)) as zf:
        names = set(zf.namelist())
        assert "COMPLIANCE_REPORT.md" in names
        assert "applovin/royal_match_applovin.html" in names
        assert "meta/royal_match_meta.html" in names
        assert "google/royal_match_google.zip" in names
        assert "mintegral/royal_match_mintegral.zip" in names


def test_placeholder_store_url_warns_not_fails():
    html = _sample_html()
    comp = export.check_compliance(export.wrap_html(html, "applovin"), "applovin")
    assert comp["status"] == "warn"
    assert comp["ok"] is True


def test_music_theme_presets_validate_and_render():
    for preset in ("royal_harp", "cozy_ukulele", "dungeon_tension", "arcade_rush"):
        cfg = AdConfig.model_validate({**EXAMPLES["match3"], "music": preset})
        html = render.render_html(cfg)
        assert f'"music":"{preset}"' in html or f'"music": "{preset}"' in html
        assert "MUSIC_PRESETS" in html


def test_tweak_render_and_export_http_endpoints(tmp_path, monkeypatch):
    from review import server

    runs = tmp_path / "runs"
    rdir = runs / "20261201_demo"
    vdir = rdir / "variants"
    vdir.mkdir(parents=True)
    (rdir / "manifest.json").write_text('{"status":"ok"}', encoding="utf-8")
    cfg = AdConfig.model_validate({**EXAMPLES["match3"], "music": "cozy_ukulele"})
    (vdir / "v1.config.json").write_text(cfg.model_dump_json(), encoding="utf-8")
    (vdir / "v1.html").write_text(render.render_html(cfg), encoding="utf-8")
    monkeypatch.setattr(server, "RUNS", runs)

    srv = ThreadingHTTPServer(("127.0.0.1", 0), server.H)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/run/20261201_demo/compliance/v1") as resp:
            data = json.loads(resp.read().decode())
            assert len(data["networks"]) == 6

        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/run/20261201_demo/export/v1/google") as resp:
            raw = resp.read()
            with zipfile.ZipFile(io.BytesIO(raw)) as zf:
                assert "index.html" in zf.namelist()
                assert "ExitApi.exit" in zf.read("index.html").decode("utf-8")

        tweaked = cfg.model_dump()
        tweaked["texts"]["title"] = "Tweaked Royal!"
        tweaked["music"] = "dungeon_tension"
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/tweak/render",
            data=json.dumps({"config": tweaked, "network": "meta"}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req) as resp:
            out = json.loads(resp.read().decode())
            assert out["ok"] is True
            assert "Tweaked Royal!" in out["html"]
            assert "FbPlayableAd.onCTAClick" in out["html"]
    finally:
        srv.shutdown()
        srv.server_close()


def test_tweak_save_does_not_claim_the_gates_passed(tmp_path, monkeypatch):
    """A tweaked config that is saved as a new variant has not been through the gates, so the manifest must not say it passed."""
    from review import server

    runs = tmp_path / "runs"
    rdir = runs / "20261201_save"
    (rdir / "variants").mkdir(parents=True)
    (rdir / "manifest.json").write_text('{"status":"ok","variants":[]}', encoding="utf-8")
    monkeypatch.setattr(server, "RUNS", runs)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), server.H)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        cfg = AdConfig.model_validate(EXAMPLES["match3"]).model_dump()
        req = urllib.request.Request(f"http://127.0.0.1:{port}/api/tweak/save", data=json.dumps({"run_id": "20261201_save", "as_new": True, "config": cfg}).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req) as resp:
            assert json.loads(resp.read().decode())["ok"] is True
        entry = json.loads((rdir / "manifest.json").read_text(encoding="utf-8"))["variants"][0]
        assert entry["ok"] is None and entry["checked"] is False and entry["failed"] == []
    finally:
        srv.shutdown()
        srv.server_close()

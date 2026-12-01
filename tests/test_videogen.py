"""End-to-end test for studio.videogen Playable-to-Video Ad Generator (MP4) and HTTP endpoints."""
import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from studio import render, videogen
from studio.config import AdConfig
from studio.example import EXAMPLES


@pytest.mark.skipif(not videogen.has_ffmpeg(), reason="ffmpeg not installed")
def test_render_video_ad_and_http_endpoints(tmp_path, monkeypatch):
    from review import server

    rdir = tmp_path / "vid-demo-run"
    (rdir / "variants").mkdir(parents=True)
    cfg = AdConfig.model_validate(EXAMPLES["match3"])
    (rdir / "variants" / "v00.config.json").write_text(cfg.model_dump_json(), encoding="utf-8")
    (rdir / "variants" / "v00.html").write_text(render.render_html(cfg), encoding="utf-8")
    (rdir / "manifest.json").write_text(json.dumps({
        "status": "ok", "module": "match3",
        "brief": {"game_name": "Gem Video Demo", "brand_rules": []},
        "variants": [{"id": "v00", "ok": True}],
    }), encoding="utf-8")

    monkeypatch.setattr(server, "RUNS", tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), server.H)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/run/vid-demo-run/video",
            data=json.dumps({
                "variant": "v00", "aspect": "9:16", "duration": 5,
                "autoplay": True, "music": "royal_harp", "hook_banner": "Only 3% can beat this!",
            }).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode())
            assert data["ok"] is True
            assert data["width"] == 720 and data["height"] == 1280
            assert data["audio"] == "royal_harp"
            assert data["frames"] >= 2
            assert data["size_kb"] > 10
            vid_url = data["url"]

        with urllib.request.urlopen(f"http://127.0.0.1:{port}{vid_url}", timeout=15) as resp:
            assert resp.headers.get("Content-Type") == "video/mp4"
            raw = resp.read()
            assert len(raw) > 10_000
            assert b"ftyp" in raw[:32]
    finally:
        srv.shutdown()
        srv.server_close()

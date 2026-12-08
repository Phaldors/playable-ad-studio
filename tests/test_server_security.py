"""Studio server security: Host/Origin (CSRF, DNS rebinding), path traversal, playable isolation, boundaries. No browser required."""
import http.client
import importlib.util
import json
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def srv(tmp_path, monkeypatch):
    from studio import assets
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")
    spec = importlib.util.spec_from_file_location("studio_server_sec", ROOT / "review" / "server.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    mod.RUNS = tmp_path / "runs"; mod.RUNS.mkdir(); mod._MANAGER = None
    s = ThreadingHTTPServer(("127.0.0.1", 0), mod.H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield s.server_address[1], mod, tmp_path
    s.shutdown()


def req(port, method, path, headers=None, body=None, host=None):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    h = {"Host": host or f"127.0.0.1:{port}", **(headers or {})}
    c.request(method, path, body=body, headers=h)
    r = c.getresponse(); data = r.read(); c.close()
    return r.status, dict(r.getheaders()), data


def make_run(mod, rid="demo-abc123"):
    d = mod.RUNS / rid; (d / "variants").mkdir(parents=True)
    (d / "manifest.json").write_text(json.dumps({"brief": {}, "status": "ok", "variants": [{"id": "v00"}]}))
    (d / "variants" / "v00.html").write_text("<html><body>hi</body></html>"); (d / "index.html").write_text("<html></html>")
    return rid


def test_normal_requests_still_work(srv):
    port, _, _ = srv
    assert req(port, "GET", "/")[0] == 200
    assert req(port, "GET", "/api/options")[0] == 200
    assert req(port, "GET", "/api/runs")[0] == 200
    assert req(port, "GET", "/", host=f"localhost:{port}")[0] == 200


@pytest.mark.parametrize("host", ["evil.example", "evil.example:80", "127.0.0.1.evil.example", "localhost", "127.0.0.1:1", "", "[::1]:9"])
def test_unexpected_host_header_is_refused_dns_rebinding(srv, host):
    port, _, _ = srv
    st, _, _ = req(port, "GET", "/api/runs", host=host or "x")
    assert st == 403


def test_cross_origin_post_is_refused_and_has_no_side_effect(srv):
    port, mod, tmp = srv
    body = json.dumps({"name": "Evil", "owner": "Evil", "rights_confirmed": True})
    st, _, _ = req(port, "POST", "/api/packs", {"Origin": "http://evil.example", "Content-Type": "text/plain", "Content-Length": str(len(body))}, body)
    assert st == 403
    assert not (tmp / "assets").exists() or not list((tmp / "assets").iterdir())                 # pack was not created
    st, _, _ = req(port, "POST", "/api/packs", {"Origin": f"http://127.0.0.1:{port}", "Content-Type": "application/json", "Content-Length": str(len(body))}, body)
    assert st == 200                                                                               # same origin works


def test_post_without_origin_works_like_curl_but_sec_fetch_cross_site_is_refused(srv):
    port, _, _ = srv
    body = json.dumps({"primary": "#1b2a49"})
    assert req(port, "POST", "/api/brandkit", {"Content-Length": str(len(body))}, body)[0] == 200
    assert req(port, "POST", "/api/brandkit", {"Sec-Fetch-Site": "cross-site", "Content-Length": str(len(body))}, body)[0] == 403
    assert req(port, "GET", "/api/runs", {"Sec-Fetch-Site": "cross-site"})[0] == 200               # GET navigation from a link is not blocked


@pytest.mark.parametrize("path", ["/run/..%2f..%2fetc%2fpasswd/index.html", "/run/../manifest.json", "/run/%2e%2e/variants/v00.html", "/asset/../../x", "/api/pack/../../etc",
                                  "/api/run/..%2f..%2fx/brief", "/run/demo-abc123/variants/..%2f..%2fmanifest.json", "/run/demo-abc123/frames/../../manifest.json", "/font/../../server.py"])
def test_path_traversal_attempts_do_not_leak_files(srv, path):
    port, mod, _ = srv
    make_run(mod)
    st, _, data = req(port, "GET", path)
    assert st in (400, 404) and b"root:" not in data and b"manifest" not in data.lower()[:50]


def test_playables_are_served_sandboxed_without_same_origin(srv):
    port, mod, _ = srv
    rid = make_run(mod)
    for path in (f"/run/{rid}/variants/v00.html", f"/run/{rid}/index.html"):
        st, h, _ = req(port, "GET", path)
        csp = {k.lower(): v for k, v in h.items()}.get("content-security-policy", "")
        assert st == 200 and csp == "sandbox allow-scripts", (path, csp)                          # no allow-same-origin
    assert {k.lower(): v for k, v in req(port, "GET", "/")[1].items()}.get("x-content-type-options") == "nosniff"


def test_ui_iframes_do_not_combine_scripts_and_same_origin_and_load_via_srcdoc():
    import re
    for f in ("home.html", "ui.html"):
        s = (ROOT / "review" / f).read_text() + ((ROOT / "review" / "static" / "home.js").read_text() if f == "home.html" else "")
        assert "allow-same-origin" not in s, f
        assert "function setFrame(" in s and "f.srcdoc = t" in s, f                                 # A response with a CSP header was empty in sandbox iframe with src
        assert not re.search(r"<iframe[^>]*\bsrc=", s), f                                          # no direct src in preview iframes


def test_bad_job_offset_is_a_400_not_a_crash(srv):
    port, _, _ = srv
    st, _, _ = req(port, "GET", "/api/job/0123456789?offset=abc")
    assert st == 400


def test_oversized_and_malformed_bodies_are_rejected(srv):
    port, _, _ = srv
    assert req(port, "POST", "/api/brandkit", {"Content-Length": "5000"}, "x" * 5000)[0] == 400       # exceeds 4000 bytes
    assert req(port, "POST", "/api/brandkit", {"Content-Length": "7"}, "{not js")[0] == 400
    assert req(port, "POST", "/api/generate", {"Content-Length": "2"}, "[]")[0] == 400


def test_no_wildcard_cors_headers_anywhere(srv):
    port, mod, _ = srv
    rid = make_run(mod)
    for path in ("/", "/api/runs", "/api/options", f"/api/run/{rid}", f"/run/{rid}/variants/v00.html"):
        _, h, _ = req(port, "GET", path)
        assert not any(k.lower().startswith("access-control-") for k in h), path

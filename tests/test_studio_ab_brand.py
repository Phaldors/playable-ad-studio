"""Stüdyo arayüzü: A/B paketi indirme ve marka renkleri ucu (tarayıcı/model gerekmez)."""
import copy
import importlib.util
import io
import json
import threading
import urllib.error
import urllib.request
import zipfile
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from studio.example import EXAMPLES

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def srv(tmp_path):
    spec = importlib.util.spec_from_file_location("studio_server_ab", ROOT / "review" / "server.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.RUNS = tmp_path / "runs"
    mod.RUNS.mkdir()
    mod._MANAGER = None
    s = ThreadingHTTPServer(("127.0.0.1", 0), mod.H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_address[1]}", mod
    s.shutdown()


def _make_run(mod, rid="memo-abc123"):
    d = mod.RUNS / rid
    (d / "variants").mkdir(parents=True)
    brief = {"game_name": "Fruit Match", "genre": "memory", "audience": "all", "tone": "playful", "core_mechanic": "flip cards", "cta_text": "PLAY FREE"}
    (d / "manifest.json").write_text(json.dumps({"brief": brief, "status": "ok"}))
    (d / "variants" / "v00.config.json").write_text(json.dumps(EXAMPLES["memory"]))
    return rid


def _post(u, body):
    req = urllib.request.Request(u, json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        return 200, json.load(urllib.request.urlopen(req))
    except urllib.error.HTTPError as e:
        return e.code, json.load(e)


def test_ab_zip_download(srv):
    url, mod = srv
    rid = _make_run(mod)
    r = urllib.request.urlopen(f"{url}/api/run/{rid}/ab.zip")
    assert r.headers["Content-Type"] == "application/zip" and rid in r.headers["Content-Disposition"]
    z = zipfile.ZipFile(io.BytesIO(r.read()))
    names = set(z.namelist())
    assert {"control.html", "manifest.json", "README.md"} <= names and len(names) >= 6
    assert all(v["gates"] is None for v in json.loads(z.read("manifest.json"))["variants"])     # kapı denetimi yok, açıkça "not checked"


def test_ab_zip_missing_run_and_missing_variant(srv):
    url, mod = srv
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(f"{url}/api/run/nope-000000/ab.zip")
    assert e.value.code == 404
    d = mod.RUNS / "empty-000001"
    d.mkdir(); (d / "manifest.json").write_text(json.dumps({"brief": {"game_name": "G", "genre": "g", "audience": "a", "tone": "t", "core_mechanic": "m", "cta_text": "GO"}}))
    with pytest.raises(urllib.error.HTTPError) as e2:
        urllib.request.urlopen(f"{url}/api/run/empty-000001/ab.zip")
    assert e2.value.code == 404


def test_brandkit_endpoint_returns_theme_and_adjustments(srv):
    url, _ = srv
    code, r = _post(f"{url}/api/brandkit", {"primary": "#1b2a49", "accent": "#ffb703", "cta": "#2ecc71"})
    assert code == 200 and r["brand_theme"]["bg"] == "#1b2a49" and r["adjusted"] == []
    code, r = _post(f"{url}/api/brandkit", {"primary": "#888888", "text": "#8a8a8a"})
    assert code == 200 and r["adjusted"]                                    # okunabilirlik için sapma söylenir


def test_brandkit_endpoint_rejects_bad_input(srv):
    url, _ = srv
    code, r = _post(f"{url}/api/brandkit", {"primary": "red"})
    assert code == 400 and "error" in r


def test_generate_accepts_language_and_brand_theme(srv):
    url, mod = srv
    brief = {"game_name": "Fruit Match", "genre": "memory", "audience": "all", "tone": "playful", "core_mechanic": "flip cards", "cta_text": "OYNA",
             "language": "tr", "brand_theme": {"bg": "#1b2a49", "fg": "#ffffff", "accent": "#ffb703", "cta_bg": "#2ecc71", "cta_fg": "#111111"}}
    b, errs = mod.validate_brief(brief)
    assert not errs and b["language"] == "tr" and b["brand_theme"]["bg"] == "#1b2a49"
    assert mod.validate_brief({**brief, "language": "xx"})[1]


def test_home_has_new_controls():
    html = (ROOT / "review" / "home.html").read_text()
    for needle in ('id="language"', 'id="use_brand"', 'id="bk_primary"', "/ab.zip", "/api/brandkit", "language: $('language').value"):
        assert needle in html, needle

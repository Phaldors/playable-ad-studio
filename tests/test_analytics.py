"""Tests for studio.analytics SQL warehouse, Judge-Human agreement, and HTTP endpoints."""
import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from studio import analytics


def _seed_runs(tmp_path):
    runs = tmp_path / "runs"
    r1 = runs / "run_m3"
    (r1 / "variants").mkdir(parents=True)
    (r1 / "variants" / "v00.html").write_text("<html>ok</html>", encoding="utf-8")
    (r1 / "variants" / "v01.html").write_text("<html>fail</html>", encoding="utf-8")
    (r1 / "manifest.json").write_text(json.dumps({
        "status": "ok",
        "module": "match3",
        "sec": 120.5,
        "brief": {"game_name": "Royal Match"},
        "config": {"module": "match3", "asset_pack": "royal-2d"},
        "variants": [
            {"id": "v00", "ok": True, "axes": [], "failed": [], "review": {"brand_hits": [], "judge": {"hook_match": "yes"}}},
            {"id": "v01", "ok": False, "axes": ["hook"], "failed": ["G9_contrast"], "review": {"brand_hits": ["gambling"], "judge": {"hook_match": "no"}}},
        ],
    }), encoding="utf-8")
    # Two decisions for v00 (latest should win via ROW_NUMBER window), one for v01
    decs = [
        {"ts": "2026-12-01T10:00:00", "variant": "v00", "decision": "revize", "warnings_shown": {"brand_hits": [], "hook_match": "yes"}},
        {"ts": "2026-12-01T10:05:00", "variant": "v00", "decision": "kabul", "warnings_shown": {"brand_hits": [], "hook_match": "yes"}},
        {"ts": "2026-12-01T10:06:00", "variant": "v01", "decision": "ret", "warnings_shown": {"brand_hits": ["gambling"], "hook_match": "no"}},
    ]
    (r1 / "decisions.jsonl").write_text("\n".join(json.dumps(x) for x in decs) + "\n", encoding="utf-8")
    return runs


def test_compute_dashboard_kpis_and_agreement(tmp_path):
    runs = _seed_runs(tmp_path)
    d = analytics.compute_dashboard(runs)
    assert d["kpi"]["total_runs"] == 1
    assert d["kpi"]["total_variants"] == 2
    assert d["kpi"]["gate_pass_rate"] == 50.0
    assert d["kpi"]["total_decisions"] == 2
    assert d["kpi"]["accept_rate"] == 50.0
    # v00 -> TN (no warn, kabul); v01 -> TP (warned, ret)
    assert d["agreement"]["tp"] == 1 and d["agreement"]["tn"] == 1
    assert d["agreement"]["precision"] == 100.0 and d["agreement"]["recall"] == 100.0
    assert d["top_gates"] == [{"gate": "G9_contrast", "failures": 1}]
    assert d["by_module"][0]["module"] == "match3"


def test_readonly_sql_allows_select_and_blocks_mutations(tmp_path):
    runs = _seed_runs(tmp_path)
    res = analytics.run_readonly_sql(runs, "SELECT module, COUNT(*) AS n FROM runs GROUP BY module")
    assert res["columns"] == ["module", "n"]
    assert res["rows"] == [["match3", 1]]

    for bad in ("DELETE FROM runs", "DROP TABLE runs", "SELECT 1; DROP TABLE runs", "PRAGMA table_info(runs)"):
        with pytest.raises(ValueError):
            analytics.run_readonly_sql(runs, bad)


def test_analytics_http_endpoints(tmp_path, monkeypatch):
    from review import server

    runs = _seed_runs(tmp_path)
    monkeypatch.setattr(server, "RUNS", runs)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), server.H)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/analytics") as resp:
            data = json.loads(resp.read().decode())
            assert data["kpi"]["total_runs"] == 1

        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/analytics/sql",
            data=json.dumps({"sql": "SELECT variant_id, ok FROM variants ORDER BY variant_id"}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req) as resp:
            out = json.loads(resp.read().decode())
            assert out["rows"] == [["v00", 1], ["v01", 0]]

        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/analytics/ua") as resp:
            ua = json.loads(resp.read().decode())
            assert len(ua["by_network"]) == 5
            assert len(ua["top_creatives"]) == 2
            assert 0.0 <= ua["top_creatives"][0]["p_beat_baseline_pct"] <= 100.0

        req_p = urllib.request.Request(f"http://127.0.0.1:{port}/api/analytics/ua/promote", data=b"{}", method="POST")
        with urllib.request.urlopen(req_p) as resp:
            pr = json.loads(resp.read().decode())
            assert pr["ok"] is True and pr["promoted"] >= 1

        from studio import rag
        docs = rag.load_winners(runs)
        assert any(d["source"] == "ua_winner" for d in docs)

        # Upload real MMP CSV -> switches source to csv_upload and updates Star Schema
        sample_csv = urllib.request.urlopen(f"http://127.0.0.1:{port}/api/analytics/ua/sample.csv").read().decode()
        assert "creative_id,network_id,impressions" in sample_csv
        csv_body = "creative_id,network_id,impressions,clicks,installs,spend_usd,d7_revenue_usd\nrun_m3:v00,applovin,20000,1400,600,250.0,900.0\n"
        req_u = urllib.request.Request(f"http://127.0.0.1:{port}/api/analytics/ua/upload", data=csv_body.encode(), headers={"Content-Type": "text/csv"}, method="POST")
        with urllib.request.urlopen(req_u) as resp:
            up = json.loads(resp.read().decode())
            assert up["ok"] is True and up["rows_ingested"] == 1
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/analytics/ua") as resp:
            ua_live = json.loads(resp.read().decode())
            assert ua_live["source"] == "csv_upload"
            assert ua_live["baseline_ipm"] == 30.0
        req_r = urllib.request.Request(f"http://127.0.0.1:{port}/api/analytics/ua/reset", data=b"{}", method="POST")
        with urllib.request.urlopen(req_r) as resp:
            assert json.loads(resp.read().decode())["source"] == "simulated"
    finally:
        srv.shutdown()
        srv.server_close()


def test_promotion_requires_evidence(tmp_path, monkeypatch):
    """No promotion without a sufficient sample and P(beat baseline) >= 65%; the old behaviour promoted the top creatives anyway."""
    from studio import analytics as AN
    weak = {"top_creatives": [{"creative_id": "a", "p_beat_baseline_pct": None}, {"creative_id": "b", "p_beat_baseline_pct": 40.0}]}
    monkeypatch.setattr(AN, "compute_ua_attribution", lambda d: weak)
    out = AN.promote_ua_winners(tmp_path)
    assert out["ok"] and out["promoted"] == 0 and "nothing was promoted" in out["note"]
    assert not (tmp_path / "_ua_winners.json").exists()            # nothing written, previous winners untouched
    strong = {"top_creatives": [{"creative_id": "a", "p_beat_baseline_pct": 90.0}, {"creative_id": "b", "p_beat_baseline_pct": None}]}
    monkeypatch.setattr(AN, "compute_ua_attribution", lambda d: strong)
    out = AN.promote_ua_winners(tmp_path)
    assert out["promoted"] == 1 and out["winners"][0]["creative_id"] == "a"
    assert (tmp_path / "_ua_winners.json").exists()

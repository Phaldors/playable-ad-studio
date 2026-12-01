"""Tests for studio.rag local vector creative memory and /api/rag/search endpoint."""
import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer

from studio import rag


def _seed(tmp_path):
    runs = tmp_path / "runs"
    # Run 1: human-approved royal match-3
    r1 = runs / "royal-gem-111"
    (r1 / "variants").mkdir(parents=True)
    (r1 / "manifest.json").write_text(json.dumps({
        "status": "ok", "module": "match3",
        "brief": {"game_name": "Royal Gem Quest", "genre": "match-3 puzzle", "tone": "royal, sparkly", "visual_style": "golden castle jewels"},
        "config": {"module": "match3", "style": "polished", "scene": "castle", "music": "royal_harp",
                   "texts": {"title": "Royal Gem Quest", "hook": "Match 4 for a Royal Rocket!", "cta": "PLAY FREE"}},
        "variants": [{"id": "v00", "ok": True}],
    }), encoding="utf-8")
    (r1 / "decisions.jsonl").write_text(json.dumps({"variant": "v00", "decision": "kabul", "note": "Great gold framing"}) + "\n", encoding="utf-8")

    # Run 2: human-approved dungeon pin pull
    r2 = runs / "dungeon-pin-222"
    (r2 / "variants").mkdir(parents=True)
    (r2 / "manifest.json").write_text(json.dumps({
        "status": "ok", "module": "pin_pull",
        "brief": {"game_name": "Knight Pin Rescue", "genre": "pin pull puzzle", "tone": "heroic", "visual_style": "dark torch dungeon"},
        "config": {"module": "pin_pull", "style": "polished", "scene": "castle", "music": "dungeon_tension",
                   "texts": {"title": "Knight Pin Rescue", "hook": "Pull the right pin!", "cta": "PLAY FREE"}},
        "variants": [{"id": "v00", "ok": True}],
    }), encoding="utf-8")
    (r2 / "decisions.jsonl").write_text(json.dumps({"variant": "v00", "decision": "accept"}) + "\n", encoding="utf-8")
    return runs


def test_rag_retrieves_most_similar_winner_and_formats_context(tmp_path):
    runs = _seed(tmp_path)
    hits = rag.retrieve_winners("royal castle match-3 golden jewels", runs, top_k=2)
    assert len(hits) >= 1
    assert hits[0]["run_id"] == "royal-gem-111"
    assert hits[0]["source"] == "human_approved"
    assert hits[0]["score"] > 0.2

    ctx = rag.format_rag_context(hits)
    assert "Royal Gem Quest" in ctx
    assert "Match 4 for a Royal Rocket!" in ctx
    assert "Great gold framing" in ctx


def test_rag_http_search_endpoint(tmp_path, monkeypatch):
    from review import server

    runs = _seed(tmp_path)
    monkeypatch.setattr(server, "RUNS", runs)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), server.H)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/rag/search?q=dungeon+knight+pin+rescue") as resp:
            data = json.loads(resp.read().decode())
            assert data["indexed"] == 2
            assert data["hits"][0]["run_id"] == "dungeon-pin-222"
    finally:
        srv.shutdown()
        srv.server_close()


def test_hybrid_rrf_fuses_dense_and_tfidf(tmp_path):
    runs = _seed(tmp_path)
    docs = rag.load_winners(runs)

    def fake_embed(texts):
        out = []
        for t in texts:
            tl = t.lower()
            out.append([1.0 if ("jewel" in tl or "gem" in tl or "crown" in tl) else 0.0,
                        1.0 if ("dungeon" in tl or "knight" in tl or "pin" in tl) else 0.0])
        return out

    mem = rag.CreativeMemory(docs, embedder=fake_embed)
    assert mem.mode == "hybrid_rrf"
    hits = mem.search("shiny crown jewel puzzle", top_k=2)
    assert hits[0]["run_id"] == "royal-gem-111"
    assert hits[0]["retrieval_mode"] == "hybrid_rrf"

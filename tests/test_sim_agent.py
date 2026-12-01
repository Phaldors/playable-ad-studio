"""Tests for studio.sim_agent Match-3 RL Gameplay Simulator and HTTP endpoint."""
import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer

from studio import sim_agent


def test_simulate_level_5x5_and_6x6_with_crates():
    spec = sim_agent.LevelSpec(size=6, kinds=4, moves=12, goal=300, ice=3, crates=3)
    out = sim_agent.simulate_level(spec, episodes=40, train_episodes=60)
    assert out["spec"]["size"] == 6 and out["spec"]["crates"] == 3
    assert out["learned_states"] >= 4
    by_p = {p["policy"]: p for p in out["policies"]}
    assert set(by_p) == {"random", "greedy", "qlearning"}
    assert by_p["greedy"]["win_rate_pct"] >= by_p["random"]["win_rate_pct"]
    assert by_p["qlearning"]["win_rate_pct"] >= by_p["random"]["win_rate_pct"]
    assert isinstance(out["verdict"], str) and len(out["verdict"]) > 10


def test_sim_http_endpoint():
    from review import server

    srv = ThreadingHTTPServer(("127.0.0.1", 0), server.H)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/sim/match3",
            data=json.dumps({"size": 5, "moves": 10, "goal": 260, "ice": 4, "crates": 1, "episodes": 30}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read().decode())
            assert len(data["policies"]) == 3
            assert data["learned_states"] >= 3
    finally:
        srv.shutdown()
        srv.server_close()

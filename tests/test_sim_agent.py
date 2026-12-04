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


def test_review_prep_attaches_rl_sim_for_match3(tmp_path):
    from studio import render, review_prep
    from studio.config import AdConfig
    from studio.example import EXAMPLES

    rdir = tmp_path / "m3_run"
    (rdir / "variants").mkdir(parents=True)
    cfg = AdConfig.model_validate(EXAMPLES["match3"])
    (rdir / "variants" / "v00.config.json").write_text(cfg.model_dump_json(), encoding="utf-8")
    (rdir / "variants" / "v00.html").write_text(render.render_html(cfg), encoding="utf-8")
    (rdir / "manifest.json").write_text(json.dumps({
        "status": "ok", "module": "match3",
        "brief": {"game_name": "Gem Match", "brand_rules": []},
        "variants": [{"id": "v00", "ok": True}],
    }), encoding="utf-8")

    out = review_prep.prepare(rdir, judge=False)
    rl = out["variants"][0].get("rl_sim")
    assert rl is not None
    assert 0.0 <= rl["win_rate_pct"] <= 100.0
    assert 0.0 <= rl["near_miss_rate_pct"] <= 100.0
    assert rl["verdict"]


def test_block_blast_rl_simulator_and_endpoint():
    from review import server

    spec = sim_agent.BlockBlastSpec(size=7, goal_lines=4, prefill=0.28, slack=3)
    out = sim_agent.simulate_block_blast(spec, episodes=30, train_episodes=50)
    by_p = {p["policy"]: p for p in out["policies"]}
    assert set(by_p) == {"random", "greedy", "qlearning"}
    assert by_p["greedy"]["win_rate_pct"] >= by_p["random"]["win_rate_pct"]
    assert by_p["qlearning"]["win_rate_pct"] >= by_p["random"]["win_rate_pct"]

    srv = ThreadingHTTPServer(("127.0.0.1", 0), server.H)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/sim/block_blast",
            data=json.dumps({"size": 7, "goal_lines": 4, "prefill": 0.28, "slack": 3, "episodes": 25}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read().decode())
            assert len(data["policies"]) == 3
            assert data["learned_states"] >= 2
    finally:
        srv.shutdown()
        srv.server_close()


def test_bottle_sort_and_merge_up_rl_simulators_and_endpoints():
    from review import server

    bs = sim_agent.simulate_bottle_sort(sim_agent.BottleSortSpec(colors=4, capacity=4, empty=2), episodes=30, train_episodes=50)
    bs_p = {p["policy"]: p for p in bs["policies"]}
    assert set(bs_p) == {"random", "greedy", "qlearning"}
    assert bs_p["greedy"]["win_rate_pct"] >= bs_p["random"]["win_rate_pct"]
    assert bs_p["qlearning"]["win_rate_pct"] >= bs_p["random"]["win_rate_pct"]

    mu = sim_agent.simulate_merge_up(sim_agent.MergeUpSpec(cols=4, rows=4, items=8, target=5, slack=3), episodes=30, train_episodes=50)
    mu_p = {p["policy"]: p for p in mu["policies"]}
    assert set(mu_p) == {"random", "greedy", "qlearning"}
    assert mu_p["greedy"]["win_rate_pct"] >= mu_p["random"]["win_rate_pct"]
    assert mu_p["qlearning"]["win_rate_pct"] >= mu_p["random"]["win_rate_pct"]

    srv = ThreadingHTTPServer(("127.0.0.1", 0), server.H)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        for path, payload in [
            ("/api/sim/bottle_sort", {"colors": 4, "capacity": 4, "empty": 2, "episodes": 25}),
            ("/api/sim/merge_up", {"cols": 4, "rows": 4, "items": 8, "target": 5, "slack": 3, "episodes": 25}),
        ]:
            req = urllib.request.Request(
                f"http://127.0.0.1:{port}{path}",
                data=json.dumps(payload).encode(),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req) as resp:
                data = json.loads(resp.read().decode())
                assert len(data["policies"]) == 3
                assert data["learned_states"] >= 2
                assert isinstance(data["verdict"], str) and len(data["verdict"]) > 10
    finally:
        srv.shutdown()
        srv.server_close()


def test_simulation_is_reproducible_across_hash_seeds():
    """The agents break Q-value ties between action names; a set iteration order made results depend on PYTHONHASHSEED (a flaky win-rate test)."""
    import json
    import os
    import subprocess
    import sys
    code = ("import json; from studio import sim_agent as s; "
            "o = s.simulate_level(s.LevelSpec(size=6, kinds=4, moves=12, goal=300, ice=3, crates=3), episodes=40, train_episodes=60); "
            "print(json.dumps([(p['policy'], p['win_rate_pct'], p['near_miss_rate_pct'], p['avg_score']) for p in o['policies']]))")
    outs = []
    for seed in ("1", "3", "6"):
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True,
                           env={**os.environ, "PYTHONHASHSEED": seed}, cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        outs.append(json.loads(r.stdout.strip().splitlines()[-1]))
    assert outs[0] == outs[1] == outs[2]

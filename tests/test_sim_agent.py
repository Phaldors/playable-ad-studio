"""Tests for studio.sim_agent, the command-line gameplay-simulator experiment (not part of the Studio)."""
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


def test_block_blast_rl_simulator():
    spec = sim_agent.BlockBlastSpec(size=7, goal_lines=4, prefill=0.28, slack=3)
    out = sim_agent.simulate_block_blast(spec, episodes=30, train_episodes=50)
    by_p = {p["policy"]: p for p in out["policies"]}
    assert set(by_p) == {"random", "greedy", "qlearning"}
    assert by_p["greedy"]["win_rate_pct"] >= by_p["random"]["win_rate_pct"]
    assert by_p["qlearning"]["win_rate_pct"] >= by_p["random"]["win_rate_pct"]


def test_bottle_sort_and_merge_up_rl_simulators():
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

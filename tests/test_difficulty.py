"""The difficulty panel must report games that were really played, and say so when it only has a formula."""
import copy
import json

from studio import balance, difficulty
from studio.config import validate_config
from studio.example import EXAMPLES


def test_bots_play_the_built_ad_and_is_repeatable():
    cfg = copy.deepcopy(EXAMPLES["merge_up"])
    first, second = difficulty.measure(cfg, runs=6), difficulty.measure(cfg, runs=6)
    assert first == second
    assert first["careful_won"] and first["careful_moves"] > 0 and first["seconds"] > difficulty.OPENING_S
    assert 0 <= first["casual_win_pct"] <= 100


def test_a_level_nobody_can_finish_is_reported_as_too_hard():
    cfg = copy.deepcopy(EXAMPLES["match3"])
    cfg["params"].update(moves=5, goal=150, ice=10)
    assert not validate_config(cfg)[1]
    result = difficulty.measure(cfg, runs=4)
    assert not result["careful_won"] and result["verdict"]["band"] == "Too Hard"


def test_panel_says_whether_the_level_was_played():
    played = balance.evaluate(copy.deepcopy(EXAMPLES["merge_up"]))
    assert played["ok"] and played["engine"].startswith("Played on this level") and played["moves"] > 0
    guessed = balance.evaluate({"module": "memory", "params": {}})
    assert guessed["engine"] == "Formula estimate, not played"


def test_every_bot_reaches_an_end():
    for module in difficulty.GAMES:
        result = difficulty.measure(copy.deepcopy(EXAMPLES[module]), runs=2)
        assert result["careful_moves"] > 0, (module, result)


def test_a_run_keeps_the_result_until_the_level_changes(tmp_path):
    cfg = copy.deepcopy(EXAMPLES["cannon_smash"])
    (tmp_path / "variants").mkdir()
    (tmp_path / "variants" / "v00.config.json").write_text(json.dumps(cfg))
    assert difficulty.saved(tmp_path, "v00", cfg) is None
    first = difficulty.measure_variant(tmp_path, "v00")
    assert difficulty.saved(tmp_path, "v00", cfg) == first
    cfg["params"]["shots"] += 1
    assert difficulty.saved(tmp_path, "v00", cfg) is None

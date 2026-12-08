import copy

from studio.config import validate_config
from studio.example import EXAMPLE, EXAMPLES


def bad(**patch):
    raw = copy.deepcopy(EXAMPLE)
    for path, val in patch.items():
        d = raw
        keys = path.split("__")
        for k in keys[:-1]:
            d = d[k]
        d[keys[-1]] = val
    return validate_config(raw, brand_rules=["free money"])


def test_valid_example():
    cfg, err = validate_config(EXAMPLE)
    assert cfg is not None and err == []


def test_low_cta_contrast_rejected():
    cfg, err = bad(theme__cta_fg="#2ecc70")
    assert cfg is None and any("contrast" in e for e in err)


def test_cta_blends_with_background_rejected():
    cfg, err = bad(theme__cta_bg="#1c2b4a", theme__cta_fg="#ffffff")
    assert cfg is None and any("contrast" in e for e in err)


def test_bad_color_format_rejected():
    cfg, err = bad(theme__accent="orange")
    assert cfg is None


def test_target_too_small_rejected():
    cfg, err = bad(difficulty=[{"t": 0, "spawn_ms": 800, "lifetime_ms": 2000, "size_vmin": 5}])
    assert cfg is None and any("size_vmin" in e for e in err)


def test_unknown_module_rejected():
    cfg, err = bad(module="slots")
    assert cfg is None


def test_difficulty_must_start_at_zero_and_increase():
    kf = {"spawn_ms": 800, "lifetime_ms": 2000, "size_vmin": 14}
    assert bad(difficulty=[{"t": 2, **kf}])[0] is None
    assert bad(difficulty=[{"t": 0, **kf}, {"t": 0, **kf}])[0] is None


def test_banned_phrase_rejected():
    cfg, err = bad(texts__hook="Get FREE money now")
    assert cfg is None and any("forbidden" in e for e in err)


def test_emoji_with_letters_rejected():
    assert bad(params__emojis=["abc"])[0] is None


def test_all_examples_valid():
    for name, raw in EXAMPLES.items():
        cfg, err = validate_config(raw)
        assert cfg is not None, (name, err)


def test_memory_needs_enough_emojis():
    raw = copy.deepcopy(EXAMPLES["memory"])
    raw["params"]["pairs"] = 8
    raw["params"]["emojis"] = raw["params"]["emojis"][:5]
    cfg, err = validate_config(raw)
    assert cfg is None and any("pairs" in e for e in err)


def test_memory_rejects_difficulty_keyframes():
    raw = copy.deepcopy(EXAMPLES["memory"])
    raw["difficulty"] = [{"t": 0, "spawn_ms": 800, "lifetime_ms": 2000, "size_vmin": 14}]
    assert validate_config(raw)[0] is None


def test_catch_fall_too_fast_rejected():
    raw = copy.deepcopy(EXAMPLES["catch"])
    raw["difficulty"][0]["fall_ms"] = 600
    cfg, err = validate_config(raw)
    assert cfg is None and any("fall_ms" in e for e in err)


def test_catch_needs_keyframes():
    raw = copy.deepcopy(EXAMPLES["catch"])
    raw["difficulty"] = []
    assert validate_config(raw)[0] is None


def test_runner_unjumpable_gap_rejected():
    raw = copy.deepcopy(EXAMPLES["runner"])
    raw["difficulty"][0]["spawn_ms"] = 800  # jump_ms 650 + 200 = 850 is required
    cfg, err = validate_config(raw)
    assert cfg is None and any("cannot be jumped" in e for e in err)


def test_match3_unwinnable_goal_rejected():
    raw = copy.deepcopy(EXAMPLES["match3"])
    raw["params"]["goal"] = 600
    cfg, err = validate_config(raw)
    assert cfg is None and any("reachable" in e for e in err)


def test_sort_overlapping_groups_rejected():
    raw = copy.deepcopy(EXAMPLES["sort"])
    raw["params"]["b_emojis"] = ["🍎"]
    cfg, err = validate_config(raw)
    assert cfg is None and any("share" in e for e in err)


def test_drag_drop_needs_distinct_emojis():
    raw = copy.deepcopy(EXAMPLES["drag_drop"])
    raw["params"]["emojis"] = ["🏠", "🏠"]
    assert validate_config(raw)[0] is None


def test_runner_rejects_too_narrow_jump_window():
    """2026-11-05: if the safe window for jumping is too narrow (jump_ms short, obstacle large/slow), configs are rejected; some were impossible to pass in old physics."""
    from studio.config import RUNNER_MIN_TOLERANCE_MS, runner_jump_tolerance_ms
    bad = copy.deepcopy(EXAMPLES["runner"])
    bad["params"]["jump_ms"] = 500
    bad["difficulty"] = [{"t": 0, "cross_ms": 4000, "spawn_ms": 2500, "size_vmin": 14}]
    cfg, errors = validate_config(bad)
    assert cfg is None and any("safe jump window" in e for e in errors)
    assert validate_config(EXAMPLES["runner"])[1] == []
    assert runner_jump_tolerance_ms(650, 10, 3200, 11) >= RUNNER_MIN_TOLERANCE_MS


def test_music_and_sfx_fields_validate_and_default():
    raw = copy.deepcopy(EXAMPLES["memory"])
    cfg, err = validate_config(raw)
    assert not err and cfg.music == "auto" and cfg.sfx == "arcade"
    raw.update(music={"mood": "calm ocean", "tempo": 84, "mode": "lydian", "root": 7, "lead": "bell", "groove": "sparse", "drums": 0.2}, sfx="bubble")
    cfg, err = validate_config(raw)
    assert not err and cfg.music.tempo == 84 and cfg.music.mode == "lydian" and cfg.sfx == "bubble"
    for bad in ({"music": "jazz"}, {"sfx": "laser"}, {"music": {"tempo": 400}}, {"music": {"mode": "weird"}}, {"music": {"progression": [0, 1, 2, 9]}}):
        r = copy.deepcopy(EXAMPLES["memory"]); r.update(bad)
        cfg, err = validate_config(r)
        assert cfg is None and err


def test_audio_axis_varies_music_and_sfx_and_is_skipped_when_muted():
    from studio.variants import make_variants
    vs = make_variants(EXAMPLES["memory"], 15, seed=3)
    aud = [v for v in vs if "audio" in v["axes"]]
    assert aud and all((v["config"]["music"], v["config"]["sfx"]) != ("auto", "arcade") for v in aud)
    assert all(validate_config(v["config"])[1] == [] for v in vs)
    base = copy.deepcopy(EXAMPLES["memory"]); base["sound"] = False
    assert not any("audio" in v["axes"] for v in make_variants(base, 15, seed=3))

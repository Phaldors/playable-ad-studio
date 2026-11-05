import pytest

from studio.config import validate_config
from studio.example import EXAMPLES
from studio.variants import MAX_VARIANTS, PALETTES, make_variants

MODS = list(EXAMPLES)


def test_palettes_all_valid():
    for p in PALETTES:
        assert validate_config({**EXAMPLES["tap_score"], "theme": p})[0] is not None, p


@pytest.mark.parametrize("m", MODS)
def test_variant_count_unique_valid_and_diffs(m):
    vs = make_variants(EXAMPLES[m], 15, seed=3)
    assert len(vs) == 15
    assert len({str(v["config"]) for v in vs}) == 15
    assert all(validate_config(v["config"])[0] is not None for v in vs)
    assert vs[0]["diff"] == {} and all(v["diff"] and v["axes"] for v in vs[1:])


@pytest.mark.parametrize("m", MODS)
def test_variants_are_deterministic(m):
    assert make_variants(EXAMPLES[m], 8, seed=1) == make_variants(EXAMPLES[m], 8, seed=1)


def test_cap_enforced():
    with pytest.raises(ValueError):
        make_variants(EXAMPLES["tap_score"], MAX_VARIANTS + 1)


def test_runner_variants_all_have_jumpable_window():
    from studio.config import RUNNER_MIN_TOLERANCE_MS, runner_jump_tolerance_ms
    vs = make_variants(EXAMPLES["runner"], 15, seed=1)
    assert len(vs) == 15
    for v in vs:
        cfg, err = validate_config(v["config"])
        assert not err
        m = cfg.model_dump()
        mx = max(k["size_vmin"] for k in m["difficulty"])
        assert min(runner_jump_tolerance_ms(m["params"]["jump_ms"], k["size_vmin"], k["cross_ms"], mx) for k in m["difficulty"]) >= RUNNER_MIN_TOLERANCE_MS

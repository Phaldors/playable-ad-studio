"""Gate Rush: schema, seeded plan, difficulty via simulation (best path wins, random path winning is limited), gameplay, losing paths, i18n, variants."""
import copy
import itertools

import pytest
from playwright.sync_api import sync_playwright

from studio.config import validate_config
from studio.example import EXAMPLES
from studio.render import render_html
from studio.variants import make_variants


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        yield b
        b.close()


def page(browser, vw=390, vh=844, seed=None, language=None, juice=None, **params):
    raw = copy.deepcopy(EXAMPLES["gate_rush"]); raw["params"].update(params)
    if seed is not None:
        raw["seed"] = seed
    if language:
        raw["language"] = language
    if juice:
        raw["juice"] = juice
    cfg, err = validate_config(raw)
    assert cfg is not None, err
    pg = browser.new_page(viewport={"width": vw, "height": vh}); pg.set_content(render_html(cfg)); pg.wait_for_timeout(450)
    return pg


def tap(pg, k, wait=800):
    r = pg.evaluate(f"window.__ad.rect({k})"); pg.mouse.click(r["x"], r["y"]); pg.wait_for_timeout(wait)


def apply(c, g):
    op, v = g[0], int(g[1:])
    return {"+": c + v, "-": max(0, c - v), "x": c * v, "/": c // v}[op]


def all_finals(plan, start):
    out = {}
    for path in itertools.product((0, 1), repeat=len(plan["rows"])):
        c = start
        for r, k in zip(plan["rows"], path):
            c = apply(c, r[k])
        out[path] = c
    return out


def test_schema_rules():
    base = copy.deepcopy(EXAMPLES["gate_rush"])
    for bad in ({"rows": 2}, {"rows": 7}, {"start": 2}, {"boss": 0.4}, {"boss": 0.99}, {"emoji": ["🐱", "🐶"]}, {"emoji": ["🐻"]}, {"boss_emoji": ["🐱"]}, {"boss_emoji": ["🐻", "🦁"]}, {"emoji": ["🥇"]}):
        raw = copy.deepcopy(base); raw["params"].update(bad)
        assert validate_config(raw)[0] is None, bad
    raw = copy.deepcopy(base); del raw["params"]["boss_emoji"]
    assert validate_config(raw)[0].params["boss_emoji"] == ["🐻"]                                # optional, defaults to the bear


def test_plan_is_deterministic_and_difficulty_is_simulated(browser):
    a, b = page(browser), page(browser)
    pa, pb = a.evaluate("window.__ad.plan()"), b.evaluate("window.__ad.plan()")
    assert pa == pb
    fin = all_finals(pa, 8)
    assert max(fin.values()) == pa["opt"] and pa["boss"] < pa["opt"]                          # the best path beats the boss
    assert sum(1 for v in fin.values() if v > pa["boss"]) / len(fin) == pytest.approx(pa["rate"])
    assert pa["rate"] <= 0.5
    for p in (a, b):
        p.close()


@pytest.mark.parametrize("seed", range(12))
def test_every_generated_level_is_winnable_but_not_trivial(browser, seed):
    pg = page(browser, seed=seed, rows=5, boss=0.85)
    plan = pg.evaluate("window.__ad.plan()")
    fin = all_finals(plan, 8)
    assert plan["opt"] > plan["boss"] and any(v > plan["boss"] for v in fin.values())
    pg.close()


def test_generator_meets_the_half_rule_for_most_seeds(browser):
    ok = 0
    for seed in range(20):
        pg = page(browser, seed=seed, rows=4, boss=0.75)
        ok += pg.evaluate("window.__ad.plan().rate") <= 0.5
        pg.close()
    assert ok >= 18, ok                                                                         # most seeds provide ≤ 50% in 400 attempts; if any are missed, it is clearly visible


def test_best_path_wins_and_ui_reaches_the_boss(browser):
    pg = page(browser)
    for k in pg.evaluate("window.__ad.best()"):
        tap(pg, k, 800)
    pg.wait_for_timeout(1500)
    assert pg.evaluate("window.__ad.solved()") and pg.evaluate("window.__ad.crowd()") > pg.evaluate("window.__ad.boss()")
    assert pg.evaluate("document.getElementById('cta').classList.contains('pulse')") and pg.evaluate("document.getElementById('score').textContent") == "4 / 4"
    pg.close()


def test_worst_path_loses_to_the_boss(browser):
    pg = page(browser)
    plan = pg.evaluate("window.__ad.plan()")
    fin = all_finals(plan, 8)
    worst = min((p for p in fin if fin[p] > 0), key=lambda p: fin[p], default=None)
    assert worst is not None
    for k in worst:
        tap(pg, k, 800)
    pg.wait_for_timeout(1500)
    assert not pg.evaluate("window.__ad.solved()") and pg.evaluate("document.body.classList.contains('lost')")
    assert pg.evaluate("document.getElementById('hook').textContent") != EXAMPLES["gate_rush"]["texts"]["win"]          # loss message, not winning text
    pg.close()


def test_crowd_wiped_out_loses_immediately(browser):
    pg = page(browser, start=3, rows=6, boss=0.5, seed=1)
    plan = pg.evaluate("window.__ad.plan()"); fin = all_finals(plan, 3)
    zero = next((p for p, v in fin.items() if v == 0), None)
    if zero is None:
        pytest.skip("bu tohumda kalabalığı sıfırlayan yol yok")
    for k in zero:
        if pg.evaluate("document.body.classList.contains('lost')"):
            break
        tap(pg, k, 800)
    assert pg.evaluate("document.body.classList.contains('lost')")
    pg.close()


def test_taps_are_ignored_while_a_row_transitions(browser):
    pg = page(browser)
    r = pg.evaluate("window.__ad.rect(0)"); pg.mouse.click(r["x"], r["y"]); pg.wait_for_timeout(60)
    pg.evaluate("window.__ad.tap(1)")                                                           # second selection does not count during transition
    assert pg.evaluate("window.__ad.row()") == 1
    pg.close()


def test_boss_icon_is_a_drawn_icon_not_the_fallback(browser):
    pg = page(browser)
    icons = pg.evaluate("Object.keys(JSON.parse(document.getElementById('ad-icons').textContent))")
    assert "🐻" in icons and "🐱" in icons                                                       # crowd and boss drawn icons are embedded
    pg.close()


def test_loss_messages_are_translated(browser):
    pg = page(browser, language="tr")
    assert pg.evaluate("I18n.t('Too weak!')") == "Çok zayıf!" and pg.evaluate("I18n.t('Wiped out!')") == "Yok oldun!"
    pg.close()


def test_idle_page_is_static_before_first_tap(browser):
    pg = page(browser, juice={"hand": False})
    a = pg.screenshot(); pg.wait_for_timeout(1800)
    assert a == pg.screenshot()
    pg.close()


@pytest.mark.parametrize("vw,vh", [(320, 568), (844, 390), (768, 1024)])
def test_layout_fits(browser, vw, vh):
    pg = page(browser, vw, vh, rows=6)
    r = pg.evaluate("(() => { const w = document.querySelector('.gr-wrap').getBoundingClientRect(); return [w.right, w.bottom, innerWidth, innerHeight, document.scrollingElement.scrollWidth]; })()")
    assert r[0] <= r[2] + 1 and r[4] <= r[2] + 1, r
    pg.close()


def test_variants_are_valid_and_vary():
    vs = make_variants(copy.deepcopy(EXAMPLES["gate_rush"]), 15, seed=2)
    assert len(vs) == 15 and len({str(v["config"]["params"]) for v in vs}) > 3
    assert all(validate_config(v["config"])[0] is not None for v in vs)

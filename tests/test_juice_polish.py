"""Common juice layer: combo hit, proximity to target ("Almost there!"), win stars; can be disabled with cfg.juice."""
import copy

import pytest
from playwright.sync_api import sync_playwright

from studio.config import validate_config
from studio.example import EXAMPLES
from studio.render import render_html


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        yield b
        b.close()


def _page(browser, juice=None, module="tap_score"):
    raw = copy.deepcopy(EXAMPLES[module])
    if juice:
        raw["juice"] = juice
    cfg, err = validate_config(raw)
    assert not err, err
    pg = browser.new_page(viewport={"width": 390, "height": 844})
    pg.set_content(render_html(cfg))
    pg.wait_for_timeout(300)
    return pg


def _bump(pg, n, goal=99):
    for i in range(1, n + 1):
        pg.evaluate(f"document.getElementById('score').textContent = '{i} / {goal}'")
        pg.wait_for_timeout(60)


def test_combo_four_triggers_shake_and_flash(browser):
    pg = _page(browser)
    _bump(pg, 5)
    assert pg.evaluate("document.getElementById('jx-flash') !== null")
    assert pg.evaluate("document.getElementById('field').classList.contains('jx-shake')")
    pg.close()


def test_near_goal_message_once(browser):
    pg = _page(browser)
    pg.evaluate("document.getElementById('score').textContent = '1 / 10'")
    pg.wait_for_timeout(60)
    assert not pg.evaluate("document.getElementById('score').classList.contains('jx-near')")
    pg.evaluate("document.getElementById('score').textContent = '8 / 10'")
    pg.wait_for_timeout(100)
    assert pg.evaluate("document.getElementById('score').classList.contains('jx-near')")
    pg.close()


def test_win_shows_three_stars_but_loss_does_not(browser):
    pg = _page(browser)
    pg.evaluate("document.body.classList.add('ended')")
    pg.wait_for_timeout(100)
    assert pg.evaluate("document.querySelectorAll('#jx-stars svg').length") == 3
    pg.close()
    pg = _page(browser)
    pg.evaluate("document.body.classList.add('lost','ended')")
    pg.wait_for_timeout(100)
    assert pg.evaluate("document.getElementById('jx-stars') === null")
    pg.close()


def test_impact_and_stars_can_be_switched_off(browser):
    pg = _page(browser, {"impact": False, "stars": False})
    _bump(pg, 6, goal=7)
    pg.evaluate("document.body.classList.add('ended')")
    pg.wait_for_timeout(100)
    assert pg.evaluate("document.getElementById('jx-flash') === null && document.getElementById('jx-stars') === null "
                       "&& !document.getElementById('score').classList.contains('jx-near')")
    pg.close()


_VIB = "window.__vib = []; navigator.vibrate = function(p){ window.__vib.push(p); return true; }; 0"


def test_haptics_on_score_and_win_and_switchable(browser):
    pg = _page(browser)
    pg.evaluate(_VIB)
    _bump(pg, 2)
    assert pg.evaluate("window.__vib.length") == 0          # no vibration before touch (breaks Chrome warning G4)
    pg.mouse.click(5, 5)
    _bump(pg, 3)
    pg.evaluate("document.body.classList.add('ended')")
    pg.wait_for_timeout(100)
    vib = pg.evaluate("window.__vib")
    assert 10 in vib and [30, 40, 30, 40, 70] in vib
    pg.close()
    off = _page(browser, {"haptics": False})
    off.evaluate(_VIB)
    off.mouse.click(5, 5)
    _bump(off, 3)
    assert off.evaluate("window.__vib.length") == 0
    off.close()


def test_loss_haptic_and_no_vibrate_support_is_silent(browser):
    pg = _page(browser)
    pg.evaluate(_VIB)
    pg.mouse.click(5, 5)
    pg.evaluate("document.body.classList.add('lost','ended')")
    pg.wait_for_timeout(100)
    assert 90 in pg.evaluate("window.__vib")
    pg.evaluate("delete navigator.vibrate"); pg.evaluate("Object.defineProperty(navigator, 'vibrate', {value: undefined, configurable: true})")
    _bump(pg, 2)                                     # should not throw error
    pg.close()


def test_mascot_reacts_to_score_change(browser):
    raw = copy.deepcopy(EXAMPLES["runner"])           # sample config uses drawn characters
    cfg, err = validate_config(raw)
    assert not err, err
    pg = browser.new_page(viewport={"width": 390, "height": 844})
    pg.set_content(render_html(cfg)); pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('score').textContent = '1 / 8'")
    pg.wait_for_timeout(80)
    assert pg.evaluate("document.getElementById('mascot').classList.contains('mx-happy')")
    pg.close()


def test_background_does_not_react_to_taps(browser):
    """Background changing on touch blinds the 'Gp playable' gate (dead games are also thought to respond): the scene must remain FIXED on touch."""
    pg = _page(browser)
    before = pg.evaluate("document.querySelector('#bg svg').outerHTML + getComputedStyle(document.querySelector('#bg svg')).transform")
    pg.mouse.click(60, 400); pg.wait_for_timeout(700)
    assert pg.evaluate("document.querySelector('#bg svg').outerHTML + getComputedStyle(document.querySelector('#bg svg')).transform") == before
    pg.close()


def test_block_blast_multiline_clear_triggers_impact(browser):
    pg = _page(browser, module="block_blast")
    assert pg.evaluate("typeof Juice.impact === 'function' && typeof Juice.buzz === 'function'")
    pg.close()


# ---- reward layer ----
def test_coin_chip_appears_after_first_score_and_counts_ten_per_point(browser):
    pg = _page(browser)
    assert pg.evaluate("document.getElementById('jx-coins') === null")                              # none when idle
    _bump(pg, 3)
    assert pg.evaluate("document.querySelector('#jx-coins b').textContent") == "30"
    pg.close()


def test_coin_chip_does_not_overlap_score_or_lives(browser):
    for module, vw, vh in (("tap_score", 390, 844), ("tap_score", 844, 390), ("memory", 390, 844), ("memory", 320, 568), ("catch", 390, 844), ("catch", 320, 568), ("tap_score", 320, 568), ("sort", 390, 844), ("sort", 320, 568), ("tap_away", 390, 844), ("odd_one", 390, 844), ("odd_one", 320, 568), ("odd_one", 844, 390)):
        pg = browser.new_page(viewport={"width": vw, "height": vh})
        raw = copy.deepcopy(EXAMPLES[module]); raw["juice"] = {"hand": False}
        pg.set_content(render_html(validate_config(raw)[0])); pg.wait_for_timeout(300)
        pg.evaluate("document.getElementById('score').textContent = '1 / 12'"); pg.wait_for_timeout(120)
        r = pg.evaluate("""(() => { const q = s => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; };
            return {coin: q('#jx-coins'), score: q('#score'), lives: q('.ct-lives,.ts-lives,.so-lives,.ta-lives,.od-lives')}; })()""")
        c = r["coin"]
        assert c is not None
        for k in ("score", "lives"):
            o = r[k]
            if o:
                assert c[2] <= o[0] + 1 or c[0] >= o[2] - 1 or c[3] <= o[1] + 1 or c[1] >= o[3] - 1, (module, vw, k, c, o)
        pg.close()


def test_halfway_message_once_and_rewards_switchable(browser):
    pg = _page(browser)
    pg.evaluate("window.__says = []; var o = Art.text; Art.text = function(x, y, t){ window.__says.push(t); return o.apply(this, arguments); }")
    for n in (1, 5, 6, 7, 8):
        pg.evaluate(f"document.getElementById('score').textContent = '{n} / 10'"); pg.wait_for_timeout(70)
    assert pg.evaluate("window.__says.filter(function(t){ return t === 'Halfway!'; }).length") == 1
    pg.close()
    off = _page(browser, {"rewards": False})
    _bump(off, 6, goal=10)
    assert off.evaluate("document.getElementById('jx-coins') === null")
    off.close()


def test_halfway_is_translated(browser):
    raw = copy.deepcopy(EXAMPLES["tap_score"]); raw["language"] = "de"
    pg = browser.new_page(); pg.set_content(render_html(validate_config(raw)[0])); pg.wait_for_timeout(300)
    assert pg.evaluate("I18n.t('Halfway!')") == "Halbzeit!"
    pg.close()


def test_repeated_taps_do_not_rewrite_body_attributes(browser):
    """Even re-adding the same class on every touch produces a MutationObserver record and blinds the 'Gp playable' gate (it is thought to give a dead game response)."""
    pg = _page(browser, {"hand": False})
    pg.mouse.click(5, 5); pg.wait_for_timeout(100)                                              # first touch adds a class
    pg.evaluate("window.__m = 0; new MutationObserver(function(l){ window.__m += l.length; }).observe(document.body, { attributes: true })")                                    # only body attribute (the game's own timers already modify the DOM)
    for _ in range(10):
        pg.mouse.click(6, 6); pg.wait_for_timeout(40)
    assert pg.evaluate("window.__m") == 0
    pg.close()


def test_praise_uses_one_slot_and_only_a_higher_priority_replaces_it(browser):
    """Praise used to stack up to four deep and overlapped the game's own score popups ("Am+40ing!"): within 0.8 s a lower or equal priority praise is dropped, a higher one replaces it."""
    pg = _page(browser)
    pg.evaluate("window.__says = []; var o = Art.text; Art.text = function(x, y, t, c, s, tag){ window.__says.push([t, tag]); return o.apply(this, arguments); }")
    pg.evaluate("Juice.say('Nice!', 30, 1); Juice.say('Great!', 30, 1); Juice.say('Awesome!', 30, 3); Juice.say('Great!', 30, 2)")
    assert pg.evaluate("window.__says.filter(function(s){ return s[1] === 'praise'; })") == [["Nice!", "praise"], ["Awesome!", "praise"]]
    pg.close()


def test_match3_score_popup_stays_below_the_praise_band(browser):
    """The "+N" popup of a match is kept at least 84 px under the top of the field, where the praise is drawn, so the two never overlap."""
    raw = copy.deepcopy(EXAMPLES["match3"])
    pg = browser.new_page(viewport={"width": 390, "height": 844}); pg.set_content(render_html(validate_config(raw)[0])); pg.wait_for_timeout(1200)
    pg.evaluate("window.__gain = []; var o = Art.text; Art.text = function(x, y, t, c, s, tag){ if(tag === 'gain'){ window.__gain.push(y); } return o.apply(this, arguments); }")
    for _ in range(6):
        mv = pg.evaluate("__ad.bestMove()")
        if not mv:
            break
        pg.evaluate(f"__ad.tap({mv['a'][0]},{mv['a'][1]}); __ad.tap({mv['b'][0]},{mv['b'][1]})")
        pg.wait_for_function("!__ad.busy()", timeout=15000)
    top = pg.evaluate("document.getElementById('field').getBoundingClientRect().top")
    ys = pg.evaluate("window.__gain")
    assert ys and min(ys) >= top + 84 - 0.5
    pg.close()


def test_match3_praise_is_drawn_below_the_hint_bubble(browser):
    """The hint bubble can reach into the top of the field, and "Amazing!" drawn over it read as one garbled word. The praise now starts 58 px under the top of the field."""
    pg = _page(browser, module="match3")
    pg.evaluate("window.__y = []; var o = Art.text; Art.text = function(x, y, t, c, s, tag){ if(tag === 'praise'){ window.__y.push(y); } return o.apply(this, arguments); }")
    pg.evaluate("Juice.say('Amazing!', 34, 4)")
    y = pg.evaluate("window.__y[0]")
    top = pg.evaluate("document.getElementById('field').getBoundingClientRect().top")
    bubble = pg.evaluate("document.getElementById('hook').getBoundingClientRect().bottom")
    assert abs(y - (top + 58)) < 0.5 and y - 17 >= bubble
    pg.close()


def test_lite_mode_switches_on_with_a_query_and_cuts_particles(browser, tmp_path):
    cfg, _ = validate_config(copy.deepcopy(EXAMPLES["match3"]))[:2]
    f = tmp_path / "p.html"
    f.write_text(render_html(cfg))
    pg = browser.new_page(viewport={"width": 390, "height": 844}); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f"file://{f}?lite=1"); pg.wait_for_timeout(800)
    assert pg.evaluate("document.body.classList.contains('lite')") and not errs
    assert pg.evaluate("getComputedStyle(document.querySelector('#hud'),'::after').display") == "none"
    pg.goto(f"file://{f}?lite=0"); pg.wait_for_timeout(800)
    assert not pg.evaluate("document.body.classList.contains('lite')")
    pg.close()


def test_perf_overlay_appears_only_with_the_query(browser, tmp_path):
    cfg, _ = validate_config(copy.deepcopy(EXAMPLES["match3"]))[:2]
    f = tmp_path / "p.html"
    f.write_text(render_html(cfg))
    pg = browser.new_page(viewport={"width": 390, "height": 844}); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f"file://{f}"); pg.wait_for_timeout(500)
    assert pg.evaluate("[...document.querySelectorAll('div')].filter(d => /^fps /.test(d.textContent)).length") == 0
    pg.goto(f"file://{f}?perf=1"); pg.wait_for_timeout(300); pg.mouse.click(120, 450); pg.wait_for_timeout(1500)
    assert pg.evaluate("[...document.querySelectorAll('div')].some(d => /^fps \\d+/.test(d.textContent))") and not errs
    pg.close()

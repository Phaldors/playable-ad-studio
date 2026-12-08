"""MRAID visibility (Unity specification): game pauses when invisible, resumes from where it left off when visible, does not start before becoming visible. Virtual clock must be transparent."""
import copy

import pytest
from playwright.sync_api import sync_playwright

from studio.config import validate_config
from studio.example import EXAMPLES
from studio.gates import MRAID_STUB
from studio.render import render_html


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True, args=["--autoplay-policy=no-user-gesture-required"])
        yield b
        b.close()


def new_page(browser, module="tap_score", viewable=True, vw=390, vh=844, juice_off=True):
    raw = copy.deepcopy(EXAMPLES[module])
    if juice_off:
        raw["juice"] = {"hand": False}
    ctx = browser.new_context(viewport={"width": vw, "height": vh}, is_mobile=True, has_touch=True)
    ctx.add_init_script(("window.__viewableInit = false;" if not viewable else "") + MRAID_STUB)
    pg = ctx.new_page(); pg.set_content(render_html(validate_config(raw)[0])); pg.wait_for_timeout(450)
    return pg, ctx


def fire(pg, visible):
    pg.evaluate(f"window.__mraid.fire('viewableChange', {str(visible).lower()})")


def test_clock_is_transparent_when_not_paused(browser):
    pg, ctx = new_page(browser)
    r = pg.evaluate("""() => new Promise(res => { const out = {}; let n = 0;
        setTimeout((a, b) => { out.args = [a, b]; }, 20, 'x', 7);
        const iv = setInterval(() => { n++; if (n === 3) { clearInterval(iv); out.ticks = n; } }, 15);
        const cancelled = setTimeout(() => { out.bad = true; }, 30); clearTimeout(cancelled);
        let ts = null; const id = requestAnimationFrame(t => { ts = t; }); const id2 = requestAnimationFrame(() => { out.badRaf = true; }); cancelAnimationFrame(id2);
        const t0 = performance.now(), d0 = Date.now();
        setTimeout(() => res({ ...out, rafTsNumber: typeof ts === 'number', dt: performance.now() - t0, dd: Date.now() - d0, idType: typeof id }), 120); })""")
    assert r["args"] == ["x", 7] and r["ticks"] == 3 and "bad" not in r and "badRaf" not in r and r["rafTsNumber"] and r["idType"] == "number"
    assert 100 < r["dt"] < 400 and abs(r["dt"] - r["dd"]) < 30                                     # performance.now and Date.now advance together
    ctx.close()


def test_string_timers_still_work_and_do_not_recurse(browser):
    pg, ctx = new_page(browser)
    pg.evaluate("window.__s = 0; var iv = setInterval('window.__s++', 10); setTimeout(function(){ clearInterval(iv); }, 80);")
    pg.wait_for_timeout(250)
    assert pg.evaluate("window.__s") >= 2
    ctx.close()


def test_pause_freezes_timers_raf_and_both_clocks_then_resumes_without_a_jump(browser):
    pg, ctx = new_page(browser, "memory")                                                          # non-self-progressing game: we set the counters
    pg.evaluate("""window.__c = { t: 0, r: 0, iv: 0, fired: false, stamps: [] };
        (function loop(){ window.__c.r++; requestAnimationFrame(loop); })();
        setInterval(() => { window.__c.iv++; }, 25);
        setTimeout(() => { window.__c.fired = true; }, 600);""")
    pg.wait_for_timeout(250)
    fire(pg, False)
    snap = pg.evaluate("({ c: JSON.parse(JSON.stringify(window.__c)), p: performance.now(), d: Date.now() })")
    pg.wait_for_timeout(1000)
    after = pg.evaluate("({ c: JSON.parse(JSON.stringify(window.__c)), p: performance.now(), d: Date.now() })")
    assert after["c"] == snap["c"] and after["p"] == snap["p"] and after["d"] == snap["d"], (snap, after)   # everything froze
    assert pg.evaluate("document.body.classList.contains('ad-paused')")
    fire(pg, True)
    pg.wait_for_timeout(120)
    mid = pg.evaluate("({ c: window.__c, p: performance.now() })")
    assert mid["p"] - snap["p"] < 250, mid["p"] - snap["p"]                                       # 1 sec pause not reflected in time (no skip)
    assert mid["c"]["r"] > snap["c"]["r"] and mid["c"]["iv"] > snap["c"]["iv"]                     # continued
    assert not mid["c"]["fired"]                                                                    # Remainder of 600 ms timer is waiting (did not progress while paused)
    pg.wait_for_timeout(600)
    assert pg.evaluate("window.__c.fired")                                                          # triggered when remaining time expired
    assert not pg.evaluate("document.body.classList.contains('ad-paused')")
    ctx.close()


def test_raf_timestamp_is_continuous_across_a_pause(browser):
    pg, ctx = new_page(browser, "memory")
    pg.evaluate("window.__ts = []; (function loop(t){ window.__ts.push(t); requestAnimationFrame(loop); })(0);")
    pg.wait_for_timeout(200); fire(pg, False); pg.wait_for_timeout(800); fire(pg, True); pg.wait_for_timeout(200)
    ts = pg.evaluate("window.__ts")
    gaps = [b - a for a, b in zip(ts[1:], ts[2:])]
    assert max(gaps) < 150, max(gaps)                                                               # game loop does not see a large dt
    ctx.close()


def test_game_does_not_start_until_the_ad_is_viewable(browser):
    pg, ctx = new_page(browser, "tap_score", viewable=False)
    pg.wait_for_timeout(700)
    assert pg.evaluate("typeof window.__ad === 'undefined'")                                        # game has not started
    assert pg.evaluate("document.querySelectorAll('#field *').length") == 0
    fire(pg, True); pg.wait_for_timeout(500)
    assert pg.evaluate("typeof window.__ad === 'object'")                                           # started when visible
    assert not pg.evaluate("document.body.classList.contains('ad-paused')")
    ctx.close()


def test_audio_context_is_suspended_while_hidden_and_resumed(browser):
    pg, ctx = new_page(browser)
    pg.evaluate("window.__ac = new AudioContext(); window.__ac.resume();"); pg.wait_for_timeout(200)
    fire(pg, False); pg.wait_for_timeout(250)
    assert pg.evaluate("window.__ac.state") == "suspended"
    fire(pg, True); pg.wait_for_timeout(250)
    assert pg.evaluate("window.__ac.state") == "running"
    assert pg.evaluate("window.__ac instanceof AudioContext")
    ctx.close()


def test_css_animations_pause_too(browser):
    pg, ctx = new_page(browser)
    pg.evaluate("document.body.insertAdjacentHTML('beforeend', '<style>@keyframes zz{to{transform:translateX(50px)}}#zz{animation:zz 2s linear infinite}</style><div id=zz>x</div>')")
    fire(pg, False)
    assert pg.evaluate("getComputedStyle(document.getElementById('zz')).animationPlayState") == "paused"
    fire(pg, True)
    assert pg.evaluate("getComputedStyle(document.getElementById('zz')).animationPlayState") == "running"
    ctx.close()


def mutations_during(pg, ms):
    pg.evaluate("window.__m = 0; window.__mo = new MutationObserver(l => { window.__m += l.length; }); window.__mo.observe(document, { subtree: true, childList: true, attributes: true, characterData: true });")
    pg.wait_for_timeout(ms)
    n = pg.evaluate("window.__m"); pg.evaluate("window.__mo.disconnect()")
    return n


@pytest.mark.parametrize("module", ["tap_score", "catch", "runner", "sort", "drag_drop", "memory", "match3", "bottle_sort", "block_blast", "merge_up", "pin_pull", "tap_away", "odd_one", "gate_rush", "draw_shield", "cannon_smash"])
def test_every_game_stops_changing_while_hidden(browser, module):
    pg, ctx = new_page(browser, module)
    for k in range(4):                                                                              # first interaction: timed games should start
        pg.touchscreen.tap(120 + 40 * k, 300 + 30 * k); pg.wait_for_timeout(120)
    pg.wait_for_timeout(300)
    fire(pg, False); pg.wait_for_timeout(150)
    assert mutations_during(pg, 1300) == 0, module                                                  # no changes in DOM when invisible
    fire(pg, True)
    ctx.close()


def test_time_driven_games_do_change_when_visible_so_the_pause_test_is_meaningful(browser):
    for module in ("tap_score", "catch", "runner"):
        pg, ctx = new_page(browser, module)
        pg.touchscreen.tap(200, 400); pg.wait_for_timeout(300)
        assert mutations_during(pg, 1000) > 0, module                                               # check: changes while visible
        ctx.close()


def test_resuming_after_a_long_pause_does_not_lose_a_timed_game(browser):
    pg, ctx = new_page(browser, "sort")                                                             # sort: limited duration (25 sec), duration should not process during pause
    pg.touchscreen.tap(200, 300); pg.wait_for_timeout(300)
    fire(pg, False); pg.wait_for_timeout(2500); fire(pg, True); pg.wait_for_timeout(300)
    assert not pg.evaluate("document.body.classList.contains('ended')") and pg.evaluate("window.__ad.lives()") == 3
    ctx.close()

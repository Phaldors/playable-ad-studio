"""Audio system (Web Audio synthesis): silent mode, sound on interaction, audio button, button does not trigger game. Does not play real audio; counts number of oscillator/noise sources."""
import copy

import pytest
from playwright.sync_api import sync_playwright

from studio.config import validate_config
from studio.example import EXAMPLES
from studio.render import render_html

COUNTER = """
(function(){
  window.__aud = { osc: 0, noise: 0, ctx: 0 };
  var AC = window.AudioContext || window.webkitAudioContext; if(!AC){ return; }
  var co = AC.prototype.createOscillator, cb = AC.prototype.createBufferSource;
  AC.prototype.createOscillator = function(){ window.__aud.osc++; return co.apply(this, arguments); };
  AC.prototype.createBufferSource = function(){ window.__aud.noise++; return cb.apply(this, arguments); };
  var Orig = AC; function Wrapped(){ window.__aud.ctx++; return new Orig(); } Wrapped.prototype = Orig.prototype;
  window.AudioContext = Wrapped; window.webkitAudioContext = Wrapped;
})();
"""


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True, args=["--autoplay-policy=no-user-gesture-required"])
        yield b
        b.close()


def open_page(browser, tmp_path, module, **over):
    raw = copy.deepcopy(EXAMPLES[module])
    raw.update(over)
    cfg, err = validate_config(raw)
    assert not err, err
    f = tmp_path / f"{module}.html"
    f.write_text(render_html(cfg))
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    ctx.add_init_script(COUNTER)
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.goto(f.as_uri())
    page.wait_for_timeout(400)
    return page, errors


def aud(page):
    return page.evaluate("window.__aud.osc + window.__aud.noise")


def test_silent_config_creates_no_audio(browser, tmp_path):
    page, errors = open_page(browser, tmp_path, "tap_score", sound=False)
    page.touchscreen.tap(195, 300)
    page.wait_for_timeout(300)
    assert page.evaluate("Sound.enabled") is False and page.evaluate("window.__aud.ctx") == 0 and not errors
    assert page.evaluate("!!document.getElementById('mute')") is False


def test_interaction_produces_sound(browser, tmp_path):
    page, errors = open_page(browser, tmp_path, "tap_score")
    assert aud(page) == 0                                   # no sound before first touch (browser rule)
    page.evaluate("document.querySelector('.target').click()")
    page.wait_for_timeout(300)
    assert aud(page) > 0 and page.evaluate("Sound.count()") >= 1 and not errors


def test_win_plays_fanfare(browser, tmp_path):
    page, errors = open_page(browser, tmp_path, "bottle_sort")
    for i, j in page.evaluate("window.__ad.solve()"):
        for t in (i, j):
            r = page.evaluate(f"window.__ad.rect({t})")
            page.touchscreen.tap(r["x"], r["y"])
            page.wait_for_timeout(70)
    page.wait_for_timeout(600)
    assert page.evaluate("window.__ad.solved()")
    before = page.evaluate("Sound.count()")
    page.wait_for_timeout(300)
    assert before >= 3 and page.evaluate("window.__aud.osc") >= 10 and not errors      # pours + winning melody (multi-note)


def test_mute_button_silences_and_does_not_trigger_game(browser, tmp_path):
    page, errors = open_page(browser, tmp_path, "runner")
    page.touchscreen.tap(195, 400)                           # start (jump sound)
    page.wait_for_timeout(1300)
    page.locator("#mute").tap()
    page.wait_for_timeout(200)
    assert page.evaluate("Sound.muted()") is True
    n = aud(page)
    page.evaluate("Sound.play('win'); Sound.play('pop')")
    page.wait_for_timeout(200)
    assert aud(page) == n, "sessizdeyken ses üretilmemeli"
    top = page.evaluate("document.getElementById('rplayer').getBoundingClientRect().top")
    page.locator("#mute").tap()                              # reopen: jumping SHOULD NOT happen (button is not game input)
    page.wait_for_timeout(250)
    assert page.evaluate("document.getElementById('rplayer').getBoundingClientRect().top") >= top - 1
    assert page.evaluate("Sound.muted()") is False and not errors


def test_audio_failure_does_not_break_game(browser, tmp_path):
    raw = copy.deepcopy(EXAMPLES["memory"]); raw["params"]["peek_ms"] = 0      # preview disabled: only single-clicked card should be open
    cfg, _ = validate_config(raw)
    f = tmp_path / "noaudio.html"
    f.write_text(render_html(cfg))
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    ctx.add_init_script("window.AudioContext = undefined; window.webkitAudioContext = undefined;")   # no Web Audio
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f.as_uri())
    page.wait_for_timeout(300)
    page.locator(".card").first.click()
    page.wait_for_timeout(300)
    assert page.evaluate("document.querySelectorAll('.card.up').length") == 1 and not errors


def test_sfx_set_changes_waveform_and_music_can_be_switched_off(browser, tmp_path):
    rec = """(function(){ window.__types = []; var AC = window.AudioContext || window.webkitAudioContext, co = AC.prototype.createOscillator;
      AC.prototype.createOscillator = function(){ var o = co.apply(this, arguments); var d = Object.getOwnPropertyDescriptor(OscillatorNode.prototype, 'type'); 
        Object.defineProperty(o, 'type', { set: function(v){ window.__types.push(v); d.set.call(o, v); }, get: function(){ return d.get.call(o); } }); return o; }; })();"""
    out = {}
    for sfx in ("arcade", "retro"):
        raw = copy.deepcopy(EXAMPLES["tap_score"]); raw.update(sfx=sfx, music="off")
        cfg, err = validate_config(raw); assert not err, err
        f = tmp_path / f"{sfx}.html"; f.write_text(render_html(cfg))
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        ctx.add_init_script(rec)
        page = ctx.new_page(); page.goto(f.as_uri()); page.wait_for_timeout(300)
        page.evaluate("document.querySelector('.target').click()"); page.wait_for_timeout(300)
        out[sfx] = set(page.evaluate("window.__types"))
        assert page.evaluate("Sound.music()") is False                      # music=off: no music, effects exist
        ctx.close()
    assert out["retro"] == {"square"} and out["arcade"] != {"square"}


def _spec(browser, tmp_path, name, **over):
    raw = copy.deepcopy(EXAMPLES["tap_score"]); raw.update(over)
    cfg, err = validate_config(raw); assert not err, err
    f = tmp_path / f"{name}.html"; f.write_text(render_html(cfg))
    page = browser.new_page(viewport={"width": 390, "height": 844})
    page.goto(f.as_uri()); page.mouse.click(200, 400); page.wait_for_timeout(500)
    spec = page.evaluate("Sound.musicSpec()")
    page.close()
    return spec


def test_music_is_generated_from_spec_scene_and_seed_not_from_presets(browser, tmp_path):
    """No ready-made part: generated from 'auto' scene+seed (deterministic, varies by scene), explicit recipe is used as is, off = no music."""
    a1 = _spec(browser, tmp_path, "a1", scene="candy", seed=5)
    a2 = _spec(browser, tmp_path, "a2", scene="candy", seed=5)
    assert a1 == a2 and a1["mode"] in ("major", "lydian", "major_pent") and 108 <= a1["tempo"] <= 128      # same scene+seed = same music
    seeds = {(s["tempo"], s["mode"], s["root"]) for s in (_spec(browser, tmp_path, f"s{i}", scene="candy", seed=i) for i in range(1, 5))}
    assert len(seeds) >= 3                                                                                  # music changes when seed changes
    d = _spec(browser, tmp_path, "d", scene="desert", seed=5)
    assert d["mode"] in ("phrygian", "harmonic_minor", "minor_pent") and d["groove"] in ("syncopated", "straight")   # character of the scene
    exp = _spec(browser, tmp_path, "e", scene="candy", music={"mood": "calm", "tempo": 72, "mode": "lydian", "root": 3, "lead": "sine", "groove": "sparse", "drums": 0.1, "melody_density": 0.3})
    assert exp["tempo"] == 72 and exp["mode"] == "lydian" and exp["groove"] == "sparse" and exp["lead"] == "sine"
    assert _spec(browser, tmp_path, "off", music="off") is None


@pytest.mark.parametrize("ev", ["touchend", "pointerup"])
def test_a_swipe_alone_unlocks_audio_on_phones(browser, ev):
    """Swiping in Match-3 does not produce a 'click': on phone, sound can only be triggered at the END of the touch (touchend/pointerup). Previously only click/pointerdown was listened to, music did not play until the sound button was pressed."""
    raw = copy.deepcopy(EXAMPLES["match3"])
    cfg, err = validate_config(raw)
    assert not err, err
    pg = browser.new_page(viewport={"width": 390, "height": 844})
    pg.add_init_script("""(function(){ window.__resumed = 0; var AC = window.AudioContext || window.webkitAudioContext; var r = AC.prototype.resume; AC.prototype.resume = function(){ window.__resumed++; return r.apply(this, arguments); }; })();""")
    pg.set_content(render_html(cfg)); pg.wait_for_timeout(300)
    pg.evaluate(f"window.dispatchEvent(new Event('{ev}'))"); pg.wait_for_timeout(300)
    assert pg.evaluate("Sound.music()")                          # this event alone starts sound/music
    pg.close()


def test_when_a_swipe_cannot_unlock_audio_the_speaker_button_asks_for_one_tap_and_that_tap_turns_sound_on(browser, tmp_path):
    """iPhone Safari: touch ending with scroll does not unlock sound. Button vibrates saying 'Tap for sound'; that touch does not TURN OFF sound, it TURNS IT ON (previously required two taps)."""
    cfg, err = validate_config(copy.deepcopy(EXAMPLES["match3"]))
    assert not err, err
    pg = browser.new_page(viewport={"width": 390, "height": 844})
    pg.add_init_script("""(function(){ var AC = window.AudioContext || window.webkitAudioContext; window.__allow = false;
      Object.defineProperty(AC.prototype, 'state', { get: function(){ return window.__allow ? 'running' : 'suspended'; } });
      AC.prototype.resume = function(){ var c = this; if(window.__tapClick){ setTimeout(function(){ window.__allow = true; c.dispatchEvent(new Event('statechange')); }, 0); } return Promise.resolve(); }; })();""")
    f = tmp_path / 'm3.html'; f.write_text(render_html(cfg)); pg.goto(f.as_uri()); pg.wait_for_timeout(300)
    assert not pg.evaluate("document.getElementById('mute').classList.contains('need')")      # no warning on startup
    pg.evaluate("window.dispatchEvent(new Event('touchend'))"); pg.wait_for_timeout(600)       # scrolling finished but browser lock did not open
    assert pg.evaluate("document.getElementById('mute').classList.contains('need')")
    pg.evaluate("window.__tapClick = true"); pg.click("#mute"); pg.wait_for_timeout(300)        # real click
    assert pg.evaluate("Sound.muted()") is False                                              # did not close
    assert not pg.evaluate("document.getElementById('mute').classList.contains('need')")
    pg.close()

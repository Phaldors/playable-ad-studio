"""Playtest agent: session (fake time, markers, impact measurement), detectors, re-verification. Ollama not required: scripted agents are used."""

import pytest
from playwright.sync_api import sync_playwright

from studio.config import validate_config
from studio.example import EXAMPLES
from studio.fixtures import GOOD, VARIANTS
from studio.playtest import Session, run_playtest, to_markdown, verify
from studio.render import render_html


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        yield b
        b.close()


def write(tmp_path, name, html):
    f = tmp_path / f"{name}.html"
    f.write_text(html)
    return f


def example(tmp_path, module):
    cfg, _ = validate_config(EXAMPLES[module])
    return write(tmp_path, module, render_html(cfg))


def act(action="tap", target=-1, to=-1, x=-1, y=-1, x2=-1, y2=-1, issue=""):
    return {"action": action, "target": target, "to": to, "x": x, "y": y, "x2": x2, "y2": y2, "observation": "test", "issue": issue}


class Script:
    def __init__(self, actions):
        self.actions, self.i = list(actions), 0

    def decide(self, png, history):
        a = self.actions[self.i] if self.i < len(self.actions) else act("finish")
        self.i += 1
        return a


def test_session_marks_images_and_clock_pause(browser, tmp_path):
    from PIL import Image
    import io
    s = Session(browser, example(tmp_path, "tap_score"))
    png, marks = s.observe()
    assert len(marks) >= 3 and Image.open(io.BytesIO(png)).size == (390, 844)
    n0 = s.page.evaluate("document.querySelectorAll('.target:not(.pop)').length")
    s.page.touchscreen.tap(*(marks[0]["x"] + marks[0]["w"] / 2, marks[0]["y"] + marks[0]["h"] / 2))
    import time
    time.sleep(2.5)                                         # REAL time passes; game clock is frozen: goals will not reach their lifetime
    assert s.page.evaluate("document.querySelectorAll('.target:not(.pop)').length") >= n0 - 1
    s.close()


def test_scripted_tap_game_progresses_and_replay_is_deterministic(browser, tmp_path):
    html = example(tmp_path, "tap_score")
    rep = run_playtest(browser, html, Script([act("tap", target=1), act("tap", target=1), act("tap", target=2), act("tap", target=1)]), max_steps=6, log=lambda *_: None)
    assert rep["steps"] == 5 or rep["steps"] == 4 or rep["outcome"] in ("budget", "finished")
    assert any(t["effect"]["reacted"] for t in rep["trace"]) and rep["final_score"].split("/")[0].strip() != "0"
    verify(browser, html, rep)
    assert rep["replay"]["same_final_score"], "aynı eylemler + sahte saat aynı skoru vermeli (deterministik)"


def test_static_game_is_flagged_unresponsive_and_reproduced(browser, tmp_path):
    html = write(tmp_path, "static", VARIANTS["bad_static"][0])
    acts = [act("tap", x=300, y=300), act("tap", x=500, y=400), act("tap", x=700, y=300), act("tap", x=500, y=500), act("tap", x=200, y=600)]
    rep = run_playtest(browser, html, Script(acts), max_steps=6, log=lambda *_: None)
    assert rep["outcome"] == "stuck"
    un = [i for i in rep["issues"] if i["type"] == "unresponsive"]
    assert un and un[0]["source"] == "tool"
    verify(browser, html, rep)
    assert [i for i in rep["issues"] if i["type"] == "unresponsive"][0]["reproduced"] is True


def test_js_error_detected_at_load(browser, tmp_path):
    html = write(tmp_path, "err", VARIANTS["bad_console_error"][0])
    rep = run_playtest(browser, html, Script([act("wait"), act("finish")]), max_steps=3, log=lambda *_: None)
    assert any(i["type"] == "js_error" and i["source"] == "tool" for i in rep["issues"])


def test_store_opened_by_non_cta_tap_detected(browser, tmp_path):
    html = write(tmp_path, "store", VARIANTS["bad_first_tap_store"][0])
    rep = run_playtest(browser, html, Script([act("tap", x=500, y=300), act("finish")]), max_steps=3, log=lambda *_: None)
    assert any(i["type"] == "store_opened_on_non_cta" for i in rep["issues"]), rep["issues"]


def test_good_fixture_has_no_tool_issues(browser, tmp_path):
    html = write(tmp_path, "good", GOOD)
    rep = run_playtest(browser, html, Script([act("tap", x=300, y=300), act("tap", x=500, y=300), act("finish")]), max_steps=4, log=lambda *_: None)
    assert [i for i in rep["issues"] if i["source"] == "tool"] == []


def test_agent_claims_are_labelled_unverified(browser, tmp_path):
    html = example(tmp_path, "memory")
    rep = run_playtest(browser, html, Script([act("wait", issue="the title looks cut off"), act("finish")]), max_steps=3, log=lambda *_: None)
    claim = [i for i in rep["issues"] if i["source"] == "agent"][0]
    assert claim["verified"] is False and claim["type"] == "agent_claim"
    assert "doğrulanmamış" in to_markdown(rep)


def test_bottle_sort_is_won_and_cta_check_passes(browser, tmp_path):
    html = example(tmp_path, "bottle_sort")

    class Solver:
        """Embedded agent: uses the page solver (for testing); taps with coordinates."""
        def __init__(self):
            self.queue = None

        def decide(self, png, history):
            if self.queue is None:
                self.queue = []
                self.moves = self.page.evaluate("window.__ad.solve()")
                for i, j in self.moves:
                    for t in (i, j):
                        r = self.page.evaluate(f"window.__ad.rect({t})")
                        self.queue.append(act("tap", x=round(r["x"] / 390 * 1000), y=round(r["y"] / 844 * 1000)))
            return self.queue.pop(0) if self.queue else act("wait")

    agent = Solver()
    # page access because session is opened within run_playtest: wrap Session and pass page to agent
    import studio.playtest as pt
    orig = pt.Session

    class Spy(orig):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            agent.page = self.page
    pt.Session = Spy
    try:
        rep = run_playtest(browser, html, agent, max_steps=60, log=lambda *_: None)
    finally:
        pt.Session = orig
    assert rep["outcome"] == "won", rep["outcome"]
    assert rep["cta_check"] == {"store_calls": 1, "ok": True}


def test_invalid_actions_do_not_crash(browser, tmp_path):
    html = example(tmp_path, "memory")
    rep = run_playtest(browser, html, Script([act("tap", target=99), act("drag", target=1), act("tap"), act("finish")]), max_steps=5, log=lambda *_: None)
    assert rep["outcome"] in ("finished", "stuck", "budget") and rep["steps"] >= 3


def test_drag_on_cta_is_a_cta_interaction_not_a_false_alarm(browser, tmp_path):
    """Regression (2026-11-05, spike 008 first run): dragging starting on the CTA opens the store; this was being incorrectly reported as 'store opened on non-CTA action'."""
    html = example(tmp_path, "catch")      # the only item marked in catch is CTA
    rep = run_playtest(browser, html, Script([act("drag", target=1, to=1), act("tap", target=1), act("finish")]), max_steps=4, log=lambda *_: None)
    assert [i for i in rep["issues"] if i["type"] == "store_opened_on_non_cta"] == [], rep["issues"]
    # actual violation caught in test_store_opened_by_non_cta_tap_detected (dragging does not produce click in browser)

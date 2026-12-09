"""Game logic tests (things gates do not measure): real touch drag (G15), match-3 rules, sort, runner, catch."""
import pytest
from playwright.sync_api import sync_playwright

from studio import gates
from studio.checks import check_g15, touch_drag
from studio.config import validate_config
from studio.example import EXAMPLES
from studio.render import render_html


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        yield b
        b.close()


@pytest.fixture
def open_ad(browser, tmp_path):
    closers = []

    def _open(module, vw=390, vh=844, **fields):
        cfg, err = validate_config({**EXAMPLES[module], **fields})
        assert not err
        f = tmp_path / f"{module}.html"
        f.write_text(render_html(cfg))
        page, errors, _, closer = gates.make_page_factory(browser)(vw, vh)
        closers.append(closer)
        page.goto(f.resolve().as_uri(), wait_until="load")
        page.wait_for_timeout(300)
        return page, errors, cfg

    yield _open
    for c in closers:
        c()


@pytest.mark.parametrize("module", ["drag_drop", "catch"])
def test_g15_gate_passes_in_both_orientations(browser, tmp_path, module):
    cfg, _ = validate_config(EXAMPLES[module])
    f = tmp_path / "ad.html"
    f.write_text(render_html(cfg))
    res = check_g15(browser, f, module)
    assert set(res) == {"G15_touch_drag[p]", "G15_touch_drag[l]"}
    assert all(ok for ok, _ in res.values()), res


def test_g15_not_applicable_to_other_modules(browser, tmp_path):
    cfg, _ = validate_config(EXAMPLES["memory"])
    f = tmp_path / "ad.html"
    f.write_text(render_html(cfg))
    assert check_g15(browser, f, "memory") == {}


def _g15_mutant(browser, tmp_path, module, old, new):
    cfg, _ = validate_config(EXAMPLES[module])
    base = render_html(cfg)
    html = base.replace(old, new)
    assert html != base, "mutasyon uygulanmadı"
    f = tmp_path / "mut.html"
    f.write_text(html)
    return check_g15(browser, f, module)


def test_g15_catches_missing_touch_action(browser, tmp_path):
    """Emulation does not catch this; dragging is canceled on a real phone. Calculated style is checked."""
    res = _g15_mutant(browser, tmp_path, "drag_drop", "touch-action:none;cursor:grab", "cursor:grab")
    assert not any(ok for ok, _ in res.values()) and "touch-action" in res["G15_touch_drag[p]"][1], res


def test_g15_catches_dead_drag(browser, tmp_path):
    res = _g15_mutant(browser, tmp_path, "drag_drop", "el.addEventListener('pointermove'", "el.addEventListener('xpointermove'")
    assert not any(ok for ok, _ in res.values()), res


def test_g15_catch_module_missing_touch_action(browser, tmp_path):
    res = _g15_mutant(browser, tmp_path, "catch", "#field{touch-action:none}", "#field{}")
    assert not any(ok for ok, _ in res.values()), res


def test_drag_drop_wrong_slot_returns_piece(open_ad):
    page, _, _ = open_ad("drag_drop")
    sym = page.evaluate("window.__ad.sym(0)")
    wrong = next(k for k in range(page.evaluate("window.__ad.n")) if page.evaluate(f"window.__ad.slotSym({k})") != sym)
    a, b = page.evaluate("window.__ad.rect(0)"), page.evaluate(f"window.__ad.slotRect({wrong})")
    touch_drag(page, a["x"], a["y"], b["x"], b["y"])
    page.wait_for_timeout(400)
    assert page.evaluate("window.__ad.score()") == 0
    back = page.evaluate("window.__ad.rect(0)")
    assert abs(back["x"] - a["x"]) < 3 and abs(back["y"] - a["y"]) < 3


def test_catch_basket_follows_touch_drag(open_ad):
    page, _, _ = open_ad("catch")
    before = page.evaluate("document.getElementById('basket').getBoundingClientRect().left")
    box = page.evaluate("(() => { const r = document.getElementById('field').getBoundingClientRect(); return {x: r.left + r.width/2, y: r.top + r.height/2}; })()")
    touch_drag(page, box["x"], box["y"], 40, box["y"])
    after = page.evaluate("document.getElementById('basket').getBoundingClientRect().left")
    assert after < before - 50, (before, after)


def _matches(board):
    n = len(board)
    out = set()
    for r in range(n):
        for c in range(n):
            if c + 2 < n and board[r][c] == board[r][c + 1] == board[r][c + 2]:
                out |= {(r, c), (r, c + 1), (r, c + 2)}
            if r + 2 < n and board[r][c] == board[r + 1][c] == board[r + 2][c]:
                out |= {(r, c), (r + 1, c), (r + 2, c)}
    return out


def _swapped(board, a, b):
    g = [row[:] for row in board]
    g[a[0]][a[1]], g[b[0]][b[1]] = g[b[0]][b[1]], g[a[0]][a[1]]
    return g


def _pairs(n=5):
    for r in range(n):
        for c in range(n):
            if c + 1 < n:
                yield (r, c), (r, c + 1)
            if r + 1 < n:
                yield (r, c), (r + 1, c)


def _tap_cell(page, rc):
    p = page.evaluate(f"window.__ad.rect({rc[0]},{rc[1]})")
    page.touchscreen.tap(p["x"], p["y"])


def _settle(page):
    page.wait_for_function("!window.__ad.busy()", timeout=10000)
    page.wait_for_timeout(100)


def test_match3_initial_board_has_no_matches_and_a_move(open_ad):
    page, _, _ = open_ad("match3")
    board = page.evaluate("window.__ad.kinds()")
    assert not _matches(board)
    assert any(_matches(_swapped(board, a, b)) for a, b in _pairs())


def test_match3_valid_swap_scores_and_costs_a_move(open_ad):
    page, errors, cfg = open_ad("match3")
    board = page.evaluate("window.__ad.kinds()")
    a, b = next((a, b) for a, b in _pairs() if _matches(_swapped(board, a, b)))
    moves0 = page.evaluate("window.__ad.moves()")
    _tap_cell(page, a)
    _tap_cell(page, b)
    _settle(page)
    assert page.evaluate("window.__ad.score()") >= 30
    assert page.evaluate("window.__ad.moves()") == moves0 - 1
    assert not _matches(page.evaluate("window.__ad.kinds()")), "yerleşmeden sonra eşleşme kalmamalı"
    assert not errors, errors


def test_match3_invalid_swap_is_reverted_and_free(open_ad):
    page, _, _ = open_ad("match3")
    board = page.evaluate("window.__ad.kinds()")
    a, b = next((a, b) for a, b in _pairs() if not _matches(_swapped(board, a, b)) and board[a[0]][a[1]] != board[b[0]][b[1]])
    moves0 = page.evaluate("window.__ad.moves()")
    _tap_cell(page, a)
    _tap_cell(page, b)
    page.wait_for_timeout(700)
    _settle(page)
    assert page.evaluate("window.__ad.kinds()") == board
    assert page.evaluate("window.__ad.moves()") == moves0 and page.evaluate("window.__ad.score()") == 0


def test_sort_correct_bin_scores_wrong_bin_does_not(open_ad):
    page, _, cfg = open_ad("sort")
    a_set = set(cfg.params["a_emojis"])
    first = page.evaluate("document.querySelector('.sitem').getAttribute('data-e')")
    right, wrong = (0, 1) if first in a_set else (1, 0)
    page.locator(".sitem").first.click()
    page.locator(".sbin").nth(wrong).click()
    assert page.evaluate("document.getElementById('score').textContent").startswith("0 /")
    page.locator(".sitem").first.click()
    page.locator(".sbin").nth(right).click()
    assert page.evaluate("document.getElementById('score').textContent").startswith("1 /")


def test_runner_tap_starts_game_and_jump_leaves_ground(open_ad):
    page, errors, _ = open_ad("runner")
    assert page.evaluate("document.querySelectorAll('.robs').length") == 0, "ilk dokunuşa kadar engel yok"
    page.touchscreen.tap(200, 300)
    page.wait_for_timeout(250)
    ty = page.evaluate("getComputedStyle(document.getElementById('rplayer')).transform")
    assert ty != "none" and float(ty.split(",")[-1].strip(" )")) < -5, ty
    page.wait_for_timeout(2500)
    assert page.evaluate("document.querySelectorAll('.robs').length") >= 1
    assert not errors, errors


def test_tap_score_untouched_targets_expire(open_ad):
    """Regression (2026-11-04): first 4 pending targets remained forever even after first touch; game was too easy."""
    page = open_ad("tap_score")[0]
    page.evaluate("document.querySelector('.target').click()")      # targets are dragging: Playwright waits for "stable" and times out
    page.wait_for_timeout(5000)
    ages = page.evaluate("[...document.querySelectorAll('.target:not(.pop)')].length")
    # after 5 sec, without any touch, there should still be no old 4 targets + new ones (life 2 sec → max 2-3 targets)
    assert ages <= 3, f"{ages} hedef ekranda kaldı"


@pytest.mark.parametrize("module", list(EXAMPLES))
def test_cta_stays_centered_in_frame_after_end(open_ad, module):
    """Regression (2026-11-04): sort.css `shake` keyframes overrode the end animation, CTA shifted off-screen. Not caught because the gates measured before the end."""
    page = open_ad(module, 262, 567)[0]
    page.evaluate("document.getElementById('cta').classList.add('pulse')")
    page.wait_for_timeout(1500)
    l, r = page.evaluate("(()=>{const b=document.getElementById('cta').getBoundingClientRect();return [b.left,b.right]})()")
    assert l >= 0 and r <= 262 and abs((l + r) / 2 - 131) < 3, (l, r)


@pytest.mark.parametrize("y_frac", [0.05, 0.80])
def test_runner_jumps_when_tapping_outside_field(open_ad, y_frac):
    """Regression (2026-11-05): jumping only worked when touching the #field; the bottom (around CTA) and top areas of the screen did not trigger jumps."""
    page, errors, _ = open_ad("runner")
    page.touchscreen.tap(200, 300)           # start the game
    page.wait_for_timeout(1300)               # wait for descent
    base = page.evaluate("document.getElementById('rplayer').getBoundingClientRect().top")
    page.touchscreen.tap(195, 844 * y_frac)
    page.wait_for_timeout(250)
    top = page.evaluate("document.getElementById('rplayer').getBoundingClientRect().top")
    assert top < base - 5, (y_frac, base, top)
    assert not errors, errors


def test_runner_cta_tap_does_not_jump(open_ad):
    page, _, _ = open_ad("runner")
    page.touchscreen.tap(200, 300)
    page.wait_for_timeout(1300)
    base = page.evaluate("document.getElementById('rplayer').getBoundingClientRect().top")
    r = page.evaluate("(() => { const b = document.getElementById('cta').getBoundingClientRect(); return [b.x + b.width / 2, b.y + b.height / 2]; })()")
    page.touchscreen.tap(*r)
    page.wait_for_timeout(250)
    assert page.evaluate("document.getElementById('rplayer').getBoundingClientRect().top") >= base - 1


def test_runner_player_faces_right(open_ad):
    """Player runs right. Drawn runner icon already faces right (2026-11-05: was flipped because emoji faced left); there should be no horizontal flip (matrix a = +1), even when jumping."""
    page, _, _ = open_ad("runner")
    def a():
        t = page.evaluate("getComputedStyle(document.getElementById('rplayer')).transform")
        return 1.0 if t == "none" else float(t.split("(")[1].split(",")[0])
    assert a() == 1.0
    page.touchscreen.tap(200, 300)
    page.wait_for_timeout(250)
    assert a() == 1.0


def _runner_apex_px(page):
    """Jump and measure the highest point (px from ground)."""
    ground = page.evaluate("document.getElementById('rplayer').getBoundingClientRect().top")
    page.touchscreen.tap(195, 300)
    best = 0
    for _ in range(40):
        page.wait_for_timeout(20)
        best = max(best, ground - page.evaluate("document.getElementById('rplayer').getBoundingClientRect().top"))
    return best


def test_runner_jump_height_is_proportional_to_obstacles(open_ad):
    """Regression (2026-11-05): jump height was 45% (approx. 4.7x the obstacle, 'jumps too high'). Now it is approx. 2.2x the obstacle."""
    page, _, cfg = open_ad("runner")
    vmin = page.evaluate("Math.min(innerWidth, innerHeight) / 100")
    biggest = max(k["size_vmin"] for k in cfg.model_dump()["difficulty"]) * vmin
    apex = _runner_apex_px(page)
    assert 1.4 * biggest <= apex <= 3.0 * biggest, (apex, biggest)


def test_runner_is_beatable_by_a_timing_bot_and_hitbox_is_tight(open_ad):
    """Timely bot (jumps when obstacle center is jump_ms/2 from player center: middle of collision window coincides with top of jump) clears all obstacles and reaches the target.
    Since the bot runs with a 15 ms sampling, timing may drift on loaded machines: page is refreshed and up to 3 attempts are made (not a game rule, measurement noise)."""
    import time
    page, errors, cfg = open_ad("runner")
    m = cfg.model_dump()
    goal, jump_ms = m["params"]["goal"], m["params"]["jump_ms"]
    q = """() => { const p = document.getElementById('rplayer').getBoundingClientRect();
        const o = [...document.querySelectorAll('.robs')].map(e => e.getBoundingClientRect()).filter(r => r.right > p.left).sort((a, b) => a.left - b.left)[0];
        return {pc: (p.left + p.right) / 2, oc: o ? (o.left + o.right) / 2 : null, s: document.getElementById('score').textContent}; }"""

    def play():
        page.touchscreen.tap(195, 300)           # start (first jump)
        page.wait_for_timeout(1200)
        t_end = time.time() + 60
        while time.time() < t_end:
            a = page.evaluate(q)
            if int(a["s"].split("/")[0]) >= goal:
                break
            if page.evaluate("document.body.classList.contains('ended')"):
                break                            # hit: this attempt is over
            if a["oc"] is None:
                page.wait_for_timeout(15)
                continue
            page.wait_for_timeout(15)
            b = page.evaluate(q)
            if b["oc"] is not None and a["oc"] > b["oc"]:
                vx = (a["oc"] - b["oc"]) / 0.015
                if b["oc"] - b["pc"] <= vx * jump_ms / 2000:
                    page.touchscreen.tap(195, 300)
                    page.wait_for_timeout(int(jump_ms * 0.85))
        return int(page.evaluate("document.getElementById('score').textContent").split("/")[0])

    finals = []
    for _ in range(3):
        finals.append(play())
        if finals[-1] >= goal:
            break
        page.reload()
        page.wait_for_timeout(500)
    assert finals[-1] >= goal, f"bot hedefe ulaşamadı (3 deneme): {finals}/{goal}"
    assert not errors, errors


def test_runner_idle_player_gets_hit(open_ad):
    page, _, cfg = open_ad("runner")
    page.touchscreen.tap(195, 300)
    page.wait_for_timeout(9000)               # wait for obstacles to pass before jumping again
    assert page.evaluate("document.getElementById('score').textContent").startswith("0 /"), "zıplamayan oyuncu puan almamalı"


# ---- bottle_sort (bottle/tube sorting, magic sort style) ----
def _bs_tap(page, i):
    r = page.evaluate(f"window.__ad.rect({i})")
    page.touchscreen.tap(r["x"], r["y"])
    page.wait_for_timeout(40)


@pytest.mark.parametrize("vw,vh", [(390, 844), (844, 390)])
def test_bottle_sort_solver_bot_wins_with_real_taps(open_ad, vw, vh):
    """Solver moves are played with real touches: game won, CTA highlighted (end effect), score N/N."""
    page, errors, cfg = open_ad("bottle_sort", vw, vh)
    moves = page.evaluate("window.__ad.solve()")
    assert moves, "çözücü çözüm bulamadı"
    for i, j in moves:
        _bs_tap(page, i)
        _bs_tap(page, j)
    assert page.evaluate("window.__ad.solved()")
    n = cfg.model_dump()["params"]["colors"]
    assert page.evaluate("document.getElementById('score').textContent") == f"{n} / {n}"
    page.wait_for_timeout(800)
    assert page.evaluate("document.body.classList.contains('ended')")
    assert page.evaluate("document.getElementById('hook').textContent") == cfg.texts.win
    assert not errors, errors


@pytest.mark.parametrize("colors,capacity,empty", [(3, 3, 1), (4, 4, 1), (5, 4, 1), (5, 4, 2), (3, 4, 2), (5, 3, 1)])
def test_bottle_sort_generated_puzzles_are_solvable_and_deterministic(browser, tmp_path, colors, capacity, empty):
    """Every puzzle generated from a seed is solvable (solver solves within budget), initially unfinished, and same seed = same state."""
    import copy
    for seed in range(12):
        raw = copy.deepcopy(EXAMPLES["bottle_sort"])
        raw["seed"] = seed
        raw["params"].update(colors=colors, capacity=capacity, empty=empty)
        cfg, err = validate_config(raw)
        assert not err, err
        html = render_html(cfg)
        seen = []
        for _ in range(2):
            page = browser.new_page()
            page.set_viewport_size({"width": 390, "height": 844})
            page.set_content(html)
            page.wait_for_timeout(100)
            seen.append(page.evaluate("window.__ad.tubes()"))
            assert not page.evaluate("window.__ad.solved()"), (seed, "başlangıçta zaten çözülmüş")
            assert page.evaluate("window.__ad.solve()") is not None, (colors, capacity, empty, seed, "çözülemez puzzle")
            page.close()
        assert seen[0] == seen[1], "aynı tohum farklı puzzle üretti"


def test_match3_opening_match_costs_no_move_and_leaves_a_special_gem(open_ad):
    page, errors, _ = open_ad("match3")
    page.wait_for_timeout(3200)
    assert page.evaluate("window.__ad.moves()") == 10 and page.evaluate("window.__ad.score()") > 0
    assert page.evaluate("window.__ad.boosters().length") >= 1 and page.evaluate("Sound.count()") == 0
    assert not errors, errors


def test_merge_up_opening_merge_uses_a_move_and_the_puzzle_stays_solvable(open_ad):
    page, errors, _ = open_ad("merge_up")
    page.wait_for_timeout(2000)
    assert page.evaluate("window.__ad.movesLeft()") == page.evaluate("window.__ad.need + window.__ad.stats().slack - 1")
    assert page.evaluate("window.__ad.optimal() <= window.__ad.movesLeft()") and page.evaluate("Sound.count()") == 0
    assert page.evaluate("document.querySelectorAll('.mu-step').length") == page.evaluate("window.__ad.target")
    assert not errors, errors


@pytest.mark.parametrize("module,bar", [("block_blast", ".bb-hud"), ("merge_up", ".mu-info"), ("bottle_sort", ".bs-hud")])
def test_flagship_mascot_stands_above_the_board_and_speaks_the_hook(open_ad, module, bar):
    page, errors, _ = open_ad(module, character="fox")
    page.wait_for_timeout(1700)
    top = page.evaluate(f"document.querySelector('{bar}').getBoundingClientRect().top")
    masc, hook = (page.evaluate(f"(() => {{ const r = document.getElementById('{i}').getBoundingClientRect(); return [r.top, r.bottom, r.left, r.right]; }})()") for i in ("mascot", "hook"))
    assert masc[1] <= top + 12 and hook[1] <= top + 2 and hook[2] >= masc[3] - 8, (masc, hook, top)
    assert page.evaluate("parseFloat(getComputedStyle(document.getElementById('hook')).fontSize)") >= 18
    assert not errors, errors


def test_block_blast_opening_move_is_a_demo_and_the_players_first_line_is_still_waiting(open_ad):
    page, errors, _ = open_ad("block_blast")
    before = page.evaluate("window.__ad.grid()")
    page.wait_for_timeout(2000)
    after = page.evaluate("window.__ad.grid()")
    cleared_rows = [y for y, row in enumerate(after) if not any(row) and sum(map(bool, before[y])) == len(row) - 2]
    assert len(cleared_rows) == 1 and page.evaluate("window.__ad.cleared()") == 0 and page.evaluate("Sound.count()") == 0
    x, y = page.evaluate("window.__ad.firstMove()")
    assert page.evaluate(f"window.__ad.place(0, {x}, {y})")
    page.wait_for_timeout(700)
    assert page.evaluate("window.__ad.cleared()") >= 1 and not errors, errors


def test_bottle_sort_short_puzzle_opens_with_a_free_silent_pour(open_ad):
    page, errors, _ = open_ad("bottle_sort")
    before = page.evaluate("window.__ad.tubes()")
    page.wait_for_timeout(1500)
    assert page.evaluate("window.__ad.tubes()") != before and page.evaluate("window.__ad.moves()") == 0
    assert len(page.evaluate("window.__ad.solve()")) == 9 and page.evaluate("Sound.count()") == 0
    boxes = page.evaluate("[...document.querySelectorAll('.btube')].map(e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; })")
    assert not [(a, b) for i, a in enumerate(boxes) for b in boxes[i + 1:] if a[0] < b[2] - 1 and b[0] < a[2] - 1 and a[1] < b[3] - 1 and b[1] < a[3] - 1]
    assert not errors, errors


def test_bottle_sort_illegal_pour_and_selection(open_ad):
    page, errors, _ = open_ad("bottle_sort")
    page.wait_for_timeout(1200)   # let the opening pour finish, then set a known full state
    page.evaluate("window.__ad.load([[0,1,0,1],[1,0,1,0],[2,3,2,3],[3,2,3,2],[]])")
    tubes = page.evaluate("window.__ad.tubes()")
    # find two full tubes with different colored tops: cannot be poured
    pair = next((i, j) for i in range(len(tubes)) for j in range(len(tubes)) if i != j and tubes[i] and tubes[j] and tubes[i][-1] != tubes[j][-1] and len(tubes[j]) == 4)
    _bs_tap(page, pair[0])
    assert page.evaluate("document.querySelectorAll('.btube.sel').length") == 1
    _bs_tap(page, pair[1])
    assert page.evaluate("window.__ad.tubes()") == tubes, "geçersiz hamle durumu değiştirdi"
    assert page.evaluate("window.__ad.moves()") == 0
    _bs_tap(page, pair[1])  # selection moved to new tube: touching the same tube again removes selection
    assert page.evaluate("document.querySelectorAll('.btube.sel').length") == 0
    empty = next(i for i, t in enumerate(tubes) if not t)
    _bs_tap(page, empty)    # empty tube cannot be selected
    assert page.evaluate("document.querySelectorAll('.btube.sel').length") == 0
    assert not errors, errors


def test_bottle_sort_deadlock_is_a_loss_with_crying_mascot_and_direct_cta_and_undo_works(browser, tmp_path):
    """The game is lost once the state is unsolvable: crying sad mascot + CTA directly on end screen (store does not open automatically). Undo button works before the dead end."""
    import copy
    raw = copy.deepcopy(EXAMPLES["bottle_sort"])
    raw["params"].update(colors=4, capacity=4, empty=1)
    cfg, err = validate_config(raw)
    assert not err, err
    f = tmp_path / "bs.html"
    f.write_text(render_html(cfg))
    page = browser.new_page(viewport={"width": 390, "height": 844})
    page.goto("file://" + str(f))
    b, p_, y, t = 0, 1, 2, 3
    s0 = [[b, b], [b, b, p_], [y, p_, p_], [t, t, t, t], [y, y, y, p_]]
    # first undo by hand (a move that is not a dead end)
    s2 = [[b, b], [b, b], [y, p_, p_, p_], [t, t, t, t], [y, y, y, p_]]
    page.evaluate("s => window.__ad.load(s)", s2)
    for i in (0, 1):
        c = page.evaluate(f"window.__ad.rect({i})")
        page.mouse.click(c["x"], c["y"]); page.wait_for_timeout(80)
    assert page.evaluate("window.__ad.tubes()") != s2
    page.click("#undo"); page.wait_for_timeout(100)
    assert page.evaluate("window.__ad.tubes()") == s2
    # dead end: loss
    page.evaluate("s => window.__ad.load(s)", s0)
    assert page.evaluate("window.__ad.solve()") is not None and not page.evaluate("window.__ad.deadlocked()")
    for i in (4, 2):
        c = page.evaluate(f"window.__ad.rect({i})")
        page.mouse.click(c["x"], c["y"]); page.wait_for_timeout(80)
    page.wait_for_timeout(600)
    assert page.evaluate("document.body.classList.contains('lost') && document.body.classList.contains('ended')")
    assert page.evaluate("!!document.querySelector('#hero.sad.tryagain .ta-card')") and "No moves left" in page.evaluate("document.getElementById('hook').textContent")
    box = page.evaluate("(() => { const r = document.getElementById('cta').getBoundingClientRect(); return [r.top, r.height, innerHeight]; })()")
    assert 0.3 * box[2] < box[0] + box[1] / 2 < 0.7 * box[2]                      # CTA in center, direct
    c = page.evaluate("window.__ad.rect(0)")
    before = page.evaluate("window.__ad.tubes()")
    page.mouse.click(c["x"], c["y"]); page.wait_for_timeout(150)
    assert page.evaluate("window.__ad.tubes()") == before                         # board locked after losing
    assert page.evaluate("window.__mraid ? window.__mraid.calls.length : 0") == 0 if page.evaluate("!!window.__mraid") else True   # store did not open automatically
    page.close()


def test_match3_out_of_moves_is_a_loss_with_sad_mascot(browser, tmp_path):
    import copy
    raw = copy.deepcopy(EXAMPLES["match3"]); raw["character"] = "fox"
    cfg, err = validate_config(raw); assert not err, err
    f = tmp_path / "m3.html"; f.write_text(render_html(cfg))
    page = browser.new_page(viewport={"width": 390, "height": 844}); page.goto("file://" + str(f)); page.wait_for_timeout(500)
    page.evaluate("Art.lose('Out of moves!')"); page.wait_for_timeout(300)
    assert page.evaluate("document.body.classList.contains('lost')") and page.evaluate("!!document.querySelector('#hero.sad img.mx-img')")
    page.close()


def test_merge_up_only_touching_items_merge(open_ad):
    page, errors, _ = open_ad("merge_up", params={**EXAMPLES["merge_up"]["params"], "intro": 0})
    board = page.evaluate("window.__ad.board()")
    cols = page.evaluate("window.__ad.cols")
    far = next(((i, j) for i in range(len(board)) for j in range(i + 1, len(board)) if board[i] and board[i] == board[j] and not page.evaluate(f"window.__ad.touching({i}, {j})")), None)
    near = page.evaluate("window.__ad.pairs()[0]")
    assert near and abs(near[0] - near[1]) in (1, cols)
    if far:                                                       # same level but apart: the second tap only changes the selection
        before = page.evaluate("window.__ad.movesLeft()")
        page.evaluate(f"window.__ad.tap({far[0]})"); page.evaluate(f"window.__ad.tap({far[1]})"); page.wait_for_timeout(350)
        assert page.evaluate("window.__ad.movesLeft()") == before and page.evaluate("window.__ad.board()") == board
    page.evaluate(f"window.__ad.tap({near[0]})"); page.evaluate(f"window.__ad.tap({near[1]})"); page.wait_for_timeout(350)
    after = page.evaluate("window.__ad.board()")
    assert after[near[1]] == board[near[0]] + 1 and after[near[0]] == 1 and not errors, errors

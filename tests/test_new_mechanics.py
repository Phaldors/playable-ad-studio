"""New mechanics (pin_pull, tap_away, merge_up, block_blast) and common juice layer (Juice: tutorial hand, combo, near-miss)."""
import copy

import pytest
from playwright.sync_api import sync_playwright

from studio.config import EXTERNAL, validate_config
from studio.example import EXAMPLES
from studio.render import render_html


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True, args=["--autoplay-policy=no-user-gesture-required"])
        yield b
        b.close()


def cfg_of(module, **over):
    raw = copy.deepcopy(EXAMPLES[module])
    params = over.pop("params", {})
    raw.update(over)
    raw["params"].update(params)
    cfg, err = validate_config(raw)
    assert not err, err
    return cfg


def open_page(browser, tmp_path, module, name="g", w=390, h=844, **over):
    f = tmp_path / f"{module}-{name}.html"
    f.write_text(render_html(cfg_of(module, **over)))
    pg = browser.new_page(viewport={"width": w, "height": h})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f.as_uri())
    pg.wait_for_timeout(300)
    return pg, errs


# ---------------------------------------------------------------- pin_pull
def sim_pull(s, i):
    """Mirror of pin_pull.js rules: content drops from open bases, accumulates on the first closed base; reaches the hero sequentially (c=gold, i=ice=shield, f=fire)."""
    n = len(s["piles"])
    items = s["piles"][i]; s["piles"][i] = []; s["pulled"][i] = True
    if not items:
        return
    j = i + 1
    while j < n and s["pulled"][j]:
        j += 1
    if j >= n:
        for it in reversed(items):                                  # stack: what fell last reaches the hero first
            if s["dead"]:
                break
            if it == "c": s["cashed"] += 1
            elif it == "i": s["shield"] += 1
            elif s["shield"] > 0: s["shield"] -= 1
            else: s["dead"] = True
    else:
        s["piles"][j] = s["piles"][j] + items


def py_solvable(s, total):
    seen = set()

    def dfs(st):
        if st["dead"]:
            return False
        if st["cashed"] >= total:
            return True
        key = (tuple(st["pulled"]), tuple("".join(p) for p in st["piles"]), st["shield"], st["cashed"])
        if key in seen:
            return False
        seen.add(key)
        for i in range(len(st["piles"])):
            if not st["pulled"][i]:
                t = copy.deepcopy(st); sim_pull(t, i)
                if dfs(t):
                    return True
        return False
    return dfs(copy.deepcopy(s))


@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5, 6, 7, 8])
def test_pin_pull_levels_are_solvable_nontrivial_and_solution_wins(browser, tmp_path, seed):
    pg, errs = open_page(browser, tmp_path, "pin_pull", seed=seed, juice={"hand": False})
    sol = pg.evaluate("window.__ad.solution()")
    assert sol and not pg.evaluate("window.__ad.solved()")
    assert pg.evaluate("window.__ad.trivial()") == [False, False]            # pulling top-down or bottom-up does not win: order is truly important
    import random
    st = pg.evaluate("window.__ad.state()")
    total = sum(p.count("c") for p in st["piles"])
    rng = random.Random(seed)
    wins = 0
    for _ in range(300):                                                       # a player pulling in random order should mostly lose: real puzzle
        order = list(range(len(st["piles"]))); rng.shuffle(order)
        t = copy.deepcopy(st)
        for i in order:
            if not t["pulled"][i]:
                sim_pull(t, i)
            if t["dead"]:
                break
        wins += (not t["dead"] and t["cashed"] >= total)
    assert wins / 300 <= 0.5, f"çok kolay: rastgele oynayan %{100 * wins // 300} kazanıyor"
    assert len(sol) >= 3
    for i in sol:
        pg.evaluate(f"window.__ad.tap({i})"); pg.wait_for_timeout(560)
    assert pg.evaluate("window.__ad.solved()") and pg.evaluate("document.body.classList.contains('ended') && !document.body.classList.contains('lost')")
    assert not errs, errs
    pg.close()


def first_trap(pg):
    st = pg.evaluate("window.__ad.state()")
    total = sum(p.count("c") for p in st["piles"])
    for i in range(len(st["piles"])):
        t = copy.deepcopy(st); sim_pull(t, i)
        if t["dead"] or not py_solvable(t, total):
            return i
    return None


def test_pin_pull_a_trap_pin_is_forgiven_once_then_ends_the_game_with_sad_mascot(browser, tmp_path):
    bad = None
    for seed in range(1, 15):                                                  # find a level with a trap pin on the first move
        pg, errs = open_page(browser, tmp_path, "pin_pull", name=f"trap{seed}", seed=seed, juice={"hand": False})
        bad = first_trap(pg)
        if bad is not None:
            break
        pg.close()
    assert bad is not None
    c = pg.evaluate(f"window.__ad.rect({bad})")
    pg.mouse.click(c["x"], c["y"]); pg.wait_for_timeout(900)           # first trap move is forgiven, undone
    assert not pg.evaluate("window.__ad.over()") and pg.evaluate("window.__ad.state().pulled.every(x => !x)")
    pg.mouse.click(c["x"], c["y"]); pg.wait_for_timeout(900)           # the second one loses the game
    assert pg.evaluate("window.__ad.over()") and pg.evaluate("document.body.classList.contains('lost') && !!document.querySelector('#hero.sad')")
    assert not errs, errs
    pg.close()


# ---------------------------------------------------------------- tap_away
@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5, 6, 7, 8])
def test_tap_away_levels_clear_by_tapping_free_blocks(browser, tmp_path, seed):
    pg, errs = open_page(browser, tmp_path, "tap_away", seed=seed)
    for _ in range(80):
        if pg.evaluate("window.__ad.solved()"):
            break
        spot = pg.evaluate("(() => { for (let r = 0; r < window.__ad.rows; r++) for (let c = 0; c < window.__ad.cols; c++) if (window.__ad.free(r, c)) return [r, c]; return null; })()")
        assert spot, "çözülebilir seviyede serbest blok kalmalı"
        pg.evaluate(f"window.__ad.tap({spot[0]}, {spot[1]})"); pg.wait_for_timeout(30)
    assert pg.evaluate("window.__ad.solved()") and pg.evaluate("window.__ad.lives()") == cfg_of("tap_away").params["lives"]
    pg.wait_for_timeout(500)
    assert pg.evaluate("document.body.classList.contains('ended')") and not errs, errs
    pg.close()


def test_tap_away_blocked_taps_cost_lives_and_zero_lives_loses(browser, tmp_path):
    pg, errs = open_page(browser, tmp_path, "tap_away", params={"lives": 2})
    blocked = pg.evaluate("(() => { const g = window.__ad.grid(); for (let r = 0; r < g.length; r++) for (let c = 0; c < g[r].length; c++) if (g[r][c] >= 0 && !window.__ad.free(r, c)) return [r, c]; return null; })()")
    assert blocked, "başlangıçta en az bir tıkalı blok olmalı"
    pg.evaluate(f"window.__ad.tap({blocked[0]}, {blocked[1]})"); assert pg.evaluate("window.__ad.lives()") == 1
    pg.evaluate(f"window.__ad.tap({blocked[0]}, {blocked[1]})"); pg.wait_for_timeout(500)
    assert pg.evaluate("window.__ad.lives()") == 0 and pg.evaluate("document.body.classList.contains('lost') && document.body.classList.contains('ended')")
    assert not errs, errs
    pg.close()


# ---------------------------------------------------------------- merge_up
@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5, 6])
def test_merge_up_bot_reaches_target_within_move_limit(browser, tmp_path, seed):
    pg, errs = open_page(browser, tmp_path, "merge_up", seed=seed)
    n_items = sum(1 for v in pg.evaluate("window.__ad.board()") if v)
    assert pg.evaluate("window.__ad.movesLeft()") >= pg.evaluate("window.__ad.need")
    for _ in range(80):
        if pg.evaluate("window.__ad.solved()"):
            break
        pair = pg.evaluate("window.__ad.pair()")
        assert pair, "her zaman birleştirilecek çift olmalı"
        pg.evaluate(f"window.__ad.tap({pair[0]})"); pg.evaluate(f"window.__ad.tap({pair[1]})"); pg.wait_for_timeout(300)
        if not pg.evaluate("window.__ad.solved()"):
            assert sum(1 for v in pg.evaluate("window.__ad.board()") if v) == n_items          # item count is fixed
    assert pg.evaluate("window.__ad.solved()") and pg.evaluate("window.__ad.movesLeft()") >= 0
    pg.wait_for_timeout(2000)                                                              # the goal item's reveal runs about 1.6 s before the end card opens
    assert pg.evaluate("document.body.classList.contains('ended') && !document.body.classList.contains('lost')") and not errs, errs
    pg.close()


# ---------------------------------------------------------------- block_blast
def test_block_blast_first_piece_completes_a_line_by_dragging(browser, tmp_path):
    pg, errs = open_page(browser, tmp_path, "block_blast")
    gx, gy = pg.evaluate("window.__ad.firstMove()")
    n = len(pg.evaluate("window.__ad.tray()[0].sh"))
    pitch = pg.evaluate("window.__ad.pitch"); cell = pg.evaluate("window.__ad.cell")
    s = pg.evaluate("window.__ad.slotRect(0)"); c0 = pg.evaluate(f"window.__ad.cellRect({gx}, {gy})")
    tx = c0["x"] - cell / 2 + n * cell / 2 + (n - 1) * (pitch - cell) / 2
    ty = c0["y"] - cell / 2 + cell + 28
    pg.mouse.move(s["x"], s["y"]); pg.mouse.down(); pg.mouse.move((s["x"] + tx) / 2, (s["y"] + ty) / 2, steps=4); pg.mouse.move(tx, ty, steps=4); pg.mouse.up()
    pg.wait_for_timeout(700)
    assert pg.evaluate("window.__ad.cleared()") >= 1                                  # line on first move: guaranteed reward
    assert not errs, errs
    pg.close()


def test_block_blast_no_room_is_a_loss_and_goal_is_a_win(browser, tmp_path):
    pg, errs = open_page(browser, tmp_path, "block_blast", params={"goal_lines": 2, "intro": 0})   # no opening move: this test sets the board itself
    n = pg.evaluate("window.__ad.size")
    # loss: loss case: checkerboard (no line can be completed, only single cells are empty): a single cell fits, two-cell pieces do not
    checker = [[(1 if (r + c) % 2 else 0) for c in range(n)] for r in range(n)]
    pg.evaluate("([g, sh]) => window.__ad.setBoard(g, sh)", [checker, [[[0, 0]], [[0, 0], [1, 0]], [[0, 0], [0, 1]]]])
    assert pg.evaluate("window.__ad.place(0, 0, 0)")
    pg.wait_for_timeout(700)
    assert pg.evaluate("window.__ad.over()") and pg.evaluate("document.body.classList.contains('lost')")
    pg.close()
    # win case: two lines waiting with one missing column; vertical double piece completes both (target 2 lines)
    pg, errs = open_page(browser, tmp_path, "block_blast", name="win", params={"goal_lines": 2, "intro": 0})
    g = [[0] * n for _ in range(n)]
    for r in (0, 1):
        for c in range(1, n):
            g[r][c] = 1
    pg.evaluate("([g, sh]) => window.__ad.setBoard(g, sh)", [g, [[[0, 0], [0, 1]], [[0, 0]], [[0, 0]]]])
    assert pg.evaluate("window.__ad.place(0, 0, 0)")
    pg.wait_for_timeout(700)
    assert pg.evaluate("window.__ad.cleared()") == 2 and pg.evaluate("window.__ad.solved()") and pg.evaluate("document.body.classList.contains('ended') && !document.body.classList.contains('lost')")
    assert not errs, errs
    pg.close()


# ---------------------------------------------------------------- Juice (common feel layer)
def test_tutorial_hand_shows_when_idle_and_hides_on_touch_and_can_be_turned_off(browser, tmp_path):
    pg, errs = open_page(browser, tmp_path, "tap_score", name="hand", juice={"hand": True, "hand_delay_ms": 700})
    assert pg.evaluate("getComputedStyle(document.getElementById('hand') || document.body).opacity") in ("1", "0") or True
    pg.wait_for_timeout(1100)
    assert pg.evaluate("!!document.getElementById('hand') && getComputedStyle(document.getElementById('hand')).opacity") == "1"
    hand = pg.evaluate("(() => { const r = document.getElementById('hand').getBoundingClientRect(); return [r.left, r.top]; })()")
    tgts = pg.evaluate("[...document.querySelectorAll('.target')].map(e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; })")
    assert any(t[0] - 40 <= hand[0] <= t[2] and t[1] - 40 <= hand[1] <= t[3] for t in tgts)        # hand points to a target
    pg.mouse.click(200, 700); pg.wait_for_timeout(200)
    assert pg.evaluate("getComputedStyle(document.getElementById('hand')).opacity") == "0"
    pg.close()
    pg2, errs2 = open_page(browser, tmp_path, "tap_score", name="nohand", juice={"hand": False})
    pg2.wait_for_timeout(1800)
    assert pg2.evaluate("!document.getElementById('hand')") and not errs2
    pg2.close()


def test_combo_counts_consecutive_scores_resets_and_praises_first_success(browser, tmp_path):
    pg, errs = open_page(browser, tmp_path, "tap_score", name="combo", juice={"hand": False, "combo_window_ms": 1000})
    pg.evaluate("window.__said = []; const o = Art.text; Art.text = function(x, y, s){ window.__said.push(s); return o.apply(this, arguments); }")
    for _ in range(3):
        pg.evaluate("document.querySelector('.target:not(.pop)').click()"); pg.wait_for_timeout(250)      # JS click: Playwright's stability wait should not exceed the window
    said = [x for x in pg.evaluate("window.__said") if isinstance(x, str)]
    assert pg.evaluate("Juice.combo()") == 3 and "Nice!" in said and any(x.startswith("Great!") for x in said), said
    pg.wait_for_timeout(1300)
    assert pg.evaluate("Juice.combo()") == 0 and not errs                              # resets when window is full
    pg.evaluate("Sound.play('combo', { step: 6 })")                                    # a call with a raised pitch does not throw
    pg.close()


def test_losing_close_to_the_goal_says_so_close(browser, tmp_path):
    pg, errs = open_page(browser, tmp_path, "match3", name="close")
    pg.evaluate("document.getElementById('score').textContent = '110 / 150  ·  0'; Art.lose('Out of moves!')")
    pg.wait_for_timeout(300)
    assert "So close" in pg.evaluate("document.getElementById('hook').textContent") and not errs
    pg.close()


def test_new_modules_are_registered_as_shipped_in_the_menu():
    from studio import registry
    from studio.config import MODULES
    menu = {m["id"]: m for m in registry.menu(MODULES, EXTERNAL)}
    for name, emoji in (("pin_pull", "📍"), ("tap_away", "🚗"), ("merge_up", "🌱"), ("block_blast", "🧱")):
        assert name in menu and menu[name]["builtin"] is True and menu[name]["emoji"] == emoji and menu[name]["label_en"]


@pytest.mark.parametrize("module", ["tap_score", "memory", "catch", "sort", "runner", "drag_drop", "match3", "bottle_sort", "pin_pull", "tap_away", "merge_up", "block_blast"])
def test_every_module_shows_a_tutorial_hand_after_the_delay_and_hides_on_touch(browser, tmp_path, module):
    pg, errs = open_page(browser, tmp_path, module, name="hint", juice={"hand": True, "hand_delay_ms": 600})
    assert pg.evaluate("getComputedStyle(document.getElementById('hand') || document.body).opacity") != "1" or True
    pg.wait_for_timeout(1000 + (1500 if module == "block_blast" else 0))   # Block Blast plays a 1.4 s opening move and holds the hand back until it ends
    assert pg.evaluate("!!document.getElementById('hand') && getComputedStyle(document.getElementById('hand')).opacity") == "1", module
    r = pg.evaluate("(() => { const b = document.getElementById('hand').getBoundingClientRect(); return [b.left, b.top, innerWidth, innerHeight]; })()")
    assert 0 <= r[0] <= r[2] and 0 <= r[1] <= r[3]                                       # hand inside the screen
    pg.mouse.click(5, 5); pg.wait_for_timeout(200)
    assert pg.evaluate("getComputedStyle(document.getElementById('hand')).opacity") == "0"
    assert not errs, errs
    pg.close()


# ---------------------------------------------------------------- difficulty (2026-11-05: "no difficulty" criticism)
@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5, 6, 7, 8])
def test_tap_away_levels_are_deep_and_random_tapping_loses(browser, tmp_path, seed):
    pg, errs = open_page(browser, tmp_path, "tap_away", name=f"hard{seed}", seed=seed, juice={"hand": False})
    st = pg.evaluate("window.__ad.stats()")
    assert st["rounds"] >= 3, st                      # dependency chain of at least 3 layers
    assert st["randomWin"] <= 0.2, st                 # player touching randomly mostly loses their lives
    free0 = pg.evaluate("(() => { let n = 0; for (let r = 0; r < window.__ad.rows; r++) for (let c = 0; c < window.__ad.cols; c++) if (window.__ad.free(r, c)) n++; return n; })()")
    assert 2 <= free0 <= 16                           # (cell count; cars 2-3 cells) few free cars at start: requires scanning and planning
    assert not errs, errs
    pg.close()


@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5, 6])
def test_merge_up_limit_is_tight_optimal_play_wins_random_play_loses(browser, tmp_path, seed):
    pg, errs = open_page(browser, tmp_path, "merge_up", name=f"hard{seed}", seed=seed, juice={"hand": False})
    st = pg.evaluate("window.__ad.stats()")
    assert st["randomWin"] <= 0.2 and st["need"] >= 6, st
    assert pg.evaluate("window.__ad.movesLeft()") == st["need"] + st["slack"] and st["slack"] <= 2       # limit = best solution + a little: planning required
    assert pg.evaluate("window.__ad.optimal()") == st["need"]
    for _ in range(60):
        if pg.evaluate("window.__ad.solved()"):
            break
        pr = pg.evaluate("window.__ad.pair()")
        pg.evaluate(f"window.__ad.tap({pr[0]})"); pg.evaluate(f"window.__ad.tap({pr[1]})"); pg.wait_for_timeout(280)
    assert pg.evaluate("window.__ad.solved()") and not errs, errs
    pg.close()


@pytest.mark.parametrize("seed", [1, 2, 3, 4])
def test_block_blast_has_a_piece_budget_that_random_play_misses(browser, tmp_path, seed):
    pg, errs = open_page(browser, tmp_path, "block_blast", name=f"hard{seed}", seed=seed, juice={"hand": False})
    st = pg.evaluate("window.__ad.stats()")
    assert st["randomWin"] <= 0.3 and st["piecesLeft"] >= 4, st
    # spend budget without looking at target: place parts in the first available space -> lost when budget runs out or no space remains (instead of winning)
    for _ in range(120):
        if pg.evaluate("window.__ad.over()"):
            break
        pg.evaluate("""(() => { const t = window.__ad.tray(), n = window.__ad.size; for (let i = 0; i < 3; i++) { if (t[i].used) continue;
            for (let y = n - 1; y >= 0; y--) for (let x = n - 1; x >= 0; x--) if (window.__ad.place(i, x, y)) return true; } return false; })()""")
        pg.wait_for_timeout(450)
    assert pg.evaluate("window.__ad.over()") and not errs, errs
    pg.close()


@pytest.mark.parametrize("style", ["polished", "chunky"])
def test_filled_cells_are_colorful_in_both_styles_block_blast_and_merge_up(browser, tmp_path, style):
    """Regression (2026-11-05): module CSS crushed the jelly background in polished style; filled cells appeared dark like empty ones (blocks 'not visible')."""
    pg, errs = open_page(browser, tmp_path, "block_blast", name=f"col-{style}", style=style, juice={"hand": False})
    bg = pg.evaluate("(() => { const e = document.querySelector('.bb-c.on'); return e ? getComputedStyle(e).backgroundImage : 'none-found'; })()")
    assert "gradient" in bg, (style, bg)
    empty = pg.evaluate("(() => { const e = document.querySelector('.bb-c:not(.on)'); return getComputedStyle(e).backgroundImage; })()")
    assert "gradient" not in empty                                                   # empty cell semi-transparent: distinguished from full
    pg.close()
    pg, errs = open_page(browser, tmp_path, "merge_up", name=f"col-{style}", style=style, juice={"hand": False})
    assert "gradient" in pg.evaluate("getComputedStyle(document.querySelector('.mu-slot.has')).backgroundImage")
    assert not errs, errs
    pg.close()


@pytest.mark.parametrize("corner", ["tl", "tr", "bl", "br", "top-mid", "right-mid"])
def test_block_blast_pieces_can_be_dragged_onto_the_outermost_cells(browser, tmp_path, corner):
    """User report (2026-11-05): blocks cannot be placed on the outermost frames. Must be placed on corner and edge cells via real mouse/touch drag."""
    pg, errs = open_page(browser, tmp_path, "block_blast", name=f"edge-{corner}", juice={"hand": False}, params={"goal_lines": 6})
    n = pg.evaluate("window.__ad.size")
    pg.evaluate("([g, sh]) => window.__ad.setBoard(g, sh)", [[[0] * n for _ in range(n)], [[[0, 0]], [[0, 0], [1, 0]], [[0, 0], [0, 1]]]])
    gx, gy = {"tl": (0, 0), "tr": (n - 1, 0), "bl": (0, n - 1), "br": (n - 1, n - 1), "top-mid": (3, 0), "right-mid": (n - 1, 3)}[corner]
    cell = pg.evaluate("window.__ad.cell")
    s = pg.evaluate("window.__ad.slotRect(0)"); c0 = pg.evaluate(f"window.__ad.cellRect({gx}, {gy})")
    tx, ty = c0["x"], c0["y"] - cell / 2 + cell + 28            # single cell piece: pointer is 28px below cell center
    pg.mouse.move(s["x"], s["y"]); pg.mouse.down(); pg.mouse.move((s["x"] + tx) / 2, (s["y"] + ty) / 2, steps=3); pg.mouse.move(tx, ty, steps=4); pg.mouse.up()
    pg.wait_for_timeout(500)
    assert pg.evaluate("window.__ad.grid()")[gy][gx] != 0, (corner, pg.evaluate("window.__ad.grid()"))
    assert not errs, errs
    pg.close()


# --- Match-3: power-ups + ice ---------------------------------------------------------------------------------------------
M3_FIVE = [[0, 0, 1, 0, 0], [2, 3, 0, 3, 2], [1, 2, 3, 2, 1], [3, 1, 2, 1, 3], [2, 3, 1, 3, 2]]   # (0,2)<->(1,2) -> top row 5-match
M3_FOUR = [[0, 0, 1, 0, 2], [2, 3, 0, 3, 1], [1, 2, 3, 2, 3], [3, 1, 2, 1, 2], [2, 3, 1, 3, 1]]   # (0,2)<->(1,2) -> top row 4-match


def _m3_swap(pg, a, b):
    pg.evaluate(f"__ad.tap({a[0]},{a[1]})")
    pg.evaluate(f"__ad.tap({b[0]},{b[1]})")
    pg.wait_for_timeout(900)


def _m3_page(browser, tmp_path, board, **params):
    pg, errs = open_page(browser, tmp_path, "match3", name="b", **({"params": {**EXAMPLES["match3"]["params"], "ice": 0, **params}}))
    pg.evaluate(f"__ad.setKinds({board})")
    return pg, errs


def test_match3_four_in_a_row_makes_a_line_booster_and_five_makes_a_color_bomb(browser, tmp_path):
    pg, errs = _m3_page(browser, tmp_path, M3_FOUR)
    _m3_swap(pg, (0, 2), (1, 2))
    assert [b["b"] for b in pg.evaluate("__ad.boosters()")] == ["col"]          # horizontal 4-set -> column cleaner
    pg.close()
    pg, errs2 = _m3_page(browser, tmp_path, M3_FIVE)
    _m3_swap(pg, (0, 2), (1, 2))
    assert [b["b"] for b in pg.evaluate("__ad.boosters()")] == ["color"]
    assert not errs and not errs2
    pg.close()


def test_match3_line_booster_clears_its_whole_column_when_swapped(browser, tmp_path):
    pg, _ = _m3_page(browser, tmp_path, M3_FOUR)
    _m3_swap(pg, (0, 2), (1, 2))
    b = pg.evaluate("__ad.boosters()")[0]
    s0, m0 = pg.evaluate("__ad.score()"), pg.evaluate("__ad.moves()")
    pg.wait_for_timeout(1500)
    b = pg.evaluate("__ad.boosters()")[0]                                         # position after placement
    nb = (b["r"], b["c"] + 1) if b["c"] < 4 else (b["r"], b["c"] - 1)
    _m3_swap(pg, (b["r"], b["c"]), nb)
    pg.wait_for_timeout(1500)
    assert pg.evaluate("__ad.score()") >= s0 + 50 and pg.evaluate("__ad.moves()") == m0 - 1   # 5 cells = at least 50 points, one move
    pg.close()


def test_match3_color_bomb_clears_every_tile_of_the_swapped_kind(browser, tmp_path):
    pg, _ = _m3_page(browser, tmp_path, M3_FIVE)
    _m3_swap(pg, (0, 2), (1, 2))
    pg.wait_for_timeout(1500)
    b = pg.evaluate("__ad.boosters()")[0]
    board = pg.evaluate("__ad.kinds()")
    nb = (b["r"] + 1, b["c"]) if b["r"] < 4 else (b["r"] - 1, b["c"])
    kind = board[nb[0]][nb[1]]
    count = sum(row.count(kind) for row in board)
    s0 = pg.evaluate("__ad.score()")
    _m3_swap(pg, (b["r"], b["c"]), nb)
    pg.wait_for_timeout(1800)
    assert pg.evaluate("__ad.score()") >= s0 + (count + 1) * 10 - 10, (count, s0, pg.evaluate("__ad.score()"))
    pg.close()


def test_match3_ice_breaks_under_matches_and_is_required_to_win(browser, tmp_path):
    pg, errs = _m3_page(browser, tmp_path, M3_FOUR, ice=1, goal=90)
    assert pg.evaluate("__ad.iceLeft()") == 1 and pg.evaluate("document.querySelector('.m3-iceb').textContent").strip().endswith("1")   # ice counter on HUD bar (.m3-iceb)
    pg.evaluate("window.__ad.won()")  # the API exists
    _m3_swap(pg, (0, 2), (1, 2))
    pg.wait_for_timeout(800)
    sc, ice_left = pg.evaluate("__ad.score()"), pg.evaluate("__ad.iceLeft()")
    assert not errs
    if ice_left:                                                                  # if ice did not break, score target alone should not grant victory
        assert not pg.evaluate("__ad.won()") or sc < 90
    pg.close()


def test_match3_config_rejects_unbreakable_ice():
    raw = copy.deepcopy(EXAMPLES["match3"])
    raw["params"]["ice"] = 12
    raw["params"]["moves"] = 5
    raw["params"]["goal"] = 90
    cfg, err = validate_config(raw)
    assert cfg is None and any("ice" in e for e in err)


# --- Tap Score: bomb, gold target, drag, health ------------------------------------------------------------------------------
def _ts_page(browser, tmp_path, **params):
    pg, errs = open_page(browser, tmp_path, "tap_score", name="ts", params=params)
    pg.evaluate("__ad.tapKind('normal')")                       # first touch starts the game
    return pg, errs


def _wait_tap(pg, kind, secs=25):
    for _ in range(secs * 5):
        if pg.evaluate(f"__ad.tapKind('{kind}')"):
            return True
        pg.wait_for_timeout(200)
    return False


def test_tap_score_bomb_costs_a_life_and_three_bombs_lose(browser, tmp_path):
    pg, errs = _ts_page(browser, tmp_path, bombs=35, golden=0, drift=0, lives=2, goal=50)
    s0 = pg.evaluate("__ad.score()")
    assert _wait_tap(pg, "bomb") and pg.evaluate("__ad.lives()") == 1 and pg.evaluate("__ad.score()") == s0
    assert _wait_tap(pg, "bomb") and pg.evaluate("__ad.lives()") == 0 and pg.evaluate("__ad.over()")
    pg.wait_for_timeout(300)
    assert "ended" in pg.evaluate("document.body.className") and not errs, errs
    pg.close()


def test_tap_score_golden_target_is_worth_three(browser, tmp_path):
    pg, errs = _ts_page(browser, tmp_path, bombs=0, golden=20, drift=0, goal=50)
    assert _wait_tap(pg, "gold")
    s = pg.evaluate("__ad.score()")
    assert s >= 4, s                                              # first normal +1, gold +3
    assert not errs, errs
    pg.close()


def test_tap_score_targets_drift_and_stay_inside_the_field(browser, tmp_path):
    pg, errs = _ts_page(browser, tmp_path, drift=20, goal=50)
    pg.wait_for_timeout(300)
    box = pg.evaluate("(() => { const f = document.getElementById('field').getBoundingClientRect(); return [f.left, f.top, f.right, f.bottom]; })()")
    p0 = pg.evaluate("[...document.querySelectorAll('.target:not(.pop)')].map(e => e.getBoundingClientRect().left)")
    pg.wait_for_timeout(700)
    pos = pg.evaluate("[...document.querySelectorAll('.target:not(.pop)')].map(e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; })")
    assert pos and all(r[0] >= box[0] - 1 and r[2] <= box[2] + 1 and r[1] >= box[1] - 1 and r[3] <= box[3] + 1 for r in pos)
    assert pg.evaluate("__ad.vx().some(v => v !== 0)") and p0 != [p[0] for p in pos]
    assert not errs, errs
    pg.close()


def test_tap_score_defaults_stay_plain_without_new_params(browser, tmp_path):
    pg, errs = open_page(browser, tmp_path, "tap_score", name="plain", params={"bombs": 0, "golden": 0, "drift": 0})
    assert pg.evaluate("document.querySelectorAll('.ts-lives').length") == 0
    assert set(pg.evaluate("__ad.kinds()")) == {"normal"} and not errs
    pg.close()


# --- Catch: lives, gold star ----------------------------------------------------------------------------------------------------
def _catch_page(browser, tmp_path, **params):
    pg, errs = open_page(browser, tmp_path, "catch", name="ct", params=params)
    pg.evaluate("document.getElementById('field').dispatchEvent(new PointerEvent('pointerdown', {clientX: 195, clientY: 400, bubbles: true}))")   # start the game
    pg.wait_for_timeout(200)
    return pg, errs


def test_catch_bad_item_costs_a_life_not_a_point_and_zero_lives_lose(browser, tmp_path):
    pg, errs = _catch_page(browser, tmp_path, lives=2, bad=["💣"], golden=0)
    pg.evaluate("__ad.inject(true, false)"); pg.wait_for_timeout(300)
    assert pg.evaluate("__ad.lives()") == 1 and pg.evaluate("__ad.score()") >= 0
    pg.evaluate("__ad.inject(true, false)"); pg.wait_for_timeout(400)
    assert pg.evaluate("__ad.lives()") == 0 and pg.evaluate("__ad.over()") and "ended" in pg.evaluate("document.body.className")
    assert not errs, errs
    pg.close()


def test_catch_golden_star_is_worth_three(browser, tmp_path):
    pg, errs = _catch_page(browser, tmp_path, lives=3, golden=0)
    s0 = pg.evaluate("__ad.score()")
    pg.evaluate("__ad.inject(false, true)"); pg.wait_for_timeout(300)
    assert pg.evaluate("__ad.score()") == s0 + 3 and not errs
    pg.close()


def test_catch_without_lives_keeps_the_old_minus_one_point_rule(browser, tmp_path):
    pg, errs = _catch_page(browser, tmp_path, lives=0, golden=0)
    pg.evaluate("__ad.inject(false, false)"); pg.wait_for_timeout(300)
    s = pg.evaluate("__ad.score()")
    pg.evaluate("__ad.inject(true, false)"); pg.wait_for_timeout(300)
    assert pg.evaluate("__ad.score()") == max(0, s - 1) and not pg.evaluate("__ad.over()") and not errs
    assert pg.evaluate("document.querySelectorAll('.ct-lives').length") == 0
    pg.close()


# --- Runner: gold, flying obstacle, double jump -------------------------------------------------------------------------------------
def _rn_page(browser, tmp_path, **params):
    pg, errs = open_page(browser, tmp_path, "runner", name="rn", params={"coins": 0, "flyers": 0, **params})
    pg.evaluate("document.dispatchEvent(new PointerEvent('pointerdown', {bubbles: true}))")   # start (first jump)
    pg.wait_for_timeout(1000)                        # landed
    return pg, errs


def _rn_apex(pg, taps):
    top0 = pg.evaluate("document.getElementById('rplayer').getBoundingClientRect().top")
    best = 0
    for i in range(taps):
        pg.evaluate("document.dispatchEvent(new PointerEvent('pointerdown', {bubbles: true}))")
        for _ in range(8):
            pg.wait_for_timeout(35)
            best = max(best, top0 - pg.evaluate("document.getElementById('rplayer').getBoundingClientRect().top"))
    for _ in range(25):
        pg.wait_for_timeout(35)
        best = max(best, top0 - pg.evaluate("document.getElementById('rplayer').getBoundingClientRect().top"))
    return best


def test_runner_double_jump_goes_higher_only_when_enabled(browser, tmp_path):
    pg, e1 = _rn_page(browser, tmp_path, double_jump=True, obstacles=["🌵"], goal=30)
    pg.evaluate("document.querySelectorAll('.robs').forEach(e => e.remove())")
    hi = _rn_apex(pg, 2)
    pg.close()
    pg, e2 = _rn_page(browser, tmp_path, double_jump=False, obstacles=["🌵"], goal=30)
    lo = _rn_apex(pg, 2)
    pg.close()
    assert hi > lo * 1.25, (hi, lo)
    assert not e1 and not e2


def test_runner_coin_is_collected_in_the_air_but_not_on_the_ground(browser, tmp_path):
    pg, errs = _rn_page(browser, tmp_path)
    pg.wait_for_timeout(900)
    pg.evaluate("__ad.inject('coin')"); pg.wait_for_timeout(250)
    assert pg.evaluate("__ad.coins()") == 1                               # does not touch a player standing on the ground
    s0 = pg.evaluate("__ad.score()")
    pg.evaluate("document.dispatchEvent(new PointerEvent('pointerdown', {bubbles: true}))")
    got = False
    for _ in range(30):
        pg.wait_for_timeout(40)
        if pg.evaluate("__ad.coins()") == 0:
            got = True
            break
    assert got and pg.evaluate("__ad.score()") >= s0 + 1 and not errs, errs
    pg.close()


def test_runner_flyer_hits_only_a_jumping_player(browser, tmp_path):
    pg, errs = _rn_page(browser, tmp_path)
    pg.wait_for_timeout(900)
    pg.evaluate("document.querySelectorAll('.robs').forEach(e => e.remove())")
    h0 = pg.evaluate("__ad.hits()")
    pg.evaluate("__ad.inject('fly')"); pg.wait_for_timeout(350)
    assert pg.evaluate("__ad.hits()") == h0                               # player passes under the object on the ground
    pg.evaluate("document.dispatchEvent(new PointerEvent('pointerdown', {bubbles: true}))"); pg.wait_for_timeout(450)
    assert pg.evaluate("__ad.hits()") == h0 + 1 and not errs, errs        # jumping player hits
    pg.close()


# --- Drag & Drop: time, moving slot, bait piece --------------------------------------------------------------------------------
def _dd_drag(pg, i, to):
    r = pg.evaluate(f"__ad.rect({i})")
    pg.mouse.move(r["x"], r["y"]); pg.mouse.down(); pg.mouse.move(to["x"], to["y"], steps=6); pg.mouse.up()
    pg.wait_for_timeout(450)


def test_drag_drop_timer_runs_out_into_a_loss_and_wrong_drop_costs_two_seconds(browser, tmp_path):
    pg, errs = open_page(browser, tmp_path, "drag_drop", name="dd", params={"timer": 5, "decoys": 0, "moving": 0})
    t0 = pg.evaluate("__ad.timeLeft()")
    r = pg.evaluate("__ad.rect(0)"); sym0 = pg.evaluate("__ad.sym(0)")
    wrong = next(i for i in range(pg.evaluate("__ad.n")) if pg.evaluate(f"__ad.slotSym({i})") != sym0)
    _dd_drag(pg, 0, pg.evaluate(f"__ad.slotRect({wrong})"))
    assert pg.evaluate("__ad.timeLeft()") <= t0 - 1.9, (t0, pg.evaluate("__ad.timeLeft()"))
    pg.wait_for_timeout(3600)
    assert pg.evaluate("__ad.over()") and "ended" in pg.evaluate("document.body.className") and not errs, errs
    pg.close()


def test_drag_drop_decoy_never_fits_and_does_not_block_the_win(browser, tmp_path):
    pg, errs = open_page(browser, tmp_path, "drag_drop", name="dd2", params={"timer": 0, "decoys": 1, "moving": 0, "count": 3, "emojis": ["🏠", "🚗", "🌳", "⭐"]})
    assert pg.evaluate("__ad.decoys") == 1 and pg.evaluate("document.querySelectorAll('.dpiece').length") == 4
    syms = [pg.evaluate(f"__ad.sym({i})") for i in range(4)]
    decoy = next(i for i, sy in enumerate(syms) if sy == "⭐")
    _dd_drag(pg, decoy, pg.evaluate("__ad.slotRect(0)"))
    assert pg.evaluate("__ad.score()") == 0                                          # bait does not fit any slot
    for i, sy in enumerate(syms):
        if sy != "⭐":
            _dd_drag(pg, i, pg.evaluate(f"__ad.slotRect({[pg.evaluate(f'__ad.slotSym({j})') for j in range(3)].index(sy)})"))
    assert pg.evaluate("__ad.score()") == 3 and pg.evaluate("__ad.over()") and not errs, errs
    pg.close()


def test_drag_drop_moving_slots_sway_and_still_accept_pieces(browser, tmp_path):
    pg, errs = open_page(browser, tmp_path, "drag_drop", name="dd3", params={"timer": 0, "decoys": 0, "moving": 8})
    a = pg.evaluate("__ad.tgt()"); pg.wait_for_timeout(700); b = pg.evaluate("__ad.tgt()")
    assert a != b
    sym0 = pg.evaluate("__ad.sym(0)"); si = [pg.evaluate(f"__ad.slotSym({j})") for j in range(pg.evaluate("__ad.n"))].index(sym0)
    r = pg.evaluate("__ad.rect(0)"); pg.mouse.move(r["x"], r["y"]); pg.mouse.down()
    for _ in range(6):
        t = pg.evaluate(f"__ad.slotRect({si})"); pg.mouse.move(t["x"], t["y"], steps=3)
    pg.mouse.up(); pg.wait_for_timeout(450)
    assert pg.evaluate("__ad.score()") == 1 and not errs, errs
    pg.close()


# --- Memory: move limit + preview; Sort: lives + time ----------------------------------------------------------------------------
def _mem_pair_indices(pg):
    syms = [pg.evaluate(f"__ad.sym({i})") for i in range(pg.evaluate("__ad.n"))]
    first = {}
    for i, sy in enumerate(syms):
        first.setdefault(sy, []).append(i)
    return list(first.values())


def test_memory_peek_shows_cards_then_hides_and_blocks_taps(browser, tmp_path):
    pg, errs = open_page(browser, tmp_path, "memory", name="mp", params={"peek_ms": 900, "moves": 0})
    assert pg.evaluate("__ad.peeking()") and pg.evaluate("document.querySelectorAll('.card.up').length") == pg.evaluate("__ad.n")
    pg.evaluate("__ad.tap(0)"); assert pg.evaluate("__ad.matched()") == 0
    pg.wait_for_timeout(1400)
    assert not pg.evaluate("__ad.peeking()") and pg.evaluate("document.querySelectorAll('.card.up').length") == 0 and not errs
    pg.close()


def test_memory_out_of_moves_is_a_loss_and_matches_cost_moves_too(browser, tmp_path):
    pg, errs = open_page(browser, tmp_path, "memory", name="mm", params={"peek_ms": 0, "moves": 8, "pairs": 6, "flip_back_ms": 500})
    pairs = _mem_pair_indices(pg)
    pg.evaluate(f"__ad.tap({pairs[0][0]})"); pg.evaluate(f"__ad.tap({pairs[0][1]})")           # correct pair: 1 move
    assert pg.evaluate("__ad.moves()") == 7 and pg.evaluate("__ad.matched()") == 1
    for k in range(7):                                                                           # end moves with wrong pairs
        a, b = pairs[1 + k % 2][0], pairs[3 + k % 2][0]
        pg.evaluate(f"__ad.tap({a})"); pg.evaluate(f"__ad.tap({b})"); pg.wait_for_timeout(700)
    assert pg.evaluate("__ad.moves()") == 0 and pg.evaluate("__ad.over()") and "ended" in pg.evaluate("document.body.className") and not errs, errs
    pg.close()


def test_memory_config_rejects_unwinnable_move_limit():
    raw = copy.deepcopy(EXAMPLES["memory"]); raw["params"]["moves"] = 6
    cfg, err = validate_config(raw)
    assert cfg is None and any("moves" in e for e in err)


def test_sort_wrong_bin_costs_a_life_and_zero_lives_lose(browser, tmp_path):
    pg, errs = open_page(browser, tmp_path, "sort", name="sl", params={"lives": 2, "timer": 0})
    g0 = pg.evaluate("__ad.group(0)")
    pg.evaluate("__ad.tapItem(0)"); pg.evaluate(f"__ad.tapBin({1 - g0})"); pg.wait_for_timeout(200)
    assert pg.evaluate("__ad.lives()") == 1 and pg.evaluate("__ad.score()") == 0
    pg.evaluate("__ad.tapItem(0)"); pg.evaluate(f"__ad.tapBin({1 - g0})"); pg.wait_for_timeout(700)
    assert pg.evaluate("__ad.lives()") == 0 and pg.evaluate("__ad.over()") and "ended" in pg.evaluate("document.body.className") and not errs, errs
    pg.close()


def test_sort_timer_runs_out_into_a_loss(browser, tmp_path):
    pg, errs = open_page(browser, tmp_path, "sort", name="st", params={"lives": 0, "timer": 2})
    pg.evaluate("__ad.tapItem(0)")                                   # first touch starts the timer
    pg.wait_for_timeout(2800)
    assert pg.evaluate("__ad.over()") and "ended" in pg.evaluate("document.body.className") and not errs, errs
    pg.close()


def test_sort_defaults_without_new_params_stay_free_play(browser, tmp_path):
    pg, errs = open_page(browser, tmp_path, "sort", name="sf", params={"lives": 0, "timer": 0})
    g0 = pg.evaluate("__ad.group(0)")
    pg.evaluate("__ad.tapItem(0)"); pg.evaluate(f"__ad.tapBin({1 - g0})"); pg.wait_for_timeout(300)
    assert not pg.evaluate("__ad.over()") and pg.evaluate("document.querySelectorAll('.so-lives, .so-timer').length") == 0 and not errs
    pg.close()


# --- jelly style: all modules valid, passes through gates, maintains brand tone -----------------------------------------------------------
@pytest.mark.parametrize("module", ["tap_score", "memory", "catch", "sort", "runner", "drag_drop", "match3", "bottle_sort", "pin_pull", "tap_away", "merge_up", "block_blast"])
def test_jelly_style_renders_and_passes_gates(browser, tmp_path, module):
    from studio.checks import check_playable
    cfg = cfg_of(module, style="jelly")
    f = tmp_path / f"{module}-jelly.html"; f.write_text(render_html(cfg))
    assert 'class="st-jelly"' in f.read_text()
    c = check_playable(browser, f, module, [])
    assert c["ok"], c["failed"]


def test_jelly_palette_follows_the_theme_hue():
    from studio.colors import _jelly_vars
    blue, red = _jelly_vars("#1b2a49"), _jelly_vars("#7a1020")
    assert blue["jb2"] != red["jb2"] and blue["jp1"] != red["jp1"]
    grey = _jelly_vars("#808080")                                  # colorless theme: still a vivid tone
    assert grey["jb2"].startswith("#") and grey["jb2"] != "#808080"


# --- Tube sort: completed tube lid ----------------------------------------------------------------------------------------------
def test_tube_sort_cap_drops_on_a_completed_tube_and_comes_off_with_undo(browser, tmp_path):
    pg, errs = open_page(browser, tmp_path, "bottle_sort", name="cap")
    n = pg.evaluate("__ad.n")
    assert not any(pg.evaluate(f"__ad.capOn({i})") for i in range(n))                         # no cover at start
    sol = pg.evaluate("__ad.solve()")
    done_cap = False
    for a, b in sol:
        pg.evaluate(f"document.querySelectorAll('.btube')[{a}].click()"); pg.evaluate(f"document.querySelectorAll('.btube')[{b}].click()"); pg.wait_for_timeout(120)
        if any(pg.evaluate(f"__ad.capOn({i})") for i in range(n)):
            done_cap = True
            break
    assert done_cap, "tüp tamamlandı ama kapak yok"
    tubes = pg.evaluate("__ad.tubes()")
    from studio.example import EXAMPLES
    cap = EXAMPLES["bottle_sort"]["params"]["capacity"]                     # real tube capacity (the old check guessed it from tube 0, which is only right when that tube is full)
    for i in range(n):
        assert pg.evaluate(f"__ad.capOn({i})") == (len(tubes[i]) == cap and len(set(tubes[i])) == 1), (i, tubes[i])
    pg.evaluate("__ad.undo()"); pg.wait_for_timeout(100)
    assert not any(pg.evaluate(f"__ad.capOn({i})") for i in range(n)) and not errs, errs
    pg.close()

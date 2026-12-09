"""Theme to ad (studio/themeflow.py) with every model faked: the plan is cleaned, bad sprites are retried, the pack carries the game's tags, failures reach the agent."""
import json

import pytest
from PIL import Image, ImageDraw

from studio import assets, themeflow as T

PLAN = {k: f"{k} text" for k in T.PLAN_FIELDS}


def answer(payload):
    return lambda messages, schema: {"text": json.dumps(payload)}


def picture(prompt, path, seed, lora, w, h, blank=False):
    im = Image.new("RGB", (w, h), (225, 225, 225))
    if not blank:
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((w // 5, h // 5, 4 * w // 5, 4 * h // 5), radius=min(w, h) // 10, fill=(200, 60, 60), outline=(40, 20, 20), width=8)
    im.save(path)
    return path


def test_plan_is_trimmed_to_the_field_limits():
    long = {**PLAN, "title": "  The   Very Long Pirate Island Adventure Of The Seven Seas  ", "emblem": "skull."}
    plan = T.plan_theme("pirates", answer(long))
    assert len(plan["title"]) <= T.PLAN_FIELDS["title"][0] and not plan["title"].endswith(" ")
    assert "  " not in plan["title"] and plan["emblem"] == "skull"


def test_a_leading_article_never_reaches_the_middle_of_a_prompt():
    """Regression: "A simple skull" became "small white A simple skull" and every block got a painted letter A."""
    plan = T.plan_theme("pirates", answer({**PLAN, "emblem": "A simple skull icon", "decor_a": "An old chest", "filling": "the shiny coins"}))
    assert (plan["emblem"], plan["decor_a"], plan["filling"]) == ("simple skull icon", "old chest", "shiny coins")


def test_plan_asks_again_then_gives_up():
    replies = iter(["not json", json.dumps(PLAN)])
    assert T.plan_theme("x y", lambda m, s: {"text": next(replies)}) == PLAN
    with pytest.raises(T.ThemeError):
        T.plan_theme("x y", answer({"title": "only this"}))


def test_every_sprite_the_game_reads_has_a_slot():
    tags = [s["tag"] for s in T.slots(PLAN)]
    assert tags == ["cs_backdrop", "cs_ground"] + [f"cs_face{i}" for i in range(6)] + ["cs_stone"] + [f"cs_jar{i}" for i in range(1, 6)] + ["cs_tree0", "cs_tree1"]


def test_a_sprite_that_fails_the_quality_gate_is_retried_with_a_new_seed(tmp_path):
    seeds = []

    def flaky(prompt, path, seed, lora, w, h):
        if "square block with a small white" in prompt and "sunny yellow" in prompt:
            seeds.append(seed)
            if len(seeds) == 1:                          # first attempt: the subject touches the edges
                Image.new("RGB", (w, h), (200, 60, 60)).save(path)
                return path
        return picture(prompt, path, seed, lora, w, h)

    drawn, report = T.make_art(PLAN, tmp_path, flaky, log=lambda *_: None)
    face = next(r for r in report if r["tag"] == "cs_face0")
    assert len(set(seeds)) == len(seeds) == face["tries"] >= 2 and face["ok"]
    assert {p["tag"] for e in drawn.values() for p in e["pictures"]} >= {"cs_sky", "cs_backdrop", "cs_face0"}


def test_flow_builds_a_pack_repairs_failures_and_records_the_trace(tmp_path, monkeypatch):
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")
    order, specs = [], []

    def template_run(spec, out_root):
        specs.append(spec)
        out = tmp_path / "runs" / "r1"
        out.mkdir(parents=True)
        man = {"status": "gates_failed", "variants": [{"id": "v00", "ok": False, "failed": ["G6"]}, {"id": "v01", "ok": True, "failed": []}], "errors": ["x"]}
        (out / "manifest.json").write_text(json.dumps(man))
        return {**man, "out": str(out)}

    def repair(run_dir, vid):
        order.append(f"repair {vid}")
        return {"status": "gave_up", "new_variant": None, "steps": 3}

    man = T.run("pirate island", tmp_path / "runs", call=answer(PLAN), generate=picture, template_run=template_run, repair=repair,
                free_llm=lambda: order.append("free llm"), free_art=lambda: order.append("free art"), log=lambda *_: None)
    assert order == ["free llm", "free art", "repair v00"]
    assert man["status"] == "ok" and man["theme_flow"]["passed"] == ["v01"] and man["errors"] == []
    pid = specs[0]["base"]["asset_pack"]
    tags = {a["tags"][0] for a in assets._read(pid)["assets"]}
    assert tags == {s["tag"] for s in T.slots(PLAN)} | {"cs_sky"}
    assert assets.load_for_render(pid)["images"]["item"]                       # fits the single-file budget
    trace = json.loads((tmp_path / "runs" / "r1" / "theme_flow.json").read_text())
    assert trace["repairs"][0]["status"] == "gave_up" and trace["plan"] == PLAN and set(trace["timing"]) == {"plan", "art", "pack", "render", "repair"}


FLAGSHIPS = {"match3": (5, set()), "block_blast": (6, set()), "merge_up": (5, set()), "bottle_sort": (0, {"bottle"})}


def plan_of(module):
    return {k: f"{k} text" for k in T.GAMES[module].fields}


@pytest.mark.parametrize("module", list(FLAGSHIPS))
def test_every_developed_game_has_its_own_plan_and_slots(module):
    tiles, items = FLAGSHIPS[module]
    game = T.GAMES[module]
    assert {"title", "hook", "win", "backdrop"} <= set(game.fields)
    slot_list = game.slots(plan_of(module))
    assert sum(s["role"] == "tile" for s in slot_list) == tiles == game.tiles
    assert [s["role"] for s in slot_list if s["kind"] == "scene"] == ["background"]
    assert {s["tags"][0] for s in slot_list if s["role"] == "item"} == items
    assert len({s["tag"] for s in slot_list}) == len(slot_list)                    # every slot has its own id
    assert all(s["field"] in game.fields for s in slot_list if s["kind"] == "sprite")          # the critic rewrites plan fields


@pytest.mark.parametrize("module", list(FLAGSHIPS))
def test_the_plan_asks_for_the_fields_of_the_game(module):
    seen = []

    def call(messages, schema):
        seen.append((messages[0]["content"], set(schema["properties"])))
        return {"text": json.dumps(plan_of(module))}

    T.plan_theme("pirates", call, T.GAMES[module])
    assert seen[0][1] == set(T.GAMES[module].fields) and T.GAMES[module].pitch in seen[0][0]
    assert "cannon" not in seen[0][0]


def test_a_flagship_flow_builds_a_pack_with_the_roles_the_game_reads(tmp_path, monkeypatch):
    from studio import artslots
    monkeypatch.setattr(assets, "ASSETS_DIR", tmp_path / "assets")
    specs = []

    def template_run(spec, out_root):
        specs.append(spec)
        out = tmp_path / "runs" / "r1"
        out.mkdir(parents=True)
        man = {"status": "ok", "variants": [{"id": "v00", "ok": True, "failed": []}], "errors": []}
        (out / "manifest.json").write_text(json.dumps(man))
        return {**man, "out": str(out)}

    man = T.run("pirate island", tmp_path / "runs", call=answer(plan_of("match3")), generate=picture, template_run=template_run, repair=None, log=lambda *_: None, module="match3")
    spec = specs[0]
    pid = spec["base"]["asset_pack"]
    assert spec["module"] == "match3" and man["theme_flow"]["module"] == "match3"
    pack = assets._read(pid)
    roles = sorted(a["role"] for a in pack["assets"] if a["kind"] == "image")
    assert roles == ["background"] + ["tile"] * 5
    assert [slot for slot, _name, _kind in artslots.slots_of("match3", pid)][:5] == [f"tile.{i}" for i in range(5)]      # the Tweaker sees them as tiles
    assert assets.load_for_render(pid)["images"]["tile"] and assets.load_for_render(pid)["images"]["background"]


def test_a_list_in_a_single_object_field_is_cut_to_its_first_item():
    """Regression: the model answered gem = "golden coin, a skull, a compass, and a key" and every tile came out as a cluster of four objects."""
    plan = T.plan_theme("pirates", answer({**plan_of("match3"), "gem": "golden coin, a skull, a compass, and a key"}), T.GAMES["match3"])
    assert plan["gem"] == "golden coin"
    plan = T.plan_theme("pirates", answer({**plan_of("merge_up"), "level2": "a wooden barrel with an iron band"}), T.GAMES["merge_up"])
    assert plan["level2"] == "wooden barrel"


def test_a_flagship_hook_fits_the_one_line_slogan_box():
    """Regression: a 34-character hook wrapped to two lines and covered the title and the score bar of Match-3."""
    plan = T.plan_theme("pirates", answer({**plan_of("match3"), "hook": "Match the relics to find the gold!"}), T.GAMES["match3"])
    assert len(plan["hook"]) <= 26 and not plan["hook"].endswith(" ")


def test_a_game_without_theme_support_is_rejected():
    with pytest.raises(T.ThemeError, match="theme to ad works for"):
        T.run("pirate island", call=answer(PLAN), template_run=None, repair=None, module="tap_score")


def test_a_theme_that_is_too_short_or_long_is_rejected():
    for bad in ("", "  ", "x" * (T.MAX_THEME + 1)):
        with pytest.raises(T.ThemeError):
            T.run(bad, call=answer(PLAN), template_run=None, repair=None)


class FakeCritic:
    """Rejects the block faces until the emblem is rewritten; rejects the decor_a object forever."""

    def __init__(self):
        self.asked, self.needs, self.closed, self.emblem = [], [], 0, "emblem text"

    def judge(self, png, need):
        self.needs.append(need)
        if need.startswith("a square toy block") and self.emblem != "bold skull":
            return {"ok": False, "seen": "a block with a letter", "letters": True, "problem": "remove the letter"}
        if need == "decor_a text":
            return {"ok": False, "seen": "a barrel", "letters": False, "problem": "this is not a chest"}
        return {"ok": True, "seen": "", "letters": False, "problem": ""}

    def rewrite(self, part, seen, problem):
        self.asked.append(part)
        if part == "emblem text":
            self.emblem = "bold skull"
            return self.emblem
        return "no letters please"                       # unusable: a negation would be painted

    def close(self):
        self.closed += 1


def test_critic_redraws_per_field_keeps_only_accepted_pictures_and_flags_the_rest(tmp_path):
    critic = FakeCritic()
    drawn, _ = T.make_art(PLAN, tmp_path, picture, log=lambda *_: None)
    first = {t: e["raw"] for t, e in drawn.items()}
    trace = T.critique(PLAN, drawn, tmp_path, picture, critic, lambda: None, seed=1, log=lambda *_: None)
    assert critic.asked.count("emblem text") == 1                                  # six faces, one rewrite
    assert all(drawn[f"cs_face{i}"]["raw"] != first[f"cs_face{i}"] and "bold skull" in drawn[f"cs_face{i}"]["slot"]["prompt"] for i in range(6))
    assert drawn["cs_tree0"]["raw"] == first["cs_tree0"]                           # never accepted: the first picture stays
    assert [x["tag"] for x in trace if "needs_a_look" in x] == ["cs_tree0"]
    assert "no letters" not in drawn["cs_tree0"]["slot"]["prompt"] and critic.closed >= 2
    assert not any("bold skull" in n for n in critic.needs)                        # judged against the original requirement


@pytest.mark.parametrize("value", ["skull with no letters", "skull without text", "", "x" * 200])
def test_a_rewrite_that_would_be_painted_wrong_is_dropped(value):
    assert T.clean_part("emblem", value) == ""


def test_studio_button_queues_a_theme_job_and_follows_it(tmp_path, monkeypatch):
    """The box on the Create page posts the theme, the queue runs the command and the loading screen shows the theme steps. The pipeline itself is faked."""
    import shlex
    import sys

    from playwright.sync_api import sync_playwright

    from test_templaterun import _post, _server
    fake = tmp_path / "fake.py"
    fake.write_text("import json,sys,time\nfrom pathlib import Path\nreq=json.loads(Path(sys.argv[1]).read_text())\n"
                    "print('[tema] '+req['theme']); print('[tema] plan hazır: x'); print('[sanat] 4/16 cs_face2 ✓', flush=True); time.sleep(2.5)\n"
                    "out=Path(sys.argv[3])/'themed'; out.mkdir(parents=True); (out/'manifest.json').write_text(json.dumps({'status':'ok','variants':[]}))\n"
                    "print(f'Rapor: {out}/report.md')\n")
    monkeypatch.setenv("STUDIO_THEME_CMD", shlex.join([sys.executable, str(fake)]))
    srv, port, runs = _server(tmp_path, monkeypatch)
    try:
        status, body = _post(port, "/api/theme-run", {"theme": " "})
        assert status == 400 and "3..200" in body["error"]
        status, body = _post(port, "/api/theme-run", {"theme": "pirate island", "module": "tap_score"})
        assert status == 400 and "theme to ad works for" in body["error"]
        with sync_playwright() as p:
            b = p.chromium.launch(channel="chrome", headless=True)
            pg = b.new_page(viewport={"width": 1280, "height": 900})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"http://127.0.0.1:{port}/#gen")
            pg.fill("#th_text", "pirate island")
            pg.click("#thGo")
            pg.wait_for_function("document.getElementById('llast').textContent.indexOf('4/16') >= 0")
            assert pg.locator("#lstages .lstage").count() == 7
            pg.wait_for_function("document.getElementById('lbox').className.indexOf('done') >= 0", timeout=20000)
            b.close()
        assert not errs, errs
    finally:
        srv.shutdown()
        srv.server_close()


def test_an_unreadable_critic_answer_neither_passes_nor_rejects():
    from studio.artcritic import verdict
    assert verdict("not json")["ok"] is None
    assert verdict('{"seen": "x", "letters": "false", "matches": true}')["ok"] is None
    assert verdict('{"seen": "x", "letters": true, "matches": true, "problem": ""}')["ok"] is False
    assert verdict('{"seen": "x", "letters": false, "matches": true, "problem": "nit"}') == {"ok": True, "seen": "x", "letters": False, "problem": ""}

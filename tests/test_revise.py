"""M4 revision loop: human request -> LLM (fake) -> validation/repair -> gates -> new variant. Ollama and browser not required."""
import copy
import json

import pytest

from studio.example import EXAMPLES
from studio.render import render_html
from studio.config import validate_config
from studio.revise import MAX_ROUNDS, depth, pending, revise_run

BRIEF = {"game_name": "Fruit Match", "genre": "puzzle", "audience": "adults", "tone": "calm", "core_mechanic": "Flip cards to find pairs.",
         "cta_text": "PLAY NOW", "brand_rules": ["gambling"], "max_variants": 3}


def base_cfg():
    c = copy.deepcopy(EXAMPLES["memory"])
    c["texts"].update(title="Fruit Match", cta="PLAY NOW")
    return c


class FakeLLM:
    def __init__(self, replies):
        self.replies, self.calls = list(replies), []

    last_others = None

    def revise_config(self, brief, module, current, request, history, others=None):
        self.last_others = others
        self.calls.append({"request": request, "history": copy.deepcopy(history)})
        r = self.replies.pop(0)
        return {"text": json.dumps(r.get("raw")), "sec": 0.0, "tokens": 1, "feasible": r.get("feasible", True),
                "explanation": r.get("explanation", "ok"), "raw": copy.deepcopy(r.get("raw"))}


def changed(**texts):
    c = base_cfg()
    c.pop("seed")
    c["texts"].update(texts)
    return c


def ok_checker(path, module, brand):
    return {"ok": True, "failed": []}


@pytest.fixture
def run(tmp_path):
    d = tmp_path / "fruit-match-abc123"
    (d / "variants").mkdir(parents=True)
    cfg = base_cfg()
    for v in ("v00", "v01"):
        (d / "variants" / f"{v}.config.json").write_text(json.dumps(cfg))
        c, _ = validate_config(cfg)
        (d / "variants" / f"{v}.html").write_text(render_html(c))
    (d / "manifest.json").write_text(json.dumps({"status": "ok", "brief": BRIEF, "module": "memory", "variants": [
        {"id": "v00", "axes": [], "diff": {}, "ok": True, "failed": []}, {"id": "v01", "axes": ["palette"], "diff": {}, "ok": True, "failed": []}]}))
    return d


def decide(d, variant, decision, request="", ts="2026-11-05T10:00:00"):
    with (d / "decisions.jsonl").open("a") as f:
        f.write(json.dumps({"ts": ts, "variant": variant, "decision": decision, "revise_request": request}) + "\n")


def man(d):
    return json.loads((d / "manifest.json").read_text())


def test_only_revize_with_request_is_pending(run):
    decide(run, "v00", "kabul")
    decide(run, "v01", "revize", "")                       # empty request: not processed
    assert pending(run) == []
    decide(run, "v01", "revize", "hook'u daha kısa yap", ts="2026-11-05T10:05:00")
    assert [p["variant"] for p in pending(run)] == ["v01"]
    decide(run, "v01", "kabul", ts="2026-11-05T10:06:00")   # final decision accepted: nothing pending anymore
    assert pending(run) == []


def test_successful_revision_adds_child_variant(run):
    decide(run, "v01", "revize", "hook'u değiştir")
    llm = FakeLLM([{"raw": changed(hook="Find the pairs!"), "explanation": "hook değişti"}])
    res = revise_run(run, llm, checker=ok_checker, log=lambda *_: None)
    assert res[0]["status"] == "ok" and res[0]["new_variant"] == "v02"
    v = man(run)["variants"][-1]
    assert v["id"] == "v02" and v["parent"] == "v01" and v["round"] == 1 and v["request"] == "hook'u değiştir" and v["diff"]["texts.hook"][1] == "Find the pairs!"
    assert json.loads((run / "variants/v02.config.json").read_text())["texts"]["hook"] == "Find the pairs!"
    assert "Find the pairs!" in (run / "variants/v02.html").read_text()
    assert pending(run) == []                                # same request is not processed a second time
    assert revise_run(run, FakeLLM([]), checker=ok_checker, log=lambda *_: None) == []
    assert depth(man(run)["variants"], "v02") == 1


def test_unsupported_creates_no_variant_but_is_logged(run):
    decide(run, "v00", "revize", "magic sort gibi puzzle bir oyun yap")
    res = revise_run(run, FakeLLM([{"feasible": False, "explanation": "yeni oyun türü", "raw": base_cfg()}]), checker=ok_checker, log=lambda *_: None)
    assert res[0]["status"] == "unsupported" and len(man(run)["variants"]) == 2
    assert json.loads((run / "revisions.jsonl").read_text().splitlines()[0])["explanation"] == "yeni oyun türü"


def test_invalid_draft_is_repaired_with_feedback(run):
    decide(run, "v00", "revize", "metni değiştir")
    bad = changed(hook="Gambling made fun!")                  # forbidden expression: should be rejected
    llm = FakeLLM([{"raw": bad}, {"raw": changed(hook="Pair them up!")}])
    res = revise_run(run, llm, checker=ok_checker, log=lambda *_: None)
    assert res[0]["status"] == "ok" and res[0]["attempts"] == 2
    assert llm.calls[1]["history"] and "rejected" in llm.calls[1]["history"][0][1]


def test_unrepairable_and_no_change_and_gate_failure(run):
    decide(run, "v00", "revize", "a", ts="t1")
    decide(run, "v01", "revize", "b", ts="t2")
    r1 = revise_run(run, FakeLLM([{"raw": changed(hook="Gambling x")}] * 6), checker=ok_checker, log=lambda *_: None)
    assert {x["status"] for x in r1} == {"config_failed"} and len(man(run)["variants"]) == 2
    decide(run, "v00", "revize", "c", ts="t3")
    same = base_cfg(); same.pop("seed")
    assert revise_run(run, FakeLLM([{"raw": same}]), checker=ok_checker, log=lambda *_: None)[0]["status"] == "no_change"
    decide(run, "v00", "revize", "d", ts="t4")
    res = revise_run(run, FakeLLM([{"raw": changed(hook="New hook!")}]), checker=lambda p, m, b: {"ok": False, "failed": ["G7_boyut[p]"]}, log=lambda *_: None)
    assert res[0]["status"] == "gates_failed" and len(man(run)["variants"]) == 2 and not list((run / "variants").glob("v02*"))  # no file is left without passing the gates


def test_round_limit(run):
    m = man(run)
    m["variants"] += [{"id": "v02", "parent": "v00", "axes": ["revision"], "diff": {}, "ok": True}, {"id": "v03", "parent": "v02", "axes": ["revision"], "diff": {}, "ok": True},
                      {"id": "v04", "parent": "v03", "axes": ["revision"], "diff": {}, "ok": True}]
    (run / "manifest.json").write_text(json.dumps(m))
    for v in ("v02", "v03", "v04"):
        (run / "variants" / f"{v}.config.json").write_text(json.dumps(base_cfg()))
    assert depth(man(run)["variants"], "v04") == MAX_ROUNDS
    decide(run, "v04", "revize", "bir tur daha")
    llm = FakeLLM([])
    res = revise_run(run, llm, checker=ok_checker, log=lambda *_: None)
    assert res[0]["status"] == "round_limit" and llm.calls == []


def test_request_referencing_another_variant_passes_its_config_to_the_model(run):
    """"use v01's audio in v00": v01's config is passed to the model; model copies music/sfx, new variant is produced with that audio."""
    cfg1 = base_cfg(); cfg1["music"] = {"tempo": 90, "mode": "dorian", "lead": "bell"}; cfg1["sfx"] = "retro"
    (run / "variants" / "v01.config.json").write_text(json.dumps(cfg1))
    decide(run, "v00", "revize", "v01'deki sesi kullan")
    new = base_cfg(); new["music"] = {"tempo": 90, "mode": "dorian", "lead": "bell"}; new["sfx"] = "retro"
    llm = FakeLLM([{"raw": new, "explanation": "music ve sfx v01'den kopyalandı"}])
    res = revise_run(run, llm, checker=ok_checker, log=lambda *_: None)
    assert res[0]["status"] == "ok" and llm.last_others is not None and list(llm.last_others) == ["v01"] and llm.last_others["v01"]["music"]["mode"] == "dorian"
    nv = res[0]["new_variant"]
    got = json.loads((run / "variants" / f"{nv}.config.json").read_text())
    assert got["music"]["mode"] == "dorian" and got["sfx"] == "retro" and man(run)["variants"][-1]["parent"] == "v00"


def test_request_without_variant_reference_passes_no_others(run):
    decide(run, "v00", "revize", "hook'u değiştir")
    llm = FakeLLM([{"raw": changed(hook="Pair them up!")}])
    revise_run(run, llm, checker=ok_checker, log=lambda *_: None)
    assert llm.last_others is None


def test_g6_only_failure_is_retried_with_other_cta_colors_and_then_succeeds(run):
    """Real finding (2026-11-06): request for warm orange theme broke the contrast (G6) of the green CTA and revision gave up; now CTA colors are retried."""
    decide(run, "v01", "revize", "daha sıcak renkler")
    calls = {"n": 0}

    def flaky(path, module, brand):
        calls["n"] += 1
        return {"ok": False, "failed": ["G6_kontrast[p]", "G6_kontrast[l]"]} if calls["n"] == 1 else {"ok": True, "failed": []}
    res = revise_run(run, FakeLLM([{"raw": changed(hook="Warmer hook!")}]), checker=flaky, log=lambda *_: None)
    assert res[0]["status"] == "ok" and res[0]["new_variant"] and calls["n"] >= 2


def test_non_g6_gate_failure_is_not_retried(run):
    decide(run, "v01", "revize", "hook'u değiştir")
    calls = {"n": 0}

    def bad(path, module, brand):
        calls["n"] += 1
        return {"ok": False, "failed": ["G7_boyut[p]"]}
    res = revise_run(run, FakeLLM([{"raw": changed(hook="New hook!")}]), checker=bad, log=lambda *_: None)
    assert res[0]["status"] == "gates_failed" and calls["n"] == 1

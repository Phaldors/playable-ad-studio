"""Gate-repair agent (studio/agent_fix.py) with a scripted LLM and a fake checker: the loop, its guardrails and its trace, no browser and no model."""
import json

import pytest

from studio import agent_fix
from studio.example import EXAMPLES

CFG = json.loads(json.dumps(EXAMPLES["cannon_smash"]))


class ScriptedLLM:
    def __init__(self, *patches):
        self.patches, self.seen = list(patches), []

    def fix_config(self, brief, module, current, observation, history):
        self.seen.append((observation, len(history)))
        p = self.patches.pop(0)
        return {"explanation": "scripted", "patch": p, "text": json.dumps(p)}


def checker_for(bad_color):
    """Fails G6 while theme.cta_bg equals bad_color, like a real contrast gate."""
    def check(path, module, brand):
        import re
        m = re.search(r'"cta_bg":\s*"(#[0-9a-fA-F]{6})"', path.read_text())
        bad = bool(m) and m.group(1).lower() == bad_color
        return {"ok": not bad, "failed": ["G6_kontrast"] if bad else [], "details": {"G6_kontrast": "CTA/surround 1.2 < 1.6"}}
    return check


def broken():
    c = json.loads(json.dumps(CFG))
    c["theme"]["cta_bg"] = "#1a2a7a"
    return c


def test_fixes_in_one_step_and_records_trace(tmp_path):
    llm = ScriptedLLM([{"path": "theme.cta_bg", "value_json": json.dumps("#0f1a55")}])
    out = agent_fix.repair(broken(), [], llm, checker_for("#1a2a7a"), tmp_path, log=lambda *_: None)
    assert out["status"] == "fixed" and out["steps"] == 1 and out["config"]["theme"]["cta_bg"] == "#0f1a55"
    assert out["trace"][0]["failed"] == ["G6_kontrast"] and out["trace"][1]["outcome"] == "fixed"
    assert "G6_kontrast" in llm.seen[0][0]["failed_gates"]            # the agent was shown the gate detail


def test_frozen_unknown_and_noop_patches_are_rejected_then_gives_up(tmp_path):
    llm = ScriptedLLM([{"path": "module", "value_json": '"match3"'}], [{"path": "theme.nope", "value_json": '"x"'}], [{"path": "theme.cta_bg", "value_json": '"#1a2a7a"'}])
    out = agent_fix.repair(broken(), [], llm, checker_for("#1a2a7a"), tmp_path, max_steps=3, log=lambda *_: None)
    assert out["status"] == "gave_up" and out["remaining"] == ["G6_kontrast"]
    assert [t["outcome"].split(":")[0] for t in out["trace"][1:]] == ["rejected", "rejected", "rejected"]
    assert llm.seen[2][1] == 2                                         # rejections were fed back as history


def test_already_ok_makes_no_llm_call(tmp_path):
    llm = ScriptedLLM()
    out = agent_fix.repair(json.loads(json.dumps(CFG)), [], llm, checker_for("#1a2a7a"), tmp_path)
    assert out["status"] == "already_ok" and llm.seen == []


def test_unparseable_answer_counts_against_budget(tmp_path):
    llm = ScriptedLLM(None, None)
    out = agent_fix.repair(broken(), [], llm, checker_for("#1a2a7a"), tmp_path, max_steps=2, log=lambda *_: None)
    assert out["status"] == "gave_up" and [t["outcome"] for t in out["trace"][1:]] == ["unparseable"] * 2


def test_set_path_blocks_frozen_and_new_fields():
    with pytest.raises(ValueError):
        agent_fix.set_path({"seed": 1}, "seed", 2)
    with pytest.raises(KeyError):
        agent_fix.set_path({"a": {}}, "a.b", 1)
    c = {"a": {"b": [1, 2]}}
    agent_fix.set_path(c, "a.b.1", 9)
    assert c["a"]["b"] == [1, 9]


def test_a_patch_rejected_by_validation_is_reported_as_discarded(tmp_path):
    """Found by studio.evals (cta_into_page): without this the agent builds on a change that was never applied."""
    history_seen = []

    class Watching(ScriptedLLM):
        def fix_config(self, brief, module, current, observation, history):
            history_seen.append([h[1] for h in history])
            return super().fix_config(brief, module, current, observation, history)

    llm = Watching([{"path": "theme.cta_bg", "value_json": json.dumps("#ffffff")}], [{"path": "theme.cta_bg", "value_json": json.dumps("#0f1a55")}])
    out = agent_fix.repair(broken(), [], llm, checker_for("#1a2a7a"), tmp_path, log=lambda *_: None)
    assert out["status"] == "fixed" and out["trace"][1]["outcome"].startswith("rejected")
    assert "discarded" in history_seen[1][0] and "ONE patch" in history_seen[1][0]

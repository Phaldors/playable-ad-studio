"""Orchestrator resilience: MUST NOT CRASH if LLM gives nonsense/corrupted output; must end with a defined state and manifest in all cases.
Mock LLM returns seeded randomly corrupted configs (type change, missing/null fields, huge text, weird unicode, wrong root type)."""
import copy
import json
import random
from pathlib import Path

import pytest

from studio.brief import Brief
from studio.example import EXAMPLES
from studio.orchestrator import run

BRIEF = Brief(game_name="Fruit Match", genre="puzzle", audience="adults", tone="calm", core_mechanic="Flip cards to find pairs.",
              cta_text="PLAY NOW", brand_rules=["gambling"], max_variants=2)
STATUSES = {"ok", "config_failed", "module_failed", "gates_failed"}


def good():
    c = copy.deepcopy(EXAMPLES["memory"]); c.pop("seed"); c["texts"].update(title="Fruit Match", cta="PLAY NOW")
    return c


WEIRD = [None, True, 0, -1, 1e308, "", "\u0000", "💥" * 50, "A" * 100000, "' OR 1=1 --", "<script>alert(1)</script>", "‮", [], {}, [None], {"x": {"y": [1, 2, {"z": None}]}}]


def mutate(cfg, rng):
    c = copy.deepcopy(cfg)
    for _ in range(rng.randint(1, 4)):
        node, path = c, []
        while isinstance(node, dict) and node and rng.random() < 0.75:
            k = rng.choice(list(node)); path.append((node, k)); node = node[k]
        if not path:
            c[rng.choice(list(c))] = rng.choice(WEIRD)
            continue
        parent, k = path[-1]
        r = rng.random()
        if r < 0.3:
            parent.pop(k, None)
        elif r < 0.9:
            parent[k] = rng.choice(WEIRD)
        else:
            parent["__extra__"] = rng.choice(WEIRD)
    return c


class FuzzLLM:
    def __init__(self, drafts, picks=None):
        self.drafts, self.picks = list(drafts), picks

    def pick_module(self, brief):
        return self.picks or {"module": "memory", "reason": "t", "sec": 0.0, "tokens": 0}

    def draft_config(self, brief, module, history):
        d = self.drafts.pop(0) if self.drafts else self.drafts[-1] if self.drafts else None
        if isinstance(d, dict) and "__parse_error__" in d:
            return {"raw": None, "text": "garbage", "parse_error": d["__parse_error__"], "sec": 0.0, "tokens": 1}
        return {"raw": d, "text": json.dumps(d, default=str)[:2000], "sec": 0.0, "tokens": 1}


def go(tmp_path, drafts, picks=None):
    m = run(BRIEF, FuzzLLM(drafts, picks), tmp_path, checker=lambda p, mod, b: {"ok": True, "failed": []}, log=lambda *_: None)
    assert m["status"] in STATUSES, m["status"]
    assert (Path(m["out"]) / "manifest.json").exists()
    return m


@pytest.mark.parametrize("seed", range(25))
def test_random_corruptions_never_crash(tmp_path, seed):
    rng = random.Random(seed)
    drafts = [mutate(good(), rng) for _ in range(3)]
    go(tmp_path, drafts)


@pytest.mark.parametrize("root", [[], "just a string", 42, None, True, [good()], {"module": "memory"}, {}, {"texts": "x"}, {"theme": [1, 2]}, {"params": None}])
def test_wrong_root_types_are_rejected_not_fatal(tmp_path, root):
    m = go(tmp_path, [root, root, root])
    assert m["status"] == "config_failed" and len(m["attempts"]) == 3 and all(not a["ok"] for a in m["attempts"])


def test_parse_errors_use_the_repair_loop_then_give_up(tmp_path):
    m = go(tmp_path, [{"__parse_error__": "Expecting value"}] * 3)
    assert m["status"] == "config_failed" and "could not parse JSON" in m["attempts"][0]["errors"][0]


def test_recovers_after_garbage(tmp_path):
    m = go(tmp_path, [[], {"texts": None}, good()])
    assert m["status"] == "ok" and len(m["attempts"]) == 3


def test_unknown_module_from_llm_does_not_crash(tmp_path):
    m = run(BRIEF, FuzzLLM([good()], picks={"module": "not_a_module", "reason": "x", "sec": 0, "tokens": 0}), tmp_path,
            checker=lambda p, mod, b: {"ok": True, "failed": []}, log=lambda *_: None)
    assert m["status"] in STATUSES


def test_empty_module_choice_ends_cleanly(tmp_path):
    m = run(BRIEF, FuzzLLM([good()], picks={"module": "", "reason": "", "sec": 0, "tokens": 0}), tmp_path, checker=lambda p, mod, b: {"ok": True, "failed": []}, log=lambda *_: None)
    assert m["status"] == "module_failed"

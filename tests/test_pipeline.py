"""Single-command pipeline (orchestrator + review preparation + report): fake LLM, no browser/Ollama (judge=False)."""
import copy
import json

import pytest

from studio.brief import Brief
from studio.example import EXAMPLES
from studio.pipeline import build_report, run_pipeline

BRIEF = Brief(game_name="Fruit Match", genre="puzzle", audience="adults", tone="calm", core_mechanic="Flip cards to find pairs.",
              cta_text="PLAY NOW", brand_rules=["gambling"], max_variants=3)


def good():
    c = copy.deepcopy(EXAMPLES["memory"])
    c.pop("seed")
    c["texts"].update(title="Fruit Match", cta="PLAY NOW")
    return c


class FakeLLM:
    def __init__(self, drafts, module="memory"):
        self.drafts, self.module = list(drafts), module

    def pick_module(self, brief):
        return {"module": self.module, "reason": "test nedeni", "sec": 0.0, "tokens": 0}

    def draft_config(self, brief, module, history):
        d = self.drafts.pop(0) if len(self.drafts) > 1 else self.drafts[0]
        return {"raw": copy.deepcopy(d), "text": json.dumps(d), "sec": 0.0, "tokens": 1}


def ok_checker(path, module, brand):
    return {"ok": True, "failed": []}


def go(tmp_path, llm, **kw):
    return run_pipeline(BRIEF, llm, tmp_path, judge=False, checker=ok_checker, log=lambda *_: None, model_name="fake", komut="python -m studio.pipeline X", **kw)


def test_pipeline_writes_run_review_report_and_pipeline_json(tmp_path):
    m = go(tmp_path, FakeLLM([good()]))
    from pathlib import Path
    out = Path(m["out"])
    assert m["status"] == "ok"
    for f in ("index.html", "config.json", "manifest.json", "pipeline.json", "report.md", "review/review.json"):
        assert (out / f).exists(), f
    rev = json.loads((out / "review" / "review.json").read_text())
    assert len(rev["variants"]) == len(m["variants"]) and all(v["stale"] is False for v in rev["variants"])   # fresh build: no old template warning
    rep = (out / "report.md").read_text()
    assert "Fruit Match" in rep and "memory" in rep and "G1–G17" in rep and "python -m studio.pipeline X" in rep and "yapay zekâ uyarısıdır" in rep
    p = json.loads((out / "pipeline.json").read_text())
    assert p["max_variants"] == 3 and p["seed"] == 1 and p["sure_sn"]["toplam"] >= 0 and p["judge"] is False


def test_report_lists_repairs_and_flags_brand_hits(tmp_path):
    bad = good(); bad["texts"]["hook"] = "Gambling made fun!"        # forbidden expression: first attempt rejected, repaired
    m = go(tmp_path, FakeLLM([bad, good()]))
    rep = (m["out"] and open(m["out"] + "/report.md").read())
    assert "1 reddedildi" in rep and "deneme 1 reddedildi" in rep
    # forbidden expression warning list: detects variants manually corrupted later
    from pathlib import Path
    out = Path(m["out"])
    cfgp = out / "variants" / "v01.config.json"
    c = json.loads(cfgp.read_text()); c["texts"]["win"] = "You love gambling!"
    cfgp.write_text(json.dumps(c))
    from studio.review_prep import prepare
    prepare(out, judge=False)
    rep2 = build_report(out)
    assert "gambling→win" in rep2


def test_refuses_to_overwrite_run_with_human_decisions_and_force_backs_up(tmp_path):
    m = go(tmp_path, FakeLLM([good()]))
    from pathlib import Path
    out = Path(m["out"])
    (out / "decisions.jsonl").write_text(json.dumps({"variant": "v00", "decision": "kabul"}) + "\n")
    with pytest.raises(FileExistsError, match="insan kararı"):
        go(tmp_path, FakeLLM([good()]))
    assert (out / "decisions.jsonl").exists()                           # untouched
    go(tmp_path, FakeLLM([good()]), force=True)
    backups = list(tmp_path.glob(out.name + ".old-*"))
    assert len(backups) == 1 and (backups[0] / "decisions.jsonl").exists()  # human decision on standby
    assert not (out / "decisions.jsonl").exists()                        # new output is clean


def test_failed_orchestration_still_writes_a_report(tmp_path):
    bad = good(); bad["texts"]["hook"] = "Gambling x"
    m = go(tmp_path, FakeLLM([bad]))                                      # unrecoverable: config_failed
    assert m["status"] == "config_failed"
    rep = open(m["out"] + "/report.md").read()
    assert "Hat durdu" in rep and not (open(m["out"] + "/manifest.json").read() == "")
    from pathlib import Path
    assert not (Path(m["out"]) / "review").exists()                       # failure even if no review preparation is made

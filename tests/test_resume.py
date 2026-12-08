"""Restart after errors: if the judge crashes in the middle, processed variants are not lost; --resume only judges the missing ones. Judge/browser is mocked."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from test_orchestrator import BRIEF, FakeLLM, good, ok_checker  # noqa: E402

from studio import review_prep  # noqa: E402
from studio.orchestrator import run  # noqa: E402


class Boom(BaseException):
    """Simulates process death (something code catching Exception cannot catch)."""


class _Br:
    def close(self):
        pass


class _Chromium:
    def launch(self, **kw):
        return _Br()


class _PW:
    chromium = _Chromium()

    def start(self):
        return self

    def stop(self):
        pass


@pytest.fixture
def run_dir(tmp_path, monkeypatch):
    m = run(BRIEF, FakeLLM([good()]), tmp_path, checker=ok_checker, log=lambda *_: None)
    import playwright.sync_api as sa
    monkeypatch.setattr(sa, "sync_playwright", lambda: _PW())
    monkeypatch.setattr(review_prep, "capture_frames", lambda *a, **k: [])
    return Path(m["out"])


def _judge(calls, fail_at=None, error_at=None):
    def f(frames, game, title, hook, model):
        calls.append(hook)
        if fail_at is not None and len(calls) == fail_at:
            raise Boom()
        if error_at is not None and len(calls) == error_at:
            raise RuntimeError("model down")
        return {"hook_match": True, "reason": "ok"}
    return f


def test_progress_is_saved_and_resume_skips_finished_variants(run_dir, monkeypatch):
    calls = []
    monkeypatch.setattr(review_prep, "judge_hook", _judge(calls, fail_at=2))      # 2. process dies in variant 2
    with pytest.raises(Boom):
        review_prep.prepare(run_dir, judge=True, model="m")
    part = json.loads((run_dir / "review" / "review.json").read_text())
    assert part["complete"] is False and len(part["variants"]) == 1               # first variant not lost
    calls.clear()
    monkeypatch.setattr(review_prep, "judge_hook", _judge(calls))
    out = review_prep.prepare(run_dir, judge=True, model="m", resume=True)
    n = len(json.loads((run_dir / "manifest.json").read_text())["variants"])
    assert out["complete"] is True and len(out["variants"]) == n
    assert len(calls) == n - 1                                                    # only missing ones are judged


def test_failed_judgements_are_retried_on_resume(run_dir, monkeypatch):
    calls = []
    monkeypatch.setattr(review_prep, "judge_hook", _judge(calls, error_at=2))
    first = review_prep.prepare(run_dir, judge=True, model="m")
    assert sum(1 for v in first["variants"] if "error" in (v["judge"] or {})) == 1
    calls.clear()
    monkeypatch.setattr(review_prep, "judge_hook", _judge(calls))
    second = review_prep.prepare(run_dir, judge=True, model="m", resume=True)
    assert len(calls) == 1 and all("error" not in v["judge"] for v in second["variants"])


def test_without_resume_everything_is_judged_again(run_dir, monkeypatch):
    calls = []
    monkeypatch.setattr(review_prep, "judge_hook", _judge(calls))
    review_prep.prepare(run_dir, judge=True, model="m")
    n = len(calls); calls.clear()
    review_prep.prepare(run_dir, judge=True, model="m")
    assert len(calls) == n


def test_resume_ignores_results_from_a_different_judge_model(run_dir, monkeypatch):
    calls = []
    monkeypatch.setattr(review_prep, "judge_hook", _judge(calls))
    review_prep.prepare(run_dir, judge=True, model="judge-a")
    n = len(calls); calls.clear()
    review_prep.prepare(run_dir, judge=True, model="judge-b", resume=True)
    assert len(calls) == n                                                        # different model: results are regenerated


def test_pipeline_resume_skips_orchestrator(tmp_path, monkeypatch):
    from studio.pipeline import run_pipeline
    import playwright.sync_api as sa
    monkeypatch.setattr(sa, "sync_playwright", lambda: _PW())
    monkeypatch.setattr(review_prep, "capture_frames", lambda *a, **k: [])
    calls = []
    monkeypatch.setattr(review_prep, "judge_hook", _judge(calls))
    llm = FakeLLM([good()])
    m1 = run_pipeline(BRIEF, llm, tmp_path, judge=True, checker=ok_checker, log=lambda *_: None)
    assert m1["status"] == "ok" and len(llm.calls) == 1
    calls.clear()
    llm2 = FakeLLM([])                                                            # crashes if called: orchestrator should be skipped
    m2 = run_pipeline(BRIEF, llm2, tmp_path, judge=True, checker=ok_checker, resume=True, log=lambda *_: None)
    assert m2["status"] == "ok" and llm2.calls == [] and calls == []              # judge results are also reused

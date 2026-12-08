"""Reproduce results: `python scripts/reproduce.py [fast|browser|all]` -> reproduce_report.md

  fast     Does not require Chrome/Ollama: offline tests (config, orchestrator fake LLM, revision, variant, A/B, brand kit, language tables)
           + experiment 010 dataset and training (if environment with pandas/scikit-learn exists; otherwise SKIPPED, reason in report)
  browser  Requires Chrome: all tests in parallel (pytest-xdist, -n 8)
  all      both
Experiments requiring Ollama (002–009, 011) are intentionally NOT here: takes too long and depends on model version; command is written in each experiment's README.
Report includes the command, duration, and pass/fail/skipped status for each step; failed steps are not hidden."""
import importlib.util
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
OFFLINE = ["tests/test_config.py", "tests/test_orchestrator.py", "tests/test_revise.py", "tests/test_variants.py", "tests/test_ab_explain.py"]
steps: list[dict] = []


def run(name, cmd, cwd=ROOT, skip_reason=None):
    if skip_reason:
        steps.append({"name": name, "cmd": " ".join(cmd), "status": "SKIPPED", "sec": 0, "note": skip_reason})
        print(f"[skip] {name}: {skip_reason}")
        return
    t0 = time.time()
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    tail = (p.stdout.strip().splitlines() or p.stderr.strip().splitlines() or [""])[-1]
    steps.append({"name": name, "cmd": " ".join(cmd), "status": "PASS" if p.returncode == 0 else "FAIL", "sec": round(time.time() - t0, 1), "note": tail[:160]})
    print(f"[{steps[-1]['status']}] {name} ({steps[-1]['sec']} s): {tail[:120]}")


def have(mod):
    return importlib.util.find_spec(mod) is not None


def _ml_python():
    """A Python with pandas + scikit-learn: PA_ML_PYTHON, this interpreter or ~/pa_ml/venv."""
    import os
    cands = [os.environ.get("PA_ML_PYTHON"), PY, str(Path.home() / "pa_ml/venv/bin/python")]
    for c in [c for c in cands if c and Path(c).exists()]:
        if subprocess.run([c, "-c", "import pandas, sklearn"], capture_output=True).returncode == 0:
            return c
    return None


def fast():
    run("offline tests (no Chrome, no Ollama)", [PY, "-m", "pytest", *OFFLINE, "-q", "-p", "no:cacheprovider", "-W", "ignore"])
    run("brand kit / language tests without the browser one", [PY, "-m", "pytest", "tests/test_brandkit_lang.py", "-q", "-p", "no:cacheprovider", "-W", "ignore", "-k", "not g18"])
    ml_py = _ml_python()
    why = None if ml_py else "no Python with pandas + scikit-learn found (set PA_ML_PYTHON, or install them; experiment 010 used ~/pa_ml/venv)"
    d = ROOT / "experiments/010-difficulty-predictor"
    run("exp 010: build dataset (3000 puzzles per size combo, ~40 s)", [PY, "build_dataset.py", "3000"], cwd=d)
    run("exp 010: train and evaluate", [ml_py or PY, "train_eval.py"], cwd=d, skip_reason=why)


def browser():
    run("all tests, parallel (Chrome)", [PY, "-m", "pytest", "tests", "-q", "-p", "no:cacheprovider", "-W", "ignore", "-n", "8"])


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "fast"
    if mode not in ("fast", "browser", "all"):
        raise SystemExit(__doc__)
    if mode in ("fast", "all"):
        fast()
    if mode in ("browser", "all"):
        if not have("xdist"):
            run("all tests, parallel (Chrome)", [PY, "-m", "pytest", "tests", "-q"], skip_reason="pytest-xdist missing: run `pip install pytest-xdist` or run pytest sequentially")
        else:
            browser()
    L = ["# Reproduction report", "", f"Mode: `{mode}` · Python {sys.version.split()[0]} · {time.strftime('%Y-%m-%d %H:%M')}", "",
         "| step | status | seconds | last output line |", "| --- | --- | --- | --- |"]
    for s in steps:
        L.append(f"| {s['name']} | **{s['status']}** | {s['sec']} | {s['note']} |")
    (ROOT / "reproduce_report.md").write_text("\n".join(L) + "\n")
    print("\n→ reproduce_report.md")
    sys.exit(1 if any(s["status"] == "FAIL" for s in steps) else 0)


if __name__ == "__main__":
    main()

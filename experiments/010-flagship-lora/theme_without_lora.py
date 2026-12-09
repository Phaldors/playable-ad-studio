"""Theme to ad for four of the six recorded themes, sprites drawn WITHOUT the flagship LoRA (PA_THEME_LORA=0), to compare with the recorded runs in
experiments/evals/theme_runs.json. Same themes, same modules, same models; the planner (a language model) may word the prompts differently.
Runs go to ~/pa_nolora_runs (outside the repo); the rows go to theme_without_lora.json. About 40 minutes.

PYTHONPATH=. .venv/bin/python experiments/010-flagship-lora/theme_without_lora.py"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from studio.evals import theme_run_row

HERE = Path(__file__).resolve().parent
OUT = Path.home() / "pa_nolora_runs"
THEMES = [("candy kingdom at night", "block_blast"), ("enchanted garden in spring", "merge_up"), ("pirate island at sunset", "match3"), ("karlı dağda uzay üssü", "cannon_smash")]


def main():
    OUT.mkdir(exist_ok=True)
    rows = json.loads((HERE / "theme_without_lora.json").read_text()) if (HERE / "theme_without_lora.json").exists() else []
    done = {(r["theme"], r["module"]) for r in rows}
    for theme, module in THEMES:
        if (theme, module) in done:
            continue
        req = Path(tempfile.mkstemp(suffix=".json")[1])
        req.write_text(json.dumps({"theme": theme, "module": module}, ensure_ascii=False))
        before = set(p.name for p in OUT.iterdir())
        r = subprocess.run([sys.executable, "-m", "studio.themeflow", str(req), "--out", str(OUT)], env={**os.environ, "PA_THEME_LORA": "0"}, capture_output=True, text=True)
        new = [p for p in OUT.iterdir() if p.name not in before and (p / "theme_flow.json").exists() and (p / "manifest.json").exists()]
        print(theme, module, "exit", r.returncode, [p.name for p in new], flush=True)
        for d in new:
            row = theme_run_row(json.loads((d / "theme_flow.json").read_text()), json.loads((d / "manifest.json").read_text()), d.name)
            if row:
                rows.append(row)
        (HERE / "theme_without_lora.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()

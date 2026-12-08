"""External module plugins: skeleton generation, discovery, faulty plugin isolation, full integration (example config -> render -> gates). Core code is isolated with a temporary folder (STUDIO_EXT_DIR)."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from studio.newmodule import scaffold  # noqa: E402


def run_isolated(ext_dir: Path, code: str, timeout=240):
    env = {**os.environ, "STUDIO_EXT_DIR": str(ext_dir), "PYTHONPATH": str(ROOT)}
    r = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, text=True, timeout=timeout)
    assert r.returncode == 0, r.stderr[-1500:]
    return r.stdout.strip().splitlines()[-1]


def test_scaffold_names_and_overwrite_protection(tmp_path):
    d = scaffold("bubble_shooter", "Balon patlatma", tmp_path)
    assert {p.name for p in d.iterdir()} == {"module.py", "bubble_shooter.js", "bubble_shooter.css", "README.md"}
    assert "Balon patlatma" in (d / "module.py").read_text() and "__NAME__" not in (d / "bubble_shooter.js").read_text()
    with pytest.raises(FileExistsError):
        scaffold("bubble_shooter", "x", tmp_path)
    for bad in ("Bubble", "9abc", "ab", "has-dash", "x" * 30):
        with pytest.raises(ValueError):
            scaffold(bad, "x", tmp_path)


def test_broken_extensions_are_isolated_and_reported(tmp_path):
    scaffold("good_one", "İyi", tmp_path)
    (tmp_path / "syntax_err").mkdir()
    (tmp_path / "syntax_err" / "module.py").write_text("def broken(:\n")
    scaffold("wrong_name", "Yanlış", tmp_path)
    (tmp_path / "wrong_name" / "module.py").write_text((tmp_path / "wrong_name" / "module.py").read_text().replace('name="wrong_name"', 'name="other_name"'))
    scaffold("tap_score_dup", "Kopya", tmp_path)
    m = tmp_path / "tap_score_dup" / "module.py"
    m.write_text(m.read_text().replace('name="tap_score_dup"', 'name="tap_score"'))
    scaffold("no_js_x", "JS yok", tmp_path)
    (tmp_path / "no_js_x" / "no_js_x.js").unlink()
    out = run_isolated(tmp_path, "import json; from studio import registry; from studio.config import EXTERNAL; print(json.dumps({'loaded': sorted(EXTERNAL), 'errors': sorted(registry.LOAD_ERRORS)}))")
    r = json.loads(out)
    assert r["loaded"] == ["good_one"]
    assert set(r["errors"]) == {"syntax_err", "wrong_name", "tap_score_dup", "no_js_x"}


def test_external_module_full_integration(tmp_path):
    """Skeleton module: registered, can be locked in brief, sample config valid, renders, 15 variants produced, visible in LLM catalog and menu, passes through gates."""
    scaffold("tap_counter", "Sayaç", tmp_path)
    code = '''
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
from studio import registry
from studio.config import EXTERNAL, IMPLEMENTED, validate_config
from studio.brief import Brief
from studio.example import EXAMPLES
from studio.llm import MODULE_DOC, config_model
from studio.render import render_html
from studio.variants import make_variants
from studio import gates
res = {}
assert "tap_counter" in IMPLEMENTED and "tap_counter" in EXAMPLES and "tap_counter" in MODULE_DOC
res["menu"] = [m["id"] for m in registry.menu(__import__("studio.config", fromlist=["MODULES"]).MODULES, EXTERNAL)][-1]
cfg, err = validate_config(EXAMPLES["tap_counter"]); assert not err, err
Brief(game_name="X", genre="g", audience="a", tone="t", core_mechanic="m", cta_text="GO", preferred_module="tap_counter")
assert config_model("tap_counter").model_json_schema()["properties"]["module"]
bad = dict(EXAMPLES["tap_counter"]); bad["params"] = {"count": 99, "emojis": ["⭐"]}
assert validate_config(bad)[0] is None
vs = make_variants(EXAMPLES["tap_counter"], 15, seed=1); res["variants"] = len(vs)
for v in vs: assert validate_config(v["config"])[0] is not None
html = render_html(cfg); f = Path("/tmp/ext_mod_test.html"); f.write_text(html)
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    c = gates.check_file(b, f); res["gates_ok"] = c["all_pass"]; res["failed"] = [k for k, v in c["flat"].items() if not v and not k.startswith("info_")]
    b.close()
print(json.dumps(res))
'''
    r = json.loads(run_isolated(tmp_path, code, timeout=300))
    assert r["menu"] == "tap_counter" and r["variants"] == 15
    assert r["gates_ok"], r["failed"]


def test_hot_reload_adds_changes_and_removes_module_without_restart(tmp_path):
    code = f"""
import json, shutil
from pathlib import Path
from studio.newmodule import scaffold
from studio import config, example, variants, llm, templaterun
d = Path({str(tmp_path)!r})
r0 = config.reload_if_changed()
scaffold("hot_one", "Sıcak", d)
added = config.reload_if_changed()
seen = ["hot_one" in config.MODULES, "hot_one" in example.EXAMPLES, "hot_one" in variants.HOOKS, "hot_one" in llm.MODULE_DOC]
again = config.reload_if_changed()
shutil.rmtree(d / "hot_one")
removed = config.reload_if_changed()
gone = ["hot_one" in config.MODULES, "hot_one" in example.EXAMPLES, "hot_one" in variants.HOOKS, "hot_one" in llm.MODULE_DOC]
print(json.dumps(dict(r0=r0, added=added, seen=seen, again=again, removed=removed, gone=gone)))
"""
    r = json.loads(run_isolated(tmp_path, code))
    assert r["added"] and all(r["seen"]) and not r["again"]
    assert r["removed"] and not any(r["gone"])

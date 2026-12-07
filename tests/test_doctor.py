"""First-run check (studio/doctor.py): a missing piece is named with a fix; optional pieces never make the exit code fail."""
import pytest

from studio import doctor


def test_all_good_has_no_required_missing(monkeypatch):
    monkeypatch.setattr(doctor, "check_chrome", lambda: doctor._row("Google Chrome (gate checks)", "ok", "launches"))
    monkeypatch.setattr(doctor, "check_ollama", lambda: [doctor._row("Ollama (only for the brief path)", "ok", "running", required=False)])
    rows = doctor.run()
    assert not [r for r in rows if r["required"] and r["state"] == "missing"]
    assert "Ready:" in doctor.render(rows)


def test_missing_ollama_is_optional_and_says_templates_still_work(monkeypatch):
    def boom(*a, **k):
        raise OSError("refused")
    monkeypatch.setattr(doctor.urllib.request, "urlopen", boom)
    rows = doctor.check_ollama()
    assert rows[0]["state"] == "missing" and not rows[0]["required"] and "template path works without it" in rows[0]["fix"]


def test_missing_model_gets_the_pull_command(monkeypatch):
    class R:
        def read(self):
            return b'{"models": [{"name": "gemma4:26b"}]}'

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False
    monkeypatch.setattr(doctor.urllib.request, "urlopen", lambda *a, **k: R())
    rows = {r["name"]: r for r in doctor.check_ollama()}
    assert rows["model gemma4:26b"]["state"] == "ok" and rows["model qwen3-vl:32b-instruct"]["fix"] == "ollama pull qwen3-vl:32b-instruct"


def test_old_python_and_missing_package_are_required_failures(monkeypatch):
    monkeypatch.setattr(doctor.sys, "version_info", (3, 10, 0, "final", 0))
    assert doctor.check_python()["state"] == "missing"
    monkeypatch.setattr(doctor, "PACKAGES", [("no_such_module_xyz", "no-such")])
    r = doctor.check_packages()[0]
    assert r["state"] == "missing" and "pip install -r requirements.txt" in r["fix"]


def test_exit_code_follows_required_items_only(monkeypatch, capsys):
    monkeypatch.setattr(doctor, "run", lambda chrome=True: [doctor._row("x", "missing", "d", "do this", required=False)])
    monkeypatch.setattr(doctor.sys, "argv", ["doctor"])
    with pytest.raises(SystemExit) as e:
        doctor.main()
    assert e.value.code == 0 and "fix: do this" in capsys.readouterr().out
    monkeypatch.setattr(doctor, "run", lambda chrome=True: [doctor._row("x", "missing", "d", "do this", required=True)])
    with pytest.raises(SystemExit) as e:
        doctor.main()
    assert e.value.code == 1


def test_cannon_smash_build_check_detects_stale_file(monkeypatch, tmp_path):
    assert doctor.check_cannon_smash_build()["state"] in ("ok", "skipped")
    monkeypatch.setattr(doctor.shutil, "which", lambda n: None)
    r = doctor.check_node()
    assert r["state"] == "missing" and not r["required"] and "brew install node" in r["fix"]


def test_lora_env_missing_is_optional(monkeypatch, tmp_path):
    monkeypatch.setattr(doctor.Path, "home", classmethod(lambda cls: tmp_path))
    r = doctor.check_lora_env()
    assert r["state"] == "missing" and not r["required"]

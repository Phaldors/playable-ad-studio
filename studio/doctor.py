"""First-run check: `python -m studio.doctor` tells in one screen what works, what is missing and how to fix it.

Required (exit code 1 if missing): Python 3.12+, the Python packages, a launchable Chrome (the gate checks run in it), a writable runs/ folder.
Optional: Ollama and its two models. They are only needed for the "from a brief" path and the AI judge. The template path does not use them.
`--no-chrome` skips the browser launch (about 2 s)."""
from __future__ import annotations

import importlib
import json
import shutil
import socket
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OLLAMA_URL = "http://localhost:11434"
MODELS = {"gemma4:26b": "writes the config from a brief (orchestrator)", "qwen3-vl:32b-instruct": "hook-vs-game judge (advisory)"}
PACKAGES = [("pydantic", "pydantic"), ("langgraph", "langgraph"), ("PIL", "pillow"), ("playwright", "playwright")]


def _row(name: str, state: str, detail: str, fix: str = "", required: bool = True) -> dict:
    return {"name": name, "state": state, "detail": detail, "fix": fix, "required": required}      # state: ok | missing | skipped


def check_python() -> dict:
    v = tuple(sys.version_info[:3])
    ok = v >= (3, 12)
    return _row("Python 3.12+", "ok" if ok else "missing", ".".join(map(str, v)), "" if ok else "Install Python 3.12 and recreate the virtual environment: python3.12 -m venv .venv")


def check_packages() -> list[dict]:
    rows = []
    for mod, pip in PACKAGES:
        try:
            importlib.import_module(mod)
            rows.append(_row(f"package {pip}", "ok", "importable"))
        except Exception as e:  # noqa: BLE001
            rows.append(_row(f"package {pip}", "missing", type(e).__name__, ".venv/bin/pip install -r requirements.txt"))
    return rows


def check_chrome() -> dict:
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = p.chromium.launch(channel="chrome", headless=True)
            ver = b.version
            b.close()
        return _row("Google Chrome (gate checks)", "ok", f"launches headless, version {ver}")
    except Exception as e:  # noqa: BLE001
        return _row("Google Chrome (gate checks)", "missing", (str(e).strip().splitlines() or [type(e).__name__])[0][:120],
                    "Install Google Chrome (the gates use the installed Chrome, channel=\"chrome\"), then: .venv/bin/python -m playwright install-deps  (Linux only)")


def check_runs_dir() -> dict:
    d = ROOT / "runs"
    try:
        d.mkdir(exist_ok=True)
        probe = d / ".doctor_write_test"
        probe.write_text("x")
        probe.unlink()
        free = shutil.disk_usage(d).free / 1e9
        ok = free >= 2
        return _row("runs/ folder", "ok" if ok else "missing", f"writable, {free:.0f} GB free", "" if ok else "Free at least 2 GB: every production writes HTML, frames and reports")
    except Exception as e:  # noqa: BLE001
        return _row("runs/ folder", "missing", type(e).__name__, "Make the project folder writable")


def check_ollama() -> list[dict]:
    try:
        have = {m["name"] for m in json.load(urllib.request.urlopen(f"{OLLAMA_URL}/api/tags", timeout=2))["models"]}
    except Exception:  # noqa: BLE001
        return [_row("Ollama (only for the brief path)", "missing", f"not reachable at {OLLAMA_URL}", "Install Ollama and start it: ollama serve. The template path works without it.", required=False)]
    rows = [_row("Ollama (only for the brief path)", "ok", f"running, {len(have)} model(s)", required=False)]
    for name, role in MODELS.items():
        ok = name in have
        rows.append(_row(f"model {name}", "ok" if ok else "missing", role, "" if ok else f"ollama pull {name}", required=False))
    return rows


def check_ffmpeg() -> dict:
    ok = shutil.which("ffmpeg") is not None
    return _row("ffmpeg (MP4 video ad only)", "ok" if ok else "missing", "found" if ok else "not on the PATH", "" if ok else "Install ffmpeg (macOS: brew install ffmpeg)", required=False)


def check_port(port: int = 8767) -> dict:
    with socket.socket() as s:
        busy = s.connect_ex(("127.0.0.1", port)) == 0
    return _row(f"port {port} (studio UI)", "ok", "in use: a studio may already be running" if busy else "free", required=False)


def check_local_modules() -> dict:
    try:
        from . import registry
        registry.load_extensions() if hasattr(registry, "load_extensions") else None
        errs = dict(registry.LOAD_ERRORS)
    except Exception as e:  # noqa: BLE001
        return _row("game modules", "missing", type(e).__name__, required=False)
    if errs:
        return _row("local game modules", "missing", "; ".join(f"{k}: {v}" for k, v in errs.items())[:160], "Fix or remove the broken folder under studio/ext_modules/", required=False)
    return _row("game modules", "ok", "all load without errors", required=False)


def run(chrome: bool = True) -> list[dict]:
    rows = [check_python(), *check_packages()]
    rows.append(check_chrome() if chrome else _row("Google Chrome (gate checks)", "skipped", "skipped (--no-chrome)"))
    rows += [check_runs_dir(), *check_ollama(), check_ffmpeg(), check_port(), check_local_modules()]
    return rows


def render(rows: list[dict]) -> str:
    mark = {"ok": "✓", "missing": "✗", "skipped": "–"}
    out = []
    for r in rows:
        tag = "" if r["required"] else " (optional)"
        out.append(f"{mark[r['state']]} {r['name']}{tag}: {r['detail']}")
        if r["state"] == "missing" and r["fix"]:
            out.append(f"    fix: {r['fix']}")
    req_missing = [r for r in rows if r["required"] and r["state"] == "missing"]
    opt_missing = [r for r in rows if not r["required"] and r["state"] == "missing"]
    out.append("")
    if req_missing:
        out.append(f"{len(req_missing)} required item(s) missing: the studio will not run correctly until they are fixed.")
    else:
        out.append("Ready: templates, variants, gate checks and export will work." + (f" {len(opt_missing)} optional item(s) missing (brief path / AI judge)." if opt_missing else ""))
    return "\n".join(out)


def main():
    rows = run(chrome="--no-chrome" not in sys.argv)
    print(render(rows))
    raise SystemExit(1 if any(r["required"] and r["state"] == "missing" for r in rows) else 0)


if __name__ == "__main__":
    main()

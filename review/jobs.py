"""Production jobs: a queue + a background process. Only one job runs at a time (GPU/memory go to a single pipeline), the others wait in line.
Each job lives under runs/_jobs/<id>/: job.json (status), brief.json, log.txt. The command can be replaced with STUDIO_PIPELINE_CMD (tests use a fake pipeline).
Standard library only."""
import json
import os
import re
import shlex
import signal
import subprocess
import threading
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODEL_RE = re.compile(r"^[A-Za-z0-9_.:/-]{1,80}$")
RUN_LINE = re.compile(r"Rapor:\s*(.+)/report\.md")      # run identity = report folder name (parent folder name is free)
JOB_RE = re.compile(r"^[a-f0-9]{10}$")


def revise_cmd():
    env = os.environ.get("STUDIO_REVISE_CMD")
    if env:
        return shlex.split(env)
    py = ROOT / ".venv" / "bin" / "python"
    return [str(py if py.exists() else "python3"), "-m", "studio.revise"]


def artgen_cmd():
    env = os.environ.get("STUDIO_ARTGEN_CMD")
    if env:
        return shlex.split(env)
    py = ROOT / ".venv" / "bin" / "python"
    return [str(py if py.exists() else "python3"), "-m", "studio.artgen"]


def template_cmd():
    env = os.environ.get("STUDIO_TEMPLATE_CMD")
    if env:
        return shlex.split(env)
    py = ROOT / ".venv" / "bin" / "python"
    return [str(py if py.exists() else "python3"), "-m", "studio.templaterun"]


def theme_cmd():
    env = os.environ.get("STUDIO_THEME_CMD")
    if env:
        return shlex.split(env)
    py = ROOT / ".venv" / "bin" / "python"
    return [str(py if py.exists() else "python3"), "-m", "studio.themeflow"]


def default_cmd():
    env = os.environ.get("STUDIO_PIPELINE_CMD")
    if env:
        return shlex.split(env)
    py = ROOT / ".venv" / "bin" / "python"
    return [str(py if py.exists() else "python3"), "-m", "studio.pipeline"]


class JobManager:
    def __init__(self, runs: Path, cmd: list | None = None):
        self.runs, self.cmd = Path(runs), cmd or default_cmd()
        self.dir = self.runs / "_jobs"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.cv = threading.Condition()
        self.wlock = threading.RLock()            # job.json read-modify-write under a single lock
        self.queue: list[str] = []
        self.current: str | None = None
        self.proc: subprocess.Popen | None = None
        for j in self.list():                      # if server restarted, unfinished ones: interrupted
            if j["status"] in ("queued", "running"):
                self._update(j["id"], status="interrupted", finished=time.time(), error="sunucu yeniden başlatıldı")
        threading.Thread(target=self._worker, daemon=True).start()

    # ---- storage
    def _path(self, jid):
        return self.dir / jid / "job.json"

    def _read(self, jid):
        for _ in range(3):
            try:
                return json.loads(self._path(jid).read_text(encoding="utf-8"))
            except Exception:  # noqa: BLE001
                time.sleep(0.02)
        return None

    def _write(self, jid, data):
        """Atomic writing: half a file is never visible."""
        p = self._path(jid)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, p)

    def _update(self, jid, **kw):
        with self.wlock:
            j = self._read(jid)
            if j is None:                         # do not create a missing job with a partial record
                return {}
            j.update(kw)
            self._write(jid, j)
            return j

    # ---- API
    def submit(self, brief: dict, options: dict | None = None) -> dict:
        o = options or {}
        for k in ("model", "judge_model"):
            if o.get(k) and not MODEL_RE.match(o[k]):
                raise ValueError(f"geçersiz model adı: {k}")
        jid = uuid.uuid4().hex[:10]
        (self.dir / jid).mkdir(parents=True)
        (self.dir / jid / "brief.json").write_text(json.dumps(brief, ensure_ascii=False, indent=1), encoding="utf-8")
        job = {"id": jid, "status": "queued", "created": time.time(), "brief": brief, "options": {k: o.get(k) for k in ("model", "judge_model", "no_judge", "lang", "generate_assets", "asset_style")}, "run_id": None, "error": None}
        with self.wlock:
            self._write(jid, job)
        with self.cv:
            self.queue.append(jid)
            self.cv.notify()
        return job

    def submit_template(self, spec: dict, gates: bool = True) -> dict:
        """Template run (studio/templaterun.py): a template plus a variant matrix, no brief and no model. `spec` must already be normalised by the caller."""
        jid = uuid.uuid4().hex[:10]
        (self.dir / jid).mkdir(parents=True)
        (self.dir / jid / "spec.json").write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")
        title = ((spec.get("base") or {}).get("title") or spec["module"])[:40]
        job = {"id": jid, "kind": "template", "status": "queued", "created": time.time(), "brief": {"game_name": title, "genre": spec["module"], "max_variants": spec.get("limit", 0)},
               "options": {"gates": bool(gates)}, "error": None}
        with self.wlock:
            self._write(jid, job)
        with self.cv:
            self.queue.append(jid)
            self.cv.notify()
        return job

    def submit_theme(self, theme: str, module: str = "cannon_smash") -> dict:
        """Theme to ad (studio/themeflow.py): one sentence, local LLM and image model, same single-GPU queue. `module` is one of themeflow.GAMES."""
        from studio.themeflow import GAMES
        theme = " ".join(str(theme or "").split())
        if not 3 <= len(theme) <= 200:
            raise ValueError("the theme must be 3..200 characters")
        module = module or "cannon_smash"
        if module not in GAMES:
            raise ValueError("theme to ad works for: " + ", ".join(GAMES))
        jid = uuid.uuid4().hex[:10]
        (self.dir / jid).mkdir(parents=True)
        (self.dir / jid / "request.json").write_text(json.dumps({"theme": theme, "module": module}, ensure_ascii=False), encoding="utf-8")
        job = {"id": jid, "kind": "theme", "status": "queued", "created": time.time(), "brief": {"game_name": theme[:40], "genre": module, "max_variants": 4},
               "options": {}, "error": None}
        with self.wlock:
            self._write(jid, job)
        with self.cv:
            self.queue.append(jid)
            self.cv.notify()
        return job

    def submit_revise(self, run_id: str, model: str | None = None) -> dict:
        """Job applying pending revision requests (python -m studio.revise runs/<run>); runs sequentially in the same queue."""
        if model and not MODEL_RE.match(model):
            raise ValueError("geçersiz model adı")
        jid = uuid.uuid4().hex[:10]
        (self.dir / jid).mkdir(parents=True)
        job = {"id": jid, "kind": "revise", "status": "queued", "created": time.time(), "brief": {"game_name": f"Revisions · {run_id}", "genre": "revise", "max_variants": 0},
               "options": {"model": model}, "run_id": run_id, "error": None}
        with self.wlock:
            self._write(jid, job)
        with self.cv:
            self.queue.append(jid)
            self.cv.notify()
        return job

    def submit_artgen(self, pack_id: str, subjects: dict[str, str], style: str = "royal2d", bg_hex: str | None = None, seeds: int = 3,
                      replace: str | None = None, seed_base: int = 0) -> dict:
        """Local AI sprite/scene generation (python -m studio.artgen); runs sequentially in a single GPU queue."""
        if not subjects or not isinstance(subjects, dict) or len(subjects) > 12:
            raise ValueError("1–12 arası geçerli rol/konu çifti gerekli")
        if style not in ("raw", "royal2d", "jelly2d", "2d", "3d"):
            raise ValueError(f"geçersiz stil: {style}")
        if bg_hex and not re.match(r"^#[0-9a-fA-F]{6}$", bg_hex):
            raise ValueError("geçersiz hex renk (#RRGGBB)")
        seeds = max(1, min(5, int(seeds)))
        if replace is not None and (not re.match(r"^[a-f0-9]{10}$", str(replace)) or len(subjects) != 1):
            raise ValueError("replace needs one asset id and exactly one subject")
        jid = uuid.uuid4().hex[:10]
        (self.dir / jid).mkdir(parents=True)
        (self.dir / jid / "spec.json").write_text(json.dumps(subjects, ensure_ascii=False, indent=1), encoding="utf-8")
        job = {"id": jid, "kind": "artgen", "status": "queued", "created": time.time(),
               "brief": {"game_name": f"AI Assets · {pack_id}", "genre": style, "max_variants": len(subjects)},
               "options": {"pack_id": pack_id, "style": style, "bg_hex": bg_hex, "seeds": seeds, "replace": replace, "seed_base": int(seed_base)}, "run_id": pack_id, "error": None}
        with self.wlock:
            self._write(jid, job)
        with self.cv:
            self.queue.append(jid)
            self.cv.notify()
        return job

    def list(self) -> list:
        out = []
        for d in self.dir.iterdir() if self.dir.exists() else []:
            j = self._read(d.name) if JOB_RE.match(d.name) else None
            if j:
                out.append(j)
        return sorted(out, key=lambda j: j.get("created", 0), reverse=True)

    def get(self, jid: str, offset: int = 0) -> dict | None:
        if not JOB_RE.match(jid or ""):
            return None
        j = self._read(jid)
        if not j:
            return None
        log = self.dir / jid / "log.txt"
        text = log.read_bytes()[offset:].decode(errors="replace") if log.exists() else ""
        j["log"], j["offset"] = text, offset + len(text.encode())
        j["position"] = (self.queue.index(jid) + 1) if jid in self.queue else 0
        return j

    def cancel(self, jid: str) -> bool:
        j = self._read(jid) if JOB_RE.match(jid or "") else None
        if not j:
            return False
        with self.cv:
            if jid in self.queue:
                self.queue.remove(jid)
                self._update(jid, status="cancelled", finished=time.time())
                return True
            if self.current == jid and self.proc and self.proc.poll() is None:
                self._update(jid, status="cancelled")
                try:
                    os.killpg(self.proc.pid, signal.SIGTERM)
                except Exception:  # noqa: BLE001
                    self.proc.terminate()
                return True
        return False

    def busy(self) -> dict:
        return {"running": self.current, "queued": len(self.queue)}

    # ---- worker
    def _worker(self):
        while True:
            with self.cv:
                while not self.queue:
                    self.cv.wait()
                jid = self.queue.pop(0)
                self.current = jid
            try:
                self._run(jid)
            except Exception as e:  # noqa: BLE001
                self._update(jid, status="failed", error=repr(e)[:300], finished=time.time())
            finally:
                with self.cv:
                    self.current, self.proc = None, None

    def _run(self, jid):
        j = self._read(jid)
        if j["status"] == "cancelled":
            return
        o = j["options"]
        if j.get("kind") == "revise":
            return self._run_revise(jid, j)
        if j.get("kind") == "artgen":
            return self._run_artgen(jid, j)
        if j.get("kind") == "theme":
            return self._run_pipeline_like(jid, theme_cmd() + [str(self.dir / jid / "request.json"), "--out", str(self.runs)])
        if j.get("kind") == "template":
            cmd = template_cmd() + [str(self.dir / jid / "spec.json"), "--out", str(self.runs)] + ([] if o.get("gates", True) else ["--no-gates"])
            return self._run_pipeline_like(jid, cmd)
        cmd = self.cmd + [str(self.dir / jid / "brief.json"), "--out", str(self.runs)]
        if o.get("model"):
            cmd += ["--model", o["model"]]
        if o.get("lang") in ("tr", "en"):
            cmd += ["--lang", o["lang"]]
        if o.get("no_judge"):
            cmd += ["--no-judge"]
        elif o.get("judge_model"):
            cmd += ["--judge-model", o["judge_model"]]
        if o.get("generate_assets"):
            cmd += ["--generate-assets"]
            if o.get("asset_style") in ("royal2d", "jelly2d", "2d", "3d"):
                cmd += ["--asset-style", o["asset_style"]]
        return self._run_pipeline_like(jid, cmd)

    def _run_pipeline_like(self, jid, cmd):
        """Runs a command that ends with `Rapor: <run>/report.md` (the brief pipeline and the template run) and records the result."""
        self._update(jid, status="running", started=time.time(), cmd=" ".join(shlex.quote(c) for c in cmd))
        logf = open(self.dir / jid / "log.txt", "wb")
        env = {**os.environ, "PYTHONUNBUFFERED": "1"}
        self.proc = subprocess.Popen(cmd, cwd=ROOT, stdout=logf, stderr=subprocess.STDOUT, env=env, start_new_session=True)
        code = self.proc.wait()
        logf.close()
        text = (self.dir / jid / "log.txt").read_text(encoding="utf-8", errors="replace")
        m = RUN_LINE.findall(text)
        cur = self._read(jid)
        if cur["status"] == "cancelled":
            self._update(jid, finished=time.time(), exit_code=code)
        elif code == 0 and m:
            rid = Path(m[-1].strip()).name
            man = self.runs / rid / "manifest.json"
            try:
                st = json.loads(man.read_text(encoding="utf-8")).get("status") if man.exists() else "ok"
                errs = (json.loads(man.read_text(encoding="utf-8")).get("errors") or []) if man.exists() else []
            except Exception:  # noqa: BLE001
                st, errs = "ok", []
            if st != "ok":          # even if it doesn't exit with error code, if generation fails, job is not 'done' (interface shows error)
                self._update(jid, status="failed", run_id=rid, finished=time.time(), exit_code=code, error=f"{st}: " + ("; ".join(errs)[:240] or "no playable was produced; see the log"))
            else:
                self._update(jid, status="done", run_id=rid, finished=time.time(), exit_code=code)
        else:
            tail = [ln for ln in text.strip().splitlines() if ln.strip()][-1:] or [""]
            self._update(jid, status="failed", run_id=Path(m[-1].strip()).name if m else None, finished=time.time(), exit_code=code, error=tail[0][:300])

    def _run_revise(self, jid, j):
        cmd = revise_cmd() + [str(self.runs / j["run_id"])]
        if (j.get("options") or {}).get("model"):
            cmd += ["--model", j["options"]["model"]]
        self._update(jid, status="running", started=time.time(), cmd=" ".join(shlex.quote(c) for c in cmd))
        logf = open(self.dir / jid / "log.txt", "wb")
        self.proc = subprocess.Popen(cmd, cwd=ROOT, stdout=logf, stderr=subprocess.STDOUT, env={**os.environ, "PYTHONUNBUFFERED": "1"}, start_new_session=True)
        code = self.proc.wait()
        logf.close()
        text = (self.dir / jid / "log.txt").read_text(encoding="utf-8", errors="replace")
        if self._read(jid)["status"] == "cancelled":
            self._update(jid, finished=time.time(), exit_code=code)
        elif code == 0:
            self._update(jid, status="done", finished=time.time(), exit_code=code)
        else:
            tail = [ln for ln in text.strip().splitlines() if ln.strip()][-1:] or [""]
            self._update(jid, status="failed", finished=time.time(), exit_code=code, error=tail[0][:300])

    def _run_artgen(self, jid, j):
        o = j.get("options") or {}
        base = int(o.get("seed_base") or 0)
        seeds_str = ",".join(str(i) for i in range(base + 1, base + int(o.get("seeds") or 3) + 1))
        cmd = artgen_cmd() + ["--pack", o["pack_id"], "--spec", str(self.dir / jid / "spec.json"),
                              "--style", o.get("style", "royal2d"), "--seeds", seeds_str,
                              "--workdir", str(self.dir / jid / "art")]
        if o.get("bg_hex"):
            cmd += ["--bg-hex", o["bg_hex"]]
        if o.get("replace"):
            cmd += ["--replace", o["replace"]]
        self._update(jid, status="running", started=time.time(), cmd=" ".join(shlex.quote(c) for c in cmd))
        logf = open(self.dir / jid / "log.txt", "wb")
        self.proc = subprocess.Popen(cmd, cwd=ROOT, stdout=logf, stderr=subprocess.STDOUT, env={**os.environ, "PYTHONUNBUFFERED": "1"}, start_new_session=True)
        code = self.proc.wait()
        logf.close()
        text = (self.dir / jid / "log.txt").read_text(encoding="utf-8", errors="replace")
        if self._read(jid)["status"] == "cancelled":
            self._update(jid, finished=time.time(), exit_code=code)
        elif code == 0:
            self._update(jid, status="done", finished=time.time(), exit_code=code)
        else:
            tail = [ln for ln in text.strip().splitlines() if ln.strip()][-1:] or [""]
            self._update(jid, status="failed", finished=time.time(), exit_code=code, error=tail[0][:300])

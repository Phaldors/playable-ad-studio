"""Studio server: the menu (production form, jobs, runs) + the M4 human approval UI. Usage: python review/server.py [port=8767] [runs_dir=runs]
Addresses: / (menu), /review (human approval). Production jobs are queued by review/jobs.py (one pipeline at a time). Standard library only; when run with the project's virtualenv the brief is validated with studio.brief.
It lists orchestrator outputs (runs/<game>-<digest>/), plays variants, shows warnings, and APPENDS decisions to runs/<run>/decisions.jsonl (history is kept).
A decision record also contains the warnings shown on screen at that moment, so how right the judge was can be measured afterwards (GET /api/export).
Security: it listens on 127.0.0.1 only and checks Host/Origin (see docs/SECURITY.md).

This file is only the HTTP layer: routes, request limits and status codes. The work is done elsewhere:
rundata.py (reading runs), packroutes.py (asset packs), glbpreview.py, and the studio/ package (balance, tweaker, adcopy, n8n, ...)."""
import functools
import json
import os
import re
import shutil
import sys
import threading
import time
import urllib.request
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import glbpreview  # noqa: E402
import jobs  # noqa: E402
import rundata  # noqa: E402
from packroutes import PackRoutes, assets_mod  # noqa: E402
from studio import ledger  # noqa: E402
from studio.endpoints import OLLAMA_URL  # noqa: E402

RUNS = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "runs"
RUN_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]*$")
VAR_RE = re.compile(r"^v\d{2,3}$")
DECISIONS = {"kabul", "revize", "ret"}
MAX_CONFIG_BYTES = 4_000_000
STATIC_MODULES = ["tap_score", "memory", "catch", "sort", "runner", "drag_drop", "match3", "bottle_sort"]
VISUAL_STYLES = [   # visual style presets: style words (to LLM) + suggested keys. No company name: described with style words.
    {"id": "glossy", "label": "Zengin ve parlak (mücevher, altın çerçeve)", "label_en": "Rich & glossy (jewels, gold trim)", "words": "rich glossy jewels, gold trim, deep gradients, polished and premium",
     "locks": {"preferred_style": "polished", "preferred_font": "fantasy", "preferred_scene": "castle"}},
    {"id": "hypercasual", "label": "Kalın konturlu hyper-casual", "label_en": "Bold-outline hyper-casual", "words": "bold outlined hyper-casual, thick dark outlines, bright and squishy",
     "locks": {"preferred_style": "chunky", "preferred_font": "chunky", "preferred_scene": "city"}},
    {"id": "candy", "label": "Sevimli yumuşak şeker", "label_en": "Cute soft candy", "words": "cute soft candy colors, sweet and friendly", "locks": {"preferred_style": "polished", "preferred_font": "rounded", "preferred_scene": "candy"}},
    {"id": "space", "label": "Uzay ve bilim kurgu", "label_en": "Space & sci-fi", "words": "space, sci-fi, glowing neon", "locks": {"preferred_style": "chunky", "preferred_font": "scifi", "preferred_scene": "space"}},
    {"id": "fantasy", "label": "Şato ve fantezi", "label_en": "Castle & fantasy", "words": "fantasy kingdom, castle, magical", "locks": {"preferred_style": "polished", "preferred_font": "fantasy", "preferred_scene": "castle"}},
    {"id": "ocean", "label": "Okyanus ve ferah", "label_en": "Fresh ocean", "words": "fresh ocean, calm and bright", "locks": {"preferred_style": "polished", "preferred_font": "rounded", "preferred_scene": "ocean"}},
    {"id": "desert", "label": "Çöl ve macera", "label_en": "Desert adventure", "words": "desert adventure, warm and energetic", "locks": {"preferred_style": "chunky", "preferred_font": "comic", "preferred_scene": "desert"}},
    {"id": "clean", "label": "Temiz ve modern", "label_en": "Clean & modern", "words": "clean modern minimal, soft shadows", "locks": {"preferred_style": "polished", "preferred_font": "rounded", "preferred_scene": "none"}},
]
OPTIONS_STATIC = {"style": ["polished", "chunky", "jelly"], "scene": ["none", "candy", "space", "forest", "ocean", "desert", "castle", "city"], "font": ["rounded", "chunky", "fantasy", "scifi", "comic"],
                  "character": ["none", "blob", "cat", "bear", "fox", "robot", "alien", "knight"]}
NEED_MODELS = {"gemma4:26b": "config yazımı (orkestratör)", "qwen3-vl:32b-instruct": "hook–oyun hakemi"}
UI_STATIC = {"/static/home.css": "text/css", "/static/home.js": "text/javascript"}
_MANAGER = None
_MLOCK = threading.Lock()


DEVELOPED_PRESETS = ("Magic Sort", "Gem Rush", "Merge Garden", "Block Blast")


def options():
    """Menu options. Module list comes from the registration system (newly added modules are visible automatically); static backup outside venv."""
    try:
        from studio import registry
        from studio.config import EXTERNAL, MODULES, reload_if_changed
        reload_if_changed()
        mods = [m for m in registry.menu(MODULES, EXTERNAL) if m["id"] in registry.OFFERED]
    except Exception:  # noqa: BLE001
        mods = [{"id": m, "label": m, "mechanic": "", "builtin": True} for m in STATIC_MODULES]
    return {"module": mods, "visual_styles": VISUAL_STYLES, **OPTIONS_STATIC}


def manager():
    """Single job manager (locked so concurrent first requests do not create two managers)."""
    global _MANAGER
    with _MLOCK:
        if _MANAGER is None or _MANAGER.runs != RUNS:
            _MANAGER = jobs.JobManager(RUNS)
        return _MANAGER


def validate_brief(raw):
    """(brief_dict, errors). full validation (pydantic) if studio.brief exists, otherwise basic check."""
    if not isinstance(raw, dict):
        return None, ["brief nesne olmalı"]
    try:
        from studio.brief import Brief
    except Exception:  # noqa: BLE001
        need = ["game_name", "genre", "audience", "tone", "core_mechanic", "cta_text"]
        miss = [k for k in need if not str(raw.get(k, "")).strip()]
        return (raw, [f"{k} boş" for k in miss]) if miss else (raw, [])
    try:
        return Brief.model_validate(raw).model_dump(), []
    except Exception as e:  # noqa: BLE001
        errs = getattr(e, "errors", lambda: [])()
        return None, [(".".join(str(x) for x in er["loc"]) + ": " + er["msg"]) if er.get("loc") else er["msg"] for er in errs] or [repr(e)[:200]]


def ollama_status():
    try:
        tags = json.load(urllib.request.urlopen(OLLAMA_URL + "/api/tags", timeout=2))["models"]
        have = {m["name"] for m in tags}
        return {"ollama": True, "models": sorted(have), "need": {k: {"ok": k in have, "for": v} for k, v in NEED_MODELS.items()}}
    except Exception:  # noqa: BLE001
        return {"ollama": False, "models": [], "need": {k: {"ok": False, "for": v} for k, v in NEED_MODELS.items()}}


def run_dir(rid):
    if not RUN_RE.match(rid or "") or ".." in (rid or ""):
        return None
    d = RUNS / rid
    return d if (d / "manifest.json").exists() else None


def _safe_id(value):
    return re.sub(r"[^A-Za-z0-9_-]", "", str(value or ""))


def errors_as_400(chars, repr_chars=0):
    """Any failure in the handler becomes 400 with a shortened message (the exception's repr if it has no message and `repr_chars` is set)."""
    def decorate(handler):
        @functools.wraps(handler)
        def guarded(self, *args):
            try:
                return handler(self, *args)
            except Exception as e:  # noqa: BLE001
                return self._send(400, {"error": str(e)[:chars] or repr(e)[:repr_chars]})
        return guarded
    return decorate


def submit_errors(handler):
    """For job submissions: a ValueError is a message written for the user, anything else is shown as it is."""
    @functools.wraps(handler)
    def guarded(self, *args):
        try:
            return handler(self, *args)
        except ValueError as e:
            return self._send(400, {"error": str(e)})
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": repr(e)[:150]})
    return guarded


class Server(ThreadingHTTPServer):
    """The default listen backlog is 5: the page fires ~20 requests at once on load and the overflow got connection resets."""
    request_queue_size = 128

    def handle_error(self, request, client_address):
        """A browser that leaves before a slow answer arrives (reload, closed tab) is normal: no traceback for it."""
        if not isinstance(sys.exc_info()[1], (BrokenPipeError, ConnectionResetError)):
            super().handle_error(request, client_address)


class H(PackRoutes, BaseHTTPRequestHandler):
    # Matched against the whole path; the groups become the handler's arguments. A path that matches nothing is 404.
    GET_ROUTES = (
        (r"/", "_home"),
        (r"/review", "_review_page"),
        (r"(/static/home\.(?:css|js))", "_ui_static"),
        (r"/(?:logo|favicon)\.svg", "_logo"),
        (r"/(?:favicon\.ico|apple-touch-icon(?:-precomposed)?\.png)", "_no_favicon"),
        (r"/ui-font/inter\.woff2", "_ui_font"),
        (r"/font/(rounded|chunky|fantasy|scifi|comic)\.woff2", "_game_font"),
        (r"/glb-preview/([a-z0-9-]+)/([a-f0-9]{10})", "_glb_preview"),
        (r"/api/artgen/status", "_artgen_status"),
        (r"/api/analytics", "_analytics"),
        (r"/api/metrics", "_metrics"),
        (r"/api/analytics/ua", "_ua_attribution"),
        (r"/api/analytics/ua/sample\.csv", "_ua_sample_csv"),
        (r"/api/rag/search", "_rag_search"),
        (r"/api/options", "_options"),
        (r"/api/presets", "_presets"),
        (r"/api/template-pools", "_template_pools"),
        (r"/api/template-thumb/([a-z0-9_]+)\.jpg", "_template_thumb"),
        (r"/api/status", "_status"),
        (r"/api/jobs", "_jobs"),
        (r"/api/job/([a-f0-9]{10})", "_job"),
        (r"/api/export", "_export_decisions"),
        (r"/api/runs", "_runs"),
        (r"/api/run/([^/]+)", "_run"),
        (r"/api/run/([^/]+)/brief", "_run_brief"),
        (r"/api/run/([A-Za-z0-9_-]+)/ab\.zip", "_ab_zip"),
        (r"/api/run/([A-Za-z0-9_-]+)/compliance/([A-Za-z0-9_-]+)", "_compliance"),
        (r"/api/run/([A-Za-z0-9_-]+)/export/([A-Za-z0-9_-]+)/([a-z0-9_]+)", "_export_network"),
        (r"/api/run/([A-Za-z0-9_-]+)/export-approved", "_export_approved"),
        (r"/api/run/([A-Za-z0-9_-]+)/thumb/(v\d{2,3})\.jpg", "_variant_thumb"),
        (r"/api/run/([A-Za-z0-9_-]+)/ledger", "_ledger"),
        (r"/api/run/([A-Za-z0-9_-]+)/config/([A-Za-z0-9_-]+)", "_variant_config"),
        (r"/api/run/([A-Za-z0-9_-]+)/video/([A-Za-z0-9_.-]+\.mp4)", "_video_file"),
        (r"/run/([^/]+)/report\.md", "_report"),
        (r"/run/([^/]+)/index\.html", "_run_index"),
        (r"/run/([^/]+)/variants/(v\d{2,3})\.html", "_variant_page"),
        (r"/run/([^/]+)/frames/(v\d+_\d\.png)", "_frame"),
    )
    POST_ROUTES = (
        (r"/api/decide", "_decide"),
        (r"/api/generate", "_generate"),
        (r"/api/theme-run", "_theme_run"),
        (r"/api/template-(plan|run)", "_template"),
        (r"/api/template-thumbs", "_make_template_thumbs"),
        (r"/api/brandkit", "_brandkit"),
        (r"/api/analytics/sql", "_analytics_sql"),
        (r"/api/analytics/ua/promote", "_ua_promote"),
        (r"/api/analytics/ua/upload", "_ua_upload"),
        (r"/api/analytics/ua/reset", "_ua_reset"),
        (r"/api/tweak/render", "_tweak_render"),
        (r"/api/tweak/save", "_tweak_save"),
        (r"/api/tweak/decision", "_tweak_decision"),
        (r"/api/tweak/rl-balance", "_tweak_balance"),
        (r"/api/tweak/n8n-workflow", "_tweak_n8n"),
        (r"/api/tweak/export-zip", "_tweak_export_zip"),
        (r"/api/tweak/qa", "_tweak_qa"),
        (r"/api/tweak/vlm-qa", "_tweak_vlm_qa"),
        (r"/api/tweak/vlm-fix", "_tweak_vlm_fix"),
        (r"/api/tweak/ai-hooks", "_tweak_ai_hooks"),
        (r"/api/ai/enhance-prompt", "_enhance_prompt"),
        (r"/api/job/([a-f0-9]{10})/cancel", "_cancel_job"),
        (r"/api/run/([A-Za-z0-9_-]+)/thumbs", "_make_run_thumbs"),
        (r"/api/run/([A-Za-z0-9_-]+)/difficulty/(v\d{2,3})", "_difficulty"),
        (r"/api/run/([A-Za-z0-9_-]+)/video", "_make_video"),
        (r"/api/run/([A-Za-z0-9_-]+)/revise", "_revise"),
        (r"/api/run/([A-Za-z0-9_.-]+)/delete", "_delete_run"),
    )

    # --- plumbing -------------------------------------------------------------

    def _guard(self) -> bool:
        """Prevents other websites from accessing the local server (CSRF and DNS rebinding): Host must be this server's address, Origin must be the same source if present,
        reject if the browser says 'cross-site' in state-changing requests. Server listens only on 127.0.0.1; this check closes attacks coming via the browser."""
        port = self.server.server_address[1]
        ports = {port, int(os.environ.get("STUDIO_PUBLIC_PORT") or port)}                   # Docker may publish the port under another number on the host
        hosts = {f"{h}:{p}" for h in ("127.0.0.1", "localhost") for p in ports}
        hosts |= {f"{n.strip().lower()}:{p}" for n in os.environ.get("STUDIO_ALLOWED_HOSTS", "").split(",") if n.strip() for p in ports}   # Docker: the n8n container calls "studio:8767"
        if (self.headers.get("Host") or "").lower() not in hosts:
            self._send(403, {"error": "unexpected Host header"}); return False
        origin = self.headers.get("Origin")
        if origin and origin.lower() not in {"http://" + h for h in hosts}:
            self._send(403, {"error": "cross-origin request refused"}); return False
        if self.command != "GET" and self.headers.get("Sec-Fetch-Site") == "cross-site":
            self._send(403, {"error": "cross-site request refused"}); return False
        return True

    def _send(self, code, body, ctype="application/json", sandbox=False):
        b = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype + ("; charset=utf-8" if ctype.startswith("text") or ctype == "application/json" else ""))
        self.send_header("Content-Length", str(len(b)))
        self.send_header("X-Content-Type-Options", "nosniff")
        if sandbox:                                            # generated playable cannot access studio source (script runs, no same-origin/cookie/API)
            self.send_header("Content-Security-Policy", "sandbox allow-scripts")
        if ctype in ("text/html", "text/css", "text/javascript"):
            self.send_header("Cache-Control", "no-store")      # interface updates should be visible immediately (no stale cache)
        self.end_headers()
        self.wfile.write(b)

    def _send_file(self, data, ctype, filename=None, max_age=None):
        """Binary answer: a download when `filename` is given, cacheable when `max_age` is given."""
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.send_header("Content-Length", str(len(data)))
        if max_age:
            self.send_header("Cache-Control", f"max-age={max_age}")
        self.end_headers()
        self.wfile.write(data)

    def _not_found(self):
        self._send(404, b"", "text/plain")

    def _send_run_file(self, rid, relative, ctype, sandbox=False):
        d = run_dir(rid)
        if d and (d / relative).exists():
            return self._send(200, (d / relative).read_bytes(), ctype, sandbox=sandbox)
        return self._not_found()

    def _body(self, limit, empty_ok=False) -> bytes:
        size = int(self.headers.get("Content-Length", 0))
        if not (0 if empty_ok else 1) <= size <= limit:
            raise AssertionError      # raised explicitly: an `assert` would disappear under `python -O`
        return self.rfile.read(size)

    def _json(self, limit):
        return json.loads(self._body(limit))

    def _query(self, name, default=None):
        return parse_qs(urlparse(self.path).query).get(name, [default])[0]

    def job_manager(self):
        return manager()

    def ollama_models(self):
        return ollama_status().get("models") or []

    def log_message(self, *a):
        pass

    def _dispatch(self, routes, path):
        for pattern, name in routes:
            if match := re.fullmatch(pattern, path):
                getattr(self, name)(*match.groups())
                return True
        return False

    def do_GET(self):
        if not self._guard():
            return
        path = urlparse(self.path).path
        if path.startswith(("/api/pack", "/asset/")) or path == "/api/asset-roles":
            self._get_pack_route(path)
        elif not self._dispatch(self.GET_ROUTES, path):
            self._not_found()

    def do_POST(self):
        if not self._guard():
            return
        if self.path.startswith("/api/pack"):
            self._post_pack_route()
        elif not self._dispatch(self.POST_ROUTES, self.path):
            self._send(404, {"error": "yok"})

    # --- pages and static files ------------------------------------------------

    def _home(self):
        self._send(200, (HERE / "home.html").read_bytes(), "text/html")

    def _review_page(self):
        self._send(200, (HERE / "ui.html").read_bytes(), "text/html")

    def _ui_static(self, path):                  # the page's stylesheet and script; the route is a fixed list, never a path from the request
        self._send(200, (HERE / "static" / path.rsplit("/", 1)[1]).read_bytes(), UI_STATIC[path])

    def _logo(self):
        self._send(200, (HERE / "logo.svg").read_bytes(), "image/svg+xml")

    def _no_favicon(self):
        self._send(204, b"", "text/plain")

    def _ui_font(self):
        self._send(200, (HERE / "fonts" / "inter.woff2").read_bytes(), "font/woff2")

    def _game_font(self, name):
        path = HERE.parent / "studio" / "assets" / "fonts" / f"{name}.woff2"
        if path.exists():
            self._send(200, path.read_bytes(), "font/woff2")
        else:
            self._send(404, {"error": "yok"})

    def _glb_preview(self, pack, asset):
        library = assets_mod()
        try:
            model = Path(library.asset_path(pack, asset)[0]).read_bytes()
        except Exception:  # noqa: BLE001  -- no library, no such asset, or unreadable file
            return self._send(404, b"3D model not found", "text/plain")
        engine = glbpreview.engine_files()
        if not engine:
            return self._send(404, b"3D preview engine unavailable", "text/plain")
        return self._send(200, glbpreview.page(model, *engine), "text/html")

    # --- menu, jobs and runs ----------------------------------------------------

    def _options(self):
        self._send(200, options())

    def _presets(self):
        items = json.loads((HERE / "presets.json").read_text())
        local = HERE / "presets.local.json"
        if local.exists():
            items = items + json.loads(local.read_text())
        items = [i for i in items if i.get("name_en", "").startswith(DEVELOPED_PRESETS)]   # frozen games' presets stay in the files, not in the list
        self._send(200, items)

    def _template_pools(self):
        from studio import templaterun as TR
        module = self._query("module", "")
        if module not in TR.MODULES:
            return self._send(404, {"error": "unknown template"})
        return self._send(200, {"module": module, "pools": TR.pools(module, self._query("language", "en")), "max": TR.MAX_TEMPLATE_VARIANTS,
                                "palettes": TR.V.PALETTES, "example": (TR.EXAMPLES[module].get("texts") or {})})

    def _status(self):
        self._send(200, {**ollama_status(), **manager().busy()})

    def _jobs(self):
        self._send(200, [{k: v for k, v in j.items() if k != "log"} for j in manager().list()])

    def _job(self, job_id):
        try:
            offset = max(0, int(self._query("offset", 0) or 0))
        except ValueError:
            return self._send(400, {"error": "offset must be an integer"})
        job = manager().get(job_id, offset)
        return self._send(200, job) if job else self._send(404, {"error": "yok"})

    def _cancel_job(self, job_id):
        self._send(200, {"ok": manager().cancel(job_id)})

    def _runs(self):
        self._send(200, rundata.run_list(RUNS))

    def _run(self, rid):
        d = run_dir(rid)
        if d:
            self._send(200, rundata.run_view(d, rid))
        else:
            self._send(404, {"error": "yok"})

    def _difficulty(self, rid, variant):
        d = run_dir(rid)
        if not d or not (d / "variants" / f"{variant}.config.json").exists():
            return self._send(404, {"error": "variant not found"})
        from studio import difficulty
        try:
            return self._send(200, {"ok": True, "difficulty": difficulty.measure_variant(d, variant)})
        except Exception as e:  # noqa: BLE001
            return self._send(200, {"ok": False, "error": f"playing the level failed: {str(e)[:160]}"})

    def _run_brief(self, rid):
        d = run_dir(rid)
        if not d:
            return self._not_found()
        path = d / "brief.json"
        return self._send(200, json.loads(path.read_text())) if path.exists() else self._send(404, {"error": "brief yok"})

    def _report(self, rid):
        self._send_run_file(rid, "report.md", "text/plain")

    def _run_index(self, rid):                   # the main game of a run that has no variants (it did not pass the gates)
        self._send_run_file(rid, "index.html", "text/html", sandbox=True)

    def _variant_page(self, rid, variant):
        self._send_run_file(rid, f"variants/{variant}.html", "text/html", sandbox=True)

    def _frame(self, rid, name):
        self._send_run_file(rid, f"review/frames/{name}", "image/png")

    def _variant_config(self, rid, variant):
        d = run_dir(rid)
        path = d and (d / "variants" / f"{variant}.config.json")
        if not path or not path.exists():
            return self._send(404, {"error": "config not found"})
        return self._send(200, json.loads(path.read_text(encoding="utf-8")))

    def _ledger(self, rid):
        d = run_dir(rid)
        if not d:
            return self._send(404, {"error": "run not found"})
        return self._send(200, ledger.verify(d / "decisions.jsonl"))

    def _send_thumb(self, path):
        if not path or not path.exists():
            return self._send(404, {"error": "no thumbnail yet"})
        return self._send_file(path.read_bytes(), "image/jpeg", max_age=3600)

    def _template_thumb(self, module):
        from studio import thumbs
        self._send_thumb(thumbs.template_thumb_path(RUNS, module))

    def _variant_thumb(self, rid, variant):
        from studio import thumbs
        d = run_dir(rid)
        self._send_thumb(d and thumbs.thumb_path(d, variant))

    def _make_template_thumbs(self):
        from studio import thumbs
        self._send(200, {"missing": thumbs.start_templates_background(RUNS)})

    def _make_run_thumbs(self, rid):
        d = run_dir(rid)
        if not d:
            return self._send(404, {"error": "run not found"})
        from studio import thumbs
        return self._send(200, {"missing": thumbs.start_background(d)})

    def _video_file(self, rid, name):
        d = run_dir(rid)
        path = d and (d / "videos" / name)
        if not path or not path.exists():
            return self._send(404, {"error": "video not found"})
        return self._send_file(path.read_bytes(), "video/mp4", filename=path.name if self._query("dl") == "1" else None)

    @errors_as_400(200)
    def _delete_run(self, rid):
        d = run_dir(rid)
        if not d:
            return self._send(404, {"error": "run not found"})
        if any(j.get("run_id") == d.name and j.get("status") in ("running", "queued") for j in manager().list()):
            return self._send(409, {"error": "bu run için çalışan bir iş var"})
        trash = RUNS / "_trash"
        trash.mkdir(exist_ok=True)
        target = trash / f"{d.name}-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        try:
            shutil.move(str(d), str(target))
        except Exception:  # noqa: BLE001
            shutil.rmtree(d, ignore_errors=True)
        return self._send(200, {"ok": True, "trash": target.name})

    # --- starting work ----------------------------------------------------------

    @submit_errors
    def _generate(self):
        request = self._json(30000)
        brief, errors = validate_brief(request.get("brief"))
        if errors:
            return self._send(400, {"error": "brief geçersiz", "details": errors})
        chosen = request.get("options") or {}
        job = manager().submit(brief, {k: chosen.get(k) for k in ("model", "judge_model", "no_judge", "lang", "generate_assets", "asset_style")})
        return self._send(200, {"ok": True, "id": job["id"]})

    @submit_errors
    def _theme_run(self):
        body = self._json(4000)
        job = manager().submit_theme(body.get("theme"), body.get("module") or "cannon_smash")
        self._send(200, {"ok": True, "id": job["id"]})

    def _template(self, action):
        from studio import templaterun as TR
        try:
            request = self._json(30000)
            spec = TR.normalise_spec(request.get("spec"))
            plan = TR.plan(spec)
            if action == "plan":
                return self._send(200, {"ok": True, **plan})
            job = manager().submit_template(spec, gates=(request.get("options") or {}).get("gates", True) is not False)
        except TR.SpecError as e:
            return self._send(400, {"error": str(e)})
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": repr(e)[:150]})
        return self._send(200, {"ok": True, "id": job["id"], **plan})

    def _revise(self, rid):
        d = run_dir(rid)
        if not d:
            return self._send(404, {"error": "yok"})
        count = len(ledger.pending_revisions(d))
        if not count:
            return self._send(400, {"error": "no pending revision requests"})
        job = manager().submit_revise(d.name)
        return self._send(200, {"ok": True, "id": job["id"], "pending": count})

    @errors_as_400(260, repr_chars=200)
    def _make_video(self, rid):
        d = run_dir(rid)
        if not d:
            return self._send(404, {"error": "run not found"})
        raw = self._body(4000, empty_ok=True)
        request = json.loads(raw) if raw else {}
        variant = _safe_id(request.get("variant") or "v00")
        page = d / "variants" / f"{variant}.html"
        if not page.exists():
            return self._send(404, {"error": f"variant {variant} not found"})
        from studio import tweaker
        return self._send(200, tweaker.render_video(d, page, variant, request))

    # --- review decisions and export --------------------------------------------

    def _decide(self):
        try:
            request = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            d = run_dir(request["run"])
            if not (d and VAR_RE.match(request["variant"]) and request["decision"] in DECISIONS):
                raise AssertionError
            row = rundata.decision_row(d, request)
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": repr(e)[:150]})
        ledger.append(d / "decisions.jsonl", row)
        return self._send(200, {"ok": True})

    def _export_decisions(self):
        rows = rundata.export_rows(RUNS)
        self._send(200, {"rows": rows, "uyari_uyumu": rundata.agreement(rows)})

    def _variant_html(self, rid, variant):
        """(run folder, HTML text) of a variant, or (None, None) after answering 404."""
        d = run_dir(rid)
        path = d and (d / "variants" / f"{variant}.html")
        if not path or not path.exists():
            self._send(404, {"error": "variant not found"})
            return None, None
        return d, path.read_text(encoding="utf-8", errors="replace")

    def _compliance(self, rid, variant):
        d, html = self._variant_html(rid, variant)
        if d:
            from studio import export as EX
            self._send(200, {"networks": EX.check_all_networks(html, store_url=self._query("store_url"))})

    def _export_network(self, rid, variant, network):
        d, html = self._variant_html(rid, variant)
        if not d:
            return
        from studio import export as EX
        stem, store_url = f"{d.name}_{variant}", self._query("store_url")
        try:
            if network == "all":
                data, _ = EX.export_all_zip(html, stem=stem, store_url=store_url)
                filename, mime = f"{stem}_ad_networks.zip", "application/zip"
            else:
                data, filename, mime, _ = EX.export_bundle(html, network, stem=stem, store_url=store_url)
        except ValueError as e:
            return self._send(400, {"error": str(e)})
        self._send_file(data, mime, filename=filename)

    def _export_approved(self, rid):
        d = run_dir(rid)
        if not d:
            return self._send(404, {"error": "run not found"})
        from studio import export as EX
        items = rundata.approved_variants(d, VAR_RE)
        network = self._query("network", "all") or "all"
        try:
            data, _ = EX.export_batch_zip(items, None if network == "all" else [network], stem=d.name, store_url=self._query("store_url"))
        except ValueError as e:
            return self._send(400, {"error": str(e) if items else "no approved variants in this run yet"})
        return self._send_file(data, "application/zip", filename=f"{d.name}_approved_{network}.zip")

    def _ab_zip(self, rid):
        """Single-axis A/B package (zip) from the selected run's main config. No gate check (slow): those who want it run `python -m studio.ab <run> --check`."""
        d = run_dir(rid)
        if not d:
            return self._not_found()
        try:
            from studio.ab import export_run_zip
            data = export_run_zip(d)
        except FileNotFoundError:
            return self._send(404, {"error": "bu run'da ana varyant yok"})
        except Exception as e:  # noqa: BLE001
            return self._send(500, {"error": repr(e)[:200]})
        return self._send_file(data, "application/zip", filename=f"{d.name}-ab.zip")

    # --- Tweaker ------------------------------------------------------------------

    def _tweak_render(self):
        from pydantic import ValidationError
        from studio import tweaker
        try:
            request = self._json(MAX_CONFIG_BYTES)
            html = tweaker.render_preview(request.get("config"), request.get("network"), request.get("store_url"))
            self._send(200, {"ok": True, "html": html, "size_kb": tweaker.size_kb(html)})
        except ValidationError as e:
            self._send(400, {"error": tweaker.validation_message(e)})
        except Exception as e:  # noqa: BLE001
            self._send(400, {"error": str(e)[:260] or repr(e)[:200]})

    @errors_as_400(260)
    def _tweak_save(self):
        request = self._json(MAX_CONFIG_BYTES)
        as_new = bool(request.get("as_new"))
        variant = _safe_id(request.get("variant"))
        d = run_dir(str(request.get("run_id") or ""))
        if not d or (not as_new and not variant):
            return self._send(404, {"error": "run or variant not found"})
        from studio import tweaker
        return self._send(200, {"ok": True, **tweaker.save_variant(d, tweaker.parse_config(request.get("config")), variant, as_new)})

    @errors_as_400(200)
    def _tweak_decision(self):
        request = self._json(8000)
        d = run_dir(str(request.get("run_id") or ""))
        variant = _safe_id(request.get("variant"))
        decision = str(request.get("decision") or "").lower()
        if not d or not variant or decision not in ("approved", "rejected", "onay", "red"):
            return self._send(400, {"error": "invalid run, variant, or decision"})
        record = {"variant": variant, "decision": "onay" if decision in ("approved", "onay") else "red",
                  "note": str(request.get("note") or "")[:200], "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
        ledger.append(d / "decisions.jsonl", record)
        return self._send(200, {"ok": True, "decision": record, "decisions": ledger.latest_decisions(d)})

    @errors_as_400(260)
    def _tweak_balance(self):
        from studio import balance
        request = self._json(MAX_CONFIG_BYTES)
        self._send(200, balance.evaluate(dict(request.get("config") or {}), str(request.get("action") or "eval"),
                                         str(request.get("target") or "sweet_spot")))

    @errors_as_400(260)
    def _tweak_n8n(self):
        from studio import n8n
        request = self._json(MAX_CONFIG_BYTES)
        base_url = str(request.get("base_url") or os.environ.get("N8N_STUDIO_URL") or "http://127.0.0.1:8767")
        workflow = n8n.build_workflow(dict(request.get("config") or {}), str(request.get("run_id") or "demo-run"), str(request.get("variant") or "v00"),
                                      base_url.rstrip("/").replace("://localhost", "://127.0.0.1"))
        self._send(200, {"ok": True, "workflow": workflow})

    @errors_as_400(260)
    def _tweak_export_zip(self):
        from studio import tweaker
        request = self._json(MAX_CONFIG_BYTES)
        config = tweaker.parse_config(request.get("config"))
        data = tweaker.networks_zip(config, request.get("store_url"), request.get("rl_report") or {})
        self._send_file(data, "application/zip", filename=f"{config.module}_all_networks.zip")

    @errors_as_400(260)
    def _tweak_qa(self):
        from studio import tweaker
        request = self._json(MAX_CONFIG_BYTES)
        self._send(200, {"ok": True, **tweaker.check_in_chrome(tweaker.parse_config(request.get("config")))})

    def _ollama_or_503(self):
        """The installed model names, or None after answering that Ollama is not running."""
        status = ollama_status()
        if not status.get("ollama"):
            self._send(503, {"error": "Local Ollama is not reachable (set OLLAMA_HOST if it is not on 127.0.0.1:11434)"})
            return None
        return status.get("models") or []

    def _chat_model(self):
        models = self._ollama_or_503()
        if models is None:
            return None
        from studio import adcopy
        model = adcopy.pick_chat_model(models)
        if not model:
            self._send(400, {"error": "No chat model available in Ollama"})
        return model

    @errors_as_400(260)
    def _tweak_vlm_qa(self):
        started = time.time()
        from studio import tweaker, vlmqa
        config = tweaker.parse_config(self._json(MAX_CONFIG_BYTES).get("config"))
        models = self._ollama_or_503()
        if models is None:
            return
        model = vlmqa.pick_model(models)
        if not model:
            return self._send(400, {"error": "No vision model found in Ollama (install gemma4:26b or qwen3-vl:32b)"})
        result = vlmqa.audit_config(config, model)
        self._send(200, {"ok": True, "model": model, "elapsed_sec": round(time.time() - started, 1), **result})

    @errors_as_400(260)
    def _tweak_vlm_fix(self):
        started = time.time()
        from studio import adcopy
        request = self._json(MAX_CONFIG_BYTES)
        model = self._chat_model()
        if model:
            result = adcopy.fix_config(model, dict(request.get("config") or {}), dict(request.get("audit") or {}))
            self._send(200, {"ok": True, "model": model, "elapsed_sec": round(time.time() - started, 1), **result})

    @errors_as_400(260)
    def _tweak_ai_hooks(self):
        started = time.time()
        from studio import adcopy
        request = self._json(MAX_CONFIG_BYTES)
        config = dict(request.get("config") or {})
        language = str(request.get("language") or config.get("language") or "en").strip().lower()
        model = self._chat_model()
        if model:
            variants = adcopy.ad_hooks(model, config, language)
            self._send(200, {"ok": True, "model": model, "language": language, "elapsed_sec": round(time.time() - started, 1), "variants": variants})

    @errors_as_400(200)
    def _enhance_prompt(self):
        from studio import adcopy
        request = self._json(8000)
        idea = str(request.get("prompt") or "").strip()
        if not idea:
            return self._send(400, {"error": "prompt is empty"})
        enhanced, engine = adcopy.enhance_prompt(idea, str(request.get("role") or "tile").strip().lower(),
                                                 str(request.get("style") or "royal2d").strip().lower())
        return self._send(200, {"ok": True, "enhanced": enhanced, "engine": engine})

    # --- art, analytics and simulators ------------------------------------------

    def _artgen_status(self):
        from studio import artgen
        ready, info = artgen.mflux_ready()
        self._send(200, {"ready": ready, "info": info, "styles": list(artgen.STYLES)})

    @errors_as_400(200, repr_chars=150)
    def _brandkit(self):
        kit = self._json(4000)
        from studio import brandkit
        fields = brandkit.to_brief_fields(kit)
        self._send(200, {"brand_theme": fields["brand_theme"], "adjusted": fields["adjusted"]})

    @errors_as_400(240)
    def _metrics(self):
        from studio import metrics
        self._send(200, metrics.compute(RUNS))

    def _analytics(self):
        from studio import analytics
        self._send(200, analytics.compute_dashboard(RUNS))

    def _ua_attribution(self):
        from studio import analytics
        self._send(200, analytics.compute_ua_attribution(RUNS))

    def _ua_sample_csv(self):
        from studio import analytics
        data = analytics.sample_ua_csv(RUNS).encode("utf-8")
        self._send_file(data, "text/csv; charset=utf-8", filename="ua_events_sample.csv")

    @errors_as_400(260)
    def _analytics_sql(self):
        request = self._json(8000)
        from studio import analytics
        self._send(200, analytics.run_readonly_sql(RUNS, request.get("sql") or ""))

    @errors_as_400(260)
    def _ua_promote(self):
        from studio import analytics
        self._send(200, analytics.promote_ua_winners(RUNS))

    @errors_as_400(260)
    def _ua_upload(self):
        text = self._body(2_000_000).decode("utf-8", errors="replace")
        from studio import analytics
        self._send(200, analytics.ingest_ua_csv(RUNS, text))

    @errors_as_400(260)
    def _ua_reset(self):
        from studio import analytics
        self._send(200, analytics.reset_ua_csv(RUNS))

    def _rag_search(self):
        from studio import rag
        query = self._query("q", "")
        docs = rag.load_winners(RUNS)
        memory = rag.CreativeMemory(docs, embedder=rag.ollama_embed)
        hits = memory.search(query, top_k=5) if query.strip() else []
        self._send(200, {"indexed": len(docs), "mode": memory.mode, "hits": hits})


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8767
    print(f"İnceleme: http://localhost:{port}  (runs: {RUNS})", flush=True)
    # Loopback only by default. In Docker, STUDIO_HOST=0.0.0.0 lets the port mapping reach it (compose publishes it on 127.0.0.1 of the host only).
    Server((os.environ.get("STUDIO_HOST", "127.0.0.1"), port), H).serve_forever()

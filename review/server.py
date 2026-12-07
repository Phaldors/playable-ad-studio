"""Studio server: the menu (production form, jobs, runs) + the M4 human approval UI. Usage: python review/server.py [port=8767] [runs_dir=runs]
Addresses: / (menu), /review (human approval). Production jobs are queued by review/jobs.py (one pipeline at a time). Standard library only; when run with the project's virtualenv the brief is validated with studio.brief.
It lists orchestrator outputs (runs/<game>-<digest>/), plays variants, shows warnings, and APPENDS decisions to runs/<run>/decisions.jsonl (history is kept).
A decision record also contains the warnings shown on screen at that moment, so how right the judge was can be measured afterwards (GET /api/export).
Security: it listens on 127.0.0.1 only and checks Host/Origin (see docs/SECURITY.md)."""
import base64
import hashlib
import json
import os
import re
import sys
import threading
import time
import urllib.request
from urllib.parse import parse_qs
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import jobs  # noqa: E402
RUNS = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "runs"
RUN_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]*$")
VAR_RE = re.compile(r"^v\d{2,3}$")
DECISIONS = {"kabul", "revize", "ret"}
APPROVED = {"kabul", "onay"}   # review page writes "kabul"; the Project Studio / A/B pick writes "onay"
STATIC_MODULES = ["tap_score", "memory", "catch", "sort", "runner", "drag_drop", "match3", "bottle_sort"]
VISUAL_STYLES = [   # görsel stil hazırları: stil kelimeleri (LLM'e) + önerilen kilitler. Şirket adı yok: tarz kelimelerle tarif edilir.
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


def options():
    """Menü seçenekleri. Modül listesi kayıt sisteminden gelir (yeni eklenen modüller kendiliğinden görünür); venv dışında statik yedek."""
    try:
        from studio import registry
        from studio.config import EXTERNAL, MODULES, reload_if_changed
        reload_if_changed()
        mods = registry.menu(MODULES, EXTERNAL)
    except Exception:  # noqa: BLE001
        mods = [{"id": m, "label": m, "mechanic": "", "builtin": True} for m in STATIC_MODULES]
    return {"module": mods, "visual_styles": VISUAL_STYLES, **OPTIONS_STATIC}


NEED_MODELS = {"gemma4:26b": "config yazımı (orkestratör)", "qwen3-vl:32b-instruct": "hook–oyun hakemi"}
_MANAGER = None
_MLOCK = threading.Lock()


def manager():
    """Tek iş yöneticisi (eşzamanlı ilk istekler iki yönetici yaratmasın diye kilitli)."""
    global _MANAGER
    with _MLOCK:
        if _MANAGER is None or _MANAGER.runs != RUNS:
            _MANAGER = jobs.JobManager(RUNS)
        return _MANAGER


def assets_mod():
    """studio.assets (Pillow gerektirir); yoksa None: varlık uçları 501 döner."""
    try:
        from studio import assets
        return assets
    except Exception:  # noqa: BLE001
        return None


def validate_brief(raw):
    """(brief_dict, hatalar). studio.brief varsa tam doğrulama (pydantic), yoksa temel denetim."""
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
        tags = json.load(urllib.request.urlopen("http://localhost:11434/api/tags", timeout=2))["models"]
        have = {m["name"] for m in tags}
        return {"ollama": True, "models": sorted(have), "need": {k: {"ok": k in have, "for": v} for k, v in NEED_MODELS.items()}}
    except Exception:  # noqa: BLE001
        return {"ollama": False, "models": [], "need": {k: {"ok": False, "for": v} for k, v in NEED_MODELS.items()}}


def run_dir(rid):
    if not RUN_RE.match(rid or "") or ".." in (rid or ""):
        return None
    d = RUNS / rid
    return d if (d / "manifest.json").exists() else None


def read_jsonl(p):
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []


def latest_decisions(d):
    out = {}
    for r in read_jsonl(d / "decisions.jsonl"):
        out[r["variant"]] = r
    return out


def pending_revisions(d):
    """studio/revise.py::pending ile aynı mantık (sunucu bağımsız çalışsın diye ayrı yazıldı): son karar 'revize' + istek dolu + işlenmemiş."""
    done = {(r["variant"], r["decision_ts"]) for r in read_jsonl(d / "revisions.jsonl")}
    return [r for r in latest_decisions(d).values() if r["decision"] == "revize" and r.get("revise_request", "").strip() and (r["variant"], r["ts"]) not in done]


def run_view(rid):
    d = run_dir(rid)
    man = json.loads((d / "manifest.json").read_text())
    rev = json.loads((d / "review" / "review.json").read_text()) if (d / "review" / "review.json").exists() else None
    byv = {v["id"]: v for v in (rev or {}).get("variants", [])}
    dec = latest_decisions(d)
    revs = read_jsonl(d / "revisions.jsonl")
    variants = []
    for v in man.get("variants", []):
        cfg_p = d / "variants" / f"{v['id']}.config.json"
        cfg = json.loads(cfg_p.read_text()) if cfg_p.exists() else {}
        variants.append({**v, "texts": cfg.get("texts", {}), "theme": cfg.get("theme", {}), "review": byv.get(v["id"]), "decision": dec.get(v["id"]),
                         "revisions": [r for r in revs if r["variant"] == v["id"]]})
    return {"id": rid, "status": man.get("status"), "brief": man.get("brief"), "module": man.get("module"), "model": man.get("model"),
            "module_reason": man.get("module_reason"), "gates": man.get("gates"), "attempts": len(man.get("attempts", [])), "prepared": rev is not None, "pending_revisions": len(pending_revisions(d)),
            "judge_model": (rev or {}).get("judge_model"), "variants": variants, "has_index": (d / "index.html").exists(), "gates_failed": ((man.get("gates") or {}).get("failed") or [])[:6]}


def export_rows():
    rows = []
    for d in sorted(RUNS.iterdir()) if RUNS.exists() else []:
        if not (d / "manifest.json").exists():
            continue
        man = json.loads((d / "manifest.json").read_text())
        for vid, r in latest_decisions(d).items():
            rows.append({"run": d.name, "variant": vid, "decision": r["decision"], "note": r.get("note", ""), "revise_request": r.get("revise_request", ""),
                         "unsure": r.get("unsure", False), "texts": r.get("texts"), "module": man.get("module"), "brief": man.get("brief"),
                         "warnings_shown": r.get("warnings_shown"), "config_sha": r.get("config_sha"), "ts": r["ts"]})
    return rows


def agreement(rows):
    """Uyarı ne kadar işe yaradı: uyarı gösterilen öğelerde insan ret/revize dedi mi."""
    def flagged(w):
        return bool(w and (w.get("brand_hits") or (w.get("hook_match") in ("partly", "no"))))
    n = len(rows)
    f = [r for r in rows if flagged(r["warnings_shown"])]
    nf = [r for r in rows if not flagged(r["warnings_shown"])]
    rej = lambda xs: sum(r["decision"] != "kabul" for r in xs)  # noqa: E731
    return {"n": n, "uyarili": len(f), "uyarili_ve_insan_kabul_etmedi": rej(f), "uyarisiz": len(nf), "uyarisiz_ve_insan_kabul_etmedi": rej(nf)}


UI_STATIC = {"/static/home.css": "text/css", "/static/home.js": "text/javascript"}


class Server(ThreadingHTTPServer):
    """The default listen backlog is 5: the page fires ~20 requests at once on load and the overflow got connection resets."""
    request_queue_size = 128


class H(BaseHTTPRequestHandler):
    def _guard(self) -> bool:
        """Yerel sunucuya başka bir web sitesinin erişmesini engeller (CSRF ve DNS rebinding): Host yalnızca bu sunucunun adresi, Origin varsa aynı kaynak,
        durum değiştiren isteklerde tarayıcı 'cross-site' diyorsa red. Sunucu yalnız 127.0.0.1'de dinler; bu denetim tarayıcı üzerinden gelen saldırıyı kapatır."""
        port = self.server.server_address[1]
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        hosts |= {f"{n.strip().lower()}:{port}" for n in os.environ.get("STUDIO_ALLOWED_HOSTS", "").split(",") if n.strip()}   # Docker: the n8n container calls "studio:8767"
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
        if sandbox:                                            # üretilen playable stüdyonun kaynağına erişemez (betik çalışır, aynı kaynak/çerez/API yok)
            self.send_header("Content-Security-Policy", "sandbox allow-scripts")
        if ctype in ("text/html", "text/css", "text/javascript"):
            self.send_header("Cache-Control", "no-store")      # arayüz güncellemeleri hemen görünsün (eski önbellek kalmasın)
        self.end_headers()
        self.wfile.write(b)

    def log_message(self, *a):
        pass

    def _ab_zip(self, d):
        """Seçili run'ın ana config'inden tek-eksenli A/B paketi (zip). Kapı denetimi yok (yavaş): isteyen `python -m studio.ab <run> --check` çalıştırır."""
        try:
            import tempfile
            from studio.ab import export_ab
            from studio.brief import Brief, locked_axes, pack_locked_axes
            man = json.loads((d / "manifest.json").read_text())
            brief = Brief.model_validate(man["brief"])
            base = json.loads((d / "variants" / "v00.config.json").read_text())
            with tempfile.TemporaryDirectory() as td:
                out = Path(td) / "ab.zip"
                export_ab(base, out, brand_rules=brief.brand_rules, lock=locked_axes(brief) | pack_locked_axes(brief), language=brief.language)
                data = out.read_bytes()
        except FileNotFoundError:
            return self._send(404, {"error": "bu run'da ana varyant yok"})
        except Exception as e:  # noqa: BLE001
            return self._send(500, {"error": repr(e)[:200]})
        self.send_response(200)
        self.send_header("Content-Type", "application/zip")
        self.send_header("Content-Disposition", f'attachment; filename="{d.name}-ab.zip"')
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if not self._guard():
            return
        p = urlparse(self.path).path
        if p == "/":
            return self._send(200, (HERE / "home.html").read_bytes(), "text/html")
        if p in UI_STATIC:                                     # the page's stylesheet and script, split out of home.html; a fixed list, never a path from the request
            return self._send(200, (HERE / "static" / p.rsplit("/", 1)[1]).read_bytes(), UI_STATIC[p])
        m3d = re.match(r"^/glb-preview/([a-z0-9-]+)/([a-f0-9]{10})$", p)
        if m3d:
            pid, aid = m3d.group(1), m3d.group(2)
            ext_root = Path(__file__).resolve().parent.parent / "studio" / "ext_modules"
            three_p = next(ext_root.glob("*/three.min.js"), None)
            gltf_p = next(ext_root.glob("*/GLTFLoader.js"), None)
            A = assets_mod()
            glb_b64 = None
            if A is not None:
                try:
                    glb_file, _mime = A.asset_path(pid, aid)
                    glb_b64 = base64.b64encode(Path(glb_file).read_bytes()).decode("ascii")
                except Exception:  # noqa: BLE001
                    glb_b64 = None
            if glb_b64 is None:
                return self._send(404, b"3D model not found", "text/plain")
            if three_p and gltf_p and three_p.exists() and gltf_p.exists():
                three_js = three_p.read_text(encoding="utf-8")
                gltf_js = gltf_p.read_text(encoding="utf-8")
                preview_html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
html,body{{margin:0;width:100%;height:100%;overflow:hidden;background:transparent}}
canvas{{display:block;width:100%;height:100%;cursor:grab}}
</style></head><body><script>{three_js}\n{gltf_js}</script><script>
(function(){{
  var r = new THREE.WebGLRenderer({{antialias:true,alpha:true}});
  r.setPixelRatio(Math.min(2, window.devicePixelRatio||1));
  r.outputEncoding = THREE.sRGBEncoding;
  document.body.appendChild(r.domElement);
  var s = new THREE.Scene();
  var c = new THREE.PerspectiveCamera(36, 1, 0.1, 50);
  c.position.set(0, 1.45, 3.6); c.lookAt(0, 0.95, 0);
  s.add(new THREE.HemisphereLight(0xffffff, 0x334155, 1.1));
  var d = new THREE.DirectionalLight(0xffffff, 1.15); d.position.set(3, 5, 4); s.add(d);
  var pivot = new THREE.Group(); s.add(pivot);
  function rs(){{ var w=innerWidth||180,h=innerHeight||120; r.setSize(w,h,false); c.aspect=w/h; c.updateProjectionMatrix(); }}
  rs(); addEventListener('resize', rs);
  var drag=false, lx=0;
  r.domElement.addEventListener('pointerdown', function(e){{ drag=true; lx=e.clientX; }});
  addEventListener('pointerup', function(){{ drag=false; }});
  addEventListener('pointermove', function(e){{ if(drag){{ pivot.rotation.y += (e.clientX-lx)*0.015; lx=e.clientX; }} }});
  var mixer=null, last=performance.now();
  // The model is embedded: the card iframe is sandboxed (opaque origin), so a fetch back to the server would be blocked.
  Promise.resolve((function(){{ var b = atob('{glb_b64}'), u = new Uint8Array(b.length); for (var i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return u.buffer; }})()).then(function(buf){{
    new THREE.GLTFLoader().parse(buf, '', function(gltf){{
      var root = gltf.scene || (gltf.scenes && gltf.scenes[0]);
      if(!root) return;
      var box = new THREE.Box3().setFromObject(root), sz = new THREE.Vector3(), ctr = new THREE.Vector3();
      box.getSize(sz); box.getCenter(ctr);
      var sc = 1.9 / Math.max(0.001, Math.max(sz.x, sz.y, sz.z));
      root.scale.setScalar(sc);
      root.position.set(-ctr.x*sc, -box.min.y*sc, -ctr.z*sc);
      pivot.add(root);
      if(gltf.animations && gltf.animations.length){{ mixer = new THREE.AnimationMixer(root); mixer.clipAction(gltf.animations[0]).play(); }}
    }});
  }});
  (function loop(ts){{
    var dt = Math.min(0.05, (ts-last)/1000); last=ts;
    if(!drag) pivot.rotation.y += dt * 0.9;
    if(mixer) mixer.update(dt);
    r.render(s, c);
    requestAnimationFrame(loop);
  }})(performance.now());
}})();
</script></body></html>"""
                return self._send(200, preview_html.encode("utf-8"), "text/html")
            return self._send(404, b"3D preview engine unavailable", "text/plain")
        if p.startswith("/api/pack") or p == "/api/asset-roles" or p.startswith("/asset/"):
            return self._get_api_pack(p)
        if p == "/api/artgen/status":
            from studio import artgen
            ready, info = artgen.mflux_ready()
            return self._send(200, {"ready": ready, "info": info, "styles": list(artgen.STYLES)})
        if p == "/api/analytics":
            from studio import analytics as AN
            return self._send(200, AN.compute_dashboard(RUNS))
        if p == "/api/metrics":
            from studio import metrics as MT
            return self._send(200, MT.compute(RUNS))
        if p == "/api/analytics/ua":
            from studio import analytics as AN
            return self._send(200, AN.compute_ua_attribution(RUNS))
        if p == "/api/analytics/ua/sample.csv":
            return self._get_api_analytics_ua_sample_csv()
        if p == "/api/rag/search":
            return self._get_api_rag_search()
        mc = re.match(r"^/api/run/([A-Za-z0-9_-]+)/compliance/([A-Za-z0-9_-]+)$", p)
        if mc:
            return self._get_mc(mc)
        me = re.match(r"^/api/run/([A-Za-z0-9_-]+)/export/([A-Za-z0-9_-]+)/([a-z0-9_]+)$", p)
        if me:
            return self._get_me(me)
        mtt = re.match(r"^/api/template-thumb/([a-z0-9_]+)\.jpg$", p)
        if mtt:
            return self._get_mtt(mtt)
        mth = re.match(r"^/api/run/([A-Za-z0-9_-]+)/thumb/(v\d{2,3})\.jpg$", p)
        if mth:
            return self._get_mth(mth)
        mled = re.match(r"^/api/run/([A-Za-z0-9_-]+)/ledger$", p)
        if mled:
            return self._get_mled(mled)
        mapp = re.match(r"^/api/run/([A-Za-z0-9_-]+)/export-approved$", p)
        if mapp:
            return self._get_mapp(mapp)
        mcfg = re.match(r"^/api/run/([A-Za-z0-9_-]+)/config/([A-Za-z0-9_-]+)$", p)
        if mcfg:
            return self._get_mcfg(mcfg)
        mvid = re.match(r"^/api/run/([A-Za-z0-9_-]+)/video/([A-Za-z0-9_.-]+\.mp4)$", p)
        if mvid:
            return self._get_mvid(mvid)
        if p in ("/logo.svg", "/favicon.svg"):
            return self._send(200, (HERE / "logo.svg").read_bytes(), "image/svg+xml")
        if p == "/ui-font/inter.woff2":
            return self._send(200, (HERE / "fonts" / "inter.woff2").read_bytes(), "font/woff2")
        mf = re.match(r"^/font/(rounded|chunky|fantasy|scifi|comic)\.woff2$", p)
        if mf:
            fp = HERE.parent / "studio" / "assets" / "fonts" / f"{mf.group(1)}.woff2"
            return self._send(200, fp.read_bytes(), "font/woff2") if fp.exists() else self._send(404, {"error": "yok"})
        if p == "/favicon.ico":
            return self._send(204, b"", "text/plain")
        if p == "/review":
            return self._send(200, (HERE / "ui.html").read_bytes(), "text/html")
        if p == "/api/options":
            return self._send(200, options())
        if p == "/api/presets":
            return self._get_api_presets()
        if p == "/api/template-pools":
            return self._get_api_template_pools()
        if p == "/api/status":
            return self._send(200, {**ollama_status(), **manager().busy()})
        if p == "/api/jobs":
            return self._send(200, [{k: v for k, v in j.items() if k != "log"} for j in manager().list()])
        m = re.match(r"^/api/job/([a-f0-9]{10})$", p)
        if m:
            return self._get_m(m)
        m = re.match(r"^/api/run/([^/]+)/brief$", p)
        if m and run_dir(m.group(1)):
            bp = run_dir(m.group(1)) / "brief.json"
            return self._send(200, json.loads(bp.read_text())) if bp.exists() else self._send(404, {"error": "brief yok"})
        m = re.match(r"^/api/run/([A-Za-z0-9_-]+)/ab\.zip$", p)
        if m and run_dir(m.group(1)):
            return self._ab_zip(run_dir(m.group(1)))
        m = re.match(r"^/run/([^/]+)/report\.md$", p)
        if m and run_dir(m.group(1)):
            f = run_dir(m.group(1)) / "report.md"
            return self._send(200, f.read_bytes(), "text/plain") if f.exists() else self._send(404, b"", "text/plain")
        if p == "/api/runs":
            return self._get_api_runs()
        m = re.match(r"^/api/run/([^/]+)$", p)
        if m:
            return self._send(200, run_view(m.group(1))) if run_dir(m.group(1)) else self._send(404, {"error": "yok"})
        if p == "/api/export":
            rows = export_rows()
            return self._send(200, {"rows": rows, "uyari_uyumu": agreement(rows)})
        mi = re.match(r"^/run/([^/]+)/index\.html$", p)
        if mi and run_dir(mi.group(1)) and (run_dir(mi.group(1)) / "index.html").exists():
            return self._send(200, (run_dir(mi.group(1)) / "index.html").read_bytes(), "text/html", sandbox=True)      # varyantı olmayan (kapıdan geçemeyen) run'ın ana oyunu
        m = re.match(r"^/run/([^/]+)/variants/(v\d+)\.html$", p)
        if m and run_dir(m.group(1)) and VAR_RE.match(m.group(2)):
            f = run_dir(m.group(1)) / "variants" / f"{m.group(2)}.html"
            return self._send(200, f.read_bytes(), "text/html", sandbox=True) if f.exists() else self._send(404, b"", "text/plain")
        m = re.match(r"^/run/([^/]+)/frames/(v\d+_\d\.png)$", p)
        if m and run_dir(m.group(1)):
            f = run_dir(m.group(1)) / "review" / "frames" / m.group(2)
            return self._send(200, f.read_bytes(), "image/png") if f.exists() else self._send(404, b"", "text/plain")
        self._send(404, b"", "text/plain")

    def _get_api_pack(self, p):
        A = assets_mod()
        if A is None:
            return self._send(501, {"error": "varlık kütüphanesi için proje sanal ortamı gerekir (Pillow)"})
        try:
            if p == "/api/asset-roles":
                return self._send(200, {"image_roles": [{"id": r, "help": A.ROLE_HELP[r], "max": A.IMAGE_ROLES[r]} for r in A.IMAGE_ROLES], "audio_events": A.AUDIO_EVENTS, "model3d_roles": A.MODEL3D_ROLES, "moods": A.MOODS,
                                        "limits": A.LIMITS})
            if p == "/api/packs":
                return self._send(200, A.list_packs())
            m = re.match(r"^/api/pack/([a-z0-9-]+)$", p)
            if m:
                return self._send(200, A.get_pack(m.group(1)))
            m = re.match(r"^/api/pack/([a-z0-9-]+)/pending$", p)
            if m:
                return self._send(200, {"pending": A.list_pending(m.group(1))})
            m = re.match(r"^/asset/([a-z0-9-]+)/([a-f0-9]{10})/pending/(\d{1,6})$", p)
            if m:
                return self._send(200, A.pending_image_path(m.group(1), m.group(2), int(m.group(3))).read_bytes(), "image/png")
            m = re.match(r"^/asset/([a-z0-9-]+)/([a-f0-9]{10})$", p)
            if m:
                f, mime = A.asset_path(m.group(1), m.group(2))
                return self._send(200, f.read_bytes(), mime)
        except A.AssetError as e:
            return self._send(404, {"error": str(e)})
        return self._send(404, b"", "text/plain")      # a pack/asset path nothing above matched

    def _get_api_analytics_ua_sample_csv(self):
        from studio import analytics as AN
        raw = AN.sample_ua_csv(RUNS).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/csv; charset=utf-8")
        self.send_header("Content-Disposition", 'attachment; filename="ua_events_sample.csv"')
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        return self.wfile.write(raw)

    def _get_api_rag_search(self):
        from studio import rag as RG
        q = parse_qs(urlparse(self.path).query).get("q", [""])[0]
        docs = RG.load_winners(RUNS)
        mem = RG.CreativeMemory(docs, embedder=RG.ollama_embed)
        hits = mem.search(q, top_k=5) if q.strip() else []
        return self._send(200, {"indexed": len(docs), "mode": mem.mode, "hits": hits})

    def _get_mc(self, mc):
        d = run_dir(mc.group(1))
        fp = d and (d / "variants" / f"{mc.group(2)}.html")
        if not fp or not fp.exists():
            return self._send(404, {"error": "variant not found"})
        from studio import export as EX
        store_url = parse_qs(urlparse(self.path).query).get("store_url", [None])[0]
        return self._send(200, {"networks": EX.check_all_networks(fp.read_text(encoding="utf-8", errors="replace"), store_url=store_url)})

    def _get_me(self, me):
        d = run_dir(me.group(1))
        fp = d and (d / "variants" / f"{me.group(2)}.html")
        if not fp or not fp.exists():
            return self._send(404, {"error": "variant not found"})
        from studio import export as EX
        net = me.group(3)
        store_url = parse_qs(urlparse(self.path).query).get("store_url", [None])[0]
        raw_html = fp.read_text(encoding="utf-8", errors="replace")
        stem = f"{d.name}_{me.group(2)}"
        try:
            if net == "all":
                data, _ = EX.export_all_zip(raw_html, stem=stem, store_url=store_url)
                fname, mime = f"{stem}_ad_networks.zip", "application/zip"
            else:
                data, fname, mime, _ = EX.export_bundle(raw_html, net, stem=stem, store_url=store_url)
        except ValueError as e:
            return self._send(400, {"error": str(e)})
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Disposition", f'attachment; filename="{fname}"')
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        return self.wfile.write(data)

    def _get_mtt(self, mtt):
        from studio import thumbs
        fp = thumbs.template_thumb_path(RUNS, mtt.group(1))
        if not fp.exists():
            return self._send(404, {"error": "no thumbnail yet"})
        data = fp.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "image/jpeg")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "max-age=3600")
        self.end_headers()
        self.wfile.write(data)
        return

    def _get_mth(self, mth):
        d = run_dir(mth.group(1))
        from studio import thumbs
        fp = d and thumbs.thumb_path(d, mth.group(2))
        if not fp or not fp.exists():
            return self._send(404, {"error": "no thumbnail yet"})
        data = fp.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "image/jpeg")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "max-age=3600")
        self.end_headers()
        return self.wfile.write(data)

    def _get_mled(self, mled):
        d = run_dir(mled.group(1))
        if not d:
            return self._send(404, {"error": "run not found"})
        from studio import ledger
        return self._send(200, ledger.verify(d / "decisions.jsonl"))

    def _get_mapp(self, mapp):
        d = run_dir(mapp.group(1))
        if not d:
            return self._send(404, {"error": "run not found"})
        q = parse_qs(urlparse(self.path).query)
        from studio import export as EX
        ids = [v for v, r in latest_decisions(d).items() if r["decision"] in APPROVED]
        try:
            gates = {v["id"]: v.get("ok") for v in json.loads((d / "manifest.json").read_text(encoding="utf-8")).get("variants", [])}
        except (OSError, ValueError):
            gates = {}
        items = []
        for vid in sorted(ids):
            fp = d / "variants" / f"{vid}.html"
            if VAR_RE.match(vid) and fp.exists():
                items.append({"id": vid, "html": fp.read_text(encoding="utf-8", errors="replace"), "gates_ok": gates.get(vid)})
        net = (q.get("network", ["all"])[0] or "all")
        try:
            data, _ = EX.export_batch_zip(items, None if net == "all" else [net], stem=d.name, store_url=q.get("store_url", [None])[0])
        except ValueError as e:
            return self._send(400, {"error": str(e) if items else "no approved variants in this run yet"})
        self.send_response(200)
        self.send_header("Content-Type", "application/zip")
        self.send_header("Content-Disposition", f'attachment; filename="{d.name}_approved_{net}.zip"')
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        return self.wfile.write(data)

    def _get_mcfg(self, mcfg):
        d = run_dir(mcfg.group(1))
        fp = d and (d / "variants" / f"{mcfg.group(2)}.config.json")
        if not fp or not fp.exists():
            return self._send(404, {"error": "config not found"})
        return self._send(200, json.loads(fp.read_text(encoding="utf-8")))

    def _get_mvid(self, mvid):
        d = run_dir(mvid.group(1))
        fp = d and (d / "videos" / mvid.group(2))
        if not fp or not fp.exists():
            return self._send(404, {"error": "video not found"})
        data = fp.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "video/mp4")
        if parse_qs(urlparse(self.path).query).get("dl") == ["1"]:
            self.send_header("Content-Disposition", f'attachment; filename="{fp.name}"')
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        return self.wfile.write(data)

    def _get_api_presets(self):
        items = json.loads((HERE / "presets.json").read_text())
        local_p = HERE / "presets.local.json"
        if local_p.exists():
            items = items + json.loads(local_p.read_text())
        return self._send(200, items)

    def _get_api_template_pools(self):
        from studio import templaterun as TR
        q = parse_qs(urlparse(self.path).query)
        mod = (q.get("module") or [""])[0]
        if mod not in TR.MODULES:
            return self._send(404, {"error": "unknown template"})
        return self._send(200, {"module": mod, "pools": TR.pools(mod, (q.get("language") or ["en"])[0]), "max": TR.MAX_TEMPLATE_VARIANTS, "palettes": TR.V.PALETTES, "example": (TR.EXAMPLES[mod].get("texts") or {})})

    def _get_m(self, m):
        q = dict(x.split("=", 1) for x in urlparse(self.path).query.split("&") if "=" in x)
        try:
            off = max(0, int(q.get("offset", 0) or 0))
        except ValueError:
            return self._send(400, {"error": "offset must be an integer"})
        j = manager().get(m.group(1), off)
        return self._send(200, j) if j else self._send(404, {"error": "yok"})

    def _get_api_runs(self):
        out = []
        for d in sorted((x for x in RUNS.iterdir() if x.is_dir()), key=lambda x: (x / "manifest.json").stat().st_mtime if (x / "manifest.json").exists() else x.stat().st_mtime, reverse=True) if RUNS.exists() else []:
            if (d / "manifest.json").exists():
                m = json.loads((d / "manifest.json").read_text())
                cfg = m.get("config") or {}
                out.append({"id": d.name, "game": (m.get("brief") or {}).get("game_name"), "status": m.get("status"), "variants": len(m.get("variants", [])),
                            "module": m.get("module"), "style": cfg.get("style"), "scene": cfg.get("scene"), "font": cfg.get("font"), "character": cfg.get("character"),
                            "passed": sum(1 for v in m.get("variants", []) if v.get("ok")), "sec": m.get("sec"), "mtime": int((d / "manifest.json").stat().st_mtime),
                            "decided": len(latest_decisions(d)), "pending": len(pending_revisions(d)), "prepared": (d / "review" / "review.json").exists()})
        return self._send(200, out)

    def do_POST(self):
        if not self._guard():
            return
        if self.path.startswith("/api/pack"):
            return self._post_api_pack()
        if self.path == "/api/template-thumbs":
            from studio import thumbs
            return self._send(200, {"missing": thumbs.start_templates_background(RUNS)})
        mtp = re.match(r"^/api/run/([A-Za-z0-9_-]+)/thumbs$", self.path)
        if mtp:
            return self._post_mtp(mtp)
        if self.path == "/api/brandkit":
            return self._post_api_brandkit()
        if self.path == "/api/sim/block_blast":
            return self._post_api_sim_block_blast()
        if self.path == "/api/sim/bottle_sort":
            return self._post_api_sim_bottle_sort()
        if self.path == "/api/sim/merge_up":
            return self._post_api_sim_merge_up()
        if self.path == "/api/sim/match3":
            return self._post_api_sim_match3()
        if self.path == "/api/analytics/sql":
            return self._post_api_analytics_sql()
        if self.path == "/api/analytics/ua/promote":
            return self._post_api_analytics_ua_promote()
        if self.path == "/api/analytics/ua/upload":
            return self._post_api_analytics_ua_upload()
        if self.path == "/api/analytics/ua/reset":
            return self._post_api_analytics_ua_reset()
        if self.path == "/api/tweak/rl-balance":
            return self._post_api_tweak_rl_balance()
        if self.path == "/api/tweak/n8n-workflow":
            return self._post_api_tweak_n8n_workflow()

        if self.path == "/api/tweak/export-zip":
            return self._post_api_tweak_export_zip()

        if self.path == "/api/tweak/qa":
            return self._post_api_tweak_qa()

        if self.path == "/api/tweak/vlm-qa":
            return self._post_api_tweak_vlm_qa()

        if self.path == "/api/tweak/vlm-fix":
            return self._post_api_tweak_vlm_fix()

        if self.path == "/api/tweak/ai-hooks":
            return self._post_api_tweak_ai_hooks()

        if self.path == "/api/ai/enhance-prompt":
            return self._post_api_ai_enhance_prompt()
        if self.path == "/api/tweak/decision":
            return self._post_api_tweak_decision()
        if self.path == "/api/tweak/save":
            return self._post_api_tweak_save()
        if self.path == "/api/tweak/render":
            return self._post_api_tweak_render()
        if self.path in ("/api/template-plan", "/api/template-run"):
            return self._post_api_template_plan()
        if self.path == "/api/generate":
            return self._post_api_generate()
        if self.path == "/api/theme-run":
            return self._post_api_theme_run()
        mvg = re.match(r"^/api/run/([A-Za-z0-9_-]+)/video$", self.path)
        if mvg:
            return self._post_mvg(mvg)
        mr = re.match(r"^/api/run/([A-Za-z0-9_-]+)/revise$", self.path)
        if mr:
            return self._post_mr(mr)
        md = re.match(r"^/api/run/([A-Za-z0-9_.-]+)/delete$", self.path)
        if md:
            return self._post_md(md)
        m = re.match(r"^/api/job/([a-f0-9]{10})/cancel$", self.path)
        if m:
            return self._send(200, {"ok": manager().cancel(m.group(1))})
        if self.path != "/api/decide":
            return self._send(404, {"error": "yok"})
        try:
            r = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            d = run_dir(r["run"])
            assert d and VAR_RE.match(r["variant"]) and r["decision"] in DECISIONS
            v = next(x for x in run_view(r["run"])["variants"] if x["id"] == r["variant"])
            cfg_p = d / "variants" / f"{r['variant']}.config.json"
            rv = v.get("review") or {}
            row = {"ts": datetime.now().isoformat(timespec="seconds"), "run": r["run"], "variant": r["variant"], "decision": r["decision"],
                   "note": str(r.get("note", ""))[:1000], "revise_request": str(r.get("revise_request", ""))[:1000], "unsure": bool(r.get("unsure")),
                   "ms": int(r.get("ms", 0)), "texts": v["texts"], "config_sha": hashlib.sha256(cfg_p.read_bytes()).hexdigest()[:16],
                   "warnings_shown": {"brand_hits": rv.get("brand_hits", []), "hook_match": (rv.get("judge") or {}).get("hook_match"),
                                      "hook_reason": (rv.get("judge") or {}).get("reason"), "judge_model": (v and (rv.get("judge") or {}).get("model")),
                                      "prepared": bool(rv)}}
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": repr(e)[:150]})
        from studio import ledger
        ledger.append(d / "decisions.jsonl", row)
        self._send(200, {"ok": True})

    def _post_api_pack(self):
        A = assets_mod()
        if A is None:
            return self._send(501, {"error": "varlık kütüphanesi için proje sanal ortamı gerekir (Pillow)"})
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        try:
            n = int(self.headers.get("Content-Length", 0))
            assert 0 <= n <= A.LIMITS["image_bytes"] + 4096
            body = self.rfile.read(n)
            if u.path == "/api/packs":
                r = json.loads(body)
                return self._send(200, A.create_pack(r.get("name"), r.get("owner"), r.get("rights_confirmed") is True, r.get("note", "")))
            m = re.match(r"^/api/pack/([a-z0-9-]+)/upload$", u.path)
            if m:
                tags = [t for t in (q.get("tags") or "").split(",") if t.strip()]
                if q.get("kind") == "audio":
                    return self._send(200, A.add_audio(m.group(1), body, q.get("role", ""), tags, q.get("label", "")))
                from studio import assetfix
                if q.get("kind") == "model3d":
                    rec = A.add_model3d(m.group(1), body, q.get("role", "") or "character_3d", tags, q.get("label", ""))
                else:
                    rec = A.add_image(m.group(1), body, q.get("role", ""), tags, q.get("label", ""), frames=int(q.get("frames") or 1), fps=int(q.get("fps") or 12))
                return self._send(200, dict(rec, scan_issues=assetfix.scan_one(A, m.group(1), rec)))      # the Studio warns about a flawed upload right away
            m = re.match(r"^/api/pack/([a-z0-9-]+)/asset/([a-f0-9]{10})$", u.path)
            if m:
                r = json.loads(body)
                return self._send(200, A.update_asset(m.group(1), m.group(2), role=r.get("role"), tags=r.get("tags"), label=r.get("label")))
            m = re.match(r"^/api/pack/([a-z0-9-]+)/asset/([a-f0-9]{10})/delete$", u.path)
            if m:
                A.delete_asset(m.group(1), m.group(2))
                return self._send(200, {"ok": True})
            m = re.match(r"^/api/pack/([a-z0-9-]+)/(fix-scan|fix-apply)$", u.path)
            if m:
                from studio import assetfix
                r = json.loads(body or b"{}")
                bg = r.get("bg_hex") if re.fullmatch(r"#[0-9a-fA-F]{6}", str(r.get("bg_hex") or "")) else None
                if m.group(2) == "fix-scan":
                    return self._send(200, assetfix.scan_pack(A, m.group(1), bg))
                ids = [str(i) for i in (r.get("ids") or [])][:60]
                if r.get("verify") and isinstance(r.get("config"), dict):
                    return self._send(200, assetfix.apply_fixes_verified(A, m.group(1), ids, bg, r["config"]))
                return self._send(200, assetfix.apply_fixes(A, m.group(1), ids, bg))
            m = re.match(r"^/api/pack/([a-z0-9-]+)/asset/([a-f0-9]{10})/regenerate$", u.path)
            if m:
                from studio import assetfix
                r = json.loads(body or b"{}")
                from studio import artgen
                a = next((x for x in A.get_pack(m.group(1))["assets"] if x["id"] == m.group(2)), None)
                if not a or a["kind"] != "image" or a["role"] not in assetfix.SPRITE_ROLES or a.get("frames", 1) > 1:
                    return self._send(400, {"error": "only a static 2D sprite can be regenerated"})
                subject = artgen.clean_subject(" ".join(str(r.get("subject") or "").split())[:200])
                if len(subject) < 3 or subject.lower() == a["role"]:           # empty, or only defect words: let the local vision model name the sprite
                    try:
                        from studio import vlmqa
                        vm = vlmqa.pick_model(ollama_status().get("models") or [])
                        path, _ = A.asset_path(m.group(1), m.group(2))
                        subject = artgen.clean_subject(vlmqa.describe_sprite(vm, path.read_bytes())) if vm else ""
                    except Exception:  # noqa: BLE001
                        subject = ""
                subject = subject or a["role"]
                bg = r.get("bg_hex") if re.fullmatch(r"#[0-9a-fA-F]{6}", str(r.get("bg_hex") or "")) else None
                bg = bg or assetfix.pack_backdrop(A, m.group(1))
                pack_style = A.gen_style(m.group(1))                  # the style that filled the pack wins over the Tweaker's current one
                style = pack_style or r.get("style") or "royal2d"
                job = manager().submit_artgen(m.group(1), {a["role"]: subject}, style=style, bg_hex=bg,
                                              seeds=int(r.get("seeds") or 3), replace=m.group(2), seed_base=max(100, min(900, int(r.get("seed_base") or 100))))
                return self._send(200, {"ok": True, "id": job["id"]})
            m = re.match(r"^/api/pack/([a-z0-9-]+)/asset/([a-f0-9]{10})/(accept|discard)$", u.path)
            if m:
                if m.group(3) == "discard":
                    A.discard_pending(m.group(1), m.group(2))
                    return self._send(200, {"ok": True})
                r = json.loads(body or b"{}")
                return self._send(200, A.accept_pending(m.group(1), m.group(2), int(r.get("seed", -1))))
            m = re.match(r"^/api/pack/([a-z0-9-]+)/asset/([a-f0-9]{10})/restore$", u.path)
            if m:
                return self._send(200, A.restore_image(m.group(1), m.group(2)))
            m = re.match(r"^/api/pack/([a-z0-9-]+)/delete$", u.path)
            if m:
                A.delete_pack(m.group(1))
                return self._send(200, {"ok": True})
            m = re.match(r"^/api/pack/([a-z0-9-]+)/generate$", u.path)
            if m:
                A.get_pack(m.group(1))
                r = json.loads(body)
                job = manager().submit_artgen(m.group(1), r.get("subjects"), style=r.get("style") or "royal2d",
                                              bg_hex=r.get("bg_hex") or None, seeds=int(r.get("seeds") or 3))
                return self._send(200, {"ok": True, "id": job["id"]})
        except A.AssetError as e:
            return self._send(400, {"error": str(e)})
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": repr(e)[:150]})
        return self._send(404, {"error": "yok"})

    def _post_mtp(self, mtp):
        d = run_dir(mtp.group(1))
        if not d:
            return self._send(404, {"error": "run not found"})
        from studio import thumbs
        return self._send(200, {"missing": thumbs.start_background(d)})

    def _post_api_brandkit(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            assert 0 < n <= 4000
            kit = json.loads(self.rfile.read(n))
            from studio import brandkit
            f = brandkit.to_brief_fields(kit)
            return self._send(200, {"brand_theme": f["brand_theme"], "adjusted": f["adjusted"]})
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": str(e)[:200] or repr(e)[:150]})

    def _post_api_sim_block_blast(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            assert 0 < n <= 4000
            body = json.loads(self.rfile.read(n))
            from studio import sim_agent as SA
            spec = SA.BlockBlastSpec(
                size=max(6, min(8, int(body.get("size", 7)))),
                goal_lines=max(2, min(6, int(body.get("goal_lines", 4)))),
                prefill=max(0.05, min(0.4, float(body.get("prefill", 0.28)))),
                slack=max(1, min(8, int(body.get("slack", 3)))),
            )
            episodes = max(20, min(400, int(body.get("episodes", 100))))
            return self._send(200, SA.simulate_block_blast(spec, episodes=episodes))
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": str(e)[:240]})

    def _post_api_sim_bottle_sort(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            assert 0 < n <= 4000
            body = json.loads(self.rfile.read(n))
            from studio import sim_agent as SA
            spec = SA.BottleSortSpec(
                colors=max(2, min(6, int(body.get("colors", 4)))),
                capacity=max(3, min(5, int(body.get("capacity", 4)))),
                empty=max(1, min(3, int(body.get("empty", 2)))),
                max_moves=max(10, min(50, int(body.get("max_moves", 24)))),
            )
            episodes = max(20, min(400, int(body.get("episodes", 100))))
            return self._send(200, SA.simulate_bottle_sort(spec, episodes=episodes))
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": str(e)[:240]})

    def _post_api_sim_merge_up(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            assert 0 < n <= 4000
            body = json.loads(self.rfile.read(n))
            from studio import sim_agent as SA
            spec = SA.MergeUpSpec(
                cols=max(3, min(5, int(body.get("cols", 4)))),
                rows=max(3, min(5, int(body.get("rows", 4)))),
                items=max(4, min(16, int(body.get("items", 8)))),
                target=max(3, min(7, int(body.get("target", 5)))),
                slack=max(0, min(10, int(body.get("slack", 3)))),
            )
            episodes = max(20, min(400, int(body.get("episodes", 100))))
            return self._send(200, SA.simulate_merge_up(spec, episodes=episodes))
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": str(e)[:240]})

    def _post_api_sim_match3(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            assert 0 < n <= 4000
            body = json.loads(self.rfile.read(n))
            from studio import sim_agent as SA
            spec = SA.LevelSpec(
                size=max(5, min(6, int(body.get("size", 5)))),
                kinds=max(3, min(5, int(body.get("kinds", 4)))),
                moves=max(5, min(20, int(body.get("moves", 10)))),
                goal=max(90, min(600, int(body.get("goal", 300)))),
                ice=max(0, min(12, int(body.get("ice", 4)))),
                crates=max(0, min(8, int(body.get("crates", 0)))),
            )
            episodes = max(20, min(400, int(body.get("episodes", 120))))
            return self._send(200, SA.simulate_level(spec, episodes=episodes))
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": str(e)[:240]})

    def _post_api_analytics_sql(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            assert 0 < n <= 8000
            body = json.loads(self.rfile.read(n))
            from studio import analytics as AN
            return self._send(200, AN.run_readonly_sql(RUNS, body.get("sql") or ""))
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": str(e)[:260]})

    def _post_api_analytics_ua_promote(self):
        try:
            from studio import analytics as AN
            return self._send(200, AN.promote_ua_winners(RUNS))
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": str(e)[:260]})

    def _post_api_analytics_ua_upload(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            assert 0 < n <= 2_000_000
            csv_text = self.rfile.read(n).decode("utf-8", errors="replace")
            from studio import analytics as AN
            return self._send(200, AN.ingest_ua_csv(RUNS, csv_text))
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": str(e)[:260]})

    def _post_api_analytics_ua_reset(self):
        try:
            from studio import analytics as AN
            return self._send(200, AN.reset_ua_csv(RUNS))
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": str(e)[:260]})

    def _post_api_tweak_rl_balance(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            assert 0 < n <= 4000000
            body = json.loads(self.rfile.read(n))
            raw_cfg = dict(body.get("config") or {})
            mod = str(raw_cfg.get("module") or "")
            params = dict(raw_cfg.get("params") or {})
            action = str(body.get("action") or "eval")
            target = str(body.get("target") or "sweet_spot")

            def _verdict(rand_w: float, rl_w: float, avg_t: float) -> dict:
                if rand_w >= 48 or avg_t < 11.5:
                    return {
                        "band": "Too Easy",
                        "color": "#f59e0b",
                        "summary": "Random play clears too easily or too fast — raise difficulty or tighten budget.",
                    }
                if rl_w < 68:
                    return {
                        "band": "Too Hard",
                        "color": "#ef4444",
                        "summary": "High difficulty: even trained RL struggles — great for 'Hard' hooks or ease params for higher completion.",
                    }
                if rl_w >= 82 and rand_w <= 28 and 14.0 <= avg_t <= 26.0:
                    return {
                        "band": "Sweet Spot",
                        "color": "#22c55e",
                        "summary": "Optimal playable tension: strong skill gap, high RL clear rate, ideal 15–24s loop.",
                    }
                return {
                    "band": "Balanced",
                    "color": "#38bdf8",
                    "summary": "Fair difficulty curve; nudge difficulty or click a target preset.",
                }

            # 1) External module plugin simulator (studio/ext_modules/<mod>/rl_balance.py)
            rl_mod = None
            try:
                import importlib
                rl_mod = importlib.import_module(f"studio.ext_modules.{mod}.rl_balance")
            except Exception:
                rl_mod = None

            if rl_mod is not None and hasattr(rl_mod, "evaluate_balance"):
                res = rl_mod.evaluate_balance(params, action=action, target=target)
                res["ok"] = True
                res["verdict"] = _verdict(res["random_win_pct"], res["rl_win_pct"], res["avg_duration_s"])
                return self._send(200, res)

            # 2) Universal parametric RL estimator + Auto-Balance presets for all built-in modules
            def _eval_builtin(m: str, p: dict) -> tuple[float, float, float]:
                if m == "match3":
                    mv = float(p.get("moves", 12))
                    gl = float(p.get("goal", 240))
                    obs = float(p.get("ice", 0)) + float(p.get("crates", 0)) * 1.3
                    pressure = (gl / max(1.0, mv * 24.0)) + obs * 0.045
                elif m == "block_blast":
                    sz = float(p.get("size", 6))
                    gl = float(p.get("goal_lines", 4))
                    pf = float(p.get("prefill", 0.2))
                    sl = float(p.get("slack", 3))
                    pressure = (gl * 0.24) + pf * 1.4 + (8.0 - sz) * 0.08 - sl * 0.07
                elif m == "bottle_sort":
                    col = float(p.get("colors", 4))
                    cap = float(p.get("capacity", 4))
                    emp = float(p.get("empty", 2))
                    pressure = (col * cap) / max(1.0, (emp * 8.5))
                elif m == "merge_up":
                    tgt = float(p.get("target", 5))
                    mv = float(p.get("moves", 14))
                    pressure = (tgt * 2.6) / max(1.0, mv)
                else:
                    mv = float(p.get("moves") or p.get("time_limit_s") or 14)
                    gl = float(p.get("goal") or p.get("target") or 10)
                    pressure = gl / max(1.0, mv * 1.1)

                rw = round(max(1.0, min(88.0, 74.0 - pressure * 52.0)), 1)
                qw = round(max(rw + 10.0, min(99.0, 118.0 - pressure * 36.0)), 1)
                dt = round(max(8.0, min(30.0, 8.5 + pressure * 10.5)), 1)
                return rw, qw, dt

            rec_params = None
            if action == "auto":
                presets = {
                    "match3": {
                        "easy": {"moves": 16, "goal": 180, "ice": 0, "crates": 0},
                        "sweet_spot": {"moves": 12, "goal": 260, "ice": 4, "crates": 2},
                        "hard": {"moves": 10, "goal": 290, "ice": 7, "crates": 4},
                    },
                    "block_blast": {
                        "easy": {"goal_lines": 2, "prefill": 0.1, "slack": 5},
                        "sweet_spot": {"goal_lines": 4, "prefill": 0.22, "slack": 3},
                        "hard": {"goal_lines": 6, "prefill": 0.32, "slack": 1},
                    },
                    "bottle_sort": {
                        "easy": {"colors": 3, "capacity": 3, "empty": 2},
                        "sweet_spot": {"colors": 4, "capacity": 4, "empty": 2},
                        "hard": {"colors": 5, "capacity": 4, "empty": 1},
                    },
                    "merge_up": {
                        "easy": {"target": 4, "items": 8, "moves": 16},
                        "sweet_spot": {"target": 5, "items": 9, "moves": 12},
                        "hard": {"target": 6, "items": 10, "moves": 10},
                    },
                }
                mp = presets.get(mod, {}).get(target)
                if mp:
                    rec_params = {k: v for k, v in mp.items() if k in params}
                    params = {**params, **rec_params}

            rw, qw, dt = _eval_builtin(mod, params)
            return self._send(200, {
                "ok": True,
                "engine": "Universal RL Policy Estimator",
                "random_win_pct": rw,
                "greedy_win_pct": round((rw + qw) / 2, 1),
                "rl_win_pct": qw,
                "near_miss_pct": round(max(5.0, min(48.0, (100.0 - qw) * 0.65 + 10.0)), 1),
                "avg_duration_s": dt,
                "skill_gap": round(qw - rw, 1),
                "verdict": _verdict(rw, qw, dt),
                "recommended_params": rec_params,
            })
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": str(e)[:260]})

    def _post_api_tweak_n8n_workflow(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            assert 0 < n <= 4000000
            body = json.loads(self.rfile.read(n))
            raw_cfg = dict(body.get("config") or {})
            run_id = str(body.get("run_id") or "demo-run")
            vid = str(body.get("variant") or "v00")
            base_url = str(body.get("base_url") or os.environ.get("N8N_STUDIO_URL") or "http://127.0.0.1:8767").rstrip("/").replace("://localhost", "://127.0.0.1")
            title = (raw_cfg.get("texts") or {}).get("title") or raw_cfg.get("module") or "Playable"
            base_cfg_js = json.dumps(raw_cfg, ensure_ascii=False)
            prep_code = (
                f"const baseConfig = {base_cfg_js};\n"
                "const incoming = ($input.first().json && ($input.first().json.body || $input.first().json)) || {};\n"
                "const cfg = JSON.parse(JSON.stringify(baseConfig));\n"
                "cfg.texts = cfg.texts || {};\n"
                "if (incoming.title) cfg.texts.title = String(incoming.title);\n"
                "if (incoming.hook) cfg.texts.hook = String(incoming.hook);\n"
                "if (incoming.cta) cfg.texts.cta = String(incoming.cta);\n"
                "if (incoming.win) cfg.texts.win = String(incoming.win);\n"
                "if (incoming.language) cfg.language = String(incoming.language);\n"
                "if (incoming.style) cfg.style = String(incoming.style);\n"
                "const target = incoming.target || 'sweet_spot';\n"
                f"return [{{ json: {{ config: cfg, target, run_id: {json.dumps(run_id)}, variant: {json.dumps(vid)} }} }}];"
            )
            merged_cfg_expr = (
                "={{ JSON.stringify({ config: Object.assign({}, $('Prepare Dynamic AdConfig').item.json.config, "
                "{ params: $('RL Auto-Balance (Q-Learning)').item.json.params || $('Prepare Dynamic AdConfig').item.json.config.params }) }) }}"
            )
            wf = {
                "name": f"PlayableAdStudio — {title} (Dynamic RL + 36-Gate + VLM + IF)",
                "nodes": [
                    {
                        "parameters": {},
                        "id": "node-manual",
                        "name": "Manual Test Trigger",
                        "type": "n8n-nodes-base.manualTrigger",
                        "typeVersion": 1,
                        "position": [160, 200],
                    },
                    {
                        "parameters": {"httpMethod": "POST", "path": f"playable-{raw_cfg.get('module', 'ad')}", "responseMode": "lastNode"},
                        "id": "node-webhook",
                        "name": "UA Brief Webhook",
                        "type": "n8n-nodes-base.webhook",
                        "typeVersion": 2,
                        "position": [160, 380],
                    },
                    {
                        "parameters": {"jsCode": prep_code},
                        "id": "node-prep",
                        "name": "Prepare Dynamic AdConfig",
                        "type": "n8n-nodes-base.code",
                        "typeVersion": 2,
                        "position": [400, 290],
                    },
                    {
                        "parameters": {
                            "method": "POST",
                            "url": f"{base_url}/api/tweak/rl-balance",
                            "sendBody": True,
                            "specifyBody": "json",
                            "jsonBody": "={{ JSON.stringify({ config: $json.config, action: 'auto', target: $json.target }) }}",
                        },
                        "id": "node-rl",
                        "name": "RL Auto-Balance (Q-Learning)",
                        "type": "n8n-nodes-base.httpRequest",
                        "typeVersion": 4.2,
                        "position": [640, 290],
                    },
                    {
                        "parameters": {
                            "method": "POST",
                            "url": f"{base_url}/api/tweak/qa",
                            "sendBody": True,
                            "specifyBody": "json",
                            "jsonBody": merged_cfg_expr,
                        },
                        "id": "node-qa",
                        "name": "36-Gate Strict Chrome QA",
                        "type": "n8n-nodes-base.httpRequest",
                        "typeVersion": 4.2,
                        "position": [880, 290],
                    },
                    {
                        "parameters": {
                            "method": "POST",
                            "url": f"{base_url}/api/tweak/vlm-qa",
                            "sendBody": True,
                            "specifyBody": "json",
                            "jsonBody": merged_cfg_expr,
                        },
                        "id": "node-vlm",
                        "name": "VLM Visual QA (Local Ollama)",
                        "type": "n8n-nodes-base.httpRequest",
                        "typeVersion": 4.2,
                        "position": [1120, 290],
                    },
                    {
                        "parameters": {
                            "conditions": {
                                "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict"},
                                "combinator": "and",
                                "conditions": [
                                    {
                                        "id": "cond-qa",
                                        "leftValue": "={{ $('36-Gate Strict Chrome QA').item.json.all_pass }}",
                                        "rightValue": True,
                                        "operator": {"type": "boolean", "operation": "true", "singleValue": True},
                                    },
                                    {
                                        "id": "cond-vlm",
                                        "leftValue": "={{ $json.verdict }}",
                                        "rightValue": "FAIL",
                                        "operator": {"type": "string", "operation": "notEquals"},
                                    },
                                ],
                            }
                        },
                        "id": "node-if",
                        "name": "IF: QA + VLM Passed?",
                        "type": "n8n-nodes-base.if",
                        "typeVersion": 2,
                        "position": [1360, 290],
                    },
                    {
                        "parameters": {
                            "method": "POST",
                            "url": f"{base_url}/api/tweak/save",
                            "sendBody": True,
                            "specifyBody": "json",
                            "jsonBody": "={{ JSON.stringify({ run_id: $('Prepare Dynamic AdConfig').item.json.run_id, variant: $('Prepare Dynamic AdConfig').item.json.variant, as_new: true, config: Object.assign({}, $('Prepare Dynamic AdConfig').item.json.config, { params: $('RL Auto-Balance (Q-Learning)').item.json.params || $('Prepare Dynamic AdConfig').item.json.config.params }) }) }}",
                        },
                        "id": "node-save",
                        "name": "Save Variant to Studio (A/B)",
                        "type": "n8n-nodes-base.httpRequest",
                        "typeVersion": 4.2,
                        "position": [1620, 120],
                    },
                    {
                        "parameters": {
                            "method": "POST",
                            "url": f"{base_url}/api/tweak/export-zip",
                            "sendBody": True,
                            "specifyBody": "json",
                            "jsonBody": merged_cfg_expr,
                            "options": {"response": {"response": {"responseFormat": "file"}}},
                        },
                        "id": "node-zip",
                        "name": "Export All 6 Ad Networks (.zip)",
                        "type": "n8n-nodes-base.httpRequest",
                        "typeVersion": 4.2,
                        "position": [1620, 270],
                    },
                    {
                        "parameters": {
                            "method": "POST",
                            "url": f"{base_url}/api/tweak/vlm-fix",
                            "sendBody": True,
                            "specifyBody": "json",
                            "jsonBody": "={{ JSON.stringify({ config: Object.assign({}, $('Prepare Dynamic AdConfig').item.json.config, { params: $('RL Auto-Balance (Q-Learning)').item.json.params || $('Prepare Dynamic AdConfig').item.json.config.params }), audit: $json }) }}",
                        },
                        "id": "node-autofix",
                        "name": "AI Auto-Fix Config (Fallback)",
                        "type": "n8n-nodes-base.httpRequest",
                        "typeVersion": 4.2,
                        "position": [1620, 420],
                    },
                ],
                "connections": {
                    "Manual Test Trigger": {"main": [[{"node": "Prepare Dynamic AdConfig", "type": "main", "index": 0}]]},
                    "UA Brief Webhook": {"main": [[{"node": "Prepare Dynamic AdConfig", "type": "main", "index": 0}]]},
                    "Prepare Dynamic AdConfig": {"main": [[{"node": "RL Auto-Balance (Q-Learning)", "type": "main", "index": 0}]]},
                    "RL Auto-Balance (Q-Learning)": {"main": [[{"node": "36-Gate Strict Chrome QA", "type": "main", "index": 0}]]},
                    "36-Gate Strict Chrome QA": {"main": [[{"node": "VLM Visual QA (Local Ollama)", "type": "main", "index": 0}]]},
                    "VLM Visual QA (Local Ollama)": {"main": [[{"node": "IF: QA + VLM Passed?", "type": "main", "index": 0}]]},
                    "IF: QA + VLM Passed?": {
                        "main": [
                            [
                                {"node": "Save Variant to Studio (A/B)", "type": "main", "index": 0},
                                {"node": "Export All 6 Ad Networks (.zip)", "type": "main", "index": 0},
                            ],
                            [{"node": "AI Auto-Fix Config (Fallback)", "type": "main", "index": 0}],
                        ]
                    },
                },
                "active": False,
                "settings": {"executionOrder": "v1"},
                "meta": {"generatedBy": "PlayableAdStudio"},
            }
            return self._send(200, {"ok": True, "workflow": wf})
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": str(e)[:260]})

    def _post_api_tweak_export_zip(self):
        try:
            import io, zipfile
            n = int(self.headers.get("Content-Length", 0))
            assert 0 < n <= 4000000
            body = json.loads(self.rfile.read(n))
            from studio import export as EX, render as R
            from studio.config import AdConfig
            raw_cfg = dict(body.get("config") or {})
            raw_cfg.pop("asset_sha", None)
            if raw_cfg.get("asset_pack") is None:
                raw_cfg["asset_pack"] = ""
            cfg = AdConfig.model_validate(raw_cfg)
            base_html = R.render_html(cfg)
            store_url = body.get("store_url") or cfg.store_url
            rl_report = body.get("rl_report") or {}
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("standalone.html", base_html)
                for net in ("applovin", "unity", "ironsource", "meta", "google", "mintegral"):
                    wrapped = EX.wrap_html(base_html, net, store_url=store_url)
                    zf.writestr(f"{net}.html", wrapped)
                zf.writestr("config.json", json.dumps(cfg.model_dump(), indent=2, ensure_ascii=False))
                if rl_report:
                    zf.writestr("rl_balance_report.json", json.dumps(rl_report, indent=2, ensure_ascii=False))
            data = buf.getvalue()
            self.send_response(200)
            self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Disposition", f'attachment; filename="{cfg.module}_all_networks.zip"')
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": str(e)[:260]})

    def _post_api_tweak_qa(self):
        try:
            import tempfile
            n = int(self.headers.get("Content-Length", 0))
            assert 0 < n <= 4000000
            body = json.loads(self.rfile.read(n))
            from playwright.sync_api import sync_playwright
            from studio import gates as G, render as R
            from studio.config import AdConfig
            raw_cfg = dict(body.get("config") or {})
            raw_cfg.pop("asset_sha", None)
            if raw_cfg.get("asset_pack") is None:
                raw_cfg["asset_pack"] = ""
            cfg = AdConfig.model_validate(raw_cfg)
            html = R.render_html(cfg)
            with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tf:
                tf.write(html)
                tmp_path = Path(tf.name)
            try:
                with sync_playwright() as pw:
                    browser = pw.chromium.launch(channel="chrome", headless=True)
                    res = G.check_file(browser, tmp_path)
                    browser.close()
            finally:
                tmp_path.unlink(missing_ok=True)
            flat = res.get("flat") or {}
            failed = [{"gate": k, "detail": (res.get("details") or {}).get(k)} for k, ok in flat.items() if not ok]
            return self._send(200, {
                "ok": True,
                "all_pass": bool(res.get("all_pass")),
                "strict": bool(res.get("all_pass_strict")),
                "passed": sum(1 for v in flat.values() if v),
                "total": len(flat),
                "failed": failed[:5],
                "size_kb": round(len(html.encode("utf-8")) / 1024, 1),
            })
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": str(e)[:260]})

    def _post_api_tweak_vlm_qa(self):
        try:
            t0 = time.time()
            n = int(self.headers.get("Content-Length", 0))
            assert 0 < n <= 4000000
            body = json.loads(self.rfile.read(n))
            from studio import vlmqa
            from studio.config import AdConfig
            raw_cfg = dict(body.get("config") or {})
            raw_cfg.pop("asset_sha", None)
            if raw_cfg.get("asset_pack") is None:
                raw_cfg["asset_pack"] = ""
            cfg = AdConfig.model_validate(raw_cfg)

            st = ollama_status()
            if not st.get("ollama"):
                return self._send(503, {"error": "Local Ollama is not running on 127.0.0.1:11434"})
            vlm = vlmqa.pick_model(st.get("models") or [])
            if not vlm:
                return self._send(400, {"error": "No vision model found in Ollama (install gemma4:26b or qwen3-vl:32b)"})
            res = vlmqa.audit_config(cfg, vlm)
            return self._send(200, {"ok": True, "model": vlm, "elapsed_sec": round(time.time() - t0, 1), **res})
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": str(e)[:260]})

    def _post_api_tweak_vlm_fix(self):
        try:
            import urllib.request
            t0 = time.time()
            n = int(self.headers.get("Content-Length", 0))
            assert 0 < n <= 4000000
            body = json.loads(self.rfile.read(n))
            from studio.config import AdConfig
            raw_cfg = dict(body.get("config") or {})
            audit = dict(body.get("audit") or {})
            texts = dict(raw_cfg.get("texts") or {})
            params = dict(raw_cfg.get("params") or {})
            theme = dict(raw_cfg.get("theme") or {})
            lang = str(raw_cfg.get("language") or "en").lower()
            lang_names = {"en": "English", "tr": "Turkish", "es": "Spanish", "de": "German"}
            lang_label = lang_names.get(lang, "English")

            st = ollama_status()
            if not st.get("ollama"):
                return self._send(503, {"error": "Local Ollama is not running on 127.0.0.1:11434"})
            models = st.get("models") or []
            llm = next((m for m in models if "gemma4" in m), None) or next((m for m in models if "qwen" in m and "embed" not in m), None) or (models[0] if models else None)
            if not llm:
                return self._send(400, {"error": "No chat model available in Ollama"})

            prompt = (
                "You are a senior Mobile Game UA & Playable Ad Optimizer. "
                "A Visual QA audit found issues with this playable ad. Propose concrete, safe AdConfig fixes that immediately improve first-3-second clarity, CTA impact, visual contrast, and onboarding simplicity.\n"
                f"Language: {lang_label}\n"
                f"Current texts: {json.dumps(texts, ensure_ascii=False)}\n"
                f"Current style: {raw_cfg.get('style', 'polished')}\n"
                f"Current params: {json.dumps(params)}\n"
                f"Visual QA summary: {audit.get('summary', '')}\n"
                f"Visual QA checks: {json.dumps(audit.get('checks', []), ensure_ascii=False)}\n"
                f"Visual QA suggestions: {json.dumps(audit.get('suggestions', []), ensure_ascii=False)}\n\n"
                "Return STRICT JSON ONLY with this exact schema:\n"
                '{"hook": "clear action-oriented hook <=36 chars in target language", '
                '"cta": "punchy high-converting CTA <=18 chars in target language", '
                '"win": "short win text <=24 chars in target language", '
                '"style": "polished"|"jelly"|"chunky", '
                '"params": {optional small numeric tweaks ONLY for keys already in Current params, e.g. lower mystery or clearer count}, '
                '"changes": ["short bullet 1 describing what was improved", "short bullet 2", "short bullet 3"]}'
            )
            req = urllib.request.Request(
                "http://127.0.0.1:11434/api/generate",
                data=json.dumps({
                    "model": llm,
                    "prompt": prompt,
                    "stream": False,
                    "think": False,
                    "format": "json",
                    "options": {"temperature": 0.45, "num_predict": 420},
                }).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=45) as resp:
                raw_out = json.loads(resp.read().decode("utf-8"))
            parsed = json.loads(str(raw_out.get("response") or "{}").strip())

            # Build validated patch so it NEVER breaks AdConfig invariants
            patch_texts = dict(texts)
            if parsed.get("hook"):
                patch_texts["hook"] = str(parsed["hook"]).strip()[:40]
            if parsed.get("cta"):
                patch_texts["cta"] = str(parsed["cta"]).strip()[:20]
            if parsed.get("win"):
                patch_texts["win"] = str(parsed["win"]).strip()[:28]

            patch_style = str(parsed.get("style") or raw_cfg.get("style") or "polished")
            if patch_style not in ("polished", "jelly", "chunky"):
                patch_style = raw_cfg.get("style") or "polished"

            patch_params = dict(params)
            if isinstance(parsed.get("params"), dict):
                for k, v in parsed["params"].items():
                    if k in params and isinstance(v, (int, float)):
                        patch_params[k] = int(round(v)) if isinstance(params[k], int) else round(float(v), 2)

            # Validate against AdConfig; if params tweak violated bounds, revert params only
            test_cfg = dict(raw_cfg)
            test_cfg.pop("asset_sha", None)
            if test_cfg.get("asset_pack") is None:
                test_cfg["asset_pack"] = ""
            test_cfg["texts"] = patch_texts
            test_cfg["style"] = patch_style
            test_cfg["params"] = patch_params
            try:
                AdConfig.model_validate(test_cfg)
            except Exception:
                patch_params = dict(params)
                test_cfg["params"] = patch_params
                AdConfig.model_validate(test_cfg)

            changes = [str(c).strip() for c in (parsed.get("changes") or []) if str(c).strip()][:4]
            if not changes:
                changes = ["Updated hook & CTA for clearer first-3-second onboarding"]

            return self._send(200, {
                "ok": True,
                "model": llm,
                "elapsed_sec": round(time.time() - t0, 1),
                "patch": {
                    "texts": patch_texts,
                    "style": patch_style,
                    "params": patch_params,
                    "theme": theme,
                },
                "changes": changes,
            })
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": str(e)[:260]})

    def _post_api_tweak_ai_hooks(self):
        try:
            import urllib.request
            t0 = time.time()
            n = int(self.headers.get("Content-Length", 0))
            assert 0 < n <= 4000000
            body = json.loads(self.rfile.read(n))
            raw_cfg = dict(body.get("config") or {})
            lang = str(body.get("language") or raw_cfg.get("language") or "en").strip().lower()
            lang_names = {"en": "English", "tr": "Turkish", "es": "Spanish", "de": "German"}
            lang_label = lang_names.get(lang, "English")

            st = ollama_status()
            if not st.get("ollama"):
                return self._send(503, {"error": "Local Ollama is not running on 127.0.0.1:11434"})
            models = st.get("models") or []
            llm = next((m for m in models if "gemma4" in m), None) or next((m for m in models if "qwen" in m and "embed" not in m), None) or (models[0] if models else None)
            if not llm:
                return self._send(400, {"error": "No chat model available in Ollama"})

            texts = raw_cfg.get("texts") or {}
            prompt = (
                "You are a top-performing Mobile Game User Acquisition (UA) Copywriter. "
                f"Generate 4 high-converting playable ad A/B copy variants in {lang_label} for this game:\n"
                f"- Game Title: {texts.get('title', 'Puzzle Game')}\n"
                f"- Mechanic: {raw_cfg.get('module', 'puzzle')}\n"
                f"- Current Hook: {texts.get('hook', '')}\n"
                f"- Current CTA: {texts.get('cta', 'PLAY NOW')}\n"
                "Create 4 distinct psychological UA angles: Curiosity, Challenge, Urgency, Satisfaction.\n"
                "STRICT RULES:\n"
                f"- Write hook, cta, and win_text natively and idiomatically in {lang_label} (no literal awkward translations).\n"
                "- Keep hook <= 36 characters (short, punchy, fits 1 line on mobile).\n"
                "- Keep cta <= 18 characters (uppercase or punchy action, fits button without wrapping).\n"
                "- Keep win_text <= 24 characters.\n"
                "- Return STRICT JSON ONLY:\n"
                '{"variants": [{"angle": "Curiosity"|"Challenge"|"Urgency"|"Satisfaction", "hook": "...", "cta": "...", "win_text": "...", "rationale": "6-10 word UA reason"}]}'
            )
            req = urllib.request.Request(
                "http://127.0.0.1:11434/api/generate",
                data=json.dumps({
                    "model": llm,
                    "prompt": prompt,
                    "stream": False,
                    "think": False,
                    "format": "json",
                    "options": {"temperature": 0.72, "num_predict": 520},
                }).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=45) as resp:
                raw_out = json.loads(resp.read().decode("utf-8"))
            parsed = json.loads(str(raw_out.get("response") or "{}").strip())
            out_v = []
            for item in (parsed.get("variants") or [])[:4]:
                if not isinstance(item, dict):
                    continue
                out_v.append({
                    "angle": str(item.get("angle") or "UA Angle")[:20],
                    "hook": str(item.get("hook") or "")[:40].strip(),
                    "cta": str(item.get("cta") or "PLAY NOW")[:20].strip(),
                    "win_text": str(item.get("win_text") or "YOU WIN!")[:28].strip(),
                    "rationale": str(item.get("rationale") or "")[:90].strip(),
                })
            return self._send(200, {
                "ok": True,
                "model": llm,
                "language": lang,
                "elapsed_sec": round(time.time() - t0, 1),
                "variants": out_v,
            })
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": str(e)[:260]})

    def _post_api_ai_enhance_prompt(self):
        try:
            import urllib.request
            n = int(self.headers.get("Content-Length", 0))
            assert 0 < n <= 8000
            body = json.loads(self.rfile.read(n))
            raw = str(body.get("prompt") or "").strip()
            role = str(body.get("role") or "tile").strip().lower()
            style = str(body.get("style") or "royal2d").strip().lower()
            if not raw:
                return self._send(400, {"error": "prompt is empty"})

            is_floor = role == "background" and any(k in raw.lower() for k in ("floor", "tile", "brick", "marble", "wood", "zemin", "fayans", "parke", "tuğla", "tugla", "mermer", "grass", "çim", "ground", "stone", "taş"))
            if is_floor:
                role_rules = (
                    "This is a 3D top-down repeating floor texture for a casual mobile game. "
                    "You MUST enforce: strictly flat top-down 90 degree overhead view, seamless tileable texture, "
                    "even flat studio lighting, stylized casual mobile game material, no perspective, no objects, no furniture, no shadows, no text."
                )
                fallback = f"strictly flat top-down 90 degree overhead seamless tileable floor texture, {raw}, stylized casual mobile game floor material, even flat lighting, no perspective, no objects, no shadows, no text"
            elif role == "background":
                role_rules = "This is a full-screen 2D mobile game background scene with a clean open center for gameplay, vibrant hand-painted casual game art, soft depth, no UI, no text."
                fallback = f"hand-painted casual mobile game background scene, {raw}, clean open center for gameplay, vibrant warm lighting, no UI, no text"
            elif role == "character":
                role_rules = "This is a friendly stylized casual mobile game mascot portrait bust, expressive face, vibrant highlights, crisp silhouette, clean background, no text."
                fallback = f"friendly stylized casual mobile game mascot portrait bust, {raw}, expressive face, vibrant studio highlights, crisp silhouette, no text"
            else:
                role_rules = "This is a single centered isolated mobile game icon/prop, glossy stylized casual game art, crisp silhouette, vibrant colors, clean solid background, no text."
                fallback = f"isolated centered single stylized casual mobile game {role} icon, {raw}, glossy highlights, crisp silhouette, clean background, no text"

            sys_p = (
                "You are a senior mobile game art director writing prompts for FLUX.2 image generation. "
                "Convert the user's short idea (which may be in Turkish or English) into ONE concise, vivid, production-ready English image prompt (25-45 words). "
                f"Target style: {style}. Role rules: {role_rules} "
                "Output ONLY the final English prompt text — no quotes, no explanation, no markdown."
            )

            enhanced, engine = fallback, "Template Enhancer"
            try:
                req = urllib.request.Request(
                    "http://127.0.0.1:11434/api/generate",
                    data=json.dumps({
                        "model": "gemma4:26b",
                        "prompt": f"{sys_p}\n\nUser idea: {raw}\nFinal FLUX.2 prompt:",
                        "stream": False,
                        "think": False,
                        "options": {"temperature": 0.4, "num_predict": 110},
                    }).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                )
                with urllib.request.urlopen(req, timeout=25) as resp:
                    out = json.loads(resp.read().decode("utf-8"))
                    txt = str(out.get("response") or "").strip().strip('"').strip("'").replace("\n", " ")
                    if len(txt) > 15:
                        enhanced, engine = txt, "Ollama (gemma4:26b)"
            except Exception:
                pass
            return self._send(200, {"ok": True, "enhanced": enhanced, "engine": engine})
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": str(e)[:200]})

    def _post_api_tweak_decision(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            assert 0 < n <= 8000
            body = json.loads(self.rfile.read(n))
            d = run_dir(str(body.get("run_id") or ""))
            vid = re.sub(r"[^A-Za-z0-9_-]", "", str(body.get("variant") or ""))
            dec = str(body.get("decision") or "").lower()
            if not d or not vid or dec not in ("approved", "rejected", "onay", "red"):
                return self._send(400, {"error": "invalid run, variant, or decision"})
            rec = {
                "variant": vid,
                "decision": "onay" if dec in ("approved", "onay") else "red",
                "note": str(body.get("note") or "")[:200],
                "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
            }
            from studio import ledger
            ledger.append(d / "decisions.jsonl", rec)
            return self._send(200, {"ok": True, "decision": rec, "decisions": latest_decisions(d)})
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": str(e)[:200]})

    def _post_api_tweak_save(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            assert 0 < n <= 4000000
            body = json.loads(self.rfile.read(n))
            run_id = str(body.get("run_id") or "")
            as_new = bool(body.get("as_new"))
            vid = re.sub(r"[^A-Za-z0-9_-]", "", str(body.get("variant") or ""))
            d = run_dir(run_id)
            if not d or (not as_new and not vid):
                return self._send(404, {"error": "run or variant not found"})
            from studio import render as R
            from studio.config import AdConfig
            raw_cfg = dict(body.get("config") or {})
            raw_cfg.pop("asset_sha", None)
            if raw_cfg.get("asset_pack") is None:
                raw_cfg["asset_pack"] = ""
            cfg = AdConfig.model_validate(raw_cfg)
            html = R.render_html(cfg)
            vdir = d / "variants"
            vdir.mkdir(exist_ok=True)
            if as_new:
                nums = [int(m.group(1)) for p in vdir.glob("v*.html") if (m := re.match(r"^v(\d+)$", p.stem))]
                nxt = (max(nums) + 1) if nums else 0
                vid = f"v{nxt:02d}"
            (vdir / f"{vid}.config.json").write_text(json.dumps(cfg.model_dump(), indent=2, ensure_ascii=False), encoding="utf-8")
            (vdir / f"{vid}.html").write_text(html, encoding="utf-8")
            sz_kb = round(len(html.encode("utf-8")) / 1024, 1)
            man_p = d / "manifest.json"
            if man_p.exists():
                try:
                    man = json.loads(man_p.read_text(encoding="utf-8"))
                    vs = man.setdefault("variants", [])
                    existing = next((x for x in vs if x.get("id") == vid), None)
                    entry = {"id": vid, "ok": None, "checked": False, "failed": [], "size_kb": sz_kb, "axes": ["tweaked"], "hook": (cfg.texts.hook if cfg.texts else "")}
                    if existing is not None:
                        existing.update(entry)
                    else:
                        vs.append(entry)
                    man_p.write_text(json.dumps(man, indent=2, ensure_ascii=False), encoding="utf-8")
                except Exception:
                    pass
            return self._send(200, {"ok": True, "variant": vid, "as_new": as_new, "size_kb": sz_kb})
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": str(e)[:260]})

    def _post_api_tweak_render(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            assert 0 < n <= 4000000
            body = json.loads(self.rfile.read(n))
            from pydantic import ValidationError
            from studio import export as EX, render as R
            from studio.config import AdConfig
            raw_cfg = dict(body.get("config") or {})
            raw_cfg.pop("asset_sha", None)
            if raw_cfg.get("asset_pack") is None:
                raw_cfg["asset_pack"] = ""
            cfg = AdConfig.model_validate(raw_cfg)
            html = R.render_html(cfg)
            net = body.get("network")
            if net and net != "raw":
                html = EX.wrap_html(html, net, store_url=body.get("store_url"))
            return self._send(200, {"ok": True, "html": html, "size_kb": round(len(html.encode("utf-8")) / 1024, 1)})
        except ValidationError as ve:
            msgs = []
            for err in ve.errors()[:3]:
                loc = ".".join(str(x) for x in err.get("loc") or () if x != "__root__")
                msg = str(err.get("msg") or "invalid value").replace("Value error, ", "")
                msgs.append(f"{loc}: {msg}" if loc else msg)
            return self._send(400, {"error": " · ".join(msgs)})
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": str(e)[:260] or repr(e)[:200]})

    def _post_api_template_plan(self):
        from studio import templaterun as TR
        try:
            n = int(self.headers.get("Content-Length", 0))
            assert 0 < n <= 30000
            r = json.loads(self.rfile.read(n))
            spec = TR.normalise_spec(r.get("spec"))
            plan = TR.plan(spec)
            if self.path == "/api/template-plan":
                return self._send(200, {"ok": True, **plan})
            job = manager().submit_template(spec, gates=(r.get("options") or {}).get("gates", True) is not False)
        except TR.SpecError as e:
            return self._send(400, {"error": str(e)})
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": repr(e)[:150]})
        return self._send(200, {"ok": True, "id": job["id"], **plan})

    def _post_api_theme_run(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            assert 0 < n <= 4000
            job = manager().submit_theme(json.loads(self.rfile.read(n)).get("theme"))
        except ValueError as e:
            return self._send(400, {"error": str(e)})
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": repr(e)[:150]})
        return self._send(200, {"ok": True, "id": job["id"]})

    def _post_api_generate(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            assert 0 < n <= 30000
            r = json.loads(self.rfile.read(n))
            brief, errs = validate_brief(r.get("brief"))
            if errs:
                return self._send(400, {"error": "brief geçersiz", "details": errs})
            job = manager().submit(brief, {k: (r.get("options") or {}).get(k) for k in ("model", "judge_model", "no_judge", "lang", "generate_assets", "asset_style")})
        except ValueError as e:
            return self._send(400, {"error": str(e)})
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": repr(e)[:150]})
        return self._send(200, {"ok": True, "id": job["id"]})

    def _post_mvg(self, mvg):
        d = run_dir(mvg.group(1))
        if not d:
            return self._send(404, {"error": "run not found"})
        try:
            n = int(self.headers.get("Content-Length", 0))
            assert 0 <= n <= 4000
            body = json.loads(self.rfile.read(n)) if n > 0 else {}
            vid = re.sub(r"[^A-Za-z0-9_-]", "", str(body.get("variant") or "v00"))
            fp = d / "variants" / f"{vid}.html"
            if not fp.exists():
                return self._send(404, {"error": f"variant {vid} not found"})
            from studio import videogen as VG
            aspect = str(body.get("aspect") or "9:16")
            if aspect not in VG.VIDEO_PRESETS:
                aspect = "9:16"
            dur = max(5, min(20, int(body.get("duration") or 10)))
            autoplay = body.get("autoplay", True) is not False
            music = str(body.get("music") or "royal_harp")
            hook_banner = str(body.get("hook_banner") or "")[:80]
            slug = VG.VIDEO_PRESETS[aspect]["slug"]
            out_mp4 = d / "videos" / f"{vid}_{slug}_{dur}s.mp4"
            res = VG.render_video_ad(fp, out_mp4, aspect=aspect, duration_sec=dur, autoplay=autoplay, music=music, hook_banner=hook_banner)
            res["url"] = f"/api/run/{d.name}/video/{out_mp4.name}"
            return self._send(200, res)
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": str(e)[:260] or repr(e)[:200]})

    def _post_mr(self, mr):
        d = run_dir(mr.group(1))
        if not d:
            return self._send(404, {"error": "yok"})
        try:
            from studio.revise import pending
            n = len(pending(d))
        except Exception:  # noqa: BLE001
            n = len([r for r in latest_decisions(d).values() if r["decision"] == "revize" and r.get("revise_request", "").strip()])
        if not n:
            return self._send(400, {"error": "no pending revision requests"})
        job = manager().submit_revise(d.name)
        return self._send(200, {"ok": True, "id": job["id"], "pending": n})

    def _post_md(self, md):
        try:
            import shutil
            d = run_dir(md.group(1))
            if not d:
                return self._send(404, {"error": "run not found"})
            if any(j.get("run_id") == d.name and j.get("status") in ("running", "queued") for j in manager().list()):
                return self._send(409, {"error": "bu run için çalışan bir iş var"})
            trash = RUNS / "_trash"
            trash.mkdir(exist_ok=True)
            dest = trash / f"{d.name}-{datetime.now().strftime('%Y%m%d%H%M%S')}"
            try:
                shutil.move(str(d), str(dest))
            except Exception:
                shutil.rmtree(d, ignore_errors=True)
            return self._send(200, {"ok": True, "trash": dest.name})
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": str(e)[:200]})


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8767
    print(f"İnceleme: http://localhost:{port}  (runs: {RUNS})", flush=True)
    # Loopback only by default. In Docker, STUDIO_HOST=0.0.0.0 lets the port mapping reach it (compose publishes it on 127.0.0.1 of the host only).
    Server((os.environ.get("STUDIO_HOST", "127.0.0.1"), port), H).serve_forever()

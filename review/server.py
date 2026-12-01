"""Studio server: the menu (production form, jobs, runs) + the M4 human approval UI. Usage: python review/server.py [port=8767] [runs_dir=runs]
Addresses: / (menu), /review (human approval). Production jobs are queued by review/jobs.py (one pipeline at a time). Standard library only; when run with the project's virtualenv the brief is validated with studio.brief.
It lists orchestrator outputs (runs/<game>-<digest>/), plays variants, shows warnings, and APPENDS decisions to runs/<run>/decisions.jsonl (history is kept).
A decision record also contains the warnings shown on screen at that moment, so how right the judge was can be measured afterwards (GET /api/export).
Security: it listens on 127.0.0.1 only and checks Host/Origin (see docs/SECURITY.md)."""
import hashlib
import json
import re
import sys
import threading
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
RUN_RE = re.compile(r"^[A-Za-z0-9_-]+$")
VAR_RE = re.compile(r"^v\d{2,3}$")
DECISIONS = {"kabul", "revize", "ret"}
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
        from studio.config import EXTERNAL, MODULES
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
    if not RUN_RE.match(rid or ""):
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


class H(BaseHTTPRequestHandler):
    def _guard(self) -> bool:
        """Yerel sunucuya başka bir web sitesinin erişmesini engeller (CSRF ve DNS rebinding): Host yalnızca bu sunucunun adresi, Origin varsa aynı kaynak,
        durum değiştiren isteklerde tarayıcı 'cross-site' diyorsa red. Sunucu yalnız 127.0.0.1'de dinler; bu denetim tarayıcı üzerinden gelen saldırıyı kapatır."""
        port = self.server.server_address[1]
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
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
        if ctype == "text/html":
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
        if p.startswith("/api/pack") or p == "/api/asset-roles" or p.startswith("/asset/"):
            A = assets_mod()
            if A is None:
                return self._send(501, {"error": "varlık kütüphanesi için proje sanal ortamı gerekir (Pillow)"})
            try:
                if p == "/api/asset-roles":
                    return self._send(200, {"image_roles": [{"id": r, "help": A.ROLE_HELP[r], "max": A.IMAGE_ROLES[r]} for r in A.IMAGE_ROLES], "audio_events": A.AUDIO_EVENTS, "moods": A.MOODS,
                                            "limits": A.LIMITS})
                if p == "/api/packs":
                    return self._send(200, A.list_packs())
                m = re.match(r"^/api/pack/([a-z0-9-]+)$", p)
                if m:
                    return self._send(200, A.get_pack(m.group(1)))
                m = re.match(r"^/asset/([a-z0-9-]+)/([a-f0-9]{10})$", p)
                if m:
                    f, mime = A.asset_path(m.group(1), m.group(2))
                    return self._send(200, f.read_bytes(), mime)
            except A.AssetError as e:
                return self._send(404, {"error": str(e)})
        if p == "/api/artgen/status":
            from studio import artgen
            ready, info = artgen.mflux_ready()
            return self._send(200, {"ready": ready, "info": info, "styles": list(artgen.STYLES)})
        if p == "/api/analytics":
            from studio import analytics as AN
            return self._send(200, AN.compute_dashboard(RUNS))
        if p == "/api/analytics/ua":
            from studio import analytics as AN
            return self._send(200, AN.compute_ua_attribution(RUNS))
        if p == "/api/analytics/ua/sample.csv":
            from studio import analytics as AN
            raw = AN.sample_ua_csv(RUNS).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="ua_events_sample.csv"')
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            return self.wfile.write(raw)
        if p == "/api/rag/search":
            from studio import rag as RG
            q = parse_qs(urlparse(self.path).query).get("q", [""])[0]
            docs = RG.load_winners(RUNS)
            mem = RG.CreativeMemory(docs, embedder=RG.ollama_embed)
            hits = mem.search(q, top_k=5) if q.strip() else []
            return self._send(200, {"indexed": len(docs), "mode": mem.mode, "hits": hits})
        mc = re.match(r"^/api/run/([A-Za-z0-9_-]+)/compliance/([A-Za-z0-9_-]+)$", p)
        if mc:
            d = run_dir(mc.group(1))
            fp = d and (d / "variants" / f"{mc.group(2)}.html")
            if not fp or not fp.exists():
                return self._send(404, {"error": "variant not found"})
            from studio import export as EX
            store_url = parse_qs(urlparse(self.path).query).get("store_url", [None])[0]
            return self._send(200, {"networks": EX.check_all_networks(fp.read_text(encoding="utf-8", errors="replace"), store_url=store_url)})
        me = re.match(r"^/api/run/([A-Za-z0-9_-]+)/export/([A-Za-z0-9_-]+)/([a-z0-9_]+)$", p)
        if me:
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
        mcfg = re.match(r"^/api/run/([A-Za-z0-9_-]+)/config/([A-Za-z0-9_-]+)$", p)
        if mcfg:
            d = run_dir(mcfg.group(1))
            fp = d and (d / "variants" / f"{mcfg.group(2)}.config.json")
            if not fp or not fp.exists():
                return self._send(404, {"error": "config not found"})
            return self._send(200, json.loads(fp.read_text(encoding="utf-8")))
        mvid = re.match(r"^/api/run/([A-Za-z0-9_-]+)/video/([A-Za-z0-9_.-]+\.mp4)$", p)
        if mvid:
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
        if p in ("/logo.svg", "/favicon.svg"):
            return self._send(200, (HERE / "logo.svg").read_bytes(), "image/svg+xml")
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
            return self._send(200, json.loads((HERE / "presets.json").read_text()))
        if p == "/api/status":
            return self._send(200, {**ollama_status(), **manager().busy()})
        if p == "/api/jobs":
            return self._send(200, [{k: v for k, v in j.items() if k != "log"} for j in manager().list()])
        m = re.match(r"^/api/job/([a-f0-9]{10})$", p)
        if m:
            q = dict(x.split("=", 1) for x in urlparse(self.path).query.split("&") if "=" in x)
            try:
                off = max(0, int(q.get("offset", 0) or 0))
            except ValueError:
                return self._send(400, {"error": "offset must be an integer"})
            j = manager().get(m.group(1), off)
            return self._send(200, j) if j else self._send(404, {"error": "yok"})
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
            out = []
            for d in sorted((x for x in RUNS.iterdir() if x.is_dir()), key=lambda x: (x / "manifest.json").stat().st_mtime if (x / "manifest.json").exists() else x.stat().st_mtime, reverse=True) if RUNS.exists() else []:
                if (d / "manifest.json").exists():
                    m = json.loads((d / "manifest.json").read_text())
                    cfg = m.get("config") or {}
                    out.append({"id": d.name, "game": (m.get("brief") or {}).get("game_name"), "status": m.get("status"), "variants": len(m.get("variants", [])),
                                "module": m.get("module"), "style": cfg.get("style"), "scene": cfg.get("scene"), "font": cfg.get("font"), "character": cfg.get("character"),
                                "passed": sum(1 for v in m.get("variants", []) if v.get("ok")), "sec": m.get("sec"),
                                "decided": len(latest_decisions(d)), "pending": len(pending_revisions(d)), "prepared": (d / "review" / "review.json").exists()})
            return self._send(200, out)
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

    def do_POST(self):
        if not self._guard():
            return
        if self.path.startswith("/api/pack"):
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
                    return self._send(200, A.add_image(m.group(1), body, q.get("role", ""), tags, q.get("label", ""), frames=int(q.get("frames") or 1), fps=int(q.get("fps") or 12)))
                m = re.match(r"^/api/pack/([a-z0-9-]+)/asset/([a-f0-9]{10})$", u.path)
                if m:
                    r = json.loads(body)
                    return self._send(200, A.update_asset(m.group(1), m.group(2), role=r.get("role"), tags=r.get("tags"), label=r.get("label")))
                m = re.match(r"^/api/pack/([a-z0-9-]+)/asset/([a-f0-9]{10})/delete$", u.path)
                if m:
                    A.delete_asset(m.group(1), m.group(2))
                    return self._send(200, {"ok": True})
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
        if self.path == "/api/brandkit":
            try:
                n = int(self.headers.get("Content-Length", 0))
                assert 0 < n <= 4000
                kit = json.loads(self.rfile.read(n))
                from studio import brandkit
                f = brandkit.to_brief_fields(kit)
                return self._send(200, {"brand_theme": f["brand_theme"], "adjusted": f["adjusted"]})
            except Exception as e:  # noqa: BLE001
                return self._send(400, {"error": str(e)[:200] or repr(e)[:150]})
        if self.path == "/api/sim/block_blast":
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
        if self.path == "/api/sim/bottle_sort":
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
        if self.path == "/api/sim/merge_up":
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
        if self.path == "/api/sim/match3":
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
        if self.path == "/api/analytics/sql":
            try:
                n = int(self.headers.get("Content-Length", 0))
                assert 0 < n <= 8000
                body = json.loads(self.rfile.read(n))
                from studio import analytics as AN
                return self._send(200, AN.run_readonly_sql(RUNS, body.get("sql") or ""))
            except Exception as e:  # noqa: BLE001
                return self._send(400, {"error": str(e)[:260]})
        if self.path == "/api/analytics/ua/promote":
            try:
                from studio import analytics as AN
                return self._send(200, AN.promote_ua_winners(RUNS))
            except Exception as e:  # noqa: BLE001
                return self._send(400, {"error": str(e)[:260]})
        if self.path == "/api/analytics/ua/upload":
            try:
                n = int(self.headers.get("Content-Length", 0))
                assert 0 < n <= 2_000_000
                csv_text = self.rfile.read(n).decode("utf-8", errors="replace")
                from studio import analytics as AN
                return self._send(200, AN.ingest_ua_csv(RUNS, csv_text))
            except Exception as e:  # noqa: BLE001
                return self._send(400, {"error": str(e)[:260]})
        if self.path == "/api/analytics/ua/reset":
            try:
                from studio import analytics as AN
                return self._send(200, AN.reset_ua_csv(RUNS))
            except Exception as e:  # noqa: BLE001
                return self._send(400, {"error": str(e)[:260]})
        if self.path == "/api/tweak/render":
            try:
                n = int(self.headers.get("Content-Length", 0))
                assert 0 < n <= 80000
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
        if self.path == "/api/generate":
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
        mvg = re.match(r"^/api/run/([A-Za-z0-9_-]+)/video$", self.path)
        if mvg:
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
        mr = re.match(r"^/api/run/([A-Za-z0-9_-]+)/revise$", self.path)
        if mr:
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
        md = re.match(r"^/api/run/([A-Za-z0-9_-]+)/delete$", self.path)
        if md:
            d = run_dir(md.group(1))
            if not d:
                return self._send(404, {"error": "yok"})
            if any(j.get("run_id") == d.name and j.get("status") in ("running", "queued") for j in manager().list()):
                return self._send(409, {"error": "bu run için çalışan bir iş var"})
            trash = RUNS / "_trash"
            trash.mkdir(exist_ok=True)
            dest = trash / f"{d.name}-{datetime.now().strftime('%Y%m%d%H%M%S')}"
            d.rename(dest)           # kalıcı silme yok: çöp klasörüne taşınır (kararlar/etiketler geri alınabilir), listelerde görünmez
            return self._send(200, {"ok": True, "trash": dest.name})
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
        with (d / "decisions.jsonl").open("a") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        self._send(200, {"ok": True})


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8767
    print(f"İnceleme: http://localhost:{port}  (runs: {RUNS})", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()

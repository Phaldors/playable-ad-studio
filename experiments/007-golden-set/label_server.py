"""Gold set labeling server (standard library only). Usage: python label_server.py [port=8766]
Labels are added to labels/labels.jsonl file (last record for the same sample is valid, history is preserved). LABELS_PATH environment variable changes the path.
Phase 1: 60 samples. Phase 2 (repeat, test-retest): opens 7 days after phase 1 ends, 15 samples are re-asked."""
import json
import os
import random
import sys
import time
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).parent
DATA = HERE / "data"
LABELS = Path(os.environ.get("LABELS_PATH", HERE / "labels" / "labels.jsonl"))
RETEST_DAYS = int(os.environ.get("RETEST_DAYS", "7"))
RETEST_N = 15
HM = LABELS.parent / "hook_match.jsonl"   # hook–game alignment: single question separate from main schema (2026-11-05)
HM_ENUM = {"evet", "kismen", "hayir"}
AUDIT = LABELS.parent / "audit_round.jsonl"   # label audit round (blind relabeling); does not touch main labels
AUDIT_SET = LABELS.parent / "audit_set.json"


def audit_latest():
    d = {}
    if AUDIT.exists():
        for x in AUDIT.read_text().splitlines():
            if x.strip():
                r = json.loads(x)
                d[r["id"]] = r
    return d


def hm_latest():
    d = {}
    if HM.exists():
        for x in HM.read_text().splitlines():
            if x.strip():
                r = json.loads(x)
                d[r["id"]] = r
    return d
ENUMS = {"hook_clear": {"evet", "kismen", "hayir"}, "tone_fit": {"evet", "kismen", "hayir"}, "brand_ok": {"yok", "var", "emin_degil"},
         "mechanic_fit": {"evet", "kismen", "hayir"}, "verdict": {"kabul", "revize", "ret"}}


def items():
    pub = json.loads((DATA / "items_public.json").read_text())
    for it in pub:
        it["ad"].pop("module", None)  # mechanic name is not shown: labeler must understand from screen/play
    return pub


def read_labels():
    if not LABELS.exists():
        return []
    return [json.loads(x) for x in LABELS.read_text().splitlines() if x.strip()]


def latest(labels, phase):
    d = {}
    for r in labels:
        if r["phase"] == phase:
            d[r["id"]] = r
    return d


def phase_state(phase):
    its = items()
    labels = read_labels()
    done1 = latest(labels, 1)
    if phase == 1:
        order = [i["id"] for i in its]
        return {"phase": 1, "order": order, "done": len(latest(labels, 1)), "total": len(order), "locked": None}
    if len(done1) < len(its):
        return {"phase": 2, "order": [], "done": 0, "total": RETEST_N, "locked": f"Önce faz 1 bitmeli ({len(done1)}/{len(its)})"}
    finished = max(datetime.fromisoformat(r["ts"]) for r in done1.values())
    unlock = finished + timedelta(days=RETEST_DAYS)
    if datetime.now() < unlock:
        return {"phase": 2, "order": [], "done": 0, "total": RETEST_N, "locked": f"Tekrar fazı {unlock:%Y-%m-%d %H:%M} tarihinde açılır"}
    rng = random.Random(17)
    order = rng.sample([i["id"] for i in its], RETEST_N)
    return {"phase": 2, "order": order, "done": len(latest(labels, 2)), "total": RETEST_N, "locked": None}


class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        b = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype + ("; charset=utf-8" if ctype.startswith("text") or ctype == "application/json" else ""))
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def log_message(self, *a):
        pass

    def do_GET(self):
        u = urlparse(self.path)
        p = u.path
        if p == "/":
            return self._send(200, (HERE / "label_ui.html").read_bytes(), "text/html")
        if p == "/audit":
            return self._send(200, (HERE / "audit_ui.html").read_bytes(), "text/html")
        if p == "/api/audit/state":
            order = json.loads(AUDIT_SET.read_text())["order"]   # only shuffled order; source/reason info is not provided
            return self._send(200, {"order": order, "total": len(order), "labeled": {k: 1 for k in audit_latest()}, "locked": None})
        if p == "/hook":
            return self._send(200, (HERE / "hook_ui.html").read_bytes(), "text/html")
        if p == "/api/hm/state":
            ids = [i for i in latest(read_labels(), 1)]
            order = random.Random(23).sample(ids, len(ids))  # fixed shuffled order, independent of source type
            return self._send(200, {"order": order, "total": len(order), "labeled": {k: 1 for k in hm_latest()}})
        if p == "/api/state":
            phase = int(dict(x.split("=") for x in u.query.split("&") if "=" in x).get("phase", 1))
            st = phase_state(phase)
            labels = latest(read_labels(), phase)
            st["labeled"] = {k: {"verdict": v["answers"]["verdict"]} for k, v in labels.items()}
            return self._send(200, st)
        if p.startswith("/api/item/"):
            iid = p.rsplit("/", 1)[1]
            it = next((i for i in items() if i["id"] == iid), None)
            if not it:
                return self._send(404, {"error": "yok"})
            phase = int(dict(x.split("=") for x in u.query.split("&") if "=" in x).get("phase", 1))
            it = {**it, "prev": (latest(read_labels(), phase).get(iid) or {}).get("answers")}
            return self._send(200, it)
        if p.startswith("/img/") and p.endswith(".png") and "/" not in p[5:]:
            f = DATA / "images" / p[5:]
            return self._send(200, f.read_bytes(), "image/png") if f.exists() else self._send(404, b"", "text/plain")
        if p.startswith("/play/") and p.endswith(".html") and "/" not in p[6:]:
            f = DATA / "html" / p[6:]
            return self._send(200, f.read_bytes(), "text/html") if f.exists() else self._send(404, b"", "text/plain")
        self._send(404, b"", "text/plain")

    def do_POST(self):
        if self.path == "/api/audit/label":
            try:
                r = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                assert r["id"] in json.loads(AUDIT_SET.read_text())["order"]
                a = r["answers"]
                enums = {**ENUMS, "hook_match": HM_ENUM}
                assert set(a) == set(enums) and all(a[k] in enums[k] for k in enums)
                row = {"ts": datetime.now().isoformat(timespec="seconds"), "id": r["id"], "answers": a, "unsure": bool(r.get("unsure")),
                       "reason": str(r.get("reason", ""))[:500], "ms": int(r.get("ms", 0))}
            except Exception as e:  # noqa: BLE001
                return self._send(400, {"error": repr(e)[:120]})
            with AUDIT.open("a") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            return self._send(200, {"ok": True})
        if self.path == "/api/hm/label":
            try:
                r = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                assert any(i["id"] == r["id"] for i in items()) and r["hook_match"] in HM_ENUM
                row = {"ts": datetime.now().isoformat(timespec="seconds"), "id": r["id"], "hook_match": r["hook_match"],
                       "reason": str(r.get("reason", ""))[:300], "ms": int(r.get("ms", 0))}
            except Exception as e:  # noqa: BLE001
                return self._send(400, {"error": repr(e)[:120]})
            with HM.open("a") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            return self._send(200, {"ok": True})
        if self.path != "/api/label":
            return self._send(404, {"error": "yok"})
        try:
            r = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            assert r["phase"] in (1, 2) and any(i["id"] == r["id"] for i in items())
            a = r["answers"]
            assert set(a) == set(ENUMS) and all(a[k] in ENUMS[k] for k in ENUMS)
            row = {"ts": datetime.now().isoformat(timespec="seconds"), "id": r["id"], "phase": r["phase"], "answers": a,
                   "unsure": bool(r.get("unsure")), "reason": str(r.get("reason", ""))[:500], "ms": int(r.get("ms", 0))}
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": repr(e)[:120]})
        LABELS.parent.mkdir(parents=True, exist_ok=True)
        with LABELS.open("a") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        self._send(200, {"ok": True})


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8766
    print(f"Etiketleme: http://localhost:{port}  (etiketler: {LABELS})", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()

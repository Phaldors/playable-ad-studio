"""Playtest agent (MVP): a VLM plays the playable in a headless browser from screenshots; tools measure the findings and verify them by replaying.

Design (decisions):
- **Fake clock** (Playwright clock): the game stays frozen while the agent thinks and advances a fixed time after an action. A slow VLM can thereby play real-time
  games (runner, catch, tap_score); same seed + same actions = same game (deterministic replay). Not measured: real-time reflexes.
- **Set-of-marks**: elements that look clickable in the DOM are drawn with numbered red boxes; the agent taps/drags by number or by 0-1000 coordinates.
  The agent does not see the module name or the DOM; only the screenshot + the MEASURED effect of its previous actions.
- **Two kinds of findings**: (1) tool measurements (JS error, unresponsive screen, store opening on a non-CTA tap, CTA not opening the store on win) - verified by
  replay; (2) agent claims (a problem it saw on screen) - labelled UNVERIFIED and never presented as a tool finding.
- Budget: at most `max_steps` actions and `max_sec` seconds. Outcome: won | finished | stuck | budget | error.

Usage: python -m studio.playtest <playable.html> [--model qwen3-vl:8b-instruct] [--steps 12] [--out dir]"""
from __future__ import annotations

import argparse
import base64
import io
import json
import time
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from . import gates
from .checks import touch_drag
from .endpoints import OLLAMA_URL as _OLLAMA

URL = _OLLAMA
DEFAULT_MODEL = "qwen3-vl:8b-instruct"
VW, VH = 390, 844
PRE_MS = 500             # game clock advances this much just before a NEXT action (timers/locks should be released)
OBS_MS = 300             # time advances this much for the screen the agent will see after the action (to show transient states)
START_MS = 400
READY_REAL_MS = 300       # game starts when MRAID is ready; the stub is ready after 150 ms (real time)
NO_REACTION_LIMIT = 4    # this many consecutive ineffective actions = "unresponsive"

PROMPT = """You are an automated QA tester playing a mobile game ad (a "playable") on a phone screen. The screenshot shows the current screen. Red numbered boxes mark elements that look interactive (the marks may be incomplete or missing, for example when the whole screen is the control).
Your job: work out how the game works from what you see, play it to make progress and win, and report anything that looks broken.
The game is paused while you think; it only advances after your action. Things you see on screen (for example revealed cards) may disappear a moment later, so remember what you saw.

What the test harness measured after your previous actions:
{history}

Choose ONE next action:
- tap: tap a marked element (target = mark number) or a point (x, y in 0-1000 coordinates, origin top-left of the screenshot)
- drag: drag from a marked element or point to another (target = mark number or x, y; to = mark number or x2, y2)
- wait: do nothing for a short moment
- finish: stop testing, because the game is won (a large call-to-action button appears centered over a dimmed screen) or because you are stuck and cannot make any progress
Use -1 for every field you do not use. In "issue" write one short sentence only if you notice something that looks broken or confusing (text cut off, overlapping elements, unreadable text, something that should react but does not); otherwise leave it empty."""

SCHEMA = {"type": "object", "properties": {
    "observation": {"type": "string"}, "action": {"type": "string", "enum": ["tap", "drag", "wait", "finish"]},
    "target": {"type": "integer"}, "to": {"type": "integer"},
    "x": {"type": "integer"}, "y": {"type": "integer"}, "x2": {"type": "integer"}, "y2": {"type": "integer"}, "issue": {"type": "string"}},
    "required": ["observation", "action", "target", "to", "x", "y", "x2", "y2", "issue"]}

MARKS_JS = """() => { const out=[], cta=document.getElementById('cta');
  for (const e of document.querySelectorAll('body *')) {
    const r=e.getBoundingClientRect(); if (r.width<14||r.height<14) continue;
    const cx=r.x+r.width/2, cy=r.y+r.height/2; if (cx<0||cy<0||cx>=innerWidth||cy>=innerHeight) continue;
    const s=getComputedStyle(e); if (s.pointerEvents==='none' || (e.closest && e.closest('#mute'))) continue; if (s.visibility==='hidden'||s.display==='none'||parseFloat(s.opacity)<0.2) continue;
    if (e.id==='mute') continue;
    const tag=e.tagName.toLowerCase();
    const clickable = ['button','a','canvas'].includes(tag) || e.hasAttribute('onclick') || typeof e.onclick==='function' || s.cursor==='pointer' || s.cursor==='grab';
    if (!clickable) continue;
    out.push({x:r.x, y:r.y, w:r.width, h:r.height, cta: !!(cta && (e===cta || cta.contains(e)))}); }
  return out; }"""

SETTLE_JS = "document.getAnimations().forEach(a => { try { a.finish(); } catch (e) {} })"   # CSS animations work with real time (not dependent on fake clock): finish before observation, state should be deterministic

STATE_JS = """() => ({ score: (document.getElementById('score')||{}).textContent || '', ended: document.body.classList.contains('ended') || (document.getElementById('cta')||{classList:{contains:()=>false}}).classList.contains('pulse'),
  mut: window.__mut || 0, store: (window.__mraid && window.__mraid.calls.filter(c => c.fn === 'open').length) || 0 })"""


def _small(im):
    return im.resize((VW // 2, VH // 2))


def _dedupe(marks):
    out = []
    for m in marks:
        c = (m["x"] + m["w"] / 2, m["y"] + m["h"] / 2)
        if all(abs(c[0] - (o["x"] + o["w"] / 2)) > 8 or abs(c[1] - (o["y"] + o["h"] / 2)) > 8 for o in out):
            out.append(m)
    return out[:16]


def _draw(png: bytes, marks) -> bytes:
    img = Image.open(io.BytesIO(png)).convert("RGB")
    d = ImageDraw.Draw(img)
    font = ImageFont.load_default(size=18)
    for i, m in enumerate(marks, 1):
        d.rectangle([m["x"], m["y"], m["x"] + m["w"], m["y"] + m["h"]], outline=(255, 30, 30), width=2)
        d.rectangle([m["x"], m["y"], m["x"] + 22, m["y"] + 22], fill=(255, 30, 30))
        d.text((m["x"] + 4, m["y"] + 1), str(i), fill=(255, 255, 255), font=font)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


class Session:
    """Browser session controlled by game time for single playable."""

    def __init__(self, browser, html_path: Path):
        self.page, self.errors, _blocked, self._close = gates.make_page_factory(browser)(VW, VH)
        self.page.clock.install(time=0)
        self.page.clock.pause_at(5000)
        self.page.goto(Path(html_path).resolve().as_uri(), wait_until="load")
        self.page.wait_for_timeout(READY_REAL_MS)   # REAL time: MRAID stub "ready" timer is independent of the fake clock; starts when the game is ready (AD.onReady)
        self.page.clock.run_for(START_MS)
        self.marks = []
        self._acted = False

    def close(self):
        self._close()

    def state(self) -> dict:
        return self.page.evaluate(STATE_JS)

    def screenshot(self) -> bytes:
        return self.page.screenshot()

    def observe(self) -> tuple[bytes, list]:
        """(marked screenshot, marks). Marks are used in action parsing."""
        self.page.evaluate(SETTLE_JS)
        self.marks = _dedupe(self.page.evaluate(MARKS_JS))
        return _draw(self.screenshot(), self.marks), self.marks

    def _pt(self, d: dict, mark_key: str, x_key: str, y_key: str):
        mk = d.get(mark_key, -1)
        if isinstance(mk, int) and 1 <= mk <= len(self.marks):
            m = self.marks[mk - 1]
            return m["x"] + m["w"] / 2, m["y"] + m["h"] / 2, m["cta"]
        x, y = d.get(x_key, -1), d.get(y_key, -1)
        if x is None or y is None or x < 0 or y < 0:
            return None
        return min(max(x / 1000 * VW, 1), VW - 1), min(max(y / 1000 * VH, 1), VH - 1), False

    def act(self, d: dict) -> dict:
        """Applies the action, advances game time, returns the MEASURED effect."""
        if self._acted:
            self.page.clock.run_for(PRE_MS)      # game time flows after the screen seen by the agent (e.g., mismatched cards return)
        self._acted = True
        self.page.evaluate(SETTLE_JS)
        before_img = Image.open(io.BytesIO(self.screenshot()))
        s0, e0 = self.state(), len(self.errors)
        info = {"valid": True, "cta_tap": False}
        a = d.get("action")
        if a == "tap":
            p = self._pt(d, "target", "x", "y")
            if p is None:
                info["valid"] = False
            else:
                self.page.touchscreen.tap(p[0], p[1])
                info["cta_tap"] = p[2] or bool(self.page.evaluate(
                    "([x,y]) => { const e=document.elementFromPoint(x,y), c=document.getElementById('cta'); return !!(c && e && (e===c||c.contains(e))); }", [p[0], p[1]]))
        elif a == "drag":
            p, q = self._pt(d, "target", "x", "y"), self._pt(d, "to", "x2", "y2")
            if p is None or q is None:
                info["valid"] = False
            else:
                on_cta = "([x,y]) => { const e=document.elementFromPoint(x,y), c=document.getElementById('cta'); return !!(c && e && (e===c||c.contains(e))); }"
                info["cta_tap"] = p[2] or q[2] or bool(self.page.evaluate(on_cta, [p[0], p[1]])) or bool(self.page.evaluate(on_cta, [q[0], q[1]]))  # Dragging starting/ending on CTA is CTA interaction
                touch_drag(self.page, p[0], p[1], q[0], q[1])
        elif a != "wait":
            info["valid"] = False
        self.page.clock.run_for(OBS_MS)
        self.page.evaluate(SETTLE_JS)
        s1 = self.state()
        after_img = Image.open(io.BytesIO(self.screenshot()))
        diff = gates.diff_ratio(_small(before_img), _small(after_img))
        info.update(diff=round(diff, 4), mut=s1["mut"] - s0["mut"], score_before=s0["score"], score_after=s1["score"], ended=s1["ended"],
                    store_calls=s1["store"] - s0["store"], new_errors=self.errors[e0:], won=s1["ended"])
        info["reacted"] = diff > 0.002 or info["mut"] > 3 or s0["score"] != s1["score"]
        return info


def effect_text(step: int, d: dict, info: dict) -> str:
    what = {"tap": f"tap {d.get('target') if d.get('target', -1) > 0 else (d.get('x'), d.get('y'))}", "drag": f"drag {d.get('target') if d.get('target', -1) > 0 else (d.get('x'), d.get('y'))} -> "
            f"{d.get('to') if d.get('to', -1) > 0 else (d.get('x2'), d.get('y2'))}", "wait": "wait", "finish": "finish"}.get(d.get("action"), str(d.get("action")))
    if not info.get("valid", True):
        return f"step {step}: {what} -> INVALID (could not resolve the target)"
    bits = [f"screen changed {info['diff'] * 100:.0f}%" if info["reacted"] else "no visible change"]
    if info["score_before"] != info["score_after"]:
        bits.append(f"score text '{info['score_before']}' -> '{info['score_after']}'")
    if info["won"]:
        bits.append("the call-to-action button is now emphasized (game ended)")
    if info["new_errors"]:
        bits.append("JavaScript error: " + info["new_errors"][0][:80])
    return f"step {step}: {what} -> " + "; ".join(bits)


class PlaytestVLM:
    def __init__(self, model: str = DEFAULT_MODEL):
        self.model = model

    def decide(self, png: bytes, history: list[str]) -> dict:
        text = PROMPT.format(history="\n".join(history[-6:]) or "(none yet; this is the first screen)")
        body = {"model": self.model, "stream": False, "think": False, "format": SCHEMA, "keep_alive": "30m", "options": {"temperature": 0.2, "seed": 1, "num_ctx": 8192},
                "messages": [{"role": "user", "content": text, "images": [base64.b64encode(png).decode()]}]}
        for _ in range(2):
            req = urllib.request.Request(URL + "/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
            try:
                r = json.load(urllib.request.urlopen(req, timeout=900))
                break
            except urllib.error.HTTPError as e:
                if e.code == 400 and "think" in body:
                    body.pop("think")
                    continue
                raise
        try:
            return json.loads(r["message"]["content"])
        except Exception:  # noqa: BLE001
            return {"action": "wait", "observation": "(yanıt çözümlenemedi)", "issue": "", "target": -1, "to": -1, "x": -1, "y": -1, "x2": -1, "y2": -1}


def _issues_from_trace(trace: list[dict]) -> list[dict]:
    """Findings from tool measurement (verifiable) + agent claims (unverified)."""
    issues, streak = [], 0
    for t in trace:
        info = t["effect"]
        if info.get("new_errors"):
            issues.append({"type": "js_error", "step": t["step"], "evidence": info["new_errors"][0], "source": "tool"})
        if info.get("store_calls", 0) > 0 and not info.get("cta_tap"):
            issues.append({"type": "store_opened_on_non_cta", "step": t["step"], "evidence": f"{info['store_calls']} mraid.open çağrısı, CTA dışı eylemde", "source": "tool"})
        if t["action"].get("action") in ("tap", "drag") and info.get("valid", True) and not info.get("reacted") and not info.get("cta_tap"):
            streak += 1
            if streak == NO_REACTION_LIMIT:
                issues.append({"type": "unresponsive", "step": t["step"], "evidence": f"art arda {NO_REACTION_LIMIT} dokunma/sürükleme eyleminde ekran değişmedi", "source": "tool"})
        else:
            streak = 0
        if t["action"].get("issue"):
            issues.append({"type": "agent_claim", "step": t["step"], "evidence": t["action"]["issue"][:200], "source": "agent", "verified": False})
    return issues


def run_playtest(browser, html_path: Path, agent, *, max_steps: int = 12, max_sec: float = 600, frames_dir: Path | None = None, log=print) -> dict:
    """Plays the agent. `agent.decide(png, history) -> dict`. Return: report (JSON compatible)."""
    t0 = time.time()
    s = Session(browser, html_path)
    trace, history, outcome = [], [], "budget"
    load_errors = list(s.errors)
    try:
        for step in range(1, max_steps + 1):
            if time.time() - t0 > max_sec:
                outcome = "budget"
                break
            png, _marks = s.observe()
            if frames_dir:
                Path(frames_dir).mkdir(parents=True, exist_ok=True)
                (Path(frames_dir) / f"step{step:02d}.png").write_bytes(png)
            d = agent.decide(png, history)
            if d.get("action") == "finish":
                trace.append({"step": step, "action": d, "effect": {"valid": True, "diff": 0, "reacted": False, "won": s.state()["ended"], "new_errors": [], "store_calls": 0, "cta_tap": False}})
                outcome = "won" if s.state()["ended"] else "finished"
                break
            info = s.act(d)
            trace.append({"step": step, "action": d, "effect": info})
            history.append(effect_text(step, d, info))
            log(f"  {history[-1]}")
            if info["won"]:
                outcome = "won"
                break
        else:
            outcome = "budget"
        issues = _issues_from_trace(trace)
        for e in load_errors:      # errors occurring while page loads (pre-action)
            issues.insert(0, {"type": "js_error", "step": 0, "evidence": e, "source": "tool"})
        if any(i["type"] == "unresponsive" for i in issues) and outcome in ("budget", "finished"):
            outcome = "stuck"
        cta = None
        if outcome == "won":     # does CTA actually open the store after winning (deterministic check)
            before = s.state()["store"]
            r = s.page.evaluate("(() => { const b=document.getElementById('cta').getBoundingClientRect(); return [b.x+b.width/2, b.y+b.height/2]; })()")
            s.page.touchscreen.tap(r[0], r[1])
            s.page.clock.run_for(300)
            calls = s.state()["store"] - before
            cta = {"store_calls": calls, "ok": calls == 1}
            if calls != 1:
                issues.append({"type": "cta_store_call", "step": len(trace), "evidence": f"kazanma sonrası CTA {calls} mraid.open çağrısı yaptı (beklenen 1)", "source": "tool"})
        final = s.state()
    except Exception as e:  # noqa: BLE001
        trace_err = repr(e)[:200]
        s.close()
        return {"outcome": "error", "error": trace_err, "steps": len(trace), "issues": [], "trace": trace, "sec": round(time.time() - t0, 1)}
    s.close()
    return {"outcome": outcome, "steps": len(trace), "final_score": final["score"], "won": outcome == "won", "cta_check": cta, "issues": issues,
            "actions": [{k: t["action"].get(k) for k in ("action", "target", "to", "x", "y", "x2", "y2")} for t in trace], "trace": trace,
            "sec": round(time.time() - t0, 1)}


class Replay:
    """'Agent' that repeats recorded actions exactly (for re-validation)."""

    def __init__(self, actions):
        self.actions, self.i = list(actions), 0

    def decide(self, png, history):
        if self.i >= len(self.actions):
            return {"action": "finish", "observation": "", "issue": "", "target": -1, "to": -1, "x": -1, "y": -1, "x2": -1, "y2": -1}
        a = dict(self.actions[self.i])
        self.i += 1
        a.setdefault("observation", "")
        a.setdefault("issue", "")
        return {k: (-1 if v is None else v) for k, v in a.items()}


def verify(browser, html_path: Path, report: dict) -> dict:
    """Replays recorded actions with a fake clock: are tool findings and results reproduced? Adds `reproduced` fields to the report."""
    if report.get("outcome") == "error":
        return report
    rep = run_playtest(browser, html_path, Replay(report["actions"]), max_steps=len(report["actions"]) + 1, log=lambda *_: None)
    kinds2 = {(i["type"], i["step"]) for i in rep["issues"] if i["source"] == "tool"}
    for i in report["issues"]:
        if i["source"] == "tool":
            i["reproduced"] = (i["type"], i["step"]) in kinds2
    report["replay"] = {"same_final_score": rep.get("final_score") == report.get("final_score"), "same_outcome": rep["outcome"] in (report["outcome"], "finished") or rep["outcome"] == report["outcome"],
                        "outcome": rep["outcome"]}
    return report


def to_markdown(report: dict, name: str = "") -> str:
    L = [f"# Playtest raporu {name}".strip(), "",
         f"**Sonuç:** {report['outcome']} · **adım:** {report['steps']} · **süre:** {report['sec']} sn · **son skor metni:** {report.get('final_score', '—')}", ""]
    if report["outcome"] == "error":
        return "\n".join(L + [f"Hata: {report.get('error')}"])
    if report.get("cta_check"):
        L.append(f"- Kazanma sonrası CTA: {'mağaza çağrısı 1 kez yapıldı ✓' if report['cta_check']['ok'] else 'SORUN: ' + str(report['cta_check']['store_calls']) + ' çağrı'}")
    if report.get("replay"):
        L.append(f"- Tekrar oynatma (aynı eylemler, sahte saat): aynı sonuç={report['replay']['same_outcome']}, aynı skor={report['replay']['same_final_score']}")
    L += ["", "## Bulgular"]
    tool = [i for i in report["issues"] if i["source"] == "tool"]
    claims = [i for i in report["issues"] if i["source"] == "agent"]
    L += [f"- **[araç ölçümü]** {i['type']} (adım {i['step']}): {i['evidence']}" + (f" — tekrar oynatmada {'yeniden üretildi' if i.get('reproduced') else 'yeniden ÜRETİLEMEDİ'}" if "reproduced" in i else "") for i in tool] or ["- Araç ölçümüyle bulunan sorun yok."]
    L += [f"- [ajan iddiası, doğrulanmamış] adım {i['step']}: {i['evidence']}" for i in claims]
    L += ["", "## İz", ""]
    for t in report["trace"]:
        L.append(f"{t['step']}. {t['action'].get('action')} — {str(t['action'].get('observation', ''))[:140]}")
    L += ["", "_Ajan düşünürken oyun donuk tutulur (sahte saat); gerçek zamanlı refleks ölçülmez. Ajan iddiaları doğrulanmamıştır; araç bulguları tekrar oynatmayla doğrulanır._"]
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("html")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--steps", type=int, default=12)
    ap.add_argument("--out", help="report and frames folder (default: <html folder>/playtest)")
    ap.add_argument("--no-verify", action="store_true")
    a = ap.parse_args()
    from playwright.sync_api import sync_playwright
    html = Path(a.html)
    out = Path(a.out) if a.out else html.parent / "playtest" / html.stem
    out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        try:
            rep = run_playtest(browser, html, PlaytestVLM(a.model), max_steps=a.steps, frames_dir=out / "frames")
            if not a.no_verify:
                verify(browser, html, rep)
        finally:
            browser.close()
    rep["model"] = a.model
    (out / "playtest.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False))
    (out / "playtest.md").write_text(to_markdown(rep, html.stem))
    print(f"\nSonuç: {rep['outcome']}  adım: {rep['steps']}  süre: {rep['sec']} sn  rapor: {out}/playtest.md")


if __name__ == "__main__":
    main()

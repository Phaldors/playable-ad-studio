"""Playable-to-Video Ad Generator (MP4 export for TikTok, Reels, Shorts, Meta, YouTube).

Captures live automated gameplay of any rendered playable ad HTML in headless Chrome
via CDP Screencast at 2x device pixel ratio and encodes a social-ready H.264 MP4
using ffmpeg (yuv420p, +faststart).
"""
from __future__ import annotations

import base64
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

VIDEO_PRESETS: dict[str, dict] = {
    "9:16": {"label": "9:16 Portrait (TikTok / Reels / Shorts)", "slug": "9x16", "vw": 360, "vh": 640, "scale": 2, "out_w": 720, "out_h": 1280},
    "1:1": {"label": "1:1 Square (Meta / IG Feed)", "slug": "1x1", "vw": 450, "vh": 450, "scale": 2, "out_w": 900, "out_h": 900},
    "16:9": {"label": "16:9 Landscape (YouTube / AppLovin)", "slug": "16x9", "vw": 640, "vh": 360, "scale": 2, "out_w": 1280, "out_h": 720},
}


def has_ffmpeg() -> bool:
    return shutil.which("ffmpeg") is not None


def _autoplay_step(page) -> bool:
    """Execute one realistic gameplay interaction via module hooks or smart field taps."""
    ended = page.evaluate("() => document.body.classList.contains('ended')")
    if ended:
        return False

    # Try module-specific smart moves via window.__ad
    act = page.evaluate("""() => {
      const ad = window.__ad;
      if (!ad) return null;
      // Bottle Sort: follow solver move
      if (typeof ad.solve === 'function' && typeof ad.rect === 'function') {
        const sol = ad.solve();
        if (sol && sol.length) {
          const [a, b] = sol[0];
          return { kind: 'pair', a: ad.rect(a), b: ad.rect(b) };
        }
      }
      // Merge Up: follow optimal pair
      if (typeof ad.pair === 'function' && typeof ad.rect === 'function') {
        const p = ad.pair();
        if (p && p.length >= 2) {
          return { kind: 'pair', a: ad.rect(p[0]), b: ad.rect(p[1]) };
        }
      }
      // Match-3: follow valid move or opening rocket
      if (typeof ad.hint === 'function') {
        const h = ad.hint();
        if (h && h.a && h.b) return { kind: 'pair', a: h.a, b: h.b };
      }
      // Fallback: tap a visible interactive tile/cell inside #field
      const els = Array.from(document.querySelectorAll('#field .cell, #field .tile, #field .mu-slot.has, #field .btube, #field .bb-piece, #field button'));
      if (els.length) {
        const el = els[Math.floor(Math.random() * els.length)];
        const r = el.getBoundingClientRect();
        if (r.width > 8 && r.height > 8) {
          return { kind: 'tap', a: { x: r.left + r.width / 2, y: r.top + r.height / 2 } };
        }
      }
      const f = document.getElementById('field');
      if (f) {
        const r = f.getBoundingClientRect();
        return { kind: 'tap', a: { x: r.left + r.width * (0.25 + Math.random() * 0.5), y: r.top + r.height * (0.25 + Math.random() * 0.5) } };
      }
      return null;
    }""")

    if not act:
        return True
    try:
        if act["kind"] == "pair":
            page.mouse.click(act["a"]["x"], act["a"]["y"])
            page.wait_for_timeout(240)
            page.mouse.click(act["b"]["x"], act["b"]["y"])
        else:
            page.mouse.click(act["a"]["x"], act["a"]["y"])
    except Exception:  # noqa: BLE001
        pass
    return True


def render_video_ad(
    html_path: Path,
    out_mp4: Path,
    aspect: str = "9:16",
    duration_sec: int = 10,
    fps: int = 30,
    autoplay: bool = True,
) -> dict:
    """Record a playable ad HTML into a social-ready H.264 MP4 file."""
    if not has_ffmpeg():
        raise RuntimeError("ffmpeg is not installed on PATH")
    html_path = Path(html_path)
    if not html_path.exists():
        raise FileNotFoundError(str(html_path))

    preset = VIDEO_PRESETS.get(aspect) or VIDEO_PRESETS["9:16"]
    duration_sec = max(5, min(20, int(duration_sec)))
    fps = max(20, min(60, int(fps)))
    out_mp4 = Path(out_mp4)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    from playwright.sync_api import sync_playwright

    workdir = Path(tempfile.mkdtemp(prefix="pas_vid_"))
    frames: list[tuple[float, Path]] = []
    t_start = time.time()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                channel="chrome",
                headless=True,
                args=[f"--force-device-scale-factor={preset['scale']}"],
            )
            ctx = browser.new_context(viewport={"width": preset["vw"], "height": preset["vh"]})
            page = ctx.new_page()
            cdp = ctx.new_cdp_session(page)

            def on_frame(ev):
                fp = workdir / f"{len(frames):05d}.jpg"
                fp.write_bytes(base64.b64decode(ev["data"]))
                frames.append((float(ev["metadata"].get("timestamp") or time.time()), fp))
                try:
                    cdp.send("Page.screencastFrameAck", {"sessionId": ev["sessionId"]})
                except Exception:  # noqa: BLE001
                    pass

            cdp.on("Page.screencastFrame", on_frame)
            page.goto(html_path.resolve().as_uri(), wait_until="load")
            page.wait_for_timeout(450)
            cdp.send(
                "Page.startScreencast",
                {
                    "format": "jpeg",
                    "quality": 90,
                    "maxWidth": preset["out_w"],
                    "maxHeight": preset["out_h"],
                    "everyNthFrame": 1,
                },
            )
            page.wait_for_timeout(700)
            deadline = time.time() + duration_sec
            while time.time() < deadline:
                if autoplay:
                    alive = _autoplay_step(page)
                    if not alive:
                        page.wait_for_timeout(1400)
                        break
                page.wait_for_timeout(650)
            try:
                cdp.send("Page.stopScreencast")
            finally:
                ctx.close()
                browser.close()

        if len(frames) < 2:
            raise RuntimeError("not enough frames captured from Chrome screencast")

        lst = workdir / "frames.txt"
        t_end = frames[-1][0] + 0.35
        with open(lst, "w", encoding="utf-8") as f:
            for i, (ts, fp) in enumerate(frames):
                nxt = frames[i + 1][0] if i + 1 < len(frames) else t_end
                dur = max(0.016, min(2.0, nxt - ts))
                f.write(f"file '{fp}'\nduration {dur:.4f}\n")
            f.write(f"file '{frames[-1][1]}'\n")

        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-f", "concat", "-safe", "0", "-i", str(lst),
                "-vf", f"fps={fps},scale={preset['out_w']}:{preset['out_h']}:flags=lanczos,format=yuv420p",
                "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-movflags", "+faststart",
                str(out_mp4),
            ],
            check=True,
        )
    finally:
        shutil.rmtree(workdir, ignore_errors=True)

    return {
        "ok": True,
        "filename": out_mp4.name,
        "aspect": aspect,
        "width": preset["out_w"],
        "height": preset["out_h"],
        "fps": fps,
        "frames": len(frames),
        "size_kb": round(out_mp4.stat().st_size / 1024, 1),
        "elapsed_sec": round(time.time() - t_start, 2),
    }

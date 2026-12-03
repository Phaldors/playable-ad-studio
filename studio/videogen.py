"""Playable-to-Video Ad Generator (MP4 export for TikTok, Reels, Shorts, Meta, YouTube).

Captures live automated gameplay of any rendered playable ad HTML in headless Chrome
via CDP Screencast at 2x device pixel ratio, synthesizes matching procedural background
music (WAV -> AAC), optionally renders a social Hook Banner overlay, and encodes a
ready-to-upload H.264 MP4 using ffmpeg (yuv420p, +faststart).
"""
from __future__ import annotations

import base64
import math
import shutil
import struct
import subprocess
import tempfile
import time
import wave
from pathlib import Path

VIDEO_PRESETS: dict[str, dict] = {
    "9:16": {"label": "9:16 Portrait (TikTok / Reels / Shorts)", "slug": "9x16", "vw": 390, "vh": 694, "scale": 2, "out_w": 720, "out_h": 1280},
    "1:1": {"label": "1:1 Square (Meta / IG Feed)", "slug": "1x1", "vw": 450, "vh": 450, "scale": 2, "out_w": 900, "out_h": 900},
    "16:9": {"label": "16:9 Landscape (YouTube / AppLovin)", "slug": "16x9", "vw": 640, "vh": 360, "scale": 2, "out_w": 1280, "out_h": 720},
}

MUSIC_THEMES: dict[str, dict] = {
    "royal_harp": {"bpm": 116, "notes": [523.25, 659.25, 783.99, 1046.5, 783.99, 659.25, 587.33, 880.0], "bass": [130.81, 130.81, 146.83, 196.0], "wave": "harp"},
    "cozy_ukulele": {"bpm": 108, "notes": [392.0, 493.88, 587.33, 783.99, 659.25, 587.33, 493.88, 523.25], "bass": [196.0, 146.83, 164.81, 130.81], "wave": "pluck"},
    "dungeon_tension": {"bpm": 124, "notes": [220.0, 261.63, 329.63, 311.13, 220.0, 246.94, 293.66, 329.63], "bass": [110.0, 110.0, 98.0, 87.31], "wave": "pulse"},
    "arcade_rush": {"bpm": 142, "notes": [523.25, 659.25, 783.99, 1046.5, 987.77, 783.99, 880.0, 1174.66], "bass": [130.81, 164.81, 196.0, 174.61], "wave": "square"},
}


def has_ffmpeg() -> bool:
    return shutil.which("ffmpeg") is not None


def synth_theme_wav(out_wav: Path, theme: str = "royal_harp", duration_sec: float = 10.0, sr: int = 22050) -> Path:
    """Synthesize a clean, looping procedural theme soundtrack to a mono 16-bit WAV file."""
    spec = MUSIC_THEMES.get(theme) or MUSIC_THEMES["royal_harp"]
    bpm = spec["bpm"]
    step_sec = 60.0 / bpm / 2.0  # 8th-note steps
    notes = spec["notes"]
    bass = spec["bass"]
    kind = spec["wave"]
    total = int(max(1.0, duration_sec) * sr)

    buf = bytearray(total * 2)
    for i in range(total):
        t = i / sr
        step = int(t / step_sec)
        local_t = t - step * step_sec
        nf = notes[step % len(notes)]
        bf = bass[(step // 4) % len(bass)]

        # Envelope for lead arpeggio
        env = math.exp(-local_t * (6.5 if kind in ("harp", "pluck") else 4.2))
        if kind == "harp":
            lead = (0.7 * math.sin(2 * math.pi * nf * t) + 0.25 * math.sin(4 * math.pi * nf * t)) * env
        elif kind == "pluck":
            lead = (0.65 * math.sin(2 * math.pi * nf * t) + 0.3 * math.sin(6 * math.pi * nf * t)) * env
        elif kind == "pulse":
            lead = (1.0 if math.sin(2 * math.pi * nf * t) >= 0 else -1.0) * 0.45 * env
        else:
            lead = (1.0 if math.sin(2 * math.pi * nf * t) >= 0 else -1.0) * 0.38 * env

        b_env = math.exp(-(t % (step_sec * 4)) * 2.4)
        low = 0.35 * math.sin(2 * math.pi * bf * t) * b_env
        # Fade in/out edges cleanly
        fade = min(1.0, t / 0.25, max(0.0, (duration_sec - t) / 0.4))
        sample = max(-0.92, min(0.92, (lead * 0.55 + low * 0.45) * 0.65 * fade))
        struct.pack_into("<h", buf, i * 2, int(sample * 32767))

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(buf)
    return out_wav


def _autoplay_step(page) -> bool:
    """Execute one smart gameplay interaction via module hooks or fallback taps."""
    ended = page.evaluate("() => document.body.classList.contains('ended')")
    if ended:
        return False

    act = page.evaluate("""() => {
      const ad = window.__ad;
      if (!ad) return null;
      // 0. Step-based modules (e.g. a sorting game)
      if (typeof ad.step === 'function') {
        return ad.step() ? { kind: 'done' } : { kind: 'wait' };
      }
      // 1. Match-3: bestMove() -> real combo swap
      if (typeof ad.bestMove === 'function' && typeof ad.rect === 'function') {
        if (typeof ad.busy === 'function' && ad.busy()) return { kind: 'wait' };
        const m = ad.bestMove();
        if (m && m.a && m.b) {
          return { kind: 'pair', a: ad.rect(m.a[0], m.a[1]), b: ad.rect(m.b[0], m.b[1]) };
        }
      }
      // 2. Block Blast: smart placement via ad.place()
      if (typeof ad.tray === 'function' && typeof ad.grid === 'function' && typeof ad.place === 'function') {
        const g = ad.grid(), N = g.length, tr = ad.tray();
        if (ad.cleared && ad.cleared() === 0 && typeof ad.firstMove === 'function') {
          const fm = ad.firstMove();
          if (fm && ad.place(0, fm[0], fm[1])) return { kind: 'done' };
        }
        let best = null;
        for (let i = 0; i < tr.length; i++) {
          if (!tr[i] || tr[i].used) continue;
          const sh = tr[i].sh;
          for (let y = 0; y < N; y++) {
            for (let x = 0; x < N; x++) {
              let ok = true, adj = 0;
              for (const [dx, dy] of sh) {
                const nx = x + dx, ny = y + dy;
                if (nx < 0 || ny < 0 || nx >= N || ny >= N || g[ny][nx]) { ok = false; break; }
                if (nx > 0 && g[ny][nx-1]) adj++;
                if (nx + 1 < N && g[ny][nx+1]) adj++;
                if (ny > 0 && g[ny-1][nx]) adj++;
                if (ny + 1 < N && g[ny+1][nx]) adj++;
              }
              if (ok && (!best || adj > best.adj)) best = { i, x, y, adj };
            }
          }
        }
        if (best && ad.place(best.i, best.x, best.y)) return { kind: 'done' };
      }
      // 3. Bottle Sort: follow solver move
      if (typeof ad.solve === 'function' && typeof ad.rect === 'function') {
        const sol = ad.solve();
        if (sol && sol.length) {
          const [a, b] = sol[0];
          return { kind: 'pair', a: ad.rect(a), b: ad.rect(b) };
        }
      }
      // 4. Merge Up: follow optimal pair
      if (typeof ad.pair === 'function' && typeof ad.rect === 'function') {
        const p = ad.pair();
        if (p && p.length >= 2) {
          return { kind: 'pair', a: ad.rect(p[0]), b: ad.rect(p[1]) };
        }
      }
      // Fallback: tap a visible interactive element inside #field
      const els = Array.from(document.querySelectorAll('#field .cell, #field .tile, #field .mu-slot.has, #field .btube, #field button'));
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

    if not act or act.get("kind") in ("wait", "done"):
        return True
    try:
        if act["kind"] == "pair":
            page.mouse.click(act["a"]["x"], act["a"]["y"])
            page.wait_for_timeout(200)
            page.mouse.click(act["b"]["x"], act["b"]["y"])
        else:
            page.mouse.click(act["a"]["x"], act["a"]["y"])
    except Exception:  # noqa: BLE001
        pass
    return True


def _inject_hook_banner(page, text: str) -> None:
    if not text.strip():
        return
    page.evaluate("""(txt) => {
      const b = document.createElement('div');
      b.id = 'pas-hook-banner';
      b.textContent = txt;
      b.style.cssText = 'position:fixed;top:10px;left:50%;transform:translateX(-50%);z-index:9999;max-width:88%;padding:7px 16px;border-radius:99px;background:rgba(15,23,42,.88);color:#fff;font:800 14px/1.25 system-ui,-apple-system,sans-serif;text-align:center;border:2px solid #facc15;box-shadow:0 6px 20px rgba(0,0,0,.45);pointer-events:none;transition:opacity .45s ease';
      document.body.appendChild(b);
      setTimeout(() => { b.style.opacity = '0'; }, 3200);
    }""", text.strip()[:80])


def render_video_ad(
    html_path: Path,
    out_mp4: Path,
    aspect: str = "9:16",
    duration_sec: int = 10,
    fps: int = 30,
    autoplay: bool = True,
    music: str = "royal_harp",
    hook_banner: str = "",
) -> dict:
    """Record a playable ad HTML into a social-ready H.264 MP4 file with optional AAC audio & hook overlay."""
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
            if hook_banner:
                _inject_hook_banner(page, hook_banner)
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
                        page.wait_for_timeout(1500)
                        break
                page.wait_for_timeout(600)
            try:
                cdp.send("Page.stopScreencast")
            finally:
                ctx.close()
                browser.close()

        if len(frames) < 2:
            raise RuntimeError("not enough frames captured from Chrome screencast")

        lst = workdir / "frames.txt"
        t_end = frames[-1][0] + 0.35
        clip_dur = 0.0
        with open(lst, "w", encoding="utf-8") as f:
            for i, (ts, fp) in enumerate(frames):
                nxt = frames[i + 1][0] if i + 1 < len(frames) else t_end
                dur = max(0.016, min(2.0, nxt - ts))
                clip_dur += dur
                f.write(f"file '{fp}'\nduration {dur:.4f}\n")
            f.write(f"file '{frames[-1][1]}'\n")

        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst)]
        has_audio = bool(music and music != "none")
        if has_audio:
            wav_p = synth_theme_wav(workdir / "music.wav", theme=music, duration_sec=max(2.0, clip_dur + 0.5))
            cmd += ["-i", str(wav_p)]

        cmd += [
            "-vf", f"fps={fps},scale={preset['out_w']}:{preset['out_h']}:flags=lanczos,format=yuv420p",
            "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-movflags", "+faststart",
        ]
        if has_audio:
            cmd += ["-c:a", "aac", "-b:a", "128k", "-shortest"]
        cmd.append(str(out_mp4))
        subprocess.run(cmd, check=True)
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
        "audio": music if has_audio else "none",
        "size_kb": round(out_mp4.stat().st_size / 1024, 1),
        "elapsed_sec": round(time.time() - t_start, 2),
    }

"""High-quality screen recorder for demo videos.

Playwright's built-in video is a low-bitrate VP8 stream at CSS-pixel size. This recorder takes JPEG frames from the Chrome DevTools screencast at
device-pixel size (launch Chrome with --force-device-scale-factor=2 and a 1280x720 viewport -> 2560x1440 frames), keeps the capture timestamps and
encodes them with ffmpeg into a constant-fps H.264 file.

    frames, secs = record_hq(browser, workdir, fn, viewport=(1280, 720))   # fn(page) drives the page
    frames_to_mp4(frames, out_mp4, skip=1.2)                              # skip: seconds to drop at the start (page load)
"""
from __future__ import annotations

import base64
import shutil
import subprocess
import time
from pathlib import Path


def record_hq(browser, workdir: Path, fn, viewport=(1280, 720), quality=92, scale=2):
    shutil.rmtree(workdir, ignore_errors=True)
    workdir.mkdir(parents=True)
    ctx = browser.new_context(viewport={"width": viewport[0], "height": viewport[1]})
    page = ctx.new_page()
    cdp = ctx.new_cdp_session(page)
    frames: list[tuple[float, Path]] = []

    def on_frame(ev):
        p = workdir / f"{len(frames):05d}.jpg"
        p.write_bytes(base64.b64decode(ev["data"]))
        frames.append((ev["metadata"]["timestamp"], p))
        try:
            cdp.send("Page.screencastFrameAck", {"sessionId": ev["sessionId"]})
        except Exception:  # noqa: BLE001
            pass

    cdp.on("Page.screencastFrame", on_frame)
    cdp.send("Page.startScreencast", {"format": "jpeg", "quality": quality, "maxWidth": viewport[0] * scale, "maxHeight": viewport[1] * scale, "everyNthFrame": 1})
    t0 = time.time()
    try:
        fn(page)
    finally:
        try:
            cdp.send("Page.stopScreencast")
        finally:
            ctx.close()
    return frames, time.time() - t0


def frames_to_mp4(frames, out: Path, fps=30, size=(2560, 1440), crf=15, skip=0.0, speed=1.0):
    """skip: seconds dropped from the start; speed: >1 speeds the clip up (timestamps are divided)."""
    if skip:
        t_start = frames[0][0] + skip
        frames = [f for f in frames if f[0] >= t_start] or frames[-1:]
    if len(frames) < 2:
        raise RuntimeError("not enough frames")
    lst = out.with_suffix(".txt")
    t_end = frames[-1][0] + 0.25
    with open(lst, "w") as f:
        for i, (ts, p) in enumerate(frames):
            nxt = frames[i + 1][0] if i + 1 < len(frames) else t_end
            f.write(f"file '{p}'\nduration {max(0.001, (nxt - ts) / speed):.4f}\n")
        f.write(f"file '{frames[-1][1]}'\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-vf", f"fps={fps},scale={size[0]}:{size[1]}:flags=lanczos,format=yuv420p",
                    "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), str(out)], check=True)

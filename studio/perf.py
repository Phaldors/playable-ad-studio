"""Performance probe (ADVISORY, not a gate): frame times and long tasks in Chrome with the CPU slowed down (4x by default).

Why not a gate: the measurement is desktop Chrome with a CDP CPU throttle, so it is approximate; it does not model a real phone's GPU, thermal limits or WebView, and
timing varies in a parallel test run. So it does NOT take part in `all_pass` / the strict gates; it appears in reports as a warning and does not replace a real-device test.
Thresholds (warning): frame time p95 > 50 ms (below about 20 fps), a single long task > 200 ms, or more than 500 ms of long tasks in total while loading.
Usage: python -m studio.perf file.html [--throttle 4]"""
from __future__ import annotations

import time
from pathlib import Path

P95_MS, LONG_TASK_MS, LOAD_LONG_TOTAL_MS = 50.0, 200.0, 500.0

INIT = """window.__lt = []; try { new PerformanceObserver(function(l){ l.getEntries().forEach(function(e){ window.__lt.push([e.startTime, e.duration]); }); }).observe({ type: 'longtask', buffered: true }); } catch(e) {}"""
FRAMES = """(secs) => new Promise(res => { const d = []; let last = performance.now(); const end = last + secs * 1000;
  function f(t){ d.push(t - last); last = t; if (t < end) requestAnimationFrame(f); else res(d); } requestAnimationFrame(f); })"""


def _frames(deltas: list[float]) -> list[float]:
    """Frame durations: INITIAL measurement (startup latency) is taken BEFORE sorting; then it is sorted. (Previously taken after sorting, causing the smallest frame to be lost.)"""
    return sorted(deltas[1:] if len(deltas) > 2 else deltas)


def probe(browser, html_path, throttle: float = 4.0, seconds: float = 3.0, viewport=(390, 844)) -> dict:
    from .gates import MRAID_STUB
    ctx = browser.new_context(viewport={"width": viewport[0], "height": viewport[1]}, is_mobile=True, has_touch=True, device_scale_factor=1)
    ctx.add_init_script(MRAID_STUB)
    ctx.add_init_script(INIT)
    try:
        page = ctx.new_page()
        cdp = ctx.new_cdp_session(page)
        cdp.send("Emulation.setCPUThrottlingRate", {"rate": throttle})
        t0 = time.time()
        page.goto(Path(html_path).resolve().as_uri())
        page.wait_for_timeout(600)
        load_lt = page.evaluate("window.__lt.reduce((a, e) => a + e[1], 0)")
        handle = page.evaluate_handle(FRAMES, seconds)
        for gx, gy in [(0.3, 0.4), (0.5, 0.5), (0.7, 0.4), (0.4, 0.6), (0.6, 0.35), (0.5, 0.45)]:     # frame time during gameplay: touches
            page.touchscreen.tap(viewport[0] * gx, viewport[1] * gy)
            page.wait_for_timeout(int(seconds * 1000 / 7))
        d = handle.json_value()
        lts = page.evaluate("window.__lt")
    finally:
        ctx.close()
    d = _frames(d)
    n = len(d)
    p = lambda q: d[min(n - 1, int(q * n))] if n else 0.0           # noqa: E731
    res = {"throttle": throttle, "frames": n, "fps_avg": round(1000 * n / max(1e-9, sum(d)), 1) if n else 0.0, "p50_ms": round(p(0.5), 1), "p95_ms": round(p(0.95), 1),
           "max_ms": round(d[-1], 1) if n else 0.0, "long_tasks": len(lts), "longest_task_ms": round(max([e[1] for e in lts] or [0]), 1), "load_long_task_ms": round(load_lt, 1),
           "wall_s": round(time.time() - t0, 1)}
    why = []
    if res["p95_ms"] > P95_MS:
        why.append(f"frame time p95 {res['p95_ms']} ms > {P95_MS:.0f} ms at {throttle}x CPU slowdown")
    if res["longest_task_ms"] > LONG_TASK_MS:
        why.append(f"a single task took {res['longest_task_ms']} ms (> {LONG_TASK_MS:.0f} ms)")
    if res["load_long_task_ms"] > LOAD_LONG_TOTAL_MS:
        why.append(f"{res['load_long_task_ms']} ms of long tasks while loading (> {LOAD_LONG_TOTAL_MS:.0f} ms)")
    res["verdict"] = "warn" if why else "ok"
    res["reasons"] = why
    res["advisory"] = "Desktop Chrome with CPU throttling approximates, but does not replace, a real phone."
    return res


def main():
    import argparse
    import json
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("html")
    ap.add_argument("--throttle", type=float, default=4.0)
    a = ap.parse_args()
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        print(json.dumps(probe(b, a.html, a.throttle), indent=1))
        b.close()


if __name__ == "__main__":
    main()

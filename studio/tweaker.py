"""What the Tweaker does with the config on screen: validate it, check it in Chrome, save it as a variant, export it for the ad networks or as video."""
from __future__ import annotations

import io
import json
import re
import tempfile
import zipfile
from pathlib import Path

from . import export, render
from .config import AdConfig

ZIP_NETWORKS = ("applovin", "unity", "ironsource", "meta", "google", "mintegral")


def normalise_config(raw: dict) -> dict:
    """The browser sends a rendered config back: drop the computed asset hash and turn a null asset pack into an empty one."""
    config = dict(raw)
    config.pop("asset_sha", None)
    if config.get("asset_pack") is None:
        config["asset_pack"] = ""
    return config


def parse_config(raw: dict | None) -> AdConfig:
    return AdConfig.model_validate(normalise_config(raw or {}))


def size_kb(html: str) -> float:
    return round(len(html.encode("utf-8")) / 1024, 1)


def validation_message(error) -> str:
    """The first three pydantic errors as one short line for the screen."""
    messages = []
    for item in error.errors()[:3]:
        location = ".".join(str(x) for x in item.get("loc") or () if x != "__root__")
        message = str(item.get("msg") or "invalid value").replace("Value error, ", "")
        messages.append(f"{location}: {message}" if location else message)
    return " · ".join(messages)


def render_preview(config: dict | None, network: str | None, store_url: str | None) -> str:
    html = render.render_html(parse_config(config))
    return export.wrap_html(html, network, store_url=store_url) if network and network != "raw" else html


def networks_zip(config: AdConfig, store_url: str | None, balance_report: dict) -> bytes:
    """Standalone HTML, one file per ad network, the config, and the balance report if there is one."""
    html = render.render_html(config)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("standalone.html", html)
        for network in ZIP_NETWORKS:
            archive.writestr(f"{network}.html", export.wrap_html(html, network, store_url=store_url or config.store_url))
        archive.writestr("config.json", json.dumps(config.model_dump(), indent=2, ensure_ascii=False))
        if balance_report:
            archive.writestr("difficulty_report.json", json.dumps(balance_report, indent=2, ensure_ascii=False))
    return buffer.getvalue()


def check_in_chrome(config: AdConfig) -> dict:
    """Render the ad and run the delivery gates on it in real Chrome."""
    from playwright.sync_api import sync_playwright

    from . import gates

    html = render.render_html(config)
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as handle:
        handle.write(html)
        path = Path(handle.name)
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="chrome", headless=True)
            result = gates.check_file(browser, path)
            browser.close()
    finally:
        path.unlink(missing_ok=True)
    flat = result.get("flat") or {}
    failed = [{"gate": name, "detail": (result.get("details") or {}).get(name)} for name, ok in flat.items() if not ok]
    return {"all_pass": bool(result.get("all_pass")), "strict": bool(result.get("all_pass_strict")),
            "passed": sum(1 for ok in flat.values() if ok), "total": len(flat), "failed": failed[:5], "size_kb": size_kb(html)}


def _next_variant_id(variants_dir: Path) -> str:
    numbers = [int(m.group(1)) for p in variants_dir.glob("v*.html") if (m := re.match(r"^v(\d+)$", p.stem))]
    return f"v{(max(numbers) + 1) if numbers else 0:02d}"


def _record_in_manifest(run_dir: Path, entry: dict) -> None:
    """Add or update the variant in the run's manifest. The files are already saved, so a broken manifest must not turn that into an error."""
    path = run_dir / "manifest.json"
    if not path.exists():
        return
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
        variants = manifest.setdefault("variants", [])
        existing = next((v for v in variants if v.get("id") == entry["id"]), None)
        if existing is None:
            variants.append(entry)
        else:
            existing.update(entry)
        path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass


def save_variant(run_dir: Path, config: AdConfig, variant: str, as_new: bool) -> dict:
    """Write config and HTML into the run. A tweaked variant is unchecked until the gates run again (ok=None)."""
    html = render.render_html(config)
    variants_dir = run_dir / "variants"
    variants_dir.mkdir(exist_ok=True)
    if as_new:
        variant = _next_variant_id(variants_dir)
    (variants_dir / f"{variant}.config.json").write_text(json.dumps(config.model_dump(), indent=2, ensure_ascii=False), encoding="utf-8")
    (variants_dir / f"{variant}.html").write_text(html, encoding="utf-8")
    size = size_kb(html)
    _record_in_manifest(run_dir, {"id": variant, "ok": None, "checked": False, "failed": [], "size_kb": size, "axes": ["tweaked"],
                                  "hook": (config.texts.hook if config.texts else "")})
    return {"variant": variant, "as_new": as_new, "size_kb": size}


def render_video(run_dir: Path, html_path: Path, variant: str, options: dict) -> dict:
    """Record the variant as a video ad; out-of-range options fall back to safe values."""
    from . import videogen

    aspect = str(options.get("aspect") or "9:16")
    if aspect not in videogen.VIDEO_PRESETS:
        aspect = "9:16"
    seconds = max(5, min(20, int(options.get("duration") or 10)))
    target = run_dir / "videos" / f"{variant}_{videogen.VIDEO_PRESETS[aspect]['slug']}_{seconds}s.mp4"
    result = videogen.render_video_ad(html_path, target, aspect=aspect, duration_sec=seconds, autoplay=options.get("autoplay", True) is not False,
                                      music=str(options.get("music") or "royal_harp"), hook_banner=str(options.get("hook_banner") or "")[:80])
    result["url"] = f"/api/run/{run_dir.name}/video/{target.name}"
    return result

"""Ad Network Export Packager & Compliance Checker.

Wraps a standalone PlayableAdStudio HTML into network-ready packages for:
  - applovin   (AppLovin MAX · MRAID 2.0 · single HTML · <= 5 MB)
  - unity      (Unity Ads · MRAID 2.0 + viewableChange · single HTML · <= 5 MB)
  - ironsource (IronSource / LevelPlay · dapi.js adapter · single HTML · <= 5 MB)
  - meta       (Meta / Facebook Playable · FbPlayableAd.onCTAClick · single HTML · <= 2 MB)
  - google     (Google Ads · ExitApi.exit() · ZIP with index.html · <= 5 MB)
  - mintegral  (Mintegral · gameReady/install/gameEnd · ZIP with index.html · <= 5 MB)
"""
from __future__ import annotations

import io
import re
import zipfile
from pathlib import Path

from . import profiles

MB = 1024 * 1024

NETWORKS: dict[str, dict] = {
    "applovin": {
        "name": "AppLovin MAX",
        "format": "html",
        "limit_mb": 5.0,
        "sdk": "MRAID 2.0 (mraid.open)",
    },
    "unity": {
        "name": "Unity Ads",
        "format": "html",
        "limit_mb": 5.0,
        "sdk": "MRAID 2.0 + viewableChange",
    },
    "ironsource": {
        "name": "IronSource / LevelPlay",
        "format": "html",
        "limit_mb": 5.0,
        "sdk": "dapi.js (dapi.openStoreUrl)",
    },
    "meta": {
        "name": "Meta (Facebook)",
        "format": "html",
        "limit_mb": 2.0,
        "sdk": "FbPlayableAd.onCTAClick()",
    },
    "google": {
        "name": "Google Ads",
        "format": "zip",
        "limit_mb": 5.0,
        "sdk": "ExitApi.exit() + ad.size meta",
    },
    "mintegral": {
        "name": "Mintegral",
        "format": "zip",
        "limit_mb": 5.0,
        "sdk": "gameReady() / install() / gameEnd()",
    },
}

_ADAPTERS: dict[str, str] = {
    "ironsource": """<script id="net-ironsource">
(function(){
  function bindDapi(){
    if(!window.dapi){ return; }
    var orig = window.AD && window.AD.openStore;
    if(window.AD){ window.AD.openStore = function(){ try{ dapi.openStoreUrl(); }catch(e){ if(orig){ orig(); } } }; }
    dapi.addEventListener('viewableChange', function(e){
      var v = e && typeof e.isViewable === 'boolean' ? e.isViewable : !!e;
      if(v){ window.__adResume && window.__adResume(); } else { window.__adPause && window.__adPause(); }
    });
  }
  if(window.dapi && dapi.isReady && dapi.isReady()){ bindDapi(); }
  else if(window.dapi && dapi.addEventListener){ dapi.addEventListener('ready', bindDapi); }
})();
</script>""",
    "meta": """<meta name="ad.size" content="width=320,height=480">
<script id="net-meta">
(function(){
  function patch(){
    if(!window.AD){ return; }
    var orig = window.AD.openStore;
    window.AD.openStore = function(){
      if(window.FbPlayableAd && typeof FbPlayableAd.onCTAClick === 'function'){ FbPlayableAd.onCTAClick(); }
      else if(orig){ orig(); }
    };
  }
  if(document.readyState === 'loading'){ document.addEventListener('DOMContentLoaded', patch); } else { patch(); }
})();
</script>""",
    "google": """<meta name="ad.size" content="width=320,height=480">
<script id="net-google">
(function(){
  function patch(){
    if(!window.AD){ return; }
    var orig = window.AD.openStore;
    window.AD.openStore = function(){
      if(window.ExitApi && typeof ExitApi.exit === 'function'){ ExitApi.exit(); }
      else if(orig){ orig(); }
    };
  }
  if(document.readyState === 'loading'){ document.addEventListener('DOMContentLoaded', patch); } else { patch(); }
})();
</script>""",
    "mintegral": """<script id="net-mintegral">
(function(){
  window.gameStart = function(){ window.__adResume && window.__adResume(); };
  window.gameClose = function(){ window.__adPause && window.__adPause(); };
  function patch(){
    if(window.AD){
      var orig = window.AD.openStore;
      window.AD.openStore = function(){
        if(typeof window.install === 'function'){ window.install(); }
        else if(orig){ orig(); }
      };
    }
    if(typeof window.gameReady === 'function'){ try{ window.gameReady(); }catch(e){} }
    if(window.MutationObserver && document.body){
      var sentEnd = false;
      new MutationObserver(function(){
        if(!sentEnd && document.body.classList.contains('ended')){
          sentEnd = true;
          if(typeof window.gameEnd === 'function'){ try{ window.gameEnd(); }catch(e){} }
        }
      }).observe(document.body, { attributes: true, attributeFilter: ['class'] });
    }
  }
  if(document.readyState === 'loading'){ document.addEventListener('DOMContentLoaded', patch); } else { patch(); }
})();
</script>""",
}


def wrap_html(html: str, network: str, store_url: str | None = None) -> str:
    """Return network-adapted single HTML."""
    if network not in NETWORKS:
        raise ValueError(f"Unknown ad network {network!r}; valid: {sorted(NETWORKS)}")
    out = html
    if store_url:
        out = out.replace("https://example.com/store", store_url.strip())
    adapter = _ADAPTERS.get(network)
    if adapter:
        if f'id="net-{network}"' not in out:
            m = re.search(r"</head>", out, re.I)
            if m:
                out = out[:m.start()] + adapter + "\n" + out[m.start():]
            else:
                out = adapter + "\n" + out
    return out


def check_compliance(html: str, network: str) -> dict:
    """Static compliance report for a wrapped playable HTML on a specific network."""
    if network not in NETWORKS:
        raise ValueError(f"Unknown ad network {network!r}")
    meta = NETWORKS[network]
    size = len(html.encode("utf-8"))
    limit_bytes = int(meta["limit_mb"] * MB)
    ext = profiles._ext_refs(html)
    has_placeholder = "example.com/store" in html

    checks = [
        {"name": f"File size <= {meta['limit_mb']:g} MB", "ok": size <= limit_bytes,
         "detail": f"{size / 1024:.0f} KB ({size / MB:.2f} MB)"},
        {"name": "Self-contained (0 external requests)", "ok": len(ext) == 0,
         "detail": "clean" if not ext else f"{len(ext)} external ref(s)"},
        {"name": "Store URL configured", "ok": not has_placeholder, "warn_only": True,
         "detail": "ready" if not has_placeholder else "placeholder example.com/store (set before launch)"},
    ]
    if network in ("applovin", "unity"):
        checks.append({"name": "MRAID ready + openStore", "ok": bool(re.search(r"\bmraid\b", html) and re.search(r"\.open\(", html)), "detail": "present"})
    if network == "unity":
        checks.append({"name": "Viewability pause/resume", "ok": bool(re.search(r"viewableChange", html)), "detail": "present"})
    if network == "ironsource":
        checks.append({"name": "dapi.openStoreUrl adapter", "ok": "dapi.openStoreUrl" in html, "detail": "injected"})
    if network == "meta":
        checks.append({"name": "FbPlayableAd.onCTAClick adapter", "ok": "FbPlayableAd.onCTAClick" in html, "detail": "injected"})
    if network == "google":
        checks.append({"name": "ExitApi.exit + ad.size meta", "ok": ("ExitApi.exit" in html and 'name="ad.size"' in html), "detail": "injected"})
    if network == "mintegral":
        checks.append({"name": "gameReady / install / gameEnd", "ok": ("gameReady" in html and "window.install" in html and "gameEnd" in html), "detail": "injected"})

    hard_fail = [c for c in checks if not c["ok"] and not c.get("warn_only")]
    warns = [c for c in checks if not c["ok"] and c.get("warn_only")]
    status = "fail" if hard_fail else ("warn" if warns else "pass")
    return {
        "network": network,
        "name": meta["name"],
        "format": meta["format"],
        "sdk": meta["sdk"],
        "status": status,
        "ok": len(hard_fail) == 0,
        "size_kb": round(size / 1024, 1),
        "limit_mb": meta["limit_mb"],
        "checks": checks,
    }


def export_bundle(html: str, network: str, stem: str = "playable", store_url: str | None = None) -> tuple[bytes, str, str, dict]:
    """Build downloadable bytes, filename, mime, and compliance dict for one network."""
    wrapped = wrap_html(html, network, store_url=store_url)
    comp = check_compliance(wrapped, network)
    safe = re.sub(r"[^a-zA-Z0-9_-]+", "_", stem).strip("_") or "playable"
    if NETWORKS[network]["format"] == "zip":
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("index.html", wrapped.encode("utf-8"))
        return buf.getvalue(), f"{safe}_{network}.zip", "application/zip", comp
    return wrapped.encode("utf-8"), f"{safe}_{network}.html", "text/html; charset=utf-8", comp


def export_all_zip(html: str, stem: str = "playable", store_url: str | None = None) -> tuple[bytes, list[dict]]:
    """Package all 6 ad networks + a Markdown compliance report into one ZIP archive."""
    safe = re.sub(r"[^a-zA-Z0-9_-]+", "_", stem).strip("_") or "playable"
    buf = io.BytesIO()
    reports: list[dict] = []
    lines = [f"# Ad Network Export Compliance Report — {safe}", "", "| Network | Format | Size | Status | SDK |", "| --- | --- | --- | --- | --- |"]
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for net in NETWORKS:
            data, fname, _, comp = export_bundle(html, net, stem=safe, store_url=store_url)
            zf.writestr(f"{net}/{fname}", data)
            reports.append(comp)
            lines.append(f"| {comp['name']} | `{comp['format']}` | {comp['size_kb']} KB / {comp['limit_mb']:g} MB | **{comp['status'].upper()}** | {comp['sdk']} |")
        zf.writestr("COMPLIANCE_REPORT.md", "\n".join(lines) + "\n")
    return buf.getvalue(), reports


def export_batch_zip(items: list[dict], networks: list[str] | None = None, stem: str = "playable", store_url: str | None = None) -> tuple[bytes, list[dict]]:
    """One ZIP for many variants: <network>/<variant>_<network>.<ext> plus a Markdown report with one row per variant and network.

    `items` = [{"id": "v03", "html": "...", "gates_ok": True|False|None}]. `networks` = None means all six.
    """
    nets = list(NETWORKS) if not networks else networks
    bad = [n for n in nets if n not in NETWORKS]
    if bad:
        raise ValueError(f"unknown network: {', '.join(bad)}")
    if not items:
        raise ValueError("no variants to export")
    safe = re.sub(r"[^a-zA-Z0-9_-]+", "_", stem).strip("_") or "playable"
    gate = {True: "passed", False: "FAILED", None: "not checked"}
    buf = io.BytesIO()
    rows: list[dict] = []
    lines = [f"# Ad network export report — {safe}", "", f"{len(items)} approved variant(s), {len(nets)} network(s).", "",
             "| Variant | Gates | Network | Format | Size | Status | SDK |", "| --- | --- | --- | --- | --- | --- | --- |"]
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for it in items:
            vid = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(it["id"])).strip("_") or "v"
            for net in nets:
                data, fname, _, comp = export_bundle(it["html"], net, stem=f"{safe}_{vid}", store_url=store_url)
                zf.writestr(f"{net}/{fname}", data)
                rows.append({"variant": vid, "network": net, **comp})
                lines.append(f"| {vid} | {gate[it.get('gates_ok')]} | {comp['name']} | `{comp['format']}` | {comp['size_kb']} KB / {comp['limit_mb']:g} MB | **{comp['status'].upper()}** | {comp['sdk']} |")
        zf.writestr("EXPORT_REPORT.md", "\n".join(lines) + "\n")
    return buf.getvalue(), rows


def check_all_networks(html: str, store_url: str | None = None) -> list[dict]:
    """Return compliance summaries for all 6 networks."""
    return [check_compliance(wrap_html(html, net, store_url=store_url), net) for net in NETWORKS]


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Export a playable HTML for major ad networks.")
    ap.add_argument("html", help="Path to standalone playable HTML")
    ap.add_argument("--network", choices=[*NETWORKS.keys(), "all"], default="all")
    ap.add_argument("--out", help="Output file path")
    ap.add_argument("--store-url", default=None)
    a = ap.parse_args()
    src = Path(a.html)
    raw = src.read_text(encoding="utf-8")
    if a.network == "all":
        data, reps = export_all_zip(raw, stem=src.stem, store_url=a.store_url)
        out = Path(a.out) if a.out else src.with_name(f"{src.stem}_ad_networks.zip")
        out.write_bytes(data)
        print(f"Exported all 6 networks -> {out} ({len(data) // 1024} KB)")
        for r in reps:
            print(f"  [{r['status'].upper()}] {r['name']}: {r['size_kb']} KB")
    else:
        data, fname, _, comp = export_bundle(raw, a.network, stem=src.stem, store_url=a.store_url)
        out = Path(a.out) if a.out else src.with_name(fname)
        out.write_bytes(data)
        print(f"Exported {comp['name']} [{comp['status'].upper()}] -> {out} ({comp['size_kb']} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Ağ profilleri: bir playable'ın belirli bir reklam ağının YAYIMLANMIŞ kurallarına uyup uymadığını statik olarak denetler.

Dürüstlük kuralı: her kural bir KAYNAK ve bir GÜVEN düzeyi taşır.
  official     ağın kendi belge sayfasında yazıyor (2026-11 itibarıyla web aramasıyla okundu; belgeler değişir, yayından önce yeniden doğrula)
  third_party  yalnız üçüncü taraf özet/araç sayfalarında var, ağın kendi sayfasında doğrulanamadı: sonuç "unverified" olarak raporlanır, ASLA geçti/kaldı sayılmaz
Çıktı satırı: {check, status: pass | fail | unverified, confidence (official | third_party | own), source, detail}. Statik analiz: HTML metnine bakar (gerçek ağ test aracı değildir; MRAID bizim stub'ımıza karşı da test ediliyor).
Bu araç "ağ onaylar" demez; yalnız belgelenmiş kurallarla bilinen çelişkileri bulur.
"""
from __future__ import annotations

import re
from pathlib import Path

MB = 1024 * 1024
SRC = {
    "applovin": "https://support.applovin.com/en/growth/promoting-your-apps/creatives/best-practices-and-guidelines",
    "unity": "https://docs.unity.com/en-us/user-acquisition/creatives/specifications/playable.md",
    "mintegral": "third-party summaries only (segwise.ai, lunalabs.io); no official Mintegral page was read",
}
UNITY_UNSUPPORTED = ["expand", "resize", "useCustomClose", "sms", "tel", "calendar", "storePicture"]


def _ext_refs(html: str) -> list[str]:
    cleaned = re.sub(r"https?://example\.com/store", "", html)
    return re.findall(r"""(?:src|href)\s*=\s*["']\s*https?://[^"']+|url\(\s*["']?https?://|@import\s+["']?https?://""", cleaned)


def _row(check, status, conf, src, detail=""):
    return {"check": check, "status": status, "confidence": conf, "source": src, "detail": detail}


def check_profile(html: str, name: str) -> list[dict]:
    if name not in SRC:
        raise ValueError(f"bilinmeyen profil {name!r}; geçerli: {sorted(SRC)}")
    size = len(html.encode())
    src = SRC[name]
    uses_mraid = bool(re.search(r"\bmraid\b", html))
    rows: list[dict] = []
    # kendi kuralımız (resmi kaynak değil): yayına giden reklamda gerçek mağaza adresi olmalı, yer tutucu değil
    rows.append(_row("real store URL (not the example.com placeholder)", "fail" if "example.com/store" in html else "pass", "own", "this project's own rule",
                     "the build still uses the placeholder store address: set store_url" if "example.com/store" in html else ""))
    if name in ("applovin", "unity"):
        rows.append(_row("file size ≤ 5 MB", "pass" if size <= 5 * MB else "fail", "official", src, f"{size / MB:.2f} MB"))
        ext = _ext_refs(html)
        rows.append(_row("single file, no external resources", "pass" if not ext else "fail", "official", src, f"{len(ext)} external reference(s)" if ext else ""))
        rows.append(_row("waits for MRAID ready before starting", "pass" if re.search(r"getState\(\)|addEventListener\(\s*['\"]ready", html) else "fail", "official", src))
    if name == "applovin":
        rows.append(_row("MRAID 2.0 API only", "pass" if not re.search(r"\.(unload|getCurrentAppOrientation)\s*\(|addEventListener\(\s*['\"](exposureChange|audioVolumeChange)", html) else "unverified", "official", src,
                         "AppLovin lists MRAID v2.0; the check only looks for names that exist only in MRAID 3.0 (unload, getCurrentAppOrientation, exposureChange, audioVolumeChange)"))
        rows.append(_row("store click via mraid.open", "unverified", "official", src,
                         "AppLovin's ORTB page says mraid.open is supported for click trackers; whether playables need it should be confirmed with AppLovin"))
    if name == "unity":
        used = [f for f in UNITY_UNSUPPORTED if re.search(rf"mraid\s*\.\s*{f}\b", html)]
        rows.append(_row("no unsupported MRAID features (expand, resize, custom close, sms, tel, calendar, storePicture)", "pass" if not used else "fail", "official", src, ", ".join(used)))
        rows.append(_row("handles viewability: starts when viewable, pauses when hidden",
                         "pass" if re.search(r"viewableChange|isViewable\s*\(", html) else "fail", "official", src,
                         "Unity requires the playable to start only when viewable and to pause when it is not; this build does not listen for viewableChange" if not re.search(r"viewableChange|isViewable\s*\(", html) else ""))
        rows.append(_row("does not ship its own MRAID script tag", "pass" if not re.search(r"<script[^>]+src=[^>]*mraid", html, re.I) else "fail", "official", src,
                         "the Unity webview injects MRAID"))
    if name == "mintegral":
        rows.append(_row("file size ≤ 5 MB", "pass" if size <= 5 * MB else "fail", "third_party", src, f"{size / MB:.2f} MB"))
        present = {"calls window.install() from the store button": bool(re.search(r"window\.install\b", html)), "calls gameReady() when loaded": bool(re.search(r"gameReady", html)),
                   "calls gameEnd() at the end": bool(re.search(r"gameEnd", html)), "does not rely on MRAID": not uses_mraid}     # bir kez hesaplanır
        for chk, ok in present.items():
            rows.append(_row(chk, "unverified", "third_party", src, ("present" if ok else "absent") + " in this file; rule not confirmed from an official source"))
    return rows


def summarize(rows: list[dict]) -> dict:
    return {"fail": [r["check"] for r in rows if r["status"] == "fail"], "unverified": [r["check"] for r in rows if r["status"] == "unverified"],
            "pass": [r["check"] for r in rows if r["status"] == "pass"]}


def to_markdown(name: str, rows: list[dict]) -> str:
    L = [f"# Profile: {name}", "", "| check | status | source confidence | detail |", "| --- | --- | --- | --- |"]
    for r in rows:
        L.append(f"| {r['check']} | **{r['status']}** | {r['confidence']} | {r['detail']} |")
    L += ["", f"Source: {SRC[name]}", "", "Static check of the HTML against published rules; not an ad-network approval. Re-verify the rules before shipping, networks change them."]
    return "\n".join(L) + "\n"


def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("html")
    ap.add_argument("--profile", choices=sorted(SRC), required=True)
    a = ap.parse_args()
    print(to_markdown(a.profile, check_profile(Path(a.html).read_text(errors="replace"), a.profile)))


if __name__ == "__main__":
    main()

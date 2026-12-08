"""Artist asset packs: packs in which a studio's artists upload and TAG their own drawings and sounds; generation uses them.

A pack = assets/<pack-id>/ (pack.json + processed files). Image roles: character (+ expression tag idle/happy/sad/wow), item, hazard, obstacle, tile,
background, logo. Sound events: tap, pop, coin, match, flip, error, win, jump, land, whoosh, pour, snap, bomb, music.
Security: uploads are untrusted input: images are really decoded with Pillow, metadata is dropped, files are re-encoded to WebP (SVG and other formats are
rejected because they can carry scripts); audio is verified by magic bytes; size and count limits; file names NEVER reach a path (generated ids are used);
a pack cannot be created without a rights declaration. Image roles may be animated sprite strips (frames/fps).
The output is embedded in the single-file HTML, so the total budget is limited (load_for_render)."""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import re
import shutil
import time
import uuid
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:   # Pillow is optional at import time (the review server runs without it and answers 501)
    from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = Path(os.environ.get("STUDIO_ASSETS_DIR") or ROOT / "assets")
PACK_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,48}$")
AID_RE = re.compile(r"^[a-f0-9]{10}$")
TAG_RE = re.compile(r"^[a-z0-9][a-z0-9:_ -]{0,29}$")
IMAGE_ROLES = {"character": 384, "item": 512, "hazard": 256, "obstacle": 256, "tile": 256, "booster": 256, "background": 1080, "logo": 384, "none": 1080}
AUDIO_EVENTS = ["tap", "pop", "coin", "match", "flip", "error", "win", "jump", "land", "whoosh", "pour", "snap", "bomb", "cta", "lose", "combo", "music", "none"]
MODEL3D_ROLES = ["character_3d", "machine_3d", "cash_3d", "prop_3d", "cannon_3d", "stand_3d", "none"]
# (max width, target height, max depth) in world units per 3D role: the single source for the Studio report (assetfix.py) and for the
# in-ad fit (Assets.fit3d in modules/assets.js, which reads it from the embedded pack data). A role without an entry is not resized.
SLOTS_3D = {"character_3d": (1.0, 2.05, 0.7), "machine_3d": (1.38, 2.25, 1.38), "cash_3d": (0.95, 0.72, 0.8)}
MOODS = ["idle", "happy", "sad", "wow"]
LIMITS = {"image_bytes": 8_000_000, "audio_bytes": 300_000, "model3d_bytes": 2_500_000, "pack_bytes": 3_000_000, "render_bytes": 2_600_000, "max_assets": 60, "max_pixels": 24_000_000}
ROLE_HELP = {"character": "Maskot/oyuncu. Etiket: idle, happy, sad, wow (ifade)", "item": "Toplanan/vurulan nesne (altın, yıldız…)", "hazard": "Kaçınılan nesne (bomba…)",
             "obstacle": "Runner engeli", "tile": "Kart/taş/parça yüzü (memory, match-3, sürükle-bırak, ayıklama)", "booster": "Güçlendirici (row, col, bomb, color etiketi)", "background": "Arka plan resmi", "logo": "Firma logosu (kutlama ekranında)", "none": "Pasif (pakette saklanır, oyuna gömülmez)"}


class AssetError(ValueError):
    """Validation error that can be shown to the user."""


def _dir(pack_id: str) -> Path:
    if not PACK_RE.match(pack_id or ""):
        raise AssetError("geçersiz paket kimliği")
    return ASSETS_DIR / pack_id


def _read(pack_id: str) -> dict:
    p = _dir(pack_id) / "pack.json"
    if not p.exists():
        raise AssetError("paket bulunamadı")
    return json.loads(p.read_text(encoding="utf-8"))


def _write(pack_id: str, data: dict) -> None:
    p = _dir(pack_id) / "pack.json"
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, p)


def _clean_tags(tags) -> list:
    out = []
    for t in (tags or []):
        t = str(t).strip().lower()
        if not t:
            continue
        if not TAG_RE.match(t):
            raise AssetError(f"geçersiz etiket '{t[:30]}' (küçük harf, rakam, boşluk, - _ : ; en çok 30 karakter)")
        if t not in out:
            out.append(t)
    if len(out) > 8:
        raise AssetError("en çok 8 etiket")
    return out


def _clean_label(label) -> str:
    label = str(label or "").strip()[:30]
    return re.sub(r"[\x00-\x1f<>\"']", "", label)


# ---------------------------------------------------------------- pack management
def create_pack(name: str, owner: str, rights_confirmed: bool, note: str = "") -> dict:
    name, owner = str(name or "").strip()[:60], str(owner or "").strip()[:60]
    if not name or not owner:
        raise AssetError("paket adı ve firma/sanatçı adı gerekli")
    if rights_confirmed is not True:
        raise AssetError("bu varlıkları kullanma hakkına sahip olduğunu onaylamalısın")
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:30] or "pack"
    pid = f"{base}-{uuid.uuid4().hex[:4]}"
    _dir(pid).mkdir(parents=True)
    data = {"id": pid, "name": name, "owner": owner, "rights_confirmed": True, "note": str(note or "")[:300], "created": time.time(), "assets": []}
    _write(pid, data)
    return data


def list_packs() -> list:
    out = []
    for d in sorted(ASSETS_DIR.iterdir()) if ASSETS_DIR.exists() else []:
        if d.is_dir() and (d / "pack.json").exists() and PACK_RE.match(d.name):
            try:
                p = _read(d.name)
            except Exception:  # noqa: BLE001
                continue
            out.append({"id": p["id"], "name": p["name"], "owner": p["owner"], "created": p["created"], "images": sum(1 for a in p["assets"] if a["kind"] == "image"),
                        "audio": sum(1 for a in p["assets"] if a["kind"] == "audio"), "cover": next((a["id"] for a in p["assets"] if a["kind"] == "image"), None), "bytes": sum(a["bytes"] for a in p["assets"])})
    return sorted(out, key=lambda x: x["created"], reverse=True)


def get_pack(pack_id: str) -> dict:
    return _read(pack_id)


def delete_pack(pack_id: str) -> None:
    d = _dir(pack_id)
    _read(pack_id)
    shutil.rmtree(d)


def set_gen_meta(pack_id: str, style: str) -> None:
    """Remember which generation style filled this pack, so a later regeneration of one sprite matches the rest."""
    d = _read(pack_id)
    if d.get("gen_style") != style:
        d["gen_style"] = style
        _write(pack_id, d)


def gen_style(pack_id: str) -> str | None:
    return _read(pack_id).get("gen_style")


def _check_budget(p: dict, add_bytes: int) -> None:
    if len(p["assets"]) >= LIMITS["max_assets"]:
        raise AssetError(f"pakette en çok {LIMITS['max_assets']} varlık olabilir")
    if sum(a["bytes"] for a in p["assets"]) + add_bytes > LIMITS["pack_bytes"]:
        raise AssetError(f"paket boyut sınırı aşılır ({LIMITS['pack_bytes'] // 1000} KB; reklam tek dosya HTML'dir)")


MAX_FRAMES = 48
MAX_STRIP_PX = 16000        # WebP carries a maximum of 16383 pixel width


def add_image(pack_id: str, data: bytes, role: str, tags=None, label: str = "", frames: int = 1, fps: int = 12) -> dict:
    """frames > 1: visual HORIZONTAL STRIP (`frames` squares of equal width side by side). Squares play sequentially in game (after first touch; no idle animation rule).
    Strip width must be perfectly divisible by `frames`; if square size exceeds role limit, strip is proportionally shrunk. Animated GIF is not supported (only first frame)."""
    from PIL import Image, ImageOps
    if not isinstance(frames, int) or isinstance(frames, bool) or not 1 <= frames <= MAX_FRAMES:
        raise AssetError(f"kare sayısı 1-{MAX_FRAMES} olmalı")
    if not isinstance(fps, int) or isinstance(fps, bool) or not 1 <= fps <= 30:
        raise AssetError("fps 1-30 olmalı")
    p = _read(pack_id)
    if role not in IMAGE_ROLES:
        raise AssetError(f"geçersiz görsel rolü '{role}' (geçerli: {', '.join(IMAGE_ROLES)})")
    if not data or len(data) > LIMITS["image_bytes"]:
        raise AssetError(f"görsel boş ya da {LIMITS['image_bytes'] // 1_000_000} MB'tan büyük")
    tags = _clean_tags(tags)
    if b"<svg" in data[:2048].lower() or data.lstrip()[:5].lower() == b"<?xml":
        raise AssetError("SVG kabul edilmez (betik taşıyabilir); PNG ya da WebP olarak dışa aktarıp yükle")
    Image.MAX_IMAGE_PIXELS = LIMITS["max_pixels"]
    try:
        im = Image.open(io.BytesIO(data))
        fmt = im.format
        if fmt not in ("PNG", "JPEG", "WEBP", "GIF"):
            raise AssetError("yalnız PNG, JPEG, WebP ve GIF kabul edilir (SVG betik taşıyabileceği için reddedilir; PNG olarak dışa aktar)")
        im.load()
    except AssetError:
        raise
    except Exception as e:  # noqa: BLE001
        raise AssetError(f"görsel okunamadı ({type(e).__name__})") from None
    im = ImageOps.exif_transpose(im)
    has_alpha = im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info)
    im = im.convert("RGBA" if has_alpha else "RGB")
    mx = IMAGE_ROLES[role]
    if frames > 1:
        if im.width % frames:
            raise AssetError(f"şerit genişliği ({im.width}) kare sayısına ({frames}) tam bölünmeli")
        fw, fh = im.width // frames, im.height
        if fw < 8 or fh < 8:
            raise AssetError("kareler en az 8x8 piksel olmalı")
        s = min(1.0, mx / max(fw, fh), MAX_STRIP_PX / (fw * frames))
        nfw, nfh = max(8, int(fw * s)), max(8, int(fh * s))
        if (nfw, nfh) != (fw, fh):
            im = im.resize((nfw * frames, nfh), Image.LANCZOS)
    else:
        im.thumbnail((mx, mx), Image.LANCZOS)
    out = io.BytesIO()
    im.save(out, "WEBP", quality=88, method=4)                          # re-encode: discard metadata and embedded content
    raw = out.getvalue()
    _check_budget(p, len(raw))
    aid = uuid.uuid4().hex[:10]
    (_dir(pack_id) / f"{aid}.webp").write_bytes(raw)
    a = {"id": aid, "kind": "image", "file": f"{aid}.webp", "mime": "image/webp", "role": role, "tags": tags, "label": _clean_label(label), "w": im.width, "h": im.height,
         "bytes": len(raw), "sha": hashlib.sha256(raw).hexdigest()[:16], "alpha": has_alpha}
    if frames > 1:
        a.update(frames=frames, fps=fps, fw=im.width // frames)      # w = strip width, fw = square width
    p["assets"].append(a)
    _write(pack_id, p)
    return a


def _audio_mime(b: bytes) -> str | None:
    if b[:3] == b"ID3" or (len(b) > 2 and b[0] == 0xFF and (b[1] & 0xE0) == 0xE0):
        return "audio/mpeg"
    if b[:4] == b"OggS":
        return "audio/ogg"
    if b[:4] == b"RIFF" and b[8:12] == b"WAVE":
        return "audio/wav"
    if b[4:8] == b"ftyp":
        return "audio/mp4"
    return None


def add_audio(pack_id: str, data: bytes, event: str, tags=None, label: str = "") -> dict:
    p = _read(pack_id)
    if event not in AUDIO_EVENTS:
        raise AssetError(f"geçersiz ses olayı '{event}' (geçerli: {', '.join(AUDIO_EVENTS)})")
    if not data or len(data) > LIMITS["audio_bytes"]:
        raise AssetError(f"ses boş ya da {LIMITS['audio_bytes'] // 1000} KB'tan büyük (kısa efekt kullan; müzik için sıkıştırılmış kısa döngü)")
    mime = _audio_mime(data)
    if not mime:
        raise AssetError("yalnız MP3, OGG, WAV ve M4A ses dosyaları kabul edilir")
    tags = _clean_tags(tags)
    _check_budget(p, len(data))
    ext = {"audio/mpeg": "mp3", "audio/ogg": "ogg", "audio/wav": "wav", "audio/mp4": "m4a"}[mime]
    aid = uuid.uuid4().hex[:10]
    (_dir(pack_id) / f"{aid}.{ext}").write_bytes(data)
    a = {"id": aid, "kind": "audio", "file": f"{aid}.{ext}", "mime": mime, "role": event, "tags": tags, "label": _clean_label(label), "bytes": len(data), "sha": hashlib.sha256(data).hexdigest()[:16]}
    p["assets"].append(a)
    _write(pack_id, p)
    return a


def add_model3d(pack_id: str, data: bytes, role: str = "character_3d", tags=None, label: str = "") -> dict:
    p = _read(pack_id)
    role = role or "character_3d"
    if role not in MODEL3D_ROLES:
        raise AssetError(f"geçersiz 3D model rolü '{role}' (geçerli: {', '.join(MODEL3D_ROLES)})")
    if not data or len(data) > LIMITS["model3d_bytes"]:
        raise AssetError(f"3D model boş ya da {LIMITS['model3d_bytes'] // 1000} KB'tan büyük")
    if len(data) < 12 or data[:4] != b"glTF":
        raise AssetError("yalnız geçerli binary glTF 2.0 (.glb) 3D modelleri kabul edilir")
    tags = _clean_tags(tags)
    _check_budget(p, len(data))
    aid = uuid.uuid4().hex[:10]
    (_dir(pack_id) / f"{aid}.glb").write_bytes(data)
    a = {"id": aid, "kind": "model3d", "file": f"{aid}.glb", "mime": "model/gltf-binary", "role": role, "tags": tags, "label": _clean_label(label), "bytes": len(data), "sha": hashlib.sha256(data).hexdigest()[:16]}
    p["assets"].append(a)
    _write(pack_id, p)
    return a


def update_asset(pack_id: str, aid: str, role: str | None = None, tags=None, label: str | None = None) -> dict:
    if not AID_RE.match(aid or ""):
        raise AssetError("geçersiz varlık kimliği")
    p = _read(pack_id)
    a = next((x for x in p["assets"] if x["id"] == aid), None)
    if not a:
        raise AssetError("varlık bulunamadı")
    if role is not None:
        if a["kind"] == "image" and role not in IMAGE_ROLES:
            raise AssetError(f"geçersiz görsel rolü '{role}'")
        if a["kind"] == "audio" and role not in AUDIO_EVENTS:
            raise AssetError(f"geçersiz ses olayı '{role}'")
        if a["kind"] == "model3d" and role not in MODEL3D_ROLES:
            raise AssetError(f"geçersiz 3D model rolü '{role}'")
        a["role"] = role
    if tags is not None:
        a["tags"] = _clean_tags(tags)
    if label is not None:
        a["label"] = _clean_label(label)
    _write(pack_id, p)
    return a


def delete_asset(pack_id: str, aid: str) -> None:
    if not AID_RE.match(aid or ""):
        raise AssetError("geçersiz varlık kimliği")
    p = _read(pack_id)
    a = next((x for x in p["assets"] if x["id"] == aid), None)
    if not a:
        raise AssetError("varlık bulunamadı")
    (_dir(pack_id) / a["file"]).unlink(missing_ok=True)
    (_dir(pack_id) / f"{aid}.orig.webp").unlink(missing_ok=True)
    (_dir(pack_id) / f"{aid}.orig.glb").unlink(missing_ok=True)
    discard_pending(pack_id, aid)
    p["assets"] = [x for x in p["assets"] if x["id"] != aid]
    _write(pack_id, p)


def _pending_dir(pack_id: str, aid: str) -> Path:
    if not AID_RE.match(aid or ""):
        raise AssetError("geçersiz varlık kimliği")
    return _dir(pack_id) / "pending" / aid


def save_pending(pack_id: str, aid: str, cands: list) -> list:
    """Park regenerated candidates [(seed, similarity, PIL image)] for the user to choose from; the pack itself is not touched (pack_sha does not change)."""
    a = next((x for x in _read(pack_id)["assets"] if x["id"] == aid), None)
    if not a or a["kind"] != "image":
        raise AssetError("görsel varlık bulunamadı")
    discard_pending(pack_id, aid)
    d = _pending_dir(pack_id, aid)
    d.mkdir(parents=True)
    meta = []
    for seed, score, im in cands[:3]:
        im.convert("RGBA").save(d / f"{int(seed)}.png", "PNG")
        meta.append({"seed": int(seed), "score": round(float(score), 3)})
    (d / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    return meta


def list_pending(pack_id: str) -> list:
    root = _dir(pack_id) / "pending"
    out = []
    if not root.exists():
        return out
    by_id = {a["id"]: a for a in _read(pack_id)["assets"]}
    for d in sorted(root.iterdir()):
        a, mf = by_id.get(d.name), d / "meta.json"
        if a and mf.exists():
            out.append({"id": d.name, "role": a["role"], "label": a.get("label", ""), "cands": json.loads(mf.read_text(encoding="utf-8"))})
    return out


def pending_image_path(pack_id: str, aid: str, seed: int) -> Path:
    f = _pending_dir(pack_id, aid) / f"{int(seed)}.png"
    if not f.exists():
        raise AssetError("aday bulunamadı")
    return f


def accept_pending(pack_id: str, aid: str, seed: int) -> dict:
    from PIL import Image
    with Image.open(pending_image_path(pack_id, aid, seed)) as im:
        im.load()
        rec = replace_image(pack_id, aid, im, ["regenerated"], alpha=True)
    discard_pending(pack_id, aid)
    return rec


def discard_pending(pack_id: str, aid: str) -> None:
    import shutil
    shutil.rmtree(_pending_dir(pack_id, aid), ignore_errors=True)


def _backup_path(pack_id: str, aid: str) -> Path:
    glb = _dir(pack_id) / f"{aid}.orig.glb"
    return glb if glb.exists() else _dir(pack_id) / f"{aid}.orig.webp"


def has_backup(pack_id: str, aid: str) -> bool:
    return AID_RE.match(aid or "") is not None and _backup_path(pack_id, aid).exists()


def replace_image(pack_id: str, aid: str, im: Image.Image, applied: list | None = None, alpha: bool | None = None) -> dict:
    """Replace a static image asset with a repaired version. The first replacement keeps the original as <id>.orig.webp
    (restore_image puts it back). Role, tags and label are unchanged; size and hash are updated, so pack_sha changes and
    ads generated earlier with this pack are flagged by G17 and must be regenerated."""
    if not AID_RE.match(aid or ""):
        raise AssetError("geçersiz varlık kimliği")
    p = _read(pack_id)
    a = next((x for x in p["assets"] if x["id"] == aid), None)
    if not a or a["kind"] != "image":
        raise AssetError("görsel varlık bulunamadı")
    if a.get("frames", 1) > 1:
        raise AssetError("animasyonlu şeritler bu işlemle değiştirilemez")
    has_alpha = a.get("alpha", True) if alpha is None else alpha        # a regenerated sprite is transparent even if the opaque original was not
    im = im.convert("RGBA" if has_alpha else "RGB")
    out = io.BytesIO()
    im.save(out, "WEBP", quality=88, method=4)
    raw = out.getvalue()
    if sum(x["bytes"] for x in p["assets"] if x["id"] != aid) + len(raw) > LIMITS["pack_bytes"]:
        raise AssetError(f"paket boyut sınırı aşılır ({LIMITS['pack_bytes'] // 1000} KB)")
    cur, bak = _dir(pack_id) / a["file"], _backup_path(pack_id, aid)
    if not bak.exists():
        bak.write_bytes(cur.read_bytes())
    cur.write_bytes(raw)
    a.update(w=im.width, h=im.height, bytes=len(raw), sha=hashlib.sha256(raw).hexdigest()[:16], fixed=list(applied or []), alpha=has_alpha)
    _write(pack_id, p)
    return a


def replace_model3d(pack_id: str, aid: str, data: bytes, applied: list | None = None) -> dict:
    """Replace a .glb model with a repaired version; the first replacement keeps the original as <id>.orig.glb (restore_image puts it back)."""
    if not AID_RE.match(aid or ""):
        raise AssetError("geçersiz varlık kimliği")
    if len(data) < 12 or data[:4] != b"glTF" or len(data) > LIMITS["model3d_bytes"]:
        raise AssetError("geçerli bir .glb değil ya da çok büyük")
    p = _read(pack_id)
    a = next((x for x in p["assets"] if x["id"] == aid), None)
    if not a or a["kind"] != "model3d":
        raise AssetError("3D model bulunamadı")
    if sum(x["bytes"] for x in p["assets"] if x["id"] != aid) + len(data) > LIMITS["pack_bytes"]:
        raise AssetError(f"paket boyut sınırı aşılır ({LIMITS['pack_bytes'] // 1000} KB)")
    cur, bak = _dir(pack_id) / a["file"], _dir(pack_id) / f"{aid}.orig.glb"
    if not bak.exists():
        bak.write_bytes(cur.read_bytes())
    cur.write_bytes(data)
    a.update(bytes=len(data), sha=hashlib.sha256(data).hexdigest()[:16], fixed=list(applied or []))
    _write(pack_id, p)
    return a


def restore_image(pack_id: str, aid: str) -> dict:
    """Put the original back (sprite or 3D model)."""
    if not AID_RE.match(aid or ""):
        raise AssetError("geçersiz varlık kimliği")
    p = _read(pack_id)
    a = next((x for x in p["assets"] if x["id"] == aid), None)
    bak = _backup_path(pack_id, aid)
    if not a or not bak.exists():
        raise AssetError("bu varlığın yedeği yok")
    if a["kind"] == "model3d":
        raw = bak.read_bytes()
        (_dir(pack_id) / a["file"]).write_bytes(raw)
        a.update(bytes=len(raw), sha=hashlib.sha256(raw).hexdigest()[:16])
        a.pop("fixed", None)
        bak.unlink()
        _write(pack_id, p)
        return a
    from PIL import Image
    raw = bak.read_bytes()
    with Image.open(io.BytesIO(raw)) as im:
        im.load()
        w, h = im.size
        has_alpha = "A" in im.getbands()
    (_dir(pack_id) / a["file"]).write_bytes(raw)
    a.update(w=w, h=h, bytes=len(raw), sha=hashlib.sha256(raw).hexdigest()[:16], alpha=has_alpha)
    a.pop("fixed", None)
    bak.unlink()
    _write(pack_id, p)
    return a


def asset_path(pack_id: str, aid: str) -> tuple[Path, str]:
    if not AID_RE.match(aid or ""):
        raise AssetError("geçersiz varlık kimliği")
    p = _read(pack_id)
    a = next((x for x in p["assets"] if x["id"] == aid), None)
    if not a:
        raise AssetError("varlık bulunamadı")
    return _dir(pack_id) / a["file"], a["mime"]


# ---------------------------------------------------------------- use in production
def pack_sha(pack_id: str) -> str:
    """Summary of package content + tags: if it changes after production, G17 (exact reproduction from config) catches this."""
    p = _read(pack_id)
    # frame count/fps only enters summary for animated assets: summary of old (static) packages, therefore G17 and recorded runs DO NOT CHANGE
    items = sorted((a["id"], a["sha"], a["role"], tuple(a["tags"]), a["label"]) + ((a["frames"], a["fps"]) if a.get("frames", 1) > 1 else ()) for a in p["assets"])
    return hashlib.sha256(json.dumps(items).encode()).hexdigest()[:12]


def _avg_hex(path: Path, centre: bool = False) -> str:
    """Average color of opaque pixels (#rrggbb). centre=True: only middle 40% (panel/button plate text background)."""
    from PIL import Image
    im = Image.open(path).convert("RGBA")
    if centre:
        w, h = im.size
        im = im.crop((int(w * 0.3), int(h * 0.3), int(w * 0.7), int(h * 0.7)))
    im = im.resize((16, 16))
    px = [p for p in im.getdata() if p[3] > 128] or [(128, 128, 128, 255)]
    return "#%02x%02x%02x" % tuple(sum(p[i] for p in px) // len(px) for i in range(3))


def load_for_render(pack_id: str) -> dict:
    """Data to be embedded in Playable: {"images": {rol: [{label, tags, src}]}, "audio": {olay: [src]}, "meta": {...}}. AssetError if budget is exceeded."""
    p = _read(pack_id)
    images: dict = {}
    audio: dict = {}
    models: dict = {}
    total = 0
    for a in sorted(p["assets"], key=lambda x: x["id"]):
        if a.get("role") == "none":
            continue
        raw = (_dir(pack_id) / a["file"]).read_bytes()
        total += len(raw)
        src = f"data:{a['mime']};base64," + base64.b64encode(raw).decode()
        if a["kind"] == "image":
            row = {"label": a["label"], "tags": a["tags"], "src": src, "w": a.get("w"), "h": a.get("h")}
            if a["role"] == "tile" or (a["role"] == "item" and a["tags"][:1] in (["header"], ["cta"])):
                row["avg"] = _avg_hex(_dir(pack_id) / a["file"], centre=a["role"] == "item")     # average color: decorations like cover/badge should take the real color of the liquid
            if a.get("frames", 1) > 1:
                row.update(frames=a["frames"], fps=a["fps"])
            images.setdefault(a["role"], []).append(row)
        elif a["kind"] == "model3d":
            models.setdefault(a["role"], []).append(src)
        else:
            audio.setdefault(a["role"], []).append(src)
    if total > LIMITS["render_bytes"]:
        raise AssetError(f"pakette gömülecek varlıklar {total // 1000} KB; sınır {LIMITS['render_bytes'] // 1000} KB (tek dosya HTML)")
    return {"images": images, "audio": audio, "models": models, "slots3d": SLOTS_3D if models else {}, "meta": {"id": p["id"], "name": p["name"], "owner": p["owner"], "style": p.get("gen_style")}}


def summary(pack_id: str) -> dict:
    """Counts per role in the package and short text for LLM."""
    p = _read(pack_id)
    imgs: dict = {}
    auds: dict = {}
    for a in p["assets"]:
        (imgs if a["kind"] == "image" else auds).setdefault(a["role"], []).append(a)
    text = f"Client art pack '{p['name']}' ({p['owner']}): "
    parts = [f"{r}: {len(v)}" for r, v in imgs.items()] + [f"sound {e}: {len(v)}" for e, v in auds.items()]
    return {"images": {r: len(v) for r, v in imgs.items()}, "audio": {e: len(v) for e, v in auds.items()},
            "characters": sorted({a["label"] for a in imgs.get("character", []) if a["label"]}), "text": text + (", ".join(parts) or "empty") +
            ". The pack art and sounds replace the built-in symbols automatically; keep emoji fields valid as fallbacks."}


# roles expected by the module from the package: module -> function(params) -> {role: minimum required number}
NEEDS = {
    "tap_score": lambda p: {"item": 1}, "memory": lambda p: {"tile": p.get("pairs", 6)}, "catch": lambda p: {"item": 1, "hazard": 1}, "sort": lambda p: {"tile": 2},
    "runner": lambda p: {"obstacle": 1}, "drag_drop": lambda p: {"tile": p.get("count", 4)}, "match3": lambda p: {"tile": len(p.get("kinds", [1, 2, 3, 4]))}, "bottle_sort": lambda p: {},
}


def coverage(pack_id: str, module: str, params: dict) -> dict:
    """How well does the package meet this module? {"used": [role...], "missing": [(role, required, exists)...]}: missing roles are filled with built-in emoji/drawings."""
    sm = summary(pack_id)
    need = NEEDS.get(module, lambda p: {})(params)
    used = [r for r, n in need.items() if sm["images"].get(r, 0) >= n]
    missing = [(r, n, sm["images"].get(r, 0)) for r, n in need.items() if sm["images"].get(r, 0) < n]
    for r in ("character", "background", "logo"):
        if sm["images"].get(r):
            used.append(r)
    return {"used": used, "missing": missing, "audio": sorted(sm["audio"]), "summary": sm}

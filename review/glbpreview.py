"""Rotating 3D preview of a GLB asset for the pack cards. Everything is inlined: the card iframe is sandboxed and cannot fetch from the server."""
import base64
from pathlib import Path

TEMPLATE = Path(__file__).with_name("glb_preview.html")
GAMES = Path(__file__).resolve().parent.parent / "studio" / "ext_modules"


def engine_files():
    """(three.js, GLTFLoader.js) borrowed from a 3D game folder, or None when no game ships them."""
    three = next(GAMES.glob("*/three.min.js"), None)
    loader = next(GAMES.glob("*/GLTFLoader.js"), None)
    return (three, loader) if three and loader else None


def page(model: bytes, three: Path, loader: Path) -> bytes:
    html = TEMPLATE.read_text(encoding="utf-8").replace("__GLB_B64__", base64.b64encode(model).decode("ascii"))
    html = html.replace("__THREE_JS__", three.read_text(encoding="utf-8")).replace("__GLTF_JS__", loader.read_text(encoding="utf-8"))
    return html.encode("utf-8")

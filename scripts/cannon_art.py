"""AI art for Cannon Smash, generated locally (FLUX.2 klein + our own flagship LoRA), imported into an asset pack with the tags the game reads.

python scripts/cannon_art.py pilot        # 2 backdrops + 2 block colours x 2 seeds into ~/pa_lora/cannon_art (nothing is imported)
python scripts/cannon_art.py pack BG_SEED FACE_SEED   # generate the six faces with the chosen seed, build the pack, print its id
python scripts/cannon_art.py extras                   # stone, five jars, grass (the cannon and the ball are 3D models in the game code)
python scripts/cannon_art.py add-extras PACK
python scripts/cannon_art.py add-trees PACK

Original art only: the prompts describe our own scene and blocks; no studio's art or brand is referenced."""
import io
import sys
from pathlib import Path

from PIL import Image, ImageEnhance

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio import artgen, assets  # noqa: E402

OUT = Path.home() / "pa_lora" / "cannon_art"
LORA = Path.home() / "pa_lora" / "flagship.safetensors"
FACE = ("pkflag style polished 2D mobile game sprite, glossy painted look, bold dark outline, rich saturated colours, centered, plain light grey background, "
        "a glossy {c} rounded square block with a small white star emblem, flat front view")
COLORS = ["sunny yellow", "coral red", "azure blue", "tangerine orange", "mint green", "violet"]        # same order as COL in cannon_smash.src.js
BACKDROP = ("wide panoramic 2D mobile game background, bright cheerful cartoon, crisp shapes and saturated colours, blue mountains with snowy peaks far away, "
            "a lakeside town with red and yellow roofs, two windmills, three striped hot air balloons, dense round green trees, winding sandy paths, "
            "deep blue sky with big puffy white clouds in the upper half, flat open meadow along the bottom edge, no text, no characters, no watermark")


def gen(prompt, path, seed, lora=None, w=512, h=512):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return path
    ready, info = artgen.mflux_ready()
    if not ready:
        raise SystemExit(info)
    job = {"kind": "txt2img", "prompt": prompt, "seed": seed, "steps": 30, "width": w, "height": h, "guidance": 3.0, "out": str(path),
           "lora": str(lora) if lora else None, "init": None, "init_strength": 0.0}
    if not artgen._via_worker(str(Path(info).with_name("python")), job):
        raise SystemExit("the mflux worker did not accept the job")
    print("generated", path.name, flush=True)
    return path


def backdrop(seed):
    return gen(BACKDROP, OUT / f"bg_{seed}.png", seed, None, 1536, 448)          # the style LoRA is a SPRITE style, so scenes are generated without it


def face(i, seed):
    return gen(FACE.format(c=COLORS[i]), OUT / f"face{i}_{seed}.png", seed, LORA)


def fade_top(im: Image.Image, start=0.12, end=0.50) -> Image.Image:
    """Transparent sky at the top so the picture blends into the 3D sky instead of ending in a hard rectangle."""
    im = im.convert("RGBA")
    w, h = im.size
    col = Image.new("L", (1, h))
    for y in range(h):
        t = (y / h - start) / (end - start)
        col.putpixel((0, y), int(255 * max(0.0, min(1.0, t))))
    im.putalpha(col.resize((w, h)))
    return im


def crop_face(path) -> Image.Image:
    """Keyed sprite cropped to its subject, square, small: the texture covers a whole block face."""
    rgba = artgen.key_out(Image.open(path))
    box = rgba.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()
    return rgba.crop(box).resize((160, 160), Image.LANCZOS)


def png(im: Image.Image, fmt="PNG", **kw) -> bytes:
    b = io.BytesIO()
    im.save(b, format=fmt, **kw)
    return b.getvalue()


SPRITE = ("pkflag style polished 2D mobile game sprite, glossy painted look, bold dark outline, rich saturated colours, centered, plain light grey background, ")
STONE = SPRITE + "a heavy slate blue carved stone square block with bevelled edges and four small iron rivets, flat front view"
TREES = [SPRITE + "a single round leafy green oak tree with a short brown trunk, full canopy, side view",
         SPRITE + "a single round blossom tree with pink flowers among green leaves and a short brown trunk, side view"]
JAR = SPRITE + "a tall clear glass candy jar filled with {c} round candies, small white lid with a gold knob, flat front view"
GROUND = ("orthographic flat 2D seamless texture, lush bright green mobile game grass lawn seen from directly above, soft painted grass tufts and a few tiny flowers, "
          "even flat lighting edge to edge, no perspective, no horizon, no shadows, no text")


def sprite(prompt, name, seed):
    return gen(prompt, OUT / f"{name}_{seed}.png", seed, LORA)


def keyed(path, side) -> Image.Image:
    """Keyed sprite cropped to its subject, longest side = `side`."""
    rgba = artgen.key_out(Image.open(path))
    rgba = rgba.crop(rgba.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox())
    k = side / max(rgba.size)
    return rgba.resize((max(1, round(rgba.width * k)), max(1, round(rgba.height * k))), Image.LANCZOS)


def extras(seed=1):
    sprite(STONE, "stone", seed)
    for i in range(1, 6):
        sprite(JAR.format(c=COLORS[i]), f"jar{i}", seed)
    gen(GROUND, OUT / f"ground_{seed}.png", seed)


def add_extras(pid: str, seed=1):
    def put(im, tag, label, q=86):
        assets.add_image(pid, png(im, "WEBP", quality=q), "item", [tag], label)
    put(keyed(sprite(STONE, "stone", seed), 192), "cs_stone", "stone block")
    for i in range(1, 6):
        put(keyed(sprite(JAR.format(c=COLORS[i]), f"jar{i}", seed), 256), f"cs_jar{i}", f"jar {COLORS[i]}")
    grass = Image.open(gen(GROUND, OUT / f"ground_{seed}.png", seed)).convert("RGB").resize((384, 384), Image.LANCZOS)
    grass = ImageEnhance.Color(grass).enhance(0.68)
    grass = Image.blend(grass, Image.new("RGB", grass.size, (150, 205, 100)), 0.30)          # the raw lawn is neon and fights the painted backdrop
    put(grass, "cs_ground", "grass ground", 80)


def add_trees(pid: str, seed=1):
    for i, prompt in enumerate(TREES):
        assets.add_image(pid, png(keyed(sprite(prompt, f"tree{i}", seed), 256), "WEBP", quality=84), "item", [f"cs_tree{i}"], f"tree {i}")


def build_pack(bg_seed: int, face_seed: int) -> str:
    pack = assets.create_pack("Cannon Smash art", "studio", True, "generated locally: FLUX.2 klein + flagship LoRA (experiments/models.json)")
    pid = pack["id"]
    bg = fade_top(Image.open(backdrop(bg_seed))).resize((1280, 373), Image.LANCZOS)
    assets.add_image(pid, png(bg, "WEBP", quality=82), "item", ["cs_backdrop"], "backdrop")
    for i in range(len(COLORS)):
        assets.add_image(pid, png(crop_face(face(i, face_seed)), "WEBP", quality=86), "item", [f"cs_face{i}"], f"block {COLORS[i]}")
    return pid


if __name__ == "__main__":
    if sys.argv[1:2] == ["pilot"]:
        for s in (1, 2):
            backdrop(s)
            face(1, s)
            face(2, s)
    elif sys.argv[1:2] == ["extras"]:
        extras()
    elif sys.argv[1:2] == ["add-extras"]:
        add_extras(sys.argv[2])
    elif sys.argv[1:2] == ["add-trees"]:
        add_trees(sys.argv[2])
    elif sys.argv[1:2] == ["pack"]:
        print(build_pack(int(sys.argv[2]), int(sys.argv[3])))
    else:
        print(__doc__)

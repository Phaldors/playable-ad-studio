"""Swap one picture or 3D model of a game from the Tweaker.
A plugin game lists its replaceable parts as ART_SLOTS = [(slot, name, 'image' | 'model')] in its module.py: each is an 'item' picture tagged with the slot.
The puzzle flagships use the pack's own roles instead, listed here: "tile.N" is the Nth tile (the games take tiles by position, so a tile is replaced in
place and cannot be emptied), "item.<tag>" / "booster.<tag>" / "character.<tag>" a tagged picture, and "background".
The pack a variant uses may be shared by other variants, so the first change works on a copy of it and the caller switches to the returned pack id."""
import importlib
import shutil

from . import assets

COPY_NOTE = "tweaker copy"
_PLATES = [("item.header", "Title banner"), ("item.cta", "Play button"), ("item.chip", "Score chip"), ("item.btn", "Round button")]
_MASCOT = [(f"character.{m}", f"Mascot {m}") for m in ("idle", "happy", "wow", "sad")]
FLAGSHIPS = {      # module: (what a tile is called, the other slots)
    "match3": ("Gem", [("background", "Background"), ("item.frame", "Board frame"), ("booster.bomb", "Bomb"), ("booster.color", "Rainbow orb"),
                       ("booster.row", "Row rocket"), ("booster.col", "Column rocket"), *_PLATES, *_MASCOT]),
    "block_blast": ("Block", [("background", "Background"), ("item.frame", "Board frame"), ("item.cell", "Empty cell"), ("item.tray", "Piece tray"), *_PLATES, *_MASCOT]),
    "bottle_sort": ("Liquid", [("background", "Background"), ("item.bottle", "Bottle glass"), ("item.cap", "Stopper"), *_PLATES, *_MASCOT]),
    "merge_up": ("Level", [("background", "Background"), ("item.frame", "Board frame"), ("item.cell", "Empty cell"), *_PLATES, *_MASCOT]),
}


def _tiles(pack: dict) -> list:
    return [a for a in pack["assets"] if a["kind"] == "image" and a["role"] == "tile"]


def slots_of(module: str, pack_id: str = "") -> list:
    """[(slot, name, kind)]. Tiles are listed only when the pack has them: a single tile on its own would not make a set."""
    if not str(module).isidentifier():
        return []
    if module in FLAGSHIPS:
        word, rest = FLAGSHIPS[module]
        tiles = _tiles(assets.get_pack(pack_id)) if pack_id else []
        named = [(f"tile.{i}", f"{word} {i + 1}" + (f" · {a['tags'][0]}" if a["tags"] else ""), "image") for i, a in enumerate(tiles)]
        return named + [(slot, name, "image") for slot, name in rest]
    try:
        found = importlib.import_module(f"studio.ext_modules.{module}.module")
    except ImportError:
        return []
    return list(getattr(found, "ART_SLOTS", []))


def _target(module: str, slot: str, kind: str) -> tuple[str, str | None]:
    """(role, tag) of the pictures that fill a slot; a model's role is the slot itself."""
    if kind == "model":
        return slot, None
    if module not in FLAGSHIPS:
        return "item", slot
    role, _, tag = slot.partition(".")
    return role, tag or None


def _current(module: str, pack: dict, slot: str, kind: str) -> list:
    if module in FLAGSHIPS and slot.startswith("tile."):
        return _tiles(pack)[int(slot[5:]):][:1]
    role, tag = _target(module, slot, kind)
    return [a for a in pack["assets"] if a["kind"] == ("model3d" if kind == "model" else "image") and a["role"] == role and (tag is None or tag in a["tags"])]


def describe(module: str, pack_id: str) -> list:
    pack = assets.get_pack(pack_id) if pack_id else {"assets": []}
    out = []
    for slot, name, kind in slots_of(module, pack_id):
        found = _current(module, pack, slot, kind)
        out.append({"slot": slot, "name": name, "kind": kind, "asset": found[0]["id"] if found else None, "keep": slot.startswith("tile.")})
    return out


def _editable_copy(module: str, pack_id: str) -> str:
    source = assets.get_pack(pack_id) if pack_id else None
    if source and str(source.get("note", "")).startswith(COPY_NOTE):
        return pack_id
    name = f"{source['name'] if source else module.replace('_', ' ')} (edited)"
    new = assets.create_pack(name, source["owner"] if source else "studio", True, COPY_NOTE)
    if source:
        for asset in source["assets"]:
            shutil.copy2(assets._dir(pack_id) / asset["file"], assets._dir(new["id"]) / asset["file"])
        data = assets.get_pack(new["id"])
        data["assets"] = source["assets"]
        assets._write(new["id"], data)
    return new["id"]


def change(module: str, pack_id: str, slot: str, data: bytes | None) -> dict:
    """Put `data` into the slot, or empty it (data None: the game falls back to its built-in art). Returns {"pack": id, "slots": [...]}."""
    kinds = {s: k for s, _, k in slots_of(module, pack_id)}
    if slot not in kinds:
        raise assets.AssetError("this game has no such art slot")
    tile = module in FLAGSHIPS and slot.startswith("tile.")
    if tile and data is None:
        raise assets.AssetError("a tile can be replaced but not removed")
    new_id = _editable_copy(module, pack_id)
    old = _current(module, assets.get_pack(new_id), slot, kinds[slot])
    added = None
    if data is not None:
        role, tag = _target(module, slot, kinds[slot])
        if kinds[slot] == "model":
            added = assets.add_model3d(new_id, data, slot, [], slot)
        elif tile:
            added = assets.add_image(new_id, data, "tile", old[0]["tags"], old[0]["label"])
        else:
            added = assets.add_image(new_id, data, role, [tag] if tag else [], slot.replace(".", " "))
        try:
            assets.load_for_render(new_id)       # the whole pack must still fit into one HTML file
        except assets.AssetError:
            assets.delete_asset(new_id, added["id"])
            raise
    if tile:                                     # the new picture takes the old one's place in the list
        pack = assets.get_pack(new_id)
        fresh = next(a for a in pack["assets"] if a["id"] == added["id"])
        pack["assets"].remove(fresh)
        pack["assets"].insert(next(i for i, a in enumerate(pack["assets"]) if a["id"] == old[0]["id"]), fresh)
        assets._write(new_id, pack)
    for asset in old:
        assets.delete_asset(new_id, asset["id"])
    return {"pack": new_id, "slots": describe(module, new_id)}

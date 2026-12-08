"""Swap one picture or 3D model of a game from the Tweaker. A game lists its replaceable parts as ART_SLOTS = [(slot, name, 'image' | 'model')] in its module.py.
The pack a variant uses may be shared by other variants, so the first change works on a copy of it and the caller switches to the returned pack id."""
import importlib
import shutil

from . import assets

COPY_NOTE = "tweaker copy"


def slots_of(module: str) -> list:
    if not str(module).isidentifier():
        return []
    try:
        found = importlib.import_module(f"studio.ext_modules.{module}.module")
    except ImportError:
        return []
    return list(getattr(found, "ART_SLOTS", []))


def _current(pack: dict, slot: str, kind: str) -> list:
    if kind == "model":
        return [a for a in pack["assets"] if a["kind"] == "model3d" and a["role"] == slot]
    return [a for a in pack["assets"] if a["kind"] == "image" and a["role"] == "item" and slot in a["tags"]]


def describe(module: str, pack_id: str) -> list:
    pack = assets.get_pack(pack_id) if pack_id else {"assets": []}
    out = []
    for slot, name, kind in slots_of(module):
        found = _current(pack, slot, kind)
        out.append({"slot": slot, "name": name, "kind": kind, "asset": found[0]["id"] if found else None})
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
    kinds = {s: k for s, _, k in slots_of(module)}
    if slot not in kinds:
        raise assets.AssetError("this game has no such art slot")
    new_id = _editable_copy(module, pack_id)
    old = _current(assets.get_pack(new_id), slot, kinds[slot])
    added = None
    if data is not None:
        if kinds[slot] == "model":
            added = assets.add_model3d(new_id, data, slot, [], slot)
        else:
            added = assets.add_image(new_id, data, "item", [slot], slot)
        try:
            assets.load_for_render(new_id)       # the whole pack must still fit into one HTML file
        except assets.AssetError:
            assets.delete_asset(new_id, added["id"])
            raise
    for asset in old:
        assets.delete_asset(new_id, asset["id"])
    return {"pack": new_id, "slots": describe(module, new_id)}

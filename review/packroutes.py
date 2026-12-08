"""Asset pack endpoints (library, upload, fix, regenerate), as a mixin of the server's request handler.

The handler provides `_send`, `_not_found`, `job_manager()` and `ollama_models()`."""
import json
import re
from urllib.parse import parse_qs, urlparse

NO_LIBRARY = "varlık kütüphanesi için proje sanal ortamı gerekir (Pillow)"
HEX_COLOR = re.compile(r"#[0-9a-fA-F]{6}")
PACK = r"/api/pack/([a-z0-9-]+)"
ASSET = PACK + r"/asset/([a-f0-9]{10})"


def assets_mod():
    """studio.assets (needs Pillow); None when it cannot be imported, and the asset endpoints answer 501."""
    try:
        from studio import assets
        return assets
    except Exception:  # noqa: BLE001
        return None


def _hex_or_none(value):
    return value if HEX_COLOR.fullmatch(str(value or "")) else None


class PackRoutes:
    GET_PACK_ROUTES = (
        (r"/api/asset-roles", "_pack_roles"),
        (r"/api/packs", "_pack_list"),
        (r"/api/pack-slots", "_pack_slots"),
        (PACK, "_pack_get"),
        (PACK + r"/pending", "_pack_pending"),
        (r"/asset/([a-z0-9-]+)/([a-f0-9]{10})/pending/(\d{1,6})", "_pack_pending_image"),
        (r"/asset/([a-z0-9-]+)/([a-f0-9]{10})", "_pack_asset_file"),
    )
    POST_PACK_ROUTES = (
        (r"/api/packs", "_pack_create"),
        (r"/api/pack-slot", "_pack_slot_change"),
        (PACK + r"/upload", "_pack_upload"),
        (ASSET, "_pack_update_asset"),
        (ASSET + r"/delete", "_pack_delete_asset"),
        (PACK + r"/fix-scan", "_pack_fix_scan"),
        (PACK + r"/fix-apply", "_pack_fix_apply"),
        (ASSET + r"/regenerate", "_pack_regenerate"),
        (ASSET + r"/accept", "_pack_accept"),
        (ASSET + r"/discard", "_pack_discard"),
        (ASSET + r"/restore", "_pack_restore"),
        (PACK + r"/delete", "_pack_delete"),
        (PACK + r"/generate", "_pack_generate"),
    )

    # --- dispatch -------------------------------------------------------------

    def _get_pack_route(self, path):
        library = assets_mod()
        if library is None:
            return self._send(501, {"error": NO_LIBRARY})
        for pattern, name in self.GET_PACK_ROUTES:
            if match := re.fullmatch(pattern, path):
                try:
                    return getattr(self, name)(library, *match.groups())
                except library.AssetError as e:
                    return self._send(404, {"error": str(e)})
        return self._not_found()

    def _post_pack_route(self):
        library = assets_mod()
        if library is None:
            return self._send(501, {"error": NO_LIBRARY})
        url = urlparse(self.path)
        query = {k: v[0] for k, v in parse_qs(url.query).items()}
        try:
            body = self._body(library.LIMITS["image_bytes"] + 4096, empty_ok=True)
            for pattern, name in self.POST_PACK_ROUTES:
                if match := re.fullmatch(pattern, url.path):
                    return getattr(self, name)(library, body, query, *match.groups())
        except library.AssetError as e:
            return self._send(400, {"error": str(e)})
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": repr(e)[:150]})
        return self._send(404, {"error": "yok"})

    # --- reading --------------------------------------------------------------

    def _pack_roles(self, library):
        roles = [{"id": r, "help": library.ROLE_HELP[r], "max": library.IMAGE_ROLES[r]} for r in library.IMAGE_ROLES]
        return self._send(200, {"image_roles": roles, "audio_events": library.AUDIO_EVENTS, "model3d_roles": library.MODEL3D_ROLES,
                                "moods": library.MOODS, "limits": library.LIMITS})

    def _pack_slots(self, library):
        from studio import artslots
        return self._send(200, {"slots": artslots.describe(self._query("module", ""), self._query("pack", ""))})

    def _pack_slot_change(self, library, body, query):
        from studio import artslots
        data = None if query.get("clear") else body
        return self._send(200, artslots.change(query.get("module", ""), query.get("pack", ""), query.get("slot", ""), data))

    def _pack_list(self, library):
        return self._send(200, library.list_packs())

    def _pack_get(self, library, pack):
        return self._send(200, library.get_pack(pack))

    def _pack_pending(self, library, pack):
        return self._send(200, {"pending": library.list_pending(pack)})

    def _pack_pending_image(self, library, pack, asset, seed):
        return self._send(200, library.pending_image_path(pack, asset, int(seed)).read_bytes(), "image/png")

    def _pack_asset_file(self, library, pack, asset):
        path, mime = library.asset_path(pack, asset)
        return self._send(200, path.read_bytes(), mime)

    # --- changing -------------------------------------------------------------

    def _pack_create(self, library, body, query):
        request = json.loads(body)
        return self._send(200, library.create_pack(request.get("name"), request.get("owner"), request.get("rights_confirmed") is True,
                                                   request.get("note", "")))

    def _pack_upload(self, library, body, query, pack):
        tags = [t for t in (query.get("tags") or "").split(",") if t.strip()]
        role, label, kind = query.get("role", ""), query.get("label", ""), query.get("kind")
        if kind == "audio":
            return self._send(200, library.add_audio(pack, body, role, tags, label))
        from studio import assetfix
        if kind == "model3d":
            record = library.add_model3d(pack, body, role or "character_3d", tags, label)
        else:
            record = library.add_image(pack, body, role, tags, label, frames=int(query.get("frames") or 1), fps=int(query.get("fps") or 12))
        return self._send(200, dict(record, scan_issues=assetfix.scan_one(library, pack, record)))      # warn about a flawed upload right away

    def _pack_update_asset(self, library, body, query, pack, asset):
        request = json.loads(body)
        return self._send(200, library.update_asset(pack, asset, role=request.get("role"), tags=request.get("tags"), label=request.get("label")))

    def _pack_delete_asset(self, library, body, query, pack, asset):
        library.delete_asset(pack, asset)
        return self._send(200, {"ok": True})

    def _pack_fix_scan(self, library, body, query, pack):
        from studio import assetfix
        request = json.loads(body or b"{}")
        return self._send(200, assetfix.scan_pack(library, pack, _hex_or_none(request.get("bg_hex"))))

    def _pack_fix_apply(self, library, body, query, pack):
        from studio import assetfix
        request = json.loads(body or b"{}")
        background = _hex_or_none(request.get("bg_hex"))
        ids = [str(i) for i in (request.get("ids") or [])][:60]
        if request.get("verify") and isinstance(request.get("config"), dict):
            return self._send(200, assetfix.apply_fixes_verified(library, pack, ids, background, request["config"]))
        return self._send(200, assetfix.apply_fixes(library, pack, ids, background))

    def _sprite_subject(self, library, pack, asset, requested, role):
        """What to draw again. If the request is empty or only names the defect, a local vision model names the sprite; the role is the last resort."""
        from studio import artgen
        subject = artgen.clean_subject(" ".join(str(requested or "").split())[:200])
        if len(subject) < 3 or subject.lower() == role:
            try:
                from studio import vlmqa
                model = vlmqa.pick_model(self.ollama_models())
                path, _ = library.asset_path(pack, asset)
                subject = artgen.clean_subject(vlmqa.describe_sprite(model, path.read_bytes())) if model else ""
            except Exception:  # noqa: BLE001
                subject = ""
        return subject or role

    def _pack_regenerate(self, library, body, query, pack, asset):
        from studio import assetfix
        request = json.loads(body or b"{}")
        found = next((x for x in library.get_pack(pack)["assets"] if x["id"] == asset), None)
        if not found or found["kind"] != "image" or found["role"] not in assetfix.SPRITE_ROLES or found.get("frames", 1) > 1:
            return self._send(400, {"error": "only a static 2D sprite can be regenerated"})
        subject = self._sprite_subject(library, pack, asset, request.get("subject"), found["role"])
        background = _hex_or_none(request.get("bg_hex")) or assetfix.pack_backdrop(library, pack)
        style = library.gen_style(pack) or request.get("style") or "royal2d"      # the style that filled the pack wins over the Tweaker's current one
        seed_base = max(100, min(900, int(request.get("seed_base") or 100)))
        job = self.job_manager().submit_artgen(pack, {found["role"]: subject}, style=style, bg_hex=background,
                                               seeds=int(request.get("seeds") or 3), replace=asset, seed_base=seed_base)
        return self._send(200, {"ok": True, "id": job["id"]})

    def _pack_accept(self, library, body, query, pack, asset):
        request = json.loads(body or b"{}")
        return self._send(200, library.accept_pending(pack, asset, int(request.get("seed", -1))))

    def _pack_discard(self, library, body, query, pack, asset):
        library.discard_pending(pack, asset)
        return self._send(200, {"ok": True})

    def _pack_restore(self, library, body, query, pack, asset):
        return self._send(200, library.restore_image(pack, asset))

    def _pack_delete(self, library, body, query, pack):
        library.delete_pack(pack)
        return self._send(200, {"ok": True})

    def _pack_generate(self, library, body, query, pack):
        library.get_pack(pack)
        request = json.loads(body)
        job = self.job_manager().submit_artgen(pack, request.get("subjects"), style=request.get("style") or "royal2d",
                                               bg_hex=request.get("bg_hex") or None, seeds=int(request.get("seeds") or 3))
        return self._send(200, {"ok": True, "id": job["id"]})

"""Downloaded models: search and download from BlenderKit, keep them in the project, place them in the house.

Searching and downloading need an open Blender with the BlenderKit add-on, signed in with the user's own free account.
Placing (apply_plan) needs neither: it uses the models already kept in <project>/assets/sources.blend.
"""

import bpy, importlib, json, os, time

BK = "bl_ext.blenderkit_com.blenderkit"


def _mods():
    return (
        importlib.import_module(BK + ".search"),
        importlib.import_module(BK + ".download"),
        importlib.import_module(BK + ".resolutions"),
    )


def _api_key():
    return bpy.context.preferences.addons[BK].preferences.api_key


def search(query, asset_type="model", free_only=True, limit=8, extra=""):
    """Return parsed asset_data dicts (name, assetBaseId, bbox...) for a query."""
    import requests

    q = f"{query} asset_type:{asset_type}" + (" is_free:true" if free_only else "") + (" " + extra if extra else "")
    r = requests.get(
        "https://www.blenderkit.com/api/v1/search/",
        params={"query": q, "page_size": limit},
        headers={"Authorization": f"Bearer {_api_key()}"} if _api_key() else {},
        timeout=30,
    )
    r.raise_for_status()
    search_mod, _, _ = _mods()
    datas = importlib.import_module(BK + ".datas")
    allowed = set(datas.UserProfile.__dataclass_fields__) | {"socialNetworks"}
    out = []
    for hit in r.json().get("results", []):
        try:
            hit["author"] = {k: v for k, v in hit.get("author", {}).items() if k in allowed}
            out.append(search_mod.parse_result(hit))
        except Exception as e:
            print("parse skipped:", hit.get("name"), e)
    return out


def dims(asset_data):
    mn, mx = asset_data.get("bbox_min", (0, 0, 0)), asset_data.get("bbox_max", (1, 1, 1))
    return tuple(round(mx[i] - mn[i], 3) for i in range(3))


def summarize(results):
    return [{"name": a["name"], "id": a["assetBaseId"], "dims": dims(a), "free": a.get("isFree")} for a in results]


def place(asset_data, location, rotation_z=0.0, resolution=None):
    """Start an async download+append of a model at location. Returns the assetBaseId to wait on."""
    _, download_mod, res_mod = _mods()
    prefs = bpy.context.preferences.addons[BK].preferences
    res = res_mod.resolution_props_to_server.get(resolution or prefs.resolution, "original")
    download_mod.start_download(
        asset_data, model_location=tuple(location), model_rotation=(0, 0, rotation_z), resolution=res
    )
    return asset_data["assetBaseId"]


def in_scene(asset_base_id):
    return [
        o
        for o in bpy.data.objects
        if o.get("asset_data") and o["asset_data"].get("assetBaseId") == asset_base_id and o.parent is None
    ]


def watch(asset_base_ids, status_file, timeout=180):
    """Blender timer: write status_file once every id has an object in scene (or on timeout)."""
    t0 = time.time()
    if os.path.exists(status_file):
        os.remove(status_file)

    def tick():
        missing = [a for a in asset_base_ids if not in_scene(a)]
        if not missing or time.time() - t0 > timeout:
            json.dump(
                {
                    "ok": not missing,
                    "missing": missing,
                    "seconds": round(time.time() - t0, 1),
                    "objects": {a: [o.name for o in in_scene(a)] for a in asset_base_ids},
                },
                open(status_file, "w"),
                indent=1,
            )
            return None
        return 1.0

    bpy.app.timers.register(tick, first_interval=1.0)


# ----------------------------------------------------------------------------- fitting helpers
def faces(root):
    dg = bpy.context.evaluated_depsgraph_get()
    n = 0
    for o in [root] + list(root.children_recursive):
        if o.type == "MESH":
            try:
                n += len(o.evaluated_get(dg).data.polygons)
            except Exception:
                n += len(o.data.polygons)
    return n


def local_bbox(root):
    """Combined bbox of root + children mesh geometry, in root's (unscaled) local space."""
    from mathutils import Vector

    bpy.context.view_layer.update()
    inv = root.matrix_world.inverted()
    pts = []
    for o in [root] + list(root.children_recursive):
        if o.type == "MESH":
            M = inv @ o.matrix_world
            pts += [M @ Vector(c) for c in o.bound_box]
    if not pts:
        return Vector((0, 0, 0)), Vector((0, 0, 0))
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


def _place_bbox(root, mn, mx, target, angle, z_anchor="min"):
    """Set root.location so the (scaled, rotated) bbox bottom-centre lands on target (x, y, z)."""
    from mathutils import Vector, Matrix

    S = Vector(root.scale)
    c = Vector(
        ((mn.x + mx.x) / 2 * S.x, (mn.y + mx.y) / 2 * S.y, (mn.z if z_anchor == "min" else (mn.z + mx.z) / 2) * S.z)
    )
    R = Matrix.Rotation(angle, 3, "Z")
    off = R @ c
    root.location = (target[0] - off.x, target[1] - off.y, target[2] - off.z)


def fit_opening(root, center_xy, angle, sill, width, height, uniform=False, max_depth=0.4):
    """Scale + place a door/window asset into a wall opening. Wall direction = angle; asset width axis auto-detected."""
    import math

    root.rotation_euler = (0, 0, 0)
    root.scale = (1, 1, 1)
    mn, mx = local_bbox(root)
    d = mx - mn
    wa = 0 if d.x >= d.y else 1  # width axis of the asset
    ta = 1 - wa
    rot = angle + (math.pi / 2 if wa == 1 else 0)
    sw = width / max(d[wa], 1e-6)
    sh = height / max(d.z, 1e-6)
    if uniform:
        s = min(sw, sh)
        scale = [s, s, s]
    else:
        st = min(sw, max_depth / max(d[ta], 1e-6))
        scale = [0, 0, sh]
        scale[wa], scale[ta] = sw, st
    root.scale = scale
    root.rotation_euler = (0, 0, rot)
    _place_bbox(root, mn, mx, (center_xy[0], center_xy[1], sill), rot)
    return root


def fit_floor(root, at, rot_deg=0.0, width=None, depth=None, height=None, uniform=True, z=0.0):
    """Scale (uniformly by default) so requested dims fit, put bbox bottom-centre at (x, y, z), rotate about Z."""
    import math

    root.rotation_euler = (0, 0, 0)
    root.scale = (1, 1, 1)
    mn, mx = local_bbox(root)
    d = mx - mn
    fs = []
    if width and d.x > 0:
        fs.append(width / d.x)
    if depth and d.y > 0:
        fs.append(depth / d.y)
    if height and d.z > 0:
        fs.append(height / d.z)
    if fs:
        if uniform:
            s = min(fs)
            root.scale = (s, s, s)
        else:
            root.scale = (width / d.x if width else 1, depth / d.y if depth else 1, height / d.z if height else 1)
    rot = math.radians(rot_deg)
    root.rotation_euler = (0, 0, rot)
    _place_bbox(root, mn, mx, (at[0], at[1], z), rot)
    return root


def duplicate(root, collection=None):
    """Instance copy of an asset hierarchy (shares mesh data)."""

    def dup(o, parent):
        n = o.copy()
        n.parent = parent
        n.matrix_parent_inverse = o.matrix_parent_inverse.copy()
        (collection or o.users_collection[0]).objects.link(n)
        for c in o.children:
            dup(c, n)
        return n

    return dup(root, root.parent)


def move_to(root, collection_name):
    c = bpy.data.collections.get(collection_name) or bpy.data.collections.new(collection_name)
    if c.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(c)
    for o in [root] + list(root.children_recursive):
        for uc in list(o.users_collection):
            uc.objects.unlink(o)
        c.objects.link(o)
    return root


def hide(objs, state=True):
    for o in objs:
        o.hide_viewport = state
        o.hide_render = state


# ----------------------------------------------------------------------------- spec-driven placement
def opening_transforms(spec):
    """World centre / wall angle / sill for every opening in a housekit spec (same conventions as housekit.build)."""
    import math
    from mathutils import Vector

    pts = [tuple(p) for p in spec["exterior"]["points"]]
    area = 0.5 * sum(
        pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts))
    )
    if area < 0:
        pts.reverse()
    t = spec["exterior"].get("thickness", 0.25)
    out = []
    for o in spec.get("exterior_openings", []):
        i = o["wall"]
        a, b = Vector(pts[i]), Vector(pts[(i + 1) % len(pts)])
        d = (b - a).normalized()
        ang = math.atan2(d.y, d.x)
        n = Vector((-d.y, d.x))  # inward for CCW
        c = a + d * (o["offset"] + o["width"] / 2) + n * (t / 2)
        kind = o.get("type", "window")
        out.append(
            dict(
                o,
                center=(c.x, c.y),
                angle=ang,
                sill=o.get("sill", 0.9 if kind == "window" else 0.0),
                wall_t=t,
                wall_name=f"Wall_ext_{i}",
                exterior=True,
            )
        )
    for j, seg in enumerate(spec.get("interior", [])):
        a, b = Vector(seg["from"]), Vector(seg["to"])
        d = (b - a).normalized()
        ang = math.atan2(d.y, d.x)
        for o in seg.get("openings", []):
            c = a + d * (o["offset"] + o["width"] / 2)
            out.append(
                dict(
                    o,
                    center=(c.x, c.y),
                    angle=ang,
                    sill=o.get("sill", 0.0),
                    wall_t=seg.get("thickness", 0.12),
                    wall_name=f"Wall_int_{j}",
                    exterior=False,
                )
            )
    return out


def placeholders_near(center, angle, width, coll="Joinery"):
    import math
    from mathutils import Vector

    c = bpy.data.collections.get(coll)
    if not c:
        return []
    d = Vector((math.cos(angle), math.sin(angle)))
    n = Vector((-d.y, d.x))
    out = []
    for o in c.objects:
        p = o.matrix_world.translation
        v = Vector((p.x - center[0], p.y - center[1]))
        if abs(v.dot(d)) <= width / 2 + 0.05 and abs(v.dot(n)) <= 0.3:
            out.append(o)
    return out


def _coll(name, exclude=None):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(c)
    if exclude is not None:
        lc = bpy.context.view_layer.layer_collection.children.get(c.name)
        if lc:
            lc.exclude = exclude
    return c


def search_id(asset_base_id):
    """The one asset with this id, as asset_data, or None."""
    hits = search(f"asset_base_id:{asset_base_id}", free_only=False, limit=1)
    return hits[0] if hits else None


def download_sources(project, timeout=240):
    """Start downloading every model named in <project>/assets.json "sources" ({"key": {"id": "..."}}).
    Returns at once; <project>/assets/download_status.json appears when all are in the scene (or on timeout)."""
    plan = json.load(open(os.path.join(project, "assets.json")))
    os.makedirs(os.path.join(project, "assets"), exist_ok=True)
    ids, missing = [], []
    for i, (key, source) in enumerate(plan.get("sources", {}).items()):
        if in_scene(source["id"]):
            continue
        data = search_id(source["id"])
        if data is None:
            missing.append(key)
            continue
        ids.append(place(data, (3.0 * i, -60.0, 0.0)))
    watch(ids, os.path.join(project, "assets", "download_status.json"), timeout)
    return {"started": len(ids), "not_found": missing}


def save_sources(project):
    """After download_sources: write the downloaded models to <project>/assets/sources.blend, which stays on this
    computer. Later builds read that file, so they need no login and no network."""
    plan = json.load(open(os.path.join(project, "assets.json")))
    c, saved, missing = _coll("BK_Sources"), [], []
    for key, source in plan.get("sources", {}).items():
        roots = [r for r in in_scene(source["id"]) if not any(u.name == "BK_Assets" for u in r.users_collection)]
        if not roots:
            missing.append(key)
            continue
        roots[0]["housekit_key"] = key
        move_to(roots[0], c.name)
        saved.append(key)
    path = os.path.join(project, "assets", "sources.blend")
    for img in {
        n.image
        for o in c.objects
        for s in o.material_slots
        if s.material and s.material.node_tree
        for n in s.material.node_tree.nodes
        if n.type == "TEX_IMAGE" and n.image
    }:
        if not img.packed_file and img.source == "FILE":
            try:
                img.pack()
            except RuntimeError as e:
                print("picture not packed:", img.name, e)
    bpy.data.libraries.write(path, {c}, fake_user=True)
    return {"saved": saved, "missing": missing, "file": path}


def load_sources(path, keys=None):
    """Append the kept models. Returns {key: root object}; keys=None means all of them."""
    if not os.path.exists(path):
        return {}
    before = set(bpy.data.objects)
    with bpy.data.libraries.load(path, link=False) as (have, to):
        to.collections = [n for n in have.collections if n == "BK_Sources"]
    for c in to.collections:
        if c.name not in bpy.context.scene.collection.children:
            bpy.context.scene.collection.children.link(c)
    new = [o for o in bpy.data.objects if o not in before]
    src = {o["housekit_key"]: o for o in new if o.get("housekit_key") and (keys is None or o["housekit_key"] in keys)}
    wanted = {x for r in src.values() for x in [r] + list(r.children_recursive)}
    for o in [o for o in new if o not in wanted]:
        bpy.data.objects.remove(o, do_unlink=True)
    for r in src.values():
        move_to(r, "BK_Sources")
        lighten(r)
    bake_object_modifiers(src.values())
    _coll("BK_Sources", exclude=True)
    return src


def bake_object_modifiers(roots):
    """Mirror and array modifiers that point at another object break when a model is duplicated (the copy still refers to
    the source), so apply them once, on the source."""
    _coll("BK_Sources", exclude=False)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    todo = [
        o
        for r in roots
        for o in [r] + list(r.children_recursive)
        if o.type == "MESH"
        and any(getattr(m, "mirror_object", None) or getattr(m, "offset_object", None) for m in o.modifiers)
    ]
    new = bpy.data.meshes.new_from_object
    baked = [(o, new(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)) for o in todo]
    for o, me in baked:
        o.modifiers.clear()
        o.data = me


def apply_plan(spec, plan, sources):
    """plan = {"joinery": {type_or_note: key}, "furniture": [{src, at, rot, width, depth, height, uniform, z, replaces}]}"""
    old = bpy.data.collections.get("BK_Assets")
    if old:
        for o in list(old.objects):
            bpy.data.objects.remove(o, do_unlink=True)
    coll = _coll("BK_Assets", exclude=False)
    # un-hide everything first so re-runs start clean
    for cn in ("Joinery", "Furniture"):
        c = bpy.data.collections.get(cn)
        if c:
            hide(c.objects, False)
    res = {"placed": [], "missing": [], "faces": 0}
    jn = plan.get("joinery", {})
    for op in opening_transforms(spec):
        kind = op.get("type", "window")
        if kind == "opening":
            continue
        key = jn.get(op.get("note", ""), jn.get(kind))
        if not key:  # keep the built-in door or window
            continue
        if key not in sources:
            res["missing"].append(f"{kind}:{op.get('note')}")
            continue
        dup = duplicate(sources[key], coll)
        dup.name = f"BK_{key}_{op.get('note', kind)}"
        fit_opening(
            dup,
            op["center"],
            op["angle"],
            op["sill"],
            op["width"],
            op["height"],
            uniform=plan.get("uniform", {}).get(key, False),
            max_depth=max(op["wall_t"] + 0.12, 0.3),
        )
        hide(placeholders_near(op["center"], op["angle"], op["width"]))
        res["placed"].append(dup.name)
    fc = bpy.data.collections.get("Furniture")
    for f in plan.get("furniture", []):
        key = f["src"]
        if key not in sources:
            res["missing"].append(f"furniture:{key}@{f['at']}")
            continue
        dup = duplicate(sources[key], coll)
        dup.name = f"BK_{f.get('name', key)}"
        fit_floor(
            dup,
            f["at"],
            f.get("rot", 0),
            f.get("width"),
            f.get("depth"),
            f.get("height"),
            uniform=f.get("uniform", True),
            z=f.get("z", 0.0),
        )
        if f.get("replaces") and fc:
            hide(
                [
                    o
                    for o in fc.objects
                    if o.name.startswith(f["replaces"] + "_")
                    and not o.name.endswith(tuple(f.get("keep", ())) or ("\0",))
                ]
            )
        for pat in plan.get("hide_parts", {}).get(f.get("name", ""), []):
            hide([o for o in dup.children_recursive if o.name.startswith(pat)])
        res["placed"].append(dup.name)
    # assets sometimes bundle their own lights; drop them
    for o in [o for o in coll.all_objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(o, do_unlink=True)
    res["faces"] = sum(faces(o) for o in coll.objects if o.parent is None)
    return res


def lighten(root, max_levels=0, render_levels=1):
    """Drop viewport subdivision on an asset hierarchy (keeps the scene interactive)."""
    n = 0
    for o in [root] + list(root.children_recursive):
        for m in o.modifiers:
            if m.type == "SUBSURF":
                m.levels = min(m.levels, max_levels)
                m.render_levels = min(m.render_levels, render_levels)
                n += 1
    return n

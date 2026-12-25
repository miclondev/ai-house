"""housekit: build a house in Blender from a JSON spec.

Wall backends:
  "hb"   Home Builder 5 walls (geometry nodes, mitred corners). Needs the add-on.
  "mesh" plain mesh walls with cut openings. Needs nothing but Blender.
Both get the same glazing, doors, slabs, roof, furniture, labels and cameras.
"""

import bpy, bmesh, math, importlib
from mathutils import Vector, Matrix

HB_MOD = "bl_ext.blender_org.home_builder_5"


# ----------------------------------------------------------------------------- basics
def hb_available():
    """True when Home Builder 5 is installed and switched on.

    In a background Blender it is switched on for this run only. In an open Blender nothing is changed: the user decides
    which add-ons are on.
    """
    if hasattr(bpy.types.Object, "home_builder"):
        return True
    if not bpy.app.background:
        return False
    try:
        import addon_utils

        addon_utils.enable(HB_MOD, default_set=True)  # in memory; a background run never saves settings
    except Exception as e:
        print("Home Builder 5 could not be switched on:", e)
    return hasattr(bpy.types.Object, "home_builder")


STARTUP_OBJECTS = {"Cube", "Light", "Camera"}


def foreign_objects():
    """Objects in the open file that this toolkit did not make. An untouched new file, or an earlier build, gives []."""
    if bpy.context.scene.get("housekit"):
        return []
    return [o.name for o in bpy.data.objects if o.name not in STARTUP_OBJECTS]


def clear_scene(keep_materials=False, keep_collections=()):
    """Remove everything except objects/collections named in keep_collections (e.g. staged BlenderKit sources)."""
    kept = set()
    for cn in keep_collections:
        c = bpy.data.collections.get(cn)
        if c:
            kept.update(o.name for o in c.all_objects)
    for o in list(bpy.data.objects):
        if o.name not in kept:
            bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections):
        if c.name not in keep_collections:
            bpy.data.collections.remove(c)
    for cn in keep_collections:
        c = bpy.data.collections.get(cn)
        if c and c.name not in bpy.context.scene.collection.children:
            bpy.context.scene.collection.children.link(c)
    for s in list(bpy.data.scenes):
        if s.get("IS_LAYOUT_VIEW") and len(bpy.data.scenes) > 1:
            bpy.data.scenes.remove(s)
    for d in (bpy.data.meshes, bpy.data.curves, bpy.data.lights, bpy.data.cameras):
        for x in list(d):
            if x.users == 0:
                d.remove(x)
    if not keep_materials:
        for m in list(bpy.data.materials):
            if m.users == 0 or not kept:
                bpy.data.materials.remove(m)


def coll(name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
    if c.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(c)
    return c


def mat(name, rgb, rough=0.6, metal=0.0, glass=False, emit=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if glass:
        bsdf.inputs["Transmission Weight"].default_value = 1.0
        bsdf.inputs["Roughness"].default_value = 0.05
        bsdf.inputs["Alpha"].default_value = 0.35
        m.blend_method = "BLEND"
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            pass
    if emit:
        bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit
    return m


DEFAULT_MATERIALS = {
    "Plaster": ((0.92, 0.91, 0.88), 0.8),
    "Concrete": ((0.62, 0.62, 0.60), 0.9),
    "FloorLight": ((0.78, 0.75, 0.70), 0.5),
    "WoodDark": ((0.28, 0.17, 0.10), 0.5),
    "WoodDeck": ((0.50, 0.36, 0.24), 0.6),
    "Charcoal": ((0.05, 0.05, 0.06), 0.4),
    "Fabric": ((0.35, 0.40, 0.45), 0.9),
    "Linen": ((0.90, 0.90, 0.86), 0.9),
    "Ground": ((0.55, 0.62, 0.45), 0.95),
    "Ceramic": ((0.95, 0.95, 0.95), 0.2),
    "Label": ((0.1, 0.1, 0.1), 0.9),
    "Metal": ((0.6, 0.6, 0.62), 0.35),
    "RenderDark": ((0.11, 0.10, 0.095), 0.85),
    "Stone": ((0.5, 0.5, 0.48), 0.85),
    "White": ((0.94, 0.94, 0.92), 0.6),
    "Anthracite": ((0.045, 0.042, 0.040), 0.85),
    "Granite": ((0.33, 0.33, 0.32), 0.9),
    "Blockwork": ((0.30, 0.29, 0.27), 0.9),
    "WallCream": ((0.791, 0.716, 0.610), 0.85),
    "CeilingWarm": ((0.922, 0.888, 0.823), 0.85),
    "OliveWall": ((0.147, 0.144, 0.073), 0.85),
    "ClayWall": ((0.397, 0.122, 0.050), 0.85),
    "TileBeigeFloor": ((0.72, 0.645, 0.54), 0.4),
    "FeltDark": ((0.018, 0.015, 0.013), 0.95),
    "WoodWall": ((0.10, 0.045, 0.022), 0.5),
    "WarmWhite": ((0.86, 0.83, 0.77), 0.8),
    "Paving": ((0.62, 0.58, 0.51), 0.8),
    "OakFloor": ((0.50, 0.36, 0.23), 0.45),
    "TileLight": ((0.70, 0.68, 0.64), 0.3),
    "TileDark": ((0.07, 0.07, 0.07), 0.35),
    "Mulch": ((0.05, 0.035, 0.025), 1.0),
    "Lawn": ((0.09, 0.16, 0.04), 0.95),
}


def default_materials():
    for n, (rgb, r) in DEFAULT_MATERIALS.items():
        mat(n, rgb, r)
    mat("Glass", (0.75, 0.88, 0.95), glass=True)


def box(name, center, dims, material=None, collection="House", rot_z=0.0):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bm.to_mesh(mesh)
    bm.free()
    ob = bpy.data.objects.new(name, mesh)
    ob.location = center
    ob.scale = dims
    ob.rotation_euler = (0, 0, rot_z)
    coll(collection).objects.link(ob)
    if material:
        ob.data.materials.append(material)
    return ob


def apply_all(ob):
    """Bake modifiers + scale into the mesh (rotation/location stay on the object)."""
    dg = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    new.transform(Matrix.Diagonal(ob.scale).to_4x4())
    old = ob.data
    ob.modifiers.clear()
    ob.data = new
    ob.scale = (1, 1, 1)
    if old.users == 0:
        bpy.data.meshes.remove(old)
    return ob


def cut(ob, cutters):
    for c in cutters:
        m = ob.modifiers.new("cut", "BOOLEAN")
        m.operation = "DIFFERENCE"
        m.solver = "EXACT"
        m.object = c
    apply_all(ob)
    for c in cutters:
        bpy.data.objects.remove(c, do_unlink=True)


def polygon_slab(name, pts, z0, thickness, material=None, collection="House"):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    verts = [bm.verts.new((x, y, z0)) for x, y in pts]
    face = bm.faces.new(verts)
    r = bmesh.ops.extrude_face_region(bm, geom=[face])
    up = [g for g in r["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0, 0, thickness), verts=up)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    ob = bpy.data.objects.new(name, mesh)
    coll(collection).objects.link(ob)
    if material:
        ob.data.materials.append(material)
    return ob


def offset_polygon(pts, d):
    """Offset a CCW polygon outward by d (negative = inward). Fine for rectilinear/convex plans."""
    n = len(pts)
    P = [Vector(p) for p in pts]
    out = []
    for i in range(n):
        p0, p1, p2 = P[i - 1], P[i], P[(i + 1) % n]
        d1 = (p1 - p0).normalized()
        d2 = (p2 - p1).normalized()
        n1 = Vector((d1.y, -d1.x))  # outward normal for CCW
        n2 = Vector((d2.y, -d2.x))
        bis = n1 + n2
        if bis.length < 1e-6:
            out.append(p1 + n1 * d)
            continue
        bis.normalize()
        cos_half = bis.dot(n1)
        out.append(p1 + bis * (d / max(cos_half, 0.2)))
    return [(v.x, v.y) for v in out]


def signed_area(pts):
    return 0.5 * sum(
        pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts))
    )


# ----------------------------------------------------------------------------- walls
class Wall:
    """Uniform description of a wall regardless of backend."""

    def __init__(self, name, start, angle, length, t, h, obj=None, hb=None):
        self.name, self.start, self.angle, self.length, self.t, self.h = name, Vector(start), angle, length, t, h
        self.obj, self.hb = obj, hb
        self.openings = []

    @property
    def matrix(self):
        return Matrix.Translation((self.start.x, self.start.y, 0)) @ Matrix.Rotation(self.angle, 4, "Z")

    def local_to_world(self, x, y, z):
        return self.matrix @ Vector((x, y, z))


class MeshWalls:
    name = "mesh"

    def __init__(self, material):
        self.material = material

    def make(self, name, start, angle, length, t, h, inner=None):
        """Baseline is the wall's -Y face, thickness goes to +Y (same convention as Home Builder).
        inner = the two inside corner points, so that neighbouring walls meet in a clean mitre."""
        w = Wall(name, start, angle, length, t, h)
        x0, x1 = 0.0, length
        if inner:
            inv = w.matrix.inverted()
            x0, x1 = [(inv @ Vector((p[0], p[1], 0))).x for p in inner]
        flat = [(0, 0), (length, 0), (x1, t), (x0, t)]
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(
            [(x, y, z) for z in (0, h) for x, y in flat],
            [],
            [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)],
        )
        mesh.materials.append(self.material)
        ob = bpy.data.objects.new(name, mesh)
        ob.matrix_world = w.matrix
        coll("House").objects.link(ob)
        w.obj = ob
        return w

    def opening(self, w, off, width, sill, height, kind):
        c = box(f"{w.name}_cut", (0, 0, 0), (width, w.t + 0.3, height), None, "Tmp")
        c.matrix_world = w.matrix @ Matrix.Translation((off + width / 2, w.t / 2, sill + height / 2))
        c.scale = (width, w.t + 0.3, height)
        bpy.context.view_layer.update()
        cut(w.obj, [c])

    def finish(self, chains):
        tmp = bpy.data.collections.get("Tmp")
        if tmp:
            bpy.data.collections.remove(tmp)


def paint_mesh_wall(ob, outer, inner):
    """Outside face (local -Y, at y = 0) gets `outer`; everything else gets `inner`."""
    me = ob.data
    me.materials.clear()
    me.materials.append(inner)
    me.materials.append(outer)
    for f in me.polygons:
        f.material_index = 1 if f.normal.y < -0.5 and abs(f.center.y) < 0.001 else 0


class HBWalls:
    name = "hb"

    def __init__(self, material):
        self.material = material
        import hb_compat

        importlib.reload(hb_compat)
        print("hb_compat:", hb_compat.apply())
        self.types = importlib.import_module(HB_MOD + ".hb_types")
        self.walls_ops = importlib.import_module(HB_MOD + ".operators.walls")
        self.details = importlib.import_module(HB_MOD + ".hb_details")
        self._prev = None

    def make(self, name, start, angle, length, t, h, prev=None, outside=None):
        gw = self.types.GeoNodeWall()
        gw.create(name)
        gw.obj.location = (start[0], start[1], 0)
        gw.obj.rotation_euler = (0, 0, angle)
        gw.set_input("Length", length)
        gw.set_input("Thickness", t)
        gw.set_input("Height", h)
        for inp in ("Top Surface", "Bottom Surface", "Inside Face", "Outside Face", "Left Edge", "Right Edge"):
            if gw.has_input(inp):
                try:
                    gw.set_input(inp, outside if (outside and inp == "Outside Face") else self.material)
                except Exception as e:
                    print("wall material input skipped:", inp, e)
        if prev is not None:
            gw.connect_to_wall(prev.hb)
        return Wall(name, start, angle, length, t, h, obj=gw.obj, hb=gw)

    def opening(self, w, off, width, sill, height, kind):
        cage = self.types.GeoNodeCage()
        cage.create(f"{w.name}_{kind}")
        cage.obj["IS_WINDOW_BP" if kind == "window" else "IS_ENTRY_DOOR_BP"] = True
        cage.obj.parent = w.obj
        cage.obj.location = (off, 0, sill)
        cage.set_input("Dim X", width)
        cage.set_input("Dim Y", w.t)
        cage.set_input("Dim Z", height)
        cage.obj.hide_render = True
        cage.obj.display_type = "WIRE"
        m = w.obj.modifiers.new(f"Boolean_{cage.obj.name}", "BOOLEAN")
        m.operation, m.solver, m.object = "DIFFERENCE", "EXACT", cage.obj
        if kind == "door":
            try:
                dx = cage.var_input("Dim X", "dim_x")
                dy = cage.var_input("Dim Y", "dim_y")
                swing = self.types.GeoNodeDoorSwing()
                swing.create(f"{w.name}_swing")
                swing.obj.parent = cage.obj
                swing.driver_input("Dim X", "dim_x", [dx])
                swing.driver_input("Dim Y", "dim_y", [dy])
                swing.obj.hide_render = True
            except Exception as e:
                print("door swing annotation skipped:", e)

    def close_loop(self, chain):
        first, last = chain[0], chain[-1]
        last.hb.obj_x.home_builder.connected_object = first.obj
        turn = first.angle - last.angle
        while turn > math.pi:
            turn -= 2 * math.pi
        while turn < -math.pi:
            turn += 2 * math.pi
        last.hb.set_input("Right Angle", -turn / 2)
        first.hb.set_input("Left Angle", turn / 2)

    def finish(self, chains):
        bpy.context.view_layer.update()
        for chain in chains:
            for w in chain[1:]:
                self.walls_ops.calculate_wall_miter_angles(w.obj)
            if chain[-1].hb.obj_x.home_builder.connected_object is not None and len(chain) > 2:
                self.close_loop(chain)
        # tidy: HB links everything into the scene root; move walls into "House"
        for chain in chains:
            for w in chain:
                for o in [w.obj] + list(w.obj.children_recursive):
                    for c in list(o.users_collection):
                        c.objects.unlink(o)
                    coll("House").objects.link(o)


def make_backend(kind, material):
    if kind == "auto":
        kind = "hb" if hb_available() else "mesh"
    if kind == "hb" and not hb_available():
        raise RuntimeError("Home Builder 5 is not installed or not switched on. Install it, or use walls = mesh.")
    return HBWalls(material) if kind == "hb" else MeshWalls(material)


# ----------------------------------------------------------------------------- joinery fills
FR = 0.06


def fill_window(w, off, width, sill, height, M, panels=None):
    cz = sill + height / 2
    c = w.local_to_world(off + width / 2, w.t / 2, cz)
    frame = box(f"{w.name}_frame", c, (width, 0.08, height), M["Charcoal"], "Joinery", w.angle)
    cutter = box("fc", c, (width - 2 * FR, 0.3, height - 2 * FR), None, "Tmp", w.angle)
    cut(frame, [cutter])
    box(f"{w.name}_glass", c, (width - 2 * FR, 0.01, height - 2 * FR), M["Glass"], "Joinery", w.angle)
    if panels or width >= 2.4:
        n = panels or max(2, int(width // 1.5))
        for k in range(1, n):
            p = w.local_to_world(off + k * width / n, w.t / 2, cz)
            box(f"{w.name}_mullion{k}", p, (FR, 0.08, height), M["Charcoal"], "Joinery", w.angle)


def fill_folding(w, off, width, height, M, leaves=4, fold=82.0, thick=0.045):
    """Bi-fold glass doors, folded open: leaves hinge in pairs and stack at the wall's start end, outside the wall."""
    lw, a = width / leaves, math.radians(fold)
    for side, z, dims in (("head", height - 0.03, (width, 0.1, 0.06)), ("track", 0.005, (width, 0.1, 0.01))):
        box(
            f"{w.name}_fold_{side}",
            w.local_to_world(off + width / 2, w.t / 2, z),
            dims,
            M["Charcoal"],
            "Joinery",
            w.angle,
        )
    for k, x in enumerate((off + 0.025, off + width - 0.025)):
        box(
            f"{w.name}_fold_jamb{k}",
            w.local_to_world(x, w.t / 2, height / 2),
            (0.05, 0.1, height),
            M["Charcoal"],
            "Joinery",
            w.angle,
        )
    h, z0, x, y = height - 0.09, 0.02, off + 0.05 + thick, w.t / 2
    for k in range(leaves):
        ang = -a if k % 2 == 0 else a  # local -Y is the outside face
        x1, y1 = x + lw * math.cos(ang), y + lw * math.sin(ang)
        c = w.local_to_world((x + x1) / 2, (y + y1) / 2, z0 + h / 2)
        leaf = box(f"{w.name}_fold_leaf{k}", c, (lw, thick, h), M["Charcoal"], "Joinery", w.angle + ang)
        cut(leaf, [box("fc", c, (lw - 0.12, 0.3, h - 0.14), None, "Tmp", w.angle + ang)])
        box(f"{w.name}_fold_glass{k}", c, (lw - 0.12, 0.012, h - 0.14), M["Glass"], "Joinery", w.angle + ang)
        x, y = x1 + 0.006, y1


def fill_door(w, o, M):
    """Lining, trims and one leaf with lever handles. The leaf hangs on an empty "Leaf_<note>" placed at its hinge, so it
    can be opened by turning that empty about z (property "swing" gives the direction).
    hinge: "start" or "end" of the opening along the wall. swing: "in" = towards the wall's left side (for an outside wall:
    into the house), "out" = the other way."""
    off, W, h, t = o["offset"], o["width"], o["height"], w.t
    leaf_mat, frame, metal = M[o.get("style", "WoodDark")], M[o.get("frame", "Charcoal")], M["Metal"]
    side = 1 if o.get("swing", "in") == "in" else -1
    name, fr, trim = f"{w.name}_door", 0.03, 0.05

    def part(n, x0, x1, y0, y1, z0, z1, m):
        x0, x1 = sorted((x0, x1))
        y0, y1 = sorted((y0, y1))
        at = w.local_to_world(off + (x0 + x1) / 2, t / 2 + (y0 + y1) / 2, (z0 + z1) / 2)
        return box(f"{name}_{n}", at, (x1 - x0, y1 - y0, z1 - z0), m, "Joinery", w.angle)

    e = t / 2 + 0.001
    part("jamb0", 0, fr, -e, e, 0, h, frame)
    part("jamb1", W - fr, W, -e, e, 0, h, frame)
    part("head", fr, W - fr, -e, e, h - fr, h, frame)
    for s in (-1, 1):
        y0, y1 = s * t / 2, s * (t / 2 + 0.012)
        part("trim0", -trim, fr, y0, y1, 0, h + trim, frame)
        part("trim1", W - fr, W + trim, y0, y1, 0, h + trim, frame)
        part("trimtop", fr, W - fr, y0, y1, h - fr, h + trim, frame)
    end = o.get("hinge", "start") == "end"
    a, b = fr + 0.003, W - fr - 0.003
    f0, f1 = side * (t / 2 - 0.046), side * (t / 2 - 0.004)
    parts = [part("leaf", a, b, f0, f1, 0.012, h - fr - 0.003, leaf_mat)]
    hx, d = (a + 0.06, 1) if end else (b - 0.06, -1)
    for y, s in ((f1, side), (f0, -side)):
        parts.append(part("rose", hx - 0.025, hx + 0.025, y, y + s * 0.008, 0.975, 1.025, metal))
        parts.append(part("neck", hx - 0.009, hx + 0.009, y, y + s * 0.05, 0.991, 1.009, metal))
        parts.append(part("lever", hx - d * 0.009, hx + d * 0.125, y + s * 0.038, y + s * 0.052, 0.991, 1.009, metal))
    pivot = bpy.data.objects.new("Leaf_" + str(o.get("note", w.name)).replace(" ", "_"), None)
    coll("Joinery").objects.link(pivot)
    pivot.empty_display_size = 0.1
    pivot.location = w.local_to_world(off + (b if end else a), t / 2 + f1, 0)
    pivot["swing"] = (-1 if end else 1) * side
    bpy.context.view_layer.update()
    inv = pivot.matrix_world.inverted()
    for p in parts:
        p.parent = pivot
        p.matrix_parent_inverse = inv
    return pivot


# ----------------------------------------------------------------------------- build
def rect_points(r):
    return [(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])]


def build(spec, backend="auto", keep_collections=()):
    """Clear the scene and build the house. Returns a short summary. "auto" = Home Builder walls if it is there and works."""
    if backend == "auto" and hb_available():
        try:
            return _build(spec, "hb", keep_collections)
        except (AttributeError, KeyError, ImportError, RuntimeError, TypeError) as e:
            print(f"WALLS Home Builder 5 failed ({type(e).__name__}: {e}); using the built-in walls instead")
        return _build(spec, "mesh", keep_collections)
    return _build(spec, backend, keep_collections)


class Materials(dict):
    """Materials by name, with a helpful message for a wrong name."""

    def __missing__(self, name):
        raise ValueError(f"There is no material called {name}. There are: {', '.join(sorted(self))}")


def _build(spec, backend, keep_collections):
    M = Materials()
    clear_scene(keep_collections=keep_collections)
    default_materials()
    if spec.get("materials", "procedural") == "procedural":
        import materials

        importlib.reload(materials)
        materials.apply_procedural()
    for k in bpy.data.materials:
        M[k.name] = k
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.length_unit = "METRIC", "METERS"
    H = spec.get("wall_height", 3.0)
    ext = spec["exterior"]
    pts = [tuple(p) for p in ext["points"]]
    if signed_area(pts) < 0:
        raise ValueError(
            "exterior.points must run counter-clockwise, or the wall numbers of the openings will be wrong"
        )
    t_ext = ext.get("thickness", 0.25)

    be = make_backend(backend, M["Plaster"])
    chains = []

    # exterior loop — baseline on the outer face, thickness inward (CCW polygon => +Y local is inside)
    chain, prev, inner_pts = [], None, offset_polygon(pts, -t_ext)
    for i in range(len(pts)):
        a, b = Vector(pts[i]), Vector(pts[(i + 1) % len(pts)])
        d = b - a
        w = be.make(
            f"Wall_ext_{i}",
            a,
            math.atan2(d.y, d.x),
            d.length,
            t_ext,
            H,
            **(
                {"prev": prev, "outside": M.get(ext.get("outside_material", "Plaster"))}
                if be.name == "hb"
                else {"inner": (inner_pts[i], inner_pts[(i + 1) % len(pts)])}
            ),
        )
        chain.append(w)
        prev = w
    if be.name == "hb":
        chain[-1].hb.obj_x.home_builder.connected_object = chain[0].obj
    chains.append(chain)
    ext_walls = chain

    # interior walls: spec gives centrelines; shift baseline by -t/2 along the left normal
    int_walls = []
    for i, seg in enumerate(spec.get("interior", [])):
        a, b = Vector(seg["from"]), Vector(seg["to"])
        t = seg.get("thickness", 0.12)
        d = b - a
        ang = math.atan2(d.y, d.x)
        nrm = Vector((-math.sin(ang), math.cos(ang)))
        w = be.make(f"Wall_int_{i}", a - nrm * (t / 2), ang, d.length, t, seg.get("height", H))
        w.spec = seg
        int_walls.append(w)
        chains.append([w])

    # openings
    coll("Joinery")
    ops = [(ext_walls[o["wall"]], o) for o in spec.get("exterior_openings", [])]
    ops += [(w, o) for w in int_walls for o in w.spec.get("openings", [])]
    for w, o in ops:
        kind = o.get("type", "window")
        sill = o.get("sill", 0.0 if kind != "window" else 0.9)
        be.opening(w, o["offset"], o["width"], sill, o["height"], "door" if kind in ("door", "opening") else "window")
        w.openings.append(o)
        if o.get("folding"):
            fill_folding(w, o["offset"], o["width"], o["height"], M, o.get("panels", 4))
        elif kind == "window" or kind == "slider":
            fill_window(w, o["offset"], o["width"], sill, o["height"], M, o.get("panels"))
        elif kind == "door":
            fill_door(w, o, M)
    be.finish(chains)
    face_materials = facemat_modifier if be.name == "hb" else paint_mesh_wall
    outer = M[ext.get("outside_material", "Plaster")]
    inside = M[ext.get("inside_material", "Plaster")]
    per_wall = ext.get("wall_materials", {})  # {"<edge index>": material} overrides outside_material
    for i, w in enumerate(ext_walls):
        face_materials(w.obj, M[per_wall[str(i)]] if str(i) in per_wall else outer, inside)
    for w in int_walls:
        wm = M[w.spec["material"]] if w.spec.get("material") else inside
        face_materials(w.obj, wm, wm)

    cladding(spec, ext_walls, M)

    # slabs and roof
    polygon_slab("Slab", offset_polygon(pts, 0.25), -0.3, 0.3, M["Concrete"])
    polygon_slab("FloorFinish", offset_polygon(pts, -t_ext), 0.0, 0.01, M[spec.get("floor_material", "FloorLight")])
    roof = spec.get("roof", {"type": "flat", "overhang": 0.45, "parapet": 0.5})
    if roof.get("type", "flat") == "flat":
        ov = roof.get("overhang", 0.45)
        polygon_slab("RoofSlab", offset_polygon(pts, ov), H, 0.3, M[roof.get("soffit_material", "Concrete")], "Roof")
        polygon_slab(
            "RoofFascia",
            offset_polygon(pts, ov + 0.01),
            H + 0.02,
            0.26,
            M[roof.get("fascia_material", "Charcoal")],
            "Roof",
        )
        polygon_slab("RoofDeck", offset_polygon(pts, ov - 0.25), H + 0.3, 0.04, M["Charcoal"], "Roof")
        ph = roof.get("parapet", 0.5)
        if ph:
            par = polygon_slab(
                "Parapet", offset_polygon(pts, ov), H + 0.3, ph, M[roof.get("parapet_material", "Plaster")], "Roof"
            )
            inner = polygon_slab("Parapet_cut", offset_polygon(pts, ov - 0.25), H + 0.2, ph + 0.4, None, "Tmp")
            cut(par, [inner])
            if roof.get("cap_material"):  # thin dark coping on top of the light parapet
                cap = polygon_slab(
                    "ParapetCap", offset_polygon(pts, ov + 0.03), H + 0.3 + ph, 0.05, M[roof["cap_material"]], "Roof"
                )
                cut(cap, [polygon_slab("Cap_cut", offset_polygon(pts, ov - 0.28), H + 0.2 + ph, 0.3, None, "Tmp")])

    # interior ceiling (white underside) lives with the roof so roof-off views stay open
    polygon_slab(
        "Ceiling", offset_polygon(pts, -t_ext + 0.01), H - 0.03, 0.03, M[spec.get("ceiling_material", "White")], "Roof"
    )

    # site, furniture, labels
    for s in spec.get("site", []):
        box(
            s["name"],
            s["center"],
            s["dims"],
            M[s.get("material", "Concrete")],
            s.get("collection", "Site"),
            math.radians(s.get("rot", 0)),
        )
        if s.get("planks"):
            n = int(s["dims"][1] // 0.215)
            y0 = s["center"][1] - s["dims"][1] / 2 + 0.105
            for k in range(n):
                box(
                    f"{s['name']}_plank{k}",
                    (s["center"][0], y0 + k * 0.215, s["center"][2] + s["dims"][2] / 2 + 0.015),
                    (s["dims"][0] - 0.1, 0.19, 0.03),
                    M["WoodDeck"],
                    "Site",
                )
    import furniture

    importlib.reload(furniture)
    for f in spec.get("furniture", []):
        furniture.place(f, M)
    labels = spec.get("labels") or [
        {"text": r["name"].upper(), "at": [(r["rect"][0] + r["rect"][2]) / 2, (r["rect"][1] + r["rect"][3]) / 2]}
        for r in spec.get("rooms", [])
    ]
    for lb in labels:
        label(lb["text"], lb["at"][0], lb["at"][1], lb.get("size", 0.35), M["Label"])
        if spec.get("room_lights"):
            ld = bpy.data.lights.new(f"Lamp_{lb['text']}", "POINT")
            ld.energy, ld.shadow_soft_size = spec["room_lights"].get("watts", 120), 0.3
            lo = bpy.data.objects.new(f"Lamp_{lb['text']}", ld)
            lo.location = (lb["at"][0], lb["at"][1], H - 0.2)
            coll("Lights").objects.link(lo)
    for c in list(bpy.data.collections):
        if c.name == "Tmp":
            bpy.data.collections.remove(c)

    # ground, light, cameras
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    span = max(max(xs) - min(xs), max(ys) - min(ys))
    box("Ground", (cx, cy, -0.32), (80, 80, 0.04), M["Ground"], "Site")
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy, sun.angle = 3.5, math.radians(1.5)
    so = bpy.data.objects.new("Sun", sun)
    so.rotation_euler = (math.radians(45), math.radians(15), math.radians(-40))
    coll("Site").objects.link(so)
    import materials

    materials.sky_world(sc)
    cams = spec.get("cameras") or {
        "aerial": {
            "loc": [cx - span * 0.6, cy - span * 1.0, span * 1.05],
            "target": [cx - 0.5, cy - 0.3, 0],
            "lens": 38,
        },
        "exterior": {"loc": [cx - span * 1.25, cy - span * 1.0, 2.4], "target": [cx, cy, 1.4], "lens": 32},
        "plan": {"ortho": True, "loc": [cx, cy, 40], "target": [cx, cy, 0], "scale": span + 4},
    }
    for name, c in cams.items():
        camera(name, c)
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            sc.render.engine = eng
            break
        except Exception:
            pass
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.exposure = 0.0
    except Exception:
        pass
    sc["housekit"] = spec.get("name", "house")
    return {"backend": be.name, "walls": len(ext_walls) + len(int_walls), "objects": len(bpy.data.objects)}


def label(text, x, y, size, material):
    c = bpy.data.curves.new(f"lbl_{text}", "FONT")
    c.body, c.size, c.align_x, c.align_y = text, size, "CENTER", "CENTER"
    ob = bpy.data.objects.new(f"Label_{text}", c)
    ob.location = (x, y, 0.02)
    coll("Labels").objects.link(ob)
    ob.data.materials.append(material)
    return ob


def camera(name, c):
    cd = bpy.data.cameras.new(f"Cam_{name}")
    if c.get("ortho"):
        cd.type, cd.ortho_scale = "ORTHO", c.get("scale", 20)
    else:
        cd.lens = c.get("lens", 35)
    co = bpy.data.objects.new(f"Cam_{name}", cd)
    co.location = c["loc"]
    coll("Site").objects.link(co)
    tgt = bpy.data.objects.new(f"Cam_{name}_target", None)
    tgt.location = c["target"]
    tgt.empty_display_size = 0.2
    coll("Site").objects.link(tgt)
    tc = co.constraints.new("TRACK_TO")
    tc.target, tc.track_axis, tc.up_axis = tgt, "TRACK_NEGATIVE_Z", "UP_Y"
    return co


def set_roof(visible):
    lc = bpy.context.view_layer.layer_collection.children.get("Roof")
    if lc:
        lc.exclude = not visible


def view_look(eye, target, lens=28, ortho=False, ortho_scale=None):
    """Aim the viewport through a helper camera (Cam_view) from eye at target. Verification only; no rendering."""
    cd = bpy.data.cameras.get("Cam_view") or bpy.data.cameras.new("Cam_view")
    cd.type = "ORTHO" if ortho else "PERSP"
    cd.lens = lens
    if ortho and ortho_scale:
        cd.ortho_scale = ortho_scale
    cd.clip_end = 500
    co = bpy.data.objects.get("Cam_view")
    if co is None:
        co = bpy.data.objects.new("Cam_view", cd)
        coll("Site").objects.link(co)
    tgt = bpy.data.objects.get("Cam_view_target")
    if tgt is None:
        tgt = bpy.data.objects.new("Cam_view_target", None)
        coll("Site").objects.link(tgt)
    co.location, tgt.location = eye, target
    if not co.constraints:
        tc = co.constraints.new("TRACK_TO")
        tc.target, tc.track_axis, tc.up_axis = tgt, "TRACK_NEGATIVE_Z", "UP_Y"
    bpy.context.scene.camera = co
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                sp = area.spaces.active
                sp.region_3d.view_perspective = "CAMERA"
                sp.region_3d.view_camera_zoom = 160
                area.tag_redraw()
    bpy.context.view_layer.update()
    return co


def facemat_modifier(ob, outer, inner, name="housekit_facemat"):
    """Append a geometry-nodes modifier that assigns `outer` to faces whose local normal points -Y (the wall's
    baseline / exterior face) and `inner` everywhere else. Home Builder's own material inputs are ignored on 5.2."""
    ng = bpy.data.node_groups.get(name)
    if ng is None:
        ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
        ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        ng.interface.new_socket("Outer", in_out="INPUT", socket_type="NodeSocketMaterial")
        ng.interface.new_socket("Inner", in_out="INPUT", socket_type="NodeSocketMaterial")
        n_in, n_out = ng.nodes.new("NodeGroupInput"), ng.nodes.new("NodeGroupOutput")
        nrm = ng.nodes.new("GeometryNodeInputNormal")
        sep = ng.nodes.new("ShaderNodeSeparateXYZ")
        cmp = ng.nodes.new("FunctionNodeCompare")
        cmp.data_type, cmp.operation = "FLOAT", "LESS_THAN"
        cmp.inputs[1].default_value = -0.5
        set_in = ng.nodes.new("GeometryNodeSetMaterial")
        set_out = ng.nodes.new("GeometryNodeSetMaterial")
        L = ng.links.new
        L(n_in.outputs["Geometry"], set_in.inputs["Geometry"])
        L(n_in.outputs["Inner"], set_in.inputs["Material"])
        L(set_in.outputs["Geometry"], set_out.inputs["Geometry"])
        L(nrm.outputs["Normal"], sep.inputs["Vector"])
        L(sep.outputs["Y"], cmp.inputs[0])
        L(cmp.outputs["Result"], set_out.inputs["Selection"])
        L(n_in.outputs["Outer"], set_out.inputs["Material"])
        L(set_out.outputs["Geometry"], n_out.inputs["Geometry"])
    mod = ob.modifiers.new(name, "NODES")
    mod.node_group = ng
    ids = {
        it.name: it.identifier for it in ng.interface.items_tree if it.item_type == "SOCKET" and it.in_out == "INPUT"
    }
    for key, m in (("Outer", outer), ("Inner", inner)):
        if hasattr(mod, "properties") and hasattr(mod.properties, "inputs"):  # Blender 5.2 and newer
            getattr(mod.properties.inputs, ids[key]).value = m
        else:
            mod[ids[key]] = m
    return mod


def cladding(spec, ext_walls, M):
    """spec['cladding']: [{wall, from, to, material, thickness, height}] — a thin panel on the OUTER face of an
    exterior wall between offsets from..to, with that wall's openings cut out of it."""
    for k, c in enumerate(spec.get("cladding", [])):
        w = ext_walls[c["wall"]]
        a, b = c.get("from", 0.0), c.get("to", w.length)
        th, hgt = c.get("thickness", 0.04), c.get("height", w.h)
        mid = w.local_to_world((a + b) / 2, -th / 2, hgt / 2)
        panel = box(f"Clad_{k}", mid, (b - a, th, hgt), M[c.get("material", "Stone")], "House", w.angle)
        cutters = []
        for o in w.openings:
            if o["offset"] + o["width"] <= a or o["offset"] >= b:
                continue
            sill = o.get("sill", 0.9 if o.get("type", "window") == "window" else 0.0)
            cc = w.local_to_world(o["offset"] + o["width"] / 2, -th / 2, sill + o["height"] / 2)
            cutters.append(box("cc", cc, (o["width"], th + 0.2, o["height"]), None, "Tmp", w.angle))
        if cutters:
            cut(panel, cutters)

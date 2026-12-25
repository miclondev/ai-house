"""interior.py: finishes and lights inside the house, from <project>/interior.json. Every section is optional.
Room names are the "name" values of "rooms" in house.json; window and door names are their "note"."""

import bpy
import math
from mathutils import Vector
import bk_assets as bk
import fittings as ft
import housekit as hk
import materials as mt
from fittings import box_between, light, mesh

WARM = (1.0, 0.72, 0.42)


def linear(h):
    """ "#E9DFCF" -> linear colour."""
    c = [int(h[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)


INTERIOR_MATS = {
    "WoodJoinery": lambda m: mt.wall_boards(m, (0.050, 0.021, 0.010), (0.125, 0.056, 0.027), 40.0, 0.0, 0.45),
    "StoneBeige": lambda m: mt.solid(m, (0.60, 0.52, 0.42), 0.35),
    "TileWall": lambda m: mt.brickwork(
        m, (0.60, 0.53, 0.44), (0.66, 0.59, 0.49), (0.40, 0.35, 0.29), 1.2, 0.6, 0.004, "wall", 0.35, 0.12, 0.10, 0.0
    ),
    "TileFloor": lambda m: mt.brickwork(
        m, (0.50, 0.44, 0.36), (0.55, 0.48, 0.40), (0.34, 0.30, 0.25), 0.6, 0.6, 0.004, "floor", 0.4, 0.12, 0.10, 0.0
    ),
    "LacquerCream": lambda m: mt.solid(m, (0.80, 0.72, 0.60), 0.45),
    "FabricCream": lambda m: mt.solid(m, (0.72, 0.64, 0.53), 0.95, 0, 0.15),
    "FabricClay": lambda m: mt.solid(m, (0.397, 0.122, 0.050), 0.95, 0, 0.15),
    "FabricOlive": lambda m: mt.solid(m, (0.147, 0.144, 0.073), 0.95, 0, 0.15),
}


def recolour(m, rgb):
    """Give a house material another colour and keep its kind of surface as far as possible."""
    if m.name in ("Plaster", "White", "WarmWhite") or m.name.startswith(("Wall", "Ceiling", "Clay", "Olive")):
        mt.plaster(m, rgb)
    elif m.name.startswith("Wood"):
        mt.wood(m, tuple(c * 0.7 for c in rgb), rgb, (14, 14, 0.9), 0.5)
    else:
        b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        mt.solid(m, rgb, b.inputs["Roughness"].default_value if b else 0.6)


def paint(roots, rules, M):
    """Swap materials on placed copies only: the shared source meshes stay as they were."""
    n = 0
    for o in [x for r in roots for x in [r] + list(r.children_recursive)]:
        for s in o.material_slots if o.type == "MESH" else []:
            for key, to in rules:
                if s.material and s.material.name.startswith(key):
                    if to not in M:  # listed only so a later, shorter key does not catch it
                        break
                    s.link = "OBJECT"
                    s.material = M[to]
                    n += 1
                    break
    return n


def cover(name, side, at, a, b, z0, z1, t, m, ops):
    """Tiles on one wall: side W/E/S/N of a room (wall face at `at`), from a to b, with every door and window left open."""
    ax = 1 if side in "WE" else 0
    sg = 1 if side in "WS" else -1
    holes = []
    for o in ops:
        c = o["center"]
        along = abs(math.cos(o["angle"])) > 0.5
        if (
            along == (ax == 0)
            and abs(c[1 - ax] - at) < 0.2
            and c[ax] + o["width"] / 2 > a
            and c[ax] - o["width"] / 2 < b
        ):
            e = 0.0 if o["type"] == "window" else 0.03
            holes.append(
                (c[ax] - o["width"] / 2 - e, c[ax] + o["width"] / 2 + e, o["sill"], o["sill"] + o["height"] + e)
            )
    cuts = sorted({a, b} | {min(max(v, a), b) for h in holes for v in h[:2]})
    k = 0
    for u, v in zip(cuts, cuts[1:]):
        zs = [(z0, z1)]
        for h in [h for h in holes if h[0] < (u + v) / 2 < h[1]]:
            zs = [p for q in zs for p in ((q[0], min(q[1], h[2])), (max(q[0], h[3]), q[1])) if p[1] - p[0] > 0.005]
        for p, q in zs:
            lo, hi = [0, 0, p], [0, 0, q]
            lo[ax], hi[ax] = u, v
            lo[1 - ax], hi[1 - ax] = sorted((at, at + sg * t))
            box_between(f"Tile_{name}_{side}{k}", lo, hi, m)
            k += 1


def placed(*prefixes):
    """Downloaded models standing in the house whose name starts with one of the prefixes."""
    c = bpy.data.collections.get("BK_Assets")
    names = tuple("BK_" + p for p in prefixes)
    return [o for o in c.objects if o.parent is None and o.name.startswith(names)] if c else []


def skirting(rooms, q, ops, M):
    """A board along every wall of every room, left open at the doors. Rooms are plain rectangles."""
    h, t, skip = q.get("h", 0.08), q.get("t", 0.012), set(q.get("skip", []))
    m = M[q.get("material", "LacquerCream")]
    for r in [r for r in rooms if r["name"] not in skip and r.get("inside", True)]:
        x0, y0, x1, y1 = r["rect"]
        for side, at, a, b in (("W", x0, y0, y1), ("E", x1, y0, y1), ("S", y0, x0, x1), ("N", y1, x0, x1)):
            if side in r.get("open_sides", ""):  # no wall there, for example between living room and kitchen
                continue
            ax, sg, gaps = (1 if side in "WE" else 0), (1 if side in "WS" else -1), []
            for o in ops:
                along = abs(math.cos(o["angle"])) > 0.5
                if along == (ax == 0) and abs(o["center"][1 - ax] - at) < 0.25 and o["sill"] < 0.1:
                    mid, half = o["center"][ax], o["width"] / 2 + 0.055
                    gaps.append((mid - half, mid + half))
            p = a
            for u, v in sorted(gaps) + [(b, b)]:
                if min(u, b) - p > 0.03:
                    lo, hi = [0, 0, 0], [0, 0, h]
                    lo[ax], hi[ax] = p, min(u, b)
                    lo[1 - ax], hi[1 - ax] = sorted((at, at + sg * t))
                    box_between("Skirt_" + r["name"], lo, hi, m)
                p = max(p, v)


def tiles(rooms, items, ops, M, H):
    by_name = {r["name"]: r for r in rooms}
    for q in items:
        r = by_name[q["room"]]
        x0, y0, x1, y1 = r["rect"]
        wall, floor = M[q.get("material", "TileWall")], M[q.get("floor_material", "TileFloor")]
        for side, at, a, b in (("W", x0, y0, y1), ("E", x1, y0, y1), ("S", y0, x0, x1), ("N", y1, x0, x1)):
            if side in q.get("sides", "NESW"):
                cover(r["name"], side, at, a, b, 0.0, min(q.get("height", H), H - 0.031), 0.01, wall, ops)
        if q.get("floor", True):
            box_between("TileFloor_" + r["name"], (x0, y0, 0.0), (x1, y1, 0.016), floor)


def ceiling_light(i, x, y, watts, M, H):
    """Small round downlight with a thin black ring, set in the ceiling."""
    z, n = H - 0.03, 40

    def ring(r, up):
        return [(x + r * math.cos(2 * math.pi * j / n), y + r * math.sin(2 * math.pi * j / n), up) for j in range(n)]

    quads = [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)]
    mesh(f"Spot{i}_ring", ring(0.045, z - 0.008) + ring(0.055, z - 0.008), quads, M["FixtureBlack"], "Interior")
    mesh(f"Spot{i}_edge", ring(0.055, z - 0.008) + ring(0.055, z), quads, M["FixtureBlack"], "Interior")
    glow = mesh(f"Spot{i}_glow", ring(0.045, z - 0.007), [tuple(range(n))[::-1]], M["LampGlow"], "Interior")
    glow.visible_shadow = False
    spot = light(f"Spot{i}", "SPOT", (x, y, z - 0.015), watts, 0.045, WARM, aim=(0, 0, -1), angle=135)
    spot.data.spot_blend = 1.0


def even_lights(rooms, watts_per_m2=4.0):
    """A simple first plan: one light for about every 6 square metres, spread evenly in each room."""
    out = []
    for r in [r for r in rooms if r.get("inside", True)]:
        x0, y0, x1, y1 = r["rect"]
        w, d = x1 - x0, y1 - y0
        nx, ny = max(1, round(w / 2.4)), max(1, round(d / 2.4))
        each = round(w * d * watts_per_m2 / (nx * ny), 1)
        out += [[x0 + (i + 0.5) * w / nx, y0 + (j + 0.5) * d / ny, each] for i in range(nx) for j in range(ny)]
    return out


def mirror(i, q, M):
    """at = middle of the mirror on the wall, face = direction the wall looks into the room, light in watts."""
    f = Vector((*q["face"], 0)).normalized()
    c = Vector(q["at"])
    w, h, a = q.get("w", 0.8), q.get("h", 1.0), math.atan2(f.y, f.x)
    hk.box(f"Mirror{i}_frame", c + f * 0.009, (0.018, w + 0.03, h + 0.03), M["FixtureBlack"], "Interior", a)
    hk.box(f"Mirror{i}", c + f * 0.020, (0.004, w, h), M["Mirror"], "Interior", a)
    if q.get("watts", 10):
        light(f"Mirror{i}", "POINT", c + f * 0.35 + Vector((0, 0, h / 2 + 0.2)), q.get("watts", 10), 0.15, WARM)


def slats(k, q, M):
    """Upright strips in front of a wall. lo / hi = the whole field; the strips stand along its longer side."""
    lo, hi, w, pitch = q["lo"], q["hi"], q.get("width", 0.04), q.get("pitch", 0.08)
    ax = 0 if hi[0] - lo[0] > hi[1] - lo[1] else 1
    p, n = lo[ax], 0
    while p + w <= hi[ax] + 0.001:
        a, b = list(lo), list(hi)
        a[ax], b[ax] = p, p + w
        box_between(f"Slat{k}_{n}", a, b, M[q.get("material", "WoodJoinery")])
        p += pitch
        n += 1


def frosted_windows(notes, ops):
    m = bpy.data.materials.get("GlassFrosted") or bpy.data.materials.new("GlassFrosted")
    m.use_nodes = True
    ft.frosted(m)
    for op in [o for o in ops if o.get("note") in notes]:
        near = bk.placeholders_near(op["center"], op["angle"], op["width"])
        for r in bpy.data.collections["BK_Assets"].objects if "BK_Assets" in bpy.data.collections else []:
            if r.parent is None and r.name.endswith("_" + op["note"]):
                near += [r] + list(r.children_recursive)
        for o in near:
            for s in o.material_slots:
                if s.material and "glass" in s.material.name.lower():
                    s.link = "OBJECT"
                    s.material = m


def build(spec, I):
    H, rooms, ops = spec.get("wall_height", 3.0), spec.get("rooms", []), bk.opening_transforms(spec)
    M = ft.material_table(INTERIOR_MATS)
    for name, colour in I.get("colours", {}).items():
        if name not in M:
            raise ValueError(f"interior.json colours: there is no material called {name}")
        recolour(M[name], linear(colour))
    painted = {"/".join(r["on"]): paint(placed(*r["on"]), r["swap"], M) for r in I.get("paint", [])}
    for q in I.get("boxes", []):  # fixed joinery, stone tops, rugs, headboards: anything that is a box
        o = box_between(q["name"], q["lo"], q["hi"], M[q.get("material", "WoodJoinery")])
        if q.get("soft"):
            b = o.modifiers.new("soft", "BEVEL")
            b.width, b.segments = q["soft"], 3
    for k, q in enumerate(I.get("slats", [])):
        slats(k, q, M)
    tiles(rooms, I.get("tiles", []), ops, M, H)
    if I.get("skirting") is not None:
        tiled = {q["room"] for q in I.get("tiles", [])}
        skirting([r for r in rooms if r["name"] not in tiled], I["skirting"], ops, M)
    for op in ops:
        if op.get("note") in I.get("curtains", []):
            ft.curtains(op["note"].replace(" ", ""), op, M, H - 0.07, clear=I.get("curtain_clear", {}).get(op["note"]))
    if I.get("frosted"):
        frosted_windows(I["frosted"], ops)
    for i, q in enumerate(I.get("mirrors", [])):
        mirror(i, q, M)
    spots = I.get("ceiling_lights", [])
    if spots == "auto":
        spots = even_lights(rooms, I.get("watts_per_m2", 4.0))
    if spots:  # they replace the plain working lights of the first build
        for o in [o for o in bpy.data.objects if o.name.startswith("Lamp_")]:
            bpy.data.objects.remove(o)
    for i, (x, y, w) in enumerate(spots):
        ceiling_light(i, x, y, w, M, H)
    for i, q in enumerate(I.get("wall_lamps", [])):
        ft.wall_lamp(i, q["at"], q["face"], M, q.get("watts", 8))
    for i, q in enumerate(I.get("pendants", [])):
        q = {"ceiling": H - 0.03, "watts": 25, **q}
        if q.get("style") == "lantern":
            ft.lantern(i, {"r": 0.22, "h": 0.4, **q}, M)
        else:
            ft.pendant(i, q["at"], q["ceiling"], M, q["watts"], q.get("r", 0.17), q.get("material", "FixtureBlack"))
    for q in I.get("strips", []):  # hidden light strip: at, size [length, width], watts, dir
        ft.strip("Strip" + q["name"], q["at"], q["size"], q["watts"], q.get("dir", [0, 0, -1]), M, q.get("glow"))
    bpy.context.view_layer.update()
    return {
        "painted": painted,
        "ceiling_lights": len(spots),
        "nothing_painted": [k for k, v in painted.items() if not v],
    }

"""fittings.py: lamps, lights, curtains and other small parts that landscape.py (outside) and interior.py (inside) share."""

import bmesh
import bpy
import math
from mathutils import Vector
import garden_parts as gp
import housekit as hk
import materials as mt

WARM = (1.0, 0.56, 0.24)

FITTING_MATS = {
    "FixtureBlack": lambda m: mt.solid(m, (0.012, 0.012, 0.012), 0.45, 0.3),
    "ShadeFabric": lambda m: mt.shade_fabric(m, (0.74, 0.64, 0.50)),
    "ShadeRib": lambda m: mt.solid(m, (0.16, 0.10, 0.055), 0.8),
    "Curtain": lambda m: mt.solid(m, (0.52, 0.50, 0.47), 0.95),
    "Mirror": lambda m: mt.solid(m, (0.9, 0.9, 0.9), 0.02, 1.0),
}


def _mat(name, fn):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    fn(m)
    return m


def material_table(extra=None, glow=5):
    """{name: material} with the house materials, the fitting materials and `extra` recipes, all of them present."""
    have = {m.name for m in bpy.data.materials}
    hk.default_materials()
    for n, fn in mt.RECIPES.items():
        if n not in have and n in bpy.data.materials:
            fn(bpy.data.materials[n])
    for n, fn in {**FITTING_MATS, **(extra or {})}.items():
        _mat(n, fn)
    _mat("LampGlow", lambda m: mt.emitter(m, (1.0, 0.50, 0.17), glow))
    return hk.Materials({m.name: m for m in bpy.data.materials})


def box_at(name, r, z0, z1, m, c="Garden"):
    x0, y0, x1, y1 = r
    return hk.box(name, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), m, c)


def light(name, kind, loc, watts, size=0.05, color=WARM, aim=None, angle=100):
    d = bpy.data.lights.new(name, kind)
    d.energy, d.color, d.shadow_soft_size = watts, color, size
    if kind == "SPOT":
        d.spot_size, d.spot_blend = math.radians(angle), 0.6
    o = bpy.data.objects.new(name, d)
    o.location = loc
    if aim is not None:
        o.rotation_euler = Vector(aim).to_track_quat("-Z", "Y").to_euler()
    hk.coll("Lights").objects.link(o)
    return o


def mesh(name, verts, faces, m, c, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.materials.append(m)
    if smooth:
        me.shade_smooth()
    o = bpy.data.objects.new(name, me)
    hk.coll(c).objects.link(o)
    return o


def wall_light(k, at, facing, M, watts):
    x, y, z = at
    a = math.radians({"E": 0, "N": 90, "W": 180, "S": 270}[facing])
    dx, dy = math.cos(a), math.sin(a)
    P = lambda out, zz: (x + dx * out, y + dy * out, zz)
    for n, out, zz, dim, m in (
        ("plate", 0.01, z, (0.02, 0.11, 0.30), "FixtureBlack"),
        ("glow", 0.075, z, (0.075, 0.075, 0.20), "LampGlow"),
        ("top", 0.07, z + 0.115, (0.12, 0.12, 0.03), "FixtureBlack"),
        ("bot", 0.07, z - 0.115, (0.12, 0.12, 0.03), "FixtureBlack"),
    ):
        hk.box(f"WallLight{k}_{n}", P(out, zz), dim, M[m], "Fittings", a)
    light(f"WallLight{k}", "POINT", P(0.22, z), watts, 0.06)


def downlight(k, at, M, watts):
    x, y, z = at
    box_at(f"Down{k}", (x - 0.06, y - 0.06, x + 0.06, y + 0.06), z - 0.015, z - 0.002, M["LampGlow"], "Fittings")
    light(f"Down{k}", "SPOT", (x, y, z - 0.03), watts, 0.05, aim=(0, 0, -1), angle=125)


def lantern(k, p, M):
    """Hanging ribbed fabric lantern; `at` is its lowest point."""
    x, y, z = p["at"]
    r, h, n, rings, V = p["r"], p["h"], 96, 25, []
    top = z + h
    for i in range(rings):
        q = -0.94 + 1.88 * i / (rings - 1)
        rr = r * math.sqrt(1 - q * q)  # open a little at top and bottom
        for j in range(n):
            b = 2 * math.pi * j / n
            e = rr * (0.965 + 0.035 * abs(math.sin(b * 12)) ** 0.5)
            V.append((x + e * math.cos(b), y + e * math.sin(b), z + h / 2 + q / 0.94 * h / 2))
    o = mesh(
        f"Lantern{k}",
        V,
        [
            (i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)
            for i in range(rings - 1)
            for j in range(n)
        ],
        M["ShadeFabric"],
        "Fittings",
        True,
    )
    o.visible_shadow = False
    B = [
        (
            x + (r + 0.003) * math.cos(2 * math.pi * j / 64),
            y + (r + 0.003) * math.sin(2 * math.pi * j / 64),
            z + h / 2 + s,
        )
        for s in (-0.006, 0.006)
        for j in range(64)
    ]
    mesh(
        f"Lantern{k}_band",
        B,
        [(j, (j + 1) % 64, 64 + (j + 1) % 64, 64 + j) for j in range(64)],
        M["FixtureBlack"],
        "Fittings",
        True,
    )
    V, F = [], []  # thin upright ribs over the cloth
    for j in range(20):
        b = 2 * math.pi * j / 20
        tx, ty = -math.sin(b) * 0.0013, math.cos(b) * 0.0013
        s0 = len(V)
        for i in range(rings):
            q = -0.94 + 1.88 * i / (rings - 1)
            e = r * math.sqrt(1 - q * q) + 0.0012
            V += [
                (x + e * math.cos(b) + s * tx, y + e * math.sin(b) + s * ty, z + h / 2 + q / 0.94 * h / 2)
                for s in (-1, 1)
            ]
        F += [(s0 + 2 * i, s0 + 2 * i + 1, s0 + 2 * i + 3, s0 + 2 * i + 2) for i in range(rings - 1)]
    mesh(f"Lantern{k}_ribs", V, F, M["ShadeRib"], "Fittings", True).visible_shadow = False
    for nm, a, b, w in (
        ("cable", top, p["ceiling"], 0.003),
        ("cap", top - 0.012, top + 0.012, 0.035),
        ("rose", p["ceiling"] - 0.025, p["ceiling"], 0.05),
    ):
        gp.prism(
            f"Lantern{k}_{nm}",
            [(x + w * math.cos(math.pi * j / 12), y + w * math.sin(math.pi * j / 12)) for j in range(24)],
            a,
            b,
            M["FixtureBlack"],
            "Fittings",
        )
    light(f"Lantern{k}", "POINT", (x, y, z + h / 2), p["watts"], 0.05)


def pendant(k, at, ceiling, M, watts, r=0.17, mat="FixtureBlack"):
    x, y, z = at
    n, rings, V, F = 24, 7, [], []
    for i in range(rings):
        t = i / (rings - 1) * math.pi / 2
        for j in range(n):
            b = 2 * math.pi * j / n
            rr = max(r * math.sin(t), 0.012)
            V.append((x + rr * math.cos(b), y + rr * math.sin(b), z + r * 0.75 * math.cos(t)))
    for i in range(rings - 1):
        for j in range(n):
            F.append((i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j))
    mesh(f"Pendant{k}", V, F, M[mat], "Fittings", True)
    box_at(
        f"Pendant{k}_cord",
        (x - 0.004, y - 0.004, x + 0.004, y + 0.004),
        z + r * 0.74,
        ceiling,
        M["FixtureBlack"],
        "Fittings",
    )
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=0.05)
    me = bpy.data.meshes.new("bulb")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(M["LampGlow"])
    o = bpy.data.objects.new(f"Pendant{k}_bulb", me)
    o.location = (x, y, z + 0.05)
    hk.coll("Fittings").objects.link(o)
    light(f"Pendant{k}", "POINT", (x, y, z - 0.06), watts, 0.06)


def curtains(k, op, M, top, cover=0.24, floor=0.03, clear=None):
    """Pleated panel each side of a window, just inside the wall, with a slim black rail. clear: metres the panels stack beyond the glass, to keep a view open."""
    a = op["angle"]
    d, n = Vector((math.cos(a), math.sin(a))), Vector((-math.sin(a), math.cos(a)))
    c = Vector(op["center"]) + n * (op["wall_t"] / 2 + 0.062)
    w = op["width"] + (2 * clear if clear else 0.54)
    cover = (clear + 0.08) / w if clear else cover
    for s, (u0, u1) in enumerate(((-w / 2, -w / 2 + w * cover), (w / 2 - w * cover, w / 2))):
        N = 60
        V = []
        for i in range(N + 1):
            u = u0 + (u1 - u0) * i / N
            p = c + d * u + n * (0.032 * math.sin((u - u0) * 2 * math.pi / 0.095))
            V += [(p.x, p.y, floor), (p.x, p.y, top)]
        mesh(
            f"Curtain{k}_{s}",
            V,
            [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(N)],
            M["Curtain"],
            "Fittings",
            True,
        )
    hk.box(f"Curtain{k}_rail", (c.x, c.y, top + 0.01), (w + 0.1, 0.02, 0.02), M["FixtureBlack"], "Fittings", a)


def box_between(name, lo, hi, m, c="Interior"):
    return hk.box(name, [(a + b) / 2 for a, b in zip(lo, hi)], [abs(b - a) for a, b in zip(lo, hi)], m, c)


def wall_lamp(k, at, face, M, watts, h=0.22, r=0.055):
    """Small linen cylinder on a black plate. face = direction the wall looks into the room."""
    f = Vector((*face, 0))
    p = Vector(at) + f * 0.10
    ring = lambda rr, seg=32: [
        (p.x + rr * math.cos(2 * math.pi * j / seg), p.y + rr * math.sin(2 * math.pi * j / seg)) for j in range(seg)
    ]
    s = Vector((-f.y, f.x, 0))
    pt = lambda u, v, z: Vector(at) + s * u + f * v + Vector((0, 0, z))
    a, b = pt(-0.03, 0, -0.08), pt(0.03, 0.014, 0.08)
    box_between(f"WallLamp{k}_plate", a, b, M["FixtureBlack"])
    a, b = pt(-0.006, 0.01, -0.006), pt(0.006, 0.10, 0.006)
    box_between(f"WallLamp{k}_arm", a, b, M["FixtureBlack"])
    V = [(*q, p.z + z) for z in (-h / 2, h / 2) for q in ring(r)]
    o = mesh(
        f"WallLamp{k}_shade",
        V,
        [(j, (j + 1) % 32, 32 + (j + 1) % 32, 32 + j) for j in range(32)],
        M["ShadeFabric"],
        "Fittings",
        True,
    )
    o.visible_shadow = False
    for z in (-h / 2, h / 2 - 0.006):
        V = [(*q, p.z + z + e) for e in (0, 0.006) for q in ring(r + 0.002)]
        mesh(
            f"WallLamp{k}_rim",
            V,
            [(j, (j + 1) % 32, 32 + (j + 1) % 32, 32 + j) for j in range(32)],
            M["FixtureBlack"],
            "Fittings",
            True,
        )
    light(f"WallLamp{k}", "POINT", p, watts, 0.03)


def strip(name, at, size, watts, down, M, glow=None):
    """Hidden LED strip: the light it gives, and with glow a slim bright bar as well. glow = True (a bar of the strip's own
    size) or [lowest corner, highest corner]."""
    l = light(name, "AREA", at, watts, 0.1)
    l.data.shape = "RECTANGLE"
    l.data.size, l.data.size_y = size
    if abs(Vector(down).normalized().z) < 0.999:
        l.rotation_euler = Vector(down).to_track_quat("-Z", "Y").to_euler()
    else:
        l.rotation_euler = (math.pi if down[2] > 0 else 0, 0, 0)
    if glow is True:
        x, y = size[0] / 2, size[1] / 2
        glow = [(at[0] - x, at[1] - y, at[2]), (at[0] + x, at[1] + y, at[2] + 0.01)]
    if glow:
        box_between(name + "_led", *glow, M["LampGlow"]).visible_shadow = False


def frosted(m):
    """Milky pane: daylight comes in, nobody sees through."""
    t = m.node_tree
    t.nodes.clear()
    N = lambda k: t.nodes.new("ShaderNode" + k)
    o, mx, a, b, g, mg = (
        N("OutputMaterial"),
        N("MixShader"),
        N("BsdfTranslucent"),
        N("BsdfTransparent"),
        N("BsdfPrincipled"),
        N("MixShader"),
    )
    a.inputs[0].default_value = (0.93, 0.95, 0.94, 1)
    b.inputs[0].default_value = (0.80, 0.83, 0.82, 1)
    g.inputs["Base Color"].default_value = (0.80, 0.84, 0.82, 1)
    g.inputs["Roughness"].default_value = 0.35
    lp = N("LightPath")
    mg.inputs[0].default_value = 0.25
    t.links.new(a.outputs[0], mg.inputs[1])
    t.links.new(g.outputs[0], mg.inputs[2])
    t.links.new(lp.outputs["Is Shadow Ray"], mx.inputs[0])
    t.links.new(mg.outputs[0], mx.inputs[1])
    t.links.new(b.outputs[0], mx.inputs[2])
    t.links.new(mx.outputs[0], o.inputs[0])


def disc(name, c, r, n0, n1, m, seg=96):
    """Round plate on a wall that faces north: centre c, from y n0 to n1."""
    V = [
        (c[0] + r * math.cos(2 * math.pi * j / seg), y, c[2] + r * math.sin(2 * math.pi * j / seg))
        for y in (n0, n1)
        for j in range(seg)
    ]
    o = mesh(
        name,
        V,
        [tuple(range(seg)), tuple(range(2 * seg - 1, seg - 1, -1))]
        + [(j, seg + j, seg + (j + 1) % seg, (j + 1) % seg) for j in range(seg)],
        m,
        "Fittings",
    )
    return o

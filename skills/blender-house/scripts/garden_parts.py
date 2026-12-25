"""garden_parts.py — procedural garden geometry: smooth curves, pebble ribbons, stepping walks, clipped balls, agaves, grasses,
boulders and a fire-pit lounge. Used by landscape.py; no downloads."""

import bpy, math, random
from mathutils import Vector, noise
import housekit as hk


def mesh(name, V, F, m, c="Garden", smooth=False, idx=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(V, [], F)
    for x in (m if isinstance(m, (list, tuple)) else [m]):
        me.materials.append(x)
    if idx:
        me.polygons.foreach_set("material_index", idx)
    if smooth:
        me.shade_smooth()
    me.update()
    o = bpy.data.objects.new(name, me)
    hk.coll(c).objects.link(o)
    return o


def curve(pts, step=0.1):
    """Catmull-Rom through pts, resampled evenly. Returns [(x, y, tangent angle, distance)]."""
    P = [Vector(p) for p in pts]
    P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]
    raw = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1 : i + 3]
        for k in range(40):
            t = k / 40
            raw.append(
                0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3)
            )
    raw.append(P[-2])
    out, s, nxt = [], 0.0, 0.0
    for a, b in zip(raw, raw[1:]):
        L = (b - a).length
        while L > 0 and nxt <= s + L:
            p = a + (b - a) * ((nxt - s) / L)
            out.append((p.x, p.y, math.atan2(b.y - a.y, b.x - a.x), nxt))
            nxt += step
        s += L
    return out


def side(p, off):
    return (p[0] - math.sin(p[2]) * off, p[1] + math.cos(p[2]) * off)


def ribbon_outline(c, w0, w1, waves=2.5):
    """Closed outline around a curve; the width swells between w0 and w1 and the ends are rounded."""
    n = c[-1][3]
    L, R = [], []
    for p in c:
        t = p[3] / n
        w = (w0 + (w1 - w0) * (0.5 - 0.5 * math.cos(t * waves * 2 * math.pi))) / 2
        e = min(p[3], n - p[3])
        w *= math.sqrt(max(1 - max(1 - e / 0.8, 0) ** 2, 0.0004))
        L.append(side(p, w))
        R.append(side(p, -w))
    return L + R[::-1]


def blob(cx, cy, rx, ry, seed=0, n=72, wob=0.13):
    r = random.Random(seed)
    a1, a2 = r.uniform(0, 6), r.uniform(0, 6)
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        k = 1 + wob * math.sin(2 * a + a1) + wob * 0.6 * math.sin(3 * a + a2)
        out.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
    return out


def arc_outline(cx, cy, r0, r1, a0, a1, n=48):
    A = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    return [(cx + r1 * math.cos(a), cy + r1 * math.sin(a)) for a in A] + [
        (cx + r0 * math.cos(a), cy + r0 * math.sin(a)) for a in A[::-1]
    ]


def prism(name, pts, z0, z1, m, c="Garden"):
    n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    pts = pts if area > 0 else pts[::-1]
    V = [(x, y, z0) for x, y in pts] + [(x, y, z1) for x, y in pts]
    return mesh(name, V, [tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], m, c)


def edging(name, pts, z0, z1, m, w=0.03, c="Garden"):
    """Thin upstand all round an outline (steel edge / light strip)."""
    n, V, F = len(pts), [], []
    for i in range(n):
        a, b = Vector(pts[i - 1]), Vector(pts[(i + 1) % n])
        d = b - a
        d = d.normalized() if d.length > 1e-9 else Vector((1, 0))
        q = Vector((d.y, -d.x)) * w / 2
        p = Vector(pts[i])
        V += [(*(p + q), z0), (*(p + q), z1), (*(p - q), z1), (*(p - q), z0)]
    for i in range(n):
        j = (i + 1) % n
        F += [(4 * i + k, 4 * j + k, 4 * j + (k + 1) % 4, 4 * i + (k + 1) % 4) for k in range(3)]
    return mesh(name, V, F, m, c)


def clipped_ball(M, r=0.5, leaves=1500):
    rng = random.Random(3)
    V, F, I = [], [], []
    n, k = 20, 11
    for i in range(k):
        for j in range(n):
            t, b = math.pi * i / (k - 1), 2 * math.pi * j / n
            V.append(
                (
                    r * 0.93 * math.sin(t) * math.cos(b),
                    r * 0.93 * math.sin(t) * math.sin(b),
                    r * 0.9 + r * 0.93 * math.cos(t),
                )
            )
    for i in range(k - 1):
        for j in range(n):
            F.append((i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n))
            I.append(0)
    for _ in range(leaves):
        d = Vector([rng.gauss(0, 1) for _ in range(3)]).normalized()
        if d.z < -0.85:
            continue
        p = d * r * rng.uniform(0.93, 1.03)
        u = d.cross(Vector([rng.gauss(0, 1) for _ in range(3)])).normalized()
        w = (d.cross(u) + d * rng.uniform(-0.2, 0.9)).normalized()
        s = rng.uniform(0.026, 0.044)
        i = len(V)
        V += [
            tuple(p + q + Vector((0, 0, r * 0.9)))
            for q in (-u * s * 0.5, w * s * 0.2 + u * s * 0.55, w * s * 1.7, w * s * 0.9 - u * s * 0.6)
        ]
        F.append((i, i + 1, i + 2, i + 3))
        I.append(1)
    return mesh("Src_ball", V, F, [M["LeafDark"], M["LeafBall"]], "GardenSources", False, I)


def agave(M, r=0.5, n=34):
    rng = random.Random(9)
    V, F = [], []
    for k in range(n):
        a = k * 2.39996
        f = k / n
        el = math.radians(12 + 68 * f)
        L = r * (1.05 - 0.45 * f) * rng.uniform(0.92, 1.06)
        w = r * 0.15 * (1 - 0.35 * f)
        i0 = len(V)
        S = 6
        for s in range(S + 1):
            t = s / S
            e = el - math.radians(16) * t
            q = L * t
            W = w * (1 - t**2.2) * (0.6 + 1.2 * t if t < 0.4 else 1.08) + 0.002
            x, z = q * math.cos(e) + 0.02, q * math.sin(e) + 0.05
            for u, dz in ((-W, 0.32 * W), (0, 0), (W, 0.32 * W)):
                V.append((x * math.cos(a) - u * math.sin(a), x * math.sin(a) + u * math.cos(a), z + dz))
        for s in range(S):
            F += [(i0 + 3 * s + j, i0 + 3 * s + j + 1, i0 + 3 * s + j + 4, i0 + 3 * s + j + 3) for j in (0, 1)]
    return mesh("Src_agave", V, F, M["LeafAgave"], "GardenSources", True)


def fountain_grass(M, h=0.8, n=300, plumes=34):
    rng = random.Random(5)
    V, F, I = [], [], []

    def blade(a, L, lean, w, S, mi, bulge=False):
        x0, y0 = rng.gauss(0, 0.045), rng.gauss(0, 0.045)
        i0 = len(V)
        for s in range(S + 1):
            t = s / S
            out = lean * L * t**1.9
            z = L * (t - 0.42 * lean * t**2.6)
            W = w * (1 - t**3) + 0.0006
            if bulge:
                W = 0.0016 if t < 0.72 else 0.017 * math.sin(math.pi * (t - 0.7) / 0.32) + 0.001
            V.extend(
                [
                    (x0 + out * math.cos(a) - W * math.sin(a), y0 + out * math.sin(a) + W * math.cos(a), z),
                    (x0 + out * math.cos(a) + W * math.sin(a), y0 + out * math.sin(a) - W * math.cos(a), z),
                ]
            )
        for s in range(S):
            F.append((i0 + 2 * s, i0 + 2 * s + 1, i0 + 2 * s + 3, i0 + 2 * s + 2))
            I.append(1 if bulge and s >= S * 0.7 else 0)

    for _ in range(n):
        blade(
            rng.uniform(0, 6.283), h * rng.uniform(0.6, 1.0), rng.uniform(0.25, 0.95), rng.uniform(0.0035, 0.006), 5, 0
        )
    for _ in range(plumes):
        blade(rng.uniform(0, 6.283), h * rng.uniform(1.15, 1.45), rng.uniform(0.15, 0.55), 0.002, 10, 1, True)
    return mesh("Src_grass", V, F, [M["LeafGrass"], M["Plume"]], "GardenSources", False, I)


def boulder(M, seed, r=0.4):
    import bmesh

    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=r)
    for v in bm.verts:
        d = v.co.normalized()
        v.co *= (
            1
            + 0.42 * noise.noise(d * 1.3 + Vector((seed * 7.1, 0, 0)))
            + 0.10 * noise.noise(d * 4 + Vector((0, seed * 3.3, 0)))
        )
        v.co.z = v.co.z * 0.68 + r * 0.3
    me = bpy.data.meshes.new(f"Src_boulder{seed}")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(M["Boulder"])
    me.shade_smooth()
    o = bpy.data.objects.new(me.name, me)
    hk.coll("GardenSources").objects.link(o)
    return o


def scatter(ob, inst, density, smin, smax, tilt, name, keep=True):
    """Geometry-nodes scatter of `inst` over a mesh; instances only, so the file stays small."""
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    N, L = ng.nodes.new, ng.links.new
    for d in ("INPUT", "OUTPUT"):
        ng.interface.new_socket("Geometry", in_out=d, socket_type="NodeSocketGeometry")
    gi, go, dp, ins, oi, jn = (
        N("NodeGroupInput"),
        N("NodeGroupOutput"),
        N("GeometryNodeDistributePointsOnFaces"),
        N("GeometryNodeInstanceOnPoints"),
        N("GeometryNodeObjectInfo"),
        N("GeometryNodeJoinGeometry"),
    )
    dp.inputs["Density"].default_value = density
    oi.inputs["Object"].default_value = inst
    rr, rs = N("FunctionNodeRandomValue"), N("FunctionNodeRandomValue")
    rr.data_type = "FLOAT_VECTOR"
    v = [s for s in rr.inputs if s.type == "VECTOR"]
    v[0].default_value, v[1].default_value = (-tilt, -tilt, 0), (tilt, tilt, 6.283)
    f = [s for s in rs.inputs if s.type == "VALUE"]
    f[0].default_value, f[1].default_value = smin, smax
    L(gi.outputs[0], dp.inputs["Mesh"])
    L(dp.outputs["Points"], ins.inputs["Points"])
    L(oi.outputs["Geometry"], ins.inputs["Instance"])
    L(next(s for s in rr.outputs if s.type == "VECTOR"), ins.inputs["Rotation"])
    L(next(s for s in rs.outputs if s.type == "VALUE"), ins.inputs["Scale"])
    L(ins.outputs[0], jn.inputs[0])
    L(gi.outputs[0], jn.inputs[0]) if keep else None
    L(jn.outputs[0], go.inputs[0])
    ob.modifiers.new(name, "NODES").node_group = ng


def inside(X, Y, poly):
    """numpy point-in-polygon mask."""
    import numpy as np

    c = np.zeros(X.shape, bool)
    n = len(poly)
    for i in range(n):
        (x0, y0), (x1, y1) = poly[i - 1], poly[i]
        if y0 != y1:
            c ^= ((y0 > Y) != (y1 > Y)) & (X < (x1 - x0) * (Y - y0) / (y1 - y0) + x0)
    return c


def fire_lounge(f, gz, M, light):
    """Round pebble court, curved bench with back wall and cushions, light under the seat, dark fire bowl."""
    cx, cy = f["center"]
    R = f["radius"]
    a0, a1 = f["bench"]
    ring = [(cx + R * math.cos(2 * math.pi * i / 72), cy + R * math.sin(2 * math.pi * i / 72)) for i in range(72)]
    court = prism("FireCourt", ring, gz - 0.02, gz + 0.035, M["PebbleLight"])
    edging("FireCourt_edge", ring, gz, gz + 0.06, M["FixtureBlack"], 0.04)
    prism("Bench_wall", arc_outline(cx, cy, R - 0.22, R, a0, a1), gz, gz + 0.86, M["WarmWhite"])
    prism(
        "Bench_cap", arc_outline(cx, cy, R - 0.25, R + 0.03, a0 - 0.5, a1 + 0.5), gz + 0.86, gz + 0.90, M["Anthracite"]
    )
    prism("Bench_seat", arc_outline(cx, cy, R - 0.78, R - 0.22, a0, a1), gz + 0.30, gz + 0.38, M["WarmWhite"])
    prism("Bench_base", arc_outline(cx, cy, R - 0.66, R - 0.22, a0 + 1, a1 - 1), gz, gz + 0.30, M["Anthracite"])
    prism("Bench_glow", arc_outline(cx, cy, R - 0.675, R - 0.66, a0 + 1, a1 - 1), gz + 0.26, gz + 0.295, M["LampGlow"])
    n = max(1, int((a1 - a0) / 25))
    st = (a1 - a0) / n
    for i in range(n):
        prism(
            f"Cushion{i}",
            arc_outline(cx, cy, R - 0.76, R - 0.24, a0 + i * st + 0.5, a0 + (i + 1) * st - 0.5, 10),
            gz + 0.38,
            gz + 0.49,
            M["Cushion"],
        )
        a = math.radians(a0 + (i + 0.5) * st)
        o = hk.box(
            f"Pillow{i}",
            (cx + (R - 0.33) * math.cos(a), cy + (R - 0.33) * math.sin(a), gz + 0.66),
            (0.13, 0.42, 0.36),
            M["Pillow" if i % 2 else "PillowRust"],
            "Garden",
            a,
        )
        o.rotation_euler = (0, math.radians(14), a)
        b = o.modifiers.new("soft", "BEVEL")
        b.width, b.segments = 0.055, 3
        light(
            f"BenchGlow{i}",
            "POINT",
            (cx + (R - 0.92) * math.cos(a), cy + (R - 0.92) * math.sin(a), gz + 0.2),
            f.get("bench_watts", 5),
            0.08,
        )
    V, F, n, k, rr = [], [], 32, 9, f.get("bowl", 0.55)
    for i in range(k):
        t = math.pi / 2 * i / (k - 1)
        q, z = max(rr * math.sin(t), 0.05), gz + 0.14 + 0.36 * (1 - math.cos(t))
        V += [(cx + q * math.cos(2 * math.pi * j / n), cy + q * math.sin(2 * math.pi * j / n), z) for j in range(n)]
    F = [
        (i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)
        for i in range(k - 1)
        for j in range(n)
    ]
    mesh("FireBowl", V, F, M["FixtureBlack"], "Garden", True)
    C = lambda q: [
        (cx + q * math.cos(2 * math.pi * j / 32), cy + q * math.sin(2 * math.pi * j / 32)) for j in range(32)
    ]
    prism("FireBowl_foot", C(0.26), gz, gz + 0.17, M["FixtureBlack"])
    prism("FireBowl_coals", C(rr * 0.93), gz + 0.40, gz + 0.44, M["Mulch"])
    rng = random.Random(2)
    for j in range(34):  # tapered flame tongues
        a, q, h, w = (
            rng.uniform(0, 6.283),
            rr * 0.55 * math.sqrt(rng.random()),
            rng.uniform(0.25, 0.72) * (1.15 - 0.5 * q / rr),
            rng.uniform(0.04, 0.085),
        )
        x, y = cx + q * math.cos(a), cy + q * math.sin(a)
        V, F, m, S = [], [], 12, 14
        sw, ph = rng.uniform(-0.12, 0.12), rng.uniform(0, 6.28)
        for s in range(S + 1):
            t = s / S
            W = w * math.sin(math.pi * min(t * 0.8 + 0.2, 1)) + 0.001
            ox, oy = 0.035 * t * math.sin(7 * t + ph), 0.035 * t * math.cos(6 * t + ph)
            V += [
                (
                    x + ox + sw * t * t + W * math.cos(2 * math.pi * i / m),
                    y + oy + sw * 0.6 * math.sin(3 * t) * t + W * math.sin(2 * math.pi * i / m),
                    gz + 0.43 + h * t,
                )
                for i in range(m)
            ]
        F = [
            (s * m + i, s * m + (i + 1) % m, (s + 1) * m + (i + 1) % m, (s + 1) * m + i)
            for s in range(S)
            for i in range(m)
        ]
        mesh(f"Flame{j}", V, F, M["Flame"], "Garden", True)
    light("FireLight", "POINT", (cx, cy, gz + 1.0), f.get("watts", 70), 0.25, color=(1, 0.45, 0.16))
    return ring, court


def pergola(p, gz, M, light, src, bk, pendant):
    """Timber-slatted pergola with paved floor, outdoor kitchen along the west edge, domed wood-fired oven and a dining table."""
    x0, y0, x1, y1 = p["rect"]
    z = gz + 0.10
    H = z + 2.62
    c = "Garden"

    def b(n, r, a, t, m, col=c):
        return hk.box(
            "Perg_" + n,
            ((r[0] + r[2]) / 2, (r[1] + r[3]) / 2, (a + t) / 2),
            (r[2] - r[0], r[3] - r[1], t - a),
            M[m],
            col,
        )

    b("floor", (x0, y0, x1, y1), gz - 0.02, z, "Paving")
    i = 0.12
    w = 0.16
    for k, px in enumerate((x0 + i, (x0 + x1) / 2 - w / 2, x1 - i - w)):
        for q, py in enumerate((y0 + i, y1 - i - w)):
            b(f"post{k}{q}", (px, py, px + w, py + w), z, H, "Anthracite")
    for q, py in enumerate((y0 + i, y1 - i - w)):
        b(f"beam{q}", (x0 - 0.25, py, x1 + 0.25, py + w), H, H + 0.22, "Anthracite")
    for k, px in enumerate((x0 + i, (x0 + x1) / 2 - w / 2, x1 - i - w)):
        b(f"tie{k}", (px, y0 + i + w, px + w, y1 - i - w), H, H + 0.22, "Anthracite")
    ox, oy = x0 + 0.92, y0 + 1.12
    px, k = x0 - 0.15, 0  # slats run north-south; one gap for the chimney
    while px < x1 + 0.15:
        if abs(px + 0.03 - (ox - 0.30)) > 0.13:
            b(f"slat{k}", (px, y0 - 0.20, px + 0.06, y1 + 0.20), H + 0.22, H + 0.36, "TimberSlat")
        px += 0.19
        k += 1
    # oven: plinth with log store, masonry-free plastered dome, arched mouth facing east, flue
    r = 0.66
    top = z + 0.92
    b("plinthN", (ox - r - 0.05, oy + r - 0.12, ox + r + 0.12, oy + r + 0.05), z, top - 0.06, "WarmWhite")
    b("plinthS", (ox - r - 0.05, oy - r - 0.05, ox + r + 0.12, oy - r + 0.12), z, top - 0.06, "WarmWhite")
    b("plinthW", (ox - r - 0.05, oy - r, ox - r + 0.1, oy + r), z, top - 0.06, "WarmWhite")
    b("hearth", (ox - r - 0.10, oy - r - 0.10, ox + r + 0.22, oy + r + 0.10), top - 0.06, top, "Anthracite")
    rng = random.Random(6)
    for row in range(4):
        for j in range(8 - row % 2):
            rr, yy, zz = 0.062, oy - 0.46 + 0.066 * (row % 2) + j * 0.132, z + 0.065 + row * 0.115
            L = rng.uniform(0.75, 0.95)
            n = 12
            V = [
                (ox - 0.5 + (0, L)[e], yy + rr * math.cos(2 * math.pi * a / n), zz + rr * math.sin(2 * math.pi * a / n))
                for e in (0, 1)
                for a in range(n)
            ]
            mesh(
                f"Perg_log{row}{j}",
                V,
                [(a, (a + 1) % n, n + (a + 1) % n, n + a) for a in range(n)]
                + [tuple(range(n))[::-1], tuple(range(n, 2 * n))],
                [M["TimberWarm"], M["LogEnd"]],
                c,
                False,
                [0] * n + [1, 1],
            )
    n, m = 48, 14

    def shell(name, R, zs, mat, hole=True):
        V = [
            (
                ox + R * math.cos(math.pi / 2 * i / m) * math.cos(2 * math.pi * j / n),
                oy + R * math.cos(math.pi / 2 * i / m) * math.sin(2 * math.pi * j / n),
                top + R * zs * math.sin(math.pi / 2 * i / m),
            )
            for i in range(m + 1)
            for j in range(n)
        ]
        F = []
        for i in range(m):
            for j in range(n):
                a = 2 * math.pi * (j + 0.5) / n
                yy, zz = R * math.cos(math.pi / 2 * (i + 0.5) / m) * math.sin(a), R * zs * math.sin(
                    math.pi / 2 * (i + 0.5) / m
                )
                if not (hole and math.cos(a) > 0 and abs(yy) < 0.235 and zz < 0.30):
                    F.append((i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j))
        return mesh(name, V, F, M[mat], c, True)

    shell("Perg_oven", r, 0.88, "WarmWhite")
    shell("Perg_oven_in", r - 0.07, 0.84, "OvenBrick")
    A = [(0.235 * math.cos(math.pi * i / 16), 0.19 + 0.13 * math.sin(math.pi * i / 16)) for i in range(17)]
    arch = [(0.235, 0)] + A + [(-0.235, 0)]
    big = [(y * 1.36, 0 if zz == 0 else zz * 1.24) for y, zz in arch]
    N = len(arch)
    X0, X1 = ox + r - 0.20, ox + r + 0.09
    V = [(X, oy + y, top + zz) for X, S in ((X1, arch), (X1, big), (X0, arch), (X0, big)) for y, zz in S]
    F = []
    for i in range(N - 1):
        F += [
            (i, i + 1, N + i + 1, N + i),
            (N + i, N + i + 1, 3 * N + i + 1, 3 * N + i),
            (i + 1, i, 2 * N + i, 2 * N + i + 1),
        ]
    mesh("Perg_oven_mouth", V, F, M["Anthracite"], c)
    for j in range(7):
        a, q, h = rng.uniform(0, 6.28), rng.uniform(0.05, 0.26), rng.uniform(0.14, 0.30)
        fx, fy, wd = ox - 0.16 + q * math.cos(a), oy + q * math.sin(a), rng.uniform(0.03, 0.05)
        V = []
        for s in range(7):
            t = s / 6
            W = wd * math.sin(math.pi * min(t * 0.8 + 0.2, 1)) + 0.001
            V += [
                (
                    fx + W * math.cos(2 * math.pi * u / 8),
                    fy + 0.03 * t * t + W * math.sin(2 * math.pi * u / 8),
                    top + 0.02 + h * t,
                )
                for u in range(8)
            ]
        mesh(
            f"Perg_ovenflame{j}",
            V,
            [
                (s * 8 + u, s * 8 + (u + 1) % 8, (s + 1) * 8 + (u + 1) % 8, (s + 1) * 8 + u)
                for s in range(6)
                for u in range(8)
            ],
            M["Flame"],
            c,
            True,
        )
    light("OvenFire", "POINT", (ox - 0.05, oy, top + 0.22), 14, 0.08, color=(1, 0.42, 0.14))
    C = lambda q: [
        (ox - 0.30 + q * math.cos(2 * math.pi * j / 20), oy + q * math.sin(2 * math.pi * j / 20)) for j in range(20)
    ]
    prism("Perg_flue", C(0.075), top + 0.40, H + 0.95, M["FixtureBlack"], c)
    prism("Perg_flue_cap", C(0.14), H + 1.0, H + 1.03, M["FixtureBlack"], c)
    # kitchen run: cabinets, worktop, grill, sink and tap, fridge
    kx0, kx1, ky0, ky1 = x0 + 0.32, x0 + 1.0, oy + r + 0.25, y1 - 0.32
    b("base", (kx0, ky0, kx1 - 0.03, ky1), z + 0.08, z + 0.87, "Anthracite")
    b("toe", (kx0, ky0, kx1 - 0.09, ky1), z, z + 0.08, "FixtureBlack")
    b("top", (kx0 - 0.02, ky0 - 0.02, kx1 + 0.02, ky1 + 0.02), z + 0.87, z + 0.91, "WorktopPale")
    L = ky1 - ky0
    nd = max(3, round(L / 0.6))
    for j in range(nd):
        a = ky0 + j * L / nd + 0.008
        e = ky0 + (j + 1) * L / nd - 0.008
        last = j == nd - 1
        b(f"door{j}", (kx1 - 0.03, a, kx1 - 0.008, e), z + 0.10, z + 0.85, "Metal" if last else "TimberWarm")
        b(f"handle{j}", (kx1 - 0.008, a + 0.10, kx1 + 0.012, e - 0.10), z + 0.78, z + 0.795, "FixtureBlack")
    gy = ky0 + 0.55
    b("grill", (kx0 + 0.08, gy - 0.36, kx1 - 0.04, gy + 0.36), z + 0.91, z + 1.03, "Metal")
    n = 14
    V = [
        (kx0 + 0.32 + 0.28 * math.cos(math.pi * i / n), gy + s, z + 1.03 + 0.24 * math.sin(math.pi * i / n))
        for s in (-0.35, 0.35)
        for i in range(n + 1)
    ]
    mesh(
        "Perg_grill_lid",
        V,
        [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)]
        + [tuple(range(n + 1))[::-1], tuple(range(n + 1, 2 * n + 2))],
        M["FixtureBlack"],
        c,
    )
    b("grill_bar", (kx1 + 0.0, gy - 0.28, kx1 + 0.025, gy + 0.28), z + 1.10, z + 1.125, "Metal")
    sy = ky1 - 0.85
    b("sink", (kx0 + 0.16, sy - 0.24, kx1 - 0.12, sy + 0.24), z + 0.905, z + 0.914, "FixtureBlack")
    b("tap", (kx0 + 0.07, sy - 0.012, kx0 + 0.095, sy + 0.012), z + 0.91, z + 1.22, "FixtureBlack")
    b("spout", (kx0 + 0.07, sy - 0.012, kx0 + 0.28, sy + 0.012), z + 1.20, z + 1.222, "FixtureBlack")
    # dining
    tx, ty = (x0 + 1.5 + x1) / 2 + 0.15, (y0 + y1) / 2
    col = hk.coll("Planting")

    def put(key, at, rot, **kw):
        o = bk.duplicate(src[key], col)
        o.name = "Perg_" + key
        bk.fit_floor(o, at, rot, z=z, **kw)
        return o

    if "outdoor_table" in src:
        put("outdoor_table", (tx, ty), 0, width=2.4, depth=0.9, height=0.76, uniform=False)
        for dx in (-0.78, 0, 0.78):
            put("outdoor_chair", (tx + dx, ty - 0.78), 180)
            put("outdoor_chair", (tx + dx, ty + 0.78), 0)
    for k, dx in enumerate((-0.6, 0.6)):
        pendant(f"Perg{k}", (tx + dx, ty, z + 1.62), H + 0.22, M, 40, 0.24, "FixtureBlack")
    for k, (lx, ly) in enumerate(((kx1 + 0.25, ky0 + 0.4), (kx1 + 0.25, ky1 - 0.5), (ox + r + 0.45, oy))):
        light(f"PergTask{k}", "SPOT", (lx, ly, H - 0.02), 26, 0.06, aim=(-0.35, 0, -1), angle=95)
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]

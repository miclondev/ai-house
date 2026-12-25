"""landscape.py: everything outside the walls, from <project>/garden.json. Lawn, paths, beds, mounds, trees, a pergola, a fire pit
and evening lights. Every section is optional and nothing is downloaded."""

import bmesh
import bpy
import math
import random
import numpy as np
import bk_assets as bk
import fittings as ft
import flora
import garden_parts as gp
import housekit as hk
import materials as mt
import terrain
from fittings import box_at, light, mesh

LIGHT_DEFAULTS = {"glow": 5, "wall": 25, "bollard": 6, "uplight": 30, "entry": 4, "bed": 4, "pendant": 30, "down": 25}

GARDEN_MATS = {
    "PebbleLight": lambda m: mt.concrete(m, (0.42, 0.40, 0.37)),
    "Pebble": lambda m: mt.pebble(m),
    "Boulder": lambda m: mt.concrete(m, (0.34, 0.31, 0.27)),
    "PathConcrete": lambda m: mt.concrete(m, (0.47, 0.45, 0.41)),
    "PavingLarge": lambda m: mt.brickwork(
        m, (0.50, 0.48, 0.44), (0.58, 0.56, 0.52), (0.24, 0.23, 0.21), 1.2, 0.6, 0.006, "floor", 0.8, 0.25, 0.15
    ),
    "MeadowGround": lambda m: mt.patchy(m, (0.085, 0.074, 0.028), (0.175, 0.135, 0.056)),
    "MeadowBlade": lambda m: mt.leaf(m, (0.13, 0.13, 0.040), (0.40, 0.32, 0.14), 0.8),
    "LeafCover": lambda m: mt.leaf(m, (0.035, 0.085, 0.022), (0.10, 0.18, 0.050)),
    "SlabDark": lambda m: mt.concrete(m, (0.075, 0.075, 0.078)),
    "SlabLight": lambda m: mt.concrete(m, (0.50, 0.48, 0.44)),
    "DriveStone": lambda m: mt.brickwork(
        m, (0.13, 0.125, 0.12), (0.24, 0.23, 0.215), (0.06, 0.055, 0.05), 0.24, 0.16, 0.008, "floor", 0.85, 0.5, 0.3
    ),
    "TimberWarm": lambda m: mt.planks(m, (0.20, 0.105, 0.050), (0.29, 0.165, 0.085), 2.4, 0.4, 0.55, 14.0),
    "TimberSlat": lambda m: mt.wood(m, (0.15, 0.075, 0.035), (0.30, 0.17, 0.085)),
    "LogEnd": lambda m: mt.solid(m, (0.50, 0.34, 0.19), 0.9),
    "OvenBrick": lambda m: mt.brickwork(
        m, (0.16, 0.07, 0.04), (0.28, 0.13, 0.07), (0.10, 0.08, 0.07), 0.22, 0.075, 0.008, "wall", 0.9, 0.4
    ),
    "WorktopPale": lambda m: mt.concrete(m, (0.58, 0.56, 0.52)),
    "BarkAcacia": lambda m: mt.wood(m, (0.10, 0.075, 0.055), (0.23, 0.18, 0.135), (9, 9, 1.4), 0.95),
    "BarkYellow": lambda m: mt.wood(m, (0.30, 0.31, 0.10), (0.46, 0.45, 0.19), (3, 3, 1.5), 0.8),
    "BarkGrey": lambda m: mt.wood(m, (0.13, 0.115, 0.10), (0.27, 0.245, 0.215), (9, 9, 1.4), 0.95),
    "LeafAcacia": lambda m: mt.leaf(m, (0.060, 0.095, 0.022), (0.15, 0.19, 0.055)),
    "LeafFern": lambda m: mt.leaf(m, (0.055, 0.12, 0.025), (0.14, 0.23, 0.055)),
    "LeafBroad": lambda m: mt.leaf(m, (0.022, 0.070, 0.014), (0.07, 0.16, 0.032), 0.4),
    "LeafEuphorbia": lambda m: mt.leaf(m, (0.055, 0.105, 0.035), (0.12, 0.19, 0.065)),
    "LeafPaddle": lambda m: mt.leaf(m, (0.050, 0.125, 0.028), (0.13, 0.25, 0.055), 0.4),
    "StemBanana": lambda m: mt.leaf(m, (0.16, 0.15, 0.06), (0.28, 0.27, 0.11)),
    "LeafAloe": lambda m: mt.leaf(m, (0.085, 0.15, 0.075), (0.18, 0.25, 0.13), 0.45),
    "LeafStrap": lambda m: mt.leaf(m, (0.035, 0.10, 0.020), (0.09, 0.19, 0.040), 0.45),
    "BloomJacaranda": lambda m: mt.leaf(m, (0.20, 0.13, 0.50), (0.36, 0.26, 0.68)),
    "BloomBougain": lambda m: mt.leaf(m, (0.50, 0.018, 0.20), (0.72, 0.05, 0.36)),
    "BloomRed": lambda m: mt.solid(m, (0.62, 0.025, 0.02), 0.6),
    "BloomFlame": lambda m: mt.leaf(m, (0.68, 0.09, 0.012), (0.85, 0.20, 0.02)),
    "BloomOrange": lambda m: mt.solid(m, (0.90, 0.26, 0.015), 0.5),
    "BloomBlue": lambda m: mt.leaf(m, (0.12, 0.14, 0.52), (0.24, 0.27, 0.72)),
    "BloomCoral": lambda m: mt.solid(m, (0.78, 0.13, 0.05), 0.5),
    "LeafDark": lambda m: mt.solid(m, (0.010, 0.022, 0.006), 0.9),
    "LeafBall": lambda m: mt.leaf(m, (0.035, 0.085, 0.016), (0.085, 0.16, 0.030)),
    "LeafAgave": lambda m: mt.leaf(m, (0.12, 0.20, 0.155), (0.23, 0.32, 0.25)),
    "LeafGrass": lambda m: mt.leaf(m, (0.10, 0.15, 0.035), (0.24, 0.25, 0.08)),
    "GrassBlade": lambda m: mt.lawn(m),
    "Plume": lambda m: mt.solid(m, (0.50, 0.43, 0.32), 0.95),
    "Cushion": lambda m: mt.solid(m, (0.30, 0.29, 0.27), 0.95, 0, 0.1),
    "Pillow": lambda m: mt.solid(m, (0.70, 0.66, 0.58), 0.95),
    "PillowRust": lambda m: mt.solid(m, (0.42, 0.14, 0.055), 0.95),
    "Flame": lambda m: mt.flame(m),
    "EdgeGlow": lambda m: mt.emitter(m, (1.0, 0.52, 0.20), 3),
}


def tuft(M, blades=11, h=0.075, r=0.055):
    rng = random.Random(4)
    V, F = [], []
    for _ in range(blades):
        a, q = rng.uniform(0, 6.283), r * math.sqrt(rng.random())
        x, y = q * math.cos(a), q * math.sin(a)
        b, H, w, lean = (
            rng.uniform(0, 6.283),
            h * rng.uniform(0.6, 1.15),
            rng.uniform(0.0035, 0.006),
            rng.uniform(0.015, 0.045),
        )
        cx, sy, lx, ly = math.cos(b) * w, math.sin(b) * w, -math.sin(b) * lean, math.cos(b) * lean
        i = len(V)
        V += [
            (x - cx, y - sy, 0),
            (x + cx, y + sy, 0),
            (x + lx * 0.35 + cx * 0.8, y + ly * 0.35 + sy * 0.8, H * 0.6),
            (x + lx * 0.35 - cx * 0.8, y + ly * 0.35 - sy * 0.8, H * 0.6),
            (x + lx, y + ly, H),
        ]
        F += [(i, i + 1, i + 2, i + 3), (i + 3, i + 2, i + 4)]
    return mesh("GrassTuft", V, F, M["GrassBlade"], "Garden")


def lawn(
    rect,
    polys,
    z,
    M,
    density,
    cell=0.125,
    name="LawnGrass",
    scale=(0.65, 1.35),
    within=None,
    mat="Lawn",
    blade=None,
    band=None,
    feather=0,
):
    """Grass everywhere in rect except inside the outlines in `polys`. band=(m, "far"|"near"): only beyond, or only within, m of those outlines. feather: thin out toward the rect edge."""
    x0, y0, x1, y1 = rect
    nx, ny = round((x1 - x0) / cell), round((y1 - y0) / cell)
    X, Y = np.meshgrid(x0 + (np.arange(nx) + 0.5) * cell, y0 + (np.arange(ny) + 0.5) * cell, indexing="ij")
    keep = np.ones(X.shape, bool)
    if within:
        keep &= gp.inside(X, Y, within)
    for p in polys:  # test only the cells under each outline
        px, py = [q[0] for q in p], [q[1] for q in p]
        s = (
            slice(max(0, int((min(px) - x0) / cell) - 1), max(0, int((max(px) - x0) / cell) + 2)),
            slice(max(0, int((min(py) - y0) / cell) - 1), max(0, int((max(py) - y0) / cell) + 2)),
        )
        if keep[s].size:
            keep[s] &= ~gp.inside(X[s], Y[s], p)
    if band:
        near = ~keep
        for _ in range(round(band[0] / cell)):
            n = near.copy()
            n[1:] |= near[:-1]
            n[:-1] |= near[1:]
            n[:, 1:] |= near[:, :-1]
            n[:, :-1] |= near[:, 1:]
            near = n
        keep &= near if band[1] == "near" else ~near
    if feather:
        e = np.minimum(np.minimum(X - x0, x1 - X), np.minimum(Y - y0, y1 - Y))
        keep &= np.random.default_rng(3).random(X.shape) < np.clip(e / feather, 0, 1) ** 1.5
    idx, V, F = {}, [], []

    def v(i, j):
        if (i, j) not in idx:
            idx[i, j] = len(V)
            V.append((x0 + i * cell, y0 + j * cell, z))
        return idx[i, j]

    for i, j in np.argwhere(keep).tolist():
        F.append((v(i, j), v(i + 1, j), v(i + 1, j + 1), v(i, j + 1)))
    ob = gp.mesh(name, V, F, M[mat])
    t = blade or bpy.data.objects.get("GrassTuft")
    if t is None:
        t = tuft(M)
        hk.coll("Garden").objects.unlink(t)
        hk.coll("GardenSources").objects.link(t)
    gp.scatter(ob, t, density, *scale, 0.15, "garden_grass", mat == "Lawn")
    return ob, round(len(F) * cell * cell)


def points_in(x, y, outline):
    return bool(gp.inside(np.array([x]), np.array([y]), outline)[0])


class Garden:
    """Shared state while the garden is being made. hard = outlines without grass; solid = outlines without plants."""

    def __init__(self, spec, g, src):
        self.g, self.src = g, src or {}
        self.gz = g.get("ground_z", -0.3)
        self.rng = random.Random(g.get("seed", 7))
        self.watts = {**LIGHT_DEFAULTS, **g.get("light", {})}
        self.M = ft.material_table(GARDEN_MATS, self.watts["glow"])
        house = hk.offset_polygon([tuple(p) for p in spec["exterior"]["points"]], 0.27)
        self.house = [house] + [hk.rect_points(r) for r in g.get("house_rects", [])]
        self.hard, self.solid, self.walks = list(self.house), list(self.house), []
        self.bollards = [list(p) for p in g.get("bollards", [])]
        self.pebbled, self.skipped, self.unknown = [], 0, set()
        self.hills = terrain.Mounds(g.get("mounds", []))
        self.cover = terrain.ground_mat(self.M)
        self.cover_density = g.get("cover_density", 9)
        makers = {"ball": gp.clipped_ball, "agave": gp.agave, "grass": gp.fountain_grass}
        makers.update({f"boulder{i}": (lambda M, i=i: gp.boulder(M, i)) for i in range(3)})
        self.makers, self.made = makers, {}

    def source(self, kind):
        """The one source object for a plant kind, modelled the first time it is needed. None = unknown name."""
        if kind not in self.made:
            if kind in self.makers:
                self.made[kind] = self.makers[kind](self.M)
            elif kind in flora.KINDS:
                self.made[kind] = flora.KINDS[kind](self.M)
            else:
                if kind not in self.src:
                    self.unknown.add(kind)
                return None
        return self.made[kind]

    def height(self, x, y):
        return self.hills.height(x, y)

    def blocked(self, x, y, r):
        for c, w in self.walks:
            if any((x - p[0]) ** 2 + (y - p[1]) ** 2 < (w / 2 + r) ** 2 for p in c[::2]):
                return True
        around = ((0, 0), (r, 0), (-r, 0), (0, r), (0, -r))
        return any(points_in(x + dx, y + dy, q) for q in self.solid for dx, dy in around)

    def put(self, kind, x, y, s, z=0.03, force=False):
        """One plant. Left out when it would stand on a path or inside the house."""
        size = {"ball": 0.5, "agave": 0.45, "grass": 0.28, **flora.SIZE}
        r = size.get(kind, 0.4 if kind.startswith("boulder") else 0.15) * s
        if not force and self.blocked(x, y, r):
            self.skipped += 1
            return None
        z += self.gz + self.height(x, y)
        source = self.source(kind)
        if source is not None:
            o = source.copy()
            hk.coll("Planting").objects.link(o)
            o.name, o.location = "Plant_" + kind, (x, y, z)
            o.scale = (s, s, s * self.rng.uniform(0.93, 1.05))
            o.rotation_euler = (0, 0, self.rng.uniform(0, 6.283))
            return o
        if kind in self.src:  # a downloaded model: s = width in metres
            o = bk.duplicate(self.src[kind], hk.coll("Planting"))
            o.name = "Plant_" + kind
            return bk.fit_floor(o, (x, y), self.rng.uniform(0, 360), width=s, z=z)
        return None

    def lamp(self, name, at, watts, **kw):
        return light(name, "POINT", at, watts, kw.pop("size", 0.05), **kw)


def paths(G):
    """Straight paved areas (paths), smooth curved walks and stepping stones (walks)."""
    g, gz, M = G.g, G.gz, G.M
    for i, p in enumerate(g.get("paths", [])):
        r = p["rect"]
        top = p.get("top", gz + 0.045)
        box_at(f"Path_{p.get('name', i)}", r, gz - 0.02, top, M[p.get("material", "Paving")])
        G.hard.append(hk.rect_points(r))
        G.solid.append(hk.rect_points(r))
        if p.get("glow"):  # light strip tucked under the edge of a step
            x0, y0, x1, y1 = r
            edge = {
                "S": (x0 + 0.05, y0 - 0.008, x1 - 0.05, y0),
                "N": (x0 + 0.05, y1, x1 - 0.05, y1 + 0.008),
                "W": (x0 - 0.008, y0 + 0.05, x0, y1 - 0.05),
                "E": (x1, y0 + 0.05, x1 + 0.008, y1 - 0.05),
            }[p["glow"]]
            box_at(f"StepGlow{i}", edge, top - 0.045, top - 0.02, M["LampGlow"], "GardenFittings")
    walks = g.get("walks", [])
    smooth = [w for w in walks if w.get("style", "smooth") == "smooth"]
    paved = list(G.solid)
    if g.get("entry"):
        paved.append(hk.rect_points(g["entry"]["rect"]))
    if g.get("pergola"):
        paved.append(hk.rect_points(g["pergola"]["rect"]))
    outlines = [terrain.outline(gp.curve(w["pts"]), w["width"]) for w in smooth]
    for k, w in enumerate(smooth):
        w = {"name": f"walk{k}", **w}
        c, out = terrain.path(w, k, gz, M, paved + outlines[:k] + outlines[k + 1 :])
        G.walks.append((c, w["width"]))
        G.hard.append(out)
        path_lights(G, w, c, paved + outlines)
    for k, w in enumerate(w for w in walks if w.get("style", "smooth") != "smooth"):
        c = gp.curve(w["pts"])
        G.walks.append((c, w["width"]))
        slab, gap, d, n = w.get("slab", 0.6), w.get("gap", 0.12), w.get("start", 0.3), 0
        while d < c[-1][3] - slab / 2:
            x, y, a, _ = c[int(round(d / 0.1))]
            name = f"Walk_{w.get('name', k)}_{n}"
            hk.box(name, (x, y, gz + 0.012), (slab, w["width"], 0.07), M[w.get("material", "SlabLight")], "Garden", a)
            hx, hy = slab / 2, w["width"] / 2
            G.hard.append(
                [
                    (x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a))
                    for u, v in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))
                ]
            )
            d += slab + gap
            n += 1
        path_lights(G, w, c, paved)
    return outlines


def path_lights(G, w, c, avoid):
    """Low lights on alternating sides of a walk. "lights" = metres between them, 0 = none."""
    step = w.get("lights", 4.0)
    for q in range(int(c[-1][3] / step) if step else 0):
        p = c[min(int((q + 0.5) * step / 0.1), len(c) - 1)]
        b = gp.side(p, (w["width"] / 2 + 0.30) * (1 if q % 2 else -1))
        if not any(points_in(*b, o) for o in avoid):
            G.bollards.append(list(b))


def entry(G, e, outlines):
    """Paved front walk with a dark border and light along both edges, and planted beds beside it."""
    gz, M = G.gz, G.M
    x0, y0, x1, y1 = e["rect"]
    bw, top = e.get("border", 0.3), gz + 0.042
    box_at("EntryPaving", (x0 + bw, y0, x1 - bw, y1), gz - 0.04, top, M[e.get("material", "PavingLarge")])
    G.hard.append(hk.rect_points(e["rect"]))
    G.solid.append(hk.rect_points(e["rect"]))
    for a, b, s in ((x0, x0 + bw, x0 + 0.03), (x1 - bw, x1, x1 - 0.03)):
        box_at("EntryBorder", (a, y0, b, y1), gz - 0.04, top + 0.0005, M["SlabDark"])
        y = y0 + 0.2
        while y < y1 - 0.2:
            if not any(points_in(s, y + 0.1, o) for o in outlines):
                strip = (s - 0.012, y, s + 0.012, y + 0.2)
                box_at("EntryGlow", strip, top, top + 0.004, M["EdgeGlow"], "GardenFittings")
            y += 0.2
        for q in range(int((y1 - y0) / 2.4)):
            G.lamp(f"EntryLamp{q}", (s, y0 + 1.2 + 2.4 * q, gz + 0.26), G.watts["entry"])
    row = e.get("row", ["ball", "agave"])
    for r in e.get("beds", []):
        out = hk.rect_points(r)
        soil = gp.prism("EntryBed", out, gz - 0.02, gz + 0.04, M["Mulch"])
        gp.scatter(soil, G.cover, G.cover_density * 0.8, 0.6, 1.2, 0.1, "garden_mat")
        gp.edging("EntryBed_edge", out, gz, gz + 0.07, M["FixtureBlack"])
        G.hard.append(out)
        d, k = r[1] + 0.5, 0
        while d < r[3] - 0.3:
            G.put(row[k % len(row)], (r[0] + r[2]) / 2, d, e.get("size", 0.95))
            d += e.get("step", 0.85)
            k += 1


def beds(G, items):
    """Planted or pebble beds. Shape: "pts" + "w" (flowing ribbon), "blob" [x, y, rx, ry], "rect" or "arc"."""
    gz, M, rng = G.gz, G.M, G.rng
    for k, b in enumerate(items):
        name = b.get("name", f"bed{k}")
        if "pts" in b:
            c = gp.curve(b["pts"])
            out = gp.ribbon_outline(c, b["w"][0], b["w"][1], b.get("waves", 2.5))
            half = sum(b["w"]) / 4
        elif "arc" in b:
            cx, cy, r0, r1, a0, a1 = b["arc"]
            out, mid = gp.arc_outline(*b["arc"]), (r0 + r1) / 2
            angles = [math.radians(a) for a in np.linspace(a0, a1, 12)]
            c = gp.curve([(cx + mid * math.cos(a), cy + mid * math.sin(a)) for a in angles])
            half = (r1 - r0) / 2
        elif "rect" in b:
            r = b["rect"]
            out, mx, my = hk.rect_points(r), (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
            wide = r[2] - r[0] > r[3] - r[1]
            c = gp.curve([(r[0], my), (mx, my), (r[2], my)] if wide else [(mx, r[1]), (mx, my), (mx, r[3])])
            half = min(r[2] - r[0], r[3] - r[1]) / 2
        else:
            x, y, rx, ry = b["blob"]
            out, half = gp.blob(x, y, rx, ry, seed=k), ry * 0.6
            c = gp.curve([(x - rx * 0.75, y), (x, y), (x + rx * 0.75, y)])
        m = b.get("material", "Mulch")
        pebble = m.startswith("Pebble")
        o = gp.prism("Bed_" + name, out, gz - 0.02, gz + (0.030 if pebble else 0.045), M[m])
        gp.edging(f"Bed_{name}_edge", out, gz, gz + 0.065, M["FixtureBlack"])
        G.hard.append(out)
        if pebble:
            G.pebbled.append(o)
        else:
            gp.scatter(o, G.cover, G.cover_density * 0.8, 0.6, 1.2, 0.1, "garden_mat")
        if b.get("lit"):
            glow = (gz + 0.062, gz + 0.074)
            gp.edging(f"Bed_{name}_glow", out, *glow, M["EdgeGlow"], 0.022, "GardenFittings")
            for q in range(int(c[-1][3] / 2.6)):
                p = c[min(int((q + 0.5) * 2.6 / 0.1), len(c) - 1)]
                G.lamp(f"BedLight_{name}{q}", (p[0], p[1], gz + 0.35), G.watts["bed"], size=0.15)
        d, i, plants = b.get("start", 0.7), 0, b.get("plants", [])
        while plants and d < c[-1][3] - 0.4:  # zig-zag along the bed
            p = c[int(round(d / 0.1))]
            x, y = gp.side(p, half * rng.uniform(0.15, 0.5) * (1 if i % 2 else -1))
            G.put(plants[i % len(plants)], x, y, rng.uniform(*b.get("size", [0.65, 1.0])))
            d += b.get("step", 1.0) * rng.uniform(0.85, 1.15)
            i += 1
        for kind, x, y, s in b.get("extra", []):
            G.put(kind, x, y, s)


def plant_mounds(G):
    """Stones low on the slope, tall planting on the crest, drifts of one kind at a time."""
    info = G.hills.build(G.gz, G.M, G.cover, G.cover_density)
    G.hard += [it["out"] for it in G.hills.items]
    rng, reach = G.rng, {"grass": 0.36, "ball": 0.5, "agave": 0.45, **flora.SIZE}
    for it in G.hills.items:
        m, lo, hi = it["m"], it["A"].min(0), it["A"].max(0)
        n, tries = 0, 0
        taken = [(t["at"][0], t["at"][1], 0.5) for t in G.g.get("trees", [])]
        for kind, x, y, s in m.get("stones", []):
            G.put(kind, x, y, s, -0.10 * s, True)
            taken.append((x, y, 0.42 * s))
        while n < m.get("count", 0) and tries < 4000:
            tries += 1
            x, y = rng.uniform(lo[0], hi[0]), rng.uniform(lo[1], hi[1])
            d = float(G.hills._d(it, np.array([x]), np.array([y]))[0])
            if d < 0.45:
                continue
            band = m["high"] if d > m["shoulder"] * 0.55 else m["low"]
            wave = math.sin(x * 0.55 + it["seed"]) + math.sin(y * 0.7 + x * 0.2) + 2
            kind = band[int(wave / 4.001 * len(band))]
            s = rng.uniform(*m.get("size", [0.8, 1.3]))
            r = reach.get(kind, 0.4) * s * 0.86
            if any(math.hypot(x - a, y - b) < r + c for a, b, c in taken):
                continue
            if G.put(kind, x, y, s):
                taken.append((x, y, r))
                n += 1
    return info


def trees(G, items):
    """src = a name from flora.HEIGHT (modelled, no download) or the key of a downloaded model."""
    fallen = []
    for p in items:
        x, y, name = *p["at"], p["src"]
        z = G.gz + G.height(x, y)
        if name in flora.HEIGHT:
            s, wide = p.get("height", flora.HEIGHT[name]) / flora.HEIGHT[name], p.get("wide", 1)
            o = G.source(name).copy()
            hk.coll("Planting").objects.link(o)
            o.name, o.location, o.scale = "Tree_" + name, (x, y, z - 0.04), (s * wide, s * wide, s)
            o.rotation_euler = (0, 0, math.radians(p["rot"]) if "rot" in p else G.rng.uniform(0, 6.283))
            if name.startswith("jacaranda") and p.get("petals", 1) and not G.height(x, y):
                fallen.append(gp.blob(x, y, 3.4 * s, 3.4 * s, len(fallen), 36))
        elif name in G.src:
            o = bk.duplicate(G.src[name], hk.coll("Planting"))
            o.name = "Tree_" + name
            rot = p.get("rot", G.rng.uniform(0, 360))
            bk.fit_floor(o, (x, y), rot, height=p.get("height"), width=p.get("width"), z=z - 0.03)
        else:
            G.unknown.add(name)
    if fallen:
        petal = flora.petals(G.M)
        for q in fallen:
            carpet = gp.prism("FallenFlowers", q, G.gz + 0.014, G.gz + 0.015, G.M["Lawn"])
            gp.scatter(carpet, petal, 26, 0.7, 1.4, 0.1, "garden_petals", False)


def pots(G, items):
    for p in items:
        (x, y), z, r, h, n = p["at"], p.get("z", 0.0), p.get("r", 0.25), p.get("h", 0.5), 32
        rings = ((r * 0.68, 0), (r, h), (r * 0.9, h), (r * 0.88, h - 0.06))
        V = [
            (x + q * math.cos(2 * math.pi * j / n), y + q * math.sin(2 * math.pi * j / n), z + up)
            for q, up in rings
            for j in range(n)
        ]
        F = [
            (i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)
            for i in range(3)
            for j in range(n)
        ]
        gp.mesh("Pot", V, F + [tuple(range(3 * n, 4 * n))], G.M[p.get("material", "Anthracite")])
        if p.get("plant"):
            G.put(p["plant"], x, y, p.get("size", 0.6), z + h - 0.07 - G.gz, True)


def grass(G):
    """Short lawn on the plot. With "lawn_edge" the lawn stops at that outline and unmown "meadow" goes on beyond it."""
    g, gz, M = G.g, G.gz, G.M
    if "plot" not in g:
        return 0
    edge = terrain.closed_curve(g["lawn_edge"]) if g.get("lawn_edge") else None
    _, m2 = lawn(g["plot"], G.hard, gz + 0.004, M, g.get("grass_density", 40), within=edge)
    if edge:
        terrain.edging_clip("MowingStrip", edge, gz - 0.02, gz + 0.02, M["Granite"], 0.16, G.hard)
        if g.get("meadow"):
            far, blade = g["meadow"], terrain.meadow_tuft(M)
            verge, around = far.get("verge", 1.0), G.hard + [edge]
            look = {"mat": "MeadowGround", "blade": blade}
            z, thick = gz + 0.003, far.get("density", 3)
            tall, short = {"scale": (0.75, 1.35), "feather": 12}, {"scale": (0.22, 0.38), "feather": 12}
            lawn(far["rect"], around, z, M, thick, 0.5, "MeadowGrass", band=(verge, "far"), **tall, **look)
            lawn(far["rect"], around, z, M, 8, 0.25, "MeadowVerge", band=(verge, "near"), **short, **look)
    return m2


def lamps(G):
    g, gz, M, W = G.g, G.gz, G.M, G.watts
    for i, w in enumerate(g.get("wall_lights", [])):  # [x, y, facing] or [x, y, facing, height]
        ft.wall_light(i, (w[0], w[1], w[3] if len(w) > 3 else 1.9), w[2], M, W["wall"])
    for i, at in enumerate(g.get("downlights", [])):  # [x, y, underside height]
        ft.downlight(i, at, M, W["down"])
    for i, p in enumerate(g.get("pendants", [])):
        ft.pendant(f"Out{i}", p["at"], p["ceiling"], M, p.get("watts", W["pendant"]), p.get("r", 0.17))
    for i, (x, y) in enumerate(G.bollards):
        post, glow = (x - 0.05, y - 0.05, x + 0.05, y + 0.05), (x - 0.052, y - 0.052, x + 0.052, y + 0.052)
        box_at(f"Bollard{i}", post, gz, gz + 0.52, M["FixtureBlack"], "GardenFittings")
        box_at(f"Bollard{i}_glow", glow, gz + 0.40, gz + 0.47, M["LampGlow"], "GardenFittings")
        G.lamp(f"Bollard{i}", (x, y, gz + 0.60), W["bollard"], size=0.06)
    for i, u in enumerate(g.get("uplights", [])):
        at = (*u["at"], gz + 0.1 + G.height(*u["at"]))
        light(f"Uplight{i}", "SPOT", at, W["uplight"], 0.05, aim=u.get("aim", [0, 0, 1]), angle=70)


def pebbles(G):
    if not G.pebbled:
        return
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.024)
    me = bpy.data.meshes.new("Src_pebble")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(G.M["Pebble"])
    me.shade_smooth()
    stone = bpy.data.objects.new("Src_pebble", me)
    hk.coll("GardenSources").objects.link(stone)
    for o in G.pebbled:
        gp.scatter(o, stone, G.g.get("pebble_density", 260), 0.6, 1.5, 0.5, "garden_pebbles")


def build(spec, g, src=None):
    """Make the garden. src = {key: downloaded model}, may be empty. Returns counts and any plant names it did not know."""
    G = Garden(spec, g, src)
    gz, M = G.gz, G.M
    ground = bpy.data.objects.get("Ground")
    if ground:
        ground.data.materials.clear()
        ground.data.materials.append(M[g.get("ground_material", "MeadowGround" if g.get("meadow") else "Ground")])
        ground.scale, ground.location.z = (3000, 3000, 0.04), gz - 0.02
    outlines = paths(G)
    if g.get("entry"):
        entry(G, g["entry"], outlines)
    if g.get("fire"):
        ring, court = gp.fire_lounge(g["fire"], gz, M, light)
        G.hard.append(ring)
        G.solid.append(ring)
        G.pebbled.append(court)
    if g.get("pergola"):
        out = gp.pergola(g["pergola"], gz, M, light, G.src, bk, ft.pendant)
        G.hard.append(out)
        G.solid.append(out)
    mounds = plant_mounds(G)
    beds(G, g.get("beds", []))
    pebbles(G)
    pots(G, g.get("pots", []))
    for kind, x, y, s, z in g.get("planted", []):  # single plants at a height of their own, for example on a shelf
        G.put(kind, x, y, s, z - gz, True)
    trees(G, g.get("trees", []))
    for i, b in enumerate(g.get("boundary", [])):
        x0, y0, x1, y1 = b["rect"]
        c, top = 0.03, gz + b.get("height", 1.8)
        box_at(f"Boundary_{i}", b["rect"], gz - 0.1, top, M[b.get("material", "WarmWhite")])
        box_at(f"Boundary_{i}_cap", (x0 - c, y0 - c, x1 + c, y1 + c), top, top + 0.06, M["Anthracite"])
        G.hard.append(hk.rect_points(b["rect"]))
    m2 = grass(G)
    lamps(G)
    sources = bpy.context.view_layer.layer_collection.children.get("GardenSources")
    if sources:
        sources.exclude = True
    bpy.context.view_layer.update()
    return {
        "lawn_m2": m2,
        "mounds": mounds,
        "plants": len([o for o in hk.coll("Planting").objects if o.parent is None]),
        "left_out_because_on_a_path": G.skipped,
        "path_lights": len(G.bollards),
        "unknown_plants": sorted(G.unknown),
    }

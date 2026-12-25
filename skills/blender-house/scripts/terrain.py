"""terrain.py — smooth paths, raised planted mounds, ground cover and unmown meadow. Used by landscape.py.
Mounds follow common landscaping advice: long irregular shapes, off-centre crest, planted slopes kept to about 1:3 or gentler.
"""

import math, random
import numpy as np
from mathutils import Vector, noise
import housekit as hk
import garden_parts as gp


def outline(c, w):
    return [gp.side(p, w / 2) for p in c] + [gp.side(p, -w / 2) for p in c[::-1]]


def edging_clip(name, pts, z0, z1, m, w, others, c="Garden"):
    """Like garden_parts.edging, but broken where the line runs through another paved outline."""
    n, V, F = len(pts), [], []
    for i in range(n):
        a, b = Vector(pts[i - 1]), Vector(pts[(i + 1) % n])
        d = b - a
        d = d.normalized() if d.length > 1e-9 else Vector((1, 0))
        q = Vector((d.y, -d.x)) * w / 2
        p = Vector(pts[i])
        V += [(*(p + q), z0), (*(p + q), z1), (*(p - q), z1), (*(p - q), z0)]
    X, Y = np.array([p[0] for p in pts]), np.array([p[1] for p in pts])
    hide = np.zeros(n, bool)
    for o in others:
        hide |= gp.inside(X, Y, o)
    for i in range(n):
        j = (i + 1) % n
        if not (hide[i] or hide[j]):
            F += [(4 * i + k, 4 * j + k, 4 * j + (k + 1) % 4, 4 * i + (k + 1) % 4) for k in range(3)]
    return gp.mesh(name, V, F, m, c)


def path(w, k, gz, M, others):
    """One continuous smooth concrete path with thin saw-cut joints and a dark edge. Returns (curve, outline)."""
    c = gp.curve(w["pts"])
    out = outline(c, w["width"])
    n = len(c)
    top = gz + 0.036 + 0.0006 * k
    V = [(*gp.side(p, s * w["width"] / 2), z) for z in (gz - 0.04, top) for s in (1, -1) for p in c]
    a = 2 * n
    F = (
        [(a + i, a + n + i, a + n + i + 1, a + i + 1) for i in range(n - 1)]
        + [(i + 1, a + i + 1, a + i, i) for i in range(n - 1)]
        + [(n + i, a + n + i, a + n + i + 1, n + i + 1) for i in range(n - 1)]
    )
    gp.mesh(f"Path_{w['name']}", V, F, M[w.get("material", "PathConcrete")])
    d = 1.5
    while d < c[-1][3] - 0.5:
        p = c[min(int(round(d / 0.1)), n - 1)]
        e = [gp.side(p, s * w["width"] / 2) for s in (-1, -0.5, 0, 0.5, 1)]
        d += 1.5
        if not any(
            gp.inside(np.array([q[0] for q in e]), np.array([q[1] for q in e]), o).any() for o in others
        ):  # no joint across a junction
            hk.box(
                f"PathJoint_{w['name']}",
                (p[0], p[1], top + 0.0004),
                (0.012, w["width"], 0.0012),
                M["SlabDark"],
                "Garden",
                p[2],
            )
    edging_clip(f"PathEdge_{w['name']}", out, gz - 0.02, top + 0.003, M["SlabDark"], 0.05, others)
    return c, out


def closed_curve(pts, n=16):
    P = [Vector(p) for p in pts]
    N = len(P)
    out = []
    for i in range(N):
        a, b, c, d = P[i - 1], P[i], P[(i + 1) % N], P[(i + 2) % N]
        out += [
            tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3))
            for t in (k / n for k in range(n))
        ]
    return out


def area(p):
    return abs(sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))) / 2


class Mounds:
    """Raised planted ground. height(x, y) gives the lift above the flat garden, so plants and lamps can stand on it."""

    def __init__(self, specs):
        self.items = []
        for k, m in enumerate(specs):
            if "pts" in m:
                out = gp.ribbon_outline(gp.curve(m["pts"], 0.4), m["w"][0], m["w"][1], m.get("waves", 1.4))
                out = [p for i, p in enumerate(out) if i == 0 or math.dist(p, out[i - 1]) > 0.05]
            else:
                out = gp.blob(*m["blob"], seed=k + 20, wob=0.10)
            self.items.append(
                {"m": m, "out": out, "A": np.array(out), "B": np.roll(np.array(out), -1, 0), "seed": k * 9.7}
            )

    def _d(self, it, X, Y):
        P = np.stack([X.ravel(), Y.ravel()], 1)
        best = np.full(len(P), 1e9)
        for a, b in zip(it["A"], it["B"]):
            e = b - a
            t = np.clip(((P - a) @ e) / max(e @ e, 1e-9), 0, 1)
            best = np.minimum(best, np.hypot(*(P - a - t[:, None] * e).T))
        return np.where(gp.inside(X, Y, it["out"]).ravel(), best, -best).reshape(X.shape)

    def _z(self, it, X, Y, d):
        m = it["m"]
        t = np.clip(d / m["shoulder"], 0, 1)
        s = t * t * (3 - 2 * t)
        n = np.array(
            [noise.noise(Vector((x * 0.16 + it["seed"], y * 0.16, 0))) for x, y in zip(X.ravel(), Y.ravel())]
        ).reshape(X.shape)
        return m["h"] * s * (0.86 + 0.30 * n)

    def height(self, x, y):
        X, Y = np.array([float(x)]), np.array([float(y)])
        z = 0.0
        for it in self.items:
            if min(it["A"][:, 0]) < x < max(it["A"][:, 0]) and min(it["A"][:, 1]) < y < max(it["A"][:, 1]):
                d = self._d(it, X, Y)
                if d[0] > 0:
                    z = max(z, float(self._z(it, X, Y, d)[0]))
        return z

    def build(self, gz, M, mat_ob, density=7):
        info = {}
        for it in self.items:
            A, cell, m = it["A"], 0.22, it["m"]
            x0, y0 = A.min(0) - 0.5
            nx, ny = np.ceil((A.max(0) + 0.5 - (x0, y0)) / cell).astype(int) + 1
            X, Y = np.meshgrid(x0 + np.arange(nx) * cell, y0 + np.arange(ny) * cell, indexing="ij")
            d = self._d(it, X, Y)
            Z = gz + 0.035 + np.where(d > 0, self._z(it, X, Y, np.maximum(d, 0)), np.maximum(d, -0.4) * 0.55)
            keep = d > -0.36
            ids = -np.ones(X.shape, int)
            ids[keep] = np.arange(keep.sum())
            V = np.stack([X[keep], Y[keep], Z[keep]], 1).tolist()
            q = keep[:-1, :-1] & keep[1:, :-1] & keep[1:, 1:] & keep[:-1, 1:]
            F = [
                (int(ids[i, j]), int(ids[i + 1, j]), int(ids[i + 1, j + 1]), int(ids[i, j + 1]))
                for i, j in np.argwhere(q)
            ]
            ob = gp.mesh("Mound_" + m["name"], V, F, M["Mulch"], "Garden", True)
            gp.scatter(ob, mat_ob, density, 0.7, 1.5, 0.1, "garden_mat")
            gx, gy = np.gradient(np.where(d > 0, Z, np.nan), cell)
            sl = np.hypot(gx, gy)
            info[m["name"]] = (
                round(float(np.nanmax(Z) - gz), 2),
                "1:%.1f" % (1 / float(np.nanpercentile(sl, 98))),
                round(area(it["out"])),
            )
        return info


def ground_mat(M):
    """Low creeping ground cover, so mounds and beds stay planted instead of bare."""
    rng = random.Random(14)
    V, F = [], []
    for _ in range(120):
        a, r = rng.uniform(0, 6.283), 0.19 * math.sqrt(rng.random())
        x, y, z, s = (
            r * math.cos(a),
            r * math.sin(a),
            rng.uniform(0.015, 0.075) * (1.25 - r / 0.19),
            rng.uniform(0.016, 0.03),
        )
        b = rng.uniform(0, 6.283)
        c, t = math.cos(b) * s, math.sin(b) * s
        i = len(V)
        V += [
            (x - c, y - t, z),
            (x + t * 0.6, y - c * 0.6, z + s * 0.35),
            (x + c, y + t, z + s * 0.2),
            (x - t * 0.6, y + c * 0.6, z + s * 0.4),
        ]
        F.append((i, i + 1, i + 2, i + 3))
    return gp.mesh("Src_groundmat", V, F, M["LeafCover"], "GardenSources")


def meadow_tuft(M):
    rng = random.Random(21)
    V, F, I = [], [], []
    for k in range(46):
        a, r, b = rng.uniform(0, 6.283), 0.15 * math.sqrt(rng.random()), rng.uniform(0, 6.283)
        x, y, h, l, w = (
            r * math.cos(a),
            r * math.sin(a),
            rng.uniform(0.20, 0.42),
            rng.uniform(0.04, 0.15),
            rng.uniform(0.0035, 0.0065),
        )
        i = len(V)
        cx, cy = math.cos(b) * w, math.sin(b) * w
        lx, ly = -math.sin(b) * l, math.cos(b) * l
        V += [
            (x - cx, y - cy, 0),
            (x + cx, y + cy, 0),
            (x + lx * 0.35 + cx * 0.8, y + ly * 0.35 + cy * 0.8, h * 0.6),
            (x + lx * 0.35 - cx * 0.8, y + ly * 0.35 - cy * 0.8, h * 0.6),
            (x + lx, y + ly, h),
        ]
        F += [(i, i + 1, i + 2, i + 3), (i + 3, i + 2, i + 4)]
        I += [0, 0]
    return gp.mesh("Src_meadow", V, F, [M["MeadowBlade"]], "GardenSources", False, I)

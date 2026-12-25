"""flora.py: trees and garden plants for a warm climate, modelled in code, no downloads. Each maker returns one source object
standing on z = 0; landscape.py places linked copies. HEIGHT gives each tree's own height in metres."""

import math, random
from mathutils import Vector
import garden_parts as gp

GA = 2.399963
HEIGHT = {
    "acacia_a": 7.5,
    "acacia_b": 6.5,
    "tall_shade": 9.5,
    "jacaranda_a": 8.0,
    "jacaranda_b": 7.4,
    "flame_tree": 9.0,
    "euphorbia": 5.0,
    "banana": 3.2,
}


def _tube(V, F, I, pts, r0, r1, mi, n=7):
    """Tapered tube through points."""
    i0 = len(V)
    S = len(pts) - 1
    for s, p in enumerate(pts):
        d = pts[min(s + 1, S)] - pts[max(s - 1, 0)]
        d = d.normalized() if d.length > 1e-6 else Vector((0, 0, 1))
        u = d.cross(Vector((0.31, 0.95, 0.07))).normalized()
        w = d.cross(u)
        r = r0 + (r1 - r0) * s / S
        V.extend(
            tuple(p + (u * math.cos(2 * math.pi * k / n) + w * math.sin(2 * math.pi * k / n)) * r) for k in range(n)
        )
    for s in range(S):
        for k in range(n):
            F.append((i0 + s * n + k, i0 + s * n + (k + 1) % n, i0 + (s + 1) * n + (k + 1) % n, i0 + (s + 1) * n + k))
            I.append(mi)


def _limb(a, b, rng, sag, wob, k=6):
    """Curved limb: leaves a mostly upward, arrives at b flattening out."""
    c = a.lerp(b, 0.5) + Vector((0, 0, sag * (b - a).length))
    c.x += rng.gauss(0, wob)
    c.y += rng.gauss(0, wob)
    return [a * (1 - t) ** 2 + c * 2 * t * (1 - t) + b * t * t for t in (i / k for i in range(k + 1))]


def _cards(V, F, I, c, rad, thick, n, size, mats, rng, flat):
    """Leaf cards in an ellipsoid pad."""
    for _ in range(n):
        d = Vector([rng.gauss(0, 1) for _ in range(3)]).normalized() * rng.random() ** 0.4
        p = c + Vector((d.x * rad, d.y * rad, d.z * thick))
        nrm = (Vector((0, 0, 1)) * flat + Vector([rng.gauss(0, 0.6) for _ in range(3)])).normalized()
        u = nrm.cross(Vector([rng.gauss(0, 1) for _ in range(3)])).normalized()
        w = nrm.cross(u)
        L, W = size[0] * rng.uniform(0.7, 1.3), size[1] * rng.uniform(0.7, 1.3)
        i = len(V)
        V.extend(
            tuple(q)
            for q in (p - u * W * 0.5, p + w * L * 0.5 - u * W * 0.1, p + u * W * 0.5, p - w * L * 0.5 + u * W * 0.1)
        )
        F.append((i, i + 1, i + 2, i + 3))
        I.append(mats[0] if rng.random() > mats[2] else mats[1])


def tree(
    name,
    mats,
    H,
    R,
    shape,
    fork,
    trunk,
    seed,
    tips=90,
    pads=(0.8, 0.2, 170),
    leaf=(0.16, 0.05),
    flowers=0.0,
    flat=1.0,
    stems=1,
    lean=0.25,
):
    """shape 'umbrella' = flat-topped acacia; 'round' = domed crown."""
    rng = random.Random(seed)
    V, F, I = [], [], []
    f = Vector((rng.uniform(-lean, lean), rng.uniform(-lean, lean), fork * H))

    def spot(i, n, rr, z):
        q = math.sqrt((i + 0.5) / n)
        a = i * GA + rng.uniform(-0.25, 0.25)
        e = 1 + 0.16 * math.sin(3 * a + seed)
        if shape == "umbrella":
            return Vector(
                (
                    R * rr * q * e * math.cos(a),
                    R * rr * q * e * math.sin(a),
                    H * (z - 0.10 * q * q) + rng.uniform(-0.12, 0.12),
                )
            )
        lay = (i % 3) / 2
        q2 = (0.45 + 0.55 * q) * (1 - 0.55 * lay * lay)
        return Vector(
            (
                R * rr * q2 * e * math.cos(a),
                R * rr * q2 * e * math.sin(a),
                H * (z - 0.30 + 0.30 * lay - 0.08 * q) + rng.uniform(-0.25, 0.25),
            )
        )

    N1, N2 = 5, 20
    u = shape == "umbrella"
    L1 = [spot(i, N1, 0.42, 0.74 if u else 0.72) for i in range(N1)]
    L2 = [spot(i, N2, 0.78, 0.88 if u else 0.88) for i in range(N2)]
    L3 = [spot(i, tips, 1.0, 0.985 if u else 1.0) for i in range(tips)]
    near = lambda p, S: min(S, key=lambda s: (s - p).length)
    L2 = [p for p in L2 if any(near(q, L2) is p for q in L3)]
    L1 = [p for p in L1 if any(near(q, L1) is p for q in L2)]  # no bare stubs
    for s in range(stems):
        a = 2 * math.pi * s / stems
        b0 = Vector((0.16 * math.cos(a), 0.16 * math.sin(a), -0.15)) if stems > 1 else Vector((0, 0, -0.15))
        k = _limb(b0, f, rng, 0.06, 0.10, 8)
        _tube(V, F, I, k, trunk / math.sqrt(stems), trunk * 0.72 / math.sqrt(stems), 0, 12)
        _tube(
            V,
            F,
            I,
            [b0, b0 + Vector((0, 0, 0.45))],
            trunk * 1.45 / math.sqrt(stems),
            trunk * 0.98 / math.sqrt(stems),
            0,
            12,
        )
    for p in L1:
        _tube(V, F, I, _limb(f, p, rng, 0.10, 0.12), trunk * 0.58, trunk * 0.34, 0, 8)
    for p in L2:
        _tube(V, F, I, _limb(near(p, L1), p, rng, 0.07, 0.10), trunk * 0.30, trunk * 0.13, 0, 6)
    for p in L3:
        _tube(V, F, I, _limb(near(p, L2), p, rng, 0.05, 0.07, 4), trunk * 0.12, trunk * 0.035, 0, 4)
        _cards(
            V,
            F,
            I,
            p + Vector((0, 0, 0.04)),
            pads[0] * rng.uniform(0.8, 1.2),
            pads[1],
            pads[2],
            leaf,
            (1, 2, flowers),
            rng,
            flat,
        )
    return gp.mesh("Src_" + name, V, F, mats, "GardenSources", False, I)


def euphorbia(M):
    """Euphorbia candelabrum: short trunk, dense crown of ribbed upright arms."""
    rng = random.Random(4)
    V, F, I = [], [], []
    _tube(V, F, I, [Vector((0, 0, -0.1)), Vector((0.02, 0, 1.0)), Vector((0, 0.02, 1.9))], 0.20, 0.16, 0, 10)
    for k in range(46):
        q, a = math.sqrt((k + 0.5) / 46), k * GA
        r = 1.75 * q
        b = Vector((0.12 * math.cos(a), 0.12 * math.sin(a), 1.45 + 0.4 * (1 - q)))
        e = Vector((r * math.cos(a), r * math.sin(a), 5.0 - 1.1 * q * q + rng.uniform(-0.25, 0.1)))
        m = Vector((r * 0.95 * math.cos(a), r * 0.95 * math.sin(a), 2.2 + 0.5 * (1 - q)))
        P = [b * (1 - t) ** 2 + m * 2 * t * (1 - t) + e * t * t for t in (i / 9 for i in range(10))]
        i0, n = len(V), 8
        for s, p in enumerate(P):
            w = 0.085 * (1 + 0.12 * math.sin(s * 2.2)) * (1 if s < 9 else 0.35)
            V.extend(
                (
                    p.x + w * (1 if j % 2 == 0 else 0.52) * math.cos(math.pi * j / 4),
                    p.y + w * (1 if j % 2 == 0 else 0.52) * math.sin(math.pi * j / 4),
                    p.z,
                )
                for j in range(n)
            )
        F += [
            (i0 + s * n + j, i0 + s * n + (j + 1) % n, i0 + (s + 1) * n + (j + 1) % n, i0 + (s + 1) * n + j)
            for s in range(9)
            for j in range(n)
        ] + [tuple(range(i0 + 9 * n, i0 + 10 * n))]
        I += [1] * (9 * n + 1)
    return gp.mesh("Src_euphorbia", V, F, [M["BarkGrey"], M["LeafEuphorbia"]], "GardenSources", False, I)


def _paddle(V, F, I, base, a, stalk, L, W, el, droop, mi, S=9, fold=0.28):
    """Broad paddle leaf on a stalk (banana, strelitzia)."""
    d = Vector((math.cos(a), math.sin(a), 0))
    s = Vector((-math.sin(a), math.cos(a), 0))
    P, e, p = [base], el, base.copy()
    for k in range(12):
        t = k / 11
        e = el - droop * t**1.6
        p = p + (d * math.cos(e) + Vector((0, 0, 1)) * math.sin(e)) * ((stalk + L) / 12)
        P.append(p.copy())
    _tube(V, F, I, P[:7], 0.014 + 0.006 * L, 0.010, mi, 5)
    T = stalk / (stalk + L)
    i0 = len(V)
    at = lambda t: P[min(int(t * 12), 11)].lerp(P[min(int(t * 12), 11) + 1], t * 12 - min(int(t * 12), 11))
    for k in range(S + 1):
        t = k / S
        q = at(T + (1 - T) * t)
        w = W * 0.5 * (math.sin(math.pi * min(t * 0.93 + 0.06, 1)) ** 0.55) if 0 < k < S else 0.01
        V.extend((tuple(q - s * w + Vector((0, 0, w * fold))), tuple(q), tuple(q + s * w + Vector((0, 0, w * fold)))))
    for k in range(S):
        F.extend(
            (
                (i0 + 3 * k, i0 + 3 * k + 1, i0 + 3 * k + 4, i0 + 3 * k + 3),
                (i0 + 3 * k + 1, i0 + 3 * k + 2, i0 + 3 * k + 5, i0 + 3 * k + 4),
            )
        )
        I.extend((mi, mi))


def strelitzia(M):
    rng = random.Random(8)
    V, F, I = [], [], []
    for k in range(26):
        a = k * GA
        _paddle(
            V,
            F,
            I,
            Vector((0.12 * math.cos(a), 0.12 * math.sin(a), 0)),
            a,
            rng.uniform(0.55, 0.85),
            rng.uniform(0.38, 0.5),
            rng.uniform(0.13, 0.18),
            math.radians(rng.uniform(58, 82)),
            rng.uniform(0.25, 0.6),
            0,
        )
    for k in range(7):  # orange and blue crane flowers
        a = k * GA + 1
        h = rng.uniform(1.05, 1.3)
        b = Vector((0.1 * math.cos(a), 0.1 * math.sin(a), 0))
        t = b + Vector((0.22 * math.cos(a), 0.22 * math.sin(a), h))
        _tube(V, F, I, _limb(b, t, rng, 0.02, 0.01, 4), 0.011, 0.009, 0, 5)
        d = Vector((math.cos(a), math.sin(a), 0.15)).normalized()
        _tube(V, F, I, [t, t + d * 0.10, t + d * 0.2], 0.017, 0.003, 3, 5)
        for q in range(4):
            u = (d * 0.4 + Vector((0, 0, 1)) + Vector((-d.y, d.x, 0)) * rng.uniform(-0.5, 0.5)).normalized()
            _tube(
                V,
                F,
                I,
                [t + d * 0.03 * q, t + d * 0.03 * q + u * 0.07, t + d * 0.03 * q + u * 0.16],
                0.010,
                0.002,
                1 if q < 3 else 2,
                4,
            )
    return gp.mesh(
        "Src_strelitzia",
        V,
        F,
        [M["LeafPaddle"], M["BloomOrange"], M["BloomBlue"], M["BloomRed"]],
        "GardenSources",
        True,
        I,
    )


def banana(M):
    rng = random.Random(3)
    V, F, I = [], [], []
    for sx, sy, h in ((0, 0, 1.7), (0.55, 0.2, 1.3), (-0.3, 0.5, 1.0), (0.1, -0.5, 0.8)):
        b = Vector((sx, sy, -0.05))
        t = Vector((sx + rng.uniform(-0.1, 0.1), sy + rng.uniform(-0.1, 0.1), h))
        _tube(V, F, I, _limb(b, t, rng, 0.02, 0.02), 0.11, 0.06, 1, 9)
        for k in range(8):
            a = k * GA + sx * 5
            _paddle(
                V,
                F,
                I,
                t - Vector((0, 0, 0.08)),
                a,
                0.25,
                rng.uniform(1.1, 1.55) * h / 1.5,
                rng.uniform(0.34, 0.44),
                math.radians(rng.uniform(45, 84)),
                rng.uniform(0.9, 1.7),
                0,
                12,
            )
    return gp.mesh("Src_banana", V, F, [M["LeafPaddle"], M["StemBanana"]], "GardenSources", True, I)


def shrub(name, mats, r, h, n, leaf, bloom, seed, lumps=9, spill=0.0, outer=0.75):
    """Loose rounded bush; blooms sit on the outside. Bougainvillea, hibiscus."""
    rng = random.Random(seed)
    V, F, I = [], [], []
    C = [(Vector((0, 0, h * 0.5)), r * 0.62)]
    for k in range(lumps):
        a, q = k * GA, math.sqrt((k + 0.5) / lumps)
        C.append(
            (
                Vector(
                    (
                        r * 0.62 * q * math.cos(a),
                        r * 0.62 * q * math.sin(a),
                        h * rng.uniform(0.38, 0.74) * (1 - 0.25 * q),
                    )
                ),
                r * rng.uniform(0.34, 0.50),
            )
        )
    for k in range(9):
        a = k * GA
        _tube(V, F, I, _limb(Vector((0, 0, -0.03)), C[1 + k % lumps][0], rng, 0.1, 0.03, 4), 0.018, 0.008, 0, 5)
    for _ in range(n):
        c, q = rng.choice(C)
        d = Vector([rng.gauss(0, 1) for _ in range(3)]).normalized()
        p = c + Vector((d.x * q, d.y * q, d.z * q * 0.85)) * rng.random() ** 0.22
        p.z = max(p.z, 0.04)
        if any((p - c2).length < q2 * outer * 0.8 for c2, q2 in C):
            continue
        b = rng.random() < bloom * (0.35 + max(p.z / h, 0))
        k = (d + Vector([rng.gauss(0, 0.5) for _ in range(3)])).normalized()
        u = k.cross(Vector([rng.gauss(0, 1) for _ in range(3)])).normalized()
        w = k.cross(u)
        for t in range(3 if b else 1):
            s = leaf * rng.uniform(0.75, 1.25) * (0.95 if b else 1)
            g = u * math.cos(2.1 * t) + w * math.sin(2.1 * t)
            v = k.cross(g)
            i = len(V)
            V.extend(
                tuple(x)
                for x in (
                    p,
                    p + g * s * 0.5 - v * s * 0.36 + k * s * 0.2,
                    p + g * s + k * s * 0.32,
                    p + g * s * 0.5 + v * s * 0.36 + k * s * 0.2,
                )
            )
            F.append((i, i + 1, i + 2, i + 3))
            I.append(2 if b else 1)
    return gp.mesh("Src_" + name, V, F, mats, "GardenSources", False, I)


def aloe(M):
    """Rosette with coral flower spikes ."""
    rng = random.Random(12)
    V, F, I = [], [], []
    for k in range(26):
        a, f = k * GA, k / 26
        L, w, el = 0.46 * (1.05 - 0.4 * f), 0.058 * (1 - 0.3 * f), math.radians(18 + 60 * f)
        i0, S = len(V), 6
        for s in range(S + 1):
            t = s / S
            e = el + math.radians(14) * t
            q = L * t
            W = w * (1 - t) ** 0.75 + 0.001
            x, z = 0.03 + q * math.cos(e), 0.03 + q * math.sin(e)
            for u, dz in ((-W, 0.5 * W), (0, -0.12 * W), (W, 0.5 * W)):
                V.append((x * math.cos(a) - u * math.sin(a), x * math.sin(a) + u * math.cos(a), z + dz))
        F += [
            (i0 + 3 * s + j, i0 + 3 * s + j + 1, i0 + 3 * s + j + 4, i0 + 3 * s + j + 3)
            for s in range(S)
            for j in (0, 1)
        ]
        I += [0] * (2 * S)
    for k in range(3):
        a = k * 2.1
        b, t = Vector((0, 0, 0.1)), Vector((0.13 * math.cos(a), 0.13 * math.sin(a), 0.95 - 0.12 * k))
        _tube(V, F, I, _limb(b, t, rng, 0, 0.01, 4), 0.009, 0.006, 0, 5)
        for j in range(60):
            q, f = j * GA, j / 60
            p = t + Vector((0, 0, -0.26 * f))
            o = Vector((math.cos(q), math.sin(q), -0.75)).normalized()
            _tube(V, F, I, [p, p + o * (0.018 + 0.034 * f)], 0.0065, 0.0045, 1, 4)
    return gp.mesh("Src_aloe", V, F, [M["LeafAloe"], M["BloomCoral"]], "GardenSources", True, I)


def agapanthus(M):
    rng = random.Random(6)
    V, F, I = [], [], []
    for k in range(70):
        a = rng.uniform(0, 6.283)
        L, el = rng.uniform(0.35, 0.5), math.radians(rng.uniform(50, 85))
        i0 = len(V)
        p = Vector((rng.gauss(0, 0.05), rng.gauss(0, 0.05), 0))
        for s in range(6):
            t = s / 5
            e = el - 1.5 * t * t
            W = 0.013 * (1 - t**3) + 0.001
            V += [
                (p.x - W * math.sin(a), p.y + W * math.cos(a), p.z),
                (p.x + W * math.sin(a), p.y - W * math.cos(a), p.z),
            ]
            p = p + Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))) * L / 5
        F += [(i0 + 2 * s, i0 + 2 * s + 1, i0 + 2 * s + 3, i0 + 2 * s + 2) for s in range(5)]
        I += [0] * 5
    for k in range(6):
        a = k * GA
        t = Vector((0.17 * math.cos(a), 0.17 * math.sin(a), rng.uniform(0.66, 0.85)))
        _tube(V, F, I, _limb(Vector((0, 0, 0)), t, rng, 0.02, 0.01, 4), 0.006, 0.005, 0, 4)
        for j in range(46):
            z = 1 - 1.7 * (j + 0.5) / 46
            q = math.sqrt(1 - z * z)
            d = Vector((q * math.cos(j * GA), q * math.sin(j * GA), z))
            _tube(V, F, I, [t, t + d * 0.055], 0.0012, 0.0012, 0, 3)
            _tube(V, F, I, [t + d * 0.05, t + d * 0.085], 0.004, 0.013, 1, 5)
    return gp.mesh("Src_agapanthus", V, F, [M["LeafStrap"], M["BloomBlue"]], "GardenSources", True, I)


def petals(M):
    rng = random.Random(1)
    V, F = [], []
    for _ in range(5):
        x, y, a, s = rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08), rng.uniform(0, 6.28), rng.uniform(0.014, 0.024)
        i = len(V)
        c, n = math.cos(a) * s, math.sin(a) * s
        V += [
            (x - c, y - n, 0.004),
            (x + n * 0.5, y - c * 0.5, 0.008),
            (x + c, y + n, 0.005),
            (x - n * 0.5, y + c * 0.5, 0.009),
        ]
        F.append((i, i + 1, i + 2, i + 3))
    return gp.mesh("Src_petals", V, F, M["BloomJacaranda"], "GardenSources")


# plant name: maker. landscape.py calls a maker the first time a garden uses that plant.
KINDS = {
    "acacia_a": lambda M: tree(
        "acacia_a",
        [M["BarkAcacia"], M["LeafAcacia"], M["LeafAcacia"]],
        7.5,
        5.4,
        "umbrella",
        0.30,
        0.20,
        1,
        100,
        (0.80, 0.17, 190),
        (0.17, 0.045),
    ),
    "acacia_b": lambda M: tree(
        "acacia_b",
        [M["BarkAcacia"], M["LeafAcacia"], M["LeafAcacia"]],
        6.5,
        4.6,
        "umbrella",
        0.20,
        0.17,
        5,
        80,
        (0.78, 0.16, 190),
        (0.16, 0.045),
        stems=2,
        lean=0.45,
    ),
    "tall_shade": lambda M: tree(
        "tall_shade",
        [M["BarkYellow"], M["LeafAcacia"], M["LeafAcacia"]],
        9.5,
        4.2,
        "round",
        0.24,
        0.19,
        8,
        84,
        (0.80, 0.30, 150),
        (0.17, 0.05),
        flat=0.8,
    ),
    "jacaranda_a": lambda M: tree(
        "jacaranda_a",
        [M["BarkGrey"], M["LeafFern"], M["BloomJacaranda"]],
        8.0,
        3.9,
        "round",
        0.28,
        0.20,
        3,
        90,
        (0.72, 0.42, 230),
        (0.13, 0.07),
        flowers=0.80,
        flat=0.2,
    ),
    "jacaranda_b": lambda M: tree(
        "jacaranda_b",
        [M["BarkGrey"], M["LeafFern"], M["BloomJacaranda"]],
        7.4,
        3.6,
        "round",
        0.24,
        0.18,
        11,
        84,
        (0.72, 0.40, 220),
        (0.13, 0.07),
        flowers=0.62,
        flat=0.2,
    ),
    "flame_tree": lambda M: tree(
        "flame_tree",
        [M["BarkGrey"], M["LeafBroad"], M["BloomFlame"]],
        9.0,
        3.5,
        "round",
        0.30,
        0.20,
        21,
        80,
        (0.75, 0.50, 210),
        (0.20, 0.10),
        flowers=0.13,
        flat=0.3,
    ),
    "euphorbia": lambda M: euphorbia(M),
    "banana": lambda M: banana(M),
    "strelitzia": lambda M: strelitzia(M),
    "aloe": lambda M: aloe(M),
    "agapanthus": lambda M: agapanthus(M),
    "bougainvillea": lambda M: shrub(
        "bougainvillea", [M["BarkGrey"], M["LeafBroad"], M["BloomBougain"]], 0.62, 0.95, 5200, 0.050, 0.85, 2
    ),
    "hibiscus": lambda M: shrub(
        "hibiscus", [M["BarkGrey"], M["LeafBroad"], M["BloomRed"]], 0.55, 0.95, 3600, 0.062, 0.045, 7
    ),
}


SIZE = {
    "strelitzia": 0.5,
    "banana": 0.9,
    "aloe": 0.42,
    "agapanthus": 0.35,
    "bougainvillea": 0.62,
    "hibiscus": 0.55,
    "euphorbia": 1.2,
}  # ground radius at scale 1

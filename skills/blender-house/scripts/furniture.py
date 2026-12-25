"""Parametric furniture primitives. Each item is a set of boxes in local coords, rotated/translated by place()."""

import math
import housekit as hk


def _parts_bed(w=1.6, l=2.0, **_):
    return [
        ("base", (0, 0, 0.2), (w, l, 0.4), "WoodDark"),
        ("mattress", (0, 0, 0.5), (w - 0.1, l - 0.1, 0.2), "Linen"),
        ("pillowL", (-w / 4, l / 2 - 0.35, 0.65), (w / 2 - 0.15, 0.45, 0.12), "Linen"),
        ("pillowR", (w / 4, l / 2 - 0.35, 0.65), (w / 2 - 0.15, 0.45, 0.12), "Linen"),
        ("head", (0, l / 2 + 0.04, 0.55), (w + 0.2, 0.08, 1.1), "WoodDark"),
        ("nsL", (-w / 2 - 0.35, l / 2 - 0.25, 0.25), (0.5, 0.45, 0.5), "WoodDark"),
        ("nsR", (w / 2 + 0.35, l / 2 - 0.25, 0.25), (0.5, 0.45, 0.5), "WoodDark"),
    ]


def _parts_wardrobe(w=1.4, d=0.6, h=2.2, **_):
    return [("body", (0, 0, h / 2), (w, d, h), "WoodDark")]


def _parts_desk(w=1.2, d=0.6, **_):
    return [
        ("top", (0, 0, 0.72), (w, d, 0.05), "WoodDark"),
        ("body", (0, 0, 0.35), (w - 0.1, d - 0.1, 0.7), "WoodDark"),
    ]


def _parts_sofa_l(w=2.6, d=0.95, chaise=2.2, **_):
    return [
        ("seat", (0, 0, 0.25), (w, d, 0.5), "Fabric"),
        ("back", (0, -d / 2 + 0.12, 0.5), (w, 0.25, 0.4), "Fabric"),
        ("chaise", (-w / 2 + d / 2, chaise / 2 - d / 2 + 0.3, 0.25), (d, chaise, 0.5), "Fabric"),
        ("chaise_back", (-w / 2 + 0.12, chaise / 2 - d / 2 + 0.3, 0.5), (0.25, chaise, 0.4), "Fabric"),
    ]


def _parts_sofa(w=2.4, d=0.85, **_):
    return [
        ("seat", (0, 0, 0.22), (w, d, 0.44), "Fabric"),
        ("back", (0, -d / 2 + 0.11, 0.6), (w, 0.22, 0.4), "Fabric"),
        ("arm0", (-w / 2 + 0.09, 0, 0.55), (0.18, d, 0.22), "Fabric"),
        ("arm1", (w / 2 - 0.09, 0, 0.55), (0.18, d, 0.22), "Fabric"),
    ]


def _parts_shelves(w=1.4, d=0.3, h=2.2, n=5, **_):
    parts = [(f"shelf{k}", (0, 0, 0.1 + k * (h - 0.1) / (n - 1)), (w, d, 0.03), "WoodDark") for k in range(n)]
    return parts + [
        ("side0", (-w / 2 + 0.015, 0, h / 2), (0.03, d, h), "WoodDark"),
        ("side1", (w / 2 - 0.015, 0, h / 2), (0.03, d, h), "WoodDark"),
    ]


def _parts_round_table(dia=1.2, **_):
    return [
        ("round_top", (0, 0, 0.74), (dia, dia, 0.04), "WoodDark"),
        ("round_leg", (0, 0, 0.36), (0.12, 0.12, 0.72), "WoodDark"),
        ("round_foot", (0, 0, 0.015), (dia * 0.45, dia * 0.45, 0.03), "WoodDark"),
    ]


def _parts_chair(**_):
    return [
        ("seat", (0, 0, 0.42), (0.48, 0.48, 0.06), "WoodDark"),
        ("back", (0, 0.25, 0.7), (0.48, 0.05, 0.5), "WoodDark"),
        ("leg", (0, 0, 0.2), (0.36, 0.36, 0.4), "Charcoal"),
    ]


def _parts_coffee_table(w=1.1, d=0.6, **_):
    return [("top", (0, 0, 0.2), (w, d, 0.4), "WoodDark")]


def _parts_rug(w=3.6, d=3.0, **_):
    return [("rug", (0, 0, 0.012), (w, d, 0.012), "Linen")]


def _parts_tv(w=1.8, **_):
    return [
        ("unit", (0, 0, 0.2), (w, 0.4, 0.4), "WoodDark"),
        ("screen", (0, 0.05, 0.9), (w * 0.8, 0.05, 0.8), "Charcoal"),
    ]


def _parts_dining(w=1.8, d=0.9, seats=6, **_):
    parts = [("top", (0, 0, 0.74), (w, d, 0.04), "WoodDark"), ("leg", (0, 0, 0.36), (w - 0.3, 0.15, 0.72), "WoodDark")]
    per_side = seats // 2
    for i in range(per_side):
        x = -w / 2 + (i + 0.5) * w / per_side
        for s in (-1, 1):
            y = s * (d / 2 + 0.25)
            parts.append((f"chair{i}{s}", (x, y, 0.23), (0.42, 0.42, 0.46), "Fabric"))
            parts.append((f"chairback{i}{s}", (x, y + s * 0.19, 0.65), (0.42, 0.04, 0.4), "Fabric"))
    return parts


def _parts_kitchen_run(w=5.5, d=0.6, **_):
    return [
        ("run", (0, 0, 0.45), (w, d, 0.9), "WoodDark"),
        ("top", (0, 0, 0.92), (w + 0.05, d + 0.05, 0.04), "Ceramic"),
        ("sink", (-w / 4, 0, 0.942), (0.55, 0.40, 0.006), "Metal"),
        ("tap", (-w / 4, d / 2 - 0.06, 1.06), (0.025, 0.025, 0.24), "Metal"),
        ("spout", (-w / 4, d / 2 - 0.13, 1.17), (0.02, 0.16, 0.02), "Metal"),
        ("hob", (w / 4, 0, 0.943), (0.60, 0.50, 0.008), "Charcoal"),
    ]


def _parts_fridge(**_):
    return [("fridge", (0, 0, 1.0), (0.7, 0.7, 2.0), "Charcoal")]


def _parts_island(w=2.4, d=0.9, stools=3, **_):
    parts = [
        ("island", (0, 0, 0.45), (w, d, 0.9), "Charcoal"),
        ("top", (0, 0, 0.92), (w + 0.1, d + 0.1, 0.04), "Ceramic"),
    ]
    for k in range(stools):
        parts.append(
            (f"stool{k}", (-w / 2 + (k + 0.5) * w / stools, -d / 2 - 0.35, 0.33), (0.35, 0.35, 0.66), "WoodDark")
        )
    return parts


def _parts_tub(**_):
    return [("tub", (0, 0, 0.28), (1.8, 0.8, 0.56), "Ceramic"), ("water", (0, 0, 0.5), (1.6, 0.6, 0.2), "Glass")]


def _parts_vanity(w=1.2, d=0.55, **_):
    parts = [("vanity", (0, 0, 0.42), (w, d, 0.84), "WoodDark")]
    n = 2 if w >= 1.5 else 1
    for k in range(n):
        parts.append((f"basin{k}", (-w / 2 + (k + 0.5) * w / n, 0, 0.88), (0.45, 0.4, 0.1), "Ceramic"))
    return parts


def _parts_shower(w=1.0, d=1.0, **_):
    return [
        ("tray", (0, 0, 0.04), (w, d, 0.08), "Ceramic"),
        ("glass", (0, -d / 2 + 0.01, 1.05), (w, 0.01, 2.0), "Glass"),
    ]


def _parts_walkin(w=1.5, d=0.85, glass=None, out=0.0, tap=0.05, **_):
    """Walk-in shower: walls on the back and sides, open front is -Y with a fixed glass screen (`glass` metres wide).
    out = depth of a built-out tap wall on the -X side, tap = position of the shower along it."""
    g, x = glass or w * 0.6, -w / 2 + out
    return [
        ("tray", (0, 0, 0.012), (w, d, 0.012), "Ceramic"),
        ("glass", (-w / 2 + g / 2, -d / 2 + 0.02, 1.08), (g, 0.012, 2.0), "Glass"),
        ("rail", (-w / 2 + g / 2, -d / 2 + 0.02, 2.09), (g, 0.03, 0.03), "Charcoal"),
        ("post", (-w / 2 + g, -d / 2 + 0.02, 1.08), (0.025, 0.03, 2.05), "Charcoal"),
        ("riser", (x + 0.03, tap, 1.55), (0.025, 0.025, 1.2), "Charcoal"),
        ("arm", (x + 0.2, tap, 2.15), (0.36, 0.025, 0.025), "Charcoal"),
        ("rose", (x + 0.38, tap, 2.12), (0.25, 0.25, 0.02), "Charcoal"),
        ("mixer", (x + 0.03, tap, 1.1), (0.05, 0.2, 0.05), "Charcoal"),
    ]


def _parts_washer(**_):
    return [
        ("washer", (0, 0, 0.425), (0.6, 0.6, 0.85), "Ceramic"),
        ("door", (0, -0.3, 0.5), (0.4, 0.02, 0.4), "Charcoal"),
    ]


def _parts_car(l=4.5, w=1.85, **_):
    return [
        ("body", (0, 0, 0.45), (l, w, 0.6), "Charcoal"),
        ("cabin", (-0.2, 0, 1.05), (l * 0.5, w - 0.2, 0.6), "Glass"),
    ]


def _parts_wc(**_):
    return [("bowl", (0, 0, 0.2), (0.4, 0.7, 0.4), "Ceramic"), ("tank", (0, 0.2, 0.55), (0.45, 0.15, 0.35), "Ceramic")]


def _parts_lounger(**_):
    return [("seat", (0, 0, 0.2), (1.8, 0.7, 0.3), "Linen"), ("back", (0.7, 0, 0.5), (0.4, 0.7, 0.4), "Linen")]


def _parts_planter(w=1.6, **_):
    return [("pot", (0, 0, 0.3), (w, 0.5, 0.6), "Charcoal"), ("green", (0, 0, 0.75), (w - 0.2, 0.4, 0.4), "Ground")]


CATALOG = {k[7:]: v for k, v in globals().items() if k.startswith("_parts_")}


def place(item, M):
    """item = {"type": "bed", "at": [x, y], "rot": deg, ...params}"""
    kind = item["type"]
    if kind not in CATALOG:
        print("unknown furniture:", kind)
        return
    ax, ay = item["at"]
    rot = math.radians(item.get("rot", 0))
    c, s = math.cos(rot), math.sin(rot)
    params = {k: v for k, v in item.items() if k not in ("type", "at", "rot", "name")}
    base = item.get("name", kind)
    for pname, (lx, ly, lz), dims, mname in CATALOG[kind](**params):
        wx, wy = ax + lx * c - ly * s, ay + lx * s + ly * c
        if pname.startswith("round_"):  # a disc or post of this width
            r = dims[0] / 2
            ring = [(wx + r * math.cos(k * math.pi / 32), wy + r * math.sin(k * math.pi / 32)) for k in range(64)]
            hk.polygon_slab(f"{base}_{pname}", ring, lz - dims[2] / 2, dims[2], M[mname], "Furniture")
            continue
        hk.box(f"{base}_{pname}", (wx, wy, lz), dims, M[mname], "Furniture", rot)

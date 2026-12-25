"""check_spec.py: finds mistakes in <project>/house.json and draws the plan as a picture. No Blender needed.

python3 check_spec.py PROJECT            writes PROJECT/plan.svg to compare with the drawing
"""

import json
import math
import os
import re
import sys

KINDS = ("window", "door", "slider", "opening")


def signed_area(p):
    return sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p))) / 2


def inside(pts, x, y):
    hit = False
    for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            hit = not hit
    return hit


def distance_to_outline(pts, x, y):
    best = 1e9
    for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
        ex, ey = bx - ax, by - ay
        t = max(0, min(1, ((x - ax) * ex + (y - ay) * ey) / (ex * ex + ey * ey or 1)))
        best = min(best, math.hypot(x - ax - t * ex, y - ay - t * ey))
    return best


def check(spec):
    """Returns (errors, warnings), each a list of sentences."""
    bad, odd = [], []
    pts = (spec.get("exterior") or {}).get("points") or []
    if len(pts) < 3:
        return ["exterior.points needs at least 3 corners"], odd
    if signed_area(pts) < 0:
        bad.append("exterior.points must run counter-clockwise. Turn the list around and number the openings again")
    H, t = spec.get("wall_height", 3.0), spec["exterior"].get("thickness", 0.25)
    names = set()

    def openings(where, length, items):
        spans = []
        for o in items:
            tag = f"{where}, opening '{o.get('note', o.get('type', '?'))}'"
            lost = [k for k in ("offset", "width", "height") if k not in o]
            if lost:
                bad.append(f"{tag}: missing {', '.join(lost)}")
                continue
            kind = o.get("type", "window")
            if kind not in KINDS:
                bad.append(f"{tag}: type must be one of {', '.join(KINDS)}")
            a, b = o["offset"], o["offset"] + o["width"]
            if a < 0 or b > length + 0.001:
                bad.append(f"{tag}: runs from {a:.2f} to {b:.2f} m, but the wall is {length:.2f} m long")
            top = o.get("sill", 0.9 if kind == "window" else 0) + o["height"]
            if top > H:
                bad.append(f"{tag}: its top is at {top:.2f} m, above the {H:.2f} m wall")
            for c, d in spans:
                if a < d and b > c:
                    bad.append(f"{tag}: overlaps another opening in the same wall")
            spans.append((a, b))
            if not o.get("note"):
                odd.append(f"{tag}: has no note, so curtains, doors and bought models cannot refer to it")
            elif o["note"] in names:
                odd.append(f"{tag}: the note is used twice")
            names.add(o.get("note"))

    for i, (a, b) in enumerate(zip(pts, pts[1:] + pts[:1])):
        items = [o for o in spec.get("exterior_openings", []) if o.get("wall") == i]
        openings(f"outside wall {i}", math.dist(a, b), items)
    for o in spec.get("exterior_openings", []):
        if o.get("wall") not in range(len(pts)):
            bad.append(f"opening '{o.get('note')}': wall must be a number from 0 to {len(pts) - 1}")
    for i, w in enumerate(spec.get("interior", [])):
        tag = f"inside wall {i} {w.get('note', '')}".strip()
        length = math.dist(w["from"], w["to"])
        if length < 0.05:
            bad.append(f"{tag}: has no length")
        openings(tag, length, w.get("openings", []))
        for x, y in (w["from"], w["to"]):
            if distance_to_outline(pts, x, y) < min(0.05, t / 3):
                odd.append(
                    f"{tag}: ends on the outer face at ({x}, {y}). End it inside the outside wall, or it shows outside"
                )
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "furniture.py"), encoding="utf-8") as f:
        params = dict(re.findall(r"^def _parts_(\w+)\((.*?)\)", f.read(), re.M))
    types = list(params)
    for q in spec.get("furniture", []):
        if q.get("type") not in types:
            bad.append(f"furniture: there is no type '{q.get('type')}'. There are: {', '.join(types)}")
        elif "at" in q:
            a = [p.strip().split("=") for p in params[q["type"]].split(",") if "=" in p]
            size = {k: float(v) for k, v in a if v.replace(".", "").isdigit()}
            size.update({k: v for k, v in q.items() if k in size})
            w = size.get("w", size.get("dia", 0.4))
            d = size.get("d", size.get("l", size.get("dia", 0.4)))
            c, s, (x, y) = math.cos(math.radians(q.get("rot", 0))), math.sin(math.radians(q.get("rot", 0))), q["at"]
            ends = [(x + u * c - v * s, y + u * s + v * c) for u in (-w / 2, w / 2) for v in (-d / 2, d / 2)]
            if inside(pts, x, y) and not all(inside(pts, *e) for e in ends):
                odd.append(
                    f"furniture {q.get('name', q['type'])} at {q['at']}: reaches through an outside wall ({w} x {d} m)"
                )
        else:
            bad.append(f"furniture {q['type']}: needs \"at\": [x, y]")
    if not spec.get("rooms"):
        odd.append("no rooms: skirting, tiles, automatic lights and inside views need them")
    return bad, odd


def draw(spec, path, scale=60, margin=60):
    pts = [tuple(p) for p in spec["exterior"]["points"]]
    boxes = [s for s in spec.get("site", []) if s["dims"][0] > 1 and s["dims"][2] < 0.3 and s["center"][2] < 0.5]
    X = [p[0] for p in pts] + [s["center"][0] + k * s["dims"][0] / 2 for s in boxes for k in (-1, 1)]
    Y = [p[1] for p in pts] + [s["center"][1] + k * s["dims"][1] / 2 for s in boxes for k in (-1, 1)]
    x0, y1, out = min(X), max(Y), []
    P = lambda x, y: f"{margin + (x - x0) * scale:.1f},{margin + (y1 - y) * scale:.1f}"

    def poly(p, fill, stroke="none"):
        out.append(f'<polygon points="{" ".join(P(*q) for q in p)}" fill="{fill}" stroke="{stroke}"/>')

    def line(a, b, w=1.5, dash=""):
        (ax, ay), (bx, by) = P(*a).split(","), P(*b).split(",")
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        out.append(f'<line x1="{ax}" y1="{ay}" x2="{bx}" y2="{by}" stroke="#222" stroke-width="{w}"{extra}/>')

    def text(x, y, s, size=13, colour="#222", turn=0):
        s = str(s).replace("&", "&amp;").replace("<", "&lt;")
        px, py = P(x, y).split(",")
        spin = f' transform="rotate({turn:.0f} {px} {py})"' if turn else ""
        out.append(f'<text x="{px}" y="{py}" font-size="{size}" text-anchor="middle" fill="{colour}"{spin}>{s}</text>')

    def wall(a, b, t, shift, items):
        L = math.dist(a, b)
        dx, dy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        at = lambda u, v: (a[0] + dx * u - dy * (v + shift), a[1] + dy * u + dx * (v + shift))
        poly([at(0, 0), at(L, 0), at(L, t), at(0, t)], "#222")
        for o in items:
            u0, u1, kind = o["offset"], o["offset"] + o["width"], o.get("type", "window")
            poly([at(u0, -0.01), at(u1, -0.01), at(u1, t + 0.01), at(u0, t + 0.01)], "#fff")
            if o.get("folding"):  # folding glass doors: a zigzag beside the start of the opening
                n = o.get("panels", 4)
                leaf = o["width"] / n
                zig = [at(u0 + 0.12 * k, t / 2 - (leaf * 0.95 if k % 2 else 0)) for k in range(n + 1)]
                for q0, q1 in zip(zig, zig[1:]):
                    line(q0, q1, 2)
            elif kind == "door":
                end, side = o.get("hinge", "start") == "end", 1 if o.get("swing", "in") == "in" else -1
                h, f = (u1 if end else u0), (t if side > 0 else 0)
                line(at(h, f), at(h, f + side * o["width"]), 2)
                arc = [k * math.pi / 16 for k in range(9)]
                p = [
                    at(h + (-1 if end else 1) * o["width"] * math.sin(q), f + side * o["width"] * math.cos(q))
                    for q in arc
                ]
                for q0, q1 in zip(p, p[1:]):
                    line(q0, q1, 0.8)
            elif kind == "opening":
                line(at(u0, 0), at(u1, 0), 1, "4,3")
                line(at(u0, t), at(u1, t), 1, "4,3")
            else:
                for v in (0.02, t / 2, t - 0.02):
                    line(at(u0, v), at(u1, v), 1.2)

    for s in boxes:
        (cx, cy), (w, d) = s["center"][:2], s["dims"][:2]
        poly(
            [(cx - w / 2, cy - d / 2), (cx + w / 2, cy - d / 2), (cx + w / 2, cy + d / 2), (cx - w / 2, cy + d / 2)],
            "#eee",
            "#999",
        )
    poly(pts, "#fdfaf4")
    t = spec["exterior"].get("thickness", 0.25)
    for i, (a, b) in enumerate(zip(pts, pts[1:] + pts[:1])):
        wall(a, b, t, 0, [o for o in spec.get("exterior_openings", []) if o.get("wall") == i])
        L = math.dist(a, b)
        c = pts[(i + 2) % len(pts)]
        M = math.dist(b, c)
        n1, n2 = (-(b[1] - a[1]) / L * t, (b[0] - a[0]) / L * t), (-(c[1] - b[1]) / M * t, (c[0] - b[0]) / M * t)
        if n1[0] * n2[1] - n1[1] * n2[0] < 0:  # the two walls leave a gap at a corner that points inwards
            far = (b[0] + n1[0] + n2[0], b[1] + n1[1] + n2[1])
            poly([b, (b[0] + n1[0], b[1] + n1[1]), far, (b[0] + n2[0], b[1] + n2[1])], "#222")
        turn = -math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        turn = (turn + 90) % 180 - 90  # never upside down
        nx, ny = (b[1] - a[1]) / L * 0.28, -(b[0] - a[0]) / L * 0.28
        text((a[0] + b[0]) / 2 + nx, (a[1] + b[1]) / 2 + ny, f"wall {i}: {L:.2f} m", 12, "#b0452a", turn)
    for w in spec.get("interior", []):
        wall(w["from"], w["to"], w.get("thickness", 0.12), -w.get("thickness", 0.12) / 2, w.get("openings", []))
    for r in spec.get("rooms", []):
        a, b, c, d = r["rect"]
        text((a + c) / 2, (b + d) / 2, r["name"], 16)
        text((a + c) / 2, (b + d) / 2 - 0.32, f"{c - a:.2f} x {d - b:.2f} m", 12, "#666")
    W, Hh = (max(X) - x0) * scale + 2 * margin, (y1 - min(Y)) * scale + 2 * margin
    with open(path, "w", encoding="utf-8") as f:
        f.write(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{Hh:.0f}" viewBox="0 0 {W:.0f} {Hh:.0f}" font-family="Helvetica, Arial, sans-serif">'
            f'<rect width="100%" height="100%" fill="#fff"/>{"".join(out)}</svg>\n'
        )


def main(project):
    path = os.path.join(project, "house.json")
    try:
        with open(path, encoding="utf-8") as f:
            spec = json.load(f)
    except FileNotFoundError:
        raise SystemExit(f"There is no house.json in {project}")
    except json.JSONDecodeError as e:
        raise SystemExit(f"{path} is not valid JSON: line {e.lineno}, {e.msg}")
    bad, odd = check(spec)
    for s in bad:
        print("ERROR  ", s)
    for s in odd:
        print("WARNING", s)
    if not bad:
        out = os.path.join(project, "plan.svg")
        draw(spec, out)
        print("PLAN   ", out)
    print("RESULT ", "has errors" if bad else "ok", f"({len(bad)} errors, {len(odd)} warnings)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(os.path.abspath(os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else "."))))

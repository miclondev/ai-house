"""walk.py: walkthrough film of <project>/house.blend. Never saves the design file.

    blender -b --factory-startup PROJECT/house.blend --python walk.py -- PROJECT --check
    blender -b --factory-startup PROJECT/house.blend --python walk.py -- PROJECT [--size 480x270] [--samples 16] [--fps 24]
        [--every N] [--shots a,b] [--limit N] [--out FOLDER]

<project>/film.json:
{"open_doors": true, "shots": [{"name": "arrival", "lens": 24, "exposure": [0, 0.3], "white": [6500, 6000],
   "keys": [[x, y, look x, look y, seconds since the key before, eye height, look height], ...]}]}     the two heights are optional
Frames already on disk are left alone, so a long film can be stopped and continued. Each size has its own frames folder.
"""

import argparse
import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import project as pj

EYE, LOOK = 1.55, 1.4


def path_at(keys, t):
    """Smooth path through the keys with a slow start and stop; t from 0 to 1. Returns x, y, z, yaw, pitch."""
    T = [0.0]
    for k in keys[1:]:
        T.append(T[-1] + k[4])
    D = T[-1]
    e = min(1.0, D / 3)  # ease in and out over about a second
    ease = lambda s: s * s / (2 * e) if s < e else s - e / 2
    u = t * D
    u = ease(u) if u <= D / 2 else (D - e) - ease(D - u)
    u *= D / (D - e)
    i = min(len(keys) - 2, next((j for j in range(len(keys) - 1) if u <= T[j + 1]), len(keys) - 2))
    h = T[i + 1] - T[i]
    s, P = (u - T[i]) / h, []
    for k in keys:  # turn by angle, always the short way round, so the view never whips
        z, lz = k[5] if len(k) > 5 else EYE, k[6] if len(k) > 6 else LOOK
        a, d = math.atan2(k[3] - k[1], k[2] - k[0]), math.hypot(k[2] - k[0], k[3] - k[1])
        if P:
            a = P[-1][3] + (a - P[-1][3] + math.pi) % (2 * math.pi) - math.pi
        P.append((k[0], k[1], z, a, math.atan2(lz - z, d)))

    def slope(j, c):
        a, b = max(j - 1, 0), min(j + 1, len(keys) - 1)
        return (P[b][c] - P[a][c]) / (T[b] - T[a])

    h00, h10 = 2 * s**3 - 3 * s * s + 1, s**3 - 2 * s * s + s
    h01, h11 = 3 * s * s - 2 * s**3, s**3 - s * s
    return [h00 * P[i][c] + h10 * h * slope(i, c) + h01 * P[i + 1][c] + h11 * h * slope(i + 1, c) for c in range(5)]


def frames_folder(project, size, fps, every):
    """A folder of its own for every size, so that draft frames never get into the final film."""
    name = f"frames_{size[0]}x{size[1]}_{fps}fps" + (f"_every{every}" if every > 1 else "")
    return os.path.join(project, "film", name)


def frame_count(shot, fps):
    return round(sum(k[4] for k in shot["keys"][1:]) * fps)


def open_doors(names=True):
    """names = True opens every built-in door, or give a list of door notes."""
    want = None if names is True else {"Leaf_" + n.replace(" ", "_") for n in names}
    for o in bpy.data.objects:
        if o.name.startswith("Leaf_") and (want is None or o.name in want):
            o.rotation_euler[2] += o.get("swing", 1) * math.radians(88)
    bpy.context.view_layer.update()


NOT_SOLID = ("Lawn", "Meadow", "Bed_", "Mound", "FallenFlowers", "EntryBed", "Skirt", "Label")


def top_parent(o):
    while o.parent:
        o = o.parent
    return o.name


def check(shots, fps, clearance=0.27, plant_clearance=0.45):
    """Walk the route without making pictures. Rays in 16 directions at several heights find everything the camera would brush
    against: walls, furniture, doors, and also plants. Prints one line per shot; returns the number of shots with hits.
    """
    for o in bpy.data.objects:
        if o.name.startswith(NOT_SOLID):
            o.hide_viewport = True
    bpy.context.view_layer.update()
    dg, sc, bad_shots = bpy.context.evaluated_depsgraph_get(), bpy.context.scene, 0
    ways = [Vector((math.cos(k * math.pi / 8), math.sin(k * math.pi / 8), 0)) for k in range(16)]
    for shot in shots:
        N, hits, speed, turn, last = max(frame_count(shot, fps), 2), {}, 0.0, 0.0, None
        step = max(1, fps // 6)
        for f in range(0, N, step):
            x, y, z, a, _ = path_at(shot["keys"], f / (N - 1))
            if last:
                speed = max(speed, math.hypot(x - last[0], y - last[1]) * fps / step)
                turn = max(turn, abs(math.degrees(a - last[2])) * fps / step)
            last = (x, y, a)
            for h in (0.35, 0.8, 1.2, z) if z < 2 else (z,):
                for d in ways:
                    ok, at, _, _, o, _ = sc.ray_cast(dg, Vector((x, y, h)), d, distance=max(clearance, plant_clearance))
                    if not ok or o.hide_render:
                        continue
                    far, name = (at - Vector((x, y, h))).length, top_parent(o)
                    if far < (plant_clearance if name.startswith(("Plant", "Tree")) else clearance):
                        first, near = hits.get(name, (round(f / fps, 1), 9.0))
                        hits[name] = (first, round(min(near, far), 2))
        bad_shots += bool(hits)
        print(f"SHOT {shot['name']}: {N / fps:.1f} s, fastest {speed:.2f} m/s, quickest turn {turn:.0f} degrees/s")
        for name, (sec, near) in hits.items():
            print(f"   TOO CLOSE to {name}: {near} m, first at {sec} s")
    total = sum(frame_count(s, fps) for s in shots)
    print(
        "ROUTE",
        "CLEAR" if not bad_shots else f"HAS PROBLEMS in {bad_shots} shots",
        f"- {total} frames, {total / fps:.0f} s",
    )
    return bad_shots


def same_house(project, out, q):
    """Frames of two different builds must not end up in one film."""
    blend, route = os.path.join(project, "house.blend"), os.path.join(project, "film.json")
    now = [round(os.path.getmtime(p), 1) for p in (blend, route)] + [q.samples]
    note = os.path.join(out, "made_from.json")
    old = pj.read(out, "made_from.json", now)
    if old != now and not q.keep_old:
        raise SystemExit(
            f"The frames in {out} were made from an earlier house, route or sample count. "
            "Move that folder away to make the film again, or add --keep-old to continue with them."
        )
    os.makedirs(out, exist_ok=True)
    with open(note, "w") as f:
        json.dump(now, f)


def film(project, cfg, shots, q):
    import realism
    import render_views

    cam, device = render_views.prepare(q.size, q.samples, q.cpu)
    sc, look = bpy.context.scene, pj.read(project, "views.json")
    realism.apply(project, pj.read(project, "house.json"), look)
    vs, made, t0 = sc.view_settings, 0, time.time()
    cam.data.dof.use_dof = False
    cam.data.clip_start, cam.data.clip_end = 0.05, 5000
    out = os.path.abspath(os.path.expanduser(q.out))
    same_house(project, out, q)
    print("DEVICE", device, flush=True)
    for n, shot in enumerate(shots, 1):
        N = frame_count(shot, q.fps)
        folder = os.path.join(out, f"{q.order[shot['name']]:02d}_{shot['name']}")
        os.makedirs(folder, exist_ok=True)
        e, w = shot.get("exposure", [0.3, 0.3]), shot.get("white", [6000, 6000])
        for i, f in enumerate(range(0, N, q.every)):
            final = os.path.join(folder, f"{i:04d}.png")
            if os.path.exists(final):
                continue
            if q.limit and made >= q.limit:
                print("LIMIT reached", flush=True)
                return
            t = f / max(N - 1, 1)
            x, y, z, yaw, pitch = path_at(shot["keys"], t)
            cam.location, cam.rotation_euler = (x, y, z), (math.pi / 2 + pitch, 0, yaw - math.pi / 2)
            cam.data.lens = shot.get("lens", 22)
            s = t * t * (3 - 2 * t)
            vs.exposure = e[0] + (e[1] - e[0]) * s
            if hasattr(vs, "use_white_balance"):
                vs.use_white_balance, vs.white_balance_temperature = True, w[0] + (w[1] - w[0]) * s
            sc.cycles.seed = f
            part, t1 = os.path.join(folder, f"part_{i:04d}.png"), time.time()
            sc.render.filepath = part
            bpy.ops.render.render(write_still=True)
            os.replace(part, final)
            made += 1
            print("FRAME", shot["name"], i, round(time.time() - t1, 1), "s", flush=True)
    print("FRAMES DONE", made, "new, in", round(time.time() - t0), "s", out, flush=True)


if __name__ == "__main__":
    import render_views

    a = argparse.ArgumentParser(prog="walk.py")
    a.add_argument("project")
    a.add_argument("--check", action="store_true")
    a.add_argument("--size", type=render_views.size_of, default=(480, 270))
    a.add_argument("--samples", type=int, default=16)
    a.add_argument("--fps", type=int, default=24)
    a.add_argument("--every", type=int, default=1, help="only every n-th frame, for a quick look")
    a.add_argument("--shots", default="")
    a.add_argument("--limit", type=int, default=0, help="stop after this many new frames")
    a.add_argument("--out", default="", help="folder for the frames")
    a.add_argument("--keep-old", action="store_true", help="go on with frames of an earlier build")
    a.add_argument("--cpu", action="store_true")
    q = a.parse_args(pj.args_after_dashes())
    project = os.path.abspath(os.path.expanduser(q.project))
    cfg = pj.read(project, "film.json")
    if not cfg.get("shots"):
        raise SystemExit(f"There is no film.json with shots in {project}")
    q.order = {s["name"]: i for i, s in enumerate(cfg["shots"], 1)}
    want = [n for n in q.shots.split(",") if n] or list(q.order)
    wrong = [n for n in want if n not in q.order]
    if wrong:
        raise SystemExit(f"Unknown shots {wrong}. This film has: {', '.join(q.order)}")
    shots = [s for s in cfg["shots"] if s["name"] in want]
    if cfg.get("open_doors", True):
        open_doors(cfg.get("open_doors", True))
    if q.check:
        check(shots, q.fps)
    else:
        q.out = q.out or frames_folder(project, q.size, q.fps, q.every)
        film(project, cfg, shots, q)

"""views.py: cameras for the pictures. Views come from <project>/views.json; without them a useful set is made from the house."""

import math

import bpy
from mathutils import Vector


def auto_views(spec):
    """Outside from the front, two corners, the back and above, plus one view in every room listed in house.json."""
    pts = spec["exterior"]["points"]
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    cx, cy, w, d = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
    far = max(w, d)
    out = {
        "front": {"eye": [cx, y0 - far * 0.95, 1.6], "look": [cx, y0], "lens": 26, "shift": 0.02},
        "front_left": {"eye": [x0 - far * 0.45, y0 - far * 0.65, 1.6], "look": [cx, cy], "lens": 26, "shift": 0.02},
        "front_right": {"eye": [x1 + far * 0.45, y0 - far * 0.65, 1.6], "look": [cx, cy], "lens": 26, "shift": 0.02},
        "back": {"eye": [x0 - far * 0.35, y1 + far * 0.7, 1.6], "look": [cx, cy], "lens": 26, "shift": 0.02},
        "from_above": {"eye": [x0 - far * 0.6, y0 - far * 0.9, far * 0.75], "look": [cx, cy, 0], "lens": 30},
    }
    for v in out.values():
        v["group"] = "outside"
    for r in [r for r in spec.get("rooms", []) if r.get("inside", True)]:
        name = "".join(c if c.isalnum() else "_" for c in r["name"].lower())
        while name in out:  # a room called "Back", or two called "Bedroom"
            name += "_room"
        out[name] = {"room": r["rect"], "lens": 18, "group": "inside"}
    return out


def plan_view(spec):
    """Straight down with the roof off and the room names on, to lay beside the drawing."""
    pts = spec["exterior"]["points"]
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    return {"plan": [(x0 + x1) / 2, (y0 + y1) / 2], "size": [x1 - x0 + 2, y1 - y0 + 2], "group": "plan"}


def plan_marks(spec):
    """For the plan view only: coloured marks above the walls for every opening, and the room names above the furniture.
    Windows blue, doors orange with a line where the open leaf stands, plain openings white. Returns the new objects."""
    import bk_assets as bk
    import housekit as hk
    import materials as mt

    H, made = spec.get("wall_height", 3.0) + 0.02, []
    colours = {
        "window": (0.05, 0.35, 1.0),
        "door": (1.0, 0.25, 0.02),
        "opening": (1, 1, 1),
        "plate": (0.01, 0.01, 0.01),
    }
    m = {}
    for k, c in colours.items():
        m[k] = bpy.data.materials.new("Plan_" + k)
        m[k].use_nodes = True
        mt.emitter(m[k], c, 1)

    def flat(at, size, mat, angle=0.0, z=H):
        made.append(hk.box("PlanMark", (*at, z), (*size, 0.01), mat, "Labels", angle))

    for o in bk.opening_transforms(spec):
        kind = "window" if o.get("type", "window") in ("window", "slider") or o.get("folding") else o["type"]
        flat(o["center"], (o["width"], o["wall_t"] * 1.1), m[kind], o["angle"])
        if kind == "door":
            d = Vector((math.cos(o["angle"]), math.sin(o["angle"])))
            n = Vector((-d.y, d.x)) * (1 if o.get("swing", "in") == "in" else -1)
            hinge = Vector(o["center"]) + d * o["width"] / 2 * (1 if o.get("hinge", "start") == "end" else -1)
            flat(hinge + n * (o["wall_t"] + o["width"]) / 2, (0.06, o["width"]), m[kind], o["angle"])
    for o in [o for o in bpy.data.objects if o.name.startswith("Label_")]:
        o.location.z = H + 0.04
        o.data.materials.clear()
        o.data.materials.append(m["opening"])
        bpy.context.view_layer.update()
        flat(o.location.xy, (o.dimensions.x + 0.25, o.dimensions.y + 0.2), m["plate"], 0.0, H + 0.02)
    return made


def all_views(spec, cfg):
    return cfg.get("views") or auto_views(spec)


def _free(eye, target):
    """How far one can see from here towards the target, or 0 when something stands right around the camera."""
    sc, dg = bpy.context.scene, bpy.context.evaluated_depsgraph_get()
    for k in range(12):
        a = k * math.pi / 6
        if sc.ray_cast(dg, eye, Vector((math.cos(a), math.sin(a), 0)), distance=0.22)[0]:
            return 0.0
    d = (target - eye).normalized()
    total = 0.0
    for turn in (-0.45, -0.2, 0, 0.2, 0.45):
        for tilt in (-0.35, 0):
            r = Vector((d.x * math.cos(turn) - d.y * math.sin(turn), d.x * math.sin(turn) + d.y * math.cos(turn), tilt))
            hit = sc.ray_cast(dg, eye, r.normalized(), distance=30)
            total += min((hit[1] - eye).length, 8) if hit[0] else 8
    return total


def room_view(rect):
    """The best of the four corners of a room: free around the camera and the longest open view."""
    x0, y0, x1, y1 = rect
    mid, best = Vector(((x0 + x1) / 2, (y0 + y1) / 2, 1.2)), None
    for inset in (0.35, 0.7, 1.0):
        for sx, sy in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            eye = Vector((sx + math.copysign(inset, mid.x - sx), sy + math.copysign(inset, mid.y - sy), 1.5))
            score = _free(eye, mid)
            if score and (best is None or score > best[0]):
                best = (score, eye)
        if best:
            break
    eye = best[1] if best else Vector((mid.x, mid.y, 1.5))
    return [round(c, 2) for c in eye], [round(2 * mid.x - eye.x, 2), round(2 * mid.y - eye.y, 2)]


def aim(cam, v):
    """Level camera like a photographer's when "look" is [x, y]; pointed straight at it when "look" is [x, y, z]."""
    if "plan" in v:
        r = bpy.context.scene.render
        cam.location, cam.rotation_euler = (*v["plan"], 40), (0, 0, 0)
        cam.data.type, cam.data.sensor_fit = "ORTHO", "HORIZONTAL"
        cam.data.ortho_scale = max(v["size"][0], v["size"][1] * r.resolution_x / r.resolution_y)
        cam.data.shift_y, cam.data.clip_end, cam.data.dof.use_dof = 0, 5000, False
        return
    cam.data.type = "PERSP"
    if "room" in v:
        v["eye"], v["look"] = room_view(v["room"])
    e, t = Vector(v["eye"]), v["look"]
    cam.location = e
    if len(t) == 3:
        cam.rotation_euler = (Vector(t) - e).to_track_quat("-Z", "Y").to_euler()
    else:
        cam.rotation_euler = (math.pi / 2, 0, math.atan2(t[1] - e.y, t[0] - e.x) - math.pi / 2)
    d = cam.data
    d.lens, d.shift_y, d.clip_start, d.clip_end = v.get("lens", 24), v.get("shift", 0.0), 0.05, 5000
    d.dof.use_dof = "focus" in v
    if "focus" in v:
        d.dof.focus_distance, d.dof.aperture_fstop = v["focus"], v.get("fstop", 5.6)


def expose(v, cfg):
    """Exposure in stops and white balance in kelvin, per view or for all outside / inside views."""
    group = "inside" if "room" in v or str(v.get("group", "")).startswith("inside") else "outside"
    base = {"outside": [0.0, 6500], "inside": [1.0, 4600], **cfg.get("exposure", {})}[group]
    if "plan" in v:
        base = [1.0, 6500]
    vs = bpy.context.scene.view_settings
    vs.exposure = v.get("exposure", base[0])
    if hasattr(vs, "use_white_balance"):
        vs.use_white_balance = True
        vs.white_balance_temperature = v.get("white", base[1])

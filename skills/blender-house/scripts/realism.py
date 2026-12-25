"""realism.py: the realistic layer. It is added to the opened copy of the house when a picture or film is made and is never saved
into the design file. It needs no downloads:
  - daylight or evening light with sun and sky that match (light in views.json)
  - window glass that lets light through and mirrors the sky with the same strength on both faces
  - leaves with light shining through, sills under the windows
Better still with your own files: a sky picture (light.sky) and photographed surfaces (textures.json)."""

import bpy
import json
import math
import os
from mathutils import Vector
import bk_assets as bk
import materials as mt

LIGHTS = (
    {  # azimuth = compass direction of the sun (0 north = +y, 90 east = +x), elevation in degrees above the horizon
        "day": {"azimuth": 215, "elevation": 38, "sun": 3.5, "sun_colour": [1.0, 0.95, 0.88], "strength": 0.05},
        "late": {"azimuth": 245, "elevation": 14, "sun": 3.0, "sun_colour": [1.0, 0.74, 0.46], "strength": 0.05},
        "evening": {"azimuth": 265, "elevation": 3, "sun": 0.25, "sun_colour": [1.0, 0.7, 0.5], "strength": 0.35},
    }
)


def light(cfg, project="."):
    """Sun and sky from views.json "light": {"time": "day" | "late" | "evening", plus any value of LIGHTS to change}.
    "sky" = an equirectangular .exr or .hdr picture in the project; "sky_sun_u" = where the sun sits in it, 0 to 1."""
    c = {**LIGHTS[cfg.get("time", "day")], **cfg}
    sc, az, el = bpy.context.scene, math.radians(c["azimuth"]), math.radians(c["elevation"])
    d = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
    sun = bpy.data.objects.get("Sun")
    if sun is None:
        sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
        sc.collection.objects.link(sun)
    sun.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    sun.data.energy, sun.data.color, sun.data.angle = c["sun"], c["sun_colour"], math.radians(c.get("softness", 1.0))
    if c.get("sky"):
        path = c["sky"] if os.path.isabs(c["sky"]) else os.path.join(project, c["sky"])
        if os.path.exists(path):
            sky_picture(sc, path, az, c.get("sky_sun_u", 0.5), c.get("sky_strength", 1.0))
            return "sky picture"
        print("SKY PICTURE MISSING, using the built-in sky:", path)
    if cfg.get("time") == "evening":
        mt.dusk_world(sc, c["strength"])
    else:
        mt.sky_world(sc, c["elevation"], c["azimuth"], c["strength"])
    return "built-in sky"


def sky_picture(sc, path, az, u, strength):
    w = bpy.data.worlds.new("SkyPicture")
    sc.world = w
    w.use_nodes = True
    t = w.node_tree
    t.nodes.clear()
    n = lambda k: t.nodes.new("ShaderNode" + k)
    out, bg, env, mp, tc = n("OutputWorld"), n("Background"), n("TexEnvironment"), n("Mapping"), n("TexCoord")
    env.image = bpy.data.images.load(path, check_existing=True)
    # an environment picture shows direction angle a (from +x, turning left) at u = 0.5 - a / 2 pi
    mp.inputs["Rotation"].default_value[2] = -((math.pi / 2 - az) + (u - 0.5) * 2 * math.pi)
    bg.inputs["Strength"].default_value = strength
    t.links.new(tc.outputs["Generated"], mp.inputs[0])
    t.links.new(mp.outputs[0], env.inputs[0])
    t.links.new(env.outputs[0], bg.inputs[0])
    t.links.new(bg.outputs[0], out.inputs[0])


class Tree:
    """Small helper: rebuilds a material and wires nodes in one line each."""

    def __init__(self, name):
        self.m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.t.nodes.clear()
        self.out = self.t.nodes.new("ShaderNodeOutputMaterial")
        self.b = self.n("BsdfPrincipled")
        self.link(self.b.outputs[0], self.out.inputs[0])
        self.pos = self.n("NewGeometry").outputs["Position"]

    def n(self, kind, **kw):
        x = self.t.nodes.new("ShaderNode" + kind)
        for k, v in kw.items():
            setattr(x, k, v)
        return x

    def link(self, a, b):
        self.t.links.new(a, b)

    def put(self, sock, v):
        if hasattr(v, "is_output") or isinstance(v, bpy.types.NodeSocket):
            self.link(v, sock)
        else:
            sock.default_value = v

    def math(self, op, a, b=0.0, clamp=False):
        x = self.n("Math", operation=op, use_clamp=clamp)
        self.put(x.inputs[0], a)
        self.put(x.inputs[1], b)
        return x.outputs[0]

    def map(self, v, scale, rot=(0, 0, 0), loc=(0, 0, 0)):
        x = self.n("Mapping")
        self.link(v, x.inputs[0])
        self.put(x.inputs["Scale"], scale if isinstance(scale, tuple) else (scale,) * 3)
        x.inputs["Rotation"].default_value = rot
        self.put(x.inputs["Location"], loc)
        return x.outputs[0]

    def surface(self, scale, turn=0.0):
        """Picture coordinates in metres on any flat face: along the wall and up, or x and y on floors and roofs. Made from the
        real direction of the face, so turned and stretched objects do not smear the picture."""
        nrm = self.n("SeparateXYZ")
        self.link(self.n("NewGeometry").outputs["True Normal"], nrm.inputs[0])
        pos = self.n("SeparateXYZ")
        self.link(self.pos, pos.inputs[0])
        nx, ny, nz = nrm.outputs
        x, y, z = pos.outputs
        size = self.math("MAXIMUM", self.math("SQRT", self.math("SUBTRACT", 1.0, self.math("MULTIPLY", nz, nz))), 0.001)
        along = self.math(
            "DIVIDE", self.math("SUBTRACT", self.math("MULTIPLY", y, nx), self.math("MULTIPLY", x, ny)), size
        )
        flat = self.math("GREATER_THAN", self.math("ABSOLUTE", nz), 0.7)
        choose = lambda a, b: self.math(
            "ADD", self.math("MULTIPLY", a, flat), self.math("MULTIPLY", b, self.math("SUBTRACT", 1.0, flat))
        )
        uv = self.n("CombineXYZ")
        self.link(choose(x, along), uv.inputs[0])
        self.link(choose(y, z), uv.inputs[1])
        return self.map(uv.outputs[0], scale, (0, 0, turn))

    def img(self, im, vec, data=True):
        x = self.n("TexImage", image=im)
        im.colorspace_settings.name = "Non-Color" if data else "sRGB"
        self.link(vec, x.inputs[0])
        return x.outputs[0]

    def noise(self, vec, scale, detail=4, lo=0.35, hi=0.65):
        x = self.n("TexNoise")
        self.link(vec, x.inputs["Vector"])
        x.inputs["Scale"].default_value = scale
        x.inputs["Detail"].default_value = detail
        r = self.n("MapRange")
        self.link(x.outputs["Fac"], r.inputs[0])
        r.inputs[1].default_value, r.inputs[2].default_value = lo, hi
        return r.outputs[0]

    def mul(self, col, fac_a, fac_b, by):  # col * lerp(fac_a, fac_b, by)
        r = self.n("MapRange")
        self.put(r.inputs[0], by)
        r.inputs[3].default_value, r.inputs[4].default_value = fac_a, fac_b
        x = self.n("VectorMath", operation="SCALE")
        self.put(x.inputs[0], col)
        self.link(r.outputs[0], x.inputs["Scale"])
        return x.outputs[0]

    def tint(self, col, mean, target, keep=1.0):  # scan's own variation around the wanted colour
        x = self.n("VectorMath", operation="MULTIPLY")
        self.link(col, x.inputs[0])
        x.inputs[1].default_value = [t / m for t, m in zip(target, mean)]
        if keep >= 1:
            return x.outputs[0]
        q = self.n("Mix", data_type="VECTOR")
        q.inputs[0].default_value = keep
        q.inputs[4].default_value = target
        self.link(x.outputs[0], q.inputs[5])
        return q.outputs[1]

    def bump(self, h, dist, strength=1.0, base=None):
        x = self.n("Bump")
        x.inputs["Distance"].default_value = dist
        x.inputs["Strength"].default_value = strength
        self.link(h, x.inputs["Height"])
        if base:
            self.link(base, x.inputs["Normal"])
        return x.outputs[0]

    def done(self, col, rough, nrm=None, **kw):
        self.put(self.b.inputs["Base Color"], col)
        self.put(self.b.inputs["Roughness"], rough)
        if nrm:
            self.link(nrm, self.b.inputs["Normal"])
        for k, v in kw.items():
            self.b.inputs[k.replace("_", " ")].default_value = v


def _texture_images(folder):
    """The colour, height, normal and roughness pictures in a folder, found by the usual words in their file names."""
    words = (
        ("height", ("displ", "height", "bump")),
        ("normal", ("norm", "_nor")),
        ("gloss", ("gloss",)),
        ("rough", ("rough",)),
        ("color", ("color", "colour", "diff", "albedo", "basecol", "_col")),
    )
    out = {}
    for f in sorted(os.listdir(folder)):
        if f.lower().endswith((".png", ".jpg", ".jpeg", ".tif", ".tiff", ".exr", ".webp")):
            kind = next((k for k, keys in words if any(q in f.lower() for q in keys)), None)
            if kind and kind not in out:
                out[kind] = bpy.data.images.load(os.path.join(folder, f), check_existing=True)
    return out


def _mean(im):
    """Average colour, linear, from a sample of the pixels."""
    import numpy as np

    px = np.empty(len(im.pixels), np.float32)
    im.pixels.foreach_get(px)
    c = px.reshape(-1, im.channels)[:: max(1, len(px) // im.channels // 40000), :3]
    if not im.is_float:  # file colours are sRGB
        c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    return [max(float(v), 0.01) for v in c.mean(0)]


def scan(name, folder, tile=1.5, colour=None, rough=(0.5, 0.85), bump=0.002, keep=1.0, wear=0.0, turn=0.0):
    """Photographed surface on one house material. tile = metres one picture covers; colour = "#hex" the surface should have on
    average (left out: the picture's own colour); keep = how much of the picture's variation stays; turn in degrees."""
    I = _texture_images(folder)
    if "color" not in I:
        print("TEXTURE SKIPPED, no colour picture found in", folder)
        return False
    t = Tree(name)
    vec = t.surface(1 / tile, math.radians(turn))
    raw = t.img(I["color"], vec, False)
    col = raw
    if colour:
        import interior

        col = t.tint(raw, _mean(I["color"]), interior.linear(colour), keep)
    if wear:
        col = t.mul(col, 1 - wear, 1 + wear * 0.6, t.noise(t.pos, 0.55, 6))
    r = t.n("MapRange")
    source = I.get("rough") or I.get("gloss")
    t.link(t.img(source, vec) if source else t.noise(t.pos, 4), r.inputs[0])
    r.inputs[3].default_value, r.inputs[4].default_value = rough[::-1] if "gloss" in I and "rough" not in I else rough
    t.done(col, r.outputs[0], t.bump(t.img(I["height"], vec) if "height" in I else raw, bump))
    return True


def glass(name, tint=(0.93, 0.96, 0.95), strength=1.0):
    """Window glass that lets sun and daylight through and still mirrors the sky."""
    t = Tree(name)
    tr = t.n("BsdfTransparent")
    tr.inputs[0].default_value = (*tint, 1)
    g = t.n("BsdfAnisotropic")
    g.inputs["Roughness"].default_value = 0.0
    f = t.n("Fresnel")
    t.link(
        t.math("SUBTRACT", 1.5, t.math("MULTIPLY", t.n("NewGeometry").outputs["Backfacing"], 1.5 - 1 / 1.5)),
        f.inputs[0],
    )
    lp = t.n("LightPath")
    # same mirror strength on both faces, else panes seen from the side go black
    fac = t.math(
        "MULTIPLY",
        t.math("MULTIPLY", f.outputs[0], 1.7 * strength, True),
        t.math("SUBTRACT", 1, t.math("MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"])),
    )
    w = t.n("TexNoise")
    t.link(t.pos, w.inputs["Vector"])
    w.inputs["Scale"].default_value = 1.1
    t.link(t.bump(w.outputs["Fac"], 0.004), g.inputs["Normal"])  # panes are never perfectly flat
    m = t.n("MixShader")
    t.link(fac, m.inputs[0])
    t.link(tr.outputs[0], m.inputs[1])
    t.link(g.outputs[0], m.inputs[2])
    t.link(m.outputs[0], t.out.inputs[0])


def leafy(name, a, b, through=0.35, rough=0.5):
    """Leaves and blades: every plant a little different, light shining through against the sun."""
    t = Tree(name)
    r = t.n("ObjectInfo").outputs["Random"]
    g = t.n("NewGeometry").outputs["Random Per Island"]
    f = t.math("MULTIPLY", t.math("ADD", t.math("ADD", r, g), t.noise(t.pos, 0.8)), 0.34)
    m = t.n("Mix", data_type="RGBA")
    t.link(f, m.inputs[0])
    m.inputs[6].default_value = (*a, 1)
    m.inputs[7].default_value = (*b, 1)
    t.done(m.outputs[2], rough, None, Specular_IOR_Level=0.35)
    tl = t.n("BsdfTranslucent")
    s = t.n("VectorMath", operation="MULTIPLY")
    t.link(m.outputs[2], s.inputs[0])
    s.inputs[1].default_value = (1.5, 1.6, 0.7)
    t.link(s.outputs[0], tl.inputs[0])
    x = t.n("MixShader")
    x.inputs[0].default_value = through
    t.link(t.b.outputs[0], x.inputs[1])
    t.link(tl.outputs[0], x.inputs[2])
    t.link(x.outputs[0], t.out.inputs[0])


def box(name, at, size, mat, round_=0.1, rot=0.0):
    x, y, z = [s / 2 for s in size]
    me = bpy.data.meshes.new(name)
    me.from_pydata(
        [(a * x, b * y, c * z) for c in (-1, 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
        [],
        [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)],
    )
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.location = at
    o.rotation_euler[2] = rot
    me.materials.append(mat)
    b = o.modifiers.new("b", "BEVEL")
    b.width = min(size) * round_
    b.segments = 4
    for f in me.polygons:
        f.use_smooth = True
    return o


LEAVES = {  # material: dark, light, how much light shines through, roughness
    "GrassBlade": ((0.045, 0.085, 0.018), (0.15, 0.17, 0.045), 0.35, 0.55),
    "MeadowBlade": ((0.17, 0.145, 0.075), (0.38, 0.315, 0.185), 0.30, 0.8),
    "LeafBroad": ((0.020, 0.050, 0.012), (0.07, 0.12, 0.03), 0.35, 0.5),
    "LeafStrap": ((0.028, 0.062, 0.018), (0.09, 0.14, 0.045), 0.35, 0.5),
    "LeafCover": ((0.018, 0.045, 0.012), (0.06, 0.10, 0.025), 0.35, 0.5),
    "LeafAcacia": ((0.030, 0.050, 0.014), (0.085, 0.105, 0.032), 0.35, 0.7),
    "LeafFern": ((0.035, 0.070, 0.016), (0.10, 0.15, 0.04), 0.4, 0.6),
    "LeafPaddle": ((0.035, 0.080, 0.018), (0.10, 0.17, 0.04), 0.4, 0.4),
}


def clear_glass():
    """Every window pane, also those of downloaded windows."""
    done = set()
    for o in bpy.data.objects:
        if o.type != "MESH" or o.hide_render:
            continue
        r = o
        while r.parent:
            r = r.parent
        for s in o.material_slots:
            m = s.material
            if not m or m.name in done or m.name == "GlassFrosted" or not m.node_tree:
                continue
            bought = r.name.startswith("BK_") and any(n.type == "BSDF_GLASS" for n in m.node_tree.nodes)
            if m.name == "Glass" or bought:
                glass(m.name)
                done.add(m.name)
    return sorted(done)


def sills(spec):
    white = bpy.data.materials.get("WarmWhite") or bpy.data.materials["Plaster"]
    for o in bk.opening_transforms(spec):
        if o["exterior"] and o.get("type", "window") == "window" and o["sill"] > 0.2:
            n = Vector((-math.sin(o["angle"]), math.cos(o["angle"])))
            c = Vector(o["center"]) + n * 0.01
            box(
                "Sill",
                (c.x, c.y, o["sill"] + 0.012),
                (o["width"] - 0.002, o["wall_t"] + 0.06, 0.03),
                white,
                0.1,
                o["angle"],
            )


def apply(project, spec, views):
    """Everything, on the open copy. Returns a short report."""
    for n, v in LEAVES.items():
        if n in bpy.data.materials:
            leafy(n, *v)
    report = {"glass": clear_glass(), "textures": []}
    path = os.path.join(project, "textures.json")
    if os.path.exists(path):
        for name, q in json.load(open(path)).items():
            q = dict(q)
            folder = os.path.join(project, q.pop("folder"))
            if name not in bpy.data.materials:
                print("TEXTURE SKIPPED:", name, "- nothing in this house uses that material")
            elif not os.path.isdir(folder):
                print("TEXTURE SKIPPED:", name, "- there is no folder", folder)
            elif scan(name, folder, **q):
                report["textures"].append(name)
    sills(spec)
    report["light"] = light(views.get("light", {}), project)
    v = bpy.context.scene.view_settings
    v.view_transform = "AgX"
    for look in ("AgX - Medium High Contrast", "Medium High Contrast"):
        try:
            v.look = look
            break
        except TypeError:
            pass
    return report

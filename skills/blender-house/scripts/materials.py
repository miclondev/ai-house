"""Procedural PBR materials (no downloads). Textures use world-space position so nothing stretches on scaled boxes."""

import bpy


def _reset(m):
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    return nt, bsdf, geo.outputs["Position"]


def _noise(nt, pos, scale, detail=4.0, rough=0.5, distortion=0.0):
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough
    n.inputs["Distortion"].default_value = distortion
    nt.links.new(pos, n.inputs["Vector"])
    return n


def _ramp(nt, src, stops):
    r = nt.nodes.new("ShaderNodeValToRGB")
    els = r.color_ramp.elements
    while len(els) > 1:
        els.remove(els[-1])
    els[0].position, els[0].color = stops[0]
    for p, c in stops[1:]:
        e = els.new(p)
        e.color = c
    nt.links.new(src, r.inputs["Fac"])
    return r


def _bump(nt, bsdf, height, strength, distance=0.02):
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = strength
    b.inputs["Distance"].default_value = distance
    nt.links.new(height, b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])


def plaster(m, tint=(0.93, 0.92, 0.89)):
    nt, bsdf, pos = _reset(m)
    n = _noise(nt, pos, 60, 6, 0.6)
    r = _ramp(nt, n.outputs["Fac"], [(0.35, (*[c * 0.94 for c in tint], 1)), (0.65, (*tint, 1))])
    nt.links.new(r.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.85
    _bump(nt, bsdf, n.outputs["Fac"], 0.08, 0.01)


def concrete(m, tone=(0.58, 0.58, 0.56)):
    nt, bsdf, pos = _reset(m)
    n1 = _noise(nt, pos, 3, 8, 0.7)
    n2 = _noise(nt, pos, 40, 6, 0.6)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "FLOAT"
    mix.inputs["Factor"].default_value = 0.4
    nt.links.new(n1.outputs["Fac"], mix.inputs["A"])
    nt.links.new(n2.outputs["Fac"], mix.inputs["B"])
    r = _ramp(
        nt, mix.outputs["Result"], [(0.3, (*[c * 0.8 for c in tone], 1)), (0.7, (*[min(1, c * 1.1) for c in tone], 1))]
    )
    nt.links.new(r.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.9
    _bump(nt, bsdf, n2.outputs["Fac"], 0.15, 0.01)


def planks(m, dark, light, plank_len=1.2, plank_w=0.15, rough=0.45, grain_scale=8.0):
    """Wood planks: brick texture for boards (world XY), wave texture for grain."""
    nt, bsdf, pos = _reset(m)
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1 / plank_len, 1 / plank_w, 1)
    nt.links.new(pos, mapping.inputs["Vector"])
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Mortar Size"].default_value = 0.012
    brick.inputs["Color1"].default_value = (*light, 1)
    brick.inputs["Color2"].default_value = (*dark, 1)
    brick.inputs["Mortar"].default_value = (dark[0] * 0.5, dark[1] * 0.5, dark[2] * 0.5, 1)
    brick.inputs["Bias"].default_value = 0.0
    brick.offset, brick.offset_frequency = 0.5, 2
    nt.links.new(mapping.outputs["Vector"], brick.inputs["Vector"])
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type, wave.bands_direction = "BANDS", "X"
    wave.inputs["Scale"].default_value = grain_scale
    wave.inputs["Distortion"].default_value = 6.0
    wave.inputs["Detail"].default_value = 3.0
    wave.inputs["Detail Scale"].default_value = 2.0
    nt.links.new(pos, wave.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 0.35
    nt.links.new(brick.outputs["Color"], mix.inputs["A"])
    r = _ramp(nt, wave.outputs["Fac"], [(0.0, (0.75, 0.72, 0.68, 1)), (1.0, (1, 1, 1, 1))])
    nt.links.new(r.outputs["Color"], mix.inputs["B"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    _bump(nt, bsdf, brick.outputs["Fac"], 0.25, 0.01)


def stone(m, dark=(0.36, 0.36, 0.34), light=(0.54, 0.53, 0.50), course=0.2, block=0.45):
    """Split-face block cladding: horizontal courses on every vertical face (u = x + y, v = z)."""
    nt, bsdf, pos = _reset(m)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(pos, sep.inputs["Vector"])
    add = nt.nodes.new("ShaderNodeMath")
    add.operation = "ADD"
    nt.links.new(sep.outputs["X"], add.inputs[0])
    nt.links.new(sep.outputs["Y"], add.inputs[1])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(add.outputs["Value"], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Mortar Size"].default_value = 0.012
    brick.inputs["Brick Width"].default_value = block
    brick.inputs["Row Height"].default_value = course
    brick.inputs["Color1"].default_value = (*light, 1)
    brick.inputs["Color2"].default_value = (*dark, 1)
    brick.inputs["Mortar"].default_value = (0.25, 0.25, 0.24, 1)
    nt.links.new(comb.outputs["Vector"], brick.inputs["Vector"])
    n = _noise(nt, pos, 30, 4, 0.6)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 0.35
    nt.links.new(brick.outputs["Color"], mix.inputs[6])
    nt.links.new(n.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.9
    _bump(nt, bsdf, brick.outputs["Fac"], 0.4, 0.01)


def solid(m, rgb, rough=0.5, metal=0.0, noise_bump=0.0):
    nt, bsdf, pos = _reset(m)
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if noise_bump:
        n = _noise(nt, pos, 120, 4, 0.5)
        _bump(nt, bsdf, n.outputs["Fac"], noise_bump, 0.005)


def grass(m):
    nt, bsdf, pos = _reset(m)
    n = _noise(nt, pos, 2.5, 8, 0.65)
    r = _ramp(nt, n.outputs["Fac"], [(0.3, (0.30, 0.42, 0.20, 1)), (0.7, (0.48, 0.58, 0.30, 1))])
    nt.links.new(r.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.95


def glass(m):
    nt, bsdf, pos = _reset(m)
    bsdf.inputs["Base Color"].default_value = (0.85, 0.92, 0.96, 1)
    bsdf.inputs["Roughness"].default_value = 0.03
    bsdf.inputs["Transmission Weight"].default_value = 1.0
    bsdf.inputs["Alpha"].default_value = 0.4
    m.blend_method = "BLEND"
    try:
        m.surface_render_method = "BLENDED"
    except Exception:
        pass


def brickwork(
    m, dark, light, mortar, block, course, gap=0.008, axes="wall", rough=0.8, bump=0.3, mottling=0.35, offset=0.5
):
    """True-size blocks/planks/tiles in metres. axes="wall": u = x + y, v = z; "floor": u = x, v = y."""
    nt, bsdf, pos = _reset(m)
    vec = pos
    if axes == "wall":
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(pos, sep.inputs["Vector"])
        add = nt.nodes.new("ShaderNodeMath")
        add.operation = "ADD"
        nt.links.new(sep.outputs["X"], add.inputs[0])
        nt.links.new(sep.outputs["Y"], add.inputs[1])
        comb = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(add.outputs["Value"], comb.inputs["X"])
        nt.links.new(sep.outputs["Z"], comb.inputs["Y"])
        vec = comb.outputs["Vector"]
    b = nt.nodes.new("ShaderNodeTexBrick")
    b.offset, b.offset_frequency = offset, 2
    for k, v in {
        "Scale": 1.0,
        "Mortar Size": gap / 2,
        "Mortar Smooth": 0.1,
        "Bias": 0.0,
        "Brick Width": block,
        "Row Height": course,
        "Color1": (*light, 1),
        "Color2": (*dark, 1),
        "Mortar": (*mortar, 1),
    }.items():
        b.inputs[k].default_value = v
    nt.links.new(vec, b.inputs["Vector"])
    st = nt.nodes.new("ShaderNodeMapping")
    st.inputs["Scale"].default_value = (1, 9, 1) if course < 0.25 and axes == "floor" else (5, 5, 5)
    nt.links.new(pos, st.inputs["Vector"])
    n = _noise(nt, st.outputs["Vector"], 3.0, 6, 0.6)
    r = _ramp(nt, n.outputs["Fac"], [(0.3, (1 - mottling,) * 3 + (1,)), (0.7, (1, 1, 1, 1))])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    nt.links.new(b.outputs["Color"], mix.inputs[6])
    nt.links.new(r.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(b.outputs["Fac"], inv.inputs[1])
    _bump(nt, bsdf, inv.outputs["Value"], bump, 0.006)


def lawn(m):
    nt, bsdf, pos = _reset(m)
    n = _noise(nt, pos, 0.6, 8, 0.7)
    r = _ramp(nt, n.outputs["Fac"], [(0.3, (0.06, 0.13, 0.022, 1)), (0.7, (0.13, 0.23, 0.045, 1))])
    nt.links.new(r.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.95
    _bump(nt, bsdf, _noise(nt, pos, 60, 4, 0.7).outputs["Fac"], 0.5, 0.03)


def thin_glass(m, tint=(0.92, 0.96, 0.97), reflect=0.12):
    """Window glass you can see through in the viewport (the downloaded glass only shows the environment)."""
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = reflect
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (*tint, 1)
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Roughness"].default_value = 0.03
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(gl.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    m.surface_render_method = "BLENDED"


def leaf(m, dark, light, rough=0.55):
    """Foliage: colour varies per plant and across it."""
    nt, bsdf, pos = _reset(m)
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    n = _noise(nt, pos, 9, 3, 0.6)
    a = nt.nodes.new("ShaderNodeMath")
    a.operation = "MULTIPLY_ADD"
    a.inputs[1].default_value = 0.35
    nt.links.new(oi.outputs["Random"], a.inputs[0])
    nt.links.new(n.outputs["Fac"], a.inputs[2])
    r = _ramp(nt, a.outputs["Value"], [(0.35, (*dark, 1)), (0.95, (*light, 1))])
    nt.links.new(r.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough


def wood(m, dark, light, stretch=(14, 0.8, 6), rough=0.6):
    """Plain timber with long grain; stretch is small along the grain direction."""
    nt, bsdf, pos = _reset(m)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = stretch
    nt.links.new(pos, mp.inputs["Vector"])
    n = _noise(nt, mp.outputs["Vector"], 3.0, 8, 0.65, 0.4)
    r = _ramp(nt, n.outputs["Fac"], [(0.3, (*dark, 1)), (0.7, (*light, 1))])
    nt.links.new(r.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    _bump(nt, bsdf, n.outputs["Fac"], 0.12, 0.004)


def wall_boards(m, dark, light, width=0.2, start=0.15, rough=0.5):
    """Upright dark timber boards on a wall that runs along x: grain and joints follow world position, so they line up across separate boxes."""
    nt, bsdf, pos = _reset(m)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(pos, sep.inputs[0])
    com = nt.nodes.new("ShaderNodeCombineXYZ")
    sh = nt.nodes.new("ShaderNodeMath")
    sh.operation = "SUBTRACT"
    sh.inputs[1].default_value = start
    nt.links.new(sep.outputs["X"], sh.inputs[0])
    nt.links.new(sep.outputs["Z"], com.inputs["X"])
    nt.links.new(sh.outputs[0], com.inputs["Y"])
    b = nt.nodes.new("ShaderNodeTexBrick")
    b.offset = 0
    nt.links.new(com.outputs[0], b.inputs["Vector"])
    for k, v in (
        ("Color1", (0, 0, 0, 1)),
        ("Color2", (1, 1, 1, 1)),
        ("Mortar", (0.5, 0.5, 0.5, 1)),
        ("Scale", 1.0),
        ("Mortar Size", 0.0025),
        ("Mortar Smooth", 0.3),
        ("Brick Width", 8.0),
        ("Row Height", width),
    ):
        b.inputs[k].default_value = v
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (16, 16, 0.9)
    off = nt.nodes.new("ShaderNodeVectorMath")
    off.operation = "SCALE"
    off.inputs["Scale"].default_value = 9.0
    nt.links.new(b.outputs["Color"], off.inputs[0])
    nt.links.new(off.outputs[0], mp.inputs["Location"])
    nt.links.new(pos, mp.inputs["Vector"])
    n = _noise(nt, mp.outputs["Vector"], 2.6, 8, 0.65, 0.5)
    r = _ramp(nt, n.outputs["Fac"], [(0.3, (*dark, 1)), (0.72, (*light, 1))])
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    nt.links.new(b.outputs["Fac"], mx.inputs["Factor"])
    nt.links.new(r.outputs["Color"], mx.inputs[6])
    mx.inputs[7].default_value = (*[c * 0.25 for c in dark], 1)
    nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    _bump(nt, bsdf, b.outputs["Fac"], -0.5, 0.004)


def shade_fabric(m, rgb):
    """Lamp shade cloth: lit by the lamp inside it."""
    nt, bsdf, pos = _reset(m)
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = 0.95
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    tl = nt.nodes.new("ShaderNodeBsdfTranslucent")
    tl.inputs[0].default_value = (*rgb, 1)
    mx = nt.nodes.new("ShaderNodeMixShader")
    mx.inputs[0].default_value = 0.55
    nt.links.new(bsdf.outputs[0], mx.inputs[1])
    nt.links.new(tl.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.60, 0.28, 1)
    bsdf.inputs["Emission Strength"].default_value = 0.45


def patchy(m, dark, light):
    """Dry natural grassland seen from above: soft patches, no shine."""
    nt, bsdf, pos = _reset(m)
    a = _noise(nt, pos, 0.12, 8, 0.65)
    b = _noise(nt, pos, 5, 6, 0.7)
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "FLOAT"
    mx.inputs["Factor"].default_value = 0.4
    nt.links.new(a.outputs["Fac"], mx.inputs["A"])
    nt.links.new(b.outputs["Fac"], mx.inputs["B"])
    r = _ramp(nt, mx.outputs["Result"], [(0.38, (*dark, 1)), (0.62, (*light, 1))])
    nt.links.new(r.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 1
    bsdf.inputs["Specular IOR Level"].default_value = 0


def pebble(m):
    """Mostly pale river pebbles with some grey and dark ones, varied by position."""
    nt, bsdf, pos = _reset(m)
    v = nt.nodes.new("ShaderNodeTexWhiteNoise")
    s = nt.nodes.new("ShaderNodeVectorMath")
    s.operation = "SNAP"
    s.inputs[1].default_value = (0.05, 0.05, 0.5)
    nt.links.new(pos, s.inputs[0])
    nt.links.new(s.outputs[0], v.inputs["Vector"])
    r = _ramp(
        nt,
        v.outputs["Value"],
        [
            (0.0, (0.16, 0.155, 0.15, 1)),
            (0.25, (0.40, 0.385, 0.36, 1)),
            (0.6, (0.62, 0.60, 0.56, 1)),
            (1.0, (0.78, 0.76, 0.72, 1)),
        ],
    )
    nt.links.new(r.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.6


def emitter(m, rgb, strength):
    nt, bsdf, pos = _reset(m)
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Emission Color"].default_value = (*rgb, 1)
    bsdf.inputs["Emission Strength"].default_value = strength


def flame(m, strength=1.7):
    """Fire: yellow base to red tip, streaky and see-through towards the edges."""
    _reset(m)
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    tc, sep, mp = N("ShaderNodeTexCoord"), N("ShaderNodeSeparateXYZ"), N("ShaderNodeMapping")
    L(tc.outputs["Generated"], sep.inputs["Vector"])
    L(tc.outputs["Object"], mp.inputs["Vector"])
    mp.inputs["Scale"].default_value = (22, 22, 4)
    n = _noise(nt, mp.outputs["Vector"], 1.0, 4, 0.6, 0.6)
    col = _ramp(
        nt,
        sep.outputs["Z"],
        [(0.0, (1.0, 0.46, 0.05, 1)), (0.40, (1.0, 0.27, 0.008, 1)), (1.0, (0.75, 0.035, 0.002, 1))],
    )
    lw = N("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    core = _ramp(nt, lw.outputs["Facing"], [(0.05, (1, 1, 1, 1)), (0.80, (0, 0, 0, 1))])
    fade = _ramp(
        nt, sep.outputs["Z"], [(0.0, (0.75, 0.75, 0.75, 1)), (0.45, (0.6, 0.6, 0.6, 1)), (1.0, (0.05, 0.05, 0.05, 1))]
    )
    st = _ramp(nt, n.outputs["Fac"], [(0.32, (0.15, 0.15, 0.15, 1)), (0.62, (1, 1, 1, 1))])
    a = N("ShaderNodeMath")
    a.operation = "MULTIPLY"
    L(core.outputs["Color"], a.inputs[0])
    L(fade.outputs["Color"], a.inputs[1])
    b = N("ShaderNodeMath")
    b.operation = "MULTIPLY"
    L(a.outputs[0], b.inputs[0])
    L(st.outputs["Color"], b.inputs[1])
    e, tr, mix, out = (
        N("ShaderNodeEmission"),
        N("ShaderNodeBsdfTransparent"),
        N("ShaderNodeMixShader"),
        N("ShaderNodeOutputMaterial"),
    )
    L(col.outputs["Color"], e.inputs["Color"])
    e.inputs["Strength"].default_value = strength
    L(b.outputs[0], mix.inputs[0])
    L(tr.outputs[0], mix.inputs[1])
    L(e.outputs[0], mix.inputs[2])
    L(mix.outputs[0], out.inputs["Surface"])
    try:
        m.surface_render_method = "BLENDED"
    except (AttributeError, TypeError):
        pass


def dusk_world(scene, strength=1.0):
    """Overcast evening: blue-grey clouds overhead, warm glow near the horizon in the west. No download."""
    w = scene.world or bpy.data.worlds.new("World")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    L = nt.links.new
    N = nt.nodes.new
    out, bg, tc, sep = (
        N("ShaderNodeOutputWorld"),
        N("ShaderNodeBackground"),
        N("ShaderNodeTexCoord"),
        N("ShaderNodeSeparateXYZ"),
    )
    L(tc.outputs["Generated"], sep.inputs["Vector"])
    base = _ramp(
        nt,
        sep.outputs["Z"],
        [
            (0.0, (0.62, 0.42, 0.27, 1)),
            (0.10, (0.50, 0.42, 0.38, 1)),
            (0.30, (0.27, 0.31, 0.38, 1)),
            (1.0, (0.13, 0.17, 0.25, 1)),
        ],
    )
    mp = N("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.2, 1.2, 4.5)
    L(tc.outputs["Generated"], mp.inputs["Vector"])
    c = _noise(nt, mp.outputs["Vector"], 2.2, 10, 0.62, 0.6)
    cr = _ramp(nt, c.outputs["Fac"], [(0.35, (0.55, 0.55, 0.58, 1)), (0.65, (1.55, 1.5, 1.45, 1))])
    mix = N("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    L(base.outputs["Color"], mix.inputs[6])
    L(cr.outputs["Color"], mix.inputs[7])
    bg.inputs["Strength"].default_value = strength
    L(mix.outputs[2], bg.inputs["Color"])
    L(bg.outputs[0], out.inputs["Surface"])
    return w


RECIPES = {
    "Anthracite": lambda m: solid(m, (0.045, 0.042, 0.040), 0.85, 0, 0.25),
    "Granite": lambda m: concrete(m, (0.36, 0.36, 0.35)),
    "Blockwork": lambda m: brickwork(
        m, (0.24, 0.23, 0.21), (0.36, 0.35, 0.32), (0.50, 0.48, 0.44), 0.40, 0.20, 0.014, "wall", 0.9, 0.6
    ),
    "FeltDark": lambda m: solid(m, (0.018, 0.015, 0.013), 0.95, 0, 0.4),
    "WoodWall": lambda m: wall_boards(m, (0.050, 0.021, 0.010), (0.125, 0.056, 0.027)),
    "WallCream": lambda m: plaster(m, (0.791, 0.716, 0.610)),
    "CeilingWarm": lambda m: plaster(m, (0.922, 0.888, 0.823)),
    "OliveWall": lambda m: plaster(m, (0.147, 0.144, 0.073)),
    "ClayWall": lambda m: plaster(m, (0.397, 0.122, 0.050)),
    "WarmWhite": lambda m: plaster(m, (0.86, 0.83, 0.77)),
    "Paving": lambda m: brickwork(
        m, (0.50, 0.46, 0.40), (0.66, 0.62, 0.55), (0.28, 0.25, 0.21), 0.90, 0.60, 0.010, "floor", 0.8, 0.3, 0.25
    ),
    "OakFloor": lambda m: brickwork(
        m,
        (0.40, 0.27, 0.165),
        (0.52, 0.375, 0.24),
        (0.16, 0.10, 0.06),
        1.8,
        0.18,
        0.003,
        "floor",
        0.42,
        0.15,
        0.22,
        0.37,
    ),
    "TileLight": lambda m: brickwork(
        m, (0.62, 0.60, 0.56), (0.68, 0.66, 0.62), (0.40, 0.39, 0.37), 0.60, 0.60, 0.004, "floor", 0.25, 0.15, 0.10, 0.0
    ),
    "TileDark": lambda m: brickwork(
        m, (0.05, 0.05, 0.05), (0.075, 0.074, 0.072), (0.02, 0.02, 0.02), 0.60, 0.30, 0.004, "wall", 0.3, 0.15, 0.2, 0.0
    ),
    "Mulch": lambda m: solid(m, (0.05, 0.035, 0.025), 1.0, 0, 1.0),
    "Lawn": lambda m: lawn(m),
    "Plaster": lambda m: plaster(m),
    "Concrete": lambda m: concrete(m),
    "FloorLight": lambda m: planks(m, (0.55, 0.42, 0.28), (0.72, 0.58, 0.42), 1.5, 0.18, 0.4),
    "WoodDeck": lambda m: planks(m, (0.36, 0.25, 0.15), (0.50, 0.36, 0.23), 3.9, 0.19, 0.6),
    "WoodDark": lambda m: planks(m, (0.22, 0.13, 0.08), (0.32, 0.20, 0.12), 2.4, 0.6, 0.45, 12.0),
    "Charcoal": lambda m: solid(m, (0.05, 0.05, 0.06), 0.4, 0.2),
    "Metal": lambda m: solid(m, (0.7, 0.7, 0.72), 0.3, 1.0),
    "Ceramic": lambda m: solid(m, (0.95, 0.95, 0.95), 0.15),
    "Fabric": lambda m: solid(m, (0.35, 0.40, 0.45), 0.95, 0, 0.15),
    "Linen": lambda m: solid(m, (0.90, 0.90, 0.86), 0.9, 0, 0.1),
    "Ground": lambda m: grass(m),
    "Label": lambda m: solid(m, (0.1, 0.1, 0.1), 0.9),
    "Glass": lambda m: glass(m),
    "RenderDark": lambda m: solid(m, (0.11, 0.10, 0.095), 0.85, 0, 0.2),
    "Stone": lambda m: stone(m),
    "White": lambda m: solid(m, (0.94, 0.94, 0.92), 0.6),
}


def apply_procedural():
    done = []
    for name, fn in RECIPES.items():
        m = bpy.data.materials.get(name)
        if m:
            fn(m)
            done.append(name)
    return done


def sky_world(scene, sun_elevation_deg=48.0, sun_rotation_deg=215.0, strength=0.04):
    """Nishita physical sky: works in Cycles and Eevee, no HDRI download needed."""
    w = scene.world or bpy.data.worlds.new("World")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    for st in ("MULTIPLE_SCATTERING", "NISHITA", "SINGLE_SCATTERING", "HOSEK_WILKIE"):
        try:
            sky.sky_type = st
            break
        except TypeError:
            continue
    import math

    sky.sun_elevation = math.radians(sun_elevation_deg)
    sky.sun_rotation = math.radians(sun_rotation_deg)
    sky.sun_intensity = 1.0
    sky.sun_size = math.radians(1.0)
    sky.sun_disc = False  # the Sun lamp provides direct light; the sky is ambient only
    sky.altitude = 50
    bg.inputs["Strength"].default_value = strength
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return w

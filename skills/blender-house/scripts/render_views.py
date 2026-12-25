"""render_views.py: realistic still pictures of <project>/house.blend with Cycles. Never saves the .blend or any preferences.

    blender -b --factory-startup PROJECT/house.blend --python render_views.py -- PROJECT \
        [--views front,living] [--size 640x360] [--samples 32] [--out FOLDER] [--plain] [--cpu]
"""

import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import project as pj
import realism
import views


def use_gpu():
    """Switch on the first kind of graphics card this computer has. Returns its name, or CPU."""
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
        try:
            prefs.compute_device_type = kind
        except TypeError:  # not offered by this Blender
            continue
        prefs.get_devices()
        cards = [d for d in prefs.devices if d.type == kind]
        for d in prefs.devices:
            d.use = d.type == kind
        if cards:
            bpy.context.scene.cycles.device = "GPU"
            return kind
    bpy.context.scene.cycles.device = "CPU"
    return "CPU"


def prepare(size, samples, cpu=False):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    c, r = sc.cycles, sc.render
    if cpu:
        c.device, device = "CPU", "CPU"
    else:
        device = use_gpu()
    c.samples, c.use_adaptive_sampling = samples, True
    c.adaptive_threshold = 0.02 if samples < 100 else 0.008
    c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
    c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    c.sample_clamp_indirect, c.max_bounces, c.transparent_max_bounces = 6, 10, 24
    c.caustics_reflective = c.caustics_refractive = False
    r.use_persistent_data = True
    r.resolution_x, r.resolution_y, r.resolution_percentage = *size, 100
    r.image_settings.file_format = "PNG"
    for o in sc.objects:  # lamps light the room, but do not show as white discs in glass
        if o.type == "LIGHT":
            o.visible_glossy = o.visible_camera = False
    roof = bpy.context.view_layer.layer_collection.children.get("Roof")
    if roof:
        roof.exclude = False
    labels = bpy.context.view_layer.layer_collection.children.get("Labels")
    if labels:
        labels.exclude = True
    cam = bpy.data.objects.new("RenderCam", bpy.data.cameras.new("RenderCam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam, device


def size_of(text):
    w, h = text.lower().split("x")
    return int(w), int(h)


if __name__ == "__main__":
    a = argparse.ArgumentParser(prog="render_views.py")
    a.add_argument("project")
    a.add_argument("--views", default="")
    a.add_argument("--size", type=size_of, default=(640, 360))
    a.add_argument("--samples", type=int, default=32)
    a.add_argument("--out", default="")
    a.add_argument("--plain", action="store_true", help="leave the realistic layer out")
    a.add_argument("--cpu", action="store_true")
    q = a.parse_args(pj.args_after_dashes())
    project = os.path.abspath(os.path.expanduser(q.project))
    spec, cfg = pj.read(project, "house.json"), pj.read(project, "views.json")
    known = views.all_views(spec, cfg)
    want = [v for v in q.views.split(",") if v] or list(known)
    known.setdefault("plan", views.plan_view(spec))  # only made when asked for by name
    wrong = [v for v in want if v not in known]
    if wrong:
        raise SystemExit(f"Unknown views {wrong}. This project has: {', '.join(known)}")
    out = os.path.abspath(os.path.expanduser(q.out)) if q.out else os.path.join(project, "renders")
    os.makedirs(out, exist_ok=True)
    cam, device = prepare(q.size, q.samples, q.cpu)
    if not q.plain:
        print("REALISM", realism.apply(project, spec, cfg), flush=True)
    print("DEVICE", device, flush=True)
    layers = bpy.context.view_layer.layer_collection.children
    for n in want:
        for name, shown in (("Roof", False), ("Planting", False), ("Labels", True)):
            if layers.get(name):
                layers[name].exclude = shown != ("plan" in known[n])
        marks = views.plan_marks(spec) if "plan" in known[n] else []
        views.aim(cam, known[n])
        views.expose(known[n], cfg)
        bpy.context.scene.render.filepath = os.path.join(out, n + ".png")
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        for o in marks:
            bpy.data.objects.remove(o)
        print("PICTURE", n, round(time.time() - t0, 1), "s", bpy.context.scene.render.filepath, flush=True)

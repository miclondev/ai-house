"""build_house.py: the whole house from its JSON files, saved as <project>/house.blend.

From a terminal (normally through house.py):
    blender -b --factory-startup --python build_house.py -- PROJECT [--walls auto|hb|mesh] [--only-walls]
Inside an open Blender (through the Blender MCP), which shows the result live and does not save it:
    import sys; sys.path.insert(0, "<scripts folder>"); import build_house; build_house.build("<project folder>")
"""

import argparse
import importlib
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import project as pj


def _fresh(*names):
    """Load modules again, so that edits to the scripts count in a Blender that stays open."""
    return [importlib.reload(importlib.import_module(n)) for n in names]


def build(project, walls="auto", only_walls=False, replace=False):
    project = os.path.abspath(os.path.expanduser(project))
    hk, _, bk, _, _, _, _, land, inside, real, look = _fresh(
        "housekit",
        "materials",
        "bk_assets",
        "garden_parts",
        "flora",
        "terrain",
        "fittings",
        "landscape",
        "interior",
        "realism",
        "views",
    )
    other = hk.foreign_objects()
    if other and not replace and not bpy.app.background:
        raise RuntimeError(
            f"The open Blender file holds {len(other)} objects that are not from this toolkit (for example {other[:3]}). "
            "Building clears the scene. Ask the user to save it and open a new file, or pass replace=True on their word."
        )
    t0 = time.time()
    spec = pj.read(project, "house.json")
    if not spec:
        raise SystemExit(f"There is no house.json in {project}")
    report = {"walls": hk.build(spec, walls)}
    if not only_walls:
        plan, src = pj.read(project, "assets.json"), {}
        if plan:
            src = bk.load_sources(os.path.join(project, "assets", "sources.blend"))
            placed = bk.apply_plan(spec, plan, src)
            report["models"] = {"placed": len(placed["placed"]), "missing": placed["missing"], "faces": placed["faces"]}
        garden, rooms = pj.read(project, "garden.json"), pj.read(project, "interior.json")
        if garden:
            report["garden"] = land.build(spec, garden, src)
        if rooms:
            report["inside"] = inside.build(spec, rooms)
        cfg = pj.read(project, "views.json")
        report["light"] = real.light(cfg.get("light", {}), project)
        name, v = next(iter(look.all_views(spec, cfg).items()))
        cam = bpy.data.objects.new("Cam_first", bpy.data.cameras.new("Cam_first"))
        hk.coll("Site").objects.link(cam)
        look.aim(cam, v)
        bpy.context.scene.camera = cam
    labels = bpy.context.view_layer.layer_collection.children.get("Labels")
    if labels:
        labels.exclude = not only_walls
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                sp = area.spaces.active
                sp.shading.type, sp.clip_end = "MATERIAL", 5000
                sp.shading.use_scene_lights = sp.shading.use_scene_world = True
    report["seconds"] = round(time.time() - t0, 1)
    return report


if __name__ == "__main__":
    a = argparse.ArgumentParser(prog="build_house.py")
    a.add_argument("project")
    a.add_argument("--walls", default="auto", choices=["auto", "hb", "mesh"])
    a.add_argument("--only-walls", action="store_true")
    q = a.parse_args(pj.args_after_dashes())
    result = build(q.project, q.walls, q.only_walls)
    out = pj.blend_path(os.path.abspath(os.path.expanduser(q.project)))
    bpy.context.preferences.filepaths.save_version = 0  # this run only: no house.blend1 next to it
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    print("BUILT", json.dumps(result, default=str))
    print("SAVED", out)

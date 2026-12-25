"""live_view.py: a Blender window that shows <project>/house.blend and loads it again after every new build. For looking only:
anything changed by hand in that window is lost at the next build. Start it with: python3 house.py view PROJECT"""

import os
import sys

import bpy

FILE = sys.argv[sys.argv.index("--") + 1]
seen = {"time": 0.0}


def views3d():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if a.type == "VIEW_3D":
                yield a.spaces.active


def tick():
    try:
        t = os.path.getmtime(FILE)
        if t != seen["time"]:
            keep = None
            if seen["time"]:  # keep the viewer's own viewpoint
                for s in views3d():
                    r = s.region_3d
                    keep = (r.view_perspective, r.view_matrix.copy(), r.view_distance)
            bpy.ops.wm.open_mainfile(filepath=FILE, load_ui=False)
            seen["time"] = t
            for s in views3d():
                s.shading.type, s.clip_end = "MATERIAL", 5000
                s.shading.use_scene_lights = s.shading.use_scene_world = True
                s.overlay.show_overlays = False
                s.region_3d.view_perspective = "CAMERA"
                if keep and keep[0] != "CAMERA":
                    s.region_3d.view_perspective, s.region_3d.view_distance = keep[0], keep[2]
                    s.region_3d.view_matrix = keep[1]
            print("LOADED", FILE, flush=True)
    except Exception as e:  # the file may still be being written
        print("WAITING", e, flush=True)
    return 3.0


bpy.app.timers.register(tick, first_interval=1.0, persistent=True)

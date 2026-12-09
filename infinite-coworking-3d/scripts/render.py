"""Render stills from the .blend.

python render.py [scale_percent] [samples] [camera-name-substring ...]
Overhead render hides the ceiling and fixture meshes (roof cut away).
"""
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
args = sys.argv[1:]
pct = int(args[0]) if args else 100
spp = int(args[1]) if len(args) > 1 else 96
only = args[2:]
outdir = os.environ.get("RENDER_OUT", os.path.join(ROOT, "renders"))
os.makedirs(outdir, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "InfiniteCoworking_11F_v1.blend"))
sc = bpy.context.scene
sc.cycles.samples = spp
sc.render.resolution_percentage = pct
sc.render.image_settings.file_format = "PNG"
sc.cycles.device = "CPU"
try:
    sc.render.threads_mode = "AUTO"
except Exception:
    pass


def set_hidden(names, hidden):
    for n in names:
        c = bpy.data.collections.get(n)
        if c:
            c.hide_render = hidden


cams = sorted((o for o in bpy.data.objects if o.type == "CAMERA" and o.name[4:5].isdigit()),
              key=lambda o: o.name)
for cam in cams:
    if only and not any(s in cam.name for s in only):
        continue
    overhead = "Overhead" in cam.name
    set_hidden(["Ceiling", "Fixtures"], overhead)
    sc.view_settings.exposure = -0.4 if overhead else 0.0
    if overhead:
        sc.render.resolution_x, sc.render.resolution_y = 3200, int(3200 * 0.56)
    else:
        sc.render.resolution_x, sc.render.resolution_y = 1600, 900
    sc.camera = cam
    sc.render.filepath = os.path.join(outdir, cam.name.replace("CAM_", "") + ".png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", sc.render.filepath, flush=True)

"""Render a fast preview of the walkthrough camera path.
python walkthrough_preview.py [frame_step] [samples] [width]"""
import os, sys, subprocess
import bpy
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, ".."))
a = sys.argv[1:]
step = int(a[0]) if a else 20; spp = int(a[1]) if len(a) > 1 else 12; w = int(a[2]) if len(a) > 2 else 640
only = int(a[3]) if len(a) > 3 else 0
out = os.environ.get("RENDER_OUT", os.path.join(ROOT, "renders"))
fr = os.path.join(out, "walk_frames"); os.makedirs(fr, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "InfiniteCoworking_11F_v1.blend"))
sc = bpy.context.scene
sc.camera = bpy.data.objects["CAM_Walkthrough"]
sc.cycles.samples = spp
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, w * 9 // 16, 100
frames = list(range(sc.frame_start, sc.frame_end + 1, step))
if only: frames = frames[:only]
for i, f in enumerate(frames):
    sc.frame_set(f)
    sc.render.filepath = os.path.join(fr, f"f{i:04d}.png")
    bpy.ops.render.render(write_still=True)
    print("FRAME", i, len(frames), flush=True)
if not only:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "12", "-i", os.path.join(fr, "f%04d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
                    os.path.join(out, "walkthrough_preview.mp4")], check=True)
    print("VIDEO DONE")

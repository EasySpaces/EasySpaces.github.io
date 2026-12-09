"""Overlay room numbers and the walkthrough route on the overhead render (needs Pillow)."""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plan_data import P, PERIMETER, ROOMS, WALK, ZONES  # noqa

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
rd = os.path.join(ROOT, "renders")
im = Image.open(os.path.join(rd, "00_Overhead_Ortho.png")).convert("RGB")
W, H = im.size
pts = [P(x, y) for x, y, _ in PERIMETER]
xs, ys = [p[0] for p in pts], [p[1] for p in pts]
cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
scale = (max(xs) - min(xs)) * 1.04


def to_img(px, py):
    X, Y = P(px, py)
    return (W / 2 + (X - cx) / scale * W, H / 2 - (Y - cy) / scale * W)


font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
f_small = ImageFont.truetype(font_path, max(11, W // 230)) if os.path.exists(font_path) else ImageFont.load_default()
f_big = ImageFont.truetype(font_path, max(14, W // 130)) if os.path.exists(font_path) else ImageFont.load_default()


def label(img, text, x, y, font):
    d = ImageDraw.Draw(img)
    l, t, r, b = d.textbbox((0, 0), text, font=font)
    w, h = r - l, b - t
    d.rounded_rectangle((x - w / 2 - 4, y - h / 2 - 3, x + w / 2 + 4, y + h / 2 + 4), 4,
                        fill=(255, 255, 255, 215))
    d.text((x - w / 2, y - h / 2 - t), text, fill=(25, 60, 62), font=font)


lab = im.copy().convert("RGBA")
ov = Image.new("RGBA", lab.size, (0, 0, 0, 0))
for rid, name, kind, rect, *_ in ROOMS:
    x, y = to_img((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2)
    label(ov, rid, x, y, f_small)
for zid, name, kind, rect, fl in ZONES:
    x, y = to_img((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2)
    label(ov, f"{zid} {name.split('(')[0].strip()}" if zid != "SERVERY" else "Servery", x, y, f_big)
Image.alpha_composite(lab, ov).convert("RGB").save(os.path.join(rd, "00_Overhead_Labeled.png"))

wp = im.copy().convert("RGBA")
ov = Image.new("RGBA", wp.size, (0, 0, 0, 0))
d = ImageDraw.Draw(ov)
route = [to_img(x, y) for x, y in WALK]
d.line(route, fill=(20, 120, 125, 235), width=max(6, W // 300), joint="curve")
for i, (x, y) in enumerate(route[::3]):
    pass
r = max(10, W // 160)
d.ellipse((route[0][0] - r, route[0][1] - r, route[0][0] + r, route[0][1] + r), fill=(20, 120, 125, 255))
label(ov, "START / END: Elevator Lobby 11-002", route[0][0], route[0][1] + 3 * r, f_big)
Image.alpha_composite(wp, ov).convert("RGB").save(os.path.join(rd, "00_Walkthrough_Route.png"))
print("annotated")

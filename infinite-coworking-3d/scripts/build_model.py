"""Build the Infinite Coworking 11th-floor visualization model in Blender.

Run:  python build_model.py  (with the `bpy` module installed)
Writes ../InfiniteCoworking_11F_v1.blend
"""
import math
import os
import sys

import bpy  # noqa: F401  (must load before bmesh)
import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plan_data import *  # noqa

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
FT_M = 0.3048
CEIL = 9 * FT_M          # finished ceiling 9'-0" (assumed)
DOORH = 7 * FT_M         # door height 7'-0"
T_WALL = 0.12            # interior partition (~4-3/4")
T_GLASS = 0.06

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.length_unit = "METERS"

# ------------------------------------------------------------- collections
COLL = {}


def coll(path):
    if path in COLL:
        return COLL[path]
    parts = path.split("/")
    parent = scene.collection if len(parts) == 1 else coll("/".join(parts[:-1]))
    c = bpy.data.collections.new(parts[-1])
    parent.children.link(c)
    COLL[path] = c
    return c


for p in ["Architecture", "Architecture/Floors", "Architecture/Walls_Interior",
          "Architecture/Glazing_Interior", "Architecture/Doors", "Architecture/Perimeter",
          "Architecture/Core", "Architecture/Columns", "Architecture/Ceiling",
          "Architecture/Room_Markers", "Furniture", "Lighting", "Lighting/Fixtures",
          "Lighting/Ceiling_Lights", "Lighting/Task_Lights", "Lighting/Dimmable_Conference",
          "Lighting/Dimmable_Lounge", "Lighting/Daylight", "Materials", "Cameras",
          "Cameras/Stills", "Cameras/Walkthrough"]:
    coll(p)

# --------------------------------------------------------------- materials
MATS = {}


def mat(name, color, rough=0.5, metal=0.0, emit=None, emit_strength=0.0,
        transmission=0.0, noise=None, sheen=0.0):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if transmission:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if sheen:
        bsdf.inputs["Sheen Weight"].default_value = sheen
    if emit:
        bsdf.inputs["Emission Color"].default_value = (*emit, 1)
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    if noise:  # subtle procedural variation (carpet, concrete, wood)
        scale, amount, kind = noise
        tc = nt.nodes.new("ShaderNodeTexCoord")
        if kind == "wood":
            tex = nt.nodes.new("ShaderNodeTexWave")
            tex.inputs["Scale"].default_value = scale
            tex.inputs["Distortion"].default_value = 1.5
            tex.inputs["Detail"].default_value = 3.0
            nt.links.new(tc.outputs["Object"], tex.inputs["Vector"])
        else:
            tex = nt.nodes.new("ShaderNodeTexNoise")
            tex.inputs["Scale"].default_value = scale
            tex.inputs["Detail"].default_value = 8.0
            nt.links.new(tc.outputs["Object"], tex.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        c0 = [max(0, v * (1 - amount)) for v in color]
        c1 = [min(1, v * (1 + amount)) for v in color]
        ramp.color_ramp.elements[0].color = (*c0, 1)
        ramp.color_ramp.elements[1].color = (*c1, 1)
        nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    MATS[name] = m
    return m


def glass_mat(name, tint=(0.96, 0.98, 0.98), frosted=False):
    """Architectural glass: refractive to the camera, transparent to shadow
    and diffuse rays so daylight and fixture light pass through cleanly."""
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    out = [n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"][0]
    lp = nt.nodes.new("ShaderNodeLightPath")
    mx = nt.nodes.new("ShaderNodeMath")
    mx.operation = "MAXIMUM"
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs[0])
    nt.links.new(lp.outputs["Is Diffuse Ray"], mx.inputs[1])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (*tint, 1)
    gl = nt.nodes.new("ShaderNodeBsdfPrincipled")
    gl.inputs["Base Color"].default_value = (*tint, 1)
    gl.inputs["Roughness"].default_value = 0.35 if frosted else 0.0
    gl.inputs["Transmission Weight"].default_value = 1.0
    gl.inputs["IOR"].default_value = 1.05  # thin pane: avoid lens-like refraction
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mx.outputs[0], mix.inputs["Fac"])
    nt.links.new(gl.outputs[0], mix.inputs[1])
    nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    MATS[name] = m
    return m


# Palette: warm white + soft neutral paint, restrained dark accents,
# natural oak, a few muted teal details.
mat("Paint_WarmWhite", (0.86, 0.84, 0.80), 0.8)
mat("Paint_SoftNeutral", (0.70, 0.66, 0.60), 0.8)
mat("Paint_MutedTeal", (0.20, 0.36, 0.37), 0.8)
mat("Core_Charcoal", (0.16, 0.16, 0.165), 0.75)
mat("Floor_CarpetTile_Graphite", (0.16, 0.16, 0.16), 1.0, noise=(90, 0.35, "noise"))
mat("Floor_CarpetTile_Meeting", (0.22, 0.21, 0.20), 1.0, noise=(90, 0.35, "noise"))
mat("Floor_PolishedConcrete", (0.42, 0.41, 0.39), 0.35, noise=(3, 0.18, "noise"))
mat("Floor_SealedConcrete", (0.36, 0.36, 0.35), 0.55, noise=(4, 0.2, "noise"))
mat("Floor_LVT_Oak", (0.40, 0.29, 0.17), 0.45, noise=(1.5, 0.12, "wood"))
mat("Floor_Porcelain_Stone", (0.55, 0.54, 0.51), 0.3, noise=(2, 0.12, "noise"))
mat("Floor_Porcelain_Lobby", (0.30, 0.29, 0.28), 0.25, noise=(2, 0.15, "noise"))
mat("Wood_Oak", (0.50, 0.37, 0.21), 0.45, noise=(3, 0.10, "wood"))
mat("Wood_Oak_Panel", (0.44, 0.32, 0.19), 0.5, noise=(1.2, 0.08, "wood"))
mat("Laminate_White", (0.82, 0.81, 0.78), 0.4)
mat("Quartz_White", (0.85, 0.84, 0.81), 0.15)
mat("Fabric_Teal", (0.10, 0.25, 0.26), 0.9, sheen=0.3)
mat("Fabric_Charcoal", (0.06, 0.06, 0.065), 0.95, sheen=0.2)
mat("Fabric_Oatmeal", (0.55, 0.50, 0.42), 0.95, sheen=0.2)
mat("Fabric_Felt_Grey", (0.30, 0.30, 0.29), 1.0)
mat("Metal_Black", (0.025, 0.025, 0.025), 0.4, 0.8)
mat("Metal_Aluminum", (0.62, 0.62, 0.62), 0.35, 1.0)
mat("Metal_Bronze_Frame", (0.08, 0.07, 0.06), 0.45, 0.8)
mat("Steel_Brushed", (0.65, 0.65, 0.65), 0.25, 1.0)
mat("Ceramic_White", (0.85, 0.85, 0.84), 0.1)
mat("Phenolic_Charcoal", (0.10, 0.10, 0.11), 0.4)
mat("Screen_Black", (0.01, 0.01, 0.012), 0.08)
mat("Plastic_DarkGrey", (0.05, 0.05, 0.05), 0.5)
mat("Plastic_LightGrey", (0.55, 0.55, 0.54), 0.5)
mat("Equipment_Grey", (0.32, 0.33, 0.33), 0.5, 0.3)
mat("Cardboard", (0.45, 0.33, 0.20), 0.8)
mat("Plant_Leaf", (0.05, 0.16, 0.06), 0.6, sheen=0.3)
mat("Ceramic_Pot", (0.12, 0.12, 0.12), 0.5)
mat("Ceiling_ACT", (0.80, 0.80, 0.78), 0.95, noise=(40, 0.08, "noise"))
mat("Mirror", (0.9, 0.9, 0.9), 0.02, 1.0)
mat("Light_Diffuser", (1, 1, 1), 0.5, emit=(1.0, 0.92, 0.80), emit_strength=6.0)
mat("Light_TaskLED", (1, 1, 1), 0.5, emit=(1.0, 0.92, 0.82), emit_strength=3.0)
mat("Spandrel_Dark", (0.04, 0.045, 0.05), 0.3, 0.5)
glass_mat("Glass_Clear")
glass_mat("Glass_Exterior", tint=(0.90, 0.95, 0.96))

# ------------------------------------------------------------------ meshes


class MB:
    """Small mesh builder: boxes / cylinders / spheres with material slots."""

    def __init__(self):
        self.bm = bmesh.new()
        self.mats = []

    def mi(self, m):
        m = MATS[m] if isinstance(m, str) else m
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def _assign(self, verts, m):
        i = self.mi(m)
        for f in {f for v in verts for f in v.link_faces}:
            f.material_index = i

    def box(self, x0, y0, z0, x1, y1, z1, m, rz=0.0, pivot=(0, 0)):
        r = bmesh.ops.create_cube(self.bm, size=1.0)
        vs = r["verts"]
        c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
        s = (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))
        rot = Matrix.Rotation(rz, 3, "Z")
        pv = Vector((pivot[0], pivot[1], 0))
        for v in vs:
            p = Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2])) + c
            v.co = rot @ (p - pv) + pv
        self._assign(vs, m)

    def boxc(self, cx, cy, cz, sx, sy, sz, m, rz=0.0):
        self.box(cx - sx / 2, cy - sy / 2, cz - sz / 2, cx + sx / 2, cy + sy / 2,
                 cz + sz / 2, m, rz, pivot=(cx, cy))

    def cyl(self, cx, cy, z0, z1, r, m, seg=20, r2=None):
        res = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=seg,
                                    radius1=r, radius2=r if r2 is None else r2,
                                    depth=z1 - z0,
                                    matrix=Matrix.Translation((cx, cy, (z0 + z1) / 2)))
        self._assign(res["verts"], m)

    def sphere(self, cx, cy, cz, r, m, sz=1.0):
        res = bmesh.ops.create_uvsphere(self.bm, u_segments=12, v_segments=8, radius=r,
                                        matrix=Matrix.Translation((cx, cy, cz)))
        for v in res["verts"]:
            v.co.z = cz + (v.co.z - cz) * sz
        self._assign(res["verts"], m)

    def mesh(self, name):
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        for m in self.mats:
            me.materials.append(m)
        return me


def new_obj(name, me, c, loc=(0, 0, 0), rz=0.0):
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    ob.rotation_euler.z = rz
    c.objects.link(ob)
    return ob


def box_obj(name, x0, y0, z0, x1, y1, z1, m, c):
    mb = MB()
    mb.box(x0, y0, z0, x1, y1, z1, m)
    return new_obj(name, mb.mesh(name), c)


def poly_obj(name, pts, z0, z1, m, c):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, z0)) for x, y in pts]
    f = bm.faces.new(vs)
    if z1 != z0:
        r = bmesh.ops.extrude_face_region(bm, geom=[f])
        for v in [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]:
            v.co.z = z1
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(MATS[m])
    return new_obj(name, me, c)


# ------------------------------------------------------------- prototypes
PROTO = {}


def proto(name):
    def deco(fn):
        mb = MB()
        fn(mb)
        PROTO[name] = mb.mesh("P_" + name)
        return fn
    return deco


@proto("workstation")
def _(b):  # 1.4 x 0.7 m desk, user on -Y side
    b.box(-0.7, -0.35, 0.715, 0.7, 0.35, 0.74, "Wood_Oak")
    for sx in (-0.66, 0.66):
        b.box(sx - 0.02, -0.3, 0.0, sx + 0.02, 0.3, 0.715, "Metal_Black")
    b.box(-0.62, 0.30, 0.35, 0.62, 0.32, 0.70, "Metal_Black")
    b.box(-0.7, 0.35, 0.74, 0.7, 0.375, 1.12, "Fabric_Felt_Grey")  # screen
    b.box(-0.30, 0.15, 0.86, 0.30, 0.17, 1.20, "Screen_Black")      # monitor
    b.box(-0.025, 0.17, 0.74, 0.025, 0.22, 0.88, "Metal_Black")
    b.box(-0.12, 0.12, 0.74, 0.12, 0.26, 0.75, "Metal_Black")
    b.box(-0.21, -0.17, 0.74, 0.21, -0.03, 0.755, "Plastic_DarkGrey")
    b.cyl(0.55, 0.22, 0.74, 0.76, 0.06, "Metal_Black")              # task lamp
    b.box(0.54, 0.21, 0.76, 0.56, 0.23, 1.16, "Metal_Black")
    b.box(0.32, 0.17, 1.15, 0.56, 0.25, 1.18, "Metal_Black")
    b.box(0.33, 0.18, 1.145, 0.55, 0.24, 1.15, "Light_TaskLED")


@proto("carrel")
def _(b):  # 1.2 m touchdown carrel with side screens
    b.box(-0.6, -0.375, 0.715, 0.6, 0.375, 0.74, "Wood_Oak")
    for sx in (-0.59, 0.59):
        b.box(sx - 0.015, -0.375, 0.0, sx + 0.015, 0.375, 1.15, "Fabric_Felt_Grey")
    b.box(-0.6, 0.36, 0.74, 0.6, 0.375, 1.15, "Fabric_Felt_Grey")


def chair(b, seat="Fabric_Charcoal"):
    b.box(-0.24, -0.22, 0.44, 0.24, 0.24, 0.51, seat)
    b.box(-0.23, -0.27, 0.56, 0.23, -0.21, 1.00, seat)
    b.box(-0.03, -0.26, 0.45, 0.03, -0.22, 0.60, "Metal_Black")
    for sx in (-0.27, 0.27):
        b.box(sx - 0.02, -0.12, 0.62, sx + 0.02, 0.14, 0.65, "Metal_Black")
        b.box(sx - 0.015, -0.02, 0.48, sx + 0.015, 0.02, 0.62, "Metal_Black")
    b.cyl(0, 0, 0.08, 0.44, 0.025, "Metal_Black", seg=10)
    for i in range(5):
        a = i * 2 * math.pi / 5
        b.boxc(0.15 * math.cos(a), 0.15 * math.sin(a), 0.07, 0.30, 0.04, 0.03,
               "Metal_Black", rz=a)
        b.cyl(0.3 * math.cos(a), 0.3 * math.sin(a), 0.0, 0.05, 0.025, "Plastic_DarkGrey", seg=8)


@proto("task_chair")
def _(b):
    chair(b)


@proto("conf_chair")
def _(b):
    chair(b, "Fabric_Oatmeal")


def lounge_chair(b, fab, w=0.80):
    h = w / 2
    for sx in (-h + 0.06, h - 0.06):
        for sy in (-0.33, 0.33):
            b.cyl(sx, sy, 0.0, 0.16, 0.022, "Wood_Oak", seg=8)
    b.box(-h, -0.40, 0.16, h, 0.40, 0.42, fab)
    b.box(-h, -0.40, 0.42, h, -0.25, 0.80, fab)
    for sx in (-h, h - 0.11):
        b.box(sx, -0.40, 0.42, sx + 0.11, 0.38, 0.60, fab)


for f, mname in (("teal", "Fabric_Teal"), ("char", "Fabric_Charcoal"), ("oat", "Fabric_Oatmeal")):
    @proto("lounge_chair_" + f)
    def _(b, m=mname):
        lounge_chair(b, m)

    def sofa(b, w, m=mname):
        h = w / 2
        for sx in (-h + 0.08, h - 0.08):
            for sy in (-0.35, 0.35):
                b.cyl(sx, sy, 0.0, 0.14, 0.022, "Metal_Black", seg=8)
        b.box(-h, -0.43, 0.14, h, 0.43, 0.40, m)
        b.box(-h, -0.43, 0.40, h, -0.27, 0.80, m)
        for sx in (-h, h - 0.12):
            b.box(sx, -0.43, 0.40, sx + 0.12, 0.43, 0.60, m)
        n = max(2, round(w / 0.8))
        for i in range(n - 1):  # cushion seams
            x = -h + 0.12 + (w - 0.24) * (i + 1) / n
            b.box(x - 0.004, -0.27, 0.40, x + 0.004, 0.43, 0.405, "Plastic_DarkGrey")

    for nm, w in (("sofa_long", 2.6), ("sofa_2", 2.0), ("loveseat", 1.55), ("sofa_mod1", 1.0)):
        mb = MB()
        sofa(mb, w)
        PROTO[f"{nm}_{f}"] = mb.mesh(f"P_{nm}_{f}")

    mb = MB()
    mb.cyl(0, 0, 0.0, 0.03, 0.26, "Wood_Oak")
    mb.cyl(0, 0, 0.03, 0.42, 0.30, mname)
    PROTO["ottoman_" + f] = mb.mesh("P_ottoman_" + f)

    @proto("glider_" + f)
    def _(b, m=mname):
        for sx in (-0.33, 0.33):
            b.box(sx - 0.03, -0.45, 0.0, sx + 0.03, 0.45, 0.05, "Wood_Oak")
        b.box(-0.38, -0.40, 0.05, 0.38, 0.40, 0.15, "Wood_Oak")
        lc = MB()
        lounge_chair(b, m, 0.78)


@proto("coffee_table_long")
def _(b):  # 0.7 x 1.6 m low table, long axis along Y
    b.box(-0.35, -0.80, 0.37, 0.35, 0.80, 0.40, "Wood_Oak")
    for sx in (-0.30, 0.30):
        for sy in (-0.74, 0.74):
            b.box(sx - 0.015, sy - 0.015, 0, sx + 0.015, sy + 0.015, 0.37, "Metal_Black")


@proto("table_sq")
def _(b):  # small square occasional table between lounge chairs
    b.box(-0.22, -0.22, 0.50, 0.22, 0.22, 0.53, "Wood_Oak")
    b.box(-0.20, -0.20, 0.0, 0.20, 0.20, 0.02, "Metal_Black")
    b.box(-0.02, -0.02, 0.0, 0.02, 0.02, 0.50, "Metal_Black")


@proto("coffee_table")
def _(b):
    b.box(-0.55, -0.30, 0.37, 0.55, 0.30, 0.40, "Wood_Oak")
    for sx in (-0.5, 0.5):
        for sy in (-0.25, 0.25):
            b.box(sx - 0.015, sy - 0.015, 0, sx + 0.015, sy + 0.015, 0.37, "Metal_Black")


@proto("coffee_table_r")
def _(b):
    b.cyl(0, 0, 0.37, 0.40, 0.38, "Wood_Oak", seg=32)
    b.cyl(0, 0, 0.0, 0.37, 0.05, "Metal_Black")
    b.cyl(0, 0, 0.0, 0.02, 0.22, "Metal_Black")


@proto("side_table")
def _(b):
    b.cyl(0, 0, 0.52, 0.55, 0.24, "Wood_Oak", seg=28)
    b.cyl(0, 0, 0.0, 0.52, 0.022, "Metal_Black", seg=10)
    b.cyl(0, 0, 0.0, 0.02, 0.17, "Metal_Black", seg=20)


@proto("round_table")
def _(b):
    b.cyl(0, 0, 0.715, 0.74, 0.55, "Wood_Oak", seg=36)
    b.cyl(0, 0, 0.0, 0.715, 0.05, "Metal_Black", seg=12)
    b.cyl(0, 0, 0.0, 0.03, 0.32, "Metal_Black", seg=24)


@proto("tv")
def _(b):  # wall-mounted, origin at wall face, screen faces +Y
    b.box(-0.73, 0.02, 0.95, 0.73, 0.06, 1.79, "Screen_Black")
    b.box(-0.2, 0.0, 1.2, 0.2, 0.02, 1.5, "Metal_Black")


@proto("plant")
def _(b):
    b.cyl(0, 0, 0, 0.5, 0.24, "Ceramic_Pot", r2=0.2)
    for (x, y, z, r) in ((0, 0, 0.95, 0.34), (0.15, 0.08, 1.25, 0.26), (-0.12, -0.1, 1.3, 0.24),
                         (0.02, 0.05, 1.55, 0.2), (-0.15, 0.14, 1.05, 0.22)):
        b.sphere(x, y, z, r, "Plant_Leaf")
    b.cyl(0, 0, 0.5, 1.4, 0.02, "Wood_Oak", seg=6)


@proto("bar_stool")
def _(b):
    b.cyl(0, 0, 0.72, 0.78, 0.19, "Fabric_Teal", seg=20)
    b.cyl(0, 0, 0.02, 0.72, 0.025, "Metal_Black", seg=10)
    b.cyl(0, 0, 0.0, 0.02, 0.22, "Metal_Black", seg=20)
    b.cyl(0, 0, 0.3, 0.32, 0.17, "Metal_Black", seg=20)


@proto("toilet")
def _(b):  # wall-hung, back at -Y
    b.box(-0.19, -0.30, 0.0, 0.19, -0.26, 0.05, "Ceramic_White")
    b.box(-0.18, -0.28, 0.26, 0.18, 0.25, 0.41, "Ceramic_White")
    b.cyl(0, 0.08, 0.41, 0.43, 0.18, "Ceramic_White", seg=20)
    b.box(-0.04, -0.30, 0.41, 0.04, -0.25, 0.9, "Steel_Brushed")


@proto("urinal")
def _(b):
    b.box(-0.18, -0.30, 0.45, 0.18, 0.05, 1.05, "Ceramic_White")
    b.box(-0.03, -0.30, 1.05, 0.03, -0.25, 1.3, "Steel_Brushed")


@proto("server_rack")
def _(b):
    b.box(-0.3, -0.5, 0, 0.3, 0.5, 2.0, "Metal_Black")
    b.box(-0.27, -0.505, 0.1, 0.27, -0.5, 1.9, "Equipment_Grey")


@proto("elec_panel")
def _(b):
    b.box(-0.25, 0.0, 0.6, 0.25, 0.14, 1.75, "Equipment_Grey")


@proto("shelving")
def _(b):
    for sx in (-0.6, 0.58):
        for sy in (-0.22, 0.2):
            b.box(sx, sy, 0, sx + 0.02, sy + 0.02, 2.0, "Steel_Brushed")
    for i, z in enumerate((0.1, 0.55, 1.0, 1.45, 1.9)):
        b.box(-0.6, -0.22, z, 0.6, 0.22, z + 0.02, "Steel_Brushed")
        if i < 4:
            b.box(-0.5, -0.18, z + 0.02, -0.05, 0.18, z + 0.32, "Cardboard")
            b.box(0.05, -0.18, z + 0.02, 0.5, 0.18, z + 0.26, "Cardboard")


@proto("copier")
def _(b):
    b.box(-0.32, -0.33, 0.0, 0.32, 0.33, 0.95, "Plastic_LightGrey")
    b.box(-0.32, -0.33, 0.95, 0.32, 0.33, 1.12, "Laminate_White")
    b.box(-0.30, -0.36, 1.0, 0.0, -0.33, 1.08, "Screen_Black")


@proto("bin")
def _(b):
    b.cyl(0, 0, 0, 0.75, 0.22, "Plastic_DarkGrey")


@proto("ahu")
def _(b):
    b.box(-1.2, -0.7, 0, 1.2, 0.7, 2.0, "Equipment_Grey")
    b.box(-0.5, -0.4, 2.0, 0.5, 0.4, CEIL, "Steel_Brushed")


@proto("fridge")
def _(b):
    b.box(-0.45, -0.37, 0, 0.45, 0.37, 1.85, "Steel_Brushed")
    b.box(-0.02, -0.38, 0.3, 0.02, -0.37, 1.7, "Plastic_DarkGrey")


@proto("elevator_door")
def _(b):  # door faces +Y, origin on shaft face
    b.box(-0.68, 0.0, 0.0, 0.68, 0.05, 2.35, "Steel_Brushed")
    b.box(-0.55, 0.05, 0.0, 0.55, 0.07, 2.15, "Steel_Brushed")
    b.box(-0.004, 0.07, 0.0, 0.004, 0.075, 2.15, "Metal_Black")
    b.box(0.72, 0.0, 1.0, 0.8, 0.03, 1.2, "Metal_Black")


@proto("troffer")
def _(b):
    b.box(-0.3, -0.3, -0.03, 0.3, 0.3, 0.0, "Laminate_White")
    b.box(-0.27, -0.27, -0.035, 0.27, 0.27, -0.03, "Light_Diffuser")


@proto("slot_linear")
def _(b):
    b.box(-0.6, -0.06, -0.02, 0.6, 0.06, 0.0, "Laminate_White")
    b.box(-0.58, -0.04, -0.025, 0.58, 0.04, -0.02, "Light_Diffuser")


@proto("downlight")
def _(b):
    b.cyl(0, 0, -0.01, 0.0, 0.1, "Laminate_White", seg=20)
    b.cyl(0, 0, -0.015, -0.01, 0.075, "Light_Diffuser", seg=20)


@proto("pendant_linear")
def _(b):  # hangs 0.6 m below ceiling
    b.box(-0.9, -0.04, -0.66, 0.9, 0.04, -0.60, "Metal_Black")
    b.box(-0.88, -0.03, -0.665, 0.88, 0.03, -0.66, "Light_Diffuser")
    for sx in (-0.7, 0.7):
        b.cyl(sx, 0, -0.6, 0.0, 0.003, "Metal_Black", seg=4)


@proto("pendant_dome")
def _(b):  # lounge pendant, hangs 0.75 m below ceiling
    b.cyl(0, 0, -0.75, -0.55, 0.26, "Metal_Black", seg=24, r2=0.05)
    b.cyl(0, 0, -0.755, -0.75, 0.24, "Light_Diffuser", seg=24)
    b.cyl(0, 0, -0.55, 0.0, 0.004, "Metal_Black", seg=4)


def place(pname, x, y, rz, c, name=None, z=0.0):
    return new_obj(name or pname, PROTO[pname], c, (x, y, z), rz)


def face_rot(x, y, tx, ty):
    """Rotation so a piece whose front is +Y faces (tx, ty)."""
    return math.atan2(-(tx - x), (ty - y))


# ---------------------------------------------------------------- floors
pts_px = [(p[0], p[1]) for p in PERIMETER]
pts_m = [P(x, y) for x, y in pts_px]
poly_obj("Floor_Slab_Base_PolishedConcrete", pts_m, -0.25, 0.0, "Floor_PolishedConcrete",
         coll("Architecture/Floors"))
FLOOR_MAT = {"carpet": "Floor_CarpetTile_Graphite", "lvt": "Floor_LVT_Oak",
             "porcelain": "Floor_Porcelain_Stone", "sealed": "Floor_SealedConcrete"}
MEETING_KINDS = {"conf_large", "conf_med", "meet_round", "lounge_11A", "lounge_11J"}
for rid, name, kind, rect, doors, fl in ROOMS:
    m = FLOOR_MAT[fl]
    if kind in MEETING_KINDS:
        m = "Floor_CarpetTile_Meeting"
    if kind == "lobby":
        m = "Floor_Porcelain_Lobby"
    x0, y0, x1, y1 = R(rect)
    box_obj(f"Floor_{rid}", x0, y0, 0.0, x1, y1, 0.006, m, coll("Architecture/Floors"))
for zid, name, kind, rect, fl in ZONES:
    x0, y0, x1, y1 = R(rect)
    box_obj(f"Floor_{zid}", x0, y0, 0.0, x1, y1, 0.004, FLOOR_MAT[fl], coll("Architecture/Floors"))

# --------------------------------------------------------------- ceiling
ceil = poly_obj("Ceiling_ACT_9ft", pts_m, CEIL, CEIL + 0.05, "Ceiling_ACT", coll("Architecture/Ceiling"))
ceil.visible_shadow = True

# ------------------------------------------------------------------ core
for name, rect in CORE:
    x0, y0, x1, y1 = R(rect)
    box_obj(name, x0, y0, 0.0, x1, y1, CEIL, "Core_Charcoal", coll("Architecture/Core"))
for fx, direction, ys in ELEVATORS:
    for i, y in enumerate(ys):
        x, ym = P(fx, y)
        place("elevator_door", x, ym, -math.pi / 2 if direction > 0 else math.pi / 2,
              coll("Architecture/Core"), f"Elevator_Door_{'W' if direction > 0 else 'C'}{i + 1}")
    # oak panel cladding between the elevator doors in the lobby
    x, _ = P(fx, 0)
    off = 0.01 * direction
    ya, yb = P(0, 740)[1], P(0, 500)[1]
    box_obj(f"Lobby_OakCladding_{'W' if direction > 0 else 'C'}",
            min(x, x + off), ya, 0.0, max(x, x + off), yb, CEIL, "Wood_Oak_Panel",
            coll("Architecture/Core"))

# -------------------------------------------------------------- perimeter
cp = coll("Architecture/Perimeter")
n = len(PERIMETER)
for i in range(n):
    xa, ya, kind = PERIMETER[i]
    xb, yb, _ = PERIMETER[(i + 1) % n]
    a, b = Vector((*P(xa, ya), 0)), Vector((*P(xb, yb), 0))
    L = (b - a).length
    ang = math.atan2(b.y - a.y, b.x - a.x)
    mid = (a + b) / 2
    mb = MB()
    if kind == "solid":
        mb.boxc(0, 0, (CEIL + 0.4) / 2, L + 0.3, 0.3, CEIL + 0.4, "Core_Charcoal")
    else:
        mb.boxc(0, 0, CEIL / 2, L, 0.024, CEIL, "Glass_Exterior")
        mb.boxc(0, 0.0, 0.05, L, 0.12, 0.10, "Metal_Bronze_Frame")         # sill
        mb.boxc(0, 0.0, CEIL + 0.2, L, 0.12, 0.4, "Spandrel_Dark")          # head/spandrel
        k = max(1, round(L / 1.524))                                         # 5'-0" mullions
        for j in range(k + 1):
            mb.boxc(-L / 2 + L * j / k, 0, CEIL / 2, 0.06, 0.15, CEIL, "Metal_Bronze_Frame")
        mb.boxc(0, -0.15, 0.72, L, 0.25, 0.03, "Quartz_White") if False else None
    ob = new_obj(f"Perimeter_{'CurtainWall' if kind == 'glass' else 'Solid'}_{i:02d}",
                 mb.mesh(f"Perimeter_{i:02d}"), cp, (mid.x, mid.y, 0), ang)

for i, (x, y) in enumerate(COLUMNS):
    mx, my = P(x, y)
    box_obj(f"Column_{i + 1:02d}", mx - 0.3, my - 0.3, 0, mx + 0.3, my + 0.3, CEIL,
            "Paint_WarmWhite", coll("Architecture/Columns"))

# ---------------------------------------------------------- partition grid
# Room edges are rasterised onto shared lines so neighbouring rooms share
# one wall; doors are cut afterwards.  Codes: 1 drywall, 2 glass, 3 door.
DRY, GLS, DOOR = 1, 2, 3
H, V = {}, {}


def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def blocked(x, y):
    for _, (a, b, c, d) in CORE:
        if a - 3 <= x <= c + 3 and b - 3 <= y <= d + 3:
            return True
    for i in range(n):
        xa, ya, _ = PERIMETER[i]
        xb, yb, _ = PERIMETER[(i + 1) % n]
        if seg_dist(x, y, xa, ya, xb, yb) < 6:
            return True
    return False


def paint(line, coord, a, b, code):
    row = line.setdefault(coord, {})
    for t in range(int(a), int(b) + 1):
        if code == DOOR or row.get(t, 0) in (0, GLS) or (code == DRY):
            if row.get(t) == DOOR and code != DOOR:
                continue
            row[t] = code


GLASS_FRONT = {"office", "conf_large", "conf_med", "meet_round", "lounge_11A", "lounge_11J", "mail", "fb", "printer"}
DOORS = []  # (orient, coord, centre, width_px, inside_sign, open, glassy, room)
for rid, name, kind, rect, doors, fl in ROOMS:
    x0, y0, x1, y1 = rect
    door_sides = {d[0] for d in doors}
    sides = {"N": ("H", y0, x0, x1, +1), "S": ("H", y1, x0, x1, -1),
             "W": ("V", x0, y0, y1, +1), "E": ("V", x1, y0, y1, -1)}
    for s, (o, c, a, b, sign) in sides.items():
        code = GLS if (kind in GLASS_FRONT and s in door_sides) else DRY
        if kind == "lobby" and s in ("E", "W"):
            continue
        paint(H if o == "H" else V, c, a, b, code)
    for side, cen, wft, is_open in doors:
        o, c, a, b, sign = sides[side]
        wpx = wft * PX_PER_FT
        glassy = kind in GLASS_FRONT
        DOORS.append((o, c, cen, wpx, sign, is_open, glassy, rid, kind))
for o, c, a, b, style in EXTRA_WALLS:
    paint(H if o == "H" else V, c, a, b, DRY)
for o, c, cen, wpx, sign, is_open, glassy, rid, kind in DOORS:
    paint(H if o == "H" else V, c, cen - wpx / 2, cen + wpx / 2, DOOR)

cw = coll("Architecture/Walls_Interior")
cg = coll("Architecture/Glazing_Interior")
wall_count = 0


def emit_run(o, c, a, b, code):
    global wall_count
    if b - a < 2:
        return
    wall_count += 1
    if o == "H":
        (xa, ym), (xb, _) = P(a, c), P(b, c)
        L, cx, cy, rz = xb - xa, (xa + xb) / 2, ym, 0.0
    else:
        (xm, ya), (_, yb) = P(c, a), P(c, b)
        L, cx, cy, rz = ya - yb, xm, (ya + yb) / 2, math.pi / 2
    mb = MB()
    if code == DRY:
        mb.boxc(0, 0, CEIL / 2, L + T_WALL, T_WALL, CEIL, "Paint_WarmWhite")
        mb.boxc(0, 0, 0.05, L + T_WALL, T_WALL + 0.01, 0.1, "Plastic_DarkGrey")  # base
        ob = new_obj(f"Wall_{o}{c}_{a}-{b}", mb.mesh(f"Wall_{wall_count}"), cw, (cx, cy, 0), rz)
    else:
        mb.boxc(0, 0, CEIL / 2, L, 0.012, CEIL - 0.1, "Glass_Clear")
        mb.boxc(0, 0, 0.025, L, T_GLASS, 0.05, "Metal_Black")
        mb.boxc(0, 0, CEIL - 0.025, L, T_GLASS, 0.05, "Metal_Black")
        k = max(1, round(L / 1.2))
        for j in range(k + 1):
            mb.boxc(-L / 2 + L * j / k, 0, CEIL / 2, 0.04, T_GLASS, CEIL, "Metal_Black")
        mb.boxc(0, 0, 1.45, L, 0.014, 0.10, "Fabric_Felt_Grey")  # privacy band
        ob = new_obj(f"Glazing_{o}{c}_{a}-{b}", mb.mesh(f"Glazing_{wall_count}"), cg, (cx, cy, 0), rz)
    return ob


for o, line in (("H", H), ("V", V)):
    for c, row in line.items():
        ts = sorted(row)
        run_a, prev, code = None, None, None
        for t in ts + [None]:
            here = row.get(t) if t is not None else None
            if t is not None and blocked(t if o == "H" else c, c if o == "H" else t):
                here = None
            if here == DOOR:
                here = None
            if t is None or here != code or (prev is not None and t != prev + 1):
                if code is not None and run_a is not None:
                    emit_run(o, c, run_a, prev, code)
                run_a, code = (t, here) if here is not None else (None, None)
            prev = t

# ------------------------------------------------------------------ doors
cd = coll("Architecture/Doors")
DOOR_PTS = {}   # room id -> list of (x, y) metres for clearance checks
for o, c, cen, wpx, sign, is_open, glassy, rid, kind in DOORS:
    if o == "H":
        (ax, ay), (bx, by) = P(cen - wpx / 2, c), P(cen + wpx / 2, c)
        inward = Vector((0, -sign, 0))      # plan +y (south) is model -Y
        along = Vector((1, 0, 0))
    else:
        (ax, ay), (bx, by) = P(c, cen + wpx / 2), P(c, cen - wpx / 2)
        inward = Vector((sign, 0, 0))
        along = Vector((0, 1, 0))
    a, b = Vector((ax, ay, 0)), Vector((bx, by, 0))
    w = (b - a).length
    DOOR_PTS.setdefault(rid, []).append(((a + b) / 2 + inward * 0.5))
    mb = MB()
    head_m = "Glass_Clear" if glassy else "Paint_WarmWhite"
    leaf_m = "Glass_Clear" if glassy else "Wood_Oak_Panel"
    # header / transom over the opening
    mb.boxc(0, 0, (DOORH + CEIL) / 2, w, T_GLASS if glassy else T_WALL, CEIL - DOORH, head_m)
    mb.boxc(0, 0, DOORH + 0.02, w, 0.08, 0.04, "Metal_Black")
    for sx in (-w / 2, w / 2):
        mb.boxc(sx, 0, DOORH / 2, 0.05, 0.10, DOORH, "Metal_Black")
    leaves = [(-w / 2, w)] if w < 1.3 else [(-w / 2, w / 2), (w / 2, -w / 2)]
    if kind == "lobby":
        leaves = []          # lobby doors shown held open on magnetic hold-opens (folded flat)
    for hinge, lw in leaves:
        lw_abs = abs(lw)
        local_in = 1 if (inward.x > 0 or inward.y > 0) else -1
        if o == "V":
            local_in = 1 if inward.x < 0 else -1
        if is_open == 2:
            # sliding glass door, parked open on the corridor face over the wall
            yo = -local_in * 0.07
            mb.box(-w / 2 - w + 0.02, yo - 0.012, 0.0, -w / 2 + 0.05, yo + 0.012, DOORH - 0.02, "Glass_Clear")
            mb.box(-w / 2 - w + 0.02, yo - 0.025, 0.0, -w / 2 - w + 0.07, yo + 0.025, DOORH - 0.02, "Metal_Black")
            mb.box(-w / 2, yo - 0.025, 0.0, -w / 2 + 0.05, yo + 0.025, DOORH - 0.02, "Metal_Black")
            mb.box(-w / 2 - w, yo - 0.03, DOORH, w / 2, yo + 0.03, DOORH + 0.08, "Metal_Black")  # track
            mb.box(-w / 2 - 0.02, yo - 0.06 * local_in - 0.01, 0.9, -w / 2 + 0.0, yo - 0.06 * local_in + 0.01, 1.3, "Steel_Brushed")
        elif is_open:
            # leaf swung 90 deg into the room, along the inward axis
            ang = math.pi / 2
            local_in = 1 if (inward.x > 0 or inward.y > 0) else -1
            if o == "V":
                local_in = 1 if inward.x < 0 else -1  # local +Y is model -X after rotation
            cx_ = hinge + (0.025 if lw > 0 else -0.025)
            mb.box(cx_ - 0.022, 0, 0.0, cx_ + 0.022, local_in * lw_abs, DOORH - 0.01,
                   leaf_m if not glassy else "Glass_Clear")
            if glassy:
                mb.box(cx_ - 0.025, 0, 0.0, cx_ + 0.025, local_in * lw_abs, 0.08, "Metal_Black")
                mb.box(cx_ - 0.025, local_in * (lw_abs - 0.05), 0.0, cx_ + 0.025,
                       local_in * lw_abs, DOORH - 0.01, "Metal_Black")
        else:
            x0_, x1_ = sorted((hinge, hinge + lw))
            mb.box(x0_ + 0.01, -0.022, 0.0, x1_ - 0.01, 0.022, DOORH - 0.01, leaf_m)
            mb.box(x1_ - 0.12 if lw > 0 else x0_ + 0.08, -0.05, 1.0, (x1_ - 0.08) if lw > 0 else x0_ + 0.12,
                   0.05, 1.05, "Steel_Brushed")
    mid = (a + b) / 2
    rz = 0.0 if o == "H" else math.pi / 2
    if o == "V":
        # local +X maps to model +Y; local +Y maps to model -X
        pass
    new_obj(f"Door_{rid}_{['closed', 'open', 'sliding'][is_open]}", mb.mesh(f"Door_{rid}"), cd,
            (mid.x, mid.y, 0), rz)

# ------------------------------------------------------------- furniture
CF = {}


def fcoll(rid):
    if rid not in CF:
        CF[rid] = coll(f"Furniture/{rid}")
    return CF[rid]


def clear_of_doors(rid, x, y, r=1.15):
    return all((Vector((x, y, 0)) - d).length > r for d in DOOR_PTS.get(rid, []))


def desk_layout(rid, rect_m, pad=0.12):
    x0, y0, x1, y1 = rect_m
    x0 += pad; y0 += pad; x1 -= pad; y1 -= pad
    W, Dp = x1 - x0, y1 - y0
    along_x = W >= Dp
    long_, short = (W, Dp) if along_x else (Dp, W)
    dw, dd, ch = 1.4, 0.7, 0.75
    placed = 0
    rows = []  # (offset across short axis of desk centre, facing sign)
    if short >= 2 * dd + 2 * ch:
        module = 2 * dd + 2 * ch
        nmod = max(1, int((short + 1.1) // (module + 1.1)))
        span = nmod * module + (nmod - 1) * 1.1
        start = (short - span) / 2
        for k in range(nmod):
            base = start + k * (module + 1.1) + ch
            rows.append((base + dd / 2, +1))       # desk faces "up" (user below)
            rows.append((base + dd * 1.5, -1))
    elif short >= 1.1:
        # single row against the wall opposite the door
        dps = DOOR_PTS.get(rid, [])
        mid = (y0 + y1) / 2 if along_x else (x0 + x1) / 2
        dc = sum((d.y if along_x else d.x) for d in dps) / len(dps) if dps else mid - 1
        if dc <= mid:
            rows.append((short - dd / 2 - 0.02, +1))
        else:
            rows.append((dd / 2 + 0.02, -1))
    ndesk = int((long_ - 1.0) // dw)
    if ndesk < 1:
        if long_ >= 1.25:
            ndesk, dw = 1, min(1.2, long_ - 0.1)
        else:
            return 0
    run = ndesk * dw
    s0 = (long_ - run) / 2 + dw / 2
    for off, sgn in rows:
        for i in range(ndesk):
            u = s0 + i * dw
            if along_x:
                x, y = x0 + u, y0 + off
                rz = 0.0 if sgn > 0 else math.pi
                cxy = (x, y - sgn * (dd / 2 + 0.33))
            else:
                x, y = x0 + off, y0 + u
                rz = -math.pi / 2 if sgn > 0 else math.pi / 2
                cxy = (x - sgn * (dd / 2 + 0.33), y)
            if not (clear_of_doors(rid, x, y, 0.95) and clear_of_doors(rid, *cxy, 0.8)):
                continue
            pn = "workstation" if dw >= 1.39 else "workstation"
            ob = place(pn, x, y, rz, fcoll(rid), f"Desk_{rid}_{placed + 1:02d}")
            if dw < 1.39:
                ob.scale.x = dw / 1.4
            place("task_chair", cxy[0], cxy[1], rz, fcoll(rid), f"Chair_{rid}_{placed + 1:02d}")
            placed += 1
    if placed == 0 and rows:
        # very small offices: one compact 1.1 m desk at the end away from the door
        off, sgn = rows[-1]
        dps = DOOR_PTS.get(rid, [])
        lo = x0 if along_x else y0
        dl = (sum((d.x if along_x else d.y) for d in dps) / len(dps) - lo) if dps else 0
        u = long_ - 0.6 if dl < long_ / 2 else 0.6
        if along_x:
            x, y, rz = x0 + u, y0 + off, (0.0 if sgn > 0 else math.pi)
            cxy = (x, y - sgn * (dd / 2 + 0.3))
        else:
            x, y, rz = x0 + off, y0 + u, (-math.pi / 2 if sgn > 0 else math.pi / 2)
            cxy = (x - sgn * (dd / 2 + 0.3), y)
        ob = place("workstation", x, y, rz, fcoll(rid), f"Desk_{rid}_01")
        ob.scale.x = 1.1 / 1.4
        place("task_chair", cxy[0], cxy[1], rz, fcoll(rid), f"Chair_{rid}_01")
        placed = 1
    return placed


def round_meeting(rid, rect_m, seats=4):
    x0, y0, x1, y1 = rect_m
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    place("round_table", cx, cy, 0, fcoll(rid), f"Table_{rid}")
    for i in range(seats):
        a = math.pi / 4 + i * 2 * math.pi / seats
        x, y = cx + 0.85 * math.cos(a), cy + 0.85 * math.sin(a)
        place("conf_chair", x, y, face_rot(x, y, cx, cy), fcoll(rid), f"Chair_{rid}_{i + 1}")


def conf_table(rid, rect_m, tv_side):
    x0, y0, x1, y1 = rect_m
    W, Dp = x1 - x0, y1 - y0
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    along_x = W >= Dp
    L = (W if along_x else Dp) - 2.4
    Wt = 1.15
    mb = MB()
    lx, ly = (L, Wt) if along_x else (Wt, L)
    mb.boxc(0, 0, 0.7275, lx, ly, 0.035, "Wood_Oak")
    for s in (-1, 1):
        if along_x:
            mb.boxc(s * L / 3, 0, 0.355, 0.12, Wt * 0.55, 0.71, "Metal_Black")
        else:
            mb.boxc(0, s * L / 3, 0.355, Wt * 0.55, 0.12, 0.71, "Metal_Black")
    new_obj(f"ConfTable_{rid}", mb.mesh(f"ConfTable_{rid}"), fcoll(rid), (cx, cy, 0))
    nper = int(L // 0.8)
    k = 0
    for i in range(nper):
        u = -L / 2 + (i + 0.5) * L / nper
        for s in (-1, 1):
            if along_x:
                x, y = cx + u, cy + s * (Wt / 2 + 0.3)
            else:
                x, y = cx + s * (Wt / 2 + 0.3), cy + u
            k += 1
            place("conf_chair", x, y, face_rot(x, y, cx if not along_x else x, cy if along_x else y),
                  fcoll(rid), f"Chair_{rid}_{k:02d}")
    tv(rid, rect_m, tv_side)


def tv(rid, rect_m, side):
    x0, y0, x1, y1 = rect_m
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    spot = {"W": (x0 + 0.06, cy, -math.pi / 2), "E": (x1 - 0.06, cy, math.pi / 2),
            "N": (cx, y1 - 0.06, math.pi), "S": (cx, y0 + 0.06, 0.0)}[side]
    place("tv", spot[0], spot[1], spot[2], fcoll(rid), f"TV_{rid}")


def counter(rid, name, x0, y0, x1, y1, h=0.92, top="Quartz_White", uppers=None):
    mb = MB()
    mb.box(x0, y0, 0.0, x1, y1, 0.1, "Plastic_DarkGrey")
    mb.box(x0, y0, 0.1, x1, y1, h - 0.03, "Laminate_White")
    mb.box(x0 - 0.02, y0 - 0.02, h - 0.03, x1 + 0.02, y1 + 0.02, h, top)
    if uppers:
        ux0, uy0, ux1, uy1 = uppers
        mb.box(ux0, uy0, 1.45, ux1, uy1, 2.2, "Laminate_White")
    return new_obj(f"{name}_{rid}", mb.mesh(f"{name}_{rid}"), fcoll(rid))


def lounge_set(rid):
    for piece, x, y, tx, ty, fab in LOUNGE[rid]:
        mx, my = P(x, y)
        rz = face_rot(mx, my, *P(tx, ty)) if tx is not None else 0.0
        pname = piece
        if piece in ("lounge_chair", "sofa_long", "sofa_2", "loveseat", "sofa_mod1", "ottoman", "glider"):
            pname = f"{piece}_{fab}"
        place(pname, mx, my, rz, fcoll(rid), f"Lounge_{rid}_{piece}")


ROOM_INFO = []
for rid, name, kind, rect, doors, fl in ROOMS:
    rm = R(rect)
    x0, y0, x1, y1 = rm
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    w_ft = (rect[2] - rect[0]) / PX_PER_FT
    d_ft = (rect[3] - rect[1]) / PX_PER_FT
    ROOM_INFO.append((rid, name, kind, round(w_ft, 1), round(d_ft, 1), round(w_ft * d_ft)))
    e = bpy.data.objects.new(f"Room_{rid}_{name.replace(' ', '')}", None)
    e.empty_display_type = "PLAIN_AXES"
    e.empty_display_size = 0.4
    e.location = (cx, cy, 0.05)
    e["room_number"] = rid
    e["room_name"] = name
    e["approx_size_ft"] = f"{w_ft:.0f}' x {d_ft:.0f}'"
    coll("Architecture/Room_Markers").objects.link(e)
    c = fcoll(rid)
    if kind == "office":
        zones = DESK_ZONES.get(rid)
        if zones:
            for z in zones:
                desk_layout(rid, R(z))
        else:
            desk_layout(rid, rm)
    elif kind == "conf_large":
        conf_table(rid, rm, "E" if rid == "11-110" else "W")
    elif kind == "conf_med":
        conf_table(rid, rm, "W")
    elif kind == "meet_round":
        round_meeting(rid, rm)
        if rid in SIDE_TABLE_ROOMS:
            place("side_table", *P(*SIDE_TABLES[rid]), 0, c, f"SideTable_{rid}")
        if rid in ("11B", "11F", "11H", "11-114", "11-125"):
            tv(rid, rm, "N" if rid in ("11B", "11F", "11H") else "E")
    elif kind in ("lounge_11A", "lounge_11J"):
        lounge_set(rid)
        tv(rid, rm, "N")
    elif kind == "mother":
        lounge_set(rid)
    elif kind == "it":
        for i in range(3):
            place("server_rack", x0 + 0.8 + i * 0.65, y0 + 0.6, 0, c, f"Rack_{rid}_{i + 1}")
        place("elec_panel", x1 - 0.5, y1 - 0.02, math.pi, c, f"Panel_{rid}")
    elif kind == "elec":
        for i in range(2):
            place("elec_panel", x0 + 0.02, y0 + 0.6 + i * 0.7, -math.pi / 2, c, f"Panel_{rid}_{i + 1}")
    elif kind == "telecom":
        place("server_rack", cx, cy, 0, c, f"Rack_{rid}")
    elif kind == "mech":
        place("ahu", cx, cy + 0.3, 0, c, f"AHU_{rid}")
    elif kind == "stor":
        for i in range(3):
            place("shelving", x0 + 0.75 + i * 1.3, y1 - 0.3, math.pi, c, f"Shelving_{rid}_{i + 1}")
    elif kind == "closet":
        place("shelving" if rid != "FA-TERM" else "elec_panel", cx, y1 - 0.3, math.pi, c, f"Equip_{rid}")
    elif kind == "trash":
        for i in range(3):
            place("bin", x0 + 0.4 + i * 0.5, y0 + 0.35, 0, c, f"Bin_{rid}_{i + 1}")
    elif kind == "janitor":
        counter(rid, "MopSink", x0 + 0.1, y1 - 0.7, x0 + 0.8, y1 - 0.1, h=0.3, top="Ceramic_White")
        place("shelving", x1 - 0.3, cy, math.pi / 2, c, f"Shelving_{rid}")
    elif kind == "printer":
        place("copier", cx, y1 - 0.45, math.pi, c, f"Copier_{rid}")
        place("bin", cx, y0 + 0.9, 0, c, f"Recycle_{rid}")
    elif kind == "mail":
        mb = MB()  # mail cubbies on north wall
        mb.box(x0 + 0.2, y1 - 0.42, 0, x0 + 3.2, y1 - 0.02, 2.0, "Wood_Oak")
        for i in range(1, 12):
            xx = x0 + 0.2 + 3.0 * i / 12
            mb.box(xx - 0.008, y1 - 0.43, 0.9, xx + 0.008, y1 - 0.42, 2.0, "Plastic_DarkGrey")
        for j in range(1, 6):
            zz = 0.9 + 1.1 * j / 6
            mb.box(x0 + 0.2, y1 - 0.43, zz - 0.008, x0 + 3.2, y1 - 0.42, zz + 0.008, "Plastic_DarkGrey")
        new_obj(f"MailCubbies_{rid}", mb.mesh("MailCubbies"), c)
        counter(rid, "SortCounter", x0 + 0.2, y0 + 0.1, x0 + 2.6, y0 + 0.7)
    elif kind == "fb":
        counter(rid, "Counter", x1 - 0.65, y0 + 0.2, x1 - 0.05, y1 - 0.2, uppers=(x1 - 0.4, y0 + 0.2, x1 - 0.05, y1 - 0.2))
        place("fridge", x0 + 0.5, y1 - 0.42, math.pi, c, f"Fridge_{rid}")
    elif kind in ("wc_men", "wc_women", "wc_unisex"):
        pass  # fixtures placed below (hand-placed)
    elif kind == "stair":
        mb = MB()
        horiz = (x1 - x0) < (y1 - y0)
        wid = (x1 - x0) / 2 if horiz else (y1 - y0) / 2
        nst = 12
        for half in range(2):
            for s in range(nst):
                z = (s + 1) * 0.175 + half * nst * 0.175
                if half == 1 and z > CEIL - 0.1:
                    break
                if horiz:
                    yy = y0 + 0.6 + s * 0.28 if half == 0 else y1 - 1.6 - s * 0.28
                    xa = x0 if half == 0 else x0 + wid
                    mb.box(xa + 0.05, yy, 0, xa + wid - 0.05, yy + 0.28, z, "Floor_SealedConcrete")
                else:
                    xx = x0 + 0.6 + s * 0.28 if half == 0 else x1 - 1.6 - s * 0.28
                    ya = y0 if half == 0 else y0 + wid
                    mb.box(xx, ya + 0.05, 0, xx + 0.28, ya + wid - 0.05, z, "Floor_SealedConcrete")
        new_obj(f"Stair_{rid}", mb.mesh(f"Stair_{rid}"), c)

# Restroom fixtures (hand-placed following the plan's fixture blocks)


def wc_fixtures():
    c = fcoll("11-751")
    xE = P(1045, 0)[0] - 0.08
    for y in (565, 588):
        place("urinal", xE, P(0, y + 40)[1], math.pi / 2, c, "Urinal")
    counter("11-751", "Vanity", xE - 0.58, P(0, 600)[1], xE, P(0, 556)[1], h=0.86)
    for y in (672, 700):
        place("toilet", xE, P(0, y)[1], math.pi / 2, c, "Toilet")
    for y in (657, 686):
        _, my = P(0, y)
        box_obj("StallPartition", xE - 1.45, my - 0.012, 0.3, xE, my + 0.012, 1.85, "Phenolic_Charcoal", c)
    box_obj("StallFront", xE - 1.47, P(0, 716)[1], 0.3, xE - 1.45, P(0, 657)[1], 1.85, "Phenolic_Charcoal", c)

    c = fcoll("11-741")
    xE = P(1318, 0)[0] - 0.08
    counter("11-741", "Vanity", xE - 0.58, P(0, 605)[1], xE, P(0, 556)[1], h=0.86)
    ys = [622, 646, 670, 696]
    for y in ys:
        place("toilet", xE, P(0, y)[1], math.pi / 2, c, "Toilet")
    for y in (610, 634, 658, 683, 709):
        _, my = P(0, y)
        box_obj("StallPartition", xE - 1.45, my - 0.012, 0.3, xE, my + 0.012, 1.85, "Phenolic_Charcoal", c)
    box_obj("StallFront", xE - 1.47, P(0, 709)[1], 0.3, xE - 1.45, P(0, 610)[1], 1.85, "Phenolic_Charcoal", c)

    for rid, ys, sink_y in (("11-752", (575, 603), 520), ("11-742", (640, 670), 720)):
        c = fcoll(rid)
        xW = P(1455, 0)[0] + 0.08
        for y in ys:
            place("toilet", xW, P(0, y)[1], -math.pi / 2, c, "Toilet")
        _, my = P(0, (ys[0] + ys[1]) / 2)
        box_obj("StallPartition", xW, my - 0.012, 0.3, xW + 1.4, my + 0.012, 1.85, "Phenolic_Charcoal", c)
        counter(rid, "Vanity", xW, P(0, sink_y + 12)[1], xW + 0.55, P(0, sink_y - 12)[1], h=0.86)
    for rid, x0p, x1p, yp in (("11-751", 1000, 1045, 556), ("11-741", 1270, 1318, 556)):
        pass
    # mirrors
    for rid, x, ya, yb, s in (("11-751", 1045, 556, 600, -1), ("11-741", 1318, 556, 605, -1)):
        mx = P(x, 0)[0] - 0.07
        box_obj(f"Mirror_{rid}", mx - 0.01, P(0, yb)[1], 1.05, mx, P(0, ya)[1], 1.9, "Mirror", fcoll(rid))


wc_fixtures()

# Lockers along the east corridor (unlabeled locker bank on plan)
c = fcoll("Lockers-E")
xl = P(1609, 0)[0] - T_WALL / 2
mb = MB()
ya, yb = P(0, 760)[1], P(0, 495)[1]
nL = int((yb - ya) // 0.4)
for i in range(nL):
    y = ya + 0.05 + i * (yb - ya - 0.1) / nL
    mb.box(xl - 0.5, y + 0.005, 0.1, xl, y + (yb - ya - 0.1) / nL - 0.005, 1.9,
           "Wood_Oak" if i % 5 == 2 else "Laminate_White")
mb.box(xl - 0.5, ya, 0.0, xl, yb, 0.1, "Plastic_DarkGrey")
new_obj("Lockers_EastCorridor", mb.mesh("Lockers"), c)

# Zones -------------------------------------------------------------------
lounge_set("11-616")
for zid, zrects in DESK_ZONES.items():
    for z in zrects:
        desk_layout(zid, R(z))
for rid in ("11A", "11J"):
    pass
# 11-686 touchdown carrels along the north band, facing the windows
c = fcoll("11-686")
ny = P(0, 268)[1]
for i in range(10):
    x = P(772 + i * 28.6, 0)[0] + 0.6
    place("carrel", x, ny, math.pi, c, f"Carrel_11-686_{i + 1:02d}")
    place("task_chair", x, ny + 0.75, math.pi, c, f"Chair_11-686_{i + 1:02d}")
desk_layout("11-686", R((1062, 222, 1135, 286)))
# Pantry: island bar with stools + back counter with fridge and coffee
c = fcoll("11-886")
x0, y0, x1, y1 = R((1095, 330, 1117, 470))
counter("11-886", "Island", x0, y0, x1, y1, h=1.05, top="Wood_Oak")
for i in range(5):
    place("bar_stool", x0 - 0.45, y0 + 0.5 + i * (y1 - y0 - 1.0) / 4, 0, c, f"Stool_{i + 1}")
x0, y0, x1, y1 = R((1168, 330, 1183, 470))
counter("11-886", "BackCounter", x0, y0, x1, y1, uppers=(x0 + 0.25, y0, x1, y1 - 1.0))
for i, yy in enumerate((y1 - 0.5, y1 - 1.45)):
    place("fridge", x1 - 0.42, yy, math.pi / 2, c, f"Fridge_{i + 1}")
mb = MB()
mb.box(x0 + 0.1, y0 + 1.2, 0.92, x0 + 0.45, y0 + 1.6, 1.35, "Metal_Black")   # coffee machine
mb.box(x0 + 0.05, y0 + 2.2, 0.90, x0 + 0.5, y0 + 2.8, 0.93, "Steel_Brushed")  # sink
new_obj("Coffee_Sink_11-886", mb.mesh("Coffee_Sink"), c)
# Servery (casework along the back wall)
x0, y0, x1, y1 = R((722, 330, 746, 455))
counter("SERVERY", "Servery", x0, y0, x1, y1, uppers=(x0 + 0.25, y0, x1, y1))
# Plants
for i, (x, y) in enumerate(PLANTS):
    place("plant", *P(x, y), i * 1.3, fcoll("Plants"), f"Plant_{i + 1:02d}")

# --------------------------------------------------------------- lighting
scene["dim_conference"] = 0.85
scene["dim_lounge"] = 0.70


def light_data(name, shape, sx, sy, energy, temp=(1.0, 0.90, 0.78), dim_prop=None):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = shape
    ld.size = sx
    ld.size_y = sy
    ld.color = temp
    ld.energy = energy
    if dim_prop:
        fc = ld.driver_add("energy")
        drv = fc.driver
        drv.type = "SCRIPTED"
        v = drv.variables.new()
        v.name = "d"
        v.type = "SINGLE_PROP"
        v.targets[0].id_type = "SCENE"
        v.targets[0].id = scene
        v.targets[0].data_path = f'["{dim_prop}"]'
        drv.expression = f"{energy} * d"
    return ld


LD = {
    "troffer": light_data("LD_Troffer_2x2", "SQUARE", 0.55, 0.55, 55),
    "slot": light_data("LD_Slot_Linear_Corridor", "RECTANGLE", 1.15, 0.08, 35),
    "down": light_data("LD_Downlight", "DISK", 0.15, 0.15, 22),
    "down_conf": light_data("LD_Downlight_Conference_Dimmable", "DISK", 0.15, 0.15, 30, dim_prop="dim_conference"),
    "pend_conf": light_data("LD_Pendant_Conference_Dimmable", "RECTANGLE", 1.75, 0.06, 70, dim_prop="dim_conference"),
    "pend_lounge": light_data("LD_Pendant_Lounge_Dimmable", "DISK", 0.45, 0.45, 55, dim_prop="dim_lounge"),
    "down_lounge": light_data("LD_Downlight_Lounge_Dimmable", "DISK", 0.15, 0.15, 22, dim_prop="dim_lounge"),
    "task": light_data("LD_Task_Pendant_Linear", "RECTANGLE", 1.75, 0.06, 80, temp=(1.0, 0.93, 0.85)),
}
LIGHT_COLL = {"troffer": "Ceiling_Lights", "slot": "Ceiling_Lights", "down": "Ceiling_Lights",
              "down_conf": "Dimmable_Conference", "pend_conf": "Dimmable_Conference",
              "pend_lounge": "Dimmable_Lounge", "down_lounge": "Dimmable_Lounge", "task": "Task_Lights"}
FIXTURE_PROTO = {"troffer": ("troffer", 0.04), "slot": ("slot_linear", 0.03), "down": ("downlight", 0.02),
                 "down_conf": ("downlight", 0.02), "pend_conf": ("pendant_linear", 0.67),
                 "pend_lounge": ("pendant_dome", 0.76), "down_lounge": ("downlight", 0.02),
                 "task": ("pendant_linear", 0.67)}
nlights = 0


def light(kind, x, y, rz=0.0, tag=""):
    global nlights
    nlights += 1
    pn, drop = FIXTURE_PROTO[kind]
    fx = place(pn, x, y, rz, coll("Lighting/Fixtures"), f"Fixture_{kind}_{tag}_{nlights}", z=CEIL)
    fx.visible_diffuse = False
    fx.visible_shadow = False
    ob = bpy.data.objects.new(f"Light_{kind}_{tag}_{nlights}", LD[kind])
    ob.location = (x, y, CEIL - drop - 0.01)
    ob.rotation_euler.z = rz
    coll("Lighting/" + LIGHT_COLL[kind]).objects.link(ob)


def grid(rect_m, spacing, kind, tag, margin=0.6):
    x0, y0, x1, y1 = rect_m
    W, Dp = x1 - x0 - 2 * margin, y1 - y0 - 2 * margin
    nx, ny = max(1, round(W / spacing) + 1), max(1, round(Dp / spacing) + 1)
    pts = []
    for i in range(nx):
        for j in range(ny):
            x = x0 + margin + (W * i / (nx - 1) if nx > 1 else W / 2)
            y = y0 + margin + (Dp * j / (ny - 1) if ny > 1 else Dp / 2)
            pts.append((x, y))
    for x, y in pts:
        light(kind, x, y, tag=tag)
    return pts


ROOM_RECTS_M = []
for rid, name, kind, rect, doors, fl in ROOMS:
    rm = R(rect)
    ROOM_RECTS_M.append(rm)
    x0, y0, x1, y1 = rm
    W, Dp = x1 - x0, y1 - y0
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if kind in ("conf_large", "conf_med"):
        rz = 0 if W >= Dp else math.pi / 2
        light("pend_conf", cx, cy, rz, rid)
        grid(rm, 2.4, "down_conf", rid, margin=0.7)
    elif kind in ("meet_round", "lounge_11A", "lounge_11J", "mother"):
        light("pend_lounge" if kind != "meet_round" else "pend_conf", cx, cy, 0, rid) if kind == "meet_round" else None
        grid(rm, 1.6, "down_conf" if kind == "meet_round" else "down_lounge", rid, margin=0.6)
    elif kind in ("wc_men", "wc_women", "wc_unisex", "lobby", "vestibule"):
        grid(rm, 1.6, "down", rid, margin=0.55)
    elif kind == "office":
        if W * Dp > 30:
            grid(rm, 2.6, "troffer", rid, margin=1.0)
        else:
            light("troffer", cx, cy, 0, rid)
    else:
        if W * Dp > 6:
            grid(rm, 2.6, "troffer", rid, margin=0.8)
        else:
            light("troffer", cx, cy, 0, rid)
# task pendants over every pair of desks rows in open/large offices
for ob in list(coll("Furniture").all_objects):
    pass
for zid, name, kind, rect, fl in ZONES:
    rm = R(rect)
    ROOM_RECTS_M.append(rm)
    if kind == "lounge":
        grid(rm, 3.0, "pend_lounge", zid, margin=1.4)
        grid(rm, 2.4, "down_lounge", zid, margin=0.6)
    elif kind == "pantry":
        x0, y0, x1, y1 = R((1095, 330, 1117, 470))
        for j in range(3):
            light("pend_lounge", (x0 + x1) / 2, y0 + 0.8 + j * (y1 - y0 - 1.6) / 2, 0, zid)
        grid(rm, 1.8, "down", zid, margin=0.5)
    elif kind in ("openoffice", "opendesk"):
        grid(rm, 2.6, "troffer", zid, margin=0.9)
    else:
        grid(rm, 1.8, "down", zid, margin=0.4)

# Task pendants above desk rows (all rooms with >= 4 workstations)
for rid, c in CF.items():
    desks = [o for o in c.objects if o.name.startswith("Desk_")]
    if len(desks) < 4:
        continue
    for i, d in enumerate(desks[::2]):
        light("task", d.location.x, d.location.y, d.rotation_euler.z, rid)

# Circulation: linear slots on a grid wherever no room/zone/core is
xs = [p[0] for p in pts_m]
ys = [p[1] for p in pts_m]


def inside_poly(x, y, poly):
    c_ = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi:
            c_ = not c_
        j = i
    return c_


core_m = [R(r) for _, r in CORE]
step = 2.4
gx = min(xs) + 1.0
while gx < max(xs):
    gy = min(ys) + 1.0
    while gy < max(ys):
        ok = inside_poly(gx, gy, pts_m)
        if ok:
            for (a, b, c_, d) in ROOM_RECTS_M + core_m:
                if a - 0.35 <= gx <= c_ + 0.35 and b - 0.35 <= gy <= d + 0.35:
                    ok = False
                    break
        if ok:
            light("slot", gx, gy, 0, "corridor")
        gy += step
    gx += step

# Daylight: sun + physical sky
sun_d = bpy.data.lights.new("LD_Sun", "SUN")
sun_d.energy = 2.2
sun_d.angle = math.radians(1.5)
sun_d.color = (1.0, 0.96, 0.9)
sun = bpy.data.objects.new("Sun_Seattle_Afternoon", sun_d)
sun.rotation_euler = (math.radians(55), 0, math.radians(215))
coll("Lighting/Daylight").objects.link(sun)

world = bpy.data.worlds.new("World_Seattle_Sky")
scene.world = world
try:
    world.use_nodes = True
except Exception:
    pass
wn = world.node_tree
bg = wn.nodes.get("Background")
sky = wn.nodes.new("ShaderNodeTexSky")
for t in ("MULTIPLE_SCATTERING", "NISHITA", "HOSEK_WILKIE"):
    try:
        sky.sky_type = t
        break
    except Exception:
        continue
try:
    sky.sun_elevation = math.radians(35)
    sky.sun_rotation = math.radians(215)
except Exception:
    pass
wn.links.new(sky.outputs["Color"], bg.inputs["Color"])
bg.inputs["Strength"].default_value = 0.35

# -------------------------------------------------------- materials swatches
cm = coll("Materials")
cm.hide_render = True
for i, (nm, m) in enumerate(sorted(MATS.items())):
    mb = MB()
    mb.sphere(0, 0, 0.3, 0.3, m)
    new_obj(f"Swatch_{nm}", mb.mesh(f"Swatch_{nm}"), cm, (-6 + (i % 8) * 0.8, -4 - (i // 8) * 0.8, 0))

# ----------------------------------------------------------------- cameras
cs = coll("Cameras/Stills")
for name, eye, ez, tgt, tz, lens in STILLS:
    cd_ = bpy.data.cameras.new("CAM_" + name)
    cd_.lens = lens
    cd_.clip_start = 0.05
    ob = bpy.data.objects.new("CAM_" + name, cd_)
    ob.location = (*P(*eye), ez)
    direction = Vector((*P(*tgt), tz)) - ob.location
    ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cs.objects.link(ob)

# Overhead: orthographic, ceiling excluded via a separate view layer setup
cdo = bpy.data.cameras.new("CAM_00_Overhead_Ortho")
cdo.type = "ORTHO"
cdo.ortho_scale = (max(xs) - min(xs)) * 1.04
cdo.clip_end = 200
ob = bpy.data.objects.new("CAM_00_Overhead_Ortho", cdo)
ob.location = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, 60)
cs.objects.link(ob)
scene.camera = ob

# Walkthrough: filleted poly path at eye height, camera follows it
cwk = coll("Cameras/Walkthrough")
raw = [Vector((*P(x, y), 1.6)) for x, y in WALK]
pts = [raw[0]]
for i in range(1, len(raw) - 1):
    a, b, c_ = raw[i - 1], raw[i], raw[i + 1]
    d1, d2 = (b - a).normalized(), (c_ - b).normalized()
    r = min(1.4, (b - a).length / 2.2, (c_ - b).length / 2.2)
    p0, p1 = b - d1 * r, b + d2 * r
    for k in range(9):
        t = k / 8
        q = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * b + t ** 2 * p1   # quadratic fillet
        pts.append(q)
pts.append(raw[-1])
cu = bpy.data.curves.new("Walkthrough_Path", "CURVE")
cu.dimensions = "3D"
sp = cu.splines.new("POLY")
sp.points.add(len(pts) - 1)
for i, p in enumerate(pts):
    sp.points[i].co = (*p, 1)
path = bpy.data.objects.new("Walkthrough_Path", cu)
cwk.objects.link(path)
length = sum((pts[i + 1] - pts[i]).length for i in range(len(pts) - 1))
fps = 24
frames = int(length / 1.1 * fps)  # ~1.1 m/s walking pace
scene.render.fps = fps
scene.frame_start, scene.frame_end = 1, frames
cu.path_duration = frames
cu.use_path = True
cu.eval_time = 0
cu.keyframe_insert("eval_time", frame=1)
cu.eval_time = frames
cu.keyframe_insert("eval_time", frame=frames)
try:
    for fc in cu.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
except Exception:
    pass
cwd = bpy.data.cameras.new("CAM_Walkthrough")
cwd.lens = 20
cwd.clip_start = 0.05
cam = bpy.data.objects.new("CAM_Walkthrough", cwd)
cwk.objects.link(cam)
con = cam.constraints.new("FOLLOW_PATH")
con.target = path
con.use_curve_follow = True
con.forward_axis = "TRACK_NEGATIVE_Z"
con.up_axis = "UP_Y"
cam.rotation_euler = (0, 0, 0)

# ------------------------------------------------------------- render setup
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 96
scene.cycles.use_denoising = True
try:
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
except Exception:
    pass
scene.cycles.max_bounces = 6
scene.cycles.transparent_max_bounces = 12
scene.view_settings.view_transform = "AgX"
try:
    scene.view_settings.look = "AgX - Base Contrast"
except Exception:
    pass
scene.view_settings.exposure = 0.0
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080

meta = {"rooms": ROOM_INFO, "walk_length_m": round(length, 1), "walk_frames": frames,
        "lights": nlights, "walls": wall_count}
import json  # noqa
with open(os.path.join(OUT, "scripts", "_build_meta.json"), "w") as f:
    json.dump(meta, f, indent=1)

path_blend = os.path.join(OUT, "InfiniteCoworking_11F_v1.blend")
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path_blend), compress=True)
print("SAVED", path_blend, meta["walk_length_m"], frames, nlights, wall_count)

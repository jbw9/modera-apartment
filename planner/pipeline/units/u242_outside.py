"""The courtyard outside unit 242's windows, after the walkthrough video: the building opposite with its white windows and
glass balconies, the raised planting bed and the pavers, rendered once as the panorama the viewer hangs outside.
    blender -b --python u242_outside.py -- <out.jpg>
Feet here: x east, y north from the windows, z up from the courtyard; the unit's floor is 10 feet up."""
import math
import random
import sys

import bpy

OUT = sys.argv[sys.argv.index("--") + 1]
FT = 0.3048
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
rnd = random.Random(2)


def mat(name, rgb, rough=0.8, metal=0.0, noise=0.0, scale=4.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt, b = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    lin = [((c / 255 + 0.055) / 1.055) ** 2.4 for c in rgb]
    b.inputs["Base Color"].default_value = (*lin, 1)
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
    if noise:
        n, r, t = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeValToRGB"), nt.nodes.new("ShaderNodeTexCoord")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, 8
        r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.35, 0.65
        r.color_ramp.elements[0].color = (*[c * (1 - noise) for c in lin], 1)
        r.color_ramp.elements[1].color = (*[min(1, c * (1 + noise)) for c in lin], 1)
        for a, c in ((t.outputs["Object"], n.inputs["Vector"]), (n.outputs[0], r.inputs[0]), (r.outputs[0], b.inputs["Base Color"])):
            nt.links.new(a, c)
    return m


GREY, WHITE = mat("panel_grey", (176, 180, 188), noise=0.03, scale=0.3), mat("panel_white", (218, 219, 221), noise=0.02, scale=0.3)
TRIM, GLASS, RAIL = mat("trim", (236, 236, 236), 0.5), mat("glass", (38, 44, 48), 0.06, 0.0), mat("rail", (40, 41, 44), 0.5)
SEAM, CONC, PAVE = mat("seam", (150, 154, 162)), mat("concrete", (164, 163, 158), noise=0.12), mat("pavers", (150, 150, 147), noise=0.08, scale=1.0)
MULCH, WOOD, VENT = mat("mulch", (78, 50, 38), noise=0.5, scale=9.0), mat("bench", (196, 128, 62), 0.6, noise=0.15, scale=2.0), mat("vent", (196, 199, 205), 0.6)
CURT = mat("curtain", (196, 194, 188))
PANE = bpy.data.materials.new("pane")
PANE.use_nodes = True
PANE.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.75, 0.85, 0.85, 1)
PANE.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.05
PANE.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.35


def box(x0, x1, y0, y1, z0, z1, m):
    v = [(x * FT, y * FT, z * FT) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    me = bpy.data.meshes.new("b")
    me.from_pydata(v, [], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    me.materials.append(m)
    sc.collection.objects.link(bpy.data.objects.new("b", me))


def window(x, z, w, h, Y, hopper=True, left=True):
    """White-framed window in the facade at y = Y; the narrow side opens at the bottom, like the unit's own."""
    box(x, x + w, Y - 0.12, Y, z, z + h, TRIM)
    k = x + w * (0.34 if left else 0.66)
    for a, b, c, d in ((x + 0.22, k - 0.1, z + 0.22, z + h * 0.36), (x + 0.22, k - 0.1, z + h * 0.36 + 0.18, z + h - 0.22), (k + 0.1, x + w - 0.22, z + 0.22, z + h - 0.22)) if hopper else \
            ((x + 0.22, x + w - 0.22, z + 0.22, z + h * 0.34), (x + 0.22, x + w - 0.22, z + h * 0.34 + 0.18, z + h - 0.22)):
        box(a, b, Y - 0.16, Y - 0.1, c, d, GLASS)
        if rnd.random() < 0.25:
            box(a, a + (b - a) * rnd.uniform(0.3, 1), Y - 0.17, Y - 0.165, c, d, CURT)


def balcony(x, z, w, Y):
    box(x, x + w, Y - 0.12, Y, z, z + 7.6, TRIM)
    box(x + 0.2, x + w / 2 - 0.1, Y - 0.16, Y - 0.1, z + 0.2, z + 7.4, GLASS)
    box(x + w / 2 + 0.1, x + w - 0.2, Y - 0.16, Y - 0.1, z + 0.2, z + 7.4, GLASS)
    box(x - 0.6, x + w + 0.6, Y - 1.5, Y, z - 0.45, z - 0.1, RAIL)
    box(x - 0.6, x + w + 0.6, Y - 1.5, Y - 1.4, z + 3.3, z + 3.5, RAIL)
    for q in (x - 0.6, x + w / 2 - 0.05, x + w + 0.5):
        box(q, q + 0.1, Y - 1.5, Y - 1.4, z - 0.1, z + 3.4, RAIL)
    box(x - 0.5, x + w + 0.5, Y - 1.47, Y - 1.43, z, z + 3.3, PANE)


Y0, FL = 50.0, 10.0
for x0, x1, m, Y in ((-140, -14, WHITE, Y0 - 2), (-14, 34, GREY, Y0), (34, 150, WHITE, Y0 - 1.2)):
    box(x0, x1, Y, Y + 30, 0, 52, m)
    for f in range(1, 6):
        for dz in (0.0, 3.3, 6.6):
            box(x0, x1, Y - 0.03, Y, f * FL + dz - 0.04, f * FL + dz + 0.04, SEAM)
    x = x0 + 6
    while x < x1:
        box(x - 0.03, x + 0.03, Y - 0.03, Y, 0, 52, SEAM)
        x += 12
    i, x = 0, x0 + 4
    while x < x1 - 8:
        for f in range(5):
            z = f * FL
            if f == 0:
                window(x, 0.3, 7.5, 7.6, Y, hopper=bool(i % 2))
            elif m is WHITE and i % 3 == 0:
                balcony(x, z + 0.5, 6.4, Y)
            elif i % 3 == 2:
                window(x + 1.5, z + 1.7, 3.6, 6.4, Y, hopper=False)
            else:
                window(x, z + 1.7, 7.0, 6.6, Y, left=i % 2 == 0)
            if f:
                for q in (9.0, 11.0):
                    if x + q + 1.3 < x1:
                        box(x + q, x + q + 1.2, Y - 0.8, Y, z + 0.3, z + 1.1, VENT)
        x += 13.5
        i += 1
    box(x0, x1, Y - 0.3, Y + 30, 52, 53.2, RAIL)

box(-150, 150, -8, 90, -1.0, 0, PAVE)
for k in range(-50, 51):
    box(k * 3 - 0.03, k * 3 + 0.03, -8, 48, 0, 0.012, CONC)
for k in range(0, 17):
    box(-150, 150, k * 3 - 0.03, k * 3 + 0.03, 0, 0.012, CONC)
# the raised bed, stepping in as it runs east
for x0, x1, a, b in ((-90, -4, 15, 41), (-4, 110, 9, 41)):
    box(x0, x1, a, b, 0, 2.3, MULCH)
    box(x0, x1, a - 0.6, a, 0, 2.7, CONC)
    box(x0, x1, b, b + 0.6, 0, 2.7, CONC)
box(-4.6, -4, 9, 15.6, 0, 2.7, CONC)
for x, y, w in ((-22, 9, 9), (-20, 12.2, 9), (10, 44, 16), (40, 44, 12)):
    box(x, x + w, y, y + 1.3, 1.2, 1.55, WOOD)
    for q in (x + 1, x + w - 2):
        box(q, q + 1, y + 0.1, y + 1.2, 0, 1.2, CONC)


def leafy(x, y, z, r, h, n, size, greens, up=0.0):
    """Cloud of small leaves, as one mesh."""
    vs, fs, mi = [], [], []
    for _ in range(n):
        a, t, s = rnd.uniform(0, 6.283), rnd.random(), math.sqrt(rnd.random())
        rr = r * s * (1 - up * t)
        c = (x + rr * math.cos(a), y + rr * math.sin(a), z + h * t)
        L, yaw, p = size * rnd.uniform(0.6, 1.3), rnd.uniform(0, 6.283), rnd.uniform(-0.6, 0.9)
        d = (math.cos(yaw) * math.cos(p), math.sin(yaw) * math.cos(p), math.sin(p))
        e = (-math.sin(yaw) * 0.35, math.cos(yaw) * 0.35, rnd.uniform(-0.2, 0.2))
        k = len(vs)
        vs += [tuple((c[i] + L * q) * FT for i, q in enumerate(v)) for v in ((0, 0, 0), tuple(0.5 * d[i] + e[i] for i in range(3)), d, tuple(0.5 * d[i] - e[i] for i in range(3)))]
        fs.append((k, k + 1, k + 2, k + 3))
        mi.append(rnd.randrange(len(greens)))
    me = bpy.data.meshes.new("leaves")
    me.from_pydata(vs, [], fs)
    for g in greens:
        me.materials.append(g)
    me.polygons.foreach_set("material_index", mi)
    sc.collection.objects.link(bpy.data.objects.new("leaves", me))


DARK = [mat("g%d" % i, c, 0.6) for i, c in enumerate(((46, 74, 44), (58, 90, 50), (36, 60, 42)))]
FRESH = [mat("h%d" % i, c, 0.6) for i, c in enumerate(((92, 126, 58), (112, 146, 70), (78, 110, 52)))]
BARK = mat("bark", (96, 80, 66))
for i in range(70):
    x, y = rnd.uniform(-85, 100), rnd.uniform(12 if i % 2 else 17, 39)
    if x < -3 and y < 17:
        continue
    r = rnd.uniform(0.8, 1.7)
    leafy(x, y, 2.2, r, r * 1.4, 700, 0.3, rnd.choice((DARK, FRESH)), up=0.4)
for x, y, h in ((-30, 24, 12), (-12, 30, 13), (3, 22, 12), (16, 29, 14), (27, 18, 12), (44, 28, 14), (63, 22, 13), (-52, 27, 13)):   # young trees
    box(x - 0.1, x + 0.1, y - 0.1, y + 0.1, 2.2, 2.2 + h * 0.8, BARK)
    leafy(x, y, 2.2 + h * 0.25, h * 0.2, h * 0.8, 2600, 0.33, FRESH, up=0.55)
for x, y, h in ((9, 15, 11), (35, 33, 14), (-20, 35, 12), (54, 16, 12)):   # weeping cedars
    leafy(x, y, 2.3, h * 0.2, h, 6500, 0.36, DARK, up=0.92)

w = sc.world = bpy.data.worlds.new("sky")
w.use_nodes = True
nt = w.node_tree
bg, tc, n, r = nt.nodes["Background"], nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeValToRGB")
n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 2.2, 9
r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.38, 0.66
r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (0.52, 0.63, 0.78, 1), (0.93, 0.94, 0.95, 1)
for a, b in ((tc.outputs["Generated"], n.inputs["Vector"]), (n.outputs[0], r.inputs[0]), (r.outputs[0], bg.inputs[0])):
    nt.links.new(a, b)
bg.inputs[1].default_value = 1.0
L = bpy.data.lights.new("sun", "SUN")
L.energy, L.angle = 1.1, 0.3
sun = bpy.data.objects.new("sun", L)
sun.rotation_euler = (math.radians(48), 0, math.radians(-25))
sc.collection.objects.link(sun)

cam = bpy.data.cameras.new("pano")
cam.type = "PANO"
cam.panorama_type = "EQUIRECTANGULAR"
ob = bpy.data.objects.new("pano", cam)
ob.location = (4 * FT, -0.8 * FT, 15.2 * FT)   # between the two windows, at eye height
ob.rotation_euler = (math.radians(90), 0, 0)   # looking north: the middle of the picture
sc.collection.objects.link(ob)
sc.camera = ob
sc.render.engine = "CYCLES"
c = sc.cycles
c.samples, c.use_denoising, c.max_bounces = 96, True, 4
sc.render.resolution_x, sc.render.resolution_y = 6144, 3072
sc.render.use_border, sc.render.use_crop_to_border = True, True   # only the half the windows look out on
sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = 0.25, 0.75, 0.0, 1.0
sc.view_settings.view_transform = "Standard"
sc.view_settings.exposure = -0.1
sc.render.image_settings.file_format, sc.render.image_settings.quality = "JPEG", 88
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)

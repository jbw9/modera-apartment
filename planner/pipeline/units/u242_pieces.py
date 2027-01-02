"""The furniture of unit 242, each piece modelled on the product it stands for (sizes from the shop's own page), and the
few built-ins of the unit the kit has no part for. Placement is as in kit/furniture.py."""
import math
import random
from contextlib import contextmanager

import bmesh
from mathutils import Matrix, Vector

from kit import bath, core, lights
from kit.core import at, box, cyl, mat, tag, tube
from kit.furniture import _lathe, _piece, _pillow, _sharp, _soft

BIRCH, PINE, WALNUT = (214, 184, 146), (224, 190, 142), (104, 78, 60)


def curve(pts, n=6):
    """Smooth line through the points (Catmull-Rom)."""
    p = [Vector(q) for q in pts]
    p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(n):
            t = i / n
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [p[-2]]


def ribbon(name, pts, u0, u1, thick, m, puff=0.0):
    """A strip of bent wood (or a long cushion) as wide as u0..u1, following the (v, z) line; puff rounds its edges."""
    p = curve(pts)
    nrm = []
    for i in range(len(p)):
        d = (p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]).normalized()
        nrm.append(Vector((-d.y, d.x)))
    bm = bmesh.new()
    h, r = thick / 2, min(puff, abs(u1 - u0) / 2)
    sec = [(u0, -h), (u1, -h), (u1, h), (u0, h)] if not puff else \
        [((u0 + r if s < 0 else u1 - r) + s * r * math.cos(a), h * math.sin(a)) for s, rng in ((1, range(-3, 4)), (-1, range(3, -4, -1)))
         for a in (k * math.pi / 6 for k in rng)]
    rings = [[bm.verts.new((u, (q + k * w).x, (q + k * w).y)) for u, w in sec] for q, k in zip(p, nrm)]
    for a, b in zip(rings, rings[1:]):
        for i in range(len(sec)):
            j = (i + 1) % len(sec)
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _sharp(core.emit(name, bm, m))


# ------------------------------------------------------------------ living room
def saltsjobaden(name, x, y, facing, room):
    """SALTSJOBADEN sofa with chaise, 87 3/4 x 58 1/4 x 35 3/8, seat 18 1/8 high, chaise on the right as you look at it."""
    m, W, arm = mat("fabric", (222, 211, 190)), 87.75, 4.2
    inner, depth, zl, zb, sh = W - 2 * arm, 35.5, 5.6, 11.5, 18.1
    cw, v0 = inner / 3, 0.9
    with _piece(x, y, facing, room, None):
        _soft(name + "_base", -W / 2 + 0.4, W / 2 - 0.4, v0 + 0.5, v0 + depth - 0.8, zl, zb, m, r=0.8)
        _soft(name + "_back", -W / 2 + arm, W / 2 - arm, v0, v0 + 5, zl, 29, m, r=1.6)
        for s in (-1, 1):
            _soft(name + "_arm", *sorted((s * inner / 2, s * W / 2)), v0, v0 + depth, zl, 23.6, m, r=1.3)
        c0 = inner / 2 - 27.5
        _soft(name + "_chaise", c0, inner / 2, v0 + depth - 3, 57.8, zl, zb, m, r=0.8)
        _soft(name + "_seat", -inner / 2 + 0.1, c0 - 0.1, v0 + 4.5, v0 + depth + 0.3, zb, sh, m, r=1.7, puff=0.6)
        _soft(name + "_seat", c0 + 0.1, inner / 2 - 0.1, v0 + 4.5, 58.25, zb, sh, m, r=1.7, puff=0.6)
        for i in range(3):
            u = -inner / 2 + (i + 0.5) * cw
            _soft(name + "_cushion", u - cw / 2 + 0.2, u + cw / 2 - 0.2, v0 + 4.6, v0 + 11.0, sh - 0.4, 34.6, m, r=2.4, puff=1.3, lean=11)
        for u, v in [(s * (W / 2 - 3), q) for s in (-1, 1) for q in (v0 + 3, v0 + depth - 3)] + [(c0 + 3, 54.5), (inner / 2 - 3, 54.5)]:
            box(name + "_leg", u - 0.9, u + 0.9, v - 0.9, v + 0.9, 0, zl, mat("wood", (62, 46, 38)))
        core.footprint(name, -W / 2, W / 2, v0, v0 + depth, 35.4)
        core.footprint(name + "_chaise", c0, inner / 2, v0 + depth, 58.25, sh)
    return sh


def poang(name, x, y, facing, room):
    """POANG armchair, 26 3/4 wide, 32 1/4 deep, 39 3/8 high, seat 16 1/2; (x, y) is its middle."""
    wood, cloth = mat("wood", WALNUT), mat("fabric", (205, 200, 188))
    with _piece(x, y, facing, room, None), at(0, -16.1):
        for s in (-1, 1):
            u0, u1 = sorted((s * 11.1, s * 13.35))
            ribbon(name + "_side", [(3.5, 0.6), (14, 0.55), (24.5, 0.6), (27.6, 2.2), (28.0, 6), (28.6, 13), (29.0, 18.2), (27.0, 20.9), (22, 21.9), (13, 22.6), (4.6, 23.0)], u0, u1, 0.95, wood)
            a, b = sorted((s * 8.6, s * 10.9))
            ribbon(name + "_rail", [(28.6, 15.2), (22, 13.7), (14, 12.0), (8.6, 12.6), (5.6, 17), (3.4, 25), (0.9, 37.4)], a, b, 0.9, wood)
            box(name + "_join", *sorted((s * 10.4, s * 11.3)), 27.0, 28.4, 13.2, 14.8, wood)
            box(name + "_join", *sorted((s * 10.4, s * 11.3)), 3.5, 5.0, 21.0, 23.0, wood)
        box(name + "_cross", -11.1, 11.1, 5.0, 6.8, 0.3, 1.1, wood)
        box(name + "_cross", -11.1, 11.1, 27.4, 28.3, 10.2, 12.4, wood)
        ribbon(name + "_cushion", [(31.0, 15.4), (29.0, 17.3), (21, 15.9), (13.5, 14.1), (9.9, 15.0), (7.6, 19), (5.5, 26), (2.4, 38.0)], -10.9, 10.9, 2.9, cloth, puff=1.2)
        with tag(group="N"):   # the quilted seams: thinner than a texel of the lightmap, which would break them into dots
            for i, (v, z) in enumerate(((23.5, 17.6), (19, 16.8), (14.5, 15.8), (9.6, 18.3), (8.4, 22.0), (7.2, 25.8), (6.1, 29.5))):
                tube(name + "_seam_%d" % i, [(-10.0, v, z), (10.0, v, z)], 0.09, mat("fabric", (186, 181, 168)), seg=6)
        core.footprint(name, -13.4, 13.4, 1, 31, 39.4)


def nordviken(name, x, y, facing, room):
    """NORDVIKEN counter stool, 15 3/4 x 17 3/4 x 34 5/8, seat 24 3/8, with a 2 inch AKERVINDEFLY cushion on it; (x, y) is its middle."""
    w, sh = mat("trim_paint", (240, 240, 237)), 24.4
    with _piece(x, y, facing, room, None):
        for s in (-1, 1):
            a, b = sorted((s * 6.3, s * 7.7))
            ribbon(name + "_post", [(-8.1, 0), (-7.3, 8), (-6.6, 17), (-6.3, 24), (-6.9, 29), (-8.0, 34.6)], a, b, 1.5, w)
            box(name + "_leg", a, b, 6.3, 7.8, 0, sh - 0.8, w)
            box(name + "_apron", *sorted((s * 6.6, s * 7.4)), -6.0, 6.3, sh - 3.2, sh - 0.8, w)
            box(name + "_rail", *sorted((s * 6.6, s * 7.3)), -7.0, 6.3, 7.6, 9.2, w)
        box(name + "_apron", -6.3, 6.3, 6.6, 7.4, sh - 3.2, sh - 0.8, w)
        box(name + "_apron", -6.3, 6.3, -6.7, -6.0, sh - 3.2, sh - 0.8, w)
        box(name + "_foot", -6.3, 6.3, 6.5, 7.6, 4.2, 5.5, w)
        box(name + "_rail", -6.3, 6.3, -7.4, -6.6, 11.0, 12.4, w)
        box(name + "_seat", -7.85, 7.85, -5.5, 8.1, sh - 0.8, sh, w)
        box(name + "_seat", -6.25, 6.25, -6.9, -5.5, sh - 0.8, sh, w)
        ribbon(name + "_back", [(-7.35, 29.9), (-7.65, 32.2), (-8.05, 34.5)], -6.3, 6.3, 0.75, w)
        _soft(name + "_cushion", -7.4, 7.4, -5.4, 9.6, sh, sh + 2.0, mat("fabric", (224, 220, 211)), r=0.7, puff=0.15)
        core.footprint(name, -7.9, 7.9, -8.8, 9.6, 34.6)


def rug(name, x, y, width, depth, rgb, room):
    """AERENDE high pile rug: 1 1/4 inch of pile with a soft edge; (x, y) is its middle."""
    with _piece(x, y, "S", room, None):
        _soft(name, -width / 2, width / 2, -depth / 2, depth / 2, 0.05, 1.0, mat("rug", rgb), r=0.45)


def blanket(name, x, y, z, facing, width, on, drop, rgb, room):
    """Throw laid a little askew over the end of the chaise, with its fringe. (x, y) is the middle of the edge it falls over."""
    m, rs = mat("fabric", rgb), random.Random(5)
    with _piece(x, y, facing, room, None):
        bm, U, V, L = bmesh.new(), 40, 44, on + drop
        vs = []
        for j in range(V + 1):
            s = L * j / V
            for i in range(U + 1):
                u = width * (i / U - 0.5)
                lift = 0.16 * math.sin(0.55 * u + 0.12 * s) + 0.12 * math.sin(0.23 * u - 0.3 * s + 1)
                a = max(0.0, min(1.0, (s - on + 1.5) / 3.0)) * math.pi / 2   # round the edge
                if s < on - 1.5:
                    v, h = s - on, 0.45 + lift
                elif s < on + 1.5:
                    v, h = -1.5 + 2.1 * math.sin(a), 0.45 - 2.1 * (1 - math.cos(a)) + lift * math.cos(a)
                else:
                    v, h = 0.6 + 1.1 * abs(lift), 0.45 - 2.1 - (s - on - 1.5)
                vs.append(bm.verts.new((u + 0.07 * (s - on) + 0.15 * math.sin(s * 0.4), v, z + h)))
        for j in range(V):
            for i in range(U):
                k = j * (U + 1) + i
                bm.faces.new((vs[k], vs[k + 1], vs[k + U + 2], vs[k + U + 1]))
        ob = core.emit(name, bm, m, True)
        sol = ob.modifiers.new("thick", "SOLIDIFY")
        sol.thickness = 0.22 * core.IN
        for i in range(0, 41, 1):
            u = width * (i / 40 - 0.5) + 0.07 * (drop + 1)
            box(name + "_fringe", u - 0.09, u + 0.09, 0.7, 0.95, z - drop - 2.9 + rs.uniform(-0.2, 0.2), z - drop - 0.1, m)


def vittsjo(name, x, y, room):
    """VITTSJO round glass coffee table, 29 1/2 across, 17 3/4 high."""
    R, me = 14.75, mat("plastic", (214, 203, 184))
    ring = lambda r, z, t: tube(name + "_ring", [(r * math.cos(a), r * math.sin(a), z) for a in (k * math.pi / 32 for k in range(65))], t, me, seg=8)
    with _piece(x, y, "S", room, None):
        cyl(name + "_glass", (0, 0), 17.35, 17.6, R - 0.5, mat("glass"), seg=64)
        ring(R - 0.35, 17.45, 0.36)
        cyl(name + "_shelf", (0, 0), 5.0, 5.7, R - 0.9, mat("wood", (128, 92, 66)), seg=64)
        for k in range(4):
            a = math.pi / 4 + k * math.pi / 2
            u, v = (R - 0.45) * math.cos(a), (R - 0.45) * math.sin(a)
            box(name + "_leg", u - 0.5, u + 0.5, v - 0.5, v + 0.5, 0, 17.3, me)
        core.footprint(name, -R, R, -R, R, 17.75)


def kinnahult(name, x, y, room):
    """KINNAHULT floor lamp: turned ash pole, white shade, 59 high, shade 15 across, base 12."""
    ash = mat("wood", (218, 190, 158))
    beads = [(0.55, 1.5), (0.55, 36)]
    for z in (37.5, 40.5, 43.5, 46.5):
        beads += [(0.5, z), (0.85, z + 1.5)]
    with _piece(x, y, "S", room, None):
        _lathe(name + "_base", (0, 0), [(0, 0), (5.9, 0), (5.9, 0.7), (5.0, 1.5), (0, 1.5)], ash, seg=48)
        _lathe(name + "_pole", (0, 0), [(0, 1.4)] + beads + [(0.5, 49.5), (0, 49.5)], ash, seg=16)
        ob = _lathe(name + "_shade", (0, 0), [(7.5, 48.3), (5.3, 59), (5.15, 59), (7.35, 48.3), (7.5, 48.3)], mat("emit_shade"), seg=48)
        ob.visible_shadow = False
        lights.bulb(name + "_bulb", 0, 0, 53.5, 5.0)
        core.footprint(name, -6, 6, -6, 6, 59)


@contextmanager
def relocating(x, y, facing, x1, y1, facing1):
    """One piece with two places: built at (x, y, facing), and lit by the bake a second time at (x1, y1, facing1).
    Returns its number among the parts that move."""
    def pose(*p):
        with at(*p):
            return core.TO_BLENDER @ core._stack[-1]
    a, b = pose(x, y, facing), pose(x1, y1, facing1)
    core.MOVES.append([Matrix.Identity(4), b @ a.inverted(), 0.0, a.translation])
    with tag(group="M", move=len(core.MOVES) - 1, coll="furniture"), at(x, y, facing):
        yield len(core.MOVES) - 1


TV_W, TV_H = 48.4, 27.9   # a 55 inch television
STAND = dict(base=(16.7, 15.1), tv=(0.2, 2.4))   # tv: how far in front of the base's middle the television's back and face are


def rolling_tv(name):
    """Rfiver rolling TV stand, base 16.7 x 15.1, with a 55 inch television. Inside relocating()."""
    bw, bd = STAND["base"]
    v0, v1 = STAND["tv"]
    white, zc = mat("plastic", (238, 238, 235)), 49.5
    _soft(name + "_base", -bw / 2, bw / 2, -bd / 2, bd / 2, 2.5, 3.5, mat("wood", (222, 197, 160)), r=0.4)
    for u in (-bw / 2 + 1.3, bw / 2 - 1.3):
        for v in (-bd / 2 + 1.3, bd / 2 - 1.3):
            cyl(name + "_wheel", (v, 1.05), u - 0.9, u - 0.35, 1.05, mat("appliance_black"), axis="u", seg=20)
            cyl(name + "_wheel", (v, 1.05), u + 0.35, u + 0.9, 1.05, mat("appliance_black"), axis="u", seg=20)
            box(name + "_caster", u - 0.35, u + 0.35, v - 0.5, v + 0.5, 1.0, 2.5, white)
    cyl(name + "_pole", (0, -2.6), 3.4, zc + 4, 1.05, white, seg=24)
    _soft(name + "_shelf", -5.9, 5.9, -3.4, 5.3, 24.4, 25.0, white, r=0.25)
    cyl(name + "_collar", (0, -2.6), 23.0, 24.6, 1.5, white, seg=24)
    box(name + "_power", 1.1, 2.9, -3.7, -1.6, 11.5, 19.5, white)
    box(name + "_mount", -9, 9, -1.5, v0, zc - 3, zc + 3, white)
    box(name + "_tv_back", -TV_W / 2 + 6, TV_W / 2 - 6, v0, v0 + 1.3, zc - TV_H / 2 + 1, zc + TV_H / 2 - 7, mat("appliance_black"))
    _soft(name + "_tv", -TV_W / 2, TV_W / 2, v0 + 1.3, v1, zc - TV_H / 2, zc + TV_H / 2, mat("appliance_black"), r=0.2)
    box(name + "_screen", -TV_W / 2 + 0.3, TV_W / 2 - 0.3, v1, v1 + 0.03, zc - TV_H / 2 + 0.5, zc + TV_H / 2 - 0.3, mat("screen"))


# ------------------------------------------------------------------ the desk and what stands on it
def slab(name, w, h, t, u, v, z, lean, m, off=0.0, lift=0.0):
    """Upright plate w x h, t thick, whose foot is at (u, v, z) and whose top leans back; off and lift move it along its own face."""
    bm, a = bmesh.new(), math.radians(lean)
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.transform(bm, verts=bm.verts, matrix=Matrix.Translation((u, v, z)) @ Matrix.Rotation(a, 4, "X") @ Matrix.Translation((0, off + t / 2, lift + h / 2)) @ Matrix.Diagonal((w, t, h, 1)))
    return core.emit(name, bm, m)


def keys(name, rows, pitch, u, v, z, tilt, rgbs, cap=(0.66, 0.5), high=0.3):
    """Keycaps, in rows from the back: [(width in keys, colour)]. u is the left end, v the back. Smaller than the lightmap can hold, so the viewer lights them."""
    with tag(group="N"):
        bm, R = bmesh.new(), Matrix.Translation((u, v, z)) @ Matrix.Rotation(math.radians(-tilt), 4, "X")
        for j, row in enumerate(rows):
            a = 0.0
            for w, c in row:
                mid, half = (a + w / 2) * pitch, w * pitch / 2 - (pitch - cap[0]) / 2
                inset = (cap[0] - cap[1]) / 2
                lo = [bm.verts.new(R @ Vector((mid + s * half, (j + 0.5) * pitch + q * cap[0] / 2, 0))) for s, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                hi = [bm.verts.new(R @ Vector((mid + s * (half - inset), (j + 0.5) * pitch + q * cap[1] / 2, high))) for s, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                for f in [hi] + [[lo[k], lo[(k + 1) % 4], hi[(k + 1) % 4], hi[k]] for k in range(4)]:
                    bm.faces.new(f).material_index = c
                a += w
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        core.emit(name, bm, [mat("fabric", c) for c in rgbs])


def sandsberg(name, x, y, facing, room):
    """SANDSBERG table as a desk, 43 1/4 x 26 3/8 x 29 1/2."""
    W, D, H, me = 21.6, 26.4, 29.5, mat("black_metal", (30, 30, 30))
    with _piece(x, y, facing, room, None), at(0, 0.5):
        box(name + "_top", -W, W, 0, D, H - 0.8, H, mat("wood", (38, 36, 35)))
        for v in (0.7, D - 1.7):
            box(name + "_rail", -W + 1.6, W - 1.6, v, v + 1.0, H - 2.4, H - 0.8, me)
        for u in (-W + 0.7, W - 1.7):
            box(name + "_rail", u, u + 1.0, 1.7, D - 1.7, H - 2.4, H - 0.8, me)
            for v in (1.2, D - 1.2):
                cyl(name + "_leg", (u + 0.5, v), 0, H - 0.8, 0.65, me, seg=20)
        core.footprint(name, -W, W, 0, D, H)
    return H


def monitor_arm(name, x, y, facing, z, pole, screen, room, width=24.1, high=14.1, up=43.0):
    """A 27 inch monitor on a slim black tube arm clamped to the back of the desk. pole: u of the clamp; screen: u and v of the monitor's face."""
    me, bk, (su, sv) = mat("black_metal", (26, 26, 27)), mat("appliance_black", (24, 24, 26)), screen
    with _piece(x, y, facing, room, None):
        _soft(name + "_clamp", pole - 1.7, pole + 1.7, 0.5, 4.3, z, z + 0.5, me, r=0.2)
        box(name + "_clamp", pole - 1.2, pole + 1.2, 0.1, 0.5, z - 2.6, z + 0.5, me)
        box(name + "_clamp", pole - 1.2, pole + 1.2, 0.5, 3.2, z - 2.9, z - 2.6, me)
        cyl(name + "_pole", (pole, 2.4), z + 0.5, up + 4.6, 0.62, me, seg=24)
        cyl(name + "_collar", (pole, 2.4), up - 1.0, up + 1.0, 0.95, me, seg=24)
        elbow = ((pole + su) / 2 + 1.5, 2.9)
        cyl(name + "_elbow", elbow, up - 1.0, up + 1.0, 0.95, me, seg=24)
        tube(name + "_arm", [(pole, 2.4, up), (*elbow, up)], 0.55, me, seg=16)
        tube(name + "_arm", [(*elbow, up), (su, sv - 2.6, up)], 0.55, me, seg=16)
        box(name + "_plate", su - 2, su + 2, sv - 3.0, sv - 2.3, up - 2, up + 2, me)
        _soft(name + "_back", su - 7.5, su + 7.5, sv - 2.3, sv - 0.8, up - 4.6, up + 4.6, bk, r=0.6)
        _soft(name + "_case", su - width / 2, su + width / 2, sv - 0.9, sv, up - high / 2, up + high / 2, bk, r=0.2)
        box(name + "_screen", su - width / 2 + 0.25, su + width / 2 - 0.25, sv, sv + 0.03, up - high / 2 + 0.55, up + high / 2 - 0.25, mat("screen"))


def macbook(name, x, y, facing, z, room):
    """A 14 inch MacBook Pro, open; (x, y) is the middle of its hinge."""
    al, k = mat("nickel", (176, 177, 180)), (26, 26, 28)
    with _piece(x, y, facing, room, None):
        _soft(name + "_base", -6.15, 6.15, 0, 8.7, z, z + 0.55, al, r=0.2)
        slab(name + "_lid", 12.3, 8.5, 0.2, 0, 0.35, z + 0.5, 20, al)
        slab(name + "_screen", 12.0, 8.1, 0.03, 0, 0.35, z + 0.5, 20, mat("screen"), off=0.2, lift=0.25)
        with tag(group="N"):
            box(name + "_well", -5.5, 5.5, 1.2, 5.3, z + 0.55, z + 0.56, mat("fabric", (18, 18, 19)))
            box(name + "_pad", -2.6, 2.6, 5.5, 8.5, z + 0.55, z + 0.56, mat("nickel", (160, 161, 164)))
        row = [(1, 0)] * 14
        keys(name + "_keys", [row, row[:13] + [(1.0, 0)], [(1.25, 0)] + row[:11] + [(1.75, 0)], [(1.75, 0)] + row[:10] + [(2.25, 0)], row[:3] + [(1.2, 0), (5.1, 0), (1.2, 0)] + [(1.17, 0)] * 3],
             0.78, -5.46, 1.3, z + 0.56, 0, [k], cap=(0.68, 0.66), high=0.04)


def keychron(name, x, y, facing, z, room):
    """A Keychron mechanical keyboard, the 75 percent layout: grey caps and an orange Esc. (x, y) is the middle of its back edge."""
    case, L, D, O, t = mat("plastic", (52, 54, 58)), 0, 1, 2, 5.0
    with _piece(x, y, facing, room, None):
        bm = bmesh.new()
        sec = [(0, z + 0.25), (5.05, z + 0.1), (5.05, z + 0.55), (0, z + 1.0)]
        ends = [[bm.verts.new((u, v, h)) for v, h in sec] for u in (-6.3, 6.3)]
        for i in range(4):
            bm.faces.new((ends[0][i], ends[0][(i + 1) % 4], ends[1][(i + 1) % 4], ends[1][i]))
        bm.faces.new(ends[0])
        bm.faces.new(ends[1][::-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        core.emit(name, bm, case)
        for u in (-5, 5):
            box(name + "_foot", u - 0.8, u + 0.8, 0.3, 0.8, z, z + 0.3, case)
        l, d = (1, L), (1, D)
        keys(name + "_keys", [[(1, O)] + [l] * 4 + [d] * 4 + [l] * 4 + [d] * 3, [l] * 13 + [(2, D), d], [(1.5, D)] + [l] * 12 + [(1.5, L), d], [(1.75, D)] + [l] * 11 + [(2.25, D), d],
                              [(2.25, D)] + [l] * 10 + [(1.75, D), d, d], [(1.25, D)] * 3 + [(6.25, L)] + [d] * 6],
             0.75, -6.0, 0.28, z + 0.98, t, [(214, 212, 206), (98, 100, 104), (226, 112, 58)])


def flintan(name, x, y, facing, room):
    """FLINTAN office chair with armrests: 28 across the foot, seat 18 1/8 x 19 1/4, 41 high. (x, y) is its middle."""
    fr, cloth, net = mat("plastic", (206, 196, 184)), mat("fabric", (208, 194, 182)), mat("fabric", (190, 177, 166))
    dark = mat("appliance_black", (40, 40, 42))
    back = lambda z: -8.6 - 0.15 * (z - 20) + 1.3 * math.sin(math.pi * min(1, max(0, (z - 19) / 15)))   # how far back, with the lumbar curve
    with _piece(x, y, facing, room, None):
        for i in range(5):
            a = math.pi / 2 + i * 2 * math.pi / 5
            c, s = math.cos(a), math.sin(a)
            tube(name + "_foot", [(1.2 * c, 1.2 * s, 4.6), (6 * c, 6 * s, 4.2), (12.2 * c, 12.2 * s, 3.3)], 0.72, fr, seg=10)
            cyl(name + "_stem", (12.2 * c, 12.2 * s), 2.0, 3.6, 0.5, dark, seg=12)
            for q in (-0.55, 0.55):
                with at(12.2 * c - q * s, 12.2 * s + q * c, math.degrees(a) + 90):
                    cyl(name + "_wheel", (0, 1.1), -0.35, 0.35, 1.1, dark, axis="v", seg=20)
        cyl(name + "_hub", (0, 0), 3.6, 6.6, 1.5, fr, seg=24)
        cyl(name + "_lift", (0, 0), 6.6, 14.6, 0.85, dark, seg=20)
        box(name + "_plate", -3.6, 3.6, -5.5, 4.5, 14.4, 15.8, dark)
        _soft(name + "_seat", -9.05, 9.05, -8.6, 10.6, 15.7, 18.9, cloth, r=1.4, puff=0.45)
        n = 56   # the back: a rounded hoop, its net and the strips that hold the small of the back
        hoop = []
        for i in range(n + 1):
            a = 2 * math.pi * i / n
            c, s = math.cos(a), math.sin(a)
            z = 30.4 + 12.0 * math.copysign(abs(s) ** 0.62, s)
            hoop.append((9.1 * math.copysign(abs(c) ** 0.62, c) * (1 - 0.006 * max(0, 28 - z)), back(z), z))
        tube(name + "_hoop", hoop, 0.62, fr, seg=10)
        bm = bmesh.new()
        rows = []
        for j in range(21):
            z = 30.4 + 11.8 * math.sin(math.pi * (j / 20 - 0.5))
            k = max(0.0, 1 - abs((z - 30.4) / 12.0) ** (1 / 0.62)) ** 0.62 if abs(z - 30.4) < 12 else 0
            hw = max(0.5, 9.0 * (max(0.0, 1 - min(1, abs(z - 30.4) / 12.0) ** (2 / 0.62))) ** 0.31)
            rows.append([bm.verts.new((hw * (i / 6 - 1), back(z), z)) for i in range(13)])
        for a, b in zip(rows, rows[1:]):
            for i in range(12):
                bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
        ob = core.emit(name + "_net", bm, net, True)
        sol = ob.modifiers.new("thick", "SOLIDIFY")
        sol.thickness, sol.use_rim = 0.25 * core.IN, False
        for z in (22.5, 24.0, 25.5):
            tube(name + "_strip", [(-8.6, back(z) - 0.5, z), (0, back(z) - 1.0, z), (8.6, back(z) - 0.5, z)], 0.3, fr, seg=8)
        tube(name + "_spine", curve([(0, -4, 15.0), (0, -8.2, 15.4), (0, -9.9, 18.0), (0, back(22) - 1.0, 22.5), (0, back(26) - 1.0, 26)]), 0.8, fr, seg=10)
        for s in (-1, 1):
            tube(name + "_arm", curve([(s * 6, -1, 15.3), (s * 10.2, -1, 15.6), (s * 11.0, -1, 18), (s * 11.0, -1, 26.6)]), 0.6, fr, seg=10)
            _soft(name + "_pad", *sorted((s * 9.7, s * 12.2)), -5.5, 4.5, 26.5, 27.5, fr, r=0.45)
        core.footprint(name, -11, 11, -11, 11, 42)


# ------------------------------------------------------------------ records
def kallax(name, x, y, facing, room):
    """KALLAX 2 x 2, 30 1/8 x 15 3/8 x 30 1/8."""
    m, W, D, H = mat("trim_paint", (242, 242, 240)), 15.05, 15.35, 30.1
    with _piece(x, y, facing, room, None), at(0, 0.1):
        box(name + "_top", -W, W, 0, D, H - 1.5, H, m)
        box(name + "_bottom", -W, W, 0, D, 0, 1.5, m)
        for s in (-1, 1):
            box(name + "_side", *sorted((s * W, s * (W - 1.5))), 0, D, 1.5, H - 1.5, m)
        box(name + "_middle", -0.35, 0.35, 0.1, D - 0.1, 1.5, H - 1.5, m)
        for s in (-1, 1):
            box(name + "_shelf", *sorted((s * 0.35, s * (W - 1.5))), 0.1, D - 0.1, H / 2 - 0.35, H / 2 + 0.35, m)
        core.footprint(name, -W, W, 0, D, H)
    return H


SLEEVES = (226, 217, 200), (150, 156, 138), (196, 142, 112)


def record(name, c, z, label):
    """A 12 inch record lying with its face at height z."""
    cyl(name, c, z - 0.12, z, 5.94, mat("appliance_black", (22, 22, 23)), seg=72)
    with tag(group="N"):
        cyl(name + "_label", c, z, z + 0.02, 1.95, mat("fabric", label), seg=40)
        cyl(name + "_hole", c, z + 0.02, z + 0.03, 0.15, mat("fabric", (20, 20, 20)), seg=12)


def premiere_t1(name, x, y, facing, z, room):
    """Victrola Premiere T1 Turntable System: turntable 16 1/2 x 13 5/8, lid up, between its speakers, 6 1/8 x 7 1/2 x 8 7/8."""
    wood, bk, al = mat("wood", (70, 50, 40)), mat("appliance_black", (26, 26, 27)), mat("nickel", (150, 150, 152))
    with _piece(x, y, facing, room, None):
        for u in (-6.6, 6.6):
            for v in (2.6, 12.6):
                cyl(name + "_foot", (u, v), z, z + 0.9, 0.95, bk, seg=20)
        box(name + "_body", -8.25, 8.25, 1.0, 14.6, z + 0.9, z + 2.5, bk)
        box(name + "_deck", -8.25, 8.25, 1.0, 14.6, z + 2.5, z + 2.75, wood)
        cyl(name + "_platter", (-1.3, 7.9), z + 2.75, z + 3.45, 5.8, bk, seg=72)
        record(name + "_record", (-1.3, 7.9), z + 3.6, (72, 104, 112))
        cyl(name + "_spindle", (-1.3, 7.9), z + 3.6, z + 4.0, 0.14, al, seg=10)
        cyl(name + "_knob", (-6.9, 13.3), z + 2.75, z + 3.4, 0.75, al, seg=24)
        cyl(name + "_pivot", (6.3, 4.2), z + 2.75, z + 4.5, 1.05, bk, seg=24)
        cyl(name + "_weight", (6.3, z + 4.7), 1.9, 3.1, 0.7, bk, axis="v", seg=20)
        tube(name + "_tonearm", [(6.3, 2.4, z + 4.7), (6.3, 11.0, z + 4.5), (5.9, 12.2, z + 4.35)], 0.2, bk, seg=8)
        box(name + "_shell", 5.45, 6.15, 11.9, 13.2, z + 3.95, z + 4.35, bk)
        gl = mat("glass")   # the lid, open
        box(name + "_lid", -8.2, 8.2, 0.55, 0.7, z + 3.0, z + 16.2, gl)
        box(name + "_lid", -8.2, 8.2, 0.7, 3.2, z + 16.05, z + 16.2, gl)
        for s in (-1, 1):
            box(name + "_lid", *sorted((s * 8.2, s * 8.05)), 0.7, 3.2, z + 3.0, z + 16.05, gl)
            u = s * 11.55
            _soft(name + "_speaker", u - 3.05, u + 3.05, 4.2, 11.5, z + 0.1, z + 9.0, wood, r=0.55)
            _soft(name + "_front", u - 2.95, u + 2.95, 11.0, 11.7, z + 0.2, z + 8.9, bk, r=0.3)
            for zc, r in ((z + 3.4, 2.15), (z + 7.1, 0.95)):
                cyl(name + "_ring", (u, zc), 11.7, 11.85, r, mat("appliance_black", (52, 52, 54)), axis="v", seg=36)
                with tag(group="N"):
                    cyl(name + "_cone", (u, zc), 11.85, 11.87, r * 0.84, mat("fabric", (22, 22, 23)), axis="v", seg=32)
                    core.ellipsoid(name + "_dome", (u, 11.87, zc), (r * 0.36, 0.2, r * 0.36), mat("fabric", (46, 46, 48)), seg=16)


def wall_records(name, x, y, facing, z, gap, papers, room):
    """Records on the wall in plain sleeves, 12 3/8 square, each drawn a little way out; z is their middle."""
    h, out = 12.375 / 2, 3.3
    with _piece(x, y, facing, room, None):
        for i, paper in enumerate(papers):
            u, n = (i - (len(papers) - 1) / 2) * (2 * h + out + gap) - out / 2, "%s_%d" % (name, i)
            box(n + "_sleeve", u - h, u + h, 0.02, 0.5, z - h, z + h, mat("fabric", paper))
            cyl(n + "_vinyl", (u + h + out - 5.94, z), 0.1, 0.35, 5.94, mat("appliance_black", (22, 22, 23)), axis="v", seg=96)


def sleeve(name, x, y, facing, u, v, z, paper, room):
    """The sleeve of the record that is playing, standing empty in the shelf and leaning back a little."""
    with _piece(x, y, facing, room, None):
        slab(name, 12.375, 12.375, 0.3, u, v, z, 6, mat("fabric", paper))


# ------------------------------------------------------------------ bedroom
def vevelstad(name, x, y, facing, room):
    """VEVELSTAD full bed, white steel, 55 1/2 x 77 1/2 x 10 5/8, with a 4 3/4 inch mattress, the owner's topper and pillow, made up in white."""
    fr, md, ms = mat("trim_paint", (240, 240, 237)), mat("fabric", (243, 242, 238)), mat("fabric", (224, 214, 201))
    W, L, v0, zr, zm = 27.75, 77.5, 0.6, 10.6, 16.6
    with _piece(x, y, facing, room, None):
        for s in (-1, 1):
            for v in (v0, v0 + L - 1.3):
                box(name + "_leg", *sorted((s * W, s * (W - 1.3))), v, v + 1.3, 0, zr, fr)
            box(name + "_rail", *sorted((s * W, s * (W - 0.9))), v0 + 1.3, v0 + L - 1.3, 7.9, zr, fr)
        for v in (v0, v0 + L - 0.9):
            box(name + "_rail", -W + 1.3, W - 1.3, v, v + 0.9, 7.9, zr, fr)
        box(name + "_slats", -W + 0.9, W - 0.9, v0 + 0.9, v0 + L - 0.9, 8.6, 9.3, mat("wood", BIRCH))
        box(name + "_midleg", -0.7, 0.7, 39, 40.4, 0, 8.6, fr)
        _soft(name + "_mattress", -26.5, 26.5, 1.8, 76.3, 9.3, zm, ms, r=1.6)
        rng = random.Random(4)
        bm = bmesh.new()   # the duvet: a soft sheet with shallow folds, hanging over the sides and the foot
        U, V = 64, 60
        ph = [(rng.uniform(0.05, 0.16), rng.uniform(-0.14, 0.14), rng.uniform(0, 6.3), rng.uniform(0.12, 0.34)) for _ in range(9)]
        vs = []
        for j in range(V + 1):
            for i in range(U + 1):
                u, v = -38 + 76 * i / U, 24 + 64.4 * j / V
                fold = sum(a * math.sin(p * u + q * v + o) for p, q, o, a in ph)
                du, dv = max(0.0, abs(u) - 26.8), max(0.0, v - 77.0)
                top = zm + 1.9 + fold + 0.5 * math.exp(-((v - 26) / 3.0) ** 2)
                d = math.hypot(du, dv)
                out = min(d, 2.3) + 0.35 * math.sin(0.32 * (v if du > dv else u) + 1.0) * min(1.0, d / 5)
                z = top - max(0.0, d - 1.2) * 0.985 - 0.35 * min(d, 1.2)
                a = math.atan2(dv, du) if d else 0
                vs.append(bm.verts.new((math.copysign(min(abs(u), 26.8) + out * math.cos(a) * (du > 0), u), min(v, 77.0) + out * math.sin(a) * (dv > 0), max(z, 6.5))))
        for j in range(V):
            for i in range(U):
                k = j * (U + 1) + i
                bm.faces.new((vs[k], vs[k + 1], vs[k + U + 2], vs[k + U + 1]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        ob = core.emit(name + "_duvet", bm, md, True)
        sol = ob.modifiers.new("thick", "SOLIDIFY")
        sol.thickness, sol.offset = 1.1 * core.IN, -1
        _soft(name + "_fold", -28.1, 28.1, 23.0, 35.5, zm + 1.4, zm + 3.3, md, r=0.9, puff=0.35)
        _pillow(name + "_pillow", 0, 12.6, zm + 0.1, 26, 18.5, 6.5, md, lean=72, roll=1)
        core.footprint(name, -W, W, v0, v0 + L, 19)
    return zm + 3


def kronoren(name, x, y, facing, room):
    """KRONOREN pine nightstand, 15 3/8 x 12 5/8 x 21 5/8."""
    m = mat("wood", PINE)
    with _piece(x, y, facing, room, None), at(0, 0.9):
        for u in (-6.6, 6.6):
            for v in (1.0, 11.2):
                box(name + "_post", u - 0.6, u + 0.6, v - 0.6, v + 0.6, 0, 20.9, m)
            for z in (4.6, 14.9):
                box(name + "_rail", u - 0.35, u + 0.35, 0.2, 12.4, z, z + 1.3, m)
        box(name + "_top", -7.7, 7.7, 0, 12.6, 20.9, 21.6, m)
        box(name + "_shelf", -7.2, 7.2, 0.8, 11.8, 5.9, 6.6, m)
        box(name + "_drawer", -5.9, 5.9, 1.4, 11.9, 16.2, 20.5, m)
        core.footprint(name, -7.7, 7.7, 0, 12.6, 21.6)
    return 21.6


def drape(name, x, y, facing, half, zr, rod, u0, u1, length, rgb, pleat, amp, room, v=3.2):
    """One curtain panel on its rod, gathered between u0 and u1, and `length` long. The rod is `half` to each side."""
    with _piece(x, y, facing, room, None):
        n = max(24, int(abs(u1 - u0) / 0.35))
        bm, rows = bmesh.new(), []
        for k, z in enumerate([zr - 0.4, zr - 4, zr - 20, zr - length / 2, zr - length]):
            g = (0.55, 0.8, 1.0, 1.05, 1.15)[k]
            rows.append([bm.verts.new((u0 + (u1 - u0) * i / n + 0.25 * g * math.sin(1.7 * i / n * 6.3 + k), v + amp * g * math.sin(2 * math.pi * abs(u1 - u0) * i / n / pleat), z)) for i in range(n + 1)])
        for a, b in zip(rows, rows[1:]):
            for i in range(n):
                bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
        ob = core.emit(name + "_panel", bm, mat("fabric", rgb), True)
        sol = ob.modifiers.new("thick", "SOLIDIFY")
        sol.thickness = 0.12 * core.IN
        sol.use_rim = False   # an edge that thin is less than a texel of the lightmap, and would show as dots down the side
        if rod:
            m = mat(*rod)
            cyl(name + "_rod", (v, zr), -half, half, 0.38, m, axis="u", seg=14)
            for s in (-1, 1):
                cyl(name + "_finial", (v, zr), *sorted((s * half, s * (half + 1.6))), 0.62, m, axis="u", seg=14)
                box(name + "_bracket", s * (half - 2) - 0.25, s * (half - 2) + 0.25, 0, v, zr - 0.3, zr + 0.3, m)


# ------------------------------------------------------------------ plants. The leaves are group P: the viewer lights them live
def pot(name, r, h, rgb, z=0.0, ribs=False):
    _lathe(name + "_pot", (0, 0), [(0, z), (r * 0.8, z), (r, z + h), (r * 0.93, z + h), (r * 0.9, z + h - 1.0), (0, z + h - 1.0)], mat("porcelain", rgb), seg=40)
    cyl(name + "_soil", (0, 0), z + h - 1.05, z + h - 0.85, r * 0.9, mat("plant", (52, 40, 32)), seg=24)


def blade(bm, base, yaw, pitch, L, W, shape, curl, mi, fold=0.18, wave=0.0, rows=8):
    """A leaf from `base`, pointing `yaw` round and `pitch` up (radians); shape(t) is its half width along its length."""
    M = Matrix.Translation(base) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(-pitch, 4, "Y")
    grid = []
    for i in range(rows + 1):
        t = i / rows
        a = curl * t
        x, z = (L * math.sin(a) / curl, -L * (1 - math.cos(a)) / curl) if abs(curl) > 1e-3 else (L * t, 0)
        w = W * shape(t)
        row = []
        for k in (-1, -0.5, 0, 0.5, 1):
            up = fold * abs(k) * w + wave * w * math.sin(t * 9 + k * 2) * abs(k)
            row.append(bm.verts.new(M @ Vector((x + up * math.sin(a), k * w, z + up * math.cos(a)))))
        grid.append(row)
    for a, b in zip(grid, grid[1:]):
        for k in range(4):
            f = bm.faces.new((a[k], b[k], b[k + 1], a[k + 1]))
            f.material_index = mi(k, (a, b)) if callable(mi) else mi
    return grid


def fig(name, x, y, height, pot_r, pot_h, pot_rgb, room):
    """Ficus lyrata: a short trunk and big fiddle-shaped leaves."""
    rs = random.Random(7)
    shape = lambda t: (math.sin(math.pi * min(1, t * 1.02) ** 0.75) ** 0.8) * (0.62 + 0.55 * t) if 0 < t < 1 else 0.02
    with _piece(x, y, "S", room, None):
        pot(name, pot_r, pot_h, pot_rgb)
        stems = [((0.6, 0.2), 1.0), ((-1.2, 0.8), 0.78), ((0.5, -1.3), 0.66)]
        with tag(group="P"):
            bm = bmesh.new()
            for (sx, sy), f in stems:
                top = pot_h + (height - pot_h) * f
                tube(name + "_stem", [(sx, sy, pot_h - 1.2), (sx * 1.5, sy * 1.6, (pot_h + top) / 2), (sx * 1.8, sy * 1.8, top - 5)], 0.33, mat("plant", (104, 84, 62)), seg=7)
                n = int(15 * f)
                for i in range(n):
                    h = (i + 0.5) / n
                    z = pot_h + 3 + (top - pot_h - 8) * h
                    yaw = i * 2.4 + rs.uniform(-0.3, 0.3)
                    L = (10.0 - 3.0 * h) * rs.uniform(0.85, 1.12)
                    blade(bm, Vector((sx * (1.2 + 0.6 * h), sy * (1.2 + 0.6 * h), z)), yaw, 0.15 + 0.95 * h + rs.uniform(-0.15, 0.2), L, L * 0.36, shape,
                          rs.uniform(0.5, 1.1), rs.choice((0, 0, 1, 2)), fold=0.22, wave=0.06)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
            core.emit(name + "_leaves", bm, [mat("plant", c) for c in ((58, 94, 44), (74, 112, 54), (44, 78, 38))], True)
        core.footprint(name, -pot_r, pot_r, -pot_r, pot_r, pot_h)


def snake(name, x, y, height, pot_r, pot_h, pot_rgb, room):
    """Sansevieria: upright blades, banded dark and light, with a yellow edge."""
    rs = random.Random(3)
    shape = lambda t: 0.72 + 0.5 * math.sin(math.pi * min(1, t * 1.1)) if t < 0.8 else max(0.02, 1.1 * (1 - t) / 0.2)
    with _piece(x, y, "S", room, None):
        pot(name, pot_r, pot_h, pot_rgb)
        with tag(group="P"):
            bm = bmesh.new()
            for i in range(17):
                r, yaw = pot_r * 0.62 * math.sqrt(rs.random()), rs.uniform(0, 6.28)
                L = (height - pot_h + 1) * (1.0 if i < 3 else rs.uniform(0.5, 0.95))
                band = [rs.choice((1, 1, 2)) for _ in range(40)]
                rows = []
                def mi(k, ab, rows=rows, band=band):
                    rows.append(1)
                    return 0 if k in (0, 3) else band[len(rows) // 4 % 40]
                blade(bm, Vector((r * math.cos(yaw), r * math.sin(yaw), pot_h - 1.2)), yaw, 1.38 - 0.3 * r / pot_r + rs.uniform(-0.06, 0.06), L, 1.25, shape,
                      rs.uniform(-0.15, 0.2), mi, fold=0.35, rows=20)
            core.emit(name + "_leaves", bm, [mat("plant", c) for c in ((176, 172, 92), (62, 92, 58), (104, 130, 88))], True)
        core.footprint(name, -pot_r, pot_r, -pot_r, pot_r, pot_h)


def zz(name, x, y, z, height, pot_r, pot_h, pot_rgb, room):
    """Zamioculcas: arching stems with pairs of glossy leaflets."""
    rs = random.Random(11)
    shape = lambda t: math.sin(math.pi * max(0.01, min(0.99, t ** 0.8)))
    with _piece(x, y, "S", room, None):
        pot(name, pot_r, pot_h, pot_rgb, z)
        with tag(group="P"):
            bm = bmesh.new()
            for i in range(9):
                yaw, L = i * 0.7 + rs.uniform(-0.2, 0.2), (height - pot_h) * rs.uniform(0.75, 1.02)
                lean = rs.uniform(0.1, 0.5)
                line = [Vector((math.cos(yaw) * (0.5 + L * lean * t * t), math.sin(yaw) * (0.5 + L * lean * t * t), z + pot_h - 1 + L * t)) for t in (k / 8 for k in range(9))]
                tube(name + "_stem", line, 0.16, mat("plant", (92, 122, 62)), seg=6)
                for k in range(2, 9):
                    for s in (-1, 1):
                        blade(bm, line[k], yaw + s * 1.25, 0.55 + rs.uniform(-0.15, 0.15), 2.9 * (1.05 - 0.05 * k), 0.72, shape, 0.5, rs.choice((0, 1)), rows=5)
                blade(bm, line[8], yaw, 1.1, 2.6, 0.65, shape, 0.4, 1, rows=5)
            core.emit(name + "_leaves", bm, [mat("plant", c) for c in ((52, 98, 42), (74, 122, 52))], True)
    return z + pot_h


def strelitzia(name, x, y, height, pot_r, pot_h, pot_rgb, room):
    """Strelitzia nicolai: paddle leaves on long stalks that fan out from the pot. Its back is to the west."""
    rs = random.Random(5)
    shape = lambda t: (math.sin(math.pi * min(1, max(0.0, t)) ** 0.8) ** 0.7) if 0 < t < 1 else 0.03
    with _piece(x, y, "S", room, None):
        pot(name, pot_r, pot_h, pot_rgb)
        with tag(group="P"):
            bm = bmesh.new()
            # way round in degrees (0: into the room), how high the stalk ends, how far out, and the leaf's length
            for yaw, h, out, L in ((8, 0.74, 5.5, 14), (64, 0.92, 2.5, 13), (-58, 0.84, 4.0, 14), (118, 0.70, 3.5, 11), (-112, 0.76, 2.5, 11), (30, 0.52, 7.0, 12), (-28, 0.46, 8.0, 12), (96, 0.42, 6.5, 11),
                                   (-88, 0.38, 6.5, 11), (170, 0.95, 1.0, 9), (20, 0.30, 6.5, 9)):
                a, z = math.radians(yaw + rs.uniform(-6, 6)), pot_h + (height - pot_h) * h - 2
                c, s = math.cos(a), math.sin(a)
                line = curve([(0.8 * c, 0.8 * s, pot_h - 1.2), (0.3 * out * c, 0.3 * out * s, pot_h + 0.55 * (z - pot_h)), (out * c, out * s, z)], 4)
                tube(name + "_stalk", line, 0.24, mat("plant", (96, 128, 66)), seg=6)
                blade(bm, line[-1], a, 0.95 if h > 0.6 else 0.7, L, L * 0.21, shape, rs.uniform(0.7, 1.15), rs.choice((0, 0, 1)), fold=0.28, wave=0.05, rows=12)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
            core.emit(name + "_leaves", bm, [mat("plant", c) for c in ((62, 102, 50), (80, 120, 60))], True)
        core.footprint(name, -pot_r, pot_r, -pot_r, pot_r, pot_h)


def peace_lily(name, x, y, height, pot_r, pot_h, pot_rgb, room):
    """Spathiphyllum: a full clump of dark lance leaves, and three white flowers above it."""
    rs = random.Random(9)
    leaf = lambda t: math.sin(math.pi * max(0.01, min(0.99, t ** 0.85))) ** 0.9
    with _piece(x, y, "S", room, None):
        pot(name, pot_r, pot_h, pot_rgb)
        with tag(group="P"):
            bm = bmesh.new()
            for i in range(30):
                a, k = i * 2.4 + rs.uniform(-0.25, 0.25), (i + 0.5) / 30   # the outer leaves are the low ones
                c, s, out, z = math.cos(a), math.sin(a), 1.2 + 4.2 * (1 - k), pot_h + (height - 7 - pot_h) * (0.28 + 0.6 * k)
                line = curve([(0.9 * c, 0.9 * s, pot_h - 1.1), (0.45 * out * c, 0.45 * out * s, pot_h + 0.6 * (z - pot_h)), (out * c, out * s, z)], 3)
                tube(name + "_stalk", line, 0.1, mat("plant", (84, 118, 60)), seg=5)
                blade(bm, line[-1], a, 0.35 + 0.7 * k, rs.uniform(6.2, 7.8), 1.25, leaf, rs.uniform(0.9, 1.4), rs.choice((0, 0, 1)), fold=0.25, wave=0.05, rows=8)
            for a, out, h in ((0.6, 2.2, 1.0), (2.9, 1.6, 0.93), (4.6, 2.6, 0.9)):
                c, s, z = math.cos(a), math.sin(a), pot_h + (height - pot_h) * h - 3
                line = curve([(0.4 * c, 0.4 * s, pot_h - 1), (0.4 * out * c, 0.4 * out * s, pot_h + 0.6 * (z - pot_h)), (out * c, out * s, z)], 4)
                tube(name + "_flower_stalk", line, 0.1, mat("plant", (124, 150, 88)), seg=5)
                blade(bm, line[-1], a + math.pi, 1.25, 3.6, 1.05, leaf, -0.5, 2, fold=0.45, rows=8)
                top = line[-1] + Vector((0.25 * c, 0.25 * s, 0.3))
                tube(name + "_spadix", [top, top + Vector((0, 0, 1.6))], 0.2, mat("plant", (226, 216, 160)), seg=8)
            core.emit(name + "_leaves", bm, [mat("plant", c) for c in ((48, 84, 42), (62, 102, 50), (240, 240, 230))], True)
        core.footprint(name, -pot_r, pot_r, -pot_r, pot_r, pot_h)


def dragon_tree(name, x, y, z, height, pot_r, pot_h, pot_rgb, room):
    """Dracaena marginata, one small stem under a burst of narrow leaves."""
    rs = random.Random(2)
    shape = lambda t: 1.0 - 0.9 * t ** 2
    with _piece(x, y, "S", room, None):
        pot(name, pot_r, pot_h, pot_rgb, z)
        with tag(group="P"):
            top = z + pot_h + (height - pot_h) * 0.34
            tube(name + "_stem", [(0, 0, z + pot_h - 1.1), (0.15, 0.1, top)], 0.3, mat("plant", (128, 106, 84)), seg=8)
            bm = bmesh.new()
            for i in range(38):
                k = i / 37
                blade(bm, Vector((0.15, 0.1, top - 0.9 + 1.1 * k)), i * 2.4, 0.25 + 1.1 * k + rs.uniform(-0.1, 0.1), rs.uniform(5.0, 6.2), 0.19, shape, rs.uniform(0.4, 0.9) * (1.15 - 0.7 * k), rs.choice((0, 0, 1)), rows=6)
            core.emit(name + "_leaves", bm, [mat("plant", c) for c in ((62, 92, 48), (84, 112, 58))], True)


# ------------------------------------------------------------------ built-ins the kit has no part for
def glass_pendant(name, x, y, z, bottom, room):
    """The unit's own pendants: a smoked glass cone under a nickel cap, on a black cord."""
    ni, t = mat("nickel"), bottom + 11.5
    with tag(group="C", coll="fixtures", room=room), at(x, y):
        cyl(name + "_canopy", (0, 0), z - 0.9, z, 2.4, ni)
        cyl(name + "_cord", (0, 0), t, z - 0.9, 0.13, mat("black_metal"), seg=8)
        _lathe(name + "_cap", (0, 0), [(0, t), (1.5, t), (1.75, t - 0.6), (1.75, t - 4.0), (0, t - 4.0)], ni)
        _lathe(name + "_cone", (0, 0), [(1.9, t - 3.6), (4.1, bottom), (4.0, bottom), (1.8, t - 3.6), (1.9, t - 3.6)], mat("smoked_glass"), seg=36)
        core.ellipsoid(name + "_bulb", (0, 0, t - 6.0), (1.15, 1.15, 1.7), mat("emit_warm"), seg=16)
        lights.bulb(name + "_lamp", 0, 0, t - 6.0, 8.0)


def disc_light(name, x, y, z, room, r=3.4, watts=16.0):
    with tag(group="C", coll="fixtures", room=room), at(x, y):
        cyl(name, (0, 0), z - 0.9, z, r, mat("plastic"), seg=40)
        cyl(name + "_lens", (0, 0), z - 1.0, z - 0.9, r - 0.5, mat("emit_warm"), seg=40)
        lights.lamp(name + "_lamp", 0, 0, z - 1.2, watts=watts, radius=r - 0.5, spread=170)


def wall_heater(name, x, y, facing, room, z=7.0):
    """White fan heater in the wall, low by the window."""
    with tag(group="C", coll="fixtures", room=room), at(x, y, facing):
        box(name, -5.5, 5.5, 0, 0.9, z, z + 13, mat("plastic"))
        for k in range(8):
            box(name + "_slot", -4.5, 4.5, 0.9, 0.95, z + 1.2 + k * 1.15, z + 1.6 + k * 1.15, mat("appliance_black", (120, 120, 118)))
        cyl(name + "_knob", (3.6, z + 11.6), 0.9, 1.5, 0.55, mat("plastic"), axis="v", seg=16)


def media_panels(name, x, y, facing, room):
    """Two vented white covers in the hall closet."""
    with tag(group="C", coll="fixtures", room=room), at(x, y, facing):
        for z in (12, 31):
            box(name, -7.2, 7.2, 0, 0.7, z, z + 18, mat("plastic"))
            for r in range(3):
                for c in range(2):
                    for k in range(4):
                        box(name + "_slot", -5.6 + c * 6.2 + k * 1.2, -5.0 + c * 6.2 + k * 1.2, 0.7, 0.73, z + 3 + r * 5, z + 5.2 + r * 5, mat("appliance_black", (110, 110, 110)))


def long_vanity(name, x, y, facing, width, room, rgb):
    """Vanity with a door pair between two stacks of three drawers, flat fronts, quartz top, oval bowl."""
    W, D, H, top = width / 2, 21.0, 32.5, 34.0
    mc, hw, q = mat("cabinet_paint", rgb), mat("nickel"), mat("counter", (243, 241, 235))
    dw = 18.0
    with tag(group="C", coll="bath", room=room), at(x, y, facing):
        carcass = box(name + "_carcass", -W, W, 0, D - 0.75, 3.5, H, mc)
        box(name + "_kick", -W, W, 0, D - 3, 0, 3.5, mc)
        for s in (-1, 1):
            a, b = sorted((s * W, s * (W - dw)))
            for i in range(3):
                z0, z1 = 3.75 + i * 9.55, 3.75 + (i + 1) * 9.55
                bath._front(name + "_drawer", a, b, z0, z1, D, mc, "slab")
                bath._pull(name + "_pull", (a + b) / 2, (z0 + z1) / 2, D, "bar", hw, False)
            a, b = sorted((0, s * (W - dw)))
            bath._front(name + "_door", a, b, 3.75, H, D, mc, "slab")
            bath._pull(name + "_pull", s * 1.7, H - 6, D, "bar", hw, True)
        ctr = box(name + "_top", -W, W, 0, D + 1, H, top, q)
        box(name + "_splash", -W, W, 0, 0.75, top, top + 4, q)
        oval = lambda ru, rv: [(ru * math.cos(k * math.pi / 32), 11.4 + rv * math.sin(k * math.pi / 32)) for k in range(64)]
        core.cut(ctr, [core.prism("cut", oval(8.5, 6.7), H - 1, top + 1, None)])
        core.cut(carcass, [core.prism("cut", oval(9.2, 7.4), H - 6, H + 1, None)])
        bath._bowl(name + "_sink", (0, 11.4, H), (8.9, 7.1, 4.9), mat("porcelain"), inside=True)   # undermounted
        cyl(name + "_drain", (0, 11.4), H - 4.9, H - 4.7, 0.8, mat("chrome"))
        cyl(name + "_faucet", (0, 3.2), top, top + 5.6, 0.75, hw)
        box(name + "_spout", -0.45, 0.45, 3.0, 8.4, top + 4.0, top + 4.8, hw)
        box(name + "_lever", -0.3, 0.3, 2.6, 5.4, top + 5.6, top + 6.1, hw)
        core.footprint(name, -W, W, 0, D + 1, top)


def knife_bar(name, x, y, facing, z, room):
    """The magnetic knife holder already bought, on the tiles, with four knives."""
    blade_m = mat("chrome", (205, 207, 210))
    with tag(group="D", coll="furniture", room=room), at(x, y, facing):
        box(name, -8, 8, 0.3, 1.0, z, z + 1.8, mat("wood", (96, 70, 52)))
        for i, (u, L, w) in enumerate(((-5.4, 8.0, 1.9), (-1.9, 7.0, 1.3), (1.4, 8.0, 1.1), (4.9, 4.6, 0.85))):
            bm = bmesh.new()
            pts = [(u - w / 2, z - 1.0), (u + w / 2, z - 1.0), (u + w / 2, z + L - 2.6), (u + w / 2 - 0.1, z + L - 1.2), (u - w / 2, z + L - 0.2)]
            for v in (1.0, 1.07):
                bm.faces.new([bm.verts.new((a, v, b)) for a, b in pts])
            bmesh.ops.bridge_loops(bm, edges=bm.edges[:])
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            core.emit(name + "_blade", bm, blade_m)
            _soft(name + "_handle", u - 0.5, u + 0.45, 0.75, 1.45, z - 5.6, z - 0.9, mat("appliance_black"), r=0.25)

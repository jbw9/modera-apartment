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


def bergmund(name, x, y, facing, room):
    """BERGMUND counter stool, 17 3/4 x 18 7/8 x 38 1/4, seat 24 3/8; (x, y) is its middle."""
    m, w = mat("fabric", (122, 124, 128)), mat("trim_paint", (238, 238, 234))
    with _piece(x, y, facing, room, None):
        _soft(name + "_seat", -8.4, 8.4, -7.0, 9.1, 20.4, 24.4, m, r=1.1, puff=0.35)
        _soft(name + "_back", -8.0, 8.0, -9.3, -6.6, 20.6, 38.2, m, r=1.0, puff=0.3, lean=4)
        for u in (-7.3, 7.3):
            box(name + "_leg", u - 0.75, u + 0.75, 6.9, 8.4, 0, 20.6, w)
            box(name + "_leg", u - 0.75, u + 0.75, -8.6, -7.1, 0, 21.0, w)
            box(name + "_rail", u - 0.4, u + 0.4, -7.1, 6.9, 10.6, 12.0, w)
        box(name + "_rail", -6.6, 6.6, 7.2, 8.1, 7.2, 8.8, w)
        box(name + "_rail", -6.6, 6.6, -8.2, -7.4, 10.6, 12.0, w)
        core.footprint(name, -8.9, 8.9, -9.4, 9.4, 38.2)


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


# ------------------------------------------------------------------ bedroom
def kleppstad(name, x, y, facing, room):
    """KLEPPSTAD queen bed, 62 1/4 x 81 7/8, headboard 33 7/8, with a 10 inch mattress and made up in white."""
    fr, hb, md, ms = mat("trim_paint", (240, 240, 237)), mat("fabric", (222, 208, 190)), mat("fabric", (243, 242, 238)), mat("fabric", (198, 201, 188))
    W, L, v0, zr, zm = 31.1, 81.9, 0.9, 11.2, 19.5
    with _piece(x, y, facing, room, None):
        _soft(name + "_headboard", -W, W, v0, v0 + 1.7, 15.5, 33.9, hb, r=0.5, puff=0.3)
        for s in (-1, 1):
            box(name + "_leg", *sorted((s * W, s * (W - 1.2))), v0, v0 + 1.2, 0, 16, fr)
            box(name + "_leg", *sorted((s * W, s * (W - 1.2))), L - 1.2, L, 0, zr, fr)
            box(name + "_rail", *sorted((s * W, s * (W - 1.2))), v0 + 1.2, L - 1.2, zr - 3, zr, fr)
        box(name + "_rail", -W + 1.2, W - 1.2, L - 1.2, L, zr - 3, zr, fr)
        box(name + "_slats", -W + 1.2, W - 1.2, v0 + 2, L - 1.2, zr - 2, zr - 1, mat("wood", BIRCH))
        box(name + "_midleg", -0.7, 0.7, 39, 40.4, 0, zr - 2, fr)
        _soft(name + "_mattress", -29.8, 29.8, 2.8, 80.9, zr - 1, zm, ms, r=1.8)
        rng = random.Random(4)
        bm = bmesh.new()   # the duvet: a soft sheet with shallow folds, hanging over the sides and the foot
        U, V = 64, 60
        ph = [(rng.uniform(0.05, 0.16), rng.uniform(-0.14, 0.14), rng.uniform(0, 6.3), rng.uniform(0.12, 0.34)) for _ in range(9)]
        vs = []
        for j in range(V + 1):
            for i in range(U + 1):
                u, v = -43 + 86 * i / U, 24 + 69 * j / V
                fold = sum(a * math.sin(p * u + q * v + o) for p, q, o, a in ph)
                du, dv = max(0.0, abs(u) - 29.6), max(0.0, v - 80.6)
                top = zm + 1.9 + fold + 0.5 * math.exp(-((v - 26) / 3.0) ** 2)
                d = math.hypot(du, dv)
                out = min(d, 1.9) + 0.35 * math.sin(0.32 * (v if du > dv else u) + 1.0) * min(1.0, d / 5)
                z = top - max(0.0, d - 1.2) * 0.985 - 0.35 * min(d, 1.2)
                a = math.atan2(dv, du) if d else 0
                vs.append(bm.verts.new((math.copysign(min(abs(u), 29.6) + out * math.cos(a) * (du > 0), u), min(v, 80.6) + out * math.sin(a) * (dv > 0), max(z, zr - 2.5))))
        for j in range(V):
            for i in range(U):
                k = j * (U + 1) + i
                bm.faces.new((vs[k], vs[k + 1], vs[k + U + 2], vs[k + U + 1]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        ob = core.emit(name + "_duvet", bm, md, True)
        sol = ob.modifiers.new("thick", "SOLIDIFY")
        sol.thickness, sol.offset = 1.1 * core.IN, -1
        _soft(name + "_fold", -31.2, 31.2, 23.0, 35.5, zm + 1.4, zm + 3.3, md, r=0.9, puff=0.35)
        for s in (-1, 1):
            _pillow(name + "_pillow", s * 14.6, 12.3, zm + 0.1, 26, 18.5, 7.0, md, lean=56, roll=s * 2)
        core.footprint(name, -W, W, v0, L, 22)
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

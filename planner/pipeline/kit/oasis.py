"""Oasis Ambient lights (heyoasis.com): a small plug-in ball whose flat lens faces a wall and washes it with light.
They are baked as passes of their own, apart from the unit's fixtures, so the viewer can show the unit lit by them alone.
The ball and its cord are left out of every bake (group "N"): they are optional, and the room must look whole without them.

Figures from the maker's product specs: 500 lumen, 7 W, 3.5 x 3.9 inches, tone 1000 K (pure red) to 4000 K, dimmable,
6.5 ft cord. Nothing here is tuned by eye: the lens is a matte disc of that output, and the bake does the rest."""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from . import core, lights
from .core import P, at, mat, plan, tag

LUMENS, DIAMETER, HEIGHT, LENS_R, TILT = 500.0, 3.9, 3.5, 1.6, 45.0   # TILT: how far the lens leans back from facing the wall


def ambient(name, x, y, toward, z=0.0, kit="A", room=""):
    """One Ambient centred on plan (x, y), standing on a surface at height z (0: the floor), its lens turned to the
    wall in compass direction `toward`. `kit` names the set it is sold in ('A', 'B', ...); each set is baked apart,
    so the viewer can add them one set at a time."""
    R, t = DIAMETER / 2, math.radians(TILT)
    zc = HEIGHT - R                                   # the ball sits a little flattened on its base
    n = Vector((0, math.cos(t), math.sin(t)))         # the lens's normal, local: toward the wall and up
    d = math.sqrt(R * R - LENS_R * LENS_R)            # centre to lens plane
    with tag(group="N", coll="oasis", room=room), at(x, y, toward, z):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=R)
        bmesh.ops.translate(bm, vec=(0, 0, zc), verts=bm.verts)
        for co, no in ((Vector((0, 0, zc)) + n * d, n), (Vector((0, 0, 0)), Vector((0, 0, -1)))):
            cut = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_outer=True)
            bmesh.ops.triangle_fill(bm, edges=[e for e in cut["geom_cut"] if isinstance(e, bmesh.types.BMEdge)], use_beauty=True)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        core.emit(name, bm, mat("plastic", (244, 244, 242)), smooth=False)
        bm = bmesh.new()
        bmesh.ops.create_circle(bm, cap_ends=True, segments=32, radius=LENS_R - 0.08)
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(t - math.pi / 2, 3, "X"))
        bmesh.ops.translate(bm, vec=Vector((0, 0, zc)) + n * (d + 0.03), verts=bm.verts)
        core.emit("%s_lens_%s" % (name, kit), bm, mat("emit_oasis"))
        # the cord leaves low on the lens side and runs along the foot of the wall
        r = 0.11
        core.tube(name + "_cord", [(0, R - 0.5, 0.35), (0, R + 0.3, 0.2), (0.3, R + 1.2, r), (1.4, R + 2.2, r), (3.5, R + 2.8, r), (9, R + 2.9, r)], r,
                  mat("plastic", (244, 244, 242)), seg=6)
        if z == 0:
            core.footprint(name, -R, R, -R, R, HEIGHT)
        L = bpy.data.lights.new(name + "_lamp", "AREA")   # a one-sided matte disc: what a flat diffusing lens is
        L.shape, L.size, L.energy, L.color = "DISK", 2 * (LENS_R - 0.08) * core.IN, LUMENS / lights.LM_PER_W, (1, 1, 1)
        ob = lights._link(bpy.data.objects.new(L.name, L), "oasis" + kit)
        c = Vector((0, 0, zc)) + n * (d + 0.12)
        ob.location = P(*c)
        ob.rotation_euler = (P(*(c + n)) - P(*c)).to_track_quat("-Z", "Y").to_euler()
        ob.hide_render = True   # off until its own pass, so it does not light the check renders or the other passes
        lights.OASIS.append([*plan(*c), core.FACING.get(toward, toward), kit])
    return ob


def auto(shell, per=4, off=7.0):
    """Places Ambients in a unit where nobody did: kit 'A' (the 4-pack) in the living room, kit 'B' (the four more
    of the 8-pack) shared among the other rooms. Each stands on the floor `off` inches from a wall it can light,
    clear of doors and furniture, beside furniture or in a corner where it can, and spread apart."""
    pl = shell.plan()
    rooms = {}
    for k, r in pl["rooms"].items():
        rooms.setdefault(k.split("#")[0], []).append(r)
    area = lambda n: sum((r[1] - r[0]) * (r[3] - r[2]) for r in rooms[n])
    live = sorted((n for n in rooms if not any(s in n.lower() for s in ("closet", "laundry", "bath", "pantry", "storage", "utility", "mech"))),
                  key=area, reverse=True)
    feet = [(f[1], f[3], f[2], f[4]) for f in core.FOOTPRINTS]
    doors = [pl["openings"][k][:4] for k in pl["passable"]]
    hit = lambda rects, x, y, pad=0.0: any(r[0] - pad <= x <= r[1] + pad and r[2] - pad <= y <= r[3] + pad for r in rects)

    def spots(name):
        out = []
        for x0, x1, y0, y1 in rooms[name]:
            n = lambda a, b: [a + off + 4 * i for i in range(int(max(0, b - a - 2 * off) // 4) + 1)]
            for toward, dx, dy, pts in (("N", 0, -1, [(x, y0 + off) for x in n(x0, x1)]), ("S", 0, 1, [(x, y1 - off) for x in n(x0, x1)]),
                                        ("W", -1, 0, [(x0 + off, y) for y in n(y0, y1)]), ("E", 1, 0, [(x1 - off, y) for y in n(y0, y1)])):
                for x, y in pts:
                    if not hit(pl["walls"], x + dx * (off + 2), y + dy * (off + 2)):   # that edge is open to the next room
                        continue
                    if hit(feet, x, y, 4) or hit(feet, x + dx * off * 0.6, y + dy * off * 0.6, 1) or hit(doors, x, y, 30):
                        continue
                    corner = sum(hit(pl["walls"], x + a * (off + 8), y + b * (off + 8)) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))) > 1
                    out.append((x, y, toward, 18 * hit(feet, x, y, 14) + 10 * corner))
        return out

    def place(name, count, kit):
        cand, n = spots(name), 0
        while n < count:
            cand = [c for c in cand if all(math.hypot(c[0] - t[0], c[1] - t[1]) > 30 for t in taken)]
            if not cand:
                break
            x, y, toward, _s = max(cand, key=lambda c: c[3] + min([120] + [math.hypot(c[0] - t[0], c[1] - t[1]) for t in taken]))
            taken.append((x, y))
            ambient("ambient_%s_%d" % (kit, len(taken)), x, y, toward, kit=kit, room=name)
            n += 1
        return n

    # the living room first, whatever its size; a room with no free wall passes its lights on to the next
    live.sort(key=lambda n: not any(s in n.lower() for s in ("living", "family", "lounge", "great")))
    taken, first, left = [], [], per
    for name in live:
        got = place(name, left, "A")
        left -= got
        first += [name] * bool(got)
        if not left:
            break
    rest, left = [n for n in live if n not in first] or live, per
    for i in range(3 * len(rest)):   # one each, largest first, round again while there are lights left
        left -= place(rest[i % len(rest)], 1 if left else 0, "B")

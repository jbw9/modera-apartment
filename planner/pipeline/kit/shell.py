"""Walls, floors, ceilings and baseboards. Declare walls and rooms, add doors, windows and every other part, then
call build() last: it cuts the openings and runs baseboards along every wall face that borders a room, stopping at
doorways and at anything standing against the wall."""
import bmesh
import bpy
import numpy as np

from . import core
from .core import box, mat, tag

BB_H, BB_T, CASING = 5.25, 0.6, 2.75


def _sub(iv, cuts):
    for c0, c1 in cuts:
        iv = [p for a, b in iv for p in ((a, min(b, c0)), (max(a, c1), b)) if p[1] - p[0] > 0.5]
    return iv


def _and(iv, keeps):
    return [(max(a, k0), min(b, k1)) for a, b in iv for k0, k1 in keeps if min(b, k1) - max(a, k0) > 0.5]


class Shell:
    def __init__(self, height, wall_rgb=None, ceiling_rgb=None, trim_rgb=None, floor="floor_wood", floor_rgb=None, plank="u"):
        """height: ceiling height. floor: vocabulary key of the default flooring; plank: 'u' if boards run along x."""
        self.h = height
        self.m_wall, self.m_ceil, self.m_trim = mat("wall_paint", wall_rgb), mat("ceiling_paint", ceiling_rgb), mat("trim_paint", trim_rgb)
        self.m_floor = mat(floor, floor_rgb, plank)
        self.walls, self.rooms, self.holes, self.openings = [], [], [], {}

    def wall(self, name, x0, x1, y0, y1, z0=0.0, z1=None, rgb=None, source=None):
        """Axis-aligned wall occupying plan rectangle x0..x1, y0..y1. Use z0/z1 for knee walls, soffits and headers."""
        self.walls.append(dict(name=name, x0=min(x0, x1), x1=max(x0, x1), y0=min(y0, y1), y1=max(y0, y1), z0=z0,
                               z1=self.h if z1 is None else z1, m=mat("wall_paint", rgb) if rgb else self.m_wall, source=source))

    def room(self, name, x0, x1, y0, y1, ceiling=None, floor=None, floor_rgb=None, plank="u", ceiling_key=None, source=None):
        """Clear floor rectangle of a room, wall face to wall face; an L-shaped room is several calls with one name.
        ceiling: height if lower than the shell's. floor: vocabulary key if not the default flooring."""
        self.rooms.append(dict(name=name, x0=min(x0, x1), x1=max(x0, x1), y0=min(y0, y1), y1=max(y0, y1), ceiling=ceiling or self.h,
                               floor=mat(floor, floor_rgb, plank) if floor else None,
                               m_ceil=mat(ceiling_key) if ceiling_key else self.m_ceil, source=source))

    def wall_at(self, x, y):
        for w in self.walls:
            if w["x0"] <= x <= w["x1"] and w["y0"] <= y <= w["y1"] and w["z0"] <= 0.5:
                return w
        raise ValueError("no wall at plan point (%s, %s)" % (x, y))

    def opening(self, x, y, width, along=None):
        """Finds the wall under plan point (x, y), the middle of an opening `width` wide. Returns the wall, the axis it
        runs along, the opening's range a..b along it and the wall's faces c0..c1 across it."""
        w = self.wall_at(x, y)
        along = along or ("x" if w["x1"] - w["x0"] >= w["y1"] - w["y0"] else "y")
        mid = x if along == "x" else y
        c0, c1 = (w["y0"], w["y1"]) if along == "x" else (w["x0"], w["x1"])
        return w, along, mid - width / 2, mid + width / 2, c0, c1

    def has_room(self, x, y):
        return any(r["x0"] - 0.1 <= x <= r["x1"] + 0.1 and r["y0"] - 0.1 <= y <= r["y1"] + 0.1 for r in self.rooms)

    def room_side(self, along, mid, c0, c1):
        """Compass letter of the side of a wall that has a room on it (for windows in outside walls)."""
        lo, hi = ((mid, c0 - 2), (mid, c1 + 2)) if along == "x" else ((c0 - 2, mid), (c1 + 2, mid))
        letters = ("N", "S") if along == "x" else ("W", "E")
        return letters[1] if self.has_room(*hi) and not self.has_room(*lo) else letters[0] if self.has_room(*lo) else letters[1]

    def hole(self, cutter, x0, x1, y0, y1, z0, z1):
        """cutter() returns the shape of the opening; only boxes are made here."""
        self.holes.append((cutter, min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), z0, z1))

    def box_hole(self, name, along, a, b, c0, c1, z0, z1, doorway=False):
        """Rectangular opening through a wall; doorway=True marks one people walk through."""
        x0, x1, y0, y1 = (a, b, c0 - 1, c1 + 1) if along == "x" else (c0 - 1, c1 + 1, a, b)
        self.hole(lambda: box("cut", x0, x1, y0, y1, z0, z1, None), x0, x1, y0, y1, z0, z1)
        self.openings[name] = dict(along=along, a=a, b=b, c0=c0, c1=c1, z0=max(z0, 0), z1=z1, doorway=doorway)

    # ---------------------------------------------------------------- build
    def build(self):
        X0, X1 = min(w["x0"] for w in self.walls), max(w["x1"] for w in self.walls)
        Y0, Y1 = min(w["y0"] for w in self.walls), max(w["y1"] for w in self.walls)
        with tag(group="B", coll="trim", room=""):
            for w in self.walls:
                if w["z0"] > 0.5 or w["z1"] < 2 * BB_H:
                    continue
                for along, c, s in (("x", w["y0"], -1), ("x", w["y1"], 1), ("y", w["x0"], -1), ("y", w["x1"], 1)):
                    self._baseboard(w, along, c, s)
        solid = [((X0, X1, Y0, Y1, -0.5, 0), self.m_floor), ((X0, X1, Y0, Y1, self.h, self.h + 6), self.m_ceil)]
        for r in self.rooms:
            if r["floor"]:
                solid.append(((r["x0"], r["x1"], r["y0"], r["y1"], 0, 0.06), r["floor"]))
            if r["ceiling"] < self.h - 0.01:
                solid.append(((r["x0"], r["x1"], r["y0"], r["y1"], r["ceiling"], self.h), r["m_ceil"]))
        self.weld([((w["x0"], w["x1"], w["y0"], w["y1"], w["z0"], w["z1"]), w["m"]) for w in self.walls], solid, (X0, X1, Y0, Y1))

    def weld(self, walls, solid, outline):
        """Makes walls, floor, ceiling and trim one skin, keeping only what can be seen from the rooms. As separate boxes
        pushed together, each one's buried ends and the floor under it are unlit, and show as dashed lines at every joint."""
        trim = [o for o in bpy.data.objects if o.get("group") == "B" and o.get("box") and o.get("move", -1) < 0 and len(o.data.materials) == 1]
        solid = solid + [(tuple(o["box"]), o.data.materials[0]) for o in trim]
        X0, X1, Y0, Y1 = outline
        holes = [h[1:] for h in self.holes]
        mats = []
        cuts = [np.unique(np.round([v for b in [b for b, _ in walls + solid] + holes + [(X0 - 9, X1 + 9, Y0 - 9, Y1 + 9, -9, self.h + 9)] for v in b[2 * i:2 * i + 2]], 3)) for i in range(3)]
        span = lambda b: tuple(slice(*np.searchsorted(cuts[i], np.round(b[2 * i:2 * i + 2], 3))) for i in range(3))
        cell = np.zeros([len(c) - 1 for c in cuts], np.int16)
        def fill(items):
            for b, m in items:
                if m not in mats:
                    mats.append(m)
                cell[span(b)] = mats.index(m) + 1
        fill(walls)
        for h in holes:
            cell[span(h)] = 0
        fill(solid)
        # the rooms: every empty cell that can be reached from one, with the windows taken as shut at the outside face
        shut = cell != 0
        for i, c in enumerate(cuts[:2]):
            mid = (c[:-1] + c[1:]) / 2
            lo, hi = outline[2 * i:2 * i + 2]
            shut[(slice(None),) * i + ((mid < lo) | (mid > hi),)] = True
        r = self.rooms[0]
        at = tuple(np.searchsorted(cuts[i], p) - 1 for i, p in enumerate(((r["x0"] + r["x1"]) / 2, (r["y0"] + r["y1"]) / 2, self.h / 2)))
        room, edge = np.zeros(cell.shape, bool), [at]
        room[at] = True
        while edge:
            at = edge.pop()
            for i in range(3):
                for s in (-1, 1):
                    n = (*at[:i], at[i] + s, *at[i + 1:])
                    if 0 <= n[i] < cell.shape[i] and not room[n] and not shut[n]:
                        room[n] = True
                        edge.append(n)
        bm, verts = bmesh.new(), {}
        def vert(k):
            if k not in verts:
                verts[k] = bm.verts.new([cuts[i][k[i]] for i in range(3)])
            return verts[k]
        for i in range(3):
            j, k = (i + 1) % 3, (i + 2) % 3
            for s in (1, -1):   # a solid cell with a room cell on its s side
                here, there = ([slice(None)] * 3 for _ in range(2))
                here[i], there[i] = (slice(None, -1), slice(1, None))[::s]
                for c in np.argwhere((cell[tuple(here)] > 0) & room[tuple(there)]):
                    c = [int(v) for v in c]
                    c[i] += 0 if s > 0 else 1
                    face = []
                    for dj, dk in ((0, 0), (1, 0), (1, 1), (0, 1))[::s]:
                        q = list(c)
                        q[i] += s > 0
                        q[j] += dj
                        q[k] += dk
                        face.append(vert(tuple(q)))
                    bm.faces.new(face).material_index = int(cell[tuple(c)]) - 1
        bm.normal_update()
        bmesh.ops.dissolve_limit(bm, angle_limit=0.01, use_dissolve_boundaries=False, verts=bm.verts, edges=bm.edges, delimit={"MATERIAL"})
        above = bm.copy()
        ceil = [i for i, m in enumerate(mats) if m.name.startswith("ceiling")]
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in ceil], context="FACES")
        bmesh.ops.delete(above, geom=[f for f in above.faces if f.material_index not in ceil], context="FACES")
        for o in trim:
            bpy.data.objects.remove(o)
        for o in bpy.data.objects:   # what little trim is not square, such as a door's bolt, goes with the fittings
            if o.get("group") == "B":
                o["group"] = "C"
        with tag(group="A", coll="shell", room=""):
            core.emit("shell", bm, mats)
            with tag(coll="ceiling"):
                core.emit("ceiling", above, mats)
        self._bare([b for b, _ in walls])

    def _bare(self, walls):
        """Takes off the sides of cabinets, tub and furniture that lie wholly against a wall or another box: never seen or
        lit, their edges would still show at the joint."""
        boxes = [o for o in bpy.data.objects if o.get("box") and o.get("group") in ("C", "D") and o.get("move", -1) < 0 and len(o.data.polygons) == 6]
        solid = np.array(walls + [tuple(o["box"]) for o in boxes])
        inset = np.linspace(0.02, 0.98, 9)
        for o in boxes:
            b, gone = o["box"], []
            for i in range(3):
                j, k = (i + 1) % 3, (i + 2) % 3
                for s in (0, 1):
                    p = np.empty((81, 3))
                    p[:, i] = b[2 * i + s] + (0.02 if s else -0.02)
                    p[:, j] = np.repeat(b[2 * j] + inset * (b[2 * j + 1] - b[2 * j]), 9)
                    p[:, k] = np.tile(b[2 * k] + inset * (b[2 * k + 1] - b[2 * k]), 9)
                    hid = ((p[:, None] >= solid[None, :, ::2]) & (p[:, None] <= solid[None, :, 1::2])).all(axis=2).any(axis=1)
                    if hid.all():
                        gone.append((i, s))
            if gone:
                bm = bmesh.new()
                bm.from_mesh(o.data)
                mid = core.TO_BLENDER.to_3x3()
                faces = []
                for f in bm.faces:
                    n = mid.inverted() @ f.normal   # back to plan axes
                    i = max(range(3), key=lambda a: abs(n[a]))
                    if (i, int(n[i] > 0)) in gone:
                        faces.append(f)
                bmesh.ops.delete(bm, geom=faces, context="FACES")
                bm.to_mesh(o.data)
                bm.free()

    def _baseboard(self, w, along, c, s):
        """Baseboard on the face of wall w at coordinate c (across the wall), the room being on side s."""
        a0, a1 = (w["x0"], w["x1"]) if along == "x" else (w["y0"], w["y1"])
        p = c + s * 0.5   # a line just in front of the face
        A, C = ("x", "y") if along == "x" else ("y", "x")
        over = lambda rects: [(r[A + "0"], r[A + "1"]) for r in rects if r[C + "0"] <= p <= r[C + "1"]]
        iv = _and([(a0, a1)], [(r[A + "0"] - 0.1, r[A + "1"] + 0.1) for r in self.rooms if r[C + "0"] - 1 <= p <= r[C + "1"] + 1])
        iv = [list(i) for i in sorted(iv)]
        for i in range(len(iv) - 1, 0, -1):   # rooms in several rectangles meet with a hair of overlap
            if iv[i][0] <= iv[i - 1][1]:
                iv[i - 1][1] = max(iv[i - 1][1], iv.pop(i)[1])
        iv = _sub(iv, over([o for o in self.walls if o is not w and o["z0"] <= 0.5]))
        iv = _sub(iv, [(d["a"] - CASING, d["b"] + CASING) for d in self.openings.values()
                       if d["doorway"] and d["along"] == along and d["c0"] - 0.1 <= c <= d["c1"] + 0.1])
        feet = [dict(x0=f[1], y0=f[2], x1=f[3], y1=f[4]) for f in core.FOOTPRINTS]
        iv = _sub(iv, [(a - 0.05, b + 0.05) for a, b in over(feet)])
        for a, b in iv:
            # at an outside corner the board has to run past the wall's end to meet the one coming round
            # (where another wall carries on from this one's end, that wall's own board does)
            q = c - s * 0.5
            goes_on = lambda e: any(o["x0"] < X < o["x1"] and o["y0"] < Y < o["y1"] and o["z0"] <= 0.5 for X, Y in [(e, q) if along == "x" else (q, e)] for o in self.walls)
            if abs(a - a0) < 0.01 and not goes_on(a - 0.5) and self.has_room(*((a - 1, p) if along == "x" else (p, a - 1))):
                a -= BB_T
            if abs(b - a1) < 0.01 and not goes_on(b + 0.5) and self.has_room(*((b + 1, p) if along == "x" else (p, b + 1))):
                b += BB_T
            c0, c1 = sorted((c, c + s * BB_T))
            if along == "x":
                box("baseboard", a, b, c0, c1, 0, BB_H, self.m_trim)
            else:
                box("baseboard", c0, c1, a, b, 0, BB_H, self.m_trim)

    def plan(self):
        """The shell's part of plan.json, in the viewer's layout: boxes are [x0, x1, y0, y1, z0, z1] in plan inches."""
        rooms, n = {}, {}
        for r in self.rooms:   # the viewer keys rooms by name; a room made of several rectangles gets "name#2", ...
            n[r["name"]] = n.get(r["name"], 0) + 1
            rooms[r["name"] + ("#%d" % n[r["name"]] if n[r["name"]] > 1 else "")] = [r["x0"], r["x1"], r["y0"], r["y1"]]
        rect = lambda d: [d["a"], d["b"], d["c0"], d["c1"]] if d["along"] == "x" else [d["c0"], d["c1"], d["a"], d["b"]]
        return dict(
            unit="inches", ceiling=self.h,
            walls=[[w["x0"], w["x1"], w["y0"], w["y1"], w["z0"], w["z1"]] for w in self.walls if w["z0"] <= 0.5 and w["z1"] > 30],
            openings={k: rect(d) + [d["z0"], d["z1"]] for k, d in self.openings.items()},
            passable=[k for k, d in self.openings.items() if d["doorway"]],
            rooms=rooms, heights={r["name"]: r["ceiling"] for r in self.rooms})

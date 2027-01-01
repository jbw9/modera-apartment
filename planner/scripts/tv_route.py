"""Finds a way to roll the television from the living room to the bedroom without touching anything, on the baked
plan.json, and writes it there as tv.path: [x, y, degrees] steps, plan inches.
    python3 tv_route.py <dir with plan.json> [clearance] [screen width]"""
import heapq
import json
import math
import os
import sys

f = os.path.join(sys.argv[1], "plan.json")
plan = json.load(open(f))
GAP = float(sys.argv[2]) if len(sys.argv) > 2 else 1.5
tv = plan["tv"]
w, back, face = tv["size"]
w = float(sys.argv[3]) if len(sys.argv) > 3 else w
bw, bd = tv["base"]
Z0, Z1 = 2, 64   # the whole stand, floor to the top of the screen

door = plan["openings"]["door_bedroom"]
inside = lambda o, x, y: o[0] - .1 <= x <= o[1] + .1 and o[2] - .1 <= y <= o[3] + .1
walls = []
for r in plan["walls"]:   # x0, x1, y0, y1, z0, z1
    if len(r) > 4 and (r[4] > Z1 or r[5] < Z0):
        continue
    if r[0] < door[0] and r[1] > door[1] and r[2] <= door[2] + .5 and r[3] >= door[3] - .5:   # the wall the door is in
        walls += [[r[0], door[0] + 1.6, r[2], r[3]], [door[1] - 1.6, r[1], r[2], r[3]]]
    else:
        walls.append(r[:4])
walls.append([door[0] + 0.4, door[0] + 3.6, door[2] - 36, door[2]])   # its open leaf, along the partition, with its lever
stuff = [v[:5] for k, v in plan["fixtures"].items()]
rects = walls + [r[:4] for r in stuff if r[4] > Z0]


def parts(x, y, d):
    """Corner lists of the base and of the screen, grown by the clearance."""
    a = math.radians(d)
    vx, vy = math.sin(a), math.cos(a)
    ux, uy = vy, -vx
    P = lambda u, v: (x + ux * u + vx * v, y + uy * u + vy * v)
    B = lambda u, v0, v1: [P(-u, v0), P(u, v0), P(u, v1), P(-u, v1)]
    return B(bw / 2 + GAP, -bd / 2 - GAP, bd / 2 + GAP), B(w / 2 + GAP, back - 1 - GAP, face + GAP)


def hits(poly, r):
    R = [(r[0], r[2]), (r[1], r[2]), (r[1], r[3]), (r[0], r[3])]
    for A in (poly, R):
        for i in range(2):
            ex, ey = A[i + 1][0] - A[i][0], A[i + 1][1] - A[i][1]
            p, q = [ex * a + ey * b for a, b in poly], [ex * a + ey * b for a, b in R]
            if max(p) <= min(q) or max(q) <= min(p):
                return False
    return True


memo = {}
STEP, TURN = 2.0, 5


def free(s):
    if s not in memo:
        x, y, d = s[0] * STEP, s[1] * STEP, s[2] * TURN
        memo[s] = not any(hits(p, r) for p in parts(x, y, d) for r in rects)
    return memo[s]


(ax, ay, ad), (bx, by, bd_) = tv["at"]
N = 360 // TURN
key = lambda x, y, d: (round(x / STEP), round(y / STEP), round(d / TURN) % N)
A, Z = key(ax, ay, ad), key(bx, by, bd_)
def near(k):   # the two parking places may stand closer to a wall than the clearance asks
    todo, seen = [k], {k}
    for s in todo:
        if free(s):
            return s
        for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)):
            n = (s[0] + d[0], s[1] + d[1], s[2])
            if n not in seen and len(seen) < 300:
                seen.add(n); todo.append(n)
    sys.exit("no free place near %s" % (k,))
A2, Z2 = near(A), near(Z)
dist = lambda s: math.hypot(s[0] - Z2[0], s[1] - Z2[1]) * STEP
best, prev, q = {A2: 0}, {}, [(dist(A2), A2)]
while q:
    _, s = heapq.heappop(q)
    if s == Z2:
        break
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dd in (-1, 0, 1):
                if not (dx or dy or dd):
                    continue
                n = (s[0] + dx, s[1] + dy, (s[2] + dd) % N)
                c = best[s] + math.hypot(dx, dy) * STEP + abs(dd) * 1.2
                if c < best.get(n, 1e9) and free(n):
                    best[n], prev[n] = c, s
                    heapq.heappush(q, (c + dist(n), n))
else:
    sys.exit("no way through with %.1f in. to spare on every side" % GAP)
path = [Z2]
while path[-1] != A2:
    path.append(prev[path[-1]])
path = [[ax, ay, ad]] + [[x * STEP, y * STEP, d * TURN] for x, y, d in reversed(path)] + [[bx, by, bd_]]
for a, b in zip(path, path[1:]):   # unwrap, so the turn never jumps through 360
    b[2] = a[2] + (b[2] - a[2] + 180) % 360 - 180
tv["path"] = path
tv["clearance"] = GAP
json.dump(plan, open(f, "w"))
print("found: %d steps, %.1f in. to spare on every side, %.0f in. of floor" % (len(path), GAP, sum(math.dist(a[:2], b[:2]) for a, b in zip(path, path[1:]))))

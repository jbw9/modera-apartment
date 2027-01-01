"""Packs the baked lightmaps for the web: 8 bit WebP, gamma 3.2, each scaled to its own brightest light (written to
plan.json as `full`), in two sizes, large for computers and small for phones.
    python3 pack_lightmaps.py <bake dir> <model dir>"""
import json
import os
import struct
import sys

import cv2
import numpy as np
import OpenEXR

src, out = sys.argv[1:3]
plan = json.load(open(os.path.join(src, "plan.json")))
plan["full"] = {}


glb = open(os.path.join(src, "model.glb"), "rb").read()
split = 20 + struct.unpack("<I", glb[12:16])[0]
gltf, data = json.loads(glb[20:split]), bytearray(glb[split + 8:])


def read(i):
    a = gltf["accessors"][i]
    v = gltf["bufferViews"][a["bufferView"]]
    kind, w = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}[a["componentType"]], {"SCALAR": 1, "VEC2": 2}[a["type"]]
    return np.frombuffer(data, kind, a["count"] * w, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, w)


def parts(group):
    for node in gltf["nodes"]:
        if node["name"].startswith("LM_" + group):
            yield from gltf["meshes"][node["mesh"]]["primitives"]


def charts(group):
    """The group's second UV set, as triangles in 0..1."""
    return np.concatenate([read(p["attributes"]["TEXCOORD_1"])[read(p["indices"])[:, 0]].reshape(-1, 3, 2) for p in parts(group)])


def drop_buried(group):
    """Takes out the faces no light reaches, such as a wall's end inside the next wall, whose edges would show at the joint."""
    light = np.maximum(exr("lm_%s_day.exr" % group).max(axis=2), exr("lm_%s_lamp.exr" % group).max(axis=2)) > 1e-5
    n = light.shape[0]
    light = cv2.erode(light.astype(np.uint8), np.ones((3, 3), np.uint8))   # not the spill of a neighbouring chart
    for p in parts(group):
        ix = read(p["indices"]).reshape(-1, 3)
        uv = read(p["attributes"]["TEXCOORD_1"])[ix]
        keep = []
        for t in uv:
            q = np.round(t * n - 0.5).astype(np.int32)
            x, y = np.clip(q.min(axis=0) - 1, 0, n - 1)
            box = light[y:q[:, 1].max() + 2, x:q[:, 0].max() + 2]
            m = np.zeros(box.shape, np.uint8)
            cv2.fillConvexPoly(m, q - (x, y), 1)
            small = cv2.erode(m, np.ones((3, 3), np.uint8))
            m = small if small.any() else m
            keep.append(bool((m & box).any()) or min(box.shape) < 7)
        ix = ix[np.array(keep)].ravel()
        a = gltf["accessors"][p["indices"]]
        at = gltf["bufferViews"][a["bufferView"]].get("byteOffset", 0) + a.get("byteOffset", 0)
        print("LM_%s: %d of %d faces dropped" % (group, len(keep) - sum(keep), len(keep)))
        data[at:at + ix.nbytes] = ix.tobytes()
        a["count"] = len(ix)


def exr(f):
    return np.maximum(OpenEXR.File(os.path.join(src, f)).channels()["RGB"].pixels.astype(np.float32)[:, :, ::-1], 0)


def inner(name, tris, size):
    """For every texel, the nearest one safely inside a chart and in the open. Floors and walls run on under the walls that
    meet them, where they are black, and that black would show as dashed lines along every joint."""
    m = np.zeros((size, size), np.uint8)
    for t in np.round(tris * size * 16 - 8).astype(np.int32):
        cv2.fillConvexPoly(m, t, 1, cv2.LINE_8, 4)
    for p in ("day", "lamp"):   # no light at all in either pass: hidden
        v = exr("lm_%s_%s.exr" % (name, p)).max(axis=2)
        v = cv2.resize((v > 1e-5).astype(np.float32), (size, size), interpolation=cv2.INTER_AREA) > 0.99
        seen = v if p == "day" else seen | v
    m &= seen
    rim = 5 if name == "A" else 1   # trim is too thin to lose its rim
    keep = cv2.erode(m, np.ones((rim, rim), np.uint8))
    for k in (3, 1):   # a strip too thin for that keeps what it has
        count, parts = cv2.connectedComponents(m, connectivity=4)
        has = np.zeros(count, bool)
        has[parts[keep > 0]] = True
        keep |= cv2.erode(m, np.ones((k, k), np.uint8)) & ~has[parts]
    far, near = cv2.distanceTransformWithLabels(1 - keep, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    at = np.zeros(near.max() + 1, np.int64)
    ys, xs = np.nonzero(keep)
    at[near[ys, xs]] = ys * size + xs
    at = at[near]
    own = (m > 0) & (far > 3)   # the thin end of a strip: nothing of its own is near enough
    at[own] = np.nonzero(own.ravel())[0]
    return at


rims = {}
for size in ("large", "small"):
    os.makedirs(os.path.join(out, size), exist_ok=True)
for f in sorted(os.listdir(src)):
    if not f.endswith(".exr"):
        continue
    px = exr(f)
    if f[3] in "AB":
        g, n = f[3], px.shape[0]
        if (g, n) not in rims:
            rims[g, n] = inner(g, charts(g), n)
        px = px.reshape(-1, 3)[rims[g, n]]
    lit = px[px.max(axis=2) > 1e-5]
    full = float(np.percentile(lit, 99.98)) if len(lit) else 1.0
    name = f[3:-4]
    plan["full"][name] = full
    for size in ("large", "small"):
        p = px if size == "large" else cv2.resize(px, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
        v = np.power(np.clip(p / full, 0, 1), 1 / 3.2) * 255
        v = v.round().astype(np.uint8)
        cv2.imwrite(os.path.join(out, size, "lm_%s.webp" % name), v, [cv2.IMWRITE_WEBP_QUALITY, 101 if name[0] == "A" or "oasis" in name else 96])   # walls and dim light lossless, or faint patches of colour show
json.dump(plan, open(os.path.join(out, "plan.json"), "w"), separators=(",", ":"))
for g in "AB":
    drop_buried(g)
head = json.dumps(gltf, separators=(",", ":")).encode()
head += b" " * (-len(head) % 4)
with open(os.path.join(out, "model.glb"), "wb") as f:
    f.write(struct.pack("<4sIIII", b"glTF", 2, 28 + len(head) + len(data), len(head), 0x4E4F534A) + head + struct.pack("<II", len(data), 0x004E4942) + data)

"""Ready-made models from Poly Haven (CC0), placed like any part of the kit:

    assets.place("lv_tree", "pachira_aquatica_01", 620, 236, "S", height=84, pick="_a")

They are downloaded once into pipeline/assets/<id>/ (glTF, 1k textures) and keep their own UVs and textures. Their
materials are named asset-<id>-<n>; plan.json says which textures each uses, and the bake copies those beside the
model for the viewer. Group "P" (foliage) is not lightmapped: it casts shadows into the bake and the viewer lights it
from the room's reflection probe."""
import json
import os
import shutil
import urllib.request

import bpy
from mathutils import Matrix, Vector

from . import core

ROOT = os.environ.get("KIT_ASSETS") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
MATS = {}   # material name -> {map, normal, arm, rough, metal}: textures relative to ROOT, for plan.json


def fetch(aid, res="1k"):
    """The asset's .gltf, downloading it and the files it includes the first time."""
    d = os.path.join(ROOT, aid)
    path = os.path.join(d, "%s_%s.gltf" % (aid, res))
    if os.path.exists(path):
        return path
    get = lambda url: urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "apartment-kit"}), timeout=60).read()
    g = json.loads(get("https://api.polyhaven.com/files/" + aid))["gltf"][res]["gltf"]
    for rel, inc in g["include"].items():
        os.makedirs(os.path.dirname(os.path.join(d, rel)), exist_ok=True)
        open(os.path.join(d, rel), "wb").write(get(inc["url"]))
    open(path, "wb").write(get(g["url"]))
    return path


def _tex(node_input):
    """The image file feeding a Principled input, through any normal-map or separate-colour node."""
    for link in node_input.links:
        n = link.from_node
        if n.type == "TEX_IMAGE" and n.image:
            return os.path.relpath(bpy.path.abspath(n.image.filepath), ROOT)
        for i in n.inputs:
            t = _tex(i)
            if t:
                return t
    return None


def place(name, aid, x, y, facing="S", z=0.0, height=None, pick=None, room="", source="seen", group="D", footprint=True, res="1k"):
    """Stands the model at plan point (x, y) on z, its front toward `facing` (or a bearing in degrees), scaled to
    `height` inches if given. `pick`: keep only the objects whose names end with it (Poly Haven packs variants side by
    side in one file, as ..._bark_a, ..._leaves_a). res: the textures' size, "2k" for a piece seen up close.
    Returns the objects."""
    path = fetch(aid, res)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    keep = [o for o in new if o.type == "MESH" and (not pick or o.name.endswith(pick))]
    if not keep:
        raise RuntimeError("%s: nothing in %s matches %r" % (name, aid, pick))
    for o in keep:   # bake the import's hierarchy into each mesh
        o.data = o.data.copy()
        o.data.transform(o.matrix_world)
        o.parent = None
        o.matrix_world = Matrix.Identity(4)
    for o in new:
        if o not in keep:
            bpy.data.objects.remove(o, do_unlink=True)
    lo = Vector([min((o.data.vertices[i].co[k] for o in keep for i in range(len(o.data.vertices))), default=0) for k in range(3)])
    hi = Vector([max((o.data.vertices[i].co[k] for o in keep for i in range(len(o.data.vertices))), default=0) for k in range(3)])
    s = (height * core.IN / (hi.z - lo.z)) if height else 1.0
    # Poly Haven models face -Y with z up, in metres. To the kit's local inches (v out of the wall, which the plan's y
    # mirror turns back into a proper rotation): centred on the footprint, standing on z = 0.
    local = Matrix.Diagonal((s / core.IN, -s / core.IN, s / core.IN, 1)) @ Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)))
    with core.at(x, y, facing, z):
        M = core.TO_BLENDER @ core._stack[-1] @ local
    coll = bpy.data.collections.get("assets") or bpy.data.collections.new("assets")
    if coll.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(coll)
    for i, o in enumerate(keep):
        o.data.transform(M)
        if M.determinant() < 0:
            o.data.flip_normals()
        for c in o.users_collection:
            c.objects.unlink(o)
        coll.objects.link(o)
        o.name = "%s_%d" % (name, i)
        o["room"], o["source"], o["move"], o["group"], o["asset"] = room, source, -1, group, 1
        uv = o.data.uv_layers
        if uv and uv[0].name != "UVMap":
            uv[0].name = "UVMap"
        while len(uv) > 1:   # the lightmap is the second set; the viewer reads textures from the first
            uv.remove(uv[-1])
        for k, m in enumerate(o.data.materials):
            if m and not m.name.startswith("asset-"):
                o.data.materials[k] = _adopt(aid, m)
    if footprint:
        w, d, h = (hi.x - lo.x) * s / core.IN, (hi.y - lo.y) * s / core.IN, (hi.z - lo.z) * s / core.IN
        with core.at(x, y, facing, z):
            core.footprint(name, -w / 2, w / 2, -d / 2, d / 2, h)
    return keep


def _adopt(aid, m):
    """Renames an imported material for the plan (no dots: the kit reads a material's key up to the first) and records
    its textures for the viewer."""
    n = 0
    while "asset-%s-%d" % (aid, n) in MATS:
        n += 1
    name = "asset-%s-%d" % (aid, n)
    m.name = name
    b = next((x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None) if m.use_nodes else None
    if b is None:
        raise RuntimeError("%s: material %s has no Principled BSDF" % (aid, name))
    MATS[name] = dict(map=_tex(b.inputs["Base Color"]), normal=_tex(b.inputs["Normal"]), arm=_tex(b.inputs["Roughness"]) or _tex(b.inputs["Metallic"]),
                      rough=b.inputs["Roughness"].default_value, metal=b.inputs["Metallic"].default_value,
                      color=list(b.inputs["Base Color"].default_value)[:3], alpha=b.inputs["Alpha"].is_linked)
    m["rgb"], m["plank"] = [255, 255, 255], "u"
    return m


def export(out):
    """Copies every texture the placed assets use into <out>/assets and returns their plan.json entries."""
    plan = {}
    for name, t in MATS.items():
        e = dict(key="asset", rgb=[255, 255, 255], plank="u", rough=t["rough"], metal=t["metal"], color=t["color"], alpha=t["alpha"])
        for k in ("map", "normal", "arm"):
            if t[k]:
                dst = os.path.join(out, "assets", t[k].replace(os.sep, "_"))
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copyfile(os.path.join(ROOT, t[k]), dst)
                e[k] = "assets/" + os.path.basename(dst)
        plan[name] = e
    return plan

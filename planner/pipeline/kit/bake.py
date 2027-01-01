"""The fixed finish: bakes daylight and lamplight into lightmaps, denoises them, and writes what the viewer loads
(model.glb, lm_<group>_<day|lamp>.exr, plan.json). No model is involved; every unit goes through the same code."""
import json
import math
import os
import tempfile

import time

import bpy
import numpy as np
from mathutils import Matrix

from . import assets, core, lights, view

RES = {"A": 4096, "B": 2048, "C": 4096, "D": 2048, "M": 2048}   # shell | trim, windows | built-ins | furniture | parts that open


def _only(obs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]


def _join(group, obs):
    for o in obs:
        # joined meshes lose their objects' tags, so guessed faces carry the flag themselves
        o.data.attributes.new("guess", "INT", "FACE").data.foreach_set("value", [int(o.get("source") == "guess")] * len(o.data.polygons))
        o.data.attributes.new("move", "INT", "POINT").data.foreach_set("value", [o.get("move", -1)] * len(o.data.vertices))
    _only(obs)
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = "LM_" + group
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    ob.data.uv_layers.active = ob.data.uv_layers.new(name="LM")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.pack_islands(rotate=True, margin=0.002)
    bpy.ops.object.mode_set(mode="OBJECT")
    return ob


def _split_guess(ob):
    """Moves guessed faces to their own object (same lightmap) so the viewer can highlight them."""
    me = ob.data
    flags = [d.value for d in me.attributes["guess"].data]
    if all(flags):
        ob.name += "_guess"
    if not any(flags) or all(flags):
        return [ob]
    for seq in (me.vertices, me.edges):
        seq.foreach_set("select", [False] * len(seq))
    me.polygons.foreach_set("select", [bool(f) for f in flags])
    _only([ob])
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_mode(type="FACE")
    bpy.ops.mesh.separate(type="SELECTED")
    bpy.ops.object.mode_set(mode="OBJECT")
    other = next(o for o in bpy.context.selected_objects if o is not ob)
    other.name = ob.name + "_guess"
    return [ob, other]


def _pose(ob, built, which):
    """Stands every part that opens closed (0) or open (1); `built` is the mesh's points as they were made."""
    idx = np.empty(len(built), np.int32)
    ob.data.attributes["move"].data.foreach_get("value", idx)
    co = built.copy()
    for i, m in enumerate(core.MOVES):
        m = np.array(m[which])
        co[idx == i] = built[idx == i] @ m[:3, :3].T + m[:3, 3]
    ob.data.vertices.foreach_set("co", co.ravel())
    ob.data.update()


def _split_moves(ob):
    """Each part that opens becomes an object of its own (same lightmap), LM_M_<n>, for the viewer to turn or slide."""
    out = []
    for i in range(len(core.MOVES)):
        me = ob.data
        idx = [d.value for d in me.attributes["move"].data]
        sel = [idx[p.vertices[0]] == i for p in me.polygons]
        if all(sel):
            ob.name = "LM_M_%d" % i
            return out + [ob]
        if not any(sel):
            continue
        for seq in (me.vertices, me.edges):
            seq.foreach_set("select", [False] * len(seq))
        me.polygons.foreach_set("select", sel)
        _only([ob])
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_mode(type="FACE")
        bpy.ops.mesh.separate(type="SELECTED")
        bpy.ops.object.mode_set(mode="OBJECT")
        out.append(next(o for o in bpy.context.selected_objects if o is not ob))
        out[-1].name = "LM_M_%d" % i
    return out + [ob]


def _denoise(pairs):
    """Cycles does not denoise bakes; OpenImageDenoise through the compositor does, and keeps shadow edges."""
    sc = bpy.data.scenes.new("denoise")
    cam = bpy.data.objects.new("denoise_cam", bpy.data.cameras.new("denoise_cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    tree = bpy.data.node_groups.new("denoise", "CompositorNodeTree")
    sc.compositing_node_group = tree
    tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    img, dn, out = (tree.nodes.new(t) for t in ("CompositorNodeImage", "CompositorNodeDenoise", "NodeGroupOutput"))
    tree.links.new(img.outputs[0], dn.inputs[0])
    tree.links.new(dn.outputs[0], out.inputs[0])
    st = sc.render.image_settings
    # the denoised maps are smooth, so lossy DWAA shrinks them several times over without visible loss
    st.file_format, st.color_depth, st.exr_codec, st.color_mode = "OPEN_EXR", "16", "DWAA", "RGB"
    sc.view_settings.view_transform = "Standard"
    for src, dst in pairs:
        im = bpy.data.images.load(src)
        im.colorspace_settings.name = "Non-Color"
        img.image = im
        sc.render.resolution_x, sc.render.resolution_y = im.size
        sc.render.resolution_percentage = 100
        sc.render.filepath = dst
        bpy.ops.render.render(write_still=True, scene=sc.name)
        bpy.data.images.remove(im)
        os.remove(src)


def bake(out, shell, meta=None, samples=96, res=RES, pass_samples=None):
    """Call after core.finish(). meta is merged into plan.json (title, scale, ...). pass_samples: a multiplier of
    `samples` per pass, e.g. {"lamp": 2} where many small lamps are noisier than the sun."""
    os.makedirs(out, exist_ok=True)
    sc = bpy.context.scene
    meshes = [o for o in sc.objects if o.type == "MESH" and o.data.polygons]
    _only(meshes)
    bpy.ops.object.convert(target="MESH")
    unlit = [o for o in meshes if o.get("group") not in res]
    mirrors = []   # [x0, x1, y0, y1, z0, z1] plan inches; the viewer puts a real reflection in front of each
    for o in meshes:
        idx = [i for i, m in enumerate(o.data.materials) if m and m.name.split(".")[0] == "mirror"]
        pts = [o.matrix_world @ o.data.vertices[v].co for p in o.data.polygons if p.material_index in idx for v in p.vertices]
        if pts:
            lo, hi = [min(p[i] for p in pts) / core.IN for i in range(3)], [max(p[i] for p in pts) / core.IN for i in range(3)]
            mirrors.append([lo[0], hi[0], -hi[1], -lo[1], lo[2], hi[2]])
    groups = {g: [o for o in meshes if o.get("group") == g] for g in res}
    joined = {g: _join(g, obs) for g, obs in groups.items() if obs}

    print("[bake] device", view.gpu(), flush=True)
    c = sc.cycles
    c.samples, c.use_adaptive_sampling, c.max_bounces, c.diffuse_bounces = samples, False, 8, 6
    c.caustics_reflective = c.caustics_refractive = False
    for m in bpy.data.materials:   # bare metal has no diffuse light to bake, and would come out black
        b = m.node_tree.nodes.get("Principled BSDF") if m.use_nodes else None
        if b:
            b.inputs["Metallic"].default_value = 0.0
    st = sc.render.image_settings
    st.file_format, st.color_depth, st.exr_codec, st.color_mode = "OPEN_EXR", "32", "ZIP", "RGB"
    sc.view_settings.view_transform = "Standard"
    for o in unlit:   # glass would block the daylight; fixture lenses are stood in for by their lamps
        o.hide_render = o.get("group") != "P"   # foliage is not lightmapped but casts its shadows
    tmp, pairs = tempfile.mkdtemp(dir=out), []
    # each kit of Oasis Ambients is a pass of its own, the largest maps at half size: their light is soft, and the viewer
    # holds every pass in memory
    kits = sorted({o[4] for o in lights.OASIS})
    passes = [("day", 1), ("lamp", 1)] + [("oasis" + k, 2) for k in kits]
    t0, level = time.time(), {w: [] for w, _ in passes}
    # Parts that open are lit twice, shut ("M") and open ("O"), and the viewer shows whichever is nearer. For the rest
    # of the unit they let light through, so a closet or a cabinet is lit inside when its doors are opened.
    moves = joined.get("M")
    if moves:
        built = np.empty(len(moves.data.vertices) * 3, np.float32)
        moves.data.vertices.foreach_get("co", built)
        built = built.reshape(-1, 3)
    targets = [(g, ob, None) for g, ob in joined.items() if g != "M"] + ([("M", moves, 0), ("O", moves, 1)] if moves else [])
    for which, shrink in passes:
        lights.scenario(which)
        for g, ob, pose in targets:
            if moves:
                moves.visible_diffuse = moves.visible_shadow = pose is not None
                _pose(moves, built, pose or 0)
            size = min(res[ob.name[3]], max(res.values()) // shrink)
            # a smaller map has fewer texels to average over, so it gets the samples a large one would spread out
            c.samples = int(samples * (pass_samples or {}).get(which, 1)) * (max(res.values()) // size) ** 2
            img = bpy.data.images.new("lm_%s_%s" % (g, which), size, size, alpha=False, float_buffer=True)
            img.colorspace_settings.name = "Non-Color"
            for m in filter(None, ob.data.materials):
                n = m.node_tree.nodes.get("BakeTarget") or m.node_tree.nodes.new("ShaderNodeTexImage")
                n.name, n.image = "BakeTarget", img
                m.node_tree.nodes.active = n
            _only([ob])
            ob.data.uv_layers.active = ob.data.uv_layers["LM"]
            bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, margin=max(2, size // 680), margin_type="EXTEND", use_clear=True)
            px = np.empty(size * size * 4, np.float32)
            img.pixels.foreach_get(px)
            lum = px.reshape(-1, 4)[:, :3].mean(axis=1)
            lum = lum[lum > 1e-5]
            if lum.size and g != "O":   # the open pose is not how the unit is seen and measured
                level[which].append((g, float(np.minimum(lum, np.percentile(lum, 99)).mean()), lum.size))
            raw = os.path.join(tmp, img.name + ".exr")
            img.save_render(raw, scene=sc)
            bpy.data.images.remove(img)
            pairs.append((raw, os.path.join(out, img_name(g, which))))
            print("[bake] %s %s %.0fs" % (g, which, time.time() - t0), flush=True)
    _denoise(pairs)
    os.rmdir(tmp)
    if moves:
        _pose(moves, built, 0)
    lights.scenario("both")

    for m in bpy.data.materials:
        n = m.node_tree.nodes.get("BakeTarget") if m.use_nodes else None
        if n:
            m.node_tree.nodes.remove(n)
    parts = [p for g, ob in joined.items() for p in (_split_moves(ob) if g == "M" else _split_guess(ob))]
    for o in unlit:
        o.hide_render = False
        if o.get("move", -1) >= 0:   # a sliding door's glass: shut, as its frame is, for the viewer to move with LM_M_<n>
            o.data.transform(core.MOVES[o["move"]][0] @ o.matrix_world)
            o.matrix_world = Matrix.Identity(4)
            o.name = "GM_%d_%s" % (o["move"], o.name)
    _only(parts + unlit)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, "model.glb"), export_format="GLB", use_selection=True, export_apply=True,
                              export_yup=True, export_texcoords=True, export_normals=True, export_materials="EXPORT",
                              export_image_format="NONE", export_cameras=False, export_lights=False)
    plan = shell.plan()
    plan["fixtures"] = {"%s#%d" % (f[0], i): [f[1], f[3], f[2], f[4], f[5]] for i, f in enumerate(core.FOOTPRINTS)}
    plan["doorSwings"] = []
    plan["lights"], plan["sunDir"] = lights.LAMPS, lights.SUN
    plan["lightmaps"] = {g: res[ob.name[3]] for g, ob, _ in targets}
    # per part that opens, in the viewer's axes (metres, y up): hinge point, turn about y (radians), slide
    yup = lambda v: [v[0], v[2], -v[1]]
    plan["moves"] = [[*yup(pivot), math.atan2(d[1][0], d[0][0]), *yup(d.translation if abs(d[1][0]) < 1e-6 else (0, 0, 0)), start]
                     for d, start, pivot in ((m[1] @ m[0].inverted(), m[2], m[3]) for m in core.MOVES)]
    plan["materials"] = {m.name: dict(key=m.name.split(".")[0], rgb=list(m["rgb"]), plank=m["plank"]) for m in core.MATS.values()}
    plan["materials"].update(assets.export(out))
    plan["model"] = "model.glb"
    plan["windows"] = [k for k in plan["openings"] if k not in plan["passable"]]
    plan["mirrors"] = mirrors
    # Units differ tenfold in how much daylight and lamp light they hold (window size, number of fixtures), so the
    # viewer's two gains are set per unit to bring the light on the unit's contents to the level unit 487 was tuned at.
    def mean(which):
        v = [x for x in level[which] if x[0] != "A"] or level[which]   # group A includes the sunlit outside faces
        return sum(m * n for _, m, n in v) / max(1, sum(n for _, _, n in v))
    day, lamp = mean("day"), mean("lamp")
    if kits:
        from . import oasis
        plan["oasis"] = dict(lumens=oasis.LUMENS, lux=math.pi * lights.LM_PER_W, kits=kits, lamps=lights.OASIS, mean=[mean("oasis" + k) for k in kits])
    plan["tune"] = dict(dayGain=min(12.0, max(1.5, 0.43 / day)) if day else 3.0, lampGain=min(1.5, max(0.15, 0.19 / lamp)) if lamp else 0.55)
    plan.update(meta or {})
    json.dump(plan, open(os.path.join(out, "plan.json"), "w"))
    print("[bake] wrote", out)


def img_name(group, which):
    return "lm_%s_%s.exr" % (group, which)

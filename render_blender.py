"""Runs INSIDE Blender (its bundled Python has bpy and numpy only), launched by render.py:

    blender -b -P render_blender.py -- out/render_work/scene.json [R-01 R-03 ...]

Builds the plant from the scene file render.py wrote (layout.py geometry on the lidar ground), renders
each view and writes the pixel position of every label anchor. It draws; it computes no design numbers.
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
SCENE = Path(args[0])
S = json.loads(SCENE.read_text())
ONLY = set(args[1:])
RAW = SCENE.parent / "raw"
RAW.mkdir(exist_ok=True)


def material(name, rgb, rough=0.6, metal=0.0, alpha=1.0, coat=0.0, spec=0.5):
    m = bpy.data.materials.new(name)
    if not m.node_tree:
        m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*rgb, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["Alpha"].default_value = alpha
    p.inputs["Coat Weight"].default_value = coat
    p.inputs["Specular IOR Level"].default_value = spec
    return m


def mesh_object(name, verts, faces, mat, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(verts).tolist(), [], np.asarray(faces).tolist())
    if smooth:
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def boxes(items):
    """items: (x_min, y_min, z_min, size_x, size_y, size_z) -> vertices, faces of all boxes in one mesh."""
    v, f = [], []
    for x, y, z, sx, sy, sz in items:
        k = len(v)
        v += [(x + dx * sx, y + dy * sy, z + dz * sz) for dz in (0, 1) for dy in (0, 1) for dx in (0, 1)]
        f += [(k, k + 2, k + 3, k + 1), (k + 4, k + 5, k + 7, k + 6), (k, k + 1, k + 5, k + 4),
              (k + 2, k + 6, k + 7, k + 3), (k, k + 4, k + 6, k + 2), (k + 1, k + 3, k + 7, k + 5)]
    return v, f


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = {k: material(k, **v) for k, v in S["materials"].items()}

    # Terrain: lidar grid (decimated) with the painted site texture (field, roads, pads) as its colour.
    t = S["terrain"]
    z = np.load(SCENE.parent / t["npy"])
    nr, nc = z.shape
    X, Y = np.meshgrid(t["x0"] + t["step"] * np.arange(nc), t["y0"] - t["step"] * np.arange(nr))
    idx = np.arange(nr * nc).reshape(nr, nc)
    quads = np.c_[idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()]
    ground_mat = bpy.data.materials.new("ground")
    if not ground_mat.node_tree:
        ground_mat.use_nodes = True
    nt = ground_mat.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(SCENE.parent / t["texture"]))
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.95
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    ob = mesh_object("terrain", np.c_[X.ravel(), Y.ravel(), z.ravel()], quads, ground_mat, smooth=True)
    xmin, xmax, ymin, ymax = t["tex_extent"]
    uv = np.c_[(X.ravel() - xmin) / (xmax - xmin), (Y.ravel() - ymin) / (ymax - ymin)]
    ob.data.uv_layers.new().data.foreach_set("uv", uv[quads.ravel()].ravel().astype(np.float32))

    # One shared tracker mesh (modules rotate) and one shared pile + tube mesh (follows the slope only).
    m = S["module"]
    pitch_y = m["w"] + m["gap"]
    y0 = -S["tracker_len"] / 2
    mods = []
    for k in range(m["per_tracker"]):
        y = y0 + k * pitch_y + (m["motor_gap"] if k >= m["per_tracker"] // 2 else 0)
        mods.append((-m["l"] / 2, y, 0.08, m["l"], m["w"], 0.04))
    rack = bpy.data.meshes.new("rack")
    v, f = boxes(mods)
    rack.from_pydata(v, [], f)
    rack.materials.append(mats["module"])
    h = S["hub_m"]
    py = np.linspace(y0 + 2, -y0 - 2, S["piles"])
    v, f = boxes([(-0.07, y0, -0.07, 0.14, S["tracker_len"], 0.14)] +
                 [(-0.08, y - 0.08, -h - 0.6, 0.16, 0.16, h + 0.6) for y in py])
    pile = bpy.data.meshes.new("pile")
    pile.from_pydata(v, [], f)
    pile.materials.append(mats["steel"])
    racks = []
    for x, y, zc, slope in S["trackers"]:
        for me, lst in ((rack, racks), (pile, None)):
            o = bpy.data.objects.new(me.name, me)
            o.location = (x, y, zc + h)
            o.rotation_mode = "YXZ"                       # roll about the tube (Y) first, then the N-S slope (X)
            o.rotation_euler = (math.atan(slope), 0, 0)
            bpy.context.scene.collection.objects.link(o)
            if lst is not None:
                lst.append(o)
    n_mod = len(rack.polygons) // 6 * len(racks)
    assert len(racks) == S["expect"]["trackers"], f"{len(racks)} trackers instanced, {S['expect']['trackers']} sized"
    assert n_mod == S["expect"]["modules"], f"{n_mod} modules instanced, {S['expect']['modules']} sized"
    print(f"CHECK trackers {len(racks)} = sized, modules {n_mod:,} = sized")

    a, za = 6000, S["apron_z"]
    mesh_object("apron", [(-a, -a, za), (a, -a, za), (a, a, za), (-a, a, za)], [(0, 1, 2, 3)], mats["field"])
    for name, items in S["boxes"].items():                # equipment, grouped by material
        mesh_object(name, *boxes(items), mats[S["box_material"][name]])
    for name, ring in S["fences"].items():                # fence as a see-through ribbon following the ground
        pts = np.array(ring)
        n = len(pts)
        v = np.r_[pts, pts + [0, 0, S["fence_h"]]]
        f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        mesh_object(name, v, f, mats["fence"])

    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.angle = math.radians(0.53)
    bpy.context.scene.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.clip_end = 6000
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    world = bpy.data.worlds.new("sky")
    if not world.node_tree:
        world.use_nodes = True
    sky = world.node_tree.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = False
    world.node_tree.links.new(sky.outputs["Color"], world.node_tree.nodes["Background"].inputs["Color"])
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = S["sky_strength"]
    bpy.context.scene.world = world

    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == "OPTIX"
    sc.cycles.device = "GPU" if any(d.use for d in prefs.devices) else "CPU"
    print("DEVICE", sc.cycles.device, [d.name for d in prefs.devices if d.use])
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.image_settings.file_format = "PNG"
    return racks, sun, cam, sky


def render(view, racks, sun, cam, sky):
    sc = bpy.context.scene
    el, az = math.radians(view["sun_el"]), math.radians(view["sun_az"])
    s = Vector((math.cos(el) * math.sin(az), math.cos(el) * math.cos(az), math.sin(el)))  # x east, y north
    sun.rotation_euler = (-s).to_track_quat("-Z", "Y").to_euler()
    sun.data.energy = S["sun_strength"]
    sky.sun_elevation, sky.sun_rotation = el, math.pi / 2 - az
    for o in racks:
        o.rotation_euler[1] = math.radians(view["rot_y"])
    bpy.context.view_layer.update()
    facing = min((o.matrix_world.to_3x3() @ Vector((0, 0, 1))).dot(s) for o in racks)
    assert facing > 0, f"{view['id']}: a panel faces away from the sun (rotation sign error)"

    c = view["cam"]
    cam.data.type = "ORTHO" if c.get("ortho") else "PERSP"
    if c.get("ortho"):
        cam.data.ortho_scale = c["ortho"]
    else:
        cam.data.lens = c["lens"]
    cam.location = c["loc"]
    if c.get("ortho"):
        cam.rotation_euler = (0, 0, 0)                    # straight down, grid north up
    else:
        cam.rotation_euler = (Vector(c["target"]) - Vector(c["loc"])).to_track_quat("-Z", "Y").to_euler()
    sc.render.resolution_x, sc.render.resolution_y = view["res"]
    sc.cycles.samples = view["samples"]
    sc.render.filepath = str(RAW / f"{view['id']}.png")
    bpy.ops.render.render(write_still=True)

    w, h = view["res"]
    px = []
    for a in view["anchors"]:
        u, v, d = world_to_camera_view(sc, cam, Vector(a))
        px.append([u * w, (1 - v) * h, d])
    (RAW / f"{view['id']}.json").write_text(json.dumps(dict(anchors=px, res=view["res"])))
    print(f"RENDERED {view['id']} {w}x{h}, min panel-sun cosine {facing:.2f}")


racks, sun, cam, sky = build()
for view in S["views"]:
    if not ONLY or view["id"] in ONLY or view["id"].split("_")[0] in ONLY:
        render(view, racks, sun, cam, sky)

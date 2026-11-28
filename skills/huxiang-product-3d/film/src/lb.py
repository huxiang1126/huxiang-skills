"""最后一张图纸 · 共用工具：Cycles(Metal) 设置、节点小工具、灯、相机、导入 Leica。
单位：米，z 向上。全片不用任何照片贴图或 HDRI：光来自程序灯箱，材质来自节点。"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, "assets")
OUT = os.path.join(ROOT, "out")


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    pos, opts = [], {}
    i = 0
    while i < len(argv):
        if argv[i].startswith("--"):
            if i + 1 < len(argv) and not argv[i + 1].startswith("--"):
                opts[argv[i][2:]] = argv[i + 1]
                i += 2
            else:
                opts[argv[i][2:]] = True
                i += 1
        else:
            pos.append(argv[i])
            i += 1
    return opts, pos


def setup(opts, samples=96, res="1920x1080"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    cp = bpy.context.preferences.addons["cycles"].preferences
    cp.compute_device_type = "METAL"
    cp.get_devices()
    for d in cp.devices:
        d.use = d.type == "METAL"
    sc.render.engine = "CYCLES"
    sc.cycles.device = "GPU"
    sc.cycles.samples = int(opts.get("samples", samples))
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = float(opts.get("adaptive", 0.02))
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 8
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 5
    sc.cycles.transmission_bounces = 8
    sc.cycles.transparent_max_bounces = 16
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.cycles.blur_glossy = 0.6
    sc.cycles.sample_clamp_indirect = 8.0
    sc.render.use_persistent_data = True
    rx, ry = map(int, str(opts.get("res", res)).split("x"))
    sc.render.resolution_x, sc.render.resolution_y = rx, ry
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_depth = "16" if opts.get("deep") else "8"
    sc.render.fps = 24
    sc.view_settings.view_transform = opts.get("vt", "AgX")
    try:
        sc.view_settings.look = opts.get("look", "AgX - Medium High Contrast")
    except TypeError:
        pass
    sc.view_settings.exposure = float(opts.get("exposure", 0.0))
    if not sc.world:
        sc.world = bpy.data.worlds.new("World")
    return sc


# ------------------------------------------------------------------ nodes
def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.clear()
    out = N.new("ShaderNodeOutputMaterial")
    return m, N, L, out


def node(N, kind, **props):
    n = N.new(kind)
    for k, v in props.items():
        setattr(n, k, v)
    return n


def setin(n, **vals):
    for k, v in vals.items():
        key = k.replace("_", " ")
        s = n.inputs[key] if key in n.inputs else n.inputs[k]
        s.default_value = v


def principled(name, color, rough=0.5, metal=0.0, **extra):
    m, N, L, out = new_mat(name)
    b = N.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    for k, v in extra.items():
        b.inputs[k].default_value = v
    L.new(b.outputs[0], out.inputs[0])
    return m


def emissive(name, color, strength):
    m, N, L, out = new_mat(name)
    e = N.new("ShaderNodeEmission")
    e.inputs[0].default_value = (*color, 1)
    e.inputs[1].default_value = strength
    L.new(e.outputs[0], out.inputs[0])
    return m


# ------------------------------------------------------------------ objects
def link(o, coll=None):
    (coll or bpy.context.scene.collection).objects.link(o)
    return o


def plane(name, size_x, size_y, loc=(0, 0, 0), rot=(0, 0, 0), mat=None):
    me = bpy.data.meshes.new(name)
    hx, hy = size_x / 2, size_y / 2
    me.from_pydata([(-hx, -hy, 0), (hx, -hy, 0), (hx, hy, 0), (-hx, hy, 0)], [], [(0, 1, 2, 3)])
    me.uv_layers.new(name="UVMap")
    for i, uv in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        me.uv_layers[0].data[i].uv = uv
    o = bpy.data.objects.new(name, me)
    o.location, o.rotation_euler = loc, rot
    if mat:
        me.materials.append(mat)
    return link(o)


def aim(o, target, roll=0.0):
    d = Vector(target) - o.location
    o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    if roll:
        o.rotation_euler.rotate_axis("Z", roll)


def softbox(name, loc, target, sx, sy, watts, color=(1, 1, 1), spread=math.pi, visible=True):
    """面光源（灯箱）。visible=False 时镜头看不见它，但铬面上仍有它的倒影。"""
    L = bpy.data.lights.new(name, "AREA")
    L.shape = "RECTANGLE"
    L.size, L.size_y = sx, sy
    L.energy = watts
    L.color = color
    L.spread = spread
    o = link(bpy.data.objects.new(name, L))
    o.location = loc
    aim(o, target)
    o.visible_camera = visible
    return o


def camera(name, loc, target, lens=50, fstop=None, focus=None, sensor=36.0):
    c = bpy.data.cameras.new(name)
    c.lens = lens
    c.sensor_width = sensor
    c.clip_start, c.clip_end = 0.002, 500
    o = link(bpy.data.objects.new(name, c))
    o.location = loc
    aim(o, target)
    if fstop:
        c.dof.use_dof = True
        c.dof.aperture_fstop = fstop
        c.dof.focus_distance = focus if focus else (Vector(target) - Vector(loc)).length
    bpy.context.scene.camera = o
    return o


def world_gradient(top=(0.02, 0.02, 0.022), horizon=(0.05, 0.05, 0.055), strength=1.0):
    w = bpy.context.scene.world
    w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    N.clear()
    out = N.new("ShaderNodeOutputWorld")
    bg = N.new("ShaderNodeBackground")
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Generated"], sep.inputs[0])
    r = N.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].position = 0.0
    r.color_ramp.elements[0].color = (*horizon, 1)
    r.color_ramp.elements[1].position = 0.6
    r.color_ramp.elements[1].color = (*top, 1)
    ab = N.new("ShaderNodeMath")
    ab.operation = "ABSOLUTE"
    L.new(sep.outputs[2], ab.inputs[0])
    L.new(ab.outputs[0], r.inputs[0])
    L.new(r.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = strength
    L.new(bg.outputs[0], out.inputs[0])


# ------------------------------------------------------------------ leica
def import_leica():
    """导入 CC0 的 Leica M3（willitblender.dev，脚本生成）。返回网格对象列表；实物尺寸，镜头朝 -y，底面 z=0。"""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ASSETS, "leica_m3.glb"))
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    # 拍平层级：把世界矩阵烘进对象自身，方便逐件做动画
    mats = {o: o.matrix_world.copy() for o in meshes}
    for o in meshes:
        o.parent = None
        o.matrix_world = mats[o]
    for o in new:
        if o.type != "MESH":
            bpy.data.objects.remove(o, do_unlink=True)
    return meshes


def bounds(objs):
    lo = Vector((1e9,) * 3)
    hi = Vector((-1e9,) * 3)
    for o in objs:
        for c in o.bound_box:
            p = o.matrix_world @ Vector(c)
            for i in range(3):
                lo[i] = min(lo[i], p[i])
                hi[i] = max(hi[i], p[i])
    return lo, hi


def render(path):
    sc = bpy.context.scene
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)

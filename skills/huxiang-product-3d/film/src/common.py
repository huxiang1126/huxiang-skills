"""全片共用：时间轴、缓动、文字（躺在纸上的字）、铅笔线、纸与桌、逐帧渲染循环。"""
import json
import math
import os
import random

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

import lb

FPS = 24
ACTS = {"a1": (0.0, 24.0), "a2": (24.0, 44.0), "a3": (44.0, 62.0), "a4": (62.0, 75.0), "a5": (75.0, 87.0)}

SONGTI = "/System/Library/Fonts/Supplemental/Songti.ttc"
DIN = "/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf"
COURIER = "/System/Library/Fonts/Supplemental/Courier New Bold.ttf"
FUTURA = "/System/Library/Fonts/Supplemental/Futura.ttc"
DIDOT = "/System/Library/Fonts/Supplemental/Didot.ttc"

INK = (0.012, 0.013, 0.018)
GRAPHITE = (0.045, 0.047, 0.055)
VERMILION = (0.62, 0.035, 0.012)
PAPER_1954 = (0.80, 0.74, 0.60)

_fonts = {}


def font(path):
    if path not in _fonts:
        _fonts[path] = bpy.data.fonts.load(path)
    return _fonts[path]


def F(t):
    """秒 → 帧号（全片绝对帧）。"""
    return int(round(t * FPS))


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def smoother(x):
    x = clamp(x)
    return x * x * x * (x * (6 * x - 15) + 10)


def ease_out(x, p=3):
    x = clamp(x)
    return 1 - (1 - x) ** p


def ease_in(x, p=3):
    return clamp(x) ** p


def seg(t, a, b):
    return clamp((t - a) / (b - a)) if b != a else float(t >= a)


def lerp(a, b, k):
    return a + (b - a) * k


def vlerp(a, b, k):
    return Vector(a).lerp(Vector(b), k)


# ------------------------------------------------------------------ materials
def ink_mat(name, color=INK, rough=0.45, sheen=0.0):
    m, N, L, out = lb.new_mat(name)
    b = N.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = sheen
    if not sheen:
        # 平躺的字在掠射角下会像镜子一样反出亮的天/灯，墨就发灰：纯哑光
        b.inputs["Roughness"].default_value = 1.0
        b.inputs["Specular IOR Level"].default_value = 0.0
    L.new(b.outputs[0], out.inputs[0])
    return m


def paper_mat(name, color=PAPER_1954, fibre=1.0, rough=0.82, mottling=0.05):
    """纸：程序纤维 + 轻微云斑 + 细凹凸。物体坐标，单位米。"""
    m, N, L, out = lb.new_mat(name)
    tc = N.new("ShaderNodeTexCoord")
    b = N.new("ShaderNodeBsdfPrincipled")
    b.inputs["Roughness"].default_value = rough
    # 云斑：大尺度明度起伏
    n1 = lb.node(N, "ShaderNodeTexNoise")
    lb.setin(n1, Scale=9.0, Detail=5.0, Roughness=0.6)
    L.new(tc.outputs["Object"], n1.inputs["Vector"])
    # 纤维：两个方向拉长的细噪声
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (2600, 180, 1)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    n2 = lb.node(N, "ShaderNodeTexNoise")
    lb.setin(n2, Scale=1.0, Detail=3.0, Roughness=0.7)
    L.new(mp.outputs[0], n2.inputs["Vector"])
    mp2 = N.new("ShaderNodeMapping")
    mp2.inputs["Scale"].default_value = (240, 3100, 1)
    mp2.inputs["Rotation"].default_value = (0, 0, 0.5)
    L.new(tc.outputs["Object"], mp2.inputs["Vector"])
    n3 = lb.node(N, "ShaderNodeTexNoise")
    lb.setin(n3, Scale=1.0, Detail=3.0, Roughness=0.7)
    L.new(mp2.outputs[0], n3.inputs["Vector"])
    n4 = lb.node(N, "ShaderNodeTexNoise")
    lb.setin(n4, Scale=5200.0, Detail=2.0, Roughness=0.5)
    L.new(tc.outputs["Object"], n4.inputs["Vector"])
    add = lb.node(N, "ShaderNodeMath", operation="ADD")
    L.new(n2.outputs["Fac"], add.inputs[0])
    L.new(n3.outputs["Fac"], add.inputs[1])
    add2 = lb.node(N, "ShaderNodeMath", operation="ADD")
    L.new(add.outputs[0], add2.inputs[0])
    L.new(n4.outputs["Fac"], add2.inputs[1])
    # 颜色 = 底色 * (1 ± 云斑 ± 纤维)
    k1 = lb.node(N, "ShaderNodeMapRange")
    lb.setin(k1, From_Min=0.25, From_Max=0.75, To_Min=1 - mottling, To_Max=1 + mottling)
    L.new(n1.outputs["Fac"], k1.inputs["Value"])
    k2 = lb.node(N, "ShaderNodeMapRange")
    lb.setin(k2, From_Min=0.9, From_Max=2.1, To_Min=1 - 0.035 * fibre, To_Max=1 + 0.035 * fibre)
    L.new(add2.outputs[0], k2.inputs["Value"])
    mul = lb.node(N, "ShaderNodeMath", operation="MULTIPLY")
    L.new(k1.outputs[0], mul.inputs[0])
    L.new(k2.outputs[0], mul.inputs[1])
    col = lb.node(N, "ShaderNodeVectorMath", operation="SCALE")
    col.inputs[0].default_value = color
    L.new(mul.outputs[0], col.inputs["Scale"])
    L.new(col.outputs[0], b.inputs["Base Color"])
    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22 * fibre
    bump.inputs["Distance"].default_value = 0.00006
    L.new(add2.outputs[0], bump.inputs["Height"])
    L.new(bump.outputs[0], b.inputs["Normal"])
    L.new(b.outputs[0], out.inputs[0])
    return m


def table_mat(name="table", color=(0.022, 0.034, 0.03)):
    m, N, L, out = lb.new_mat(name)
    tc = N.new("ShaderNodeTexCoord")
    b = N.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (*color, 1)
    n = lb.node(N, "ShaderNodeTexNoise")
    lb.setin(n, Scale=40.0, Detail=6.0, Roughness=0.65)
    L.new(tc.outputs["Object"], n.inputs["Vector"])
    r = lb.node(N, "ShaderNodeMapRange")
    lb.setin(r, From_Min=0.3, From_Max=0.7, To_Min=0.36, To_Max=0.56)
    L.new(n.outputs["Fac"], r.inputs["Value"])
    L.new(r.outputs[0], b.inputs["Roughness"])
    n2 = lb.node(N, "ShaderNodeTexNoise")
    lb.setin(n2, Scale=3000.0, Detail=2.0)
    L.new(tc.outputs["Object"], n2.inputs["Vector"])
    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.0001
    L.new(n2.outputs["Fac"], bump.inputs["Height"])
    L.new(bump.outputs[0], b.inputs["Normal"])
    L.new(b.outputs[0], out.inputs[0])
    return m


def sheet(name, x0, x1, y0, y1, mat, z=0.0, thick=0.00022):
    """一张有厚度的纸：顶面在 z。"""
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = x0 if v.co.x < 0 else x1
        v.co.y = y0 if v.co.y < 0 else y1
        v.co.z = z - thick if v.co.z < 0 else z
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    return lb.link(bpy.data.objects.new(name, me))


# ------------------------------------------------------------------ pencil lines
def stroke(name, pts, width, mat, z=0.00004, closed=False, res=1):
    """纸上的一笔：贴着纸的细管。bevel_factor_end 可做“画出来”。pts 是 (x, y) 列表。"""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = width / 2
    cu.bevel_resolution = res
    cu.use_fill_caps = True
    sp = cu.splines.new("POLY")
    P = list(pts) + ([pts[0]] if closed else [])
    sp.points.add(len(P) - 1)
    for p, q in zip(sp.points, P):
        p.co = (q[0], q[1], z, 1)
    cu.materials.append(mat)
    o = lb.link(bpy.data.objects.new(name, cu))
    return o


def draw_on(o, f0, f1, ease="LINEAR"):
    """让一笔在 f0..f1 之间画出来。"""
    cu = o.data
    cu.bevel_factor_end = 0.0
    cu.keyframe_insert("bevel_factor_end", frame=f0)
    cu.bevel_factor_end = 1.0
    cu.keyframe_insert("bevel_factor_end", frame=max(f1, f0 + 1))
    o.hide_render = True
    o.keyframe_insert("hide_render", frame=f0 - 1)
    o.hide_render = False
    o.keyframe_insert("hide_render", frame=f0)
    set_interp(cu, ease)


def fcurves_of(idblock):
    ad = idblock.animation_data
    if not ad or not ad.action:
        return []
    act = ad.action
    try:
        return list(act.fcurves)
    except Exception:
        pass
    out = []
    for layer in act.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                out.extend(bag.fcurves)
    return out


def set_interp(idblock, mode="LINEAR"):
    for fc in fcurves_of(idblock):
        for k in fc.keyframe_points:
            k.interpolation = mode


def polyline_length(pts, closed=False):
    P = list(pts) + ([pts[0]] if closed else [])
    return sum(math.dist(P[i], P[i + 1]) for i in range(len(P) - 1))


# ------------------------------------------------------------------ text lying on paper
def text_obj(name, body, fnt, size, loc, rot_z=0.0, mat=None, align="LEFT", spacing=1.0, z=0.00005, extrude=0.0):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.font = font(fnt)
    cu.size = size
    cu.align_x = align
    cu.space_character = spacing
    cu.extrude = extrude
    cu.resolution_u = 6
    if mat:
        cu.materials.append(mat)
    o = lb.link(bpy.data.objects.new(name, cu))
    o.location = (loc[0], loc[1], z)
    o.rotation_euler = (0, 0, rot_z)
    return o


def appear(o, f):
    o.hide_render = True
    o.keyframe_insert("hide_render", frame=f - 1)
    o.hide_render = False
    o.keyframe_insert("hide_render", frame=f)


def vanish(o, f):
    o.hide_render = False
    o.keyframe_insert("hide_render", frame=f - 1)
    o.hide_render = True
    o.keyframe_insert("hide_render", frame=f)


def cjk_line(name, body, size, loc, mat, f0, per=2, rot_z=0.0, fnt=SONGTI, track=1.06, z=0.00005, events=None, tag="type"):
    """中文一行，一字一个对象，逐字落到纸上（per = 每字间隔帧数）。全角字宽 = size*track。返回 (对象列表, 末帧)。"""
    objs = []
    x = 0.0
    f = f0
    c, s = math.cos(rot_z), math.sin(rot_z)
    for i, ch in enumerate(body):
        adv = size * track
        if ch in "，。、：；！？":
            adv = size * track * 0.62
        elif ch == " ":
            x += size * 0.5
            continue
        elif ch.isascii():
            adv = size * (0.56 if ch.isdigit() else 0.6)
        o = text_obj(f"{name}_{i}", ch, fnt, size, (loc[0] + x * c, loc[1] + x * s), rot_z, mat, z=z)
        appear(o, f)
        if events is not None:
            events.append(dict(t=f / FPS, kind=tag, ch=ch))
        objs.append(o)
        x += adv
        f += per
    return objs, f


def cjk_width(body, size, track=1.06):
    w = 0.0
    for ch in body:
        if ch in "，。、：；！？":
            w += size * track * 0.62
        elif ch == " ":
            w += size * 0.5
        elif ch.isascii():
            w += size * (0.56 if ch.isdigit() else 0.6)
        else:
            w += size * track
    return w


# ------------------------------------------------------------------ camera rig evaluated per frame, baked to keys
def look_quat(loc, target, roll=0.0, up=(0, 0, 1)):
    d = (Vector(target) - Vector(loc)).normalized()
    upv = Vector(up)
    r = d.cross(upv)
    if r.length < 1e-6:
        r = Vector((1, 0, 0))
    r.normalize()
    u = r.cross(d).normalized()
    M = Matrix((r, u, -d)).transposed()
    q = M.to_quaternion()
    if roll:
        q = q @ Quaternion((0, 0, 1), roll)
    return q


def bake_camera(cam, fn, f0, f1):
    """fn(t) -> dict(loc, target, lens, [roll, up, fstop, focus])；逐帧烘成关键帧（线性），运动模糊才有效。"""
    cam.rotation_mode = "QUATERNION"
    prev = None
    for f in range(f0, f1 + 1):
        s = fn(f / FPS)
        q = look_quat(s["loc"], s["target"], s.get("roll", 0.0), s.get("up", (0, 0, 1)))
        if prev is not None and prev.dot(q) < 0:
            q.negate()
        prev = q.copy()
        cam.location = s["loc"]
        cam.rotation_quaternion = q
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_quaternion", frame=f)
        cam.data.lens = s["lens"]
        cam.data.keyframe_insert("lens", frame=f)
        if "fstop" in s:
            cam.data.dof.use_dof = True
            cam.data.dof.aperture_fstop = s["fstop"]
            cam.data.dof.keyframe_insert("aperture_fstop", frame=f)
            fd = s.get("focus")
            if fd is None:
                fd = (Vector(s["target"]) - Vector(s["loc"])).length
            cam.data.dof.focus_distance = fd
            cam.data.dof.keyframe_insert("focus_distance", frame=f)
    set_interp(cam, "LINEAR")
    set_interp(cam.data, "LINEAR")


def new_camera(name):
    c = bpy.data.cameras.new(name)
    c.sensor_width = 36.0
    c.clip_start, c.clip_end = 0.003, 2000
    o = lb.link(bpy.data.objects.new(name, c))
    return o


# ------------------------------------------------------------------ render loop
def render_range(act, f0, f1, per_frame=None, opts=None, cam_for=None):
    """逐帧渲染到 out/frames/<act>/f_XXXXX.png；已有的帧跳过（可续渲）；0 字节坏帧先删。
    opts: --stills 1.5,3.2（秒，绝对时间）只出这些时刻到 out/stills；--step N 抽帧预览。"""
    import time
    sc = bpy.context.scene
    opts = opts or {}
    if opts.get("dry"):
        print("DRY RUN: scene built, events dumped, nothing rendered")
        return
    if opts.get("stills"):
        frames = [F(float(x)) for x in str(opts["stills"]).split(",")]
        outdir = os.path.join(lb.OUT, "stills")
        tag = opts.get("tag", act)
        namer = lambda f: os.path.join(outdir, f"{tag}_{f / FPS:06.2f}.png")
    else:
        step = int(opts.get("step", 1))
        a = F(float(opts["from"])) if "from" in opts else f0
        b = F(float(opts["to"])) if "to" in opts else f1
        frames = list(range(a, b + 1, step))
        outdir = os.path.join(lb.OUT, opts.get("dir", "frames"), act)
        namer = lambda f: os.path.join(outdir, f"f_{f:05d}.png")
    os.makedirs(outdir, exist_ok=True)
    t00 = time.time()
    done = 0
    for f in frames:
        path = namer(f)
        if os.path.exists(path) and os.path.getsize(path) > 0 and not opts.get("stills"):
            continue
        sc.frame_set(f)
        if cam_for:
            sc.camera = cam_for(f)
        if per_frame:
            per_frame(f)
        t0 = time.time()
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        done += 1
        print(f"FRAME {act} {f} {time.time() - t0:.1f}s  avg {(time.time() - t00) / done:.1f}s", flush=True)


def dump_events(act, events):
    os.makedirs(lb.OUT, exist_ok=True)
    p = os.path.join(lb.OUT, f"events_{act}.json")
    json.dump(sorted(events, key=lambda e: e["t"]), open(p, "w"), ensure_ascii=False, indent=0)

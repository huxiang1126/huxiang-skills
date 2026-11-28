"""pk — 用代码做产品的三维模型（Blender Python）。

思路学自 willitblender.dev 上公开的生成脚本：把一件产品拆成几种做法——拉伸的、车出来的、方块圆柱、
绕圈排的、字——每种做法一个函数，剩下的是量尺寸、填坐标。这里在它上面加了五样：
  1. 材质全部用节点算（没有一张图）：缎面金属、抛光金属、太阳纹、珐琅、皮、镀膜玻璃、表镜、夜光。
  2. 每个零件有名字、有工序（STAGE），能直接拿去做“自己装起来”的片子。
  3. 一套摄影棚灯（studio），按物体大小自动缩放。
  4. 多角度预览拼成一张图（preview），做完自己看。
  5. 体检（check）：尺寸、落地、面数、没材质的、重名的。

单位：米。z 向上。正面朝 -Y。毫米用 mm(138)。
用法：blender -b --factory-startup -P kit/examples/watch.py -- --preview
"""
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

PARTS = []                 # dict(name, obj, stage)
STAGE = ["body"]           # 当前工序：K.STAGE[0] = "dial"
_mats = {}
_names = {}


def mm(x):
    return x / 1000.0


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opts, i = {}, 0
    while i < len(argv):
        if argv[i].startswith("--"):
            if i + 1 < len(argv) and not argv[i + 1].startswith("--"):
                opts[argv[i][2:]] = argv[i + 1]
                i += 2
            else:
                opts[argv[i][2:]] = True
                i += 1
        else:
            i += 1
    return opts


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    PARTS.clear(); _mats.clear(); _names.clear()
    if not bpy.context.scene.world:
        bpy.context.scene.world = bpy.data.worlds.new("World")


# ------------------------------------------------------------------ materials（全部程序化）
def _new(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    return m, N, L, N.get("Principled BSDF")


def _set(b, **kw):
    for k, v in kw.items():
        key = k.replace("_", " ")
        if key in b.inputs:
            b.inputs[key].default_value = v


def _cached(fn):
    def wrap(name, *a, **k):
        if name not in _mats:
            _mats[name] = fn(name, *a, **k)
        return _mats[name]
    return wrap


@_cached
def satin_metal(name, color=(0.78, 0.79, 0.80), rough=0.26):
    """缎面金属：粗糙度在很窄的范围里随噪声浮动，表面一层极细的起伏，高光边缘才是毛的。"""
    m, N, L, b = _new(name)
    _set(b, Base_Color=(*color, 1), Metallic=1.0)
    tc = N.new("ShaderNodeTexCoord")
    n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 260.0; n.inputs["Detail"].default_value = 3.0
    L.new(tc.outputs["Object"], n.inputs["Vector"])
    r = N.new("ShaderNodeMapRange")
    r.inputs["From Min"].default_value = 0.3; r.inputs["From Max"].default_value = 0.7
    r.inputs["To Min"].default_value = rough - 0.01; r.inputs["To Max"].default_value = rough + 0.01
    L.new(n.outputs["Fac"], r.inputs["Value"]); L.new(r.outputs[0], b.inputs["Roughness"])
    n2 = N.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 9000.0; n2.inputs["Detail"].default_value = 1.0
    L.new(tc.outputs["Object"], n2.inputs["Vector"])
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.035; bump.inputs["Distance"].default_value = 0.00002
    L.new(n2.outputs["Fac"], bump.inputs["Height"]); L.new(bump.outputs[0], b.inputs["Normal"])
    return m


@_cached
def polished_metal(name, color=(0.84, 0.85, 0.86), rough=0.10):
    m, N, L, b = _new(name)
    _set(b, Base_Color=(*color, 1), Metallic=1.0, Roughness=rough)
    return m


@_cached
def sunburst(name, color=(0.02, 0.06, 0.16), rough=0.34):
    """太阳纹表盘：各向异性金属，切线绕物体的 Z 轴转，所以高光是从圆心放射出去的两道扇形。"""
    m, N, L, b = _new(name)
    _set(b, Base_Color=(*color, 1), Metallic=1.0, Roughness=rough, Anisotropic=0.85)
    t = N.new("ShaderNodeTangent"); t.direction_type = "RADIAL"; t.axis = "Z"
    if "Tangent" in b.inputs:
        L.new(t.outputs[0], b.inputs["Tangent"])
    return m


@_cached
def enamel(name, color=(0.012, 0.013, 0.016), rough=0.32, coat=0.0):
    m, N, L, b = _new(name)
    _set(b, Base_Color=(*color, 1), Metallic=0.0, Roughness=rough, Coat_Weight=coat, Coat_Roughness=0.04)
    return m


@_cached
def matte(name, color=(0.9, 0.9, 0.88)):
    m, N, L, b = _new(name)
    _set(b, Base_Color=(*color, 1), Metallic=0.0, Roughness=1.0, Specular_IOR_Level=0.0)
    return m


@_cached
def leather(name, color=(0.010, 0.010, 0.011), grain=1500.0, rough=0.64, depth=0.00012):
    """皮 / 硫化蒙皮：细胞纹理做颗粒凹凸。grain 越大颗粒越细。"""
    m, N, L, b = _new(name)
    _set(b, Base_Color=(*color, 1), Roughness=rough, Specular_IOR_Level=0.22)
    tc = N.new("ShaderNodeTexCoord")
    v = N.new("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = grain
    L.new(tc.outputs["Object"], v.inputs["Vector"])
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.55; bump.inputs["Distance"].default_value = depth; bump.invert = True
    L.new(v.outputs["Distance"], bump.inputs["Height"]); L.new(bump.outputs[0], b.inputs["Normal"])
    return m


@_cached
def coated_glass(name, film_nm=380.0, ior=1.7):
    """镜头镀膜：深色高折射率玻璃 + 薄膜干涉。380 nm 偏绿，300 nm 偏紫，0 = 不镀膜。"""
    m, N, L, b = _new(name)
    _set(b, Base_Color=(0.004, 0.005, 0.008, 1), Metallic=0.0, Roughness=0.03, IOR=ior,
         Thin_Film_Thickness=film_nm, Thin_Film_IOR=1.38, Coat_Weight=0.6, Coat_Roughness=0.02)
    return m


@_cached
def crystal(name, ior=1.52, tint=(1, 1, 1)):
    """透明的表镜 / 罩子。阴影光线直接穿过去，不然关了焦散之后底下的东西是黑的。"""
    m, N, L, b = _new(name)
    _set(b, Base_Color=(*tint, 1), Roughness=0.0, IOR=ior, Transmission_Weight=1.0)
    out = N.get("Material Output")
    tr = N.new("ShaderNodeBsdfTransparent")
    lp = N.new("ShaderNodeLightPath")
    mix = N.new("ShaderNodeMixShader")
    L.new(lp.outputs["Is Shadow Ray"], mix.inputs[0]); L.new(b.outputs[0], mix.inputs[1]); L.new(tr.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs["Surface"])
    return m


@_cached
def lume(name, color=(0.80, 0.88, 0.74), glow=0.0):
    m, N, L, b = _new(name)
    _set(b, Base_Color=(*color, 1), Roughness=0.7, Emission_Color=(*color, 1), Emission_Strength=glow)
    return m


# ------------------------------------------------------------------ plumbing
def _uniq(name):
    n = _names.get(name, 0)
    _names[name] = n + 1
    return name if n == 0 else f"{name}.{n:03d}"


def _obj(name, mesh_or_curve):
    o = bpy.data.objects.new(_uniq(name), mesh_or_curve)
    bpy.context.scene.collection.objects.link(o)
    PARTS.append(dict(name=o.name, obj=o, stage=STAGE[0]))
    return o


def _bevel(o, w, seg=3):
    """真的金属件没有绝对锋利的棱。倒角加权重法线，棱边才接得住一道高光。"""
    if not w:
        return o
    dims = [d for d in o.dimensions if d > 1e-7]
    lim = min(dims) * 0.38 if dims else w
    mod = o.modifiers.new("edge", "BEVEL")
    mod.width = min(w, lim); mod.segments = seg; mod.limit_method = "ANGLE"; mod.angle_limit = math.radians(40)
    o.modifiers.new("normals", "WEIGHTED_NORMAL")
    return o


def _mesh(name, verts, faces, mat, smooth=False, sharp=40.0):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    for p in me.polygons:
        p.use_smooth = smooth
    if smooth and hasattr(me, "set_sharp_from_angle"):
        me.set_sharp_from_angle(angle=math.radians(sharp))
    if mat:
        me.materials.append(mat)
    o = _obj(name, me)
    bpy.context.view_layer.update()
    return o


AXES = {
    "Z": Matrix.Identity(3),
    "Y": Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0))),      # 局部 Z → 世界 +Y
    "-Y": Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0))),     # 局部 Z → 世界 -Y（朝镜头）
    "X": Matrix(((0, 0, 1), (0, 1, 0), (-1, 0, 0))),      # 局部 Z → 世界 +X
    "-X": Matrix(((0, 0, -1), (0, 1, 0), (1, 0, 0))),
}


def _place(o, center, axis="Z"):
    o.matrix_world = Matrix.Translation(Vector(center)) @ AXES[axis].to_4x4()
    bpy.context.view_layer.update()
    return o


# ------------------------------------------------------------------ 五种做法
def box(name, center, size, mat, bevel=0.0003, rot=(0, 0, 0)):
    """方块。size = (x, y, z)。"""
    hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
    vs = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz), (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    fs = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    o = _mesh(name, vs, fs, mat)
    o.location = center
    o.rotation_euler = rot
    bpy.context.view_layer.update()
    return _bevel(o, bevel)


def cyl(name, center, r, h, mat, axis="Z", verts=96, bevel=0.00015, r2=None):
    """圆柱（r2 给了就是圆台）。center 是中心。"""
    r2 = r if r2 is None else r2
    vs, fs = [], []
    for z, rr in ((-h / 2, r), (h / 2, r2)):
        for i in range(verts):
            a = 2 * math.pi * i / verts
            vs.append((rr * math.cos(a), rr * math.sin(a), z))
    fs.append(tuple(reversed(range(verts))))
    fs.append(tuple(range(verts, 2 * verts)))
    fs += [(i, (i + 1) % verts, (i + 1) % verts + verts, i + verts) for i in range(verts)]
    o = _mesh(name, vs, fs, mat, smooth=True)
    _place(o, center, axis)
    return _bevel(o, bevel, 2)


def rounded_rect(w, d, r, n=12):
    """圆角矩形的一圈点（逆时针）。"""
    pts = []
    for x, y, a in ((w / 2 - r, d / 2 - r, 0), (-w / 2 + r, d / 2 - r, 90), (-w / 2 + r, -d / 2 + r, 180), (w / 2 - r, -d / 2 + r, 270)):
        for j in range(n + 1):
            t = math.radians(a + j * 90 / n)
            pts.append((x + r * math.cos(t), y + r * math.sin(t)))
    return pts


def slab(name, outline, a0, a1, mat, axis="Z", center=(0, 0, 0), bevel=0.00035, smooth=True):
    """拉伸：一圈二维轮廓（逆时针）沿 axis 从 a0 拉到 a1。机身、表耳、指针、表带都是它。
    axis="Z" 时轮廓在 (x, y)；"X" 时轮廓在 (y, z)；"-Y"/"Y" 时轮廓在 (x, z)。"""
    n = len(outline)
    vs = [(x, y, z) for z in (a0, a1) for x, y in outline]
    fs = [tuple(reversed(range(n))), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    o = _mesh(name, vs, fs, mat, smooth=smooth)
    if axis == "Z":
        M = Matrix.Identity(3)
    elif axis == "X":                       # 局部 (x, y, z) → 世界 (z, x, y)
        M = Matrix(((0, 0, 1), (1, 0, 0), (0, 1, 0)))
    else:                                   # "Y"：局部 (x, y, z) → 世界 (x, z, y) 取反保持右手系
        M = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))
    o.matrix_world = Matrix.Translation(Vector(center)) @ M.to_4x4()
    bpy.context.view_layer.update()
    return _bevel(o, bevel)


def lathe(name, profile, mat, center=(0, 0, 0), axis="Z", segments=128, knurl=0.0, every=4, bevel=0.0):
    """车削：一条闭合的截面折线 [(沿轴的位置, 半径), ...] 绕 axis 转一圈。镜头的环、表壳、旋钮都是它。
    knurl > 0：转圈时每 every 格里把一半往外推 knurl，就是防滑纹 / 币纹。"""
    vs, fs = [], []
    P = len(profile)
    for h, r in profile:
        for i in range(segments):
            a = 2 * math.pi * i / segments
            rr = r + (knurl if (knurl and (i % every) < every // 2) else 0.0)
            vs.append((rr * math.cos(a), rr * math.sin(a), h))
    for j in range(P):
        k = (j + 1) % P
        for i in range(segments):
            fs.append((j * segments + i, k * segments + i, k * segments + (i + 1) % segments, j * segments + (i + 1) % segments))
    o = _mesh(name, vs, fs, mat, smooth=not knurl, sharp=30.0)
    # 面朝外：按体积的正负决定要不要翻
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data); bm.free()
    _place(o, center, axis)
    return _bevel(o, bevel, 2)


def arc(c_h, c_r, radius, a0, a1, n=12):
    """截面里的一段圆弧（给 lathe 的 profile 用）：圆心 (h, r)，角度从 a0 到 a1（度，0 = 沿半径向外，90 = 沿轴向上）。"""
    return [(c_h + radius * math.sin(math.radians(lerp(a0, a1, i / n))), c_r + radius * math.cos(math.radians(lerp(a0, a1, i / n)))) for i in range(n + 1)]


def lerp(a, b, k):
    return a + (b - a) * k


def radial(n, fn, start=0.0, sweep=360.0):
    """绕圈排：fn(i, 角度弧度)。角度从 12 点方向（+Y）起，顺时针。"""
    out = []
    for i in range(n):
        a = math.radians(start + sweep * i / n)
        out.append(fn(i, a))
    return out


def clock(r, a, z=0.0, c=(0, 0, 0)):
    """表盘坐标：12 点方向是 +Y，顺时针。"""
    return (c[0] + r * math.sin(a), c[1] + r * math.cos(a), c[2] + z)


def knurl_bars(name, center, r, h, n, mat, bar=(0.00045, 0.0005), axis="Z"):
    """滚花：n 根小方条绕一圈，每根是独立的零件。"""
    Mx = AXES[axis]
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        p = Vector(center) + Mx @ Vector((r * math.cos(a), r * math.sin(a), 0))
        o = box(name, p, (bar[0], bar[1], h), mat, 0.00008)
        o.rotation_euler = (Mx @ Matrix.Rotation(a, 3, "Z")).to_euler()
        out.append(o)
    bpy.context.view_layer.update()
    return out


def text(name, body, loc, size, mat, right=(1, 0, 0), up=(0, 0, 1), depth=0.000008, font=None, align="CENTER", spacing=1.0):
    """字：真的字体做成的几何体。right / up 是字的右方向和上方向，法线 = right × up。
    默认立在正面（朝 -Y）。平躺在顶面：right=(1,0,0), up=(0,1,0)。"""
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body; cu.size = size; cu.align_x = align; cu.align_y = "CENTER"; cu.extrude = depth; cu.resolution_u = 6
    cu.space_character = spacing
    if font:
        cu.font = bpy.data.fonts.load(font, check_existing=True)
    if mat:
        cu.materials.append(mat)
    o = _obj(name, cu)
    R, U = Vector(right).normalized(), Vector(up).normalized()
    Nn = R.cross(U)
    o.matrix_world = Matrix.Translation(Vector(loc)) @ Matrix((R, U, Nn)).transposed().to_4x4()
    return o


def text_ring(name, body, center, r, a0, a1, size, mat, z=0.0, outward=True, **kw):
    """一个字一个字摆在平面的圆弧上（表圈数字、镜头前圈铭文）。角度：12 点起顺时针，度。
    outward=True 字头朝外；False 字头朝圆心。"""
    out = []
    n = len(body)
    for i, ch in enumerate(body):
        if ch == " ":
            continue
        a = math.radians(lerp(a0, a1, i / max(1, n - 1)))
        rad = Vector((math.sin(a), math.cos(a), 0))
        tan = Vector((math.cos(a), -math.sin(a), 0))
        p = Vector(center) + rad * r + Vector((0, 0, z))
        out.append(text(f"{name} {ch}", ch, p, size, mat, right=tan if outward else -tan, up=rad if outward else -rad, **kw))
    return out


def text_band(name, body, center, r, a, h, size, mat, axis="-Y", **kw):
    """字贴在圆柱面上、朝外（镜筒上的光圈数字）。a 是绕轴的角度（度），h 是沿轴的位置。"""
    Mx = AXES[axis]
    a = math.radians(a)
    nrm = Mx @ Vector((math.sin(a), math.cos(a), 0))
    tan = Mx @ Vector((math.cos(a), -math.sin(a), 0))
    upv = nrm.cross(tan)
    p = Vector(center) + nrm * r + (Mx @ Vector((0, 0, h)))
    return text(name, body, p, size, mat, right=tan, up=upv, **kw)


def chaikin(path, closed=False, n=3):
    """把折线的角削圆（每次把每条边的 1/4 和 3/4 处连起来）。"""
    P = [Vector(p) for p in path]
    for _ in range(n):
        Q = []
        m = len(P)
        for i in range(m if closed else m - 1):
            a, b = P[i], P[(i + 1) % m]
            Q += [a.lerp(b, 0.25), a.lerp(b, 0.75)]
        if not closed:
            Q = [P[0]] + Q + [P[-1]]
        P = Q
    return P


def tube(name, path, r, mat, closed=False, res=8, round_corners=3):
    """沿一条三维折线走的管子（表扣、提手、线）。拐角自动削圆。"""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = res; cu.use_fill_caps = True
    P = chaikin(path, closed, round_corners) if round_corners else [Vector(p) for p in path]
    sp = cu.splines.new("POLY")
    sp.points.add(len(P) - 1)
    for p, q in zip(sp.points, P):
        p.co = (q.x, q.y, q.z, 1)
    sp.use_cyclic_u = closed
    if mat:
        cu.materials.append(mat)
    o = _obj(name, cu)
    bpy.context.view_layer.update()
    return o


def screw(name, loc, r, mat, slot_mat, axis="Z"):
    """一字螺丝：一个圆柱加一道槽。"""
    Mx = AXES[axis]
    cyl(name, loc, r, 0.0005, mat, axis, 32)
    p = Vector(loc) + Mx @ Vector((0, 0, 0.00027))
    o = box(name + " slot", p, (r * 1.5, 0.00022, 0.00008), slot_mat, 0.00005)
    o.rotation_euler = Mx.to_euler()
    return o


# ------------------------------------------------------------------ 体检
def bounds(objs=None):
    """包围盒按求值后的真实顶点算（曲线、字体的 bound_box 在没求值前是 ±1 的默认值，不能信）。"""
    import numpy as np
    lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    for p in (objs or [q["obj"] for q in PARTS]):
        e = p.evaluated_get(dg)
        try:
            me = e.to_mesh()
        except Exception:
            continue
        n = len(me.vertices)
        if n:
            co = np.empty(n * 3, dtype=np.float32)
            me.vertices.foreach_get("co", co)
            co = co.reshape(n, 3)
            M = np.array(e.matrix_world)
            w = co @ M[:3, :3].T + M[:3, 3]
            lo = np.minimum(lo, w.min(0)); hi = np.maximum(hi, w.max(0))
        e.to_mesh_clear()
    return Vector(lo), Vector(hi)


def ground():
    """整体落到 z = 0 上。"""
    lo, _ = bounds()
    for p in PARTS:
        if p["obj"].parent is None:
            p["obj"].location.z -= lo.z
    bpy.context.view_layer.update()


def check(expect_mm=None, tol=0.08):
    """做完自己体检：零件数、三角面、尺寸、有没有悬空、没材质的、重名的。expect_mm = (宽, 深, 高)。"""
    dg = bpy.context.evaluated_depsgraph_get()
    tris, nomat, empty = 0, [], []
    for p in PARTS:
        o = p["obj"]
        try:
            me = o.evaluated_get(dg).to_mesh()
            me.calc_loop_triangles()
            tris += len(me.loop_triangles)
            o.evaluated_get(dg).to_mesh_clear()
        except Exception:
            pass
        if not [m for m in o.data.materials if m]:
            nomat.append(o.name)
        if tuple(round(v, 6) for v in o.bound_box[0]) == (-1, -1, -1) and tuple(round(v, 6) for v in o.bound_box[6]) == (1, 1, 1):
            empty.append(o.name)
    lo, hi = bounds()
    size = [(hi[i] - lo[i]) * 1000 for i in range(3)]
    stages = {}
    for p in PARTS:
        stages[p["stage"]] = stages.get(p["stage"], 0) + 1
    rep = dict(parts=len(PARTS), triangles=tris, size_mm=[round(s, 1) for s in size], lowest_z_mm=round(lo.z * 1000, 3),
               no_material=nomat, stages=stages)
    problems = []
    if abs(lo.z) > 1e-5:
        problems.append(f"没落地：最低点 z = {lo.z * 1000:.2f} mm（调用 ground()）")
    if nomat:
        problems.append(f"{len(nomat)} 个零件没有材质")
    if empty:
        problems.append(f"空零件（没生成出几何）：{empty}")
    if expect_mm:
        for nm, got, want in zip("宽深高", size, expect_mm):
            if want and abs(got - want) / want > tol:
                problems.append(f"{nm} {got:.1f} mm，应为 {want} mm")
    rep["problems"] = problems
    print("CHECK", json.dumps(rep, ensure_ascii=False))
    return rep


# ------------------------------------------------------------------ 摄影棚 + 预览
def render_setup(samples=48, res=(1280, 800), cpu=False):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    try:
        if cpu:
            raise RuntimeError("cpu")
        cp = bpy.context.preferences.addons["cycles"].preferences
        avail = {it.identifier for it in cp.bl_rna.properties["compute_device_type"].enum_items}
        backend = next((b for b in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI") if b in avail), "NONE")
        cp.compute_device_type = backend
        cp.get_devices()
        ok = False
        for d in cp.devices:
            d.use = backend != "NONE" and d.type == backend
            ok = ok or d.use
        sc.cycles.device = "GPU" if ok else "CPU"
    except Exception:
        sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.03
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    return sc


def _softbox(name, loc, target, sx, sy, watts, color, spread=math.pi):
    L = bpy.data.lights.new(name, "AREA")
    L.shape = "RECTANGLE"; L.size, L.size_y = sx, sy; L.energy = watts; L.color = color; L.spread = spread
    o = bpy.data.objects.new(name, L)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False                      # 镜头看不见灯箱，但金属上有它的倒影
    return o


def studio(paper=(0.40, 0.39, 0.36), power=0.85):
    """摄影棚：左后暖主光、头顶冷光、右前窄补光、正面反光卡，一张纸当台面。按物体大小缩放。返回 (中心, 尺度)。"""
    lo, hi = bounds()
    c = (lo + hi) / 2
    S = max(hi - lo)
    k = S / 0.14                                   # 这套灯是给 14 cm 的相机配的
    ctr = Vector((c.x, c.y, lo.z + (hi.z - lo.z) * 0.5))
    e = power * k * k * 0.17
    _softbox("key", ctr + Vector((-0.95, 0.62, 0.38)) * k, ctr, 0.34 * k, 0.24 * k, 185 * e, (1.0, 0.82, 0.60), math.radians(110))
    _softbox("top", ctr + Vector((0.12, -0.15, 1.12)) * k, ctr, 1.3 * k, 1.0 * k, 17 * e, (0.86, 0.93, 1.0), math.radians(120))
    _softbox("fill", ctr + Vector((0.75, -0.95, 0.32)) * k, ctr, 0.16 * k, 0.9 * k, 16 * e, (1.0, 0.97, 0.94))
    _softbox("card", ctr + Vector((-0.35, -1.1, 0.22)) * k, ctr, 0.7 * k, 0.3 * k, 9 * e, (1.0, 1.0, 1.0))
    me = bpy.data.meshes.new("paper")
    h = 40 * S
    me.from_pydata([(-h, -h, 0), (h, -h, 0), (h, h, 0), (-h, h, 0)], [], [(0, 1, 2, 3)])
    g = bpy.data.objects.new("paper", me)
    bpy.context.scene.collection.objects.link(g)
    g.location = (c.x, c.y, lo.z - 1e-5)
    pm, N, L, b = _new("paper")
    _set(b, Base_Color=(*paper, 1), Roughness=0.85)
    me.materials.append(pm)
    w = bpy.context.scene.world
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.01, 0.01, 0.012, 1)
    return ctr, S


VIEWS = {            # 方位角（度，-90 = 正前方）、仰角、距离（× 尺度）、焦距
    "hero": (-112, 30, 3.3, 85),
    "front": (-90, 4, 3.6, 100),
    "side": (0, 4, 3.6, 100),
    "back": (90, 12, 3.6, 100),
    "top": (-90, 89, 3.4, 100),
    "low": (-62, 12, 2.8, 70),
}


def shoot(path, view="hero", ctr=None, S=None, fstop=11.0, target=None, dist=None, lens=None):
    az, el, d, ln = VIEWS[view] if isinstance(view, str) else view
    cam = bpy.data.cameras.new("cam")
    cam.lens = lens or ln; cam.sensor_width = 36.0; cam.clip_start = 0.002; cam.clip_end = 500
    o = bpy.data.objects.new("cam", cam)
    bpy.context.scene.collection.objects.link(o)
    t = Vector(target) if target else Vector(ctr)
    dd = (dist or d) * S
    a, e = math.radians(az), math.radians(el)
    o.location = t + Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))) * dd
    up = "Y" if el < 85 else "Y"
    o.rotation_euler = (t - o.location).to_track_quat("-Z", up).to_euler()
    cam.dof.use_dof = True; cam.dof.aperture_fstop = fstop; cam.dof.focus_distance = dd
    sc = bpy.context.scene
    sc.camera = o
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(o, do_unlink=True)
    return path


def preview(outdir, name, views=("hero", "front", "side", "top", "low"), closeups=(), samples=40, res=(960, 600), cpu=False):
    """多角度各渲一张，再拼成一张图：做完自己从每个方向看一遍。closeups = [(名字, 目标点, 距离倍数), ...]"""
    import numpy as np
    os.makedirs(outdir, exist_ok=True)
    render_setup(samples, res, cpu)
    ctr, S = studio()
    paths = []
    for v in views:
        paths.append(shoot(os.path.join(outdir, f"{name}_{v}.png"), v, ctr, S))
    for cn, tgt, dist in closeups:
        paths.append(shoot(os.path.join(outdir, f"{name}_{cn}.png"), (-105, 28, dist, 100), ctr, S, fstop=32.0, target=tgt))
    cols = 3
    rows = (len(paths) + cols - 1) // cols
    W, H = res
    sheet = np.zeros((rows * H, cols * W, 4), dtype=np.float32)
    sheet[..., 3] = 1.0
    for i, p in enumerate(paths):
        im = bpy.data.images.load(p)
        px = np.array(im.pixels[:], dtype=np.float32).reshape(H, W, 4)
        r, c = i // cols, i % cols
        sheet[(rows - 1 - r) * H:(rows - r) * H, c * W:(c + 1) * W] = px
        bpy.data.images.remove(im)
    out = bpy.data.images.new("sheet", cols * W, rows * H, alpha=False)
    out.pixels[:] = sheet.ravel()
    out.filepath_raw = os.path.join(outdir, f"{name}_sheet.png")
    out.file_format = "PNG"
    out.save()
    print("PREVIEW", out.filepath_raw)
    return out.filepath_raw


# ------------------------------------------------------------------ 交付
def export_glb(path):
    """导出 GLB：倒角等修改器在导出时应用，字体变成网格，一个零件一个节点。"""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for p in PARTS:
        p["obj"].select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True, export_yup=True)
    print("GLB", path, round(os.path.getsize(path) / 1e6, 2), "MB")


def dump_parts(path):
    """零件清单：名字、工序、包围盒。做装配动画、算三视图线稿时用。"""
    out = []
    for p in PARTS:
        lo, hi = bounds([p["obj"]])
        out.append(dict(name=p["name"], stage=p["stage"], lo=[round(x, 6) for x in lo], hi=[round(x, 6) for x in hi]))
    json.dump(out, open(path, "w"), ensure_ascii=False, indent=0)
    return out

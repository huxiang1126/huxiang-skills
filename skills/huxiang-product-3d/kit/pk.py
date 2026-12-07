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


def painted_resin(name, color, rough=0.40):
    """上了漆的树脂（人偶、摆件）：半哑光，一层很薄的清漆，不透光，不是金属。"""
    m, N, L, b = _new(name)
    _set(b, Base_Color=(*color, 1), Metallic=0.0, Roughness=rough, Coat_Weight=0.2, Coat_Roughness=0.3)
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


# ------------------------------------------------------------------ 人偶、摆件用的三样造法
def flat(o):
    """切面风格：关掉平滑，每个面一个法线（低多边形人偶）。"""
    if o.type == "MESH":
        for p in o.data.polygons:
            p.use_smooth = False
        o.data.update()
    return o


def _fix_normals(o):
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data); bm.free(); o.data.update()
    return o


def loft(name, sections, mat, cap=True, smooth=False):
    """放样：一串截面（每个截面是一圈三维点，点数相同、方向一致），首尾相接蒙成封闭形体。四肢、躯干、袖子、裤腿。"""
    n = len(sections[0])
    verts = [tuple(v) for sec in sections for v in sec]
    faces = []
    for i in range(len(sections) - 1):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            faces.append((a, b, b + n, a + n))
    if cap:
        faces.append(tuple(range(n))[::-1])
        faces.append(tuple(range((len(sections) - 1) * n, len(sections) * n)))
    o = _mesh(name, verts, faces, mat, smooth=smooth)
    return _fix_normals(o)


def ring(center, rx, ry, n=8, axis="Z", rot=0.0, p=2.0):
    """放样用的一圈点：中心、两个半径、点数；axis 是这圈点的法线方向（Z = 水平一圈，X = 竖着一圈）。p > 2 是圆角方（下巴、手掌、鞋头）。"""
    cx, cy, cz = center
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n + rot
        ca, sa = math.cos(a), math.sin(a)
        u = rx * math.copysign(abs(ca) ** (2.0 / p), ca)
        v = ry * math.copysign(abs(sa) ** (2.0 / p), sa)
        pts.append((cx + u, cy + v, cz) if axis == "Z" else (cx, cy + u, cz + v) if axis == "X" else (cx + u, cy, cz + v))
    return pts


def blob(name, center, scale, mat, sub=1, jitter=0.0, seed=0, smooth=False):
    """低细分的球（一到两级），按 scale 缩放、加固定种子的少量扰动。头、鼻子、发团、手、鞋头。"""
    import bmesh
    import random
    rr = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    verts = []
    for v in bm.verts:
        j = 1.0 + rr.uniform(-jitter, jitter)
        verts.append((center[0] + v.co.x * scale[0] * j, center[1] + v.co.y * scale[1] * j, center[2] + v.co.z * scale[2] * j))
    faces = [tuple(vv.index for vv in f.verts) for f in bm.faces]
    bm.free()
    return _mesh(name, verts, faces, mat, smooth=smooth)


def mirror(o, name):
    """按 x = 0 镜像复制一个零件（左右手臂、腿、鞋、眼镜腿），法线翻回朝外，记进同一道工序。"""
    me = o.data.copy()
    for v in me.vertices:
        v.co.x = -v.co.x
    me.flip_normals()
    c = _obj(name, me)
    mw = o.matrix_world.copy()
    mw[0][3] = -mw[0][3]
    c.matrix_world = mw
    for m in o.modifiers:
        if m.type == "BEVEL":
            _bevel(c, m.width, m.segments)
    bpy.context.view_layer.update()
    return c


# ------------------------------------------------------------------ 先做顺，再切面
def _bake(o):
    """把修改器的结果烤进网格（确定的，每次跑出来一样）。"""
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    old = o.data
    o.modifiers.clear()
    o.data = me
    if old.users == 0:
        bpy.data.meshes.remove(old)
    bpy.context.view_layer.update()
    return o


def facet(o, ratio=0.3, subdiv=1):
    """切面：先做一级表面细分（形体变顺），再用 Decimate 塌陷减到 ratio，最后平直着色。参考图那种“圆润的形被减了面”。"""
    if subdiv:
        m = o.modifiers.new("smooth", "SUBSURF"); m.levels = subdiv; m.render_levels = subdiv
    d = o.modifiers.new("facet", "DECIMATE"); d.decimate_type = "COLLAPSE"; d.ratio = ratio; d.use_collapse_triangulate = True
    _bake(o)
    return flat(o)


def _drop(o):
    for i, p in enumerate(PARTS):
        if p["obj"] is o:
            PARTS.pop(i)
            break
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        (bpy.data.meshes if isinstance(me, bpy.types.Mesh) else bpy.data.curves).remove(me)


def union(o, others):
    """布尔并集：把 others 并进 o（躯干 + 两只袖子合成一个形体，肩线才顺）。others 用完删掉。"""
    for x in others:
        m = o.modifiers.new("u", "BOOLEAN"); m.operation = "UNION"; m.solver = "EXACT"; m.object = x
        _bake(o)
        _drop(x)
    return o


def cut(o, cutter):
    """布尔差集：从 o 上挖掉 cutter（西装前下摆的圆弧开口）。cutter 用完删掉。"""
    m = o.modifiers.new("c", "BOOLEAN"); m.operation = "DIFFERENCE"; m.solver = "EXACT"; m.object = cutter
    _bake(o)
    _drop(cutter)
    return o


def ortho(outdir, name, views=(("front", -90), ("side", 0), ("back", 90)), height=None, res=(600, 800), samples=48, key=3.6, amb=0.35):
    """正交三视图（透明底，方便抠剪影做对照）：前上方一盏柔光 + 浅灰环境光，像参考图那样的摄影棚。返回图片路径。"""
    from mathutils import Vector
    os.makedirs(outdir, exist_ok=True)
    render_setup(samples, res)
    sc = bpy.context.scene
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Standard"          # 和网页里看 GLB 的颜色一致，方便对照取色
    sc.view_settings.look = "None"
    w = sc.world or bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes.get("Background"); bg.inputs[0].default_value = (0.78, 0.78, 0.80, 1); bg.inputs[1].default_value = amb
    lo_, hi_ = bounds()
    H = height or (hi_[2] - lo_[2])
    cz = (lo_[2] + hi_[2]) / 2
    paths = []
    for vn, az in views:
        cam = bpy.data.cameras.new("ortho"); cam.type = "ORTHO"; cam.ortho_scale = H * 1.12
        o = bpy.data.objects.new("ortho", cam); sc.collection.objects.link(o)
        a = math.radians(az)
        o.location = (math.cos(a) * H * 4, math.sin(a) * H * 4, cz)
        o.rotation_euler = (Vector((0, 0, cz)) - Vector(o.location)).to_track_quat("-Z", "Y").to_euler()
        ld = bpy.data.lights.new("key", "AREA"); ld.energy = key * (H / 0.18) ** 2; ld.size = H * 0.9
        lo = bpy.data.objects.new("key", ld); sc.collection.objects.link(lo)
        lo.location = (math.cos(a) * H * 1.3, math.sin(a) * H * 1.3, cz + H * 2.6)
        lo.rotation_euler = (Vector((0, 0, cz)) - Vector(lo.location)).to_track_quat("-Z", "Y").to_euler()
        sc.camera = o
        p = os.path.join(outdir, f"{name}_ortho_{vn}.png")
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(o, do_unlink=True); bpy.data.objects.remove(lo, do_unlink=True)
        paths.append(p)
    sc.render.film_transparent = False
    print("ORTHO", paths)
    return paths


# ------------------------------------------------------------------ 房间、家具、游戏场景用
@_cached
def pbr(name, color, rough=0.6, metal=0.0, emission=None, strength=0.0, alpha=1.0, image=None):
    """导出 glTF 后还在的材质：只有颜色（或一张代码算出来的贴图）、粗糙度、金属度、自发光、透明度，不接任何噪声节点。"""
    m, N, L, b = _new(name)
    _set(b, Base_Color=(*color, 1), Metallic=metal, Roughness=rough)
    if emission:
        _set(b, Emission_Color=(*emission, 1), Emission_Strength=strength)
    if alpha < 1.0:
        _set(b, Alpha=alpha)
        if hasattr(m, "surface_render_method"):
            m.surface_render_method = "BLENDED"
        else:
            m.blend_method = "BLEND"
    if image:
        t = N.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(image, check_existing=True)
        t.interpolation = "Closest" if image.endswith("_px.png") else "Linear"
        L.new(t.outputs["Color"], b.inputs["Base Color"])
    return m


def _merge_boxes(name, boxes, mat):
    """一串方块 [(中心, 尺寸), ...] 合成一个网格对象（墙、书架这类）。"""
    vs, fs = [], []
    for (cx, cy, cz), (sx, sy, sz) in boxes:
        hx, hy, hz = sx / 2, sy / 2, sz / 2
        k = len(vs)
        vs += [(cx - hx, cy - hy, cz - hz), (cx + hx, cy - hy, cz - hz), (cx + hx, cy + hy, cz - hz), (cx - hx, cy + hy, cz - hz),
               (cx - hx, cy - hy, cz + hz), (cx + hx, cy - hy, cz + hz), (cx + hx, cy + hy, cz + hz), (cx - hx, cy + hy, cz + hz)]
        fs += [tuple(k + i for i in f) for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
    return _mesh(name, vs, fs, mat)


def wall(name, p0, p1, t, h, mat, holes=(), z0=0.0):
    """有厚度的墙：中线从 p0 到 p1（平面坐标），厚 t、高 h。holes = [(离 p0 的距离, 洞宽, 洞底, 洞顶), ...] 开门洞、窗洞。"""
    (x0, y0), (x1, y1) = p0, p1
    L_ = math.hypot(x1 - x0, y1 - y0)
    cuts = sorted(holes)
    boxes, s = [], 0.0
    for a, w, b0, b1 in cuts:
        if a > s:
            boxes.append(((s + a) / 2, a - s, z0, z0 + h))
        if b0 > 0:
            boxes.append((a + w / 2, w, z0, z0 + b0))
        if b1 < h:
            boxes.append((a + w / 2, w, z0 + b1, z0 + h))
        s = a + w
    if s < L_:
        boxes.append(((s + L_) / 2, L_ - s, z0, z0 + h))
    o = _merge_boxes(name, [((c, 0, (zb + zt) / 2), (w, t, zt - zb)) for c, w, zb, zt in boxes], mat)
    o.matrix_world = Matrix.Translation((x0, y0, 0)) @ Matrix.Rotation(math.atan2(y1 - y0, x1 - x0), 4, "Z")
    bpy.context.view_layer.update()
    return o


def set_origin(o, where="bottom"):
    """把原点挪到包围盒的底面中心（家具，游戏里好摆放）或几何中心，不改变物体在世界里的位置。"""
    vs = [o.matrix_world @ v.co for v in o.data.vertices]
    lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    c = (lo + hi) / 2
    if where == "bottom":
        c.z = lo.z
    mw = o.matrix_world.copy()
    new = Matrix.Translation(c) @ Matrix.Rotation(mw.to_euler().z, 4, "Z")
    o.data.transform(new.inverted() @ mw)
    o.matrix_world = new
    bpy.context.view_layer.update()
    return o


def join(name, objs, where="bottom"):
    """把几件零件合成一个对象（一件家具一个对象，多种材质都保留），原点放在底面中心。"""
    objs = [o for o in objs if o is not None]
    me = bpy.data.meshes.new(name)
    import bmesh
    bm = bmesh.new()
    mats = []
    dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        tmp = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        tmp.transform(o.matrix_world)
        remap = []
        for m in tmp.materials:
            if m not in mats:
                mats.append(m)
            remap.append(mats.index(m))
        for p in tmp.polygons:
            p.material_index = remap[p.material_index] if remap else 0
        bm.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)
    bm.to_mesh(me); bm.free()
    for m in mats:
        me.materials.append(m)
    for o in objs:
        _drop(o)
    o = _obj(name, me)
    return set_origin(o, where) if where else o


def door(name, hinge, width, height, thick, mat, facing=0.0, swing=1, handle_mat=None, open_deg=0.0):
    """门：门板是单独的对象，原点就在门轴上（游戏里绕 Z 一转就开）。facing 是门关着时门板从门轴伸出去的方向（度），swing = ±1 开向哪边。"""
    leaf = _merge_boxes(name, [((width / 2, 0, height / 2), (width - 0.01, thick, height - 0.01))], mat)
    if handle_mat:
        hs = []
        for side in (-1, 1):
            hs += [((width - 0.08, side * (thick / 2 + 0.03), 1.0), (0.025, 0.06, 0.025)), ((width - 0.13, side * (thick / 2 + 0.06), 1.0), (0.12, 0.022, 0.022))]
        h = _merge_boxes(name + "_handle", hs, handle_mat)
        me = leaf.data
        import bmesh
        bm = bmesh.new(); bm.from_mesh(me); bm.from_mesh(h.data); bm.to_mesh(me); bm.free()
        me.materials.append(handle_mat)
        for p in me.polygons[6:]:
            p.material_index = 1
        _drop(h)
    leaf.matrix_world = Matrix.Translation((hinge[0], hinge[1], hinge[2] if len(hinge) > 2 else 0.0)) @ Matrix.Rotation(math.radians(facing + swing * open_deg), 4, "Z")
    leaf["hinge_open_sign"] = swing
    bpy.context.view_layer.update()
    return leaf


def bookcase(name, w, d, h, shelves, mat, steps=None):
    """书架（家具，原点在底面中心）：两侧板、背板、顶底和 shelves 层隔板。steps = [每一级的高度, ...] 就是阶梯式（一边高一边低）。"""
    t = 0.02
    if steps:
        n = len(steps); sw = w / n
        bx = [((-w / 2 + sw * (i + 0.5), 0, 0.0), sw, steps[i]) for i in range(n)]
        boxes = []
        for (cx, _, _), ww, hh in bx:
            boxes += [((cx - ww / 2 + t / 2, 0, hh / 2), (t, d, hh)), ((cx + ww / 2 - t / 2, 0, hh / 2), (t, d, hh)), ((cx, d / 2 - t / 2, hh / 2), (ww, t, hh)),
                      ((cx, 0, hh - t / 2), (ww, d, t)), ((cx, 0, t / 2), (ww, d, t))]
            k = max(1, round(hh / 0.36))
            boxes += [((cx, 0, hh * j / k), (ww - 2 * t, d - t, t)) for j in range(1, k)]
    else:
        boxes = [((-w / 2 + t / 2, 0, h / 2), (t, d, h)), ((w / 2 - t / 2, 0, h / 2), (t, d, h)), ((0, d / 2 - t / 2, h / 2), (w, t, h)),
                 ((0, 0, h - t / 2), (w, d, t)), ((0, 0, t / 2), (w, d, t))]
        boxes += [((0, 0, h * j / (shelves + 1)), (w - 2 * t, d - t, t)) for j in range(1, shelves + 1)]
    return _merge_boxes(name, boxes, mat)


def uv_planar(o, size=1.0, axes="XY", local=False, offset=(0.0, 0.0)):
    """平面投影 UV：每 size 米铺一次贴图（地板、地毯、书脊）。size 可以是 (宽, 高)；local=True 按物体自己的坐标投影。"""
    me = o.data
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    uv = me.uv_layers.active.data
    ia, ib = "XYZ".index(axes[0]), "XYZ".index(axes[1])
    su, sv = (size, size) if isinstance(size, (int, float)) else size
    for p in me.polygons:
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            v = v if local else o.matrix_world @ v
            uv[li].uv = ((v[ia] - offset[0]) / su, (v[ib] - offset[1]) / sv)
    return o


def uv_box(o, size=1.0):
    """方盒投影 UV：每个面按它的朝向选投影平面，每 size 米铺一次（墙面）。"""
    me = o.data
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    uv = me.uv_layers.active.data
    R = o.matrix_world.to_3x3()
    for p in me.polygons:
        n = R @ p.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        ia, ib = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[ax]
        for li in p.loop_indices:
            v = o.matrix_world @ me.vertices[me.loops[li].vertex_index].co
            uv[li].uv = (v[ia] / size, v[ib] / size)
    return o


def node(name, parent=None):
    """分组节点（空物体）：导出 GLB 后就是层级里的一个节点，比如 living → living_structure。"""
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    if parent is not None:
        e.parent = parent
    return e


def point_light(name, loc, watts, color=(1.0, 0.78, 0.5), radius=0.05):
    """点光源（导出成 glTF 的 KHR_lights_punctual）。"""
    ld = bpy.data.lights.new(name, "POINT"); ld.energy = watts; ld.color = color; ld.shadow_soft_size = radius
    o = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    return o


def clone(mark, M, tag=None):
    """相同的零件只存一份：把一批零件原样再摆一组到 M（相对它们现在的位置），网格数据共用。
    mark 可以是 PARTS 里的起始下标，也可以是一段 PARTS 记录的列表（原件）。用在重复的吊舱、座椅、路灯上。
    先把倒角烤进网格，两份才真的共用同一份几何。"""
    src = list(PARTS[mark:]) if isinstance(mark, int) else list(mark)
    out = []
    for p in src:
        o = p["obj"]
        if o.type == "MESH" and o.modifiers:
            _bake(o)
        c = bpy.data.objects.new(_uniq(tag + " " + p["name"].split(" ", 2)[-1] if tag else p["name"]), o.data)
        bpy.context.scene.collection.objects.link(c)
        c.matrix_world = M @ o.matrix_world
        PARTS.append(dict(name=c.name, obj=c, stage=p["stage"]))
        out.append(c)
    bpy.context.view_layer.update()
    return out

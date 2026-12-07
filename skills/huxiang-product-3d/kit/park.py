"""乐园的共同风格：同一组粉彩、同一种金、同一种灯泡，和几个造型小工具。
每个游乐设施的脚本开头写 `from park import *`。它会新开一个空场景，所以要放在建任何东西之前。
比例尺：人高 1.7 米，单位米。
"""
import math
import random

import bpy
from mathutils import Matrix, Vector

import pk as K

K.reset()
_opts = K.args()
TAU = 2 * math.pi


def srgb(h):
    """#RRGGBB → 线性色。颜色按看到的样子写，材质里要的是线性值。"""
    h = h.lstrip("#")
    return tuple(((int(h[i:i + 2], 16) / 255.0) ** 2.2) for i in (0, 2, 4))


# ---- 材质：粉彩的漆面、金、镜子、灯
def paint(name, hexc, rough=0.28, coat=0.5):
    return K.enamel(name, srgb(hexc), rough, coat=coat)


CREAM = paint("Cream enamel", "#FFF1DA")
BLUSH = paint("Blush pink enamel", "#F6B4C4")
ROSE = paint("Rose enamel", "#E9708F")
MINT = paint("Mint enamel", "#A9DFCF")
SKY = paint("Sky blue enamel", "#A9CFF2")
LILAC = paint("Lilac enamel", "#C8B2E8")
TEAL = paint("Teal enamel", "#58BDB0")
WHITE = paint("Pearl white enamel", "#FFFBF4", 0.22, 0.7)
PINK = paint("Candy pink canvas", "#FF9DB6", 0.45, 0.1)
DECK = paint("Deck warm cream", "#F3DFC0", 0.38, 0.2)
GOLD = K.polished_metal("Gilded gold", (1.0, 0.74, 0.30), 0.16)
GOLD_SOFT = K.polished_metal("Brushed gold", (1.0, 0.76, 0.34), 0.30)
MIRROR = K.polished_metal("Mirror glass", (0.92, 0.94, 0.96), 0.02)
EYE = K.enamel("Glossy dark eye", (0.01, 0.008, 0.008), 0.08, coat=1.0)
BULB = K.lume("Warm bulb", (1.0, 0.82, 0.52), glow=float(_opts.get("glow", 9.0)))
JEWELS = [K.enamel(n, srgb(h), 0.08, coat=1.0) for n, h in (("Ruby jewel", "#E0245E"), ("Sapphire jewel", "#3F7FE8"), ("Emerald jewel", "#2FBF8A"))]


# ---- 两个小工具：样条取点、沿路径蒙皮
def cr(ctrl, m=4):
    """Catmull-Rom：把几个控制点（任意维）加密成一条顺的曲线。"""
    P = [ctrl[0]] + list(ctrl) + [ctrl[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for j in range(m):
            t = j / m
            out.append(tuple(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3)
                             for a, b, c, d in zip(p0, p1, p2, p3)))
    out.append(tuple(ctrl[-1]))
    return out


def frames(pts, side=(0, 1, 0)):
    side = Vector(side)
    out, prev = [], None
    for i, p in enumerate(pts):
        a = Vector(pts[max(i - 1, 0)][:3]); b = Vector(pts[min(i + 1, len(pts) - 1)][:3])
        t = (b - a).normalized()
        n = t.cross(side)
        if n.length < 1e-4:
            n = prev if prev is not None else t.cross(Vector((0, 0, 1)))
        n.normalize()
        prev = n
        out.append((Vector(p[:3]), n.cross(t).normalized(), n))
    return out


def sweep(name, ctrl, mat, n=14, m=4, side=(0, 1, 0)):
    """沿一条曲线蒙皮。ctrl 每行 (x, y, z, 侧向半径, 面内半径)。马的身体、脖子、腿、尾巴、鬃毛都是它。"""
    pts = cr(ctrl, m)
    rings = []
    for (c, sd, nr), p in zip(frames(pts, side), pts):
        rings.append([tuple(c + sd * (p[3] * math.cos(TAU * k / n)) + nr * (p[4] * math.sin(TAU * k / n))) for k in range(n)])
    return K.loft(name, rings, mat, cap=True, smooth=True)


def loop(name, center, tangent, rs, rn, r, mat, n=20):
    """套在某个截面上的一圈细管（笼头、胸带）。"""
    c = Vector(center)
    t = Vector(tangent).normalized()
    nr = t.cross(Vector((0, 1, 0))).normalized()
    sd = nr.cross(t).normalized()
    pts = [tuple(c + sd * (rs * math.cos(TAU * k / n)) + nr * (rn * math.sin(TAU * k / n))) for k in range(n)]
    return K.tube(name, pts, r, mat, closed=True, res=2, round_corners=0)


def ball(name, c, r, mat, sub=2):
    return K.blob(name, c, (r, r, r), mat, sub=sub, smooth=True)


def place(mark, M):
    """把从 mark 之后新做的零件整体搬到 M（先在原点做好，再转到圆周上）。"""
    for p in K.PARTS[mark:]:
        p["obj"].matrix_world = M @ p["obj"].matrix_world
    bpy.context.view_layer.update()


def polar(r, a, z=0.0):
    return (r * math.cos(a), r * math.sin(a), z)


def at_ring(r, a, z=0.0, scale=1.0, face_out=True):
    """原点处朝 -Y 的东西，搬到半径 r、角度 a 处，仍然朝外。"""
    return Matrix.Rotation(a + math.pi / 2, 4, "Z") @ Matrix.Translation((0, -r, z)) @ Matrix.Scale(scale, 4)


def strut(name, p0, p1, r, mat, square=False, verts=10):
    """两点之间的一根杆（圆管或方梁）：支架、辐条、拉杆。"""
    a, b = Vector(p0), Vector(p1)
    d = b - a
    if square:
        o = K.box(name, (0, 0, 0), (2 * r, 2 * r, d.length), mat, min(0.012, r * 0.3))
    else:
        o = K.cyl(name, (0, 0, 0), r, d.length, mat, verts=verts, bevel=0)
    o.matrix_world = Matrix.Translation((a + b) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bpy.context.view_layer.update()
    return o


def tent_roof(name, c, r0, r1, z0, z1, n, mats, rib=None, ns=10, na=4, curve=1.32, sag=0.035, rib_r=0.02):
    """一片片布拼起来的篷顶：n 片，颜色按 mats 轮流；rib 给了材质就在片与片之间加一道脊。"""
    def pt(k, a, s=0.0):
        r_ = K.lerp(r0, r1, k) * (1 - s)
        return (c[0] + r_ * math.cos(a), c[1] + r_ * math.sin(a), c[2] + z0 + (z1 - z0) * k ** curve - s * 0.6 * (1 - k) * r0 / 4.4)
    for g in range(n):
        a0, a1 = TAU * g / n, TAU * (g + 1) / n
        vs, fs = [], []
        for i in range(ns + 1):
            for j in range(na + 1):
                u = j / na
                vs.append(pt(i / ns, K.lerp(a0, a1, u), sag * math.sin(math.pi * u) * (1 - i / ns * 0.5)))
        for i in range(ns):
            for j in range(na):
                q = i * (na + 1) + j
                fs.append((q, q + 1, q + na + 2, q + na + 1))
        K._mesh(f"{name} canvas gore", vs, fs, mats[g % len(mats)], smooth=True, sharp=80)
        if rib:
            K.tube(f"{name} gold rib", [pt(i / ns, a0) for i in range(ns + 1)], rib_r, rib, res=2, round_corners=0)


BUTTER = paint("Butter yellow enamel", "#FFE9A8")


def dusk(samples=160, res=(1920, 1200), sky=0.55, key=9000.0, rim=1.6, key_from=(-14, -16, 13), aim=(0, 0, 3), spread=12.0):
    """黄昏的布景（只在出图时用，不进 GLB）：粉到深蓝的天、几粒星星、洒过水的广场、一盏暖主光、一道冷的轮廓光。"""
    sc = K.render_setup(samples, res)
    w = sc.world; w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    N.clear()
    o_ = N.new("ShaderNodeOutputWorld"); bg = N.new("ShaderNodeBackground"); tc = N.new("ShaderNodeTexCoord"); sp = N.new("ShaderNodeSeparateXYZ"); rp = N.new("ShaderNodeValToRGB")
    L.new(tc.outputs["Generated"], sp.inputs[0]); L.new(sp.outputs["Z"], rp.inputs[0])
    e = rp.color_ramp.elements
    e[0].position = 0.0; e[0].color = (*srgb("#F3A7B8"), 1)
    e[1].position = 0.55; e[1].color = (*srgb("#23265E"), 1)
    m_ = e.new(0.16); m_.color = (*srgb("#8C6FC4"), 1)
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 520.0; nz.inputs["Detail"].default_value = 0.0
    L.new(tc.outputs["Generated"], nz.inputs["Vector"])
    st = N.new("ShaderNodeValToRGB"); st.color_ramp.elements[0].position = 0.825; st.color_ramp.elements[1].position = 0.845
    L.new(nz.outputs["Fac"], st.inputs[0])
    hi = N.new("ShaderNodeMapRange"); hi.inputs["From Min"].default_value = 0.16; hi.inputs["From Max"].default_value = 0.45; L.new(sp.outputs["Z"], hi.inputs["Value"])
    mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; L.new(st.outputs[0], mul.inputs[0]); L.new(hi.outputs[0], mul.inputs[1])
    mu2 = N.new("ShaderNodeMath"); mu2.operation = "MULTIPLY"; L.new(mul.outputs[0], mu2.inputs[0]); mu2.inputs[1].default_value = 6.0
    add = N.new("ShaderNodeMixRGB"); add.blend_type = "ADD"; add.inputs[0].default_value = 1.0
    L.new(rp.outputs[0], add.inputs[1]); L.new(mu2.outputs[0], add.inputs[2])
    L.new(add.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = sky; L.new(bg.outputs[0], o_.inputs[0])
    gm, GN, GL, gb = K._new("Wet plaza")
    K._set(gb, Base_Color=(*srgb("#231F3A"), 1), Roughness=0.10, Specular_IOR_Level=0.8)
    me = bpy.data.meshes.new("plaza"); me.from_pydata([(-600, -600, -0.002), (600, -600, -0.002), (600, 600, -0.002), (-600, 600, -0.002)], [], [(0, 1, 2, 3)]); me.materials.append(gm)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("plaza", me))
    K._softbox("dusk key", key_from, aim, spread, spread, key, srgb("#FFD9C2"))
    sun = bpy.data.lights.new("dusk rim", "SUN"); sun.energy = rim; sun.color = srgb("#9FB6FF"); sun.angle = math.radians(3)
    so = bpy.data.objects.new("dusk rim", sun); bpy.context.scene.collection.objects.link(so)
    so.rotation_euler = (Vector(aim) - Vector((15, 12, 9))).to_track_quat("-Z", "Y").to_euler()
    return sc


RASPBERRY = paint("Raspberry canvas", "#D9486E", 0.5, 0.1)
IVORY = paint("Ivory canvas", "#FFF6E6", 0.5, 0.1)


def scallops(name, c, r, z, n, drop, mats, bead=None, thick=0.02):
    """檐下垂的一圈小扇形（木马、飞椅、马戏团的篷檐都有）。"""
    w = TAU * r / n * 0.5
    for i in range(n):
        mk = len(K.PARTS)
        pts = [(-w, 0.0)] + [(-w * math.cos(math.pi * k / 10), -drop * math.sin(math.pi * k / 10)) for k in range(1, 10)] + [(w, 0.0)]
        K.slab(f"{name} scallop", pts, 0.0, thick, mats[i % len(mats)], axis="Y", center=(0, 0, z), bevel=0.003)
        if bead:
            ball(f"{name} scallop drop", (0, -thick / 2, z - drop - 0.03), 0.04 * drop / 0.3, bead, sub=1)
        place(mk, Matrix.Translation((c[0], c[1], 0)) @ at_ring(r, TAU * (i + 0.5) / n))


def bunting(name, p0, p1, n, sag, mats, size=0.34, rope=None):
    """一串三角彩旗：两点之间一根下垂的绳，上面挂 n 面小旗。每种颜色合成一个网格。"""
    a, b = Vector(p0), Vector(p1)
    pts = [a.lerp(b, k / n) - Vector((0, 0, sag * 4 * (k / n) * (1 - k / n))) for k in range(n + 1)]
    if rope:
        K.tube(f"{name} rope", [tuple(p) for p in pts], 0.012, rope, res=1, round_corners=0)
    for ci, m in enumerate(mats):
        vs, fs = [], []
        for k in range(ci, n, len(mats)):
            q0, q1 = pts[k], pts[k + 1]
            mid = (q0 + q1) / 2 - Vector((0, 0, size))
            i0 = len(vs)
            vs += [tuple(q0.lerp(q1, 0.12)), tuple(q0.lerp(q1, 0.88)), tuple(mid)]
            fs += [(i0, i0 + 1, i0 + 2)]
        if vs:
            K._mesh(f"{name} flags", vs, fs, m, smooth=False)


def finish(name, opts, root, rig=None, hero=None):
    """收尾：体检，按开关出黄昏主图、导出 GLB 和动起来要用的数据（rig）。hero = (机位, 目标点, 尺度, 暖光点列表)"""
    import json, os
    K.check()
    out = os.path.join(root, "out", "kit")
    os.makedirs(out, exist_ok=True)
    if rig is not None:
        json.dump(rig, open(os.path.join(out, f"{name}.rig.json"), "w"))
    if opts.get("hero") and hero:
        view, target, S, glows = hero
        sc = dusk(int(opts.get("samples", 96)), tuple(int(v) for v in str(opts.get("res", "1200x900")).split("x")), key=float(opts.get("key", 9000)) * (S / 9) ** 2,
                  key_from=(-1.6 * S, -1.8 * S, 1.5 * S), aim=target, spread=1.3 * S)
        for p, wt in glows:
            K.point_light("glow", p, wt, srgb("#FFCF8A"), 0.25)
        K.shoot(os.path.join(out, f"{name}_hero.png"), view, target, S, fstop=8.0, target=target)
    if opts.get("glb"):
        K.export_glb(os.path.join(out, f"{name}.glb"))

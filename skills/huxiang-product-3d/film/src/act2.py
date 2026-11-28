"""第二幕 · 没有图纸（24–44 s）
分镜（绝对秒）：
24.0–29.6  S1 俯视一张旧纸：一棵浦肯野细胞从胞体往外，自己长成一幅墨线图（卡哈尔 1899）。第一句。
29.6–36.0  S2 镜头落到纸面高度：图从纸上立起来，像立体书；后面一排排跟着立起，一直排进雾里。计数 1 → 860 亿。
36.0–44.0  S3 缓推：每棵树自己乱闪（朱砂色脉冲）。第二句。40.6 起，闪动连成一道道横扫森林的波。第三句。升起，入白。
浦肯野细胞的树突本来就是扁的，在小脑里像书页一样平行排着——所以“立体书”不是比喻，是解剖。
"""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Vector
import lb
import common as C
from common import F, FPS, seg, smooth, smoother, ease_out, lerp, vlerp

opts, _ = lb.args()
sc = lb.setup(opts, samples=64)
random.seed(5)
T0, T1 = C.ACTS["a2"]
events = []

FOG = (0.86, 0.74, 0.54)
PAPER = (0.66, 0.57, 0.40)
SEPIA = (0.030, 0.018, 0.010)
PULSE = (1.0, 0.07, 0.01)
time_nodes, sync_nodes, amp_nodes = [], [], []


# ------------------------------------------------------------------ space colonization: one flat dendritic fan
def grow(seed, H=0.165, spread=math.radians(78), n_attr=1500, step=0.0032, infl=0.028, kill=0.0052):
    rng = np.random.default_rng(seed)
    # 吸引点：扇形包络里均匀撒
    r = H * np.sqrt(rng.uniform(0.04, 1.0, n_attr))
    lop = rng.uniform(0.82, 1.0)
    a = rng.uniform(-spread, spread, n_attr) + rng.normal(0, 0.05)
    env = 1.0 - 0.28 * (np.abs(a) / spread) ** 2
    A = np.stack([np.sin(a) * r * env * lop, 0.012 + np.cos(a) * r * env], 1)
    nodes = [np.array([0.0, 0.0]), np.array([0.0, 0.006]), np.array([rng.normal(0, .001), 0.012])]
    parent = [-1, 0, 1]
    alive = np.ones(len(A), bool)
    for it in range(260):
        if not alive.any():
            break
        Nn = np.array(nodes)
        idx = np.where(alive)[0]
        d = np.linalg.norm(A[idx][:, None, :] - Nn[None, :, :], axis=2)
        near = d.argmin(1)
        dist = d[np.arange(len(idx)), near]
        ok = dist < infl
        if not ok.any():
            # 没有够得着的吸引点了：把影响半径放大一次
            infl *= 1.5
            if infl > 0.2:
                break
            continue
        dirs = {}
        for ai, ni in zip(idx[ok], near[ok]):
            v = A[ai] - Nn[ni]
            v /= (np.linalg.norm(v) + 1e-9)
            dirs.setdefault(ni, []).append(v)
        for ni, vs in dirs.items():
            v = np.mean(vs, 0)
            nrm = np.linalg.norm(v)
            if nrm < 1e-6:
                continue
            v = v / nrm
            v = v + rng.normal(0, 0.16, 2)
            v /= np.linalg.norm(v)
            nodes.append(Nn[ni] + v * step)
            parent.append(ni)
        Nn = np.array(nodes)
        d2 = np.linalg.norm(A[idx][:, None, :] - Nn[None, len(Nn) - len(dirs) - 1:, :], axis=2).min(1)
        alive[idx[d2 < kill]] = False
    N = np.array(nodes)
    P = np.array(parent)
    kids = [[] for _ in N]
    for i, p in enumerate(P):
        if p >= 0:
            kids[p].append(i)
    # 管道模型：粗细由下游累加
    rad = np.zeros(len(N))
    order = np.argsort([-i for i in range(len(N))])
    for i in range(len(N) - 1, -1, -1):
        if not kids[i]:
            rad[i] = 0.00017
        else:
            rad[i] = min(sum(rad[k] ** 2.3 for k in kids[i]) ** (1 / 2.3), 0.0030)
    # 路径距离（从胞体量），用来排“长出来”的时间
    pd = np.zeros(len(N))
    for i in range(1, len(N)):
        pd[i] = pd[P[i]] + np.linalg.norm(N[i] - N[P[i]])
    # 拆成一段一段的枝
    branches = []
    starts = [0]
    seen = set()
    stack = [0]
    while stack:
        s = stack.pop()
        for k in kids[s]:
            chain = [s, k]
            cur = k
            while len(kids[cur]) == 1:
                cur = kids[cur][0]
                chain.append(cur)
            branches.append(chain)
            if kids[cur]:
                stack.append(cur)
    return N, rad, pd, branches


def tree_curve(name, N, rad, branches, mat, z=0.0):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 1.0
    cu.bevel_resolution = 1
    cu.use_fill_caps = True
    for ch in branches:
        sp = cu.splines.new("POLY")
        sp.points.add(len(ch) - 1)
        for p, i in zip(sp.points, ch):
            p.co = (N[i][0], N[i][1], z, 1)
            p.radius = rad[i]
    cu.materials.append(mat)
    return cu


# ------------------------------------------------------------------ materials
FOG_START = 0.8


def fog_fac(N, L, density):
    cam = N.new("ShaderNodeCameraData")
    sub = lb.node(N, "ShaderNodeMath", operation="SUBTRACT")
    L.new(cam.outputs["View Distance"], sub.inputs[0])
    sub.inputs[1].default_value = FOG_START
    mx0 = lb.node(N, "ShaderNodeMath", operation="MAXIMUM")
    L.new(sub.outputs[0], mx0.inputs[0])
    mx0.inputs[1].default_value = 0.0
    m = lb.node(N, "ShaderNodeMath", operation="MULTIPLY")
    L.new(mx0.outputs[0], m.inputs[0])
    m.inputs[1].default_value = -density
    e = lb.node(N, "ShaderNodeMath", operation="EXPONENT")
    L.new(m.outputs[0], e.inputs[0])
    inv = lb.node(N, "ShaderNodeMath", operation="SUBTRACT")
    inv.inputs[0].default_value = 1.0
    L.new(e.outputs[0], inv.inputs[1])
    return inv.outputs[0]


FOG_D = float(opts.get("fog", 0.36))
FOG_START = 0.8


def ink_tree_mat(name="ink_tree", pulses=True):
    m, N, L, out = lb.new_mat(name)
    b = N.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (*SEPIA, 1)
    b.inputs["Roughness"].default_value = 0.32
    b.inputs["Coat Weight"].default_value = 0.3
    if pulses:
        tc = N.new("ShaderNodeTexCoord")
        ln = lb.node(N, "ShaderNodeVectorMath", operation="LENGTH")
        L.new(tc.outputs["Object"], ln.inputs[0])
        oi = N.new("ShaderNodeObjectInfo")
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(oi.outputs["Location"], sep.inputs[0])
        tv = N.new("ShaderNodeValue"); tv.label = "time"; time_nodes.append(tv)
        sv = N.new("ShaderNodeValue"); sv.label = "sync"; sync_nodes.append(sv)
        av = N.new("ShaderNodeValue"); av.label = "amp"; amp_nodes.append(av)
        # 各自乱闪：相位 = 随机；连成波：相位 = 世界 y（再加一点 x）
        r1 = lb.node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(oi.outputs["Random"], r1.inputs[0]); r1.inputs[1].default_value = 7.3
        w1 = lb.node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(sep.outputs["Y"], w1.inputs[0]); w1.inputs[1].default_value = -0.55
        w2 = lb.node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(sep.outputs["X"], w2.inputs[0]); w2.inputs[1].default_value = 0.10
        w3 = lb.node(N, "ShaderNodeMath", operation="ADD"); L.new(w1.outputs[0], w3.inputs[0]); L.new(w2.outputs[0], w3.inputs[1])
        ph = N.new("ShaderNodeMix"); ph.data_type = "FLOAT"
        L.new(sv.outputs[0], ph.inputs[0]); L.new(r1.outputs[0], ph.inputs[2]); L.new(w3.outputs[0], ph.inputs[3])
        # 各自乱闪时稀疏（0.42 Hz），成波时密一些（0.75 Hz）
        rate = N.new("ShaderNodeMix"); rate.data_type = "FLOAT"
        L.new(sv.outputs[0], rate.inputs[0]); rate.inputs[2].default_value = 0.30; rate.inputs[3].default_value = 0.62
        tt = lb.node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(tv.outputs[0], tt.inputs[0]); L.new(rate.outputs[0], tt.inputs[1])
        kd = lb.node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(ln.outputs["Value"], kd.inputs[0]); kd.inputs[1].default_value = -3.4
        a1 = lb.node(N, "ShaderNodeMath", operation="ADD"); L.new(tt.outputs[0], a1.inputs[0]); L.new(kd.outputs[0], a1.inputs[1])
        a2 = lb.node(N, "ShaderNodeMath", operation="ADD"); L.new(a1.outputs[0], a2.inputs[0]); L.new(ph.outputs[0], a2.inputs[1])
        fr = lb.node(N, "ShaderNodeMath", operation="FRACT"); L.new(a2.outputs[0], fr.inputs[0])
        ramp = N.new("ShaderNodeValToRGB")
        e = ramp.color_ramp.elements
        e[0].position, e[0].color = 0.0, (0, 0, 0, 1)
        e[1].position, e[1].color = 0.13, (0, 0, 0, 1)
        e1 = ramp.color_ramp.elements.new(0.02); e1.color = (1, 1, 1, 1)
        e2 = ramp.color_ramp.elements.new(0.05); e2.color = (0.3, 0.3, 0.3, 1)
        L.new(fr.outputs[0], ramp.inputs[0])
        st = lb.node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(ramp.outputs[0], st.inputs[0]); L.new(av.outputs[0], st.inputs[1])
        b.inputs["Emission Color"].default_value = (*PULSE, 1)
        L.new(st.outputs[0], b.inputs["Emission Strength"])
    em = N.new("ShaderNodeEmission")
    em.inputs[0].default_value = (*FOG, 1)
    em.inputs[1].default_value = 0.8
    mix = N.new("ShaderNodeMixShader")
    L.new(fog_fac(N, L, FOG_D), mix.inputs[0])
    L.new(b.outputs[0], mix.inputs[1])
    L.new(em.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs[0])
    return m


def fog_paper():
    m = C.paper_mat("paper1899", PAPER, fibre=1.1, mottling=0.09)
    N, L = m.node_tree.nodes, m.node_tree.links
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    em = N.new("ShaderNodeEmission")
    em.inputs[0].default_value = (*FOG, 1)
    em.inputs[1].default_value = 0.8
    mix = N.new("ShaderNodeMixShader")
    L.new(fog_fac(N, L, FOG_D * 0.9), mix.inputs[0])
    L.new(b.outputs[0], mix.inputs[1])
    L.new(em.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs[0])
    return m


# ------------------------------------------------------------------ set
ground = lb.plane("ground", 36, 36, loc=(0, 10, 0), mat=fog_paper())
w = sc.world
w.use_nodes = True
bg = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground")
bg.inputs[0].default_value = (*FOG, 1)
bg.inputs[1].default_value = 0.8
if not bg.outputs[0].links:
    wo = w.node_tree.nodes.get("World Output") or w.node_tree.nodes.new("ShaderNodeOutputWorld")
    w.node_tree.links.new(bg.outputs[0], wo.inputs[0])
LP = float(opts.get("light", 1.0))
sun = bpy.data.lights.new("sun", "SUN")
sun.energy = 3.4 * LP
sun.angle = math.radians(9)
sun.color = (1.0, 0.90, 0.76)
so = lb.link(bpy.data.objects.new("sun", sun))
so.rotation_euler = (math.radians(-58), math.radians(14), 0)       # 从后上方来，影子朝镜头倒
top = lb.softbox("top2", (0, 0.3, 3.0), (0, 0.3, 0), 6, 6, 150 * LP, (1.0, 0.95, 0.86), visible=False)

mat_tree = ink_tree_mat("ink_tree")
mat_draw = ink_tree_mat("ink_draw", pulses=False)

# ------------------------------------------------------------------ hero: draws itself, then stands up
N0, rad0, pd0, br0 = grow(101)
maxd = pd0.max()
print("HERO nodes", len(N0), "branches", len(br0), "maxd", round(maxd, 3))
hero = lb.link(bpy.data.objects.new("hero", None))
DRAW0, DRAW1 = 24.5, 28.7
for bi, ch in enumerate(br0):
    cu = tree_curve(f"hb{bi}", N0, rad0, [ch], mat_tree)
    o = lb.link(bpy.data.objects.new(f"hb{bi}", cu))
    o.parent = hero
    ta = DRAW0 + (DRAW1 - DRAW0) * (pd0[ch[0]] / maxd) ** 0.8
    tb = DRAW0 + (DRAW1 - DRAW0) * (pd0[ch[-1]] / maxd) ** 0.8
    C.draw_on(o, F(ta), max(F(tb), F(ta) + 1))
events.append(dict(t=DRAW0, kind="ink_grow", dur=DRAW1 - DRAW0))


def soma_mesh(name, mat):
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=0.0062)
    for v in bm.verts:
        v.co.z *= 0.42
        v.co.y = v.co.y * (1.25 if v.co.y > 0 else 0.95) - 0.001
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    return me


soma_me = soma_mesh("soma", mat_tree)
hs = lb.link(bpy.data.objects.new("hero_soma", soma_me))
hs.parent = hero
HEAD2 = bool(opts.get("head2"))
if not HEAD2:
    hs.scale = (0, 0, 0)
    hs.keyframe_insert("scale", frame=F(24.25))
    hs.scale = (1, 1, 1)
    hs.keyframe_insert("scale", frame=F(24.6))
hero.location = (0, 0, 0.00025)
events.append(dict(t=24.3, kind="ink_drop"))

# 轴突：留在纸上，朝镜头这边游走
ax = [(0.0, -0.006)]
rng = random.Random(3)
ang = -math.pi / 2
for i in range(150):
    ang += rng.uniform(-0.16, 0.16) + (-math.pi / 2 - ang) * 0.06
    ax.append((ax[-1][0] + math.cos(ang) * 0.0035, ax[-1][1] + math.sin(ang) * 0.0035))
axo = C.stroke("axon", ax, 0.0011, mat_draw, z=0.00025)
for i, p in enumerate(axo.data.splines[0].points):
    p.radius = lerp(1.0, 0.25, i / 150)
C.draw_on(axo, F(24.7), F(27.6))

POP0 = 30.3


def pop(o, t, dur=10):
    """从纸上立起来：绕胞体处的 x 轴转 90°，带一点回弹。"""
    f0 = F(t)
    o.rotation_euler = (math.radians(1.5), 0, o.rotation_euler.z)
    o.keyframe_insert("rotation_euler", frame=f0)
    o.rotation_euler = (math.radians(90), 0, o.rotation_euler.z)
    o.keyframe_insert("rotation_euler", frame=f0 + dur)
    for fc in C.fcurves_of(o):
        for k in fc.keyframe_points:
            k.interpolation = "BACK"
            k.easing = "EASE_OUT"
            k.back = 1.2


pop(hero, POP0, 13)
events.append(dict(t=POP0, kind="pop", big=True))

# ------------------------------------------------------------------ forest: flat fans in parallel rows, like pages
variants = []
for s in range(10):
    Nv, rv, pv, bv = grow(200 + s, n_attr=1100, step=0.0036)
    cu = tree_curve(f"var{s}", Nv, rv, bv, mat_tree)
    tmp = bpy.data.objects.new("tmp", cu)
    lb.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    me.name = f"tree{s}"
    bpy.data.objects.remove(tmp, do_unlink=True)
    variants.append(me)
print("VARIANT tris", [len(m.polygons) for m in variants])

GROW = 1.02           # 立起的波：半径按指数长
R0 = 0.16
n_trees = 0
pops = []
ROWS = int(opts.get("rows", 86))
for j in range(ROWS):
    y = 0.052 * j * (1 + 0.006 * j)
    half = 3.4 + y * 0.9
    x = -half + rng.uniform(0, 0.17)
    while x < half:
        if j == 0 and abs(x) < 0.19:
            x += 0.17
            continue
        me = variants[rng.randrange(10)]
        o = bpy.data.objects.new("t", me)
        lb.link(o)
        s = rng.uniform(0.78, 1.28)
        o.scale = (s * rng.choice((-1, 1)), s, s)
        o.location = (x, y + rng.uniform(-0.012, 0.012), 0.0002)
        o.rotation_euler = (0, 0, rng.uniform(-0.10, 0.10))
        sm = bpy.data.objects.new("s", soma_me)
        lb.link(sm)
        sm.parent = o
        d = math.hypot(x, y)
        t = POP0 + 0.35 + math.log(max(d, R0) / R0) / GROW + rng.uniform(0, 0.12)
        pop(o, t, 9)
        C.appear(o, F(t))
        C.appear(sm, F(t))
        pops.append(t)
        n_trees += 1
        x += rng.uniform(0.15, 0.2)
# 前景两侧几棵：压在镜头边上，虚掉
for x, y in ((-0.46, -0.30), (0.52, -0.36), (-0.62, -0.08), (0.66, -0.12), (-0.33, -0.50), (0.40, -0.56)):
    o = lb.link(bpy.data.objects.new("fg", variants[rng.randrange(10)]))
    s = rng.uniform(0.95, 1.2)
    o.scale = (s, s, s)
    o.location = (x, y, 0.0002)
    t = POP0 + 0.5 + rng.uniform(0, 0.5)
    pop(o, t, 9)
    C.appear(o, F(t))
    pops.append(t)
pops.sort()
print("TREES", n_trees, "last pop", round(pops[-1], 2))
events.append(dict(t=POP0 + 0.35, kind="pop_wave", dur=pops[-1] - POP0 - 0.35, n=len(pops), times=[round(p, 3) for p in pops[:40]]))

# ------------------------------------------------------------------ text lying on the paper
ink = C.ink_mat("ink2", SEPIA, rough=0.4)
red = C.ink_mat("red2", (0.42, 0.012, 0.006), rough=0.5)
S1, S1b = "这一台，没有图纸。", "我们只能照着画。"
w1 = C.cjk_width(S1, 0.0125)
C.cjk_line("a", S1, 0.0125, (-w1 / 2, -0.047), ink, F(26.3), per=3, events=events, z=0.0005)
w1b = C.cjk_width(S1b, 0.0072)
C.cjk_line("b", S1b, 0.0072, (-w1b / 2, -0.064), ink, F(27.9), per=2, events=events, z=0.0005)
cap = C.text_obj("cap", "S. RAMÓN Y CAJAL  ·  MADRID  ·  1899", C.DIDOT, 0.0046, (0.052, -0.0085), 0, ink, spacing=1.1)
C.appear(cap, F(25.2))

# 地上的字：顺着镜头方向拉长（像路面标线），低机位看过去比例才对
STRETCH = 2.5


def ground_line(name, body, size, y, f0, per, mat=ink):
    w = C.cjk_width(body, size)
    objs, f1 = C.cjk_line(name, body, size, (-w / 2, y), mat, f0, per=per, events=events, z=0.0005)
    for o in objs:
        o.scale = (1, STRETCH, 1)
    return objs


S2, S3 = "860 亿个。没有一个懂。", "合在一起，是你。"
ground_line("c", S2, 0.0195, -0.238, F(36.4), 3)
ground_line("d", S3, 0.0195, -0.305, F(40.2), 4)
cnt = C.text_obj("cnt2", "1", C.DIN, 0.026, (0.0, -0.172), 0, red, align="CENTER", spacing=1.05)
cnt.scale = (1, STRETCH, 1)
cnt.location.z = 0.0005
C.appear(cnt, F(POP0))
cl = C.text_obj("cnt2l", "神经元", C.SONGTI, 0.0075, (0.0, -0.112), 0, ink, align="CENTER", spacing=1.3)
cl.scale = (1, STRETCH, 1)
cl.location.z = 0.0005
C.appear(cl, F(POP0))
CNT_END = 35.6


def count_at(t):
    if t < POP0:
        return 1
    k = seg(t, POP0, CNT_END)
    return int(min(86e9, 10 ** (k ** 0.85 * math.log10(86e9))))


def fmt(n):
    s = f"{n:,}".replace(",", " ")
    return s


# ------------------------------------------------------------------ cameras
def cam_top(t):
    k = smooth(seg(t, 24.0, 29.6))
    tgt = Vector((0.0, lerp(0.058, 0.048, k), 0))
    z = lerp(0.72, 0.63, k)
    if HEAD2 and t < 25.4:
        # v2：上一幕镜头里的黑，就是这滴墨。从墨点里面退出来。
        e = 1 - (1 - seg(t, 24.12, 25.4)) ** 3.2
        z1 = z
        z = math.exp(lerp(math.log(0.0110), math.log(z1), e))
        tgt = Vector((0.0, tgt.y * z / z1, 0))        # 墨点在画面上的位置从头到尾不动，只是越来越小
        off = -0.008 * z / z1
        return dict(loc=tgt + Vector((0, off, z)), target=tgt, lens=50, up=(0, 1, 0), fstop=16, roll=math.radians(lerp(-2.5, 0.0, k)))
    return dict(loc=tgt + Vector((0, -0.008, z)), target=tgt, lens=50, up=(0, 1, 0), fstop=11, roll=math.radians(lerp(-2.5, 0.0, k)))


FOREST_A = dict(loc=Vector((0.045, -0.82, 0.235)), target=Vector((0.0, 0.04, 0.070)), lens=35)
FOREST_B = dict(loc=Vector((-0.035, -0.70, 0.195)), target=Vector((0.0, 0.07, 0.070)), lens=35)


def cam_fall(t):
    """俯视 → 落到纸面高度，同时拉开。"""
    k = smoother(seg(t, 29.6, 32.6))
    a = cam_top(29.6)
    loc = vlerp(a["loc"], FOREST_A["loc"], k)
    # 走一条弧线：先往后退再下降
    loc.y -= math.sin(k * math.pi) * 0.25
    tgt = vlerp(a["target"], FOREST_A["target"], k)
    upv = Vector((0, 1, 0)).lerp(Vector((0, 0, 1)), smooth(seg(k, 0.0, 0.6))).normalized()
    k2 = smooth(seg(t, 32.6, 44.0))
    loc = vlerp(loc, FOREST_B["loc"], k2) if t > 32.6 else loc
    tgt = vlerp(tgt, FOREST_B["target"], k2) if t > 32.6 else tgt
    # 结尾升起、抬头，进雾
    k3 = smoother(seg(t, 41.9, 44.0))
    loc = loc + Vector((0, 0.25 * k3, 0.5 * k3))
    tgt = tgt + Vector((0, 2.5 * k3, 1.6 * k3))
    foc = (loc - Vector((0, -0.14, 0.03))).length
    return dict(loc=loc, target=tgt, lens=lerp(50, 35, k), up=upv, fstop=lerp(11, 8.0, k), focus=foc)


cams = {}
for name, fn, a, b in (("top", cam_top, 24.0, 29.6), ("fall", cam_fall, 29.6, 44.0)):
    cam = C.new_camera("cam2_" + name)
    C.bake_camera(cam, fn, F(a) - 1, F(b) + 1)
    cams[name] = cam


def cam_for(f):
    return cams["top"] if f / FPS < 29.6 else cams["fall"]


SYNC0 = 40.0
events.append(dict(t=31.2, kind="pulses_on"))
events.append(dict(t=SYNC0, kind="sync", dur=1.6))
events.append(dict(t=41.9, kind="rise", dur=2.1))
sc.render.use_motion_blur = not opts.get("nomb")
sc.render.motion_blur_shutter = 0.4


def per_frame(f):
    t = f / FPS
    for n in time_nodes:
        n.outputs[0].default_value = t
    for n in sync_nodes:
        n.outputs[0].default_value = smooth(seg(t, SYNC0, SYNC0 + 1.6))
    for n in amp_nodes:
        n.outputs[0].default_value = float(opts.get("amp", 8.0)) * smooth(seg(t, 31.2, 33.0))
    cnt.data.body = fmt(count_at(t))
    ex = float(opts.get("exposure", 0.0))
    ex -= (4.0 * (1 - smooth(seg(t, 24.0, 24.22)))) if HEAD2 else (7.0 * (1 - smooth(seg(t, 24.0, 24.7))))
    ex += 4.5 * smooth(seg(t, 43.3, 44.0))
    sc.view_settings.exposure = ex


if HEAD2:
    C.render_range("a2h", F(24.0), F(25.4), per_frame=per_frame, opts=opts, cam_for=cam_for)
else:
    C.dump_events("a2", events)
    C.render_range("a2", F(T0), F(T1) - 1, per_frame=per_frame, opts=opts, cam_for=cam_for)

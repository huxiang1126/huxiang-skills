# 尺度阶梯（v2，片内时间 58.4–70.0 s）。在 act34.py 的场景里执行（exec），共用它的桌子、纸、塔和字。
# 把“上千亿个数字”印在纸上：一页一千个、纸厚 0.1 mm → 一亿张 → 10 000 m。
# 一根标注线从那一张手写图纸的厚度（0.1 mm）量起，镜头按指数后退，沿途的参照物先画在地上、再立起来。
LT0, LT1 = 58.4, 71.2
ZA, ZB = 60.7, 67.8            # 后退开始 / 到顶
S0, S1 = 0.06, 12500.0         # 画面尺度（米）
HTOP = 10000.0
XL, YL = 0.19, -0.15           # 标注线的脚
SX0, SX1, SY0, SY1 = 0.215, 0.425, -0.1485, 0.1485   # 纸摞（A4）
LSH = F(LT1) - F(62.0)
lad_events = []


def act_fcurves(act):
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


# 第四幕的所有关键帧整体后移，这一段里它们不发生
_cut = F(61.5)
for _a in bpy.data.actions:
    for _fc in act_fcurves(_a):
        for _k in _fc.keyframe_points:
            if _k.co.x >= _cut:
                _k.co.x += LSH
                _k.handle_left.x += LSH
                _k.handle_right.x += LSH
        _fc.update()


def zoom_s(t):
    if t <= ZA:
        return S0
    k = seg(t, ZA, ZB)
    e = 0.35 * smoother(k) + 0.65 * k
    s = math.exp(lerp(math.log(S0), math.log(S1), e))
    if t > ZB:
        s *= 1 + 0.06 * smooth(seg(t, ZB, LT1))
    return s


def stack_h(t):
    if t < ZA:
        return 0.0
    c = math.exp(lerp(math.log(1e-4 / (0.8 * S0)), 0.0, smooth(seg(t, ZA, ZA + 1.5))))
    return min(0.8 * zoom_s(t) * c, HTOP)


def t_when(fn, value):
    lo, hi = ZA, ZB
    for _ in range(50):
        mid = (lo + hi) / 2
        if fn(mid) < value:
            lo = mid
        else:
            hi = mid
    return hi


def PX(s):                      # 画面上一个像素在主体距离处对应的米数
    return 1.73 * s / 1080.0


# ------------------------------------------------------------------ materials
def glow(name, color, e):
    m, N, L, out = lb.new_mat(name)
    em = N.new("ShaderNodeEmission")
    em.inputs[0].default_value = (*color, 1)
    em.inputs[1].default_value = e
    L.new(em.outputs[0], out.inputs[0])
    return m


ANN = glow("ann", (0.50, 0.74, 1.0), 4.0)
ANN2 = glow("ann2", (0.50, 0.74, 1.0), 2.0)
WHT = glow("ann_w", (0.86, 0.93, 1.0), 3.2)
REDL = glow("ann_r", (1.0, 0.16, 0.05), 5.0)

bp_nodes = {}


def bp_ground():
    """蓝图地面：深蓝，白色十进格线（两级同时在场，随尺度交替），远处入雾。全部自发光，由 alpha 值淡入。"""
    m, N, L, out = lb.new_mat("bp")
    geo = N.new("ShaderNodeNewGeometry")
    sp = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sp.inputs[0])
    cd = N.new("ShaderNodeCameraData")
    lw = N.new("ShaderNodeValue"); bp_nodes["lw"] = lw
    fogd = N.new("ShaderNodeValue"); bp_nodes["fog"] = fogd

    def grid(tag):
        sv = N.new("ShaderNodeValue"); bp_nodes["s" + tag] = sv
        av = N.new("ShaderNodeValue"); bp_nodes["a" + tag] = av
        acc = None
        for ax in ("X", "Y"):
            d = lb.node(N, "ShaderNodeMath", operation="DIVIDE"); L.new(sp.outputs[ax], d.inputs[0]); L.new(sv.outputs[0], d.inputs[1])
            fr = lb.node(N, "ShaderNodeMath", operation="FRACT"); L.new(d.outputs[0], fr.inputs[0])
            inv = lb.node(N, "ShaderNodeMath", operation="SUBTRACT"); inv.inputs[0].default_value = 1.0; L.new(fr.outputs[0], inv.inputs[1])
            mn = lb.node(N, "ShaderNodeMath", operation="MINIMUM"); L.new(fr.outputs[0], mn.inputs[0]); L.new(inv.outputs[0], mn.inputs[1])
            dist = lb.node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(mn.outputs[0], dist.inputs[0]); L.new(sv.outputs[0], dist.inputs[1])
            lt = lb.node(N, "ShaderNodeMath", operation="LESS_THAN"); L.new(dist.outputs[0], lt.inputs[0]); L.new(lw.outputs[0], lt.inputs[1])
            if acc is None:
                acc = lt
            else:
                mx = lb.node(N, "ShaderNodeMath", operation="MAXIMUM"); L.new(acc.outputs[0], mx.inputs[0]); L.new(lt.outputs[0], mx.inputs[1])
                acc = mx
        o = lb.node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(acc.outputs[0], o.inputs[0]); L.new(av.outputs[0], o.inputs[1])
        return o

    ga, gb = grid("A"), grid("B")
    gg = lb.node(N, "ShaderNodeMath", operation="MAXIMUM"); L.new(ga.outputs[0], gg.inputs[0]); L.new(gb.outputs[0], gg.inputs[1])
    # 距离衰减：线在远处淡掉，底色向地平线的雾色靠
    dn = lb.node(N, "ShaderNodeMath", operation="DIVIDE"); L.new(cd.outputs["View Distance"], dn.inputs[0]); L.new(fogd.outputs[0], dn.inputs[1])
    ng = lb.node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(dn.outputs[0], ng.inputs[0]); ng.inputs[1].default_value = -1.0
    ex = lb.node(N, "ShaderNodeMath", operation="EXPONENT"); L.new(ng.outputs[0], ex.inputs[0])
    gl = lb.node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(gg.outputs[0], gl.inputs[0]); L.new(ex.outputs[0], gl.inputs[1])
    base = N.new("ShaderNodeMix"); base.data_type = "RGBA"
    L.new(ex.outputs[0], base.inputs[0])
    base.inputs[6].default_value = (0.020, 0.055, 0.150, 1)     # 远：雾
    base.inputs[7].default_value = (0.006, 0.018, 0.060, 1)     # 近：深蓝
    col = N.new("ShaderNodeMix"); col.data_type = "RGBA"
    L.new(gl.outputs[0], col.inputs[0])
    L.new(base.outputs[2], col.inputs[6])
    col.inputs[7].default_value = (0.30, 0.52, 1.0, 1)
    em = N.new("ShaderNodeEmission"); L.new(col.outputs[2], em.inputs[0]); em.inputs[1].default_value = 1.0
    tr = N.new("ShaderNodeBsdfTransparent")
    al = N.new("ShaderNodeValue"); bp_nodes["alpha"] = al
    mix = N.new("ShaderNodeMixShader"); L.new(al.outputs[0], mix.inputs[0]); L.new(tr.outputs[0], mix.inputs[1]); L.new(em.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs[0])
    return m


bpo = lb.plane("bp", 6e5, 6e5, loc=(0, 0, -0.0003), mat=bp_ground())
bpo.visible_shadow = False

# 纸摞：一根白色的盒子，侧面是随尺度缩放的页纹
stack_nodes = {}


def stack_mat():
    m, N, L, out = lb.new_mat("stack")
    geo = N.new("ShaderNodeNewGeometry")
    sp = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sp.inputs[0])
    pv = N.new("ShaderNodeValue"); stack_nodes["pitch"] = pv
    d = lb.node(N, "ShaderNodeMath", operation="DIVIDE"); L.new(sp.outputs["Z"], d.inputs[0]); L.new(pv.outputs[0], d.inputs[1])
    fr = lb.node(N, "ShaderNodeMath", operation="FRACT"); L.new(d.outputs[0], fr.inputs[0])
    gt = lb.node(N, "ShaderNodeMath", operation="GREATER_THAN"); L.new(fr.outputs[0], gt.inputs[0]); gt.inputs[1].default_value = 0.22
    mr = lb.node(N, "ShaderNodeMapRange"); lb.setin(mr, From_Min=0.0, From_Max=1.0, To_Min=0.35, To_Max=1.9); L.new(gt.outputs[0], mr.inputs["Value"])
    em = N.new("ShaderNodeEmission"); em.inputs[0].default_value = (0.90, 0.93, 0.97, 1); L.new(mr.outputs[0], em.inputs[1])
    L.new(em.outputs[0], out.inputs[0])
    return m


bm = bmesh.new()
bmesh.ops.create_cube(bm, size=1.0)
for v in bm.verts:
    v.co.z += 0.5
me = bpy.data.meshes.new("stack"); bm.to_mesh(me); bm.free(); me.materials.append(stack_mat())
stack = lb.link(bpy.data.objects.new("stack", me))
stack.location = ((SX0 + SX1) / 2, (SY0 + SY1) / 2, 0.0)
C.appear(stack, F(ZA + 0.45))
# 最初七张：一张一张落下来
page_mat = glow("page", (0.90, 0.93, 0.97), 1.6)
for i, _dt in enumerate((0.03, 0.12, 0.20, 0.27, 0.33, 0.38, 0.42)):
    tp = ZA + _dt
    pg = C.sheet(f"pg{i}", SX0, SX1, SY0, SY1, page_mat, z=0.0001 * (i + 1), thick=0.0001)
    pg.location.z = 0.004
    pg.keyframe_insert("location", frame=F(tp))
    pg.location.z = 0.0
    pg.keyframe_insert("location", frame=F(tp) + 3)
    C.appear(pg, F(tp))
    C.vanish(pg, F(ZA + 0.5))
    lad_events.append(dict(t=tp, kind="page"))

# 标注线：单位圆柱（半径 1、高 1），逐帧缩放
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=1.0, radius2=1.0, depth=1.0)
for v in bm.verts:
    v.co.z += 0.5
me = bpy.data.meshes.new("dimline"); bm.to_mesh(me); bm.free(); me.materials.append(ANN)
dim = lb.link(bpy.data.objects.new("dimline", me))
dim.location = (XL, YL, 0)
C.appear(dim, F(ZA))
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=1.0, radius2=0.0, depth=1.0)
for v in bm.verts:
    v.co.z -= 0.5
me = bpy.data.meshes.new("arrow"); bm.to_mesh(me); bm.free(); me.materials.append(ANN)
arrow = lb.link(bpy.data.objects.new("arrow", me))
C.appear(arrow, F(ZA))


def stand(o, x, y, z=0.0):
    o.location = (x, y, z)
    o.rotation_euler = (math.radians(90), 0, 0)
    return o


def stext(name, body, fnt, size, x, z, mat, align="LEFT", y=YL, spacing=1.0):
    o = C.text_obj(name, body, fnt, size, (0, 0), 0, mat, align=align, spacing=spacing)
    return stand(o, x, y, z)


# 起点：那一张手写图纸的厚度
lab0 = [stext("l0a", "0.1 mm", C.DIN, 0.0070, XL - 0.0045, 0.0125, WHT, align="RIGHT", spacing=1.08),
        stext("l0b", "人写的那一张", C.SONGTI, 0.0042, XL - 0.0045, 0.0062, WHT, align="RIGHT", spacing=1.1)]
lead0 = C.stroke("lead0", [(SW / 2 - 0.004, YL), (XL + 0.004, YL)], 0.00022, ANN, z=0.0006)
lead1 = C.stroke("lead1", [(XL - 0.022, 0.0), (XL - 0.004, 0.0)], 0.00022, ANN, z=0.0)
stand(lead1, 0, YL, 0.0045)
for o in lab0 + [lead0, lead1]:
    C.appear(o, F(59.75))
lad_events.append(dict(t=59.75, kind="label0"))

# 十进刻度
for H, lab in ((0.01, "1 cm"), (0.1, "10 cm"), (1.0, "1 m"), (10.0, "10 m"), (100.0, "100 m"), (1000.0, "1 km")):
    ta = t_when(stack_h, H)
    bar = C.stroke(f"tk{lab}", [(XL - 0.07 * H, 0.0), (XL, 0.0)], 0.005 * H, ANN2, z=0.0)
    stand(bar, 0, YL, H)
    tx = stext(f"tl{lab}", lab, C.DIN, 0.085 * H, XL - 0.085 * H, H - 0.028 * H, ANN2, align="RIGHT", spacing=1.08)
    for o in (bar, tx):
        C.appear(o, F(ta))
    lad_events.append(dict(t=ta, kind="tick", h=H))

# 参照物：先画在地上，再立起来
PERSON = [[(-0.06, 0.0), (-0.10, 0.0), (-0.11, 0.48), (-0.17, 0.50), (-0.19, 0.80), (-0.08, 0.83), (0.08, 0.83), (0.19, 0.80),
           (0.17, 0.50), (0.11, 0.48), (0.10, 0.0), (0.06, 0.0), (0.03, 0.44), (-0.03, 0.44), (-0.06, 0.0)],
          [(math.cos(a / 24 * 2 * math.pi) * 0.075, 0.922 + math.sin(a / 24 * 2 * math.pi) * 0.075) for a in range(25)]]
BLDG = [[(-0.26, 0.0), (-0.26, 1.0), (0.26, 1.0), (0.26, 0.0), (-0.26, 0.0)]] + \
       [[(-0.26, i / 10), (0.26, i / 10)] for i in range(1, 10)] + [[(x, 0.0), (x, 1.0)] for x in (-0.09, 0.09)]


def _tw(y):
    return lerp(0.068, 0.036, y ** 1.3)


TOWER = [[(-_tw(0), 0.0)] + [(-_tw(i / 14 * 0.93), i / 14 * 0.93) for i in range(1, 15)] + [(-0.012, 0.965), (0.004, 1.0), (0.022, 0.95)] +
         [(_tw(i / 14 * 0.93), i / 14 * 0.93) for i in range(14, -1, -1)]] + \
        [[(-_tw(y0), y0), (_tw(min(y0 + 0.16, 0.93)), min(y0 + 0.16, 0.93))] for y0 in (0.05, 0.19, 0.33, 0.47, 0.61, 0.75)]
EVEREST = [[(-0.80, 0.0), (-0.62, 0.22), (-0.55, 0.19), (-0.42, 0.45), (-0.36, 0.40), (-0.25, 0.63), (-0.20, 0.60), (-0.08, 0.88), (-0.04, 0.85),
            (0.0, 1.0), (0.05, 0.90), (0.10, 0.93), (0.18, 0.70), (0.26, 0.76), (0.34, 0.52), (0.42, 0.56), (0.52, 0.30), (0.60, 0.34), (0.72, 0.0)],
           [(0.0, 1.0), (0.03, 0.80), (-0.02, 0.62), (0.06, 0.40), (0.02, 0.22)],
           [(-0.08, 0.88), (-0.12, 0.70), (-0.06, 0.50), (-0.14, 0.30)],
           [(0.18, 0.70), (0.20, 0.50), (0.30, 0.30)],
           [(-0.42, 0.45), (-0.40, 0.25), (-0.46, 0.10)]]
PLANE = [[(-0.5, 0.02), (-0.46, 0.07), (-0.40, 0.07), (-0.47, 0.20), (-0.41, 0.20), (-0.30, 0.08), (0.30, 0.08), (0.42, 0.05), (0.50, 0.0),
          (0.42, -0.04), (0.10, -0.05), (-0.10, -0.22), (-0.17, -0.22), (-0.08, -0.05), (-0.42, -0.04), (-0.5, 0.02)]]

LANDMARKS = (
    (1.7, "一个人", "1.7 m", PERSON, 0.62, 0.30, 0.012, 0.30),
    (30.0, "十层楼", "30 m", BLDG, 0.62, 0.30, 0.008, 0.36),
    (632.0, "上海中心", "632 m", TOWER, 0.42, 0.30, 0.007, 0.14),
    (8849.0, "珠穆朗玛峰", "8 849 m", EVEREST, 0.66, 0.45, 0.0045, 0.20),
)
for H, name, num, shape, offx, offy, wk, labx in LANDMARKS:
    tr = t_when(zoom_s, 0.62 * H)          # 开始画
    tu = t_when(zoom_s, 0.95 * H)          # 立起来
    root = lb.link(bpy.data.objects.new("lm_" + num, None))
    root.location = (XL + offx * H, YL + offy * H, 0.0)
    for i, pl in enumerate(shape):
        o = C.stroke(f"lm{num}_{i}", [(x * H, y * H) for x, y in pl], wk * H, ANN, z=0.0)
        o.parent = root
        C.draw_on(o, F(tr) + i, max(F(tu) - 2, F(tr) + i + 2))
    for j, (body, fnt, size, dz) in enumerate(((name, C.SONGTI, 0.095, 0.0), (num, C.DIN, 0.085, -0.13))):
        o = C.text_obj(f"lt{num}_{j}", body, fnt, size * H, (labx * H, (0.74 + dz) * H), 0, WHT, spacing=1.08)
        o.parent = root
        C.appear(o, F(tu) + 3)
    root.rotation_euler = (0, 0, 0)
    root.keyframe_insert("rotation_euler", frame=F(tu))
    root.rotation_euler = (math.radians(90), 0, 0)
    root.keyframe_insert("rotation_euler", frame=F(tu) + 7)
    for fc in C.fcurves_of(root):
        for kp in fc.keyframe_points:
            kp.interpolation = "BACK"; kp.easing = "EASE_OUT"
    lad_events.append(dict(t=tr, kind="lm_draw", h=H, dur=tu - tr))
    lad_events.append(dict(t=tu, kind="lm_pop", h=H))

# 到顶：一架客机（示意，不按比例）
pl_root = lb.link(bpy.data.objects.new("airliner", None))
for i, pl in enumerate(PLANE):
    o = C.stroke(f"plane{i}", [(x * 2300.0, y * 2300.0) for x, y in pl], 36.0, ANN, z=0.0)
    o.parent = pl_root
pl_root.rotation_euler = (math.radians(90), 0, 0)
TP = t_when(stack_h, 0.93 * HTOP)
pl_root.location = (XL + 2600.0, YL + 1500.0, HTOP + 320.0)
pl_root.keyframe_insert("location", frame=F(TP))
pl_root.location = (XL + 6200.0, YL + 1500.0, HTOP + 320.0)
pl_root.keyframe_insert("location", frame=F(LT1) + 2)
C.set_interp(pl_root, "LINEAR")
ptx = C.text_obj("plane_t", "民航客机在这个高度飞", C.SONGTI, 480.0, (0, 0), 0, WHT, spacing=1.1)
ptx.parent = pl_root
ptx.location = (-1150.0, 640.0, 0)
for o in list(pl_root.children):
    C.appear(o, F(TP))
lad_events.append(dict(t=ZA, kind="zoom", dur=ZB - ZA))
lad_events.append(dict(t=ZB, kind="top"))
lad_events.append(dict(t=LT0, kind="swoop", dur=1.5))


# ------------------------------------------------------------------ camera
def lad_pose(t):
    s = zoom_s(t)
    kz = seg(t, ZA, ZB)
    az = math.radians(lerp(-99.0, -80.0, smooth(kz)) + 2.5 * seg(t, ZB, LT1) - 3.0 * (1 - seg(t, 59.9, ZA)))
    el = math.radians(-4.0)
    tgt = Vector((XL, YL, 0.5 * s))
    D = 3.0 * s
    loc = tgt + Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))) * D
    return loc, tgt, D


def camL(t):
    loc, tgt, D = lad_pose(max(t, 59.9))
    lens = 35.0
    if t < 59.9:
        a = cam3(LT0)
        k = smoother(seg(t, LT0, 59.9))
        loc = vlerp(a["loc"], loc, k)
        loc.z += 0.22 * math.sin(k * math.pi) * (1 - k)
        tgt = vlerp(a["target"], tgt, smooth(seg(k, 0.0, 0.8)))
        lens = lerp(a["lens"], 35.0, k)
    return dict(loc=loc, target=tgt, lens=lens)


camo = C.new_camera("cam_lad")
camo.data.clip_start = 0.004
camo.data.clip_end = 1e8
C.bake_camera(camo, camL, F(LT0) - 1, F(LT1) + 1)
cams["lad"] = camo

# ------------------------------------------------------------------ HUD：跟着镜头走的标注（世界里的发光字，每帧摆到镜头前）
huds = []


def hud_root(name, u, v):
    r = lb.link(bpy.data.objects.new(name, None))
    r.rotation_mode = "QUATERNION"
    huds.append((r, u, v))
    return r


def hud_line(root, name, body, size, x, y, mat, f0, per=2, fnt=C.SONGTI):
    objs, f1 = C.cjk_line(name, body, size, (x, y), mat, f0, per=per, fnt=fnt, z=0.0)
    for o in objs:
        o.parent = root
    return objs, f1


# 一、印成纸
h1 = hud_root("hud1", -0.88, -0.40)
o1, _ = hud_line(h1, "h1a", "把这些数字印在纸上：", 0.021, 0, 0.033, WHT, F(60.95), per=1)
o2, _ = hud_line(h1, "h1b", "一页一千个，纸厚 0.1 毫米。", 0.021, 0, 0.0, WHT, F(61.6), per=1)
for o in o1 + o2:
    C.vanish(o, F(64.4))
# 二、笔尖上的读数
h2 = hud_root("hud2", 0.05, 0.47)
rd_n = C.text_obj("rd_n", "", C.DIN, 0.046, (0, 0.036), 0, REDL, spacing=1.06)
rd_h = C.text_obj("rd_h", "", C.DIN, 0.030, (0, 0.0), 0, WHT, spacing=1.06)
rd_u = C.text_obj("rd_u", "张", C.SONGTI, 0.026, (0, 0.037), 0, REDL)
for o in (rd_n, rd_h, rd_u):
    o.parent = h2
    C.appear(o, F(ZA + 0.25))
# 三、结论
h3 = hud_root("hud3", -0.90, 0.06)
hud_line(h3, "h3a", "它自己长出来的数字，印成纸：", 0.020, 0, 0.074, WHT, F(ZB + 0.2), per=1)
hud_line(h3, "h3b", "一亿张，高 10 公里。", 0.040, 0, 0.018, WHT, F(ZB + 0.85), per=2)
hud_line(h3, "h3c", "人写的那一张：0.1 毫米。", 0.020, 0, -0.022, WHT, F(ZB + 1.9), per=1)
lad_events.append(dict(t=ZB + 0.85, kind="verdict"))

for f in range(F(LT0) - 1, F(LT1) + 2):
    t = f / FPS
    cs = camL(t)
    q = C.look_quat(cs["loc"], cs["target"])
    D = (Vector(cs["target"]) - Vector(cs["loc"])).length
    d = 0.5 * D
    hw = d * math.tan(math.atan(18.0 / cs["lens"]))
    hh = hw * 9 / 16
    for r, u, v in huds:
        r.location = Vector(cs["loc"]) + q @ Vector((u * hw, v * hh, -d))
        r.rotation_quaternion = q
        r.scale = (d, d, d)
        r.keyframe_insert("location", frame=f)
        r.keyframe_insert("rotation_quaternion", frame=f)
        r.keyframe_insert("scale", frame=f)
    s = zoom_s(t)
    h = stack_h(t)
    px = PX(s)
    wd = max(0.8 * px, 0.00012)
    dim.scale = (wd, wd, max(h, 1e-5))
    dim.keyframe_insert("scale", frame=f)
    arrow.location = (XL, YL, max(h, 1e-5) + 0.034 * s)
    arrow.scale = (0.008 * s, 0.008 * s, 0.034 * s)
    arrow.keyframe_insert("location", frame=f)
    arrow.keyframe_insert("scale", frame=f)
    wx = max(SX1 - SX0, 1.5 * px)
    wy = max(SY1 - SY0, 1.5 * px)
    stack.scale = (wx, wy, max(h, 1e-5))
    stack.keyframe_insert("scale", frame=f)
for r, u, v in huds:
    C.set_interp(r, "LINEAR")
for o in (dim, arrow, stack):
    C.set_interp(o, "LINEAR")

_wn = sc.world.node_tree.nodes
_ramp = next(n for n in _wn if n.type == "VALTORGB")
_ramp.color_ramp.elements[1].position = 0.22


def fmt_h(h):
    if h < 0.00095:
        return f"{h * 1000:.1f} mm"
    if h < 0.0095:
        return f"{h * 1000:.0f} mm"
    if h < 0.95:
        return f"{h * 100:.0f} cm"
    if h < 9999.5:
        return fmt(int(round(h))) + " m"
    return "10 000 m"


def lad_frame(t):
    s = zoom_s(t)
    h = stack_h(t)
    px = PX(s)
    a = smooth(seg(t, ZA + 0.1, ZA + 2.0))
    bp_nodes["alpha"].outputs[0].default_value = a
    for _nm in ("table", "plain"):
        bpy.data.objects[_nm].hide_render = a >= 0.999
    bp_nodes["lw"].outputs[0].default_value = 0.75 * px
    bp_nodes["fog"].outputs[0].default_value = 9.0 * s
    lg = math.log10(0.7 * s)
    Lv = math.floor(lg)
    fr = lg - Lv
    bp_nodes["sA"].outputs[0].default_value = 10.0 ** (Lv - 1)
    bp_nodes["aA"].outputs[0].default_value = 0.85 * (1 - fr)
    bp_nodes["sB"].outputs[0].default_value = 10.0 ** Lv
    bp_nodes["aB"].outputs[0].default_value = 0.85 * fr
    stack_nodes["pitch"].outputs[0].default_value = 0.022 * s
    _ramp.color_ramp.elements[0].color = (0.024 * a + 0.0015 * (1 - a), 0.064 * a + 0.0015 * (1 - a), 0.170 * a + 0.002 * (1 - a), 1)
    _ramp.color_ramp.elements[1].color = (0.0015 * a, 0.006 * a, 0.028 * a, 1)
    n = max(1, int(round(h / 1e-4)))
    if h >= HTOP - 0.5:
        n = 100_000_000
    rd_n.data.body = fmt(n)
    rd_h.data.body = fmt_h(h) if h > 0 else ""
    rd_u.location.x = 0.046 * (0.295 * len(fmt(n)) + 0.22)

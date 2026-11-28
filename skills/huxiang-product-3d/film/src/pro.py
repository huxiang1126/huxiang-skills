"""开场（v2，0–7.3 s）：一张便签，一支铅笔，画一台谁都画得出来的相机。
然后笔在字下面划一道线，切到第一幕那条自己画出来的线。帧号从 0 起，单独成段（out/frames*/pro）。"""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import lb
import common as C
from common import F, FPS, seg, smooth, smoother, lerp, vlerp

opts, _ = lb.args()
sc = lb.setup(opts, samples=64)
rng = random.Random(5)
T1 = 7.3
events = []

# ------------------------------------------------------------------ set：和第一幕同一张桌子、同一种纸、同一组灯
NW, NH = 0.150, 0.110
paper = C.paper_mat("paper1954")
C.sheet("note", -NW / 2, NW / 2, -NH / 2, NH / 2, paper)
lb.plane("table", 8, 8, loc=(0, 0, -0.0004), mat=C.table_mat())
lb.world_gradient((0.004, 0.004, 0.005), (0.012, 0.012, 0.014))
ctr = (0.0, -0.01, 0.04)
LP = float(opts.get("light", 0.17))
lb.softbox("key", (-0.95, 0.62, 0.40), ctr, 0.34, 0.24, 185 * LP, (1.0, 0.82, 0.60), spread=math.radians(110), visible=False)
lb.softbox("top", (0.12, -0.15, 1.15), (0.02, 0, 0), 1.3, 1.0, 17 * LP, (0.86, 0.93, 1.0), spread=math.radians(120), visible=False)
lb.softbox("fill", (0.75, -0.95, 0.34), ctr, 0.16, 0.9, 16 * LP, (1, 0.97, 0.94), visible=False)
lb.softbox("frontcard", (-0.35, -1.1, 0.25), ctr, 0.7, 0.3, 9 * LP, (1, 1, 1), visible=False)
graph = C.ink_mat("graphite", C.GRAPHITE, rough=0.38, sheen=0.35)
ink = C.ink_mat("ink", C.INK, rough=0.42)


# ------------------------------------------------------------------ 手画的线：每一笔都抖，拐角画过头
def wobble(pts, amp=0.0007, step=0.0016, seed=0):
    r = random.Random(seed)
    ph = [r.uniform(0, 6.28) for _ in range(6)]
    out = []
    s = 0.0
    for i in range(len(pts) - 1):
        a, b = Vector(pts[i]), Vector(pts[i + 1])
        n = max(2, int((b - a).length / step))
        d = (b - a).normalized() if (b - a).length > 0 else Vector((1, 0))
        nrm = Vector((-d.y, d.x))
        for j in range(n):
            p = a.lerp(b, j / n)
            w = amp * (math.sin(s * 95 + ph[0]) * 0.5 + math.sin(s * 230 + ph[1]) * 0.3 + math.sin(s * 41 + ph[2]) * 0.9)
            out.append((p.x + nrm.x * w, p.y + nrm.y * w))
            s += (b - a).length / n
    out.append(tuple(pts[-1]))
    return out


def circle(cx, cy, r, n=40, over=0.12, seed=0):
    r0 = random.Random(seed)
    a0 = r0.uniform(1.6, 2.4)
    pts = []
    for i in range(int(n * (1 + over)) + 1):
        a = a0 - i / n * 2 * math.pi
        rr = r * (1 + 0.07 * math.sin(i / n * 2 * math.pi * 1.5 + 1.0) + 0.02 * i / n)
        pts.append((cx + math.cos(a) * rr * 1.06, cy + math.sin(a) * rr * 0.95))
    return pts


DY = 0.012
STROKES = [
    wobble([(-0.043, 0.030 + DY), (0.044, 0.031 + DY), (0.0445, -0.004 + DY), (-0.042, -0.0035 + DY), (-0.0432, 0.0325 + DY)], seed=1),      # 机身
    wobble(circle(0.004, 0.012 + DY, 0.0118, seed=2), amp=0.00025, seed=2),                                                                      # 镜头
    wobble(circle(0.004, 0.012 + DY, 0.0058, n=26, seed=3), amp=0.0002, seed=3),                                                                 # 镜片
    wobble([(-0.035, 0.0225 + DY), (-0.022, 0.023 + DY), (-0.0222, 0.016 + DY), (-0.0352, 0.0162 + DY), (-0.0349, 0.0232 + DY)], amp=0.0004, seed=4),  # 取景窗
    wobble([(0.018, 0.0312 + DY), (0.0185, 0.0368 + DY), (0.031, 0.037 + DY), (0.0312, 0.031 + DY)], amp=0.0004, seed=5),                        # 快门钮
]
UL = wobble([(-0.047, -0.0335), (0.049, -0.0352)], amp=0.0006, seed=9)          # 字下面那道线
SPEED = 0.17
t = 0.62
plan = []                                  # (t0, t1, pts)
for i, pts in enumerate(STROKES):
    Lg = C.polyline_length(pts)
    d = Lg / SPEED
    o = C.stroke(f"dd{i}", pts, 0.00058, graph)
    C.draw_on(o, F(t), F(t + d))
    plan.append((t, t + d, pts))
    events.append(dict(t=t, kind="pencil", dur=d))
    t += d + 0.12
DOODLE_END = t
UL0 = 5.5
ULD = C.polyline_length(UL) / 0.06
ul = C.stroke("ul", UL, 0.00058, graph)
C.draw_on(ul, F(UL0), F(UL0 + ULD))
plan.append((UL0, UL0 + ULD, UL))
events.append(dict(t=UL0, kind="pencil", dur=min(ULD, T1 - UL0), long=True))
print("DOODLE_END", round(DOODLE_END, 2), "UL", round(UL0, 2), round(UL0 + ULD, 2))

S0 = "相机，你会这样画。"
SZ = 0.0100
w0 = C.cjk_width(S0, SZ)
C.cjk_line("p0", S0, SZ, (-w0 / 2, -0.0255), ink, F(2.9), per=2, events=events)


def along(pts, k):
    Lg = C.polyline_length(pts)
    s = k * Lg
    for i in range(len(pts) - 1):
        d = math.dist(pts[i], pts[i + 1])
        if s <= d or i == len(pts) - 2:
            u = min(max(s / d, 0.0), 1.0) if d > 0 else 0.0
            return Vector((lerp(pts[i][0], pts[i + 1][0], u), lerp(pts[i][1], pts[i + 1][1], u), 0.0))
        s -= d


def tip_at(tt):
    """笔尖位置：画的时候贴在线头上，提笔的时候走一小段弧。"""
    rest = Vector((0.085, -0.02, 0.03))
    if tt <= plan[0][0]:
        k = smoother(seg(tt, 0.0, plan[0][0]))
        p = rest.lerp(Vector((*plan[0][2][0], 0.0)), k)
        p.z += 0.012 * math.sin(k * math.pi)
        return p
    for i, (a, b, pts) in enumerate(plan):
        if a <= tt <= b:
            return along(pts, (tt - a) / (b - a))
        if i + 1 < len(plan) and b < tt < plan[i + 1][0]:
            k = smooth(seg(tt, b, plan[i + 1][0]))
            p = Vector((*pts[-1], 0.0)).lerp(Vector((*plan[i + 1][2][0], 0.0)), k)
            p.z += (0.004 + 0.02 * min(1.0, (plan[i + 1][0] - b) / 0.8)) * math.sin(k * math.pi)
            return p
    k = smooth(seg(tt, plan[-1][1], plan[-1][1] + 0.5))
    p = Vector((*plan[-1][2][-1], 0.0))
    p.z += 0.02 * k
    return p


# ------------------------------------------------------------------ pencil（和第一幕同一支）
def pencil():
    import bmesh
    from mathutils import Matrix
    lacquer = lb.principled("lacquer", (0.012, 0.085, 0.045), rough=0.22, **{"Coat Weight": 0.6})
    wood = lb.principled("wood", (0.62, 0.42, 0.25), rough=0.7)
    lead = lb.principled("lead", (0.03, 0.03, 0.035), rough=0.3, metal=0.4)
    R, Lb, Lc = 0.0037, 0.158, 0.019
    root = lb.link(bpy.data.objects.new("pencil", None))
    for nm, mat, kw, smooth_ in (
        ("body", lacquer, dict(segments=6, radius1=R, radius2=R, depth=Lb, matrix=Matrix.Translation((0, 0, Lb / 2 + Lc))), False),
        ("wood", wood, dict(segments=24, radius1=0.0011, radius2=R * 0.93, depth=Lc - 0.004, matrix=Matrix.Translation((0, 0, (Lc - 0.004) / 2 + 0.004))), True),
        ("lead", lead, dict(segments=16, radius1=0.00012, radius2=0.0011, depth=0.004, matrix=Matrix.Translation((0, 0, 0.002))), True),
    ):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, **kw)
        me = bpy.data.meshes.new("pencil_" + nm); bm.to_mesh(me); bm.free(); me.materials.append(mat)
        o = lb.link(bpy.data.objects.new("pencil_" + nm, me))
        o.parent = root
        for poly in me.polygons:
            poly.use_smooth = smooth_
    return root


pen = pencil()
pen.rotation_mode = "QUATERNION"
prev = None
for f in range(-1, F(T1) + 2):
    tt = f / FPS
    p = tip_at(tt)
    # 握笔的手在右下方：笔杆朝右、朝镜头、朝上；跟着笔尖的位置略微转
    d = Vector((0.42 + 1.6 * p.x, -0.50 + 1.2 * p.y, 0.76)).normalized()
    q = d.to_track_quat("Z", "Y")
    if prev is not None and prev.dot(q) < 0:
        q.negate()
    prev = q.copy()
    pen.location = p + Vector((0, 0, 0.00012))
    pen.rotation_quaternion = q
    pen.keyframe_insert("location", frame=f)
    pen.keyframe_insert("rotation_quaternion", frame=f)
C.set_interp(pen, "LINEAR")


# ------------------------------------------------------------------ cameras
def orbit(az, el, dist, target):
    return Vector(target) + Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))) * dist


CUT = 5.3


def cam_a(tt):
    k = smooth(seg(tt, 0.0, CUT))
    tgt = Vector((0.004, lerp(0.004, -0.002, k), 0.0))
    loc = orbit(math.radians(lerp(-97, -93, k)), math.radians(lerp(60, 56, k)), lerp(0.46, 0.40, k), tgt)
    return dict(loc=loc, target=tgt, lens=85, fstop=9.0, roll=math.radians(lerp(2.5, 1.2, k)))


def cam_b(tt):
    hx = along(UL, seg(tt, UL0, UL0 + ULD))
    tgt = Vector((hx.x + 0.010 - 0.006 * seg(tt, CUT, T1), hx.y + 0.0012, 0.0))
    if tt < UL0:
        tgt = Vector((UL[0][0] + 0.010, UL[0][1] + 0.0012, 0.0))
    loc = orbit(math.radians(-112), math.radians(40), 0.125, tgt)
    return dict(loc=loc, target=tgt, lens=100, fstop=5.6)


cams = {}
for name, fn, a, b in (("a", cam_a, 0.0, CUT), ("b", cam_b, CUT, T1)):
    cam = C.new_camera("camp_" + name)
    C.bake_camera(cam, fn, F(a) - 1, F(b) + 1)
    cams[name] = cam
events.append(dict(t=CUT, kind="cut"))
sc.render.use_motion_blur = not opts.get("nomb")
sc.render.motion_blur_shutter = 0.45


def per_frame(f):
    tt = f / FPS
    sc.view_settings.exposure = float(opts.get("exposure", 0.0)) - 5.0 * (1 - smooth(seg(tt, 0.0, 0.5)))


C.dump_events("pro", events)
C.render_range("pro", 0, F(T1) - 1, per_frame=per_frame, opts=opts, cam_for=lambda f: cams["a"] if f / FPS < CUT else cams["b"])

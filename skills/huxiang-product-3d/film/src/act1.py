"""第一幕 · 有图纸（0–24 s）
分镜（绝对秒）：
 0.0– 1.7  S1a 贴着纸面的微距：一根中心线从镜头脚下画向远处
 1.7        红章砸下（WETZLAR 1954），切俯视
 1.7– 5.0  S1b 俯视长焦：三视图逐笔画出，越画越快；纸上落第一句
 5.0–14.0  S2  零件按工序落到俯视图上，镜头螺旋下降、焦距缩短；计数 000→320
             插入微距：9.3–10.5 速度盘滚花一圈落位；12.1–13.2 镜头刻字一字一字落在环上
14.0–18.2  S3  主视角停住，一条灯带扫过铬面；第二句
18.2–19.6  S4  快门钮微距，自己按下去
19.6–21.6  S5  回主视角，第三句
21.6–24.0  S6  推进镜头前组，入黑
"""
import json, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Quaternion, Vector
import lb
import common as C
from common import F, FPS, seg, smooth, smoother, ease_out, ease_in, lerp, vlerp

opts, _ = lb.args()
sc = lb.setup(opts, samples=64)
random.seed(11)
T0, T1 = C.ACTS["a1"]
events = []

AX = (0.003, 0.0325)           # 镜头光轴 (x, z)
SHEET = (-0.267, 0.327, -0.200, 0.220)
EL_Y = 0.085                   # 正视图、侧视图的基线
SIDE_X = 0.150 + 0.064

# ------------------------------------------------------------------ set
paper = C.paper_mat("paper1954")
C.sheet("sheet", *SHEET, paper)
tbl = C.table_mat()
lb.plane("table", 8, 8, loc=(0, 0, -0.0004), mat=tbl)
tape = lb.principled("tape", (0.78, 0.70, 0.5), rough=0.35, **{"Alpha": 0.82})
for sx in (0, 1):
    for sy in (2, 3):
        o = lb.plane(f"tape{sx}{sy}", 0.05, 0.019, loc=(SHEET[sx], SHEET[sy], 0.00012), rot=(0, 0, math.radians(45 if (sx + sy) % 2 else -45)), mat=tape)

lb.world_gradient((0.004, 0.004, 0.005), (0.012, 0.012, 0.014))
ctr = (0.0, -0.01, 0.04)
LP = float(opts.get("light", 0.17))
key = lb.softbox("key", (-0.95, 0.62, 0.40), ctr, 0.34, 0.24, 185 * LP, (1.0, 0.82, 0.60), spread=math.radians(110), visible=False)
top = lb.softbox("top", (0.12, -0.15, 1.15), (0.02, 0, 0), 1.3, 1.0, 17 * LP, (0.86, 0.93, 1.0), spread=math.radians(120), visible=False)
fill = lb.softbox("fill", (0.75, -0.95, 0.34), ctr, 0.16, 0.9, 16 * LP, (1, 0.97, 0.94), visible=False)
frontcard = lb.softbox("frontcard", (-0.35, -1.1, 0.25), ctr, 0.7, 0.3, 9 * LP, (1, 1, 1), visible=False)
sweep = lb.softbox("sweep", (-1.2, -0.25, 0.55), (-1.2, -0.02, 0.04), 0.07, 1.3, 0, (1.0, 0.95, 0.88), visible=False)
for f, x in ((F(14.2), -0.9), (F(17.6), 0.9)):
    sweep.location.x = x
    sweep.keyframe_insert("location", frame=f)
for f, e in ((F(14.1), 0), (F(14.5), 46 * LP), (F(17.2), 46 * LP), (F(17.7), 0)):
    sweep.data.energy = e
    sweep.data.keyframe_insert("energy", frame=f)

# ------------------------------------------------------------------ leica + materials
parts = lb.import_leica()


def fix_materials():
    for m in bpy.data.materials:
        if not m.node_tree:
            continue
        N, L = m.node_tree.nodes, m.node_tree.links
        b = N.get("Principled BSDF")
        if not b:
            continue
        if m.name == "Black vulcanite leatherette":
            for n in [n for n in N if n.type in ("TEX_IMAGE", "NORMAL_MAP", "BUMP", "MAPPING", "TEX_COORD")]:
                N.remove(n)
            b.inputs["Base Color"].default_value = (0.010, 0.010, 0.011, 1)
            b.inputs["Roughness"].default_value = 0.64
            b.inputs["Specular IOR Level"].default_value = 0.22
            tc = N.new("ShaderNodeTexCoord")
            v = lb.node(N, "ShaderNodeTexVoronoi")
            lb.setin(v, Scale=1500.0, Randomness=1.0)
            L.new(tc.outputs["Object"], v.inputs["Vector"])
            bump = N.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.55
            bump.inputs["Distance"].default_value = 0.00012
            bump.invert = True
            L.new(v.outputs["Distance"], bump.inputs["Height"])
            L.new(bump.outputs[0], b.inputs["Normal"])
        elif m.name == "Satin silver chrome":
            b.inputs["Base Color"].default_value = (0.78, 0.79, 0.80, 1)
            b.inputs["Metallic"].default_value = 1.0
            tc = N.new("ShaderNodeTexCoord")
            n = lb.node(N, "ShaderNodeTexNoise")
            lb.setin(n, Scale=260.0, Detail=3.0)
            L.new(tc.outputs["Object"], n.inputs["Vector"])
            r = lb.node(N, "ShaderNodeMapRange")
            lb.setin(r, From_Min=0.3, From_Max=0.7, To_Min=0.248, To_Max=0.266)
            L.new(n.outputs["Fac"], r.inputs["Value"])
            L.new(r.outputs[0], b.inputs["Roughness"])
            n2 = lb.node(N, "ShaderNodeTexNoise")
            lb.setin(n2, Scale=9000.0, Detail=1.0)
            L.new(tc.outputs["Object"], n2.inputs["Vector"])
            bump = N.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.035
            bump.inputs["Distance"].default_value = 0.00002
            L.new(n2.outputs["Fac"], bump.inputs["Height"])
            L.new(bump.outputs[0], b.inputs["Normal"])
        elif m.name == "Polished machined edges":
            b.inputs["Base Color"].default_value = (0.84, 0.85, 0.86, 1)
            b.inputs["Metallic"].default_value = 1.0
            b.inputs["Roughness"].default_value = 0.12
        elif m.name in ("Summicron front glass coating", "Coated optical glass", "Subtle violet inner optics", "Rangefinder inner optical reflection"):
            b.inputs["Metallic"].default_value = 0.0
            b.inputs["Roughness"].default_value = 0.03
            b.inputs["Base Color"].default_value = (0.004, 0.005, 0.008, 1)
            b.inputs["IOR"].default_value = 1.7
            film = {"Summicron front glass coating": 380.0, "Subtle violet inner optics": 300.0}.get(m.name, 0.0)
            for k, v in (("Thin Film Thickness", film), ("Thin Film IOR", 1.38), ("Coat Weight", 0.6), ("Coat Roughness", 0.02)):
                if k in b.inputs:
                    b.inputs[k].default_value = v


fix_materials()

meta = []
for o in parts:
    lo, hi = lb.bounds([o])
    c = (lo + hi) / 2
    meta.append(dict(o=o, name=o.name, c=c, size=(hi - lo), lo=lo, hi=hi))


def classify(p):
    n, c, s = p["name"].lower(), p["c"], p["size"]
    rad = math.hypot(c.x - AX[0], c.z - AX[1])
    if any(k in n for k in ("engraving", "script", "model and serial", "maker", "origin")) and c.z > 0.07:
        return "engrave"
    if "bottom removable" in n:
        return "base"
    if "one-piece chrome chassis" in n:
        return "chassis"
    if c.y < -0.0165 and rad < 0.031:
        return "lens"
    if c.z > 0.0768:
        return "top"
    if c.z > 0.052:
        return "housing"
    return "body"


for p in meta:
    p["stage"] = classify(p)
stages = {}
for p in meta:
    stages.setdefault(p["stage"], []).append(p)
print("STAGES", {k: len(v) for k, v in stages.items()})


def ang(p, cx, cy, a="x", b="y"):
    return math.atan2(getattr(p["c"], b) - cy, getattr(p["c"], a) - cx)


def schedule(group, t0, t1, accel=1.6):
    """把一组零件排进 t0..t1，越排越密。"""
    n = len(group)
    for i, p in enumerate(group):
        k = (i / max(n - 1, 1)) ** (1 / accel) if n > 1 else 0
        p["t"] = lerp(t0, t1, k)


# 工序内的顺序
stages["base"][0]["t"] = 5.0
stages["chassis"][0]["t"] = 5.45
body = sorted(stages["body"], key=lambda p: (-p["size"].x * p["size"].z, p["c"].y))
schedule(body, 6.0, 7.0)
housing = sorted(stages["housing"], key=lambda p: (-(p["size"].x > 0.1), p["c"].x, p["c"].z))
schedule(housing, 7.05, 8.75)
# 顶面：先卷片扳手一组（x<-0.04），再速度盘，再热靴、小螺丝，最后倒片钮
topp = stages["top"]
xs = sorted(set(round(p["c"].x, 3) for p in topp))
dial_c = None
knurl_speed = [p for p in topp if "shutter speed dial knurl" in p["name"].lower()]
knurl_rew = [p for p in topp if "rewind knob knurl" in p["name"].lower()]
dcx = sum(p["c"].x for p in knurl_speed) / len(knurl_speed)
dcy = sum(p["c"].y for p in knurl_speed) / len(knurl_speed)
rcx = sum(p["c"].x for p in knurl_rew) / len(knurl_rew)
rcy = sum(p["c"].y for p in knurl_rew) / len(knurl_rew)
DIAL = (dcx, dcy)
REW = (rcx, rcy)
print("DIAL", DIAL, "REW", REW)
near = lambda p, c, r: math.hypot(p["c"].x - c[0], p["c"].y - c[1]) < r
g_dial = [p for p in topp if near(p, DIAL, 0.0125)]
g_rew = [p for p in topp if near(p, REW, 0.0125) and p not in g_dial]
g_left = [p for p in topp if p["c"].x < DIAL[0] - 0.0125 and p not in g_dial and p not in g_rew]
g_mid = [p for p in topp if p not in g_dial and p not in g_rew and p not in g_left]
g_left.sort(key=lambda p: (p["c"].z, p["c"].x))
schedule(g_left, 8.8, 9.3, 1.0)
d_core = sorted([p for p in g_dial if p not in knurl_speed and p["size"].x > 0.006], key=lambda p: p["c"].z)
d_small = sorted([p for p in g_dial if p not in knurl_speed and p["size"].x <= 0.006], key=lambda p: ang(p, *DIAL))
knurl_speed.sort(key=lambda p: ang(p, *DIAL))
schedule(d_core, 9.35, 9.55, 1.0)
schedule(knurl_speed, 9.6, 10.15, 1.0)
schedule(d_small, 10.05, 10.5, 1.0)
g_mid.sort(key=lambda p: (p["c"].x, p["c"].z))
schedule(g_mid, 10.5, 10.85, 1.0)
r_core = sorted([p for p in g_rew if p not in knurl_rew], key=lambda p: p["c"].z)
knurl_rew.sort(key=lambda p: ang(p, *REW))
schedule(r_core, 10.85, 11.0, 1.0)
schedule(knurl_rew, 10.95, 11.3, 1.0)
# 镜头：大件由卡口往前，一环一环旋上去；小件（刻字、刻度）绕着光轴一个一个落
lens = stages["lens"]
l_big = sorted([p for p in lens if max(p["size"].x, p["size"].z) > 0.012], key=lambda p: -p["c"].y)
l_small = [p for p in lens if p not in l_big]
l_small.sort(key=lambda p: (round(-p["c"].y / 0.012), -math.atan2(p["c"].z - AX[1], p["c"].x - AX[0])))
schedule(l_big, 11.3, 12.2, 1.2)
schedule(l_small, 12.15, 13.25, 1.0)
schedule(sorted(stages["engrave"], key=lambda p: p["c"].x), 13.35, 13.8, 1.0)
END_LAND = 14.0


def land(p):
    o, c, st = p["o"], p["c"], p["stage"]
    n = p["name"].lower()
    f1 = F(p["t"])
    big = max(p["size"]) > 0.03
    dur = 15 if big else (9 if "knurl" in n or max(p["size"]) < 0.006 else 12)
    f0 = f1 - dur
    off = Vector((0, 0, 0.26))
    spin = None
    if st == "lens":
        off = Vector((random.uniform(-.004, .004), -0.24, random.uniform(-.004, .004)))
        if max(p["size"].x, p["size"].z) > 0.012 and math.hypot(o.matrix_world.translation.x - AX[0], o.matrix_world.translation.z - AX[1]) < 0.0015:
            spin = Quaternion((0, 1, 0), math.radians(150))
        elif max(p["size"]) < 0.012:
            a = math.atan2(c.z - AX[1], c.x - AX[0])
            off = Vector((math.cos(a) * 0.02, -0.07, math.sin(a) * 0.02))
    elif "knurl" in n:
        cc = DIAL if "speed" in n else REW
        a = math.atan2(c.y - cc[1], c.x - cc[0])
        off = Vector((math.cos(a) * 0.035, math.sin(a) * 0.035, 0.045))
    elif st in ("body", "housing") and c.y < -0.0165 and p["size"].x < 0.1:
        off = Vector((0, -0.22, 0.02))
    elif st in ("body", "housing") and c.y > 0.0165 and p["size"].x < 0.12:
        off = Vector((0, 0.22, 0.03))
    elif st == "top" and max(p["size"]) < 0.006:
        off = Vector((random.uniform(-.01, .01), random.uniform(-.01, .01), 0.09))
    elif st == "engrave":
        off = Vector((0, 0, 0.05))
    else:
        off = Vector((random.uniform(-.015, .015), random.uniform(-.015, .015), 0.24 + random.uniform(0, .06)))
    o.rotation_mode = "QUATERNION"
    loc1 = o.location.copy()
    q1 = o.rotation_quaternion.copy()
    tilt = Quaternion(Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-.3, .3))).normalized(), math.radians(random.uniform(4, 11)))
    q0 = (spin @ q1) if spin else ((tilt @ q1) if (st not in ("lens",) and max(p["size"]) > 0.008 and "knurl" not in n) else q1)
    o.location = loc1 + off
    o.rotation_quaternion = q0
    o.keyframe_insert("location", frame=f0)
    o.keyframe_insert("rotation_quaternion", frame=f0)
    o.location = loc1
    o.rotation_quaternion = q1
    o.keyframe_insert("location", frame=f1)
    o.keyframe_insert("rotation_quaternion", frame=f1)
    for fc in C.fcurves_of(o):
        for k in fc.keyframe_points:
            k.interpolation = "QUART" if big else "CUBIC"
            k.easing = "EASE_OUT"
    C.appear(o, f0)
    p["f1"] = f1
    mats = [m.name for m in o.data.materials if m]
    events.append(dict(t=f1 / FPS, kind="land", stage=st, size=round(max(p["size"]) * 1000, 1), mat=mats[0] if mats else "", x=round(c.x, 3)))


for p in meta:
    land(p)
land_frames = sorted(p["f1"] for p in meta)

# ------------------------------------------------------------------ the drawing
graph = C.ink_mat("graphite", C.GRAPHITE, rough=0.38, sheen=0.35)
graph_thin = C.ink_mat("graphite_thin", (0.06, 0.06, 0.07), rough=0.45, sheen=0.2)
redink = C.ink_mat("redink", (0.50, 0.018, 0.008), rough=0.5)
construct = C.ink_mat("construct", (0.36, 0.10, 0.06), rough=0.6)
ink = C.ink_mat("ink", C.INK, rough=0.42)

OUTL = json.load(open(os.path.join(lb.ASSETS, "outlines.json")))
part_stage_rank = {}
order_rank = {"base": 0, "chassis": 1, "body": 2, "housing": 3, "top": 4, "lens": 5, "engrave": 6}
for i, p in enumerate(meta):
    part_stage_rank[i] = (order_rank[p["stage"]], p["t"])


def to_sheet(view, pt):
    if view == "plan":
        return (pt[0], pt[1])
    if view == "front":
        return (pt[0], EL_Y + pt[1])
    return (SIDE_X + pt[0], EL_Y + pt[1])


# 中心线：第一笔，贴纸面微距看它射向远处
cl = C.stroke("center_x", [(-0.258, 0.0), (0.312, 0.0)], 0.00034, graph)
C.draw_on(cl, F(0.3), F(1.95))          # 先按人手的速度画 6 cm/s，切镜之后才飞出去
cl.data.bevel_factor_end = 0.06 * 1.4 / 0.57
cl.data.keyframe_insert("bevel_factor_end", frame=F(1.7))
C.set_interp(cl.data, "LINEAR")
events.append(dict(t=0.25, kind="pencil", dur=1.3, long=True))
cl2 = C.stroke("center_lens", [(AX[0], -0.185), (AX[0], 0.205)], 0.00022, construct)
C.draw_on(cl2, F(1.85), F(2.25))
cl3 = C.stroke("center_el", [(-0.1, EL_Y + AX[1]), (0.26, EL_Y + AX[1])], 0.00022, construct)
C.draw_on(cl3, F(2.0), F(2.4))
events.append(dict(t=1.85, kind="pencil", dur=0.5))

# 轮廓：粗线先行
tcur = 2.1
for view in ("plan", "front", "side"):
    for s in OUTL[view]["silhouette"]:
        pts = [to_sheet(view, q) for q in s]
        L = C.polyline_length(pts, True)
        if L < 0.02:
            continue
        o = C.stroke(f"sil_{view}", pts, 0.00062, graph, closed=True)
        d = 0.35 + L * 1.1
        C.draw_on(o, F(tcur), F(tcur + d))
        events.append(dict(t=tcur, kind="pencil", dur=d))
        tcur += 0.22
# 细部：按零件落位的次序画，越画越快
det = []
for view in ("plan", "front", "side"):
    for s in OUTL[view]["strokes"]:
        pm = meta[s["part"]]
        if view == "front" and pm["c"].y > 0.012:
            continue
        if view == "plan" and pm["c"].z < 0.02 and pm["stage"] != "base":
            continue
        det.append((part_stage_rank[s["part"]], view, s))
det.sort(key=lambda d: d[0])
n = len(det)
DT0, DT1 = 2.7, 4.85
for i, (_, view, s) in enumerate(det):
    pts = [to_sheet(view, q) for q in s["pts"]]
    L = C.polyline_length(pts, True)
    k = (i / (n - 1)) ** 0.62
    t = lerp(DT0, DT1, k)
    o = C.stroke(f"d_{view}_{i}", pts, 0.00027, graph_thin, closed=True, res=0)
    C.draw_on(o, F(t), F(t) + max(2, int(L * 260)))
events.append(dict(t=DT0, kind="pencil_flurry", dur=DT1 - DT0, n=n))
print("STROKES", n)


def dim(a, b, off, label, t, vertical=False):
    """尺寸线：两端短界线 + 数字。"""
    if vertical:
        x = a[0] + off
        o1 = C.stroke("dim", [(x, a[1]), (x, b[1])], 0.00016, graph_thin, res=0)
        e1 = C.stroke("dim", [(a[0] + off * 0.25, a[1]), (x + 0.003, a[1])], 0.00016, graph_thin, res=0)
        e2 = C.stroke("dim", [(b[0] + off * 0.25, b[1]), (x + 0.003, b[1])], 0.00016, graph_thin, res=0)
        tx = C.text_obj("dimt", label, C.DIN, 0.0062, (x + 0.0022, (a[1] + b[1]) / 2 - 0.004), math.pi / 2, graph, align="LEFT")
        tx.location.x = x - 0.0016
    else:
        y = a[1] + off
        o1 = C.stroke("dim", [(a[0], y), (b[0], y)], 0.00016, graph_thin, res=0)
        e1 = C.stroke("dim", [(a[0], a[1] + off * 0.25), (a[0], y + 0.003)], 0.00016, graph_thin, res=0)
        e2 = C.stroke("dim", [(b[0], b[1] + off * 0.25), (b[0], y + 0.003)], 0.00016, graph_thin, res=0)
        tx = C.text_obj("dimt", label, C.DIN, 0.0062, ((a[0] + b[0]) / 2, y + 0.0016), 0, graph, align="CENTER")
    for o in (e1, e2):
        C.draw_on(o, F(t), F(t) + 3)
    C.draw_on(o1, F(t) + 2, F(t) + 8)
    C.appear(tx, F(t) + 8)


dim((-0.0751, EL_Y + 0.0851), (0.0751, EL_Y + 0.0851), 0.014, "150", 4.0)
dim((SIDE_X + 0.0232, EL_Y), (SIDE_X + 0.0232, EL_Y + 0.0851), 0.014, "85", 4.25, vertical=True)
dim((SIDE_X - 0.0641, EL_Y), (SIDE_X + 0.0232, EL_Y), -0.014, "87", 4.5)

# 标题栏（右下）
TB = (0.196, 0.315, -0.188, -0.142)
for i, pts in enumerate([[(TB[0], TB[2]), (TB[1], TB[2]), (TB[1], TB[3]), (TB[0], TB[3])], ]):
    o = C.stroke("tb", pts, 0.0003, graph, closed=True)
    C.draw_on(o, F(3.3), F(3.9))
o = C.stroke("tb_h", [(TB[0], -0.166), (TB[1], -0.166)], 0.0002, graph_thin, res=0)
C.draw_on(o, F(3.8), F(4.0))
o = C.stroke("tb_v", [(0.258, TB[2]), (0.258, -0.166)], 0.0002, graph_thin, res=0)
C.draw_on(o, F(3.9), F(4.05))
for body, size, loc, t in (("M 3", 0.016, (0.202, -0.161), 4.05), ("MASSSTAB  1 : 1", 0.0046, (0.200, -0.181), 4.2), ("BLATT  1 / 1", 0.0046, (0.262, -0.181), 4.3), ("WETZLAR", 0.0046, (0.262, -0.1535), 4.15), ("TEILE", 0.0046, (0.262, -0.1605), 4.4)):
    C.appear(C.text_obj("tbt", body, C.DIN, size, loc, 0, graph), F(t))
tb_count = C.text_obj("tb_count", "320", C.DIN, 0.0046, (0.283, -0.1605), 0, graph)
C.appear(tb_count, F(4.45))

# 红章：砸下来
ST = (-0.236, 0.172)
st_objs = [C.text_obj("stamp_t", "WETZLAR  1954", C.DIN, 0.0155, (ST[0] + 0.006, ST[1] + 0.0052), 0, redink, spacing=1.08)]
st_w, st_h = 0.098, 0.0215
st_objs.append(C.stroke("stamp_box", [(ST[0], ST[1]), (ST[0] + st_w, ST[1]), (ST[0] + st_w, ST[1] + st_h), (ST[0], ST[1] + st_h)], 0.0009, redink, closed=True))
pivot = Vector((ST[0] + st_w / 2, ST[1] + st_h / 2, 0))
for o in st_objs:
    th = math.radians(-5.5)
    rq = Quaternion((0, 0, 1), th)
    o.location = pivot + rq @ (o.location - pivot)
    o.rotation_euler = (0, 0, th)
    C.appear(o, F(1.7))
events.append(dict(t=1.7, kind="stamp"))

# 计数（纸左侧）
cnt_label = C.text_obj("cnt_label", "TEILE · 零件", C.SONGTI, 0.0058, (-0.236, 0.012), 0, graph)
C.appear(cnt_label, F(4.7))
cnt = C.text_obj("cnt", "000", C.DIN, 0.034, (-0.2375, -0.0215), 0, redink, spacing=1.04)
C.appear(cnt, F(4.7))
cnt_of = C.text_obj("cnt_of", "/ 320", C.DIN, 0.011, (-0.189, -0.0215), 0, graph)
C.appear(cnt_of, F(4.7))

# 三句话：躺在纸上，图纸下方居中
S1, S2, S3 = "每一个零件，都有一张图纸。", "320 个零件。没有一个会看。", "合在一起，它看见了。"
SZ = 0.0142
act1_lines = []
for body, y, t, per in ((S1, -0.110, 3.35, 2), (S2, -0.140, 15.0, 2), (S3, -0.170, 19.75, 3)):
    w = C.cjk_width(body, SZ)
    objs, _ = C.cjk_line("s", body, SZ, (AX[0] - w / 2, y), ink, F(t), per=per, events=events)
    act1_lines += objs

# ---- 尾声（82.5–87 s）：同一张纸、同一台相机。前三句收起，换成最后两句。
V2 = bool(opts.get("v2"))
CODA0, CODA1 = 82.5, (91.7 if V2 else 87.0)
PEN0 = 87.0                    # v2：切到那支铅笔
SHUT = 90.55 if V2 else 86.0   # 最后那一声快门
coda_events = []
for o in act1_lines:
    C.vanish(o, F(60.0))
K1, K2 = "这支片子里，没有摄影机。", ("每一帧，都是我画的。" if V2 else "每一帧，都是写出来的。")
KS = 0.0098
KST = 2.2
for body, y, t, per in ((K1, -0.120, 83.1, 2), (K2, -0.146, 84.6 if V2 else 84.5, 2)):
    w = C.cjk_width(body, KS)
    objs, _ = C.cjk_line("k", body, KS, (AX[0] - w / 2, y), ink, F(t), per=per, events=coda_events)
    for o in objs:
        o.scale = (1, KST, 1)
SIGT = 85.75 if V2 else 85.25
sig = C.text_obj("sig", "Claude", C.DIDOT, 0.0086, (AX[0] + C.cjk_width(K2, KS) / 2 - 0.027, -0.169), 0, redink, spacing=1.05)
sig.scale = (1, KST, 1)
C.appear(sig, F(SIGT))
coda_events.append(dict(t=SIGT, kind="sign"))
PEN_YAW = math.radians(float(opts.get("penyaw", 16.0)))
if V2:
    K3, K4 = "笔还在桌上。", "下一张，谁来画？"
    pc = (float(opts.get("kx", 0.168)), float(opts.get("ky", -0.046)))
    KS2 = 0.0122
    for body, dy, t, per in ((K3, 0.0, 87.5, 2), (K4, -0.033, 88.75, 3)):
        w = C.cjk_width(body, KS2)
        cs_, sn_ = math.cos(PEN_YAW), math.sin(PEN_YAW)
        x0, y0 = -w / 2, dy
        objs, _ = C.cjk_line("k2", body, KS2, (pc[0] + x0 * cs_ - y0 * sn_, pc[1] + x0 * sn_ + y0 * cs_), ink, F(t), per=per, rot_z=PEN_YAW, events=coda_events)
        for o in objs:
            o.scale = (1, KST, 1)
    coda_events.append(dict(t=PEN0, kind="cut"))

# 铅笔：人画的图，笔还在纸上
def pencil(loc, yaw):
    import bmesh
    lacquer = lb.principled("lacquer", (0.012, 0.085, 0.045), rough=0.22, **{"Coat Weight": 0.6})
    wood = lb.principled("wood", (0.62, 0.42, 0.25), rough=0.7)
    lead = lb.principled("lead", (0.03, 0.03, 0.035), rough=0.3, metal=0.4)
    bm = bmesh.new()
    R, Lb, Lc = 0.0037, 0.158, 0.019
    bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=R, radius2=R, depth=Lb, matrix=__import__("mathutils").Matrix.Translation((0, 0, Lb / 2 + Lc)))
    me = bpy.data.meshes.new("pencil_body"); bm.to_mesh(me); bm.free(); me.materials.append(lacquer)
    body = bpy.data.objects.new("pencil_body", me)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.0011, radius2=R * 0.93, depth=Lc - 0.004, matrix=__import__("mathutils").Matrix.Translation((0, 0, (Lc - 0.004) / 2 + 0.004)))
    me = bpy.data.meshes.new("pencil_wood"); bm.to_mesh(me); bm.free(); me.materials.append(wood)
    cone = bpy.data.objects.new("pencil_wood", me)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.00012, radius2=0.0011, depth=0.004, matrix=__import__("mathutils").Matrix.Translation((0, 0, 0.002)))
    me = bpy.data.meshes.new("pencil_lead"); bm.to_mesh(me); bm.free(); me.materials.append(lead)
    tip = bpy.data.objects.new("pencil_lead", me)
    root = bpy.data.objects.new("pencil", None)
    for o in (root, body, cone, tip):
        lb.link(o)
    for o in (body, cone, tip):
        o.parent = root
        for poly in o.data.polygons:
            poly.use_smooth = o is not body
    root.rotation_euler = (math.radians(90), math.radians(30), yaw)
    root.location = (loc[0], loc[1], R * 0.866 + 0.0002)
    return root


pencil((0.232, -0.085), math.radians(-28))

# ------------------------------------------------------------------ cameras
HERO = dict(az=math.radians(-103), el=math.radians(31), dist=0.76, lens=85, target=Vector((0.004, -0.068, 0.018)))


def orbit(az, el, dist, target):
    return Vector(target) + Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))) * dist


def cam_macro_line(t):
    tx = -0.242 + 0.04 * max(t - 0.3, 0.0)
    tgt = Vector((tx, 0.0006, 0.0))
    loc = orbit(math.radians(-112), math.radians(40), 0.125, tgt)
    return dict(loc=loc, target=tgt, lens=100, fstop=5.6)


def cam_top(t):
    """俯视 → 螺旋下降到主视角。"""
    k0 = smoother(seg(t, 1.95, 3.5))
    k = smoother(seg(t, 5.0, 11.6))
    az = lerp(math.radians(-90), HERO["az"], k) + math.radians(7.0) * smooth(seg(t, 13.0, 21.6))
    el = lerp(math.radians(89.2), HERO["el"], k ** 0.85)
    dist = lerp(lerp(0.86, 2.74, k0) + 0.06 * seg(t, 1.7, 5.2), HERO["dist"], k)
    lens = lerp(135, HERO["lens"], k)
    tgt = vlerp(vlerp((-0.187, 0.181, 0.0), (0.03, 0.008, 0.0), k0), HERO["target"], k)
    if 14.0 <= t:
        kk = seg(t, 14.0, 21.6)
        dist *= lerp(1.0, 0.93, smooth(kk))
    loc = orbit(az, el, dist, tgt)
    # 红章砸下那一下的抖动
    sh = t - 1.7
    if 0 <= sh < 0.3:
        a = math.exp(-sh * 16) * 0.0035
        loc += Vector((math.sin(sh * 90) * a, math.cos(sh * 70) * a, 0))
    upv = Vector((0, 1, 0)).lerp(Vector((0, 0, 1)), smooth(seg(k, 0.0, 0.45))).normalized()
    s = dict(loc=loc, target=tgt, lens=lens, up=upv)
    s["fstop"] = lerp(22, 13, seg(k, 0.25, 1.0))
    s["focus"] = lerp((loc - tgt).length, (loc - Vector((0.003, -0.066, 0.03))).length, smooth(seg(k, 0.1, 0.5)))
    return s


def cam_dial(t):
    k = seg(t, 9.3, 10.5)
    c = Vector((DIAL[0], DIAL[1], 0.0815))
    loc = c + Vector((lerp(-0.05, -0.03, k), -0.125, lerp(0.075, 0.064, k)))
    return dict(loc=loc, target=c, lens=100, fstop=14.0)


def cam_ring(t):
    k = seg(t, 12.1, 13.25)
    c = Vector((AX[0], -0.0625, AX[1]))
    loc = c + Vector((lerp(-0.05, -0.036, k), -0.12, lerp(0.03, 0.022, k)))
    return dict(loc=loc, target=c + Vector((0, 0, 0.004)), lens=100, fstop=9.0)


btn = next(p for p in meta if p["name"].lower().startswith("shutter button"))
BT = btn["c"].copy()


def cam_button(t):
    k = seg(t, 18.2, 19.6)
    loc = BT + Vector((lerp(0.045, 0.034, k), -0.125, lerp(0.058, 0.05, k)))
    return dict(loc=loc, target=BT + Vector((0, 0, -0.002)), lens=100, fstop=13.0)


def cam_push(t):
    """主视角 → 对准前组 → 钻进玻璃。"""
    k = smoother(seg(t, 21.6, 24.0))
    h = cam_top(21.6)
    front = Vector((AX[0], -0.066, AX[1]))
    end = Vector((AX[0], -0.0665, AX[1]))
    loc = vlerp(h["loc"], end, ease_in(k, 1.6) * 0.0 + k)
    tgt = vlerp(h["target"], (AX[0], 0.0, AX[1]), smooth(seg(k, 0.0, 0.7)))
    return dict(loc=loc, target=tgt, lens=lerp(h["lens"], 50, k), fstop=lerp(13, 2.8, k), focus=max((front - loc).length, 0.02))


def cam_pencil(t):
    k = smooth(seg(t, PEN0, SHUT))
    tgt = Vector((pc[0] + 0.024, pc[1] - 0.028, 0.0))
    d = Vector((-math.sin(PEN_YAW), math.cos(PEN_YAW), 0.0))
    loc = tgt - d * lerp(0.43, 0.405, k) + Vector((0, 0, lerp(0.122, 0.116, k)))
    return dict(loc=loc, target=tgt, lens=float(opts.get("penlens", 85)), fstop=5.6, focus=(loc - Vector((pc[0], pc[1] - 0.02, 0.0))).length)


def cam_coda(t):
    k = smooth(seg(t, CODA0, 87.0 if V2 else 86.0))
    tgt = Vector((AX[0], -0.085, 0.034))
    loc = Vector((AX[0] + lerp(0.035, 0.012, k), lerp(-0.61, -0.565, k), lerp(0.186, 0.174, k)))
    return dict(loc=loc, target=tgt, lens=70, fstop=11, focus=(loc - Vector((AX[0], -0.064, 0.032))).length)


cams = {}
for name, fn, a, b in (("macro_line", cam_macro_line, 0.0, 1.7), ("top", cam_top, 1.7, 21.6), ("dial", cam_dial, 9.3, 10.5), ("ring", cam_ring, 12.1, 13.25), ("button", cam_button, 18.2, 19.6), ("push", cam_push, 21.6, 24.0)):
    cam = C.new_camera("cam_" + name)
    C.bake_camera(cam, fn, F(a) - 1, F(b) + 1)
    cams[name] = cam
cam = C.new_camera("cam_coda")
C.bake_camera(cam, cam_coda, F(CODA0) - 1, F(CODA1) + 1)
cams["coda"] = cam
if V2:
    cam = C.new_camera("cam_pencil")
    C.bake_camera(cam, cam_pencil, F(PEN0) - 1, F(CODA1) + 1)
    cams["pencil"] = cam


def cam_for(f):
    t = f / FPS
    if V2 and t >= PEN0:
        return cams["pencil"]
    if t >= CODA0:
        return cams["coda"]
    if t < 1.7:
        return cams["macro_line"]
    if 9.3 <= t < 10.5:
        return cams["dial"]
    if 12.1 <= t < 13.25:
        return cams["ring"]
    if 18.2 <= t < 19.6:
        return cams["button"]
    if t >= 21.6:
        return cams["push"]
    return cams["top"]


for t, k in ((1.7, "cut"), (9.3, "cut"), (10.5, "cut"), (12.1, "cut"), (13.25, "cut"), (18.2, "cut"), (19.6, "cut")):
    events.append(dict(t=t, kind=k))

# 快门钮自己按下去
bo = btn["o"]
z = bo.location.z
for f, dz in ((F(18.75), 0), (F(18.95), -0.0016), (F(19.12), -0.0016), (F(19.3), 0)):
    bo.location.z = z + dz
    bo.keyframe_insert("location", index=2, frame=f)
for f, dz in ((F(SHUT - 0.15), 0), (F(SHUT - 0.02), -0.0016), (F(SHUT + 0.1), -0.0016)):
    bo.location.z = z + dz
    bo.keyframe_insert("location", index=2, frame=f)
events.append(dict(t=18.97, kind="shutter"))
coda_events.append(dict(t=SHUT, kind="shutter"))
events.append(dict(t=14.2, kind="sweep", dur=3.4))
events.append(dict(t=21.6, kind="push", dur=2.4))

# 入黑
sc.render.use_motion_blur = not opts.get("nomb")
sc.render.motion_blur_shutter = 0.45


def per_frame(f):
    n = sum(1 for x in land_frames if x <= f)
    cnt.data.body = f"{n:03d}"
    t = f / FPS
    ex = float(opts.get("exposure", 0.0))
    if t < CODA0:
        ex += -6.0 * smooth(seg(t, 23.3, 24.0)) - 5.0 * (1 - smooth(seg(t, 0.0, 0.5)))
    elif t >= SHUT + 0.04:
        ex -= 30.0                                      # 快门响，切黑
    sc.view_settings.exposure = ex


C.dump_events("a1", events)
C.dump_events("coda2" if V2 else "coda", coda_events)
if opts.get("save"):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(lb.OUT, "a1.blend"))
if opts.get("coda"):
    C.render_range("coda2" if V2 else "coda", F(CODA0), F(CODA1) - 1, per_frame=per_frame, opts=opts, cam_for=cam_for)
else:
    C.render_range("a1", F(T0), F(T1) - 1, per_frame=per_frame, opts=opts, cam_for=cam_for)

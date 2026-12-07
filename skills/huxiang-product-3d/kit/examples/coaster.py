"""示例：过山车。跑道一圈约 113 米，最高 15 米：前面一条直道是站台加爬升，右端高处掉头，后面一条直道是大俯冲加两个驼峰，左端低处掉头回站。
blender -b --factory-startup -P kit/examples/coaster.py -- --hero --glb 1

尺寸表（米）：占地约 43 × 14   轨距 1.0   站台处轨面高 1.2   爬升顶 15.0   三节车，每节长 2.1、宽 1.15
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bpy
from mathutils import Matrix, Vector
import pk as K
from park import *

opts = K.args()
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

CTRL = [(-14, -6, 1.2), (-8, -6, 1.2), (-2, -6, 1.4), (4, -6, 5.0), (10, -6, 10.0), (15, -6, 14.0), (19.5, -4.5, 15.0), (21.5, 0, 14.6), (19.5, 4.5, 13.4),
        (15, 6, 10.0), (10, 6, 4.5), (6, 6, 2.0), (1, 6, 6.5), (-3, 6, 8.6), (-7, 6, 6.0), (-11, 6, 2.6), (-14.5, 6, 3.6), (-19, 4.5, 4.4), (-21, 0, 3.4), (-19, -4.5, 2.0)]
N = 720


def closed_cr(P, m=40):
    out = []
    n = len(P)
    for i in range(n):
        p0, p1, p2, p3 = (Vector(P[(i + k - 1) % n]) for k in range(4))
        for j in range(m):
            t = j / m
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    return out


dense = closed_cr(CTRL)
cum = [0.0]
for i in range(len(dense)):
    cum.append(cum[-1] + (dense[(i + 1) % len(dense)] - dense[i]).length)
LEN = cum[-1]
DS = LEN / N
P, j = [], 0
for i in range(N):
    s = i * DS
    while cum[j + 1] < s:
        j += 1
    u = (s - cum[j]) / (cum[j + 1] - cum[j])
    P.append(dense[j].lerp(dense[(j + 1) % len(dense)], u))
T = [(P[(i + 1) % N] - P[i - 1]).normalized() for i in range(N)]
kap = []
for i in range(N):
    a0 = math.atan2(T[i - 1].y, T[i - 1].x); a1 = math.atan2(T[(i + 1) % N].y, T[(i + 1) % N].x)
    d = (a1 - a0 + math.pi) % TAU - math.pi
    kap.append(d / (2 * DS))
bank = [max(-0.75, min(0.75, sum(kap[(i + k) % N] for k in range(-12, 13)) / 25 * 16.0)) for i in range(N)]
U, S_ = [], []
for i in range(N):
    side = T[i].cross(Vector((0, 0, 1))).normalized()          # 行进方向的右手边
    up0 = side.cross(T[i]).normalized()
    up = (up0 * math.cos(bank[i]) - side * math.sin(bank[i])).normalized()   # 左转时往左倾
    U.append(up); S_.append(T[i].cross(up).normalized())
print("TRACK length", round(LEN, 1), "ds", round(DS, 3), "top", round(max(p.z for p in P), 1))


def frame(s):
    """弧长 s 处的车体坐标：x 朝前，y 朝左，z 朝上。网页里用同一套算法让车跑起来。"""
    f = (s / DS) % N
    i = int(f); u = f - i; k = (i + 1) % N
    p = P[i].lerp(P[k], u); t = T[i].lerp(T[k], u).normalized(); up = U[i].lerp(U[k], u).normalized()
    left = up.cross(t).normalized(); up = t.cross(left).normalized()
    M = Matrix((t, left, up)).transposed().to_4x4()
    M.translation = p + up * 0.06
    return M


# ================================================================== 轨道
K.STAGE[0] = "track"
for sg, nm in ((0.5, "Track rail right"), (-0.5, "Track rail left")):
    K.tube(nm, [tuple(P[i] + S_[i] * sg) for i in range(N)], 0.05, ROSE, closed=True, res=2, round_corners=0)
K.tube("Track spine", [tuple(P[i] - U[i] * 0.32) for i in range(N)], 0.13, WHITE, closed=True, res=2, round_corners=0)
vs, fs = [], []
for i in range(0, N, 3):                                             # 枕木：每 0.5 米左右一对斜撑，合成一个网格
    c = P[i] - U[i] * 0.30
    for sg in (0.5, -0.5):
        a = P[i] + S_[i] * sg - U[i] * 0.02
        w = T[i] * 0.035
        q = len(vs)
        vs += [tuple(a - w), tuple(a + w), tuple(c + w), tuple(c - w)]
        fs += [(q, q + 1, q + 2, q + 3)]
K._mesh("Track ties", vs, fs, GOLD_SOFT, smooth=False)
for i in range(0, N, 5):
    ball("Track bulb", tuple(P[i] + S_[i] * 0.66 + U[i] * 0.10), 0.055, BULB, sub=1)

K.STAGE[0] = "supports"
cols = []
for i in range(0, N, 16):
    top = P[i] - U[i] * 0.42
    if top.z < 1.5 or (-16 < top.x < -2.5 and top.y < -4):
        cols.append(None); continue
    strut("Support column", (top.x, top.y, 0.3), tuple(top), 0.11, WHITE, verts=12)
    K.box("Support footing", (top.x, top.y, 0.15), (0.6, 0.6, 0.30), CREAM, 0.02)
    K.lathe("Support collar", [(top.z - 0.22, 0.115), (top.z - 0.10, 0.115), (top.z - 0.10, 0.15), (top.z - 0.22, 0.15)], GOLD, center=(top.x, top.y, 0), segments=16)
    cols.append(top)
for a, b in zip(cols, cols[1:] + cols[:1]):
    if a is None or b is None or min(a.z, b.z) < 5.0 or (a - b).length > 5:
        continue
    for za, zb in ((0.4, min(a.z, b.z) * 0.5), (min(a.z, b.z) * 0.5, min(a.z, b.z) - 0.6)):
        strut("Support brace", (a.x, a.y, za), (b.x, b.y, zb), 0.03, GOLD_SOFT, verts=6)
        strut("Support brace", (b.x, b.y, za), (a.x, a.y, zb), 0.03, GOLD_SOFT, verts=6)

# ================================================================== 站台和雨棚
K.STAGE[0] = "station"
K.box("Station platform", (-9, -7.85, 0.475), (12.6, 2.1, 0.95), CREAM, 0.02)
K.box("Station platform skirt", (-9, -7.85, 0.10), (12.8, 2.3, 0.20), BLUSH, 0.02)
K.box("Station deck", (-9, -7.85, 0.955), (12.5, 2.0, 0.012), DECK, 0)
K.box("Station gold edge", (-9, -6.82, 0.93), (12.6, 0.04, 0.05), GOLD, 0.008)
for k in range(4):
    K.box("Station step", (-9, -9.1 - 0.34 * k, (0.95 - 0.19 * (k + 1)) / 2), (2.6, 0.36, 0.95 - 0.19 * (k + 1)), CREAM, 0.012)
XS = [-15.0, -11.0, -7.0, -3.0]
for x in XS:
    for y in (-8.75, -4.55):
        K.cyl("Station post", (x, y, 2.55 if y < -6 else 2.1), 0.07, 3.3 if y < -6 else 4.2, WHITE, verts=14, bevel=0.01)
        ball("Station post lamp", (x, y - (0.16 if y < -6 else -0.16), 3.7), 0.11, BULB)
for k in range(8):                                                   # 人字形的条纹雨棚
    x0, x1 = -15.4 + 1.6 * k, -15.4 + 1.6 * (k + 1)
    m = (PINK, WHITE)[k % 2]
    K._mesh("Station canopy", [(x0, -9.3, 4.15), (x1, -9.3, 4.15), (x1, -6.65, 5.05), (x0, -6.65, 5.05), (x0, -4.0, 4.15), (x1, -4.0, 4.15)],
            [(0, 1, 2, 3), (3, 2, 5, 4)], m, smooth=False)
strut("Station canopy ridge", (-15.5, -6.65, 5.07), (-2.5, -6.65, 5.07), 0.045, GOLD, verts=10)
for y in (-9.3, -4.0):
    strut("Station canopy eave", (-15.5, y, 4.15), (-2.5, y, 4.15), 0.04, GOLD, verts=10)
    for k in range(17):
        ball("Station eave bulb", (-15.4 + 0.8 * k, y, 4.06), 0.055, BULB, sub=1)
K.box("Station sign", (-9, -9.36, 4.62), (3.4, 0.08, 0.62), CREAM, 0.03)
K.box("Station sign frame", (-9, -9.33, 4.62), (3.56, 0.07, 0.78), GOLD, 0.03)
K.text("Station sign text", "COMET", (-9, -9.41, 4.62), 0.40, ROSE, depth=0.006, spacing=1.15)
for k in range(9):
    K.cyl("Station fence post", (-14.8 + 1.45 * k, -8.82, 1.45), 0.025, 1.0, GOLD, verts=8, bevel=0) if abs(-14.8 + 1.45 * k + 9) > 1.4 else None
strut("Station fence rail", (-14.8, -8.82, 1.92), (-10.5, -8.82, 1.92), 0.022, GOLD, verts=8)
strut("Station fence rail", (-7.5, -8.82, 1.92), (-3.2, -8.82, 1.92), 0.022, GOLD, verts=8)

# ================================================================== 车：三节，局部坐标 x 朝前。先在原点做，再按 frame(s) 摆到站台里
K.STAGE[0] = "train"


def car(tag, col, lead):
    sweep(f"{tag} body", [(-1.02, 0, 0.36, 0.30, 0.20), (-0.92, 0, 0.40, 0.52, 0.34), (-0.3, 0, 0.42, 0.57, 0.38), (0.45, 0, 0.42, 0.57, 0.38),
                          (0.90, 0, 0.36, 0.46, 0.28), (1.06, 0, 0.30, 0.22, 0.14)], col, n=18, side=(0, 1, 0))
    for sy in (1, -1):
        K.tube(f"{tag} gold stripe", [(-0.95, sy * 0.52, 0.44), (-0.3, sy * 0.585, 0.46), (0.45, sy * 0.585, 0.46), (0.92, sy * 0.44, 0.38)], 0.022, GOLD, res=2, round_corners=2)
        for x in (-0.62, 0.55):
            K.cyl(f"{tag} wheel", (x, sy * 0.5, 0.0), 0.10, 0.07, GOLD_SOFT, axis="Y", verts=16, bevel=0.008)
            K.box(f"{tag} wheel bracket", (x, sy * 0.5, 0.10), (0.16, 0.05, 0.18), WHITE, 0.01)
    for x in (-0.55, 0.20):
        K.slab(f"{tag} seat back", K.rounded_rect(0.92, 0.62, 0.16), -0.05, 0.05, CREAM, axis="X", center=(x - 0.20, 0, 0.92), bevel=0.02)
        K.slab(f"{tag} seat cushion", K.rounded_rect(0.34, 0.92, 0.08), 0.74, 0.80, CREAM, center=(x + 0.02, 0, 0), bevel=0.02)
        K.tube(f"{tag} lap bar", [(x + 0.28, -0.44, 0.78), (x + 0.36, -0.44, 1.00), (x + 0.36, 0.44, 1.00), (x + 0.28, 0.44, 0.78)], 0.02, GOLD, res=2, round_corners=1)
    ball(f"{tag} tail lamp", (-1.03, 0, 0.42), 0.07, JEWELS[0])
    if lead:
        ball(f"{tag} head lamp", (1.06, 0, 0.32), 0.10, BULB)
        K.slab(f"{tag} nose star", [(0.16 * math.cos(TAU * k / 10 + math.pi / 2) * (1 if k % 2 == 0 else 0.45), 0.16 * math.sin(TAU * k / 10 + math.pi / 2) * (1 if k % 2 == 0 else 0.45)) for k in range(10)],
               0.0, 0.02, GOLD, center=(0.72, 0, 0.775), bevel=0.003, smooth=False)


i0 = min(range(N), key=lambda i: (P[i] - Vector((-6.5, -6, 1.2))).length)
CARS = [i0 * DS - 2.35 * k for k in range(3)]
for k, col in enumerate((ROSE, MINT, SKY)):
    mk = len(K.PARTS)
    car(f"Car {k + 1}", col, k == 0)
    place(mk, frame(CARS[k]))

lift = [i * DS for i in range(N) if -3 < P[i].x < 17 and P[i].y < -5.2]
rig = dict(n=N, ds=round(DS, 5), length=round(LEN, 3), cars=[round(s, 3) for s in CARS], lift=[round(min(lift), 2), round(max(lift), 2)],
           path=[[round(v, 3) for v in (*P[i], *T[i], *U[i])] for i in range(N)])
finish("coaster", opts, ROOT, rig, hero=((-104, 9, 1.25, 40), (0, 0, 6), 43.0, [((-9, -6.6, 3.4), 400), ((0, -6.6, 3.0), 150)]))

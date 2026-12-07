"""示例：飞椅（旋转秋千）。顶盘直径 10.6 米，总高 11.9 米，24 把椅子分内外两圈，用链条吊着。
blender -b --factory-startup -P kit/examples/swing.py -- --hero --glb 1

尺寸表（米）：底台半径 6.2 高 0.40   中柱半径 0.95 → 0.70，高到 7.6   顶盘半径 5.3，檐高 7.45–8.05   篷顶到 10.3，尖顶到 11.9
  外圈 16 把椅子，吊点半径 4.95；内圈 8 把，吊点半径 3.70；吊点高 7.42，链长 4.4
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bpy
from mathutils import Matrix, Vector
import pk as K
from park import *

opts = K.args()
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ZH, CH = 7.42, 4.4

K.STAGE[0] = "base"
K.lathe("Base step", [(0.0, 6.2), (0.16, 6.2), (0.16, 5.9), (0.0, 5.9)], CREAM, segments=96, bevel=0.01)
K.cyl("Base body", (0, 0, 0.27), 5.95, 0.26, BLUSH, verts=96, bevel=0.012)
K.cyl("Base deck", (0, 0, 0.405), 5.9, 0.012, DECK, verts=96, bevel=0)
for r_ in (1.5, 3.7, 4.95, 5.85):
    K.lathe("Base gold inlay", [(0.408, r_), (0.416, r_), (0.416, r_ + 0.04), (0.408, r_ + 0.04)], GOLD, segments=96)
K.lathe("Base gold bead", [(0.14, 5.94), (0.18, 5.94), (0.18, 5.985), (0.14, 5.985)], GOLD, segments=96)
for k in range(32):
    ball("Base rim bulb", polar(6.05, TAU * k / 32, 0.24), 0.06, BULB, sub=1)
K.lathe("Base column plinth", [(0.4, 1.5), (0.55, 1.5), (0.65, 1.2), (0.9, 1.2), (0.95, 1.0), (0.4, 1.0)], CREAM, segments=48, bevel=0.006)
K.lathe("Base column", [(0.9, 0.95), (3.0, 0.86), (6.6, 0.72), (7.3, 0.72), (7.3, 0.3), (0.9, 0.3)], WHITE, segments=48)
for z, r_ in ((1.6, 0.93), (3.0, 0.885), (4.6, 0.82), (6.2, 0.75)):
    K.lathe("Base column gold band", [(z, r_), (z + 0.10, r_ - 0.004), (z + 0.10, r_ + 0.03), (z, r_ + 0.035)], GOLD, segments=48)
for k in range(8):
    a = TAU * k / 8
    for z, r_, m in ((2.3, 0.925, MINT), (3.8, 0.87, SKY), (5.4, 0.80, LILAC)):
        mk = len(K.PARTS)
        K.slab("Base column cartouche", [(0.20 * math.cos(TAU * j / 24), 0.42 * math.sin(TAU * j / 24)) for j in range(24)], 0.0, 0.02, m if k % 2 else ROSE, axis="Y", center=(0, 0, z), bevel=0.004)
        place(mk, at_ring(r_ - 0.02, a))
    for j in range(9):
        ball("Base column bulb", polar(0.99 - 0.035 * j, a + TAU / 16, 1.3 + 0.62 * j), 0.045, BULB, sub=1)

# ---- 转的部分：顶盘、篷顶、尖顶
K.STAGE[0] = "rotor"
K.lathe("Rotor hub", [(7.2, 0.78), (7.5, 1.3), (7.62, 1.3), (7.62, 0.3), (7.2, 0.3)], GOLD_SOFT, segments=48)
K.cyl("Rotor ceiling", (0, 0, 7.50), 5.25, 0.08, CREAM, verts=96, bevel=0.01)
for k in range(16):
    a = TAU * k / 16
    strut("Rotor arm", polar(1.2, a, 7.44), polar(5.2, a, 7.44), 0.045, WHITE, square=True)
    strut("Rotor arm stay", polar(0.8, a, 9.3), polar(4.4, a, 7.6), 0.014, GOLD_SOFT, verts=6)
K.lathe("Rotor rim", [(7.40, 5.20), (8.05, 5.20), (8.05, 5.30), (7.40, 5.30)], BLUSH, segments=96)
for z in (7.40, 8.01):
    K.lathe("Rotor rim gold edge", [(z, 5.29), (z + 0.045, 5.29), (z + 0.045, 5.335), (z, 5.335)], GOLD, segments=96)
for k in range(16):
    a = TAU * (k + 0.5) / 16
    mk = len(K.PARTS)
    el = [(0.50 * math.cos(TAU * j / 32), 0.20 * math.sin(TAU * j / 32)) for j in range(32)]
    K.slab("Rotor rim oval frame", [(x * 1.12, z * 1.2) for x, z in el], 0.0, 0.03, GOLD, axis="Y", center=(0, 0, 7.725), bevel=0.005)
    K.slab("Rotor rim oval", el, 0.0, 0.04, (MINT, SKY, LILAC, CREAM)[k % 4], axis="Y", center=(0, 0, 7.725), bevel=0.004)
    ball("Rotor rim jewel", (0, -0.05, 7.725), 0.07, JEWELS[k % 3])
    place(mk, at_ring(5.30, a))
for k in range(64):
    ball("Rotor rim bulb", polar(5.36, TAU * k / 64, 8.10), 0.05, BULB, sub=1)
    if k % 2 == 0:
        ball("Rotor rim bulb", polar(5.34, TAU * k / 64, 7.36), 0.05, BULB, sub=1)
scallops("Rotor", (0, 0, 0), 5.33, 7.40, 32, 0.26, (CREAM, ROSE), bead=GOLD)
tent_roof("Rotor roof", (0, 0, 0), 5.42, 0.45, 8.05, 10.30, 16, (PINK, WHITE), rib=GOLD, ns=12, na=5, rib_r=0.028)
for g in range(16):
    for i in range(2, 11, 2):
        k = i / 12
        r_ = K.lerp(5.42, 0.45, k)
        ball("Rotor roof bulb", polar(r_, TAU * g / 16, 8.05 + 2.25 * k ** 1.32 + 0.06), 0.04, BULB, sub=1)
K.lathe("Rotor finial", [(10.25, 0.50), (10.34, 0.50), (10.40, 0.38)] + K.arc(10.68, 0.0, 0.34, -50, 75, 10) + [(11.04, 0.09), (11.12, 0.085)] + K.arc(11.22, 0.0, 0.12, -45, 70, 8) +
        [(11.38, 0.025), (11.46, 0.012), (10.25, 0.012)], GOLD, segments=48)
K.cyl("Rotor flag mast", (0, 0, 11.68), 0.011, 0.5, GOLD, verts=8, bevel=0)
K.slab("Rotor flag", [(0.0, 11.92), (0.0, 11.66), (0.40, 11.79)], -0.004, 0.004, TEAL, axis="Y", center=(0.011, 0, 0), bevel=0, smooth=False)

# ---- 椅子：局部原点在吊点上，往下挂。四种颜色做原件，其余共用几何
K.STAGE[0] = "chairs"
CCOL = (ROSE, MINT, SKY, LILAC)


def chair(tag, col):
    z = -CH
    K.slab(f"{tag} seat", K.rounded_rect(0.52, 0.46, 0.10), z - 0.035, z + 0.035, col, bevel=0.012)
    K.slab(f"{tag} seat back", K.rounded_rect(0.52, 0.40, 0.14), -0.03, 0.03, col, axis="Y", center=(0, 0.23, z + 0.24), bevel=0.012)
    K.tube(f"{tag} lap bar", [(-0.27, -0.20, z + 0.02), (-0.27, -0.24, z + 0.26), (0.27, -0.24, z + 0.26), (0.27, -0.20, z + 0.02)], 0.014, GOLD, res=2, round_corners=1)
    for sx in (1, -1):
        strut(f"{tag} chain", (sx * 0.25, -0.20, z + 0.03), (sx * 0.10, 0, 0), 0.009, GOLD, verts=5)
        strut(f"{tag} chain", (sx * 0.25, 0.22, z + 0.45), (sx * 0.10, 0, 0), 0.009, GOLD, verts=5)
        ball(f"{tag} seat stud", (sx * 0.26, -0.01, z), 0.022, GOLD, sub=1)
    K.cyl(f"{tag} hanger", (0, 0, 0.02), 0.035, 0.24, GOLD, axis="X", verts=10, bevel=0)
    strut(f"{tag} foot bar", (-0.18, -0.20, z - 0.03), (-0.18, -0.26, z - 0.42), 0.011, GOLD, verts=5)
    strut(f"{tag} foot bar", (0.18, -0.20, z - 0.03), (0.18, -0.26, z - 0.42), 0.011, GOLD, verts=5)
    strut(f"{tag} foot rest", (-0.20, -0.26, z - 0.42), (0.20, -0.26, z - 0.42), 0.014, GOLD, verts=6)


PIV = [(4.95, TAU * i / 16) for i in range(16)] + [(3.70, TAU * (i + 0.5) / 8) for i in range(8)]


def chair_M(r_, a):                      # 椅子面朝切线方向（逆时针转）
    return Matrix.Translation(polar(r_, a, ZH)) @ Matrix.Rotation(a + math.pi, 4, "Z")


orig = {}
for i, (r_, a) in enumerate(PIV):
    c = i % 4
    if c not in orig:
        mk = len(K.PARTS)
        chair(f"Chair {i + 1:02d}", CCOL[c])
        place(mk, chair_M(r_, a))
        orig[c] = (list(K.PARTS[mk:]), chair_M(r_, a))
    else:
        K.clone(orig[c][0], chair_M(r_, a) @ orig[c][1].inverted(), tag=f"Chair {i + 1:02d}")

rig = dict(pivots=[[*polar(r_, a, ZH), a] for r_, a in PIV], chain=CH)
finish("swing", opts, ROOT, rig, hero=((-108, 2, 2.3, 40), (0, 0, 5.6), 11.9, [(polar(3.5, TAU * k / 6, 6.6), 50) for k in range(6)]))

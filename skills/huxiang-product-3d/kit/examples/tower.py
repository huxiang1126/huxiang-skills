"""示例：跳楼机。塔高 30 米，连尖顶和旗 33.6 米，全园最高。一圈 12 个座位的环形座舱沿塔身升到顶再落下。
blender -b --factory-startup -P kit/examples/tower.py -- --hero --glb 1
尺寸表（米）：底台半径 4.6 高 0.5   塔身半径 1.05 → 0.75   座舱环半径 1.5–2.5，静止时座面高 1.5，行程 24.5
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bpy
from mathutils import Matrix, Vector
import pk as K
from park import *

opts = K.args()
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

K.STAGE[0] = "base"
K.lathe("Base step", [(0.0, 4.6), (0.2, 4.6), (0.2, 4.3), (0.0, 4.3)], CREAM, segments=8, bevel=0.01)
K.lathe("Base body", [(0.2, 4.25), (0.5, 4.25), (0.5, 1.2), (0.2, 1.2)], BLUSH, segments=8, bevel=0.01)
K.lathe("Base gold edge", [(0.46, 4.27), (0.52, 4.27), (0.52, 4.18), (0.46, 4.18)], GOLD, segments=8)
for k in range(8):
    a = TAU * (k + 0.5) / 8
    K.cyl("Base fence post", polar(4.05, a, 1.05), 0.035, 1.1, GOLD, verts=8, bevel=0)
    ball("Base fence bulb", polar(4.05, a, 1.66), 0.07, BULB, sub=1)
    if k != 5:
        strut("Base fence rail", polar(4.05, a, 1.5), polar(4.05, a + TAU / 8, 1.5), 0.022, GOLD, verts=6)
K.lathe("Tower plinth", [(0.5, 1.7), (0.9, 1.7), (1.1, 1.25), (0.5, 1.25)], CREAM, segments=32, bevel=0.01)
K.lathe("Tower shaft", [(0.9, 1.05), (30.0, 0.75), (30.0, 0.3), (0.9, 0.3)], WHITE, segments=32)
for i, z in enumerate(range(3, 30, 3)):
    r_ = K.lerp(1.05, 0.75, (z - 0.9) / 29.1)
    K.lathe("Tower gold band", [(z, r_), (z + 0.18, r_), (z + 0.18, r_ + 0.05), (z, r_ + 0.05)], GOLD, segments=32)
    K.lathe("Tower color band", [(z + 0.18, r_ - 0.004), (z + 1.1, r_ - 0.03), (z + 1.1, r_ + 0.012), (z + 0.18, r_ + 0.02)], (ROSE, MINT, SKY, LILAC)[i % 4], segments=32)
for k in range(8):
    a = TAU * k / 8
    for j in range(36):
        z = 1.4 + 0.8 * j
        ball("Tower bulb", polar(K.lerp(1.05, 0.75, (z - 0.9) / 29.1) + 0.05, a, z), 0.055, BULB, sub=1)
K.lathe("Tower crown", [(30.0, 1.5), (30.25, 1.5), (30.4, 1.1)] + K.arc(31.1, 0.0, 0.85, -50, 75, 12) + [(31.95, 0.2), (32.5, 0.05), (30.0, 0.05)], GOLD, segments=48)
scallops("Tower crown", (0, 0, 0), 1.5, 30.0, 16, 0.3, (ROSE, CREAM), bead=GOLD)
for k in range(16):
    ball("Tower crown bulb", polar(1.56, TAU * k / 16, 30.3), 0.07, BULB, sub=1)
K.cyl("Tower flag mast", (0, 0, 33.0), 0.02, 1.2, GOLD, verts=8, bevel=0)
K.slab("Tower flag", [(0.0, 33.55), (0.0, 32.95), (0.95, 33.25)], -0.005, 0.005, ROSE, axis="Y", center=(0.02, 0, 0), bevel=0, smooth=False)

K.STAGE[0] = "ring"
ZS = 1.5
K.lathe("Ring carriage", [(ZS - 0.25, 1.25), (ZS + 0.55, 1.25), (ZS + 0.55, 1.5), (ZS - 0.25, 1.5)], GOLD_SOFT, segments=32)
K.lathe("Ring floor", [(ZS - 0.32, 1.5), (ZS - 0.2, 1.5), (ZS - 0.2, 2.55), (ZS - 0.32, 2.45)], ROSE, segments=48)
K.lathe("Ring gold edge", [(ZS - 0.34, 2.5), (ZS - 0.18, 2.5), (ZS - 0.18, 2.6), (ZS - 0.34, 2.6)], GOLD, segments=48)
K.lathe("Ring canopy", [(ZS + 1.75, 2.75), (ZS + 1.85, 2.75), (ZS + 2.3, 1.3), (ZS + 2.2, 1.3)], PINK, segments=48)
K.lathe("Ring canopy gold", [(ZS + 1.72, 2.74), (ZS + 1.80, 2.74), (ZS + 1.80, 2.82), (ZS + 1.72, 2.82)], GOLD, segments=48)
for k in range(12):
    a = TAU * k / 12
    mk = len(K.PARTS)
    K.slab("Ring seat", K.rounded_rect(0.56, 0.5, 0.1), ZS - 0.05, ZS + 0.05, (CREAM, MINT, SKY, LILAC)[k % 4], center=(0, 0, 0), bevel=0.012)
    K.slab("Ring seat back", K.rounded_rect(0.56, 0.9, 0.16), -0.04, 0.04, (CREAM, MINT, SKY, LILAC)[k % 4], axis="Y", center=(0, 0.27, ZS + 0.48), bevel=0.012)
    K.tube("Ring seat bar", [(-0.3, -0.2, ZS + 0.05), (-0.3, -0.3, ZS + 0.5), (0.3, -0.3, ZS + 0.5), (0.3, -0.2, ZS + 0.05)], 0.02, GOLD, res=2, round_corners=1)
    place(mk, at_ring(2.05, a))
    K.cyl("Ring canopy post", polar(2.6, a + TAU / 24, ZS + 0.75), 0.022, 2.0, GOLD, verts=6, bevel=0)
    ball("Ring bulb", polar(2.84, a + TAU / 24, ZS + 1.76), 0.06, BULB, sub=1)
    ball("Ring bulb", polar(2.84, a, ZS + 1.76), 0.06, BULB, sub=1)
finish("tower", opts, ROOT, dict(seat=ZS, travel=24.5), hero=((-104, 1, 1.9, 40), (0, 0, 16), 33.6, [((0, -3, 3), 200)]))

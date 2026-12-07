"""示例：海盗船。支架高 11.6 米，船长 11.6 米，吊在 11 米高的轴上来回荡。
blender -b --factory-startup -P kit/examples/ship.py -- --hero --glb 1
尺寸表（米）：轴高 11.0（沿 Y）   船在 X 方向来回荡，船底最低处离地 1.5   支架脚在 (±5.2, ±3.0)   站台 13 × 3
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bpy
from mathutils import Matrix, Vector
import pk as K
from park import *

opts = K.args()
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

PZ = 11.0
K.STAGE[0] = "frame"
for sy in (1, -1):
    for sx in (1, -1):
        strut("Frame leg", (sx * 5.2, sy * 3.0, 0.4), (0, sy * 2.3, PZ), 0.16, WHITE, square=True)
        K.box("Frame footing", (sx * 5.2, sy * 3.0, 0.22), (1.0, 1.0, 0.44), CREAM, 0.03)
        for j in range(1, 10):
            p = Vector((sx * 5.2, sy * 3.0, 0.4)).lerp(Vector((0, sy * 2.3, PZ)), j / 10)
            ball("Frame bulb", (p.x, p.y + sy * 0.2, p.z), 0.06, BULB, sub=1)
    strut("Frame brace", (-2.6, sy * 2.65, 5.7), (2.6, sy * 2.65, 5.7), 0.07, WHITE, square=True)
    K.cyl("Frame bearing", (0, sy * 2.3, PZ), 0.45, 0.5, GOLD, axis="Y", verts=24, bevel=0.03)
    ball("Frame finial", (0, sy * 2.3, PZ + 0.62), 0.16, GOLD)
K.box("Frame platform", (0, -4.4, 0.45), (13.0, 2.4, 0.9), CREAM, 0.02)
K.box("Frame platform skirt", (0, -4.4, 0.1), (13.2, 2.6, 0.2), BLUSH, 0.02)
for k in range(3):
    K.box("Frame step", (0, -5.75 - 0.34 * k, (0.9 - 0.22 * (k + 1)) / 2), (2.6, 0.36, 0.9 - 0.22 * (k + 1)), CREAM, 0.012)
for k in range(10):
    x = -6.2 + 1.38 * k
    if abs(x) > 1.4:
        K.cyl("Frame fence post", (x, -5.5, 1.4), 0.03, 1.0, GOLD, verts=8, bevel=0)
        ball("Frame fence bulb", (x, -5.5, 1.96), 0.06, BULB, sub=1)

K.STAGE[0] = "boat"
HZ = 2.9                      # 船舷的高度（静止时）


def keel(x):                  # 船是弯的：两头翘起来
    return (abs(x) / 5.6) ** 2.4 * 2.6


hull = [(x, 0, HZ - 0.75 + keel(x), w, h) for x, w, h in ((-5.8, 0.10, 0.12), (-5.2, 0.55, 0.50), (-3.8, 1.15, 0.80), (-1.5, 1.42, 0.92), (1.5, 1.42, 0.92), (3.8, 1.15, 0.80), (5.2, 0.55, 0.50), (5.8, 0.10, 0.12))]
sweep("Boat hull", hull, ROSE, n=20, m=6)
for sy in (1, -1):
    K.tube("Boat gunwale", [(x, sy * w * 0.96, HZ + keel(x) + 0.02) for x, _, _, w, _ in ((p[0], 0, 0, p[3], 0) for p in cr(hull, 4))], 0.06, GOLD, res=2, round_corners=0)
    K.tube("Boat stripe", [(x, sy * w * 0.93, HZ - 0.42 + keel(x)) for x, _, _, w, _ in ((p[0], 0, 0, p[3] * 0.97, 0) for p in cr(hull, 4))], 0.05, CREAM, res=2, round_corners=0)
    for k in range(9):
        x = -4.0 + k
        ball("Boat hull jewel", (x, sy * 1.36 * (1 - (abs(x) / 9) ** 2), HZ - 0.15 + keel(x)), 0.09, JEWELS[k % 3], sub=1)
    for sx in (1, -1):
        strut("Boat hanger", (sx * 2.6, sy * 1.25, HZ + keel(2.6)), (0, sy * 1.7, PZ), 0.07, WHITE, verts=10)
K.cyl("Boat axle", (0, 0, PZ), 0.16, 4.0, GOLD_SOFT, axis="Y", verts=20, bevel=0.01)
for k in range(8):
    x = -3.5 + k
    if abs(x) < 0.4:
        continue
    K.box("Boat bench", (x, 0, HZ - 0.05 + keel(x)), (0.42, 2.2 * (1 - (abs(x) / 8) ** 2), 0.12), CREAM, 0.02)
    K.box("Boat bench back", (x + (0.2 if x > 0 else -0.2), 0, HZ + 0.3 + keel(x)), (0.08, 2.2 * (1 - (abs(x) / 8) ** 2), 0.6), CREAM, 0.02)
for sx in (1, -1):                                                   # 船头船尾各一个卷起来的涡
    K.tube("Boat scroll", [(sx * 5.75, 0, HZ + 2.0), (sx * 6.2, 0, HZ + 2.9), (sx * 5.9, 0, HZ + 3.6), (sx * 5.3, 0, HZ + 3.5), (sx * 5.25, 0, HZ + 3.0), (sx * 5.6, 0, HZ + 2.95)], 0.13, GOLD, res=3, round_corners=3)
    ball("Boat scroll lamp", (sx * 5.6, 0, HZ + 3.22), 0.2, BULB)
K.cyl("Boat mast", (0, 0, HZ + 2.1), 0.07, 4.6, GOLD_SOFT, verts=12, bevel=0)
K.slab("Boat sail", [(-1.6, HZ + 1.0), (1.6, HZ + 1.0), (1.3, HZ + 3.9), (-1.3, HZ + 3.9)], -0.02, 0.02, CREAM, axis="X", center=(0.09, 0, 0), bevel=0.01, smooth=False)
K.slab("Boat sail stripe", [(-1.5, HZ + 2.1), (1.5, HZ + 2.1), (1.4, HZ + 2.8), (-1.4, HZ + 2.8)], -0.025, 0.025, PINK, axis="X", center=(0.1, 0, 0), bevel=0, smooth=False)
finish("ship", opts, ROOT, dict(pivot=PZ, deck=HZ), hero=((-104, 3, 2.2, 40), (0, 0, 5.5), 12.5, [((0, -4, 4), 250)]))

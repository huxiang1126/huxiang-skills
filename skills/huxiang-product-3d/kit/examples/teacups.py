"""示例：咖啡杯。转台直径 13 米，12 只杯子分内外两圈，正中一把大茶壶。全园最矮的设施。
blender -b --factory-startup -P kit/examples/teacups.py -- --hero --glb 1
尺寸表（米）：底台半径 6.7 高 0.35   转台半径 6.3   外圈 8 只杯（半径 4.8）  内圈 4 只杯（半径 2.5）   杯口半径 0.95 高 1.0   茶壶高 3.4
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
K.lathe("Base step", [(0.0, 6.7), (0.18, 6.7), (0.18, 6.4), (0.0, 6.4)], CREAM, segments=96, bevel=0.01)
K.lathe("Base gold bead", [(0.16, 6.42), (0.21, 6.42), (0.21, 6.47), (0.16, 6.47)], GOLD, segments=96)
for k in range(32):
    ball("Base bulb", polar(6.55, TAU * k / 32, 0.24), 0.06, BULB, sub=1)
K.STAGE[0] = "main"
K.cyl("Main turntable", (0, 0, 0.27), 6.3, 0.16, BLUSH, verts=96, bevel=0.012)
K.cyl("Main deck", (0, 0, 0.356), 6.25, 0.012, DECK, verts=96, bevel=0)
for k in range(16):                                                  # 台面：粉白相间的扇形
    a0, a1 = TAU * k / 16, TAU * (k + 1) / 16
    pts = [(1.2 * math.cos(a0), 1.2 * math.sin(a0))] + [(6.1 * math.cos(K.lerp(a0, a1, j / 6)), 6.1 * math.sin(K.lerp(a0, a1, j / 6))) for j in range(7)] + [(1.2 * math.cos(a1), 1.2 * math.sin(a1))]
    K.slab("Main deck wedge", pts, 0.362, 0.37, (PINK, WHITE)[k % 2], bevel=0, smooth=False)
K.lathe("Main gold ring", [(0.37, 6.1), (0.385, 6.1), (0.385, 6.2), (0.37, 6.2)], GOLD, segments=96)
# 正中的大茶壶
K.lathe("Main teapot body", [(0.37, 0.9)] + K.arc(1.55, 0.0, 1.35, -55, 60, 14) + [(2.75, 0.62), (2.75, 0.05), (0.37, 0.05)], CREAM, segments=48)
K.lathe("Main teapot lid", [(2.72, 0.70), (2.82, 0.70)] + K.arc(2.8, 0.0, 0.62, 5, 80, 8) + [(3.42, 0.05), (2.72, 0.05)], ROSE, segments=48)
ball("Main teapot knob", (0, 0, 3.52), 0.16, GOLD)
K.lathe("Main teapot band", [(1.45, 1.345), (1.65, 1.345), (1.65, 1.37), (1.45, 1.37)], GOLD, segments=48)
K.tube("Main teapot spout", [(1.15, 0, 1.2), (1.75, 0, 1.55), (2.05, 0, 2.2), (2.35, 0, 2.5)], 0.17, CREAM, res=3, round_corners=3)
K.tube("Main teapot handle", [(-1.2, 0, 2.3), (-1.95, 0, 2.2), (-2.1, 0, 1.5), (-1.75, 0, 0.95), (-1.25, 0, 1.0)], 0.11, GOLD, res=3, round_corners=3)
for k in range(12):
    ball("Main teapot jewel", polar(1.37, TAU * k / 12, 1.55), 0.07, JEWELS[k % 3], sub=1)
    ball("Main teapot bulb", polar(0.74, TAU * k / 12, 2.86), 0.05, BULB, sub=1)

K.STAGE[0] = "cups"
CCOL = (ROSE, MINT, SKY, LILAC)


def cup(tag, col):
    K.lathe(f"{tag} saucer", [(0.37, 0.6), (0.42, 1.08), (0.47, 1.12), (0.47, 0.55), (0.37, 0.5)], WHITE, segments=40)
    K.lathe(f"{tag} saucer gold rim", [(0.44, 1.09), (0.49, 1.09), (0.49, 1.14), (0.44, 1.14)], GOLD, segments=40)
    K.lathe(f"{tag} body", [(0.47, 0.52), (0.55, 0.70), (0.95, 0.90), (1.42, 0.96), (1.42, 0.90), (1.0, 0.84), (0.62, 0.64), (0.56, 0.05), (0.47, 0.05)], col, segments=40)
    K.lathe(f"{tag} gold rim", [(1.40, 0.895), (1.46, 0.895), (1.46, 0.975), (1.40, 0.975)], GOLD, segments=40)
    K.lathe(f"{tag} gold band", [(0.92, 0.895), (1.0, 0.91), (1.0, 0.93), (0.92, 0.915)], GOLD, segments=40)
    K.tube(f"{tag} handle", [(0.9, 0, 1.3), (1.28, 0, 1.28), (1.36, 0, 0.98), (1.18, 0, 0.74), (0.86, 0, 0.78)], 0.055, GOLD, res=2, round_corners=3)
    K.lathe(f"{tag} bench", [(0.86, 0.45), (0.94, 0.45), (0.94, 0.82), (0.86, 0.82)], CREAM, segments=32)
    K.cyl(f"{tag} wheel post", (0, 0, 0.92), 0.05, 0.7, GOLD, verts=10, bevel=0)
    K.cyl(f"{tag} wheel", (0, 0, 1.28), 0.30, 0.04, GOLD, verts=24, bevel=0.008)
    for k in range(8):
        ball(f"{tag} dot", polar(0.925, TAU * (k + 0.5) / 8, 1.2), 0.05, WHITE, sub=1)


PIV = [(4.8, TAU * i / 8) for i in range(8)] + [(2.5, TAU * (i + 0.5) / 4) for i in range(4)]
orig = {}
for i, (r_, a) in enumerate(PIV):
    c = i % 4
    M = Matrix.Translation(polar(r_, a, 0)) @ Matrix.Rotation(a * 3.1, 4, "Z")
    if c not in orig:
        mk = len(K.PARTS)
        cup(f"Cup {i + 1:02d}", CCOL[c])
        place(mk, M)
        orig[c] = (list(K.PARTS[mk:]), M)
    else:
        K.clone(orig[c][0], M @ orig[c][1].inverted(), tag=f"Cup {i + 1:02d}")
finish("teacups", opts, ROOT, dict(pivots=[[*polar(r_, a, 0)] for r_, a in PIV]), hero=((-104, 14, 2.2, 40), (0, 0, 1.2), 13.4, [((0, -4, 3), 200)]))

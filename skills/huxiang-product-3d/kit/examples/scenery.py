"""乐园里的点缀，直接按总图的坐标摆（大门在原点，往里是 +Y）：中心喷泉、两辆小吃车、树、长椅。
blender -b --factory-startup -P kit/examples/scenery.py -- --glb 1
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bpy
from mathutils import Matrix, Vector
import pk as K
from park import *

opts = K.args()
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

LEAF = paint("Soft leaf green", "#8FD3B0", 0.6, 0.0)
LEAF2 = paint("Deep leaf green", "#5FB58E", 0.6, 0.0)
WATER = K.enamel("Fountain water", srgb("#9FD8F2"), 0.05, coat=1.0)
BARK = paint("Warm bark", "#B58A6A", 0.7, 0.0)
FX, FY = 0.0, 26.0
K.STAGE[0] = "fountain"
c = (FX, FY, 0)
K.lathe("Fountain basin", [(0.0, 4.0), (0.55, 4.0), (0.62, 3.85), (0.62, 3.6), (0.3, 3.5), (0.3, 0.3), (0.0, 0.3)], CREAM, center=c, segments=64, bevel=0.01)
K.lathe("Fountain basin gold", [(0.58, 3.98), (0.66, 3.98), (0.66, 3.86), (0.58, 3.86)], GOLD, center=c, segments=64)
K.cyl("Fountain water low", (FX, FY, 0.46), 3.5, 0.04, WATER, verts=64, bevel=0)
K.lathe("Fountain stem", [(0.3, 0.55), (1.3, 0.3), (1.5, 0.5), (1.6, 1.7), (1.72, 1.75), (1.72, 0.1), (0.3, 0.1)], WHITE, center=c, segments=48)
K.cyl("Fountain water mid", (FX, FY, 1.7), 1.6, 0.03, WATER, verts=48, bevel=0)
K.lathe("Fountain mid gold", [(1.70, 1.72), (1.78, 1.72), (1.78, 1.80), (1.70, 1.80)], GOLD, center=c, segments=48)
K.lathe("Fountain top", [(1.7, 0.22), (2.5, 0.16), (2.65, 0.3), (2.7, 0.8), (2.78, 0.82), (2.78, 0.05), (1.7, 0.05)], WHITE, center=c, segments=32)
K.cyl("Fountain water top", (FX, FY, 2.76), 0.74, 0.03, WATER, verts=32, bevel=0)
ball("Fountain finial", (FX, FY, 3.05), 0.22, GOLD)
for k in range(24):
    x, y, _ = polar(4.05, TAU * k / 24)
    ball("Fountain bulb", (FX + x, FY + y, 0.66), 0.07, BULB, sub=1)
for k in range(8):
    a = TAU * k / 8
    K.tube("Fountain jet", [(FX + 0.75 * math.cos(a), FY + 0.75 * math.sin(a), 2.78), (FX + 1.1 * math.cos(a), FY + 1.1 * math.sin(a), 3.0), (FX + 1.45 * math.cos(a), FY + 1.45 * math.sin(a), 2.4), (FX + 1.5 * math.cos(a), FY + 1.5 * math.sin(a), 1.75)], 0.035, WATER, res=2, round_corners=3)

K.STAGE[0] = "carts"
for (x, y, col, word, rot) in ((-7.0, 21.0, ROSE, "POPCORN", 0.5), (7.5, 20.5, MINT, "ICE CREAM", -0.5)):
    mk = len(K.PARTS)
    K.box("Cart body", (0, 0, 0.95), (1.9, 1.0, 0.9), col, 0.04)
    K.box("Cart counter", (0, 0, 1.43), (2.05, 1.12, 0.06), GOLD, 0.015)
    K.box("Cart panel", (0, -0.51, 0.95), (1.5, 0.03, 0.55), CREAM, 0.02)
    K.text("Cart sign", word, (0, -0.535, 0.95), 0.2, col, depth=0.004, spacing=1.08)
    for sx in (1, -1):
        K.cyl("Cart wheel", (sx * 0.6, -0.55, 0.36), 0.36, 0.06, GOLD_SOFT, axis="Y", verts=20, bevel=0.01)
        K.cyl("Cart post", (sx * 0.9, -0.45, 2.0), 0.025, 1.1, GOLD, verts=8, bevel=0)
        K.cyl("Cart post", (sx * 0.9, 0.45, 2.0), 0.025, 1.1, GOLD, verts=8, bevel=0)
    tent_roof("Cart awning", (0, 0, 0), 1.45, 0.08, 2.5, 3.15, 8, (col, WHITE), rib=GOLD, ns=5, na=3, rib_r=0.012)
    ball("Cart awning finial", (0, 0, 3.2), 0.07, GOLD)
    for k in range(8):
        ball("Cart bulb", polar(1.4, TAU * (k + 0.5) / 8, 2.45), 0.05, BULB, sub=1)
    place(mk, Matrix.Translation((x, y, 0)) @ Matrix.Rotation(rot, 4, "Z"))

K.STAGE[0] = "trees"
TREES = [(-10, 6), (10, 7), (-22, 12), (22, 12), (-30, 26), (-9, 35), (9, 30), (27, 22), (-28, 42), (-6, 58), (24, 60), (-22, 72), (0, 80), (20, 80), (-44, 44), (48, 14)]
for i, (x, y) in enumerate(TREES):
    r = random.Random(i)
    h = 2.2 + 1.4 * r.random()
    K.cyl("Tree trunk", (x, y, h / 2), 0.16, h, BARK, verts=8, bevel=0, r2=0.11)
    for j in range(3):
        s = 1.25 - 0.28 * j + 0.3 * r.random()
        K.blob("Tree crown", (x + r.uniform(-0.3, 0.3), y + r.uniform(-0.3, 0.3), h + 0.5 + 0.85 * j), (s, s, s * 0.9), (LEAF, LEAF2)[(i + j) % 2], sub=2, jitter=0.07, seed=i * 7 + j, smooth=False)

K.STAGE[0] = "benches"
for (x, y, rot) in ((-5.2, 22.5, -0.9), (5.2, 23.5, 0.9), (-5.5, 30.0, -2.2), (5.5, 30.0, 2.2), (-3.2, 9.0, -1.57), (3.2, 9.0, 1.57)):
    mk = len(K.PARTS)
    K.box("Bench seat", (0, 0, 0.46), (1.6, 0.45, 0.06), CREAM, 0.015)
    K.box("Bench back", (0, 0.2, 0.82), (1.6, 0.05, 0.4), CREAM, 0.015)
    for sx in (1, -1):
        K.tube("Bench leg", [(sx * 0.7, -0.2, 0), (sx * 0.7, -0.2, 0.44), (sx * 0.7, 0.22, 0.48), (sx * 0.7, 0.24, 1.02)], 0.025, GOLD, res=2, round_corners=1)
    place(mk, Matrix.Translation((x, y, 0)) @ Matrix.Rotation(rot, 4, "Z"))
finish("scenery", opts, ROOT, dict(fountain=[FX, FY]))

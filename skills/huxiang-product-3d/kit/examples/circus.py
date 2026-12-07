"""示例：马戏团大篷。直径 22 米，高 16.3 米：一圈条纹围布，两层条纹篷顶，正面一个带招牌的入口，四周拉着彩旗。
blender -b --factory-startup -P kit/examples/circus.py -- --hero --glb 1

尺寸表（米）：围布半径 11.0 高 3.4   大篷顶到 10.6（半径收到 2.6）   小篷顶 10.2 → 13.4   旗杆顶 16.3
  入口在正面（-Y）：门洞宽 3.6 高 3.0，门柱高 5.2   彩旗从小篷顶拉到半径 15 米的 12 根旗杆上
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bpy
from mathutils import Matrix, Vector
import pk as K
from park import *

opts = K.args()
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RW, ZW, NP = 11.0, 3.4, 24

K.STAGE[0] = "tent"
K.lathe("Tent ground ring", [(0.0, RW + 0.5), (0.10, RW + 0.5), (0.10, RW - 0.2), (0.0, RW - 0.2)], CREAM, segments=96, bevel=0.01)
tent_roof("Tent wall", (0, 0, 0), RW, RW - 0.12, 0.10, ZW, NP, (RASPBERRY, IVORY), ns=4, na=4, curve=1.0, sag=0.012)
tent_roof("Tent roof", (0, 0, 0), RW + 0.35, 2.6, ZW, 10.6, NP, (IVORY, RASPBERRY), rib=GOLD, ns=14, na=5, curve=1.25, sag=0.03, rib_r=0.035)
K.lathe("Tent eave band", [(ZW - 0.06, RW + 0.33), (ZW + 0.05, RW + 0.33), (ZW + 0.05, RW + 0.40), (ZW - 0.06, RW + 0.40)], GOLD, segments=96)
scallops("Tent", (0, 0, 0), RW + 0.38, ZW - 0.05, 48, 0.42, (IVORY, RASPBERRY), bead=GOLD, thick=0.025)
K.lathe("Tent collar", [(10.45, 2.75), (10.75, 2.75), (10.75, 2.4), (10.45, 2.4)], GOLD, segments=48)
tent_roof("Tent cupola", (0, 0, 0), 2.9, 0.25, 10.75, 13.4, 12, (RASPBERRY, IVORY), rib=GOLD, ns=8, na=4, curve=1.2, sag=0.03, rib_r=0.025)
scallops("Tent cupola", (0, 0, 0), 2.92, 10.75, 24, 0.24, (IVORY, RASPBERRY), bead=GOLD)
K.lathe("Tent finial", [(13.35, 0.30), (13.45, 0.30), (13.5, 0.20)] + K.arc(13.72, 0.0, 0.24, -50, 75, 10) + [(13.98, 0.07), (14.2, 0.03), (13.35, 0.03)], GOLD, segments=32)
K.cyl("Tent flag mast", (0, 0, 15.2), 0.03, 2.2, GOLD, verts=10, bevel=0)
ball("Tent flag mast ball", (0, 0, 16.32), 0.07, GOLD)
K.slab("Tent flag", [(0.0, 16.2), (0.0, 15.3), (1.5, 15.55), (1.05, 15.75), (1.5, 15.95)], -0.006, 0.006, RASPBERRY, axis="Y", center=(0.03, 0, 0), bevel=0, smooth=False)
for g in range(NP):
    a = TAU * g / NP
    K.cyl("Tent wall pole", polar(RW + 0.05, a, ZW / 2 + 0.05), 0.05, ZW - 0.1, GOLD_SOFT, verts=10, bevel=0)
    for i in range(1, 13):
        k = i / 14
        ball("Tent rib bulb", polar(K.lerp(RW + 0.35, 2.6, k), a, ZW + (10.6 - ZW) * k ** 1.25 + 0.08), 0.06, BULB, sub=1)
for k in range(96):
    ball("Tent eave bulb", polar(RW + 0.47, TAU * k / 96, ZW + 0.10), 0.065, BULB, sub=1)
for k in range(24):
    ball("Tent cupola bulb", polar(2.98, TAU * k / 24, 10.86), 0.06, BULB, sub=1)

# ---- 入口：两根门柱，一道拱形招牌，两片拉开的帘子，里面透出暖光
K.STAGE[0] = "entrance"
YF = -RW - 0.05
GLOWIN = K.lume("Warm interior glow", (1.0, 0.72, 0.38), glow=3.0)
K.box("Entrance glow", (0, YF + 0.02, 1.55), (3.5, 0.06, 2.9), GLOWIN, 0)
for sx in (1, -1):
    K.cyl("Entrance pillar", (sx * 2.25, YF - 0.25, 2.6), 0.22, 5.2, IVORY, verts=24, bevel=0.02)
    for z in (0.25, 1.4, 2.6, 3.8, 5.0):
        K.lathe("Entrance pillar band", [(z - 0.07, 0.225), (z + 0.07, 0.225), (z + 0.07, 0.26), (z - 0.07, 0.26)], GOLD if z in (0.25, 5.0) else RASPBERRY, center=(sx * 2.25, YF - 0.25, 0), segments=24)
    ball("Entrance pillar lamp", (sx * 2.25, YF - 0.25, 5.5), 0.30, BULB, sub=3)
    cur = [(sx * 1.78, 3.05), (sx * 0.05, 3.05), (sx * 0.5, 2.3), (sx * 1.25, 1.5), (sx * 1.55, 0.75), (sx * 1.78, 0.1)]
    K.slab("Entrance curtain", cur if sx > 0 else cur[::-1], 0.0, 0.06, RASPBERRY, axis="Y", center=(0, YF - 0.06, 0), bevel=0.015)
    K.tube("Entrance curtain tie", [(sx * 1.2, YF - 0.16, 1.55), (sx * 1.55, YF - 0.18, 1.42), (sx * 1.82, YF - 0.16, 1.5)], 0.035, GOLD, res=2, round_corners=1)
arch = [(-2.6, 3.15)] + [(2.6 * math.cos(math.pi - math.pi * k / 20), 3.15 + 1.9 * math.sin(math.pi * k / 20)) for k in range(21)] + [(2.6, 3.15)]
K.slab("Entrance arch board", arch, 0.0, 0.14, IVORY, axis="Y", center=(0, YF - 0.30, 0), bevel=0.02)
K.slab("Entrance arch gold back", [(x * 1.05, 3.1 + (z - 3.15) * 1.08) for x, z in arch], 0.0, 0.08, GOLD, axis="Y", center=(0, YF - 0.22, 0), bevel=0.02)
K.text("Entrance sign", "CIRCUS", (0, YF - 0.455, 3.86), 0.86, RASPBERRY, depth=0.012, spacing=1.12)
for k in range(15):
    a = math.pi * (k + 0.5) / 15
    ball("Entrance arch bulb", (2.42 * math.cos(a), YF - 0.47, 3.20 + 1.72 * math.sin(a)), 0.075, BULB, sub=1)
K.box("Entrance carpet", (0, YF - 2.2, 0.012), (3.2, 4.4, 0.024), RASPBERRY, 0.006)
for sx in (1, -1):
    K.box("Entrance carpet gold edge", (sx * 1.64, YF - 2.2, 0.016), (0.08, 4.4, 0.03), GOLD, 0.006)

# ---- 彩旗：从小篷顶拉到四周的旗杆
K.STAGE[0] = "bunting"
for k in range(12):
    a = TAU * (k + 0.5) / 12
    foot = polar(15.0, a, 0)
    if abs(foot[0]) < 3.2 and foot[1] < 0:
        continue
    K.cyl("Bunting pole", (foot[0], foot[1], 2.6), 0.06, 5.2, IVORY, verts=12, bevel=0.01)
    K.lathe("Bunting pole foot", [(0.0, 0.22), (0.14, 0.22), (0.20, 0.08), (0.0, 0.08)], GOLD, center=(foot[0], foot[1], 0), segments=16)
    ball("Bunting pole lamp", (foot[0], foot[1], 5.34), 0.16, BULB)
    bunting("Bunting", polar(2.95, a, 10.8), (foot[0], foot[1], 5.15), 18, 1.3, (RASPBERRY, IVORY, GOLD_SOFT), size=0.5, rope=GOLD_SOFT)

finish("circus", opts, ROOT, dict(radius=RW), hero=((-104, 3, 2.1, 40), (0, 0, 7.2), 17.0, [((0, -13.5, 3.2), 500)]))

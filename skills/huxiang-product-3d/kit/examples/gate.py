"""示例：乐园大门和路灯。大门宽 14 米、高 9.8 米：两座带尖顶的门楼，中间一道拱形招牌。路灯高 4.2 米，做一盏、其余共用几何。
blender -b --factory-startup -P kit/examples/gate.py -- --hero --glb 1
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bpy
from mathutils import Matrix, Vector
import pk as K
from park import *

opts = K.args()
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

K.STAGE[0] = "gate"
for sx in (1, -1):
    c = (sx * 5.4, 0, 0)
    K.lathe("Gate tower base", [(0.0, 1.45), (0.5, 1.45), (0.6, 1.25), (0.0, 1.25)], CREAM, center=c, segments=8, bevel=0.01)
    K.lathe("Gate tower", [(0.5, 1.2), (5.6, 1.1), (5.6, 0.9), (0.5, 0.9)], BLUSH, center=c, segments=8)
    for z in (0.62, 2.2, 3.9, 5.5):
        K.lathe("Gate tower gold band", [(z, 1.19 - 0.02 * z / 5.6 * 5), (z + 0.12, 1.19 - 0.02 * z / 5.6 * 5), (z + 0.12, 1.26), (z, 1.26)], GOLD, center=c, segments=8)
    K.lathe("Gate tower eave", [(5.6, 1.55), (5.75, 1.55), (5.75, 1.0), (5.6, 1.0)], GOLD, center=c, segments=8)
    tent_roof("Gate tower roof", c, 1.62, 0.10, 5.75, 8.3, 8, (PINK, WHITE), rib=GOLD, ns=8, na=3, curve=1.3, sag=0.03, rib_r=0.02)
    ball("Gate tower finial", (c[0], 0, 8.42), 0.14, GOLD)
    K.cyl("Gate tower mast", (c[0], 0, 9.1), 0.016, 1.3, GOLD, verts=8, bevel=0)
    K.slab("Gate tower flag", [(0.0, 9.72), (0.0, 9.25), (0.72, 9.48)], -0.005, 0.005, (TEAL, LILAC)[sx > 0], axis="Y", center=(c[0] + 0.016, 0, 0), bevel=0, smooth=False)
    for k in range(8):
        a = TAU * (k + 0.5) / 8
        ball("Gate tower bulb", (c[0] + 1.56 * math.cos(a), 1.56 * math.sin(a), 5.52), 0.07, BULB, sub=1)
        mk = len(K.PARTS)
        K.slab("Gate tower window", K.rounded_rect(0.42, 0.9, 0.2), 0.0, 0.03, (MINT, SKY)[k % 2], axis="Y", center=(0, 0, 3.05), bevel=0.006)
        K.slab("Gate tower window frame", K.rounded_rect(0.52, 1.0, 0.25), 0.0, 0.015, GOLD, axis="Y", center=(0, 0, 3.05), bevel=0.005)
        place(mk, Matrix.Translation(c) @ at_ring(1.08, a))
arch = [(-4.5, 4.3)] + [(4.5 * math.cos(math.pi - math.pi * k / 28), 4.3 + 2.3 * math.sin(math.pi * k / 28)) for k in range(29)] + [(4.5, 4.3)] + \
       [(4.5 * math.cos(math.pi * k / 28) * 0.86, 4.3 + 1.25 * math.sin(math.pi * k / 28)) for k in range(29)]
K.slab("Gate arch", arch, -0.14, 0.14, CREAM, axis="Y", bevel=0.02)
K.slab("Gate arch gold edge", [(x * 1.02, 4.3 + (z - 4.3) * 1.05) for x, z in arch[:31]] + [(x * 0.98, 4.3 + (z - 4.3) * 0.94) for x, z in arch[31:]], -0.10, 0.10, GOLD, axis="Y", bevel=0.02)
K.text("Gate sign", "DREAM PARK", (0, -0.165, 5.72), 0.62, ROSE, depth=0.012, spacing=1.12)
for k in range(27):
    a = math.pi * (k + 0.5) / 27
    ball("Gate arch bulb", (4.34 * math.cos(a), -0.2, 4.36 + 2.18 * math.sin(a)), 0.085, BULB, sub=1)
bunting("Gate bunting", (-4.4, -0.1, 4.25), (4.4, -0.1, 4.25), 22, 0.75, (ROSE, MINT, BUTTER, LILAC), size=0.42, rope=GOLD_SOFT)

# ---- 路灯：一盏原件，其余共用几何。位置是乐园总图里的坐标（大门在原点，往里是 +Y）
K.STAGE[0] = "lamps"


def lamp(tag):
    K.lathe(f"{tag} foot", [(0.0, 0.28), (0.12, 0.28), (0.30, 0.10), (0.0, 0.10)], GOLD_SOFT, segments=20)
    K.cyl(f"{tag} post", (0, 0, 1.75), 0.055, 3.1, WHITE, verts=12, bevel=0)
    for z in (0.5, 1.9, 3.2):
        K.lathe(f"{tag} band", [(z, 0.058), (z + 0.08, 0.058), (z + 0.08, 0.08), (z, 0.08)], GOLD, segments=16)
    for sx in (1, -1):
        K.tube(f"{tag} arm", [(0, 0, 3.25), (sx * 0.25, 0, 3.55), (sx * 0.55, 0, 3.55), (sx * 0.62, 0, 3.38)], 0.022, GOLD, res=2, round_corners=2)
        ball(f"{tag} globe", (sx * 0.62, 0, 3.22), 0.17, BULB, sub=3)
    ball(f"{tag} top globe", (0, 0, 3.95), 0.22, BULB, sub=3)
    K.lathe(f"{tag} top collar", [(3.3, 0.06), (3.72, 0.06), (3.76, 0.15), (3.70, 0.16), (3.3, 0.085)], GOLD, segments=16)
    ball(f"{tag} finial", (0, 0, 4.2), 0.045, GOLD, sub=1)


SPOTS = [(-4, 6), (4, 6), (-4, 14), (4, 14), (-7, 30), (7, 30), (-12, 42), (10, 48), (-18, 48), (0, 58), (22, 52), (26, 26)]
mk = len(K.PARTS)
lamp("Lamp 01")
place(mk, Matrix.Translation((*SPOTS[0], 0)))
src = list(K.PARTS[mk:])
for i, (x, y) in enumerate(SPOTS[1:]):
    K.clone(src, Matrix.Translation((x - SPOTS[0][0], y - SPOTS[0][1], 0)), tag=f"Lamp {i + 2:02d}")

finish("gate", opts, ROOT, dict(lamps=SPOTS), hero=((-100, 2, 2.0, 40), (0, 0, 4.6), 14.0, [((0, -2, 3.0), 300)]))

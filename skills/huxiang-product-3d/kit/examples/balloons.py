"""示例：热气球转盘。八只条纹热气球挂在转臂上，下面吊着藤篮。总高 11.6 米，转盘直径 16.4 米。
blender -b --factory-startup -P kit/examples/balloons.py -- --hero --glb 1
尺寸表（米）：底台半径 5.0 高 0.4   中柱高 8.4   转臂末端半径 6.5、高 10.0   气球高 3.7、最宽 1.65   藤篮底离地 4.5
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bpy
from mathutils import Matrix, Vector
import pk as K
from park import *

opts = K.args()
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

RA, ZA = 6.5, 10.0
K.STAGE[0] = "base"
K.lathe("Base step", [(0.0, 5.0), (0.2, 5.0), (0.2, 4.7), (0.0, 4.7)], CREAM, segments=64, bevel=0.01)
K.cyl("Base body", (0, 0, 0.3), 4.7, 0.2, BLUSH, verts=64, bevel=0.012)
K.cyl("Base deck", (0, 0, 0.406), 4.65, 0.012, DECK, verts=64, bevel=0)
for k in range(24):
    ball("Base bulb", polar(4.85, TAU * k / 24, 0.27), 0.06, BULB, sub=1)
K.lathe("Base column", [(0.4, 1.3), (0.7, 1.3), (0.9, 0.85), (7.6, 0.6), (7.6, 0.2), (0.4, 0.2)], WHITE, segments=40)
for i, z in enumerate((1.4, 3.0, 4.6, 6.2)):
    r_ = K.lerp(0.85, 0.6, (z - 0.9) / 6.7)
    K.lathe("Base column band", [(z, r_), (z + 0.9, r_ - 0.03), (z + 0.9, r_ + 0.015), (z, r_ + 0.03)], (ROSE, MINT, SKY, LILAC)[i], segments=40)
    K.lathe("Base column gold", [(z - 0.1, r_ + 0.005), (z, r_), (z, r_ + 0.05), (z - 0.1, r_ + 0.055)], GOLD, segments=40)
K.STAGE[0] = "rotor"
K.lathe("Rotor hub", [(7.5, 0.7), (7.8, 1.1), (8.4, 1.1), (8.6, 0.6), (8.6, 0.2), (7.5, 0.2)], GOLD_SOFT, segments=40)
K.lathe("Rotor cap", [(8.6, 0.62)] + K.arc(8.95, 0.0, 0.55, -40, 80, 10) + [(9.6, 0.05), (8.6, 0.05)], GOLD, segments=40)
for k in range(8):
    a = TAU * k / 8
    strut("Rotor arm", polar(1.0, a, 8.2), polar(RA, a, ZA), 0.07, WHITE, square=True)
    strut("Rotor arm stay", polar(0.5, a, 9.3), polar(RA * 0.7, a, 8.2 + (ZA - 8.2) * 0.7), 0.016, GOLD_SOFT, verts=6)
    for j in range(1, 9):
        ball("Rotor arm bulb", polar(1.0 + (RA - 1.0) * j / 9, a, 8.2 + (ZA - 8.2) * j / 9 + 0.11), 0.055, BULB, sub=1)
    ball("Rotor hub bulb", polar(1.14, a + TAU / 16, 8.1), 0.07, BULB, sub=1)

K.STAGE[0] = "balloons"
PROF = [(-0.25, 0.10), (-0.45, 0.62), (-0.95, 1.20), (-1.60, 1.58), (-2.25, 1.62), (-2.90, 1.32), (-3.45, 0.80), (-3.85, 0.36)]
COMBO = ((ROSE, WHITE), (MINT, WHITE), (SKY, BUTTER), (LILAC, WHITE))


def balloon(tag, mats):
    """局部原点在吊点上：气球在下面，再往下是藤篮。"""
    prof = cr(PROF, 3)
    for g in range(12):
        a0, a1 = TAU * g / 12, TAU * (g + 1) / 12
        vs, fs = [], []
        for i, (z, r_) in enumerate(prof):
            for j in range(4):
                a = K.lerp(a0, a1, j / 3)
                rr_ = r_ * (1 - 0.03 * math.sin(math.pi * j / 3))
                vs.append((rr_ * math.cos(a), rr_ * math.sin(a), z))
        for i in range(len(prof) - 1):
            for j in range(3):
                q = i * 4 + j
                fs.append((q, q + 4, q + 5, q + 1))
        K._mesh(f"{tag} envelope", vs, fs, mats[g % 2], smooth=True, sharp=80)
    K.cyl(f"{tag} top cap", (0, 0, -0.22), 0.14, 0.12, GOLD, verts=16, bevel=0.01)
    K.lathe(f"{tag} mouth ring", [(-3.9, 0.34), (-3.8, 0.34), (-3.8, 0.40), (-3.9, 0.40)], GOLD, segments=24)
    K.lathe(f"{tag} basket", [(-5.5, 0.52), (-4.75, 0.62), (-4.75, 0.55), (-5.42, 0.46), (-5.42, 0.05), (-5.5, 0.05)], BUTTER, segments=24)
    K.lathe(f"{tag} basket rim", [(-4.78, 0.54), (-4.70, 0.54), (-4.70, 0.66), (-4.78, 0.66)], GOLD, segments=24)
    K.lathe(f"{tag} basket band", [(-5.15, 0.565), (-5.05, 0.58), (-5.05, 0.60), (-5.15, 0.585)], mats[0], segments=24)
    for k in range(4):
        a = TAU * (k + 0.5) / 4
        strut(f"{tag} rope", polar(0.58, a, -4.74), polar(0.36, a, -3.86), 0.012, GOLD_SOFT, verts=5)
    for k in range(8):
        ball(f"{tag} bulb", polar(0.44, TAU * k / 8, -3.9), 0.045, BULB, sub=1)


orig = {}
for i in range(8):
    a = TAU * i / 8
    c = i % 4
    M = Matrix.Translation(polar(RA, a, ZA)) @ Matrix.Rotation(a, 4, "Z")
    if c not in orig:
        mk = len(K.PARTS)
        balloon(f"Balloon {i + 1:02d}", COMBO[c])
        place(mk, M)
        orig[c] = (list(K.PARTS[mk:]), M)
    else:
        K.clone(orig[c][0], M @ orig[c][1].inverted(), tag=f"Balloon {i + 1:02d}")
finish("balloons", opts, ROOT, dict(ra=RA, za=ZA), hero=((-104, 2, 2.2, 40), (0, 0, 5.6), 12.5, [((0, -4, 3), 200)]))

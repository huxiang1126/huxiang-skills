"""示例：一座摩天轮（原创款式）。轮径 22 米，总高 25.8 米，16 个带伞顶的吊舱，九百多盏灯。和旋转木马是同一座乐园的风格。
blender -b --factory-startup -P kit/examples/ferris.py                    # 只建模 + 体检
blender -b --factory-startup -P kit/examples/ferris.py -- --preview      # 白天的多角度预览拼图
blender -b --factory-startup -P kit/examples/ferris.py -- --hero         # 黄昏亮灯的主图
blender -b --factory-startup -P kit/examples/ferris.py -- --glb out/kit/ferris.glb

尺寸表（米）。轮面在 X–Z 平面，轴沿 Y，正面朝 -Y：
  轮轴高 14.7    轮半径 11.0    两片轮圈相距 2.3（y = ±1.15）
  中圈半径 7.4   内圈半径 3.8   辐条 16 根 × 2 片
  吊舱 16 个：伞顶半径 1.09，轴到舱底 2.74；最低处舱底离地 0.96
  支架：每侧两条腿，脚距 12.8，脚在 y = ±2.85
  站台 9.6 × 6.4，台面高 0.60    售票亭在左前方，高 3.9
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bpy
from mathutils import Matrix, Vector

import pk as K
from park import *          # 乐园的共同风格。它会新开一个空场景

opts = K.args()
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HUB, R, YR, NG = 14.7, 11.0, 1.15, 16
GS = 1.18                    # 吊舱比真实比例放大一点，远看才可爱
RM, RI = 7.4, 3.8            # 中圈、内圈
YS = 1.95                    # 支架所在的平面


def wp(r, a, y=0.0):
    """轮面上的一点：半径、角度（从 +X 起，朝上转）、离轮面中心的 y。"""
    return (r * math.cos(a), y, HUB + r * math.sin(a))


def ga(i):
    return -math.pi / 2 + TAU * i / NG          # 第 0 个吊舱在最低处


# ================================================================== 轮子
K.STAGE[0] = "wheel"
for s in (1, -1):
    y = s * YR
    K.lathe("Wheel outer rim", [(-0.07, R - 0.10), (0.07, R - 0.10), (0.07, R + 0.10), (-0.07, R + 0.10)], BLUSH, center=(0, y, HUB), axis="Y", segments=128)
    K.lathe("Wheel rim gold edge", [(s * 0.07, R - 0.12), (s * 0.095, R - 0.12), (s * 0.095, R + 0.12), (s * 0.07, R + 0.12)] if s > 0 else
            [(s * 0.095, R - 0.12), (s * 0.07, R - 0.12), (s * 0.07, R + 0.12), (s * 0.095, R + 0.12)], GOLD, center=(0, y, HUB), axis="Y", segments=128)
    K.lathe("Wheel middle ring", [(-0.04, RM - 0.04), (0.04, RM - 0.04), (0.04, RM + 0.04), (-0.04, RM + 0.04)], WHITE, center=(0, y, HUB), axis="Y", segments=96)
    K.lathe("Wheel inner ring", [(-0.04, RI - 0.04), (0.04, RI - 0.04), (0.04, RI + 0.04), (-0.04, RI + 0.04)], WHITE, center=(0, y, HUB), axis="Y", segments=64)
    for i in range(NG):
        a, b = ga(i), ga(i + 1)
        strut("Wheel spoke", wp(0.85, a, y), wp(R - 0.05, a, y), 0.065, WHITE, square=True)
        strut("Wheel lattice", wp(RM, a, y), wp(R - 0.06, b, y), 0.022, GOLD_SOFT, verts=6)       # 中圈到外圈：一对交叉拉杆
        strut("Wheel lattice", wp(RM, b, y), wp(R - 0.06, a, y), 0.022, GOLD_SOFT, verts=6)
        strut("Wheel lattice", wp(RI, a, y), wp(RM, b, y), 0.022, GOLD_SOFT, verts=6)
        ball("Wheel node", wp(RM, a, y), 0.075, GOLD, sub=1)
        ball("Wheel node", wp(RI, a, y), 0.065, GOLD, sub=1)
        for k in range(15):                                                                       # 辐条上一串灯
            ball("Wheel spoke bulb", wp(1.9 + 0.6 * k, a, y + s * 0.085), 0.045, BULB, sub=1)
    for k in range(144):                                                                          # 轮圈上一圈灯
        ball("Wheel rim bulb", wp(R, TAU * k / 144, y + s * 0.125), 0.055, BULB, sub=1)
    # 轮心的徽章：金盘、十六道光芒、一颗宝石、一圈灯
    yy = y + s * 0.20
    K.lathe("Wheel hub medallion", [(0.0, 0.05), (0.0, 1.55), (s * 0.05, 1.55), (s * 0.10, 1.30), (s * 0.10, 0.05)] if s < 0 else
            [(0.0, 1.55), (0.0, 0.05), (s * 0.10, 0.05), (s * 0.10, 1.30), (s * 0.05, 1.55)], GOLD, center=(0, yy, HUB), axis="Y", segments=64)
    for k in range(16):
        a = TAU * k / 16
        L_ = 2.75 if k % 2 == 0 else 2.15
        w_ = 0.20
        tri = [(1.2 * math.cos(a - w_), 1.2 * math.sin(a - w_)), (L_ * math.cos(a), L_ * math.sin(a)), (1.2 * math.cos(a + w_), 1.2 * math.sin(a + w_))]
        K.slab("Wheel hub ray", tri, 0.0 if s < 0 else -0.04, 0.04 if s < 0 else 0.0, GOLD_SOFT if k % 2 else GOLD, axis="Y", center=(0, yy, HUB), bevel=0.006, smooth=False)
    ball("Wheel hub jewel", (0, yy + s * 0.16, HUB), 0.42, JEWELS[0], sub=3)
    K.lathe("Wheel hub jewel collar", [(-0.05, 0.42), (0.05, 0.42), (0.05, 0.52), (-0.05, 0.52)], GOLD, center=(0, yy + s * 0.10, HUB), axis="Y", segments=48)
    for k in range(24):
        ball("Wheel hub bulb", wp(1.42, TAU * k / 24, yy + s * 0.13), 0.06, BULB, sub=1)
K.cyl("Wheel hub barrel", (0, 0, HUB), 0.85, 2 * YR + 0.3, GOLD_SOFT, axis="Y", verts=48, bevel=0.02)
for i in range(NG):
    a = ga(i)
    strut("Wheel axle", wp(R, a, -YR - 0.12), wp(R, a, YR + 0.12), 0.045, GOLD, verts=12)
    strut("Wheel cross tie", wp(RM, a, -YR), wp(RM, a, YR), 0.028, GOLD_SOFT, verts=8)
    if i % 2 == 0:
        strut("Wheel cross tie", wp(RI, a, -YR), wp(RI, a, YR), 0.028, GOLD_SOFT, verts=8)

# ================================================================== 吊舱：做四种颜色，其余的照样再摆（几何共用）
K.STAGE[0] = "gondolas"
GCOL = (ROSE, MINT, SKY, LILAC)


def gondola(tag, col):
    """局部原点在吊轴上，舱往下挂。"""
    K.cyl(f"{tag} axle sleeve", (0, 0, 0), 0.075, 1.55, GOLD, axis="Y", verts=16, bevel=0.01)
    for s in (1, -1):
        K.tube(f"{tag} hanger arm", [(0, s * 0.72, 0), (0, s * 0.72, -0.32), (0, s * 0.52, -0.60), (0, s * 0.30, -0.72)], 0.028, GOLD, res=2, round_corners=2)
    tent_roof(f"{tag} roof", (0, 0, 0), 0.92, 0.06, -0.80, -0.36, 8, (col, WHITE), rib=GOLD, ns=6, na=3, curve=0.72, sag=0.02, rib_r=0.013)
    K.cyl(f"{tag} roof underside", (0, 0, -0.815), 0.90, 0.02, CREAM, verts=32, bevel=0)
    K.lathe(f"{tag} roof gold band", [(-0.835, 0.90), (-0.785, 0.90), (-0.785, 0.94), (-0.835, 0.94)], GOLD, segments=48)
    ball(f"{tag} roof finial", (0, 0, -0.32), 0.065, GOLD)
    for k in range(8):
        a = TAU * (k + 0.5) / 8
        ball(f"{tag} roof bulb", (0.955 * math.cos(a), 0.955 * math.sin(a), -0.81), 0.04, BULB, sub=1)
    for k in range(6):
        a = TAU * (k + 0.5) / 6
        K.cyl(f"{tag} post", (0.76 * math.cos(a), 0.76 * math.sin(a), -1.16), 0.02, 0.70, GOLD, verts=8, bevel=0)
    K.lathe(f"{tag} tub", [(-1.50, 0.80), (-1.62, 0.85), (-1.90, 0.84), (-2.20, 0.66), (-2.32, 0.50), (-2.32, 0.05), (-2.24, 0.05), (-2.24, 0.46),
                           (-2.14, 0.60), (-1.90, 0.77), (-1.56, 0.75)], col, segments=48)
    K.lathe(f"{tag} tub gold rim", [(-1.525, 0.74), (-1.475, 0.74), (-1.475, 0.83), (-1.525, 0.83)], GOLD, segments=48)
    K.lathe(f"{tag} tub gold band", [(-1.93, 0.835), (-1.87, 0.835), (-1.87, 0.862), (-1.93, 0.862)], GOLD, segments=48)
    K.lathe(f"{tag} tub foot ring", [(-2.345, 0.30), (-2.30, 0.30), (-2.30, 0.52), (-2.345, 0.52)], GOLD_SOFT, segments=32)
    K.lathe(f"{tag} bench", [(-2.03, 0.40), (-1.97, 0.40), (-1.97, 0.73), (-2.03, 0.73)], CREAM, segments=32)
    for k in range(8):
        a = TAU * k / 8
        ball(f"{tag} tub jewel", (0.868 * math.cos(a), 0.868 * math.sin(a), -1.74), 0.035, JEWELS[k % 3], sub=1)


for c in range(4):
    mk = len(K.PARTS)
    gondola(f"Gondola {c + 1:02d}", GCOL[c])
    place(mk, Matrix.Translation(wp(R, ga(c))) @ Matrix.Scale(GS, 4))
    originals = list(K.PARTS[mk:])
    for i in range(c + 4, NG, 4):
        K.clone(originals, Matrix.Translation(Vector(wp(R, ga(i))) - Vector(wp(R, ga(c)))), tag=f"Gondola {i + 1:02d}")

# ================================================================== 支架
K.STAGE[0] = "support"
FX, FY = 6.4, 2.85
for s in (1, -1):
    top = Vector((0, s * YS, HUB))
    K.cyl("Support bearing", top, 0.55, 0.50, GOLD, axis="Y", verts=32, bevel=0.03)
    K.cyl("Support bearing cap", top + Vector((0, s * 0.28, 0)), 0.30, 0.12, ROSE, axis="Y", verts=32, bevel=0.02)
    for sx in (1, -1):
        foot = Vector((sx * FX, s * FY, 0.45))
        strut("Support leg", foot, top, 0.17, WHITE, square=True)
        K.box("Support plinth", (foot.x, foot.y, 0.25), (1.15, 1.15, 0.50), CREAM, 0.03)
        K.box("Support plinth gold cap", (foot.x, foot.y, 0.515), (1.05, 1.05, 0.05), GOLD, 0.01)
        ball("Support plinth bulb", (foot.x - sx * 0.25, foot.y - 0.55 * (1 if s < 0 else -1) * (-1), 0.62), 0.07, BULB, sub=1)

    def leg(sx, z):
        k = 1 - z / HUB
        return Vector((sx * FX * k, s * (YS + (FY - YS) * k), z))

    for z in (4.2, 8.6):
        strut("Support brace", leg(-1, z), leg(1, z), 0.07, WHITE, square=True)
        ball("Support node", leg(-1, z), 0.14, GOLD); ball("Support node", leg(1, z), 0.14, GOLD)
    for z0, z1 in ((0.6, 4.2), (4.2, 8.6)):
        strut("Support cross rod", leg(-1, z0), leg(1, z1), 0.028, GOLD_SOFT, verts=8)
        strut("Support cross rod", leg(1, z0), leg(-1, z1), 0.028, GOLD_SOFT, verts=8)
    for sx in (1, -1):
        for k in range(1, 12):                                                                    # 腿上一串灯
            p = leg(sx, 0.9 + (HUB - 2.2) * k / 12)
            ball("Support leg bulb", (p.x, p.y + s * 0.20, p.z), 0.05, BULB, sub=1)

# ================================================================== 站台、台阶、栏杆
K.STAGE[0] = "deck"
DW, DD, DZ = 9.6, 6.4, 0.60
K.slab("Deck base", K.rounded_rect(DW + 0.3, DD + 0.3, 0.9), 0.0, 0.16, BLUSH, bevel=0.02)
K.slab("Deck body", K.rounded_rect(DW, DD, 0.8), 0.16, DZ - 0.03, CREAM, bevel=0.015)
K.slab("Deck gold trim", K.rounded_rect(DW + 0.06, DD + 0.06, 0.83), DZ - 0.07, DZ - 0.03, GOLD, bevel=0.008)
K.slab("Deck floor", K.rounded_rect(DW - 0.1, DD - 0.1, 0.75), DZ - 0.03, DZ, DECK, bevel=0.006)
for k in range(3):
    K.box("Deck step", (0, -DD / 2 - 0.22 - 0.36 * k, (DZ - 0.15 * (k + 1)) / 2), (2.8, 0.40, DZ - 0.15 * (k + 1)), CREAM, 0.012)
    K.box("Deck step gold nosing", (0, -DD / 2 - 0.40 - 0.36 * k, DZ - 0.15 * (k + 1) - 0.012), (2.84, 0.04, 0.03), GOLD, 0.006)
per = K.rounded_rect(DW - 0.35, DD - 0.35, 0.65, n=3)
path, runs = [], []
for x, yv in per + per[:1]:
    gap = yv < -DD / 2 + 0.5 and abs(x) < 1.6                                                      # 正面留一个入口
    if gap:
        if path:
            runs.append(path); path = []
    else:
        path.append((x, yv))
if path:
    runs.append(path)
for run in runs:
    for zz, rr_ in ((DZ + 1.02, 0.028), (DZ + 0.55, 0.018)):
        K.tube("Deck rail", [(x, yv, zz) for x, yv in run], rr_, GOLD, res=2, round_corners=0)
    for j, (x, yv) in enumerate(run):
        K.cyl("Deck rail post", (x, yv, DZ + 0.52), 0.03, 1.04, GOLD, verts=10, bevel=0)
        ball("Deck rail post bulb", (x, yv, DZ + 1.10), 0.06, BULB, sub=1)
for sx in (1, -1):                                                                                 # 入口两侧的门柱
    K.cyl("Deck gate post", (sx * 1.62, -DD / 2 + 0.18, DZ + 0.85), 0.07, 1.7, ROSE, verts=16, bevel=0.01)
    ball("Deck gate lamp", (sx * 1.62, -DD / 2 + 0.18, DZ + 1.86), 0.16, BULB)
    K.lathe("Deck gate lamp collar", [(DZ + 1.68, 0.075), (DZ + 1.74, 0.075), (DZ + 1.74, 0.12), (DZ + 1.68, 0.12)], GOLD, center=(sx * 1.62, -DD / 2 + 0.18, 0), segments=24)

# ================================================================== 售票亭
K.STAGE[0] = "booth"
BX, BY = -7.6, -4.6
K.lathe("Booth base", [(0.0, 1.12), (0.12, 1.12), (0.12, 1.02), (0.0, 1.02)], GOLD_SOFT, center=(BX, BY, 0), segments=6)
K.lathe("Booth lower wall", [(0.12, 1.0), (1.05, 1.0), (1.05, 0.9), (0.12, 0.9)], ROSE, center=(BX, BY, 0), segments=6)
K.lathe("Booth counter", [(1.05, 1.10), (1.12, 1.10), (1.12, 0.86), (1.05, 0.86)], GOLD, center=(BX, BY, 0), segments=6)
for k in range(6):
    a = TAU * k / 6
    K.cyl("Booth corner post", (BX + 0.98 * math.cos(a), BY + 0.98 * math.sin(a), 1.66), 0.045, 1.10, WHITE, verts=10, bevel=0)
K.lathe("Booth back panels", [(1.12, 0.93), (2.20, 0.93), (2.20, 0.88), (1.12, 0.88)], CREAM, center=(BX, BY, 0), segments=6)
K.lathe("Booth eave", [(2.20, 1.22), (2.30, 1.22), (2.30, 0.9), (2.20, 0.9)], GOLD, center=(BX, BY, 0), segments=6)
tent_roof("Booth roof", (BX, BY, 0), 1.36, 0.08, 2.30, 3.35, 12, (PINK, WHITE), rib=GOLD, ns=8, na=3, curve=1.25, sag=0.03, rib_r=0.016)
ball("Booth roof finial", (BX, BY, 3.43), 0.10, GOLD)
K.cyl("Booth flag mast", (BX, BY, 3.78), 0.012, 0.60, GOLD, verts=8, bevel=0)
K.slab("Booth flag", [(0.0, 4.06), (0.0, 3.82), (0.34, 3.94)], -0.004, 0.004, TEAL, axis="Y", center=(BX + 0.012, BY, 0), bevel=0, smooth=False)
for k in range(12):
    a = TAU * (k + 0.5) / 12
    ball("Booth eave bulb", (BX + 1.30 * math.cos(a), BY + 1.30 * math.sin(a), 2.17), 0.05, BULB, sub=1)
K.box("Booth sign", (BX, BY - 1.06, 2.52), (1.30, 0.06, 0.34), CREAM, 0.02)
K.box("Booth sign gold frame", (BX, BY - 1.04, 2.52), (1.38, 0.05, 0.42), GOLD, 0.02)
K.text("Booth sign text", "TICKETS", (BX, BY - 1.095, 2.52), 0.20, ROSE, depth=0.004, spacing=1.1)

rep = K.check()
out = os.path.join(ROOT, "out", "kit")
RES = tuple(int(v) for v in str(opts.get("res", "960x600")).split("x"))
if opts.get("preview"):
    K.preview(out, "ferris", views=("hero", "front", "side"), closeups=(("gondola", (0, 0, 2.2), 0.42), ("hub", (0, -1.4, HUB), 0.60), ("booth", (BX, BY, 2.0), 0.50)),
              samples=int(opts.get("samples", 48)), res=RES)
if opts.get("hero"):
    sc = dusk(int(opts.get("samples", 160)), tuple(int(v) for v in str(opts.get("res", "1500x1875")).split("x")), key=float(opts.get("key", 40000)),
              key_from=(-30, -40, 30), aim=(0, 0, 12), spread=30.0)
    for i in range(NG):                                              # 每个吊舱里一点暖光
        x, y, z = wp(R, ga(i))
        K.point_light("gondola glow", (x, y, z - 1.2), float(opts.get("warm", 40)), srgb("#FFCF8A"), 0.2)
    for sx in (-3, 0, 3):
        K.point_light("deck glow", (sx, -1.5, 3.0), float(opts.get("warm", 40)) * 3, srgb("#FFD9A0"), 0.4)
    sc.view_settings.exposure = float(opts.get("exposure", 0.0))
    os.makedirs(out, exist_ok=True)
    K.shoot(os.path.join(out, "ferris_hero.png"), (-108, -1.5, 1.95, 36), (0, 0, 12), 25.8, fstop=8.0, target=(0, 0, 12.6))
if opts.get("glb"):
    K.dump_parts(os.path.splitext(opts["glb"])[0] + "_parts.json")
    K.export_glb(opts["glb"])

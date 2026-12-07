"""示例：一座梦幻旋转木马（原创款式）。直径 8.9 米，18 匹马分内外两圈，粉彩加金边，三百多盏灯。
blender -b --factory-startup -P kit/examples/carousel.py                      # 只建模 + 体检
blender -b --factory-startup -P kit/examples/carousel.py -- --preview        # 白天的多角度预览拼图
blender -b --factory-startup -P kit/examples/carousel.py -- --hero           # 黄昏亮灯的主图
blender -b --factory-startup -P kit/examples/carousel.py -- --glb out/kit/carousel.glb
blender -b --factory-startup -P kit/examples/carousel.py -- --horse --preview  # 只看一匹马

尺寸表（米）：
  台阶圈 半径 4.45 高 0.18        转台 半径 4.20 台面高 0.50
  中柱   半径 1.15 高 0.50–3.55   顶棚底面 3.55
  檐板   半径 4.30 高 3.45–4.25（16 块）
  篷顶   半径 4.38 → 0.50，高 4.20 → 6.45（16 片，粉白相间）
  尖顶   到 7.80，旗到 8.45
  外圈马 半径 3.30 共 10 匹（1.20 米长）   内圈马 半径 2.25 共 8 匹（1.08 米长）
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bpy
from mathutils import Matrix, Vector

import pk as K
from park import *          # 乐园的共同风格：颜色、漆面、金、灯泡、造型小工具。它会新开一个空场景

opts = K.args()
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
rng = random.Random(7)


# ================================================================== 一匹马
# 局部坐标：+X 朝前，+Z 朝上，原点在马身正中（铜杆穿过的地方）。单位米，没缩放时身长约 1.4。
def horse(tag, pal, seed=0):
    r = random.Random(seed)
    body, mane, tack, blanket = pal["body"], pal["mane"], pal["tack"], pal["blanket"]
    # 身体：从臀到胸一口气蒙过去
    sweep(f"{tag} body", [(-0.50, 0, 0.07, 0.03, 0.04), (-0.46, 0, 0.055, 0.135, 0.155), (-0.34, 0, 0.03, 0.203, 0.222), (-0.12, 0, 0.0, 0.206, 0.211),
                          (0.10, 0, -0.005, 0.204, 0.211), (0.29, 0, 0.012, 0.196, 0.240), (0.41, 0, 0.065, 0.140, 0.200), (0.465, 0, 0.10, 0.04, 0.07)], body, n=18)
    # 脖子和头：粗壮弓起的脖子，收着下巴的大头
    NECK = [(0.26, 0, 0.10, 0.130, 0.185), (0.355, 0, 0.300, 0.106, 0.158), (0.435, 0, 0.470, 0.089, 0.128), (0.505, 0, 0.600, 0.079, 0.103),
            (0.575, 0, 0.668, 0.075, 0.090), (0.655, 0, 0.658, 0.079, 0.100), (0.735, 0, 0.568, 0.075, 0.106), (0.795, 0, 0.458, 0.059, 0.080),
            (0.835, 0, 0.368, 0.051, 0.059), (0.853, 0, 0.306, 0.047, 0.051), (0.858, 0, 0.270, 0.022, 0.024)]
    sweep(f"{tag} neck and head", NECK, body, n=16)
    for s in (1, -1):
        sweep(f"{tag} ear", [(0.592, s * 0.044, 0.742, 0.025, 0.021), (0.604, s * 0.053, 0.800, 0.019, 0.015), (0.614, s * 0.058, 0.852, 0.004, 0.004)], body, n=8, m=3)
        ball(f"{tag} eye", (0.738, s * 0.0585, 0.612), 0.018, EYE)
        ball(f"{tag} nostril", (0.866, s * 0.030, 0.338), 0.009, EYE, sub=1)
    # 四条腿：跳跃的姿势，前腿收起，后腿蹬出去；左右两条略有不同
    FRONT = {1: [(0.30, -0.06, 0.080, 0.105), (0.42, -0.25, 0.052, 0.064), (0.525, -0.355, 0.043, 0.049), (0.465, -0.50, 0.031, 0.035), (0.385, -0.585, 0.034, 0.037), (0.355, -0.635, 0.031, 0.033)],
             -1: [(0.30, -0.06, 0.080, 0.105), (0.455, -0.235, 0.052, 0.064), (0.60, -0.300, 0.043, 0.049), (0.615, -0.455, 0.031, 0.035), (0.575, -0.575, 0.034, 0.037), (0.560, -0.630, 0.031, 0.033)]}
    HIND = {1: [(-0.32, -0.04, 0.095, 0.135), (-0.385, -0.255, 0.068, 0.102), (-0.365, -0.400, 0.050, 0.070), (-0.515, -0.520, 0.039, 0.046), (-0.600, -0.680, 0.031, 0.035), (-0.640, -0.780, 0.034, 0.037), (-0.660, -0.830, 0.031, 0.033)],
            -1: [(-0.32, -0.04, 0.095, 0.135), (-0.360, -0.265, 0.068, 0.102), (-0.320, -0.415, 0.050, 0.070), (-0.455, -0.540, 0.039, 0.046), (-0.500, -0.700, 0.031, 0.035), (-0.520, -0.800, 0.034, 0.037), (-0.530, -0.850, 0.031, 0.033)]}
    for part, table in (("front leg", FRONT), ("hind leg", HIND)):
        for s in (1, -1):
            pts = [(x, s * 0.105, z, a, b) for x, z, a, b in table[s]]
            sweep(f"{tag} {part}", pts, body, n=12)
            a, b = Vector(pts[-2][:3]), Vector(pts[-1][:3])
            d = (b - a).normalized()
            sweep(f"{tag} gilded hoof", [(*b, 0.034, 0.036), (*(b + d * 0.035), 0.042, 0.045), (*(b + d * 0.062), 0.045, 0.048), (*(b + d * 0.066), 0.030, 0.032)], GOLD, n=12, m=2)
    # 尾巴：三股，往后甩起来、垂下去、末梢再翘一下
    for k, (dy, dz, sc_) in enumerate(((0.0, 0.0, 1.0), (0.045, -0.03, 0.78), (-0.045, -0.02, 0.72))):
        sweep(f"{tag} tail strand", [(-0.47, dy * 0.3, 0.10, 0.030 * sc_, 0.034 * sc_), (-0.585, dy, 0.225 + dz, 0.050 * sc_, 0.052 * sc_), (-0.72, dy * 1.3, 0.245 + dz, 0.056 * sc_, 0.056 * sc_),
                                     (-0.835, dy * 1.5, 0.125 + dz, 0.054 * sc_, 0.054 * sc_), (-0.885, dy * 1.4, -0.06 + dz, 0.046 * sc_, 0.048 * sc_),
                                     (-0.86 - 0.02 * k, dy * 1.2, -0.25 + dz * 2, 0.034 * sc_, 0.036 * sc_), (-0.915 - 0.03 * k, dy, -0.40 + dz * 3 + 0.05 * k, 0.008, 0.008)], mane, n=10)
    # 鬃毛：沿脖子后缘一道脊，再一绺一绺搭到两侧（朝外那一侧多）
    pts = cr(NECK[:6], 4)
    fr = frames(pts)
    crest = [(c + nr * (p[4] * 0.86), p[3]) for (c, sd, nr), p in zip(fr, pts)]
    sweep(f"{tag} mane crest", [(*c, 0.034, 0.040) for c, _ in crest[1:-2:2]] + [(*crest[-2][0], 0.012, 0.012)], mane, n=10)
    for i, (c, lat) in enumerate(crest[2:-3]):
        s = 1 if i % 3 != 2 else -1
        L = 0.17 + 0.12 * r.random()
        w = 0.026 + 0.012 * r.random()
        sweep(f"{tag} mane lock", [(c.x, 0, c.z, w, w * 0.8), (c.x - 0.03, s * 0.065, c.z - 0.015, w * 1.3, w * 0.7),
                                   (c.x - 0.045 + 0.03 * r.random(), s * (lat + 0.030), c.z - L * 0.55, w * 1.15, w * 0.55),
                                   (c.x - 0.02 + 0.06 * r.random(), s * (lat + 0.022), c.z - L, 0.006, 0.006)], mane, n=10, m=4, side=(1, 0, 0))
    sweep(f"{tag} forelock", [(0.600, 0, 0.752, 0.032, 0.026), (0.668, 0.012, 0.765, 0.036, 0.024), (0.735, 0.026, 0.700, 0.028, 0.018), (0.765, 0.034, 0.630, 0.005, 0.005)], mane, n=10, m=4)
    # 鞍垫和鞍：鞍垫是套在马身上的一圈，两头各一道金边
    K.lathe(f"{tag} saddle blanket", [(-0.205, 0.213), (0.165, 0.213), (0.165, 0.224), (-0.205, 0.224)], blanket, center=(0, 0, 0), axis="X", segments=48)
    for x in (-0.205, 0.165):
        K.lathe(f"{tag} blanket gold edge", [(x - 0.013, 0.220), (x + 0.013, 0.220), (x + 0.013, 0.233), (x - 0.013, 0.233)], GOLD, center=(0, 0, 0), axis="X", segments=48)
    sweep(f"{tag} saddle seat", [(-0.215, 0, 0.215, 0.115, 0.020), (-0.170, 0, 0.275, 0.135, 0.034), (-0.06, 0, 0.238, 0.150, 0.030), (0.06, 0, 0.238, 0.140, 0.030),
                                 (0.135, 0, 0.270, 0.085, 0.032), (0.170, 0, 0.222, 0.045, 0.018)], tack, n=14)
    for k in range(9):                                               # 鞍垫上一排宝石
        a = math.radians(-60 + 15 * k)
        for x in (-0.14, 0.10):
            ball(f"{tag} blanket jewel", (x, 0.226 * math.sin(a), 0.226 * math.cos(a)), 0.011, JEWELS[(k + (x > 0)) % 3], sub=1)
    # 胸带、笼头、缰绳
    cc = Vector((0.375, 0, 0.050))
    pts = [tuple(cc + Vector((0.080 * math.sin(a) + 0.02, 0.180 * math.cos(a), 0.222 * math.sin(a)))) for a in (TAU * k / 24 for k in range(24))]
    K.tube(f"{tag} breast collar", pts, 0.013, tack, closed=True, res=2, round_corners=0)
    for k in (-2, -1, 0, 1, 2):
        a = -math.pi / 2 + k * 0.42
        p = cc + Vector((0.080 * math.sin(a) + 0.035, 0.180 * math.cos(a), 0.222 * math.sin(a)))
        ball(f"{tag} collar rosette", p, 0.020 if k else 0.027, GOLD, sub=1)
        ball(f"{tag} collar jewel", p + Vector((0.012, 0, -0.004)), 0.011 if k else 0.015, JEWELS[k % 3], sub=1)
    loop(f"{tag} noseband", (0.805, 0, 0.440), (0.05, 0, -0.10), 0.064, 0.082, 0.0085, tack)
    loop(f"{tag} browband", (0.676, 0, 0.642), (0.08, 0, -0.07), 0.085, 0.106, 0.0085, tack)
    for s in (1, -1):
        K.tube(f"{tag} cheek strap", [(0.806, s * 0.064, 0.446), (0.752, s * 0.079, 0.548), (0.690, s * 0.085, 0.636)], 0.007, tack, res=2, round_corners=1)
        ball(f"{tag} bridle rosette", (0.692, s * 0.089, 0.634), 0.017, GOLD, sub=1)
        K.tube(f"{tag} rein", [(0.842, s * 0.052, 0.385), (0.66, s * 0.130, 0.335), (0.42, s * 0.170, 0.330), (0.20, s * 0.115, 0.290), (0.135, s * 0.03, 0.300)], 0.006, GOLD_SOFT, res=2, round_corners=2)


PALETTES = [
    dict(body=WHITE, mane=GOLD_SOFT, tack=ROSE, blanket=BLUSH),
    dict(body=CREAM, mane=ROSE, tack=TEAL, blanket=MINT),
    dict(body=BLUSH, mane=WHITE, tack=LILAC, blanket=CREAM),
    dict(body=WHITE, mane=LILAC, tack=TEAL, blanket=SKY),
    dict(body=MINT, mane=WHITE, tack=ROSE, blanket=CREAM),
    dict(body=WHITE, mane=ROSE, tack=LILAC, blanket=LILAC),
    dict(body=SKY, mane=CREAM, tack=ROSE, blanket=BLUSH),
    dict(body=CREAM, mane=GOLD_SOFT, tack=LILAC, blanket=ROSE),
    dict(body=LILAC, mane=WHITE, tack=TEAL, blanket=MINT),
]


def twisted_pole(tag, x, y, z0, z1):
    """麻花铜杆：一根金杆，外面绕一道粉色的螺旋。"""
    K.cyl(f"{tag} brass pole", (x, y, (z0 + z1) / 2), 0.024, z1 - z0, GOLD, verts=20, bevel=0)
    n = int((z1 - z0) / 0.02)
    K.tube(f"{tag} pole ribbon", [(x + 0.026 * math.cos(TAU * i / 12), y + 0.026 * math.sin(TAU * i / 12), z0 + (z1 - z0) * i / n) for i in range(n + 1)], 0.009, ROSE, res=1, round_corners=0)


ZD, ZC = 0.50, 3.55            # 台面、顶棚底面

if opts.get("horse"):
    K.STAGE[0] = "horse"
    horse("Test", PALETTES[0], 1)
    place(0, Matrix.Translation((0, 0, 0.95)))
    twisted_pole("Test", 0.02, 0, 0.0, 2.2)
    K.cyl("Test stand", (0, 0, -0.03), 0.9, 0.06, CREAM, verts=64, bevel=0.01)
else:
    # ================================================================== 转台
    K.STAGE[0] = "platform"
    K.lathe("Step ring", [(0.0, 4.45), (0.18, 4.45), (0.18, 4.15), (0.0, 4.15)], CREAM, segments=128, bevel=0.01)
    K.lathe("Step gold nosing", [(0.165, 4.44), (0.195, 4.44), (0.195, 4.47), (0.165, 4.47)], GOLD, segments=128)
    K.cyl("Platform body", (0, 0, 0.09 + (ZD - 0.09) / 2), 4.20, ZD - 0.09, BLUSH, verts=128, bevel=0.012)
    K.cyl("Platform deck", (0, 0, ZD + 0.006), 4.17, 0.012, DECK, verts=128, bevel=0)
    for rr_ in (1.32, 2.78, 3.82, 4.15):
        K.lathe("Deck gold inlay", [(ZD + 0.010, rr_), (ZD + 0.016, rr_), (ZD + 0.016, rr_ + 0.03), (ZD + 0.010, rr_ + 0.03)], GOLD, segments=128)
    for zz in (0.215, ZD - 0.03):
        K.lathe("Skirt gold bead", [(zz, 4.19), (zz + 0.03, 4.19), (zz + 0.03, 4.225), (zz, 4.225)], GOLD, segments=128)

    def skirt_panel(i, a):
        mk = len(K.PARTS)
        K.slab("Skirt panel", K.rounded_rect(0.84, 0.17, 0.07), 0.0, 0.016, CREAM if i % 2 else MINT, axis="Y", center=(0, 0, 0.345), bevel=0.004)
        K.slab("Skirt panel frame", K.rounded_rect(0.90, 0.215, 0.09), 0.0, 0.008, GOLD, axis="Y", center=(0, 0, 0.345), bevel=0.003)
        ball("Skirt jewel", (0, -0.02, 0.345), 0.028, JEWELS[i % 3])
        place(mk, at_ring(4.205, a))

    K.radial(24, skirt_panel)
    for k in range(48):                                              # 台面上放射的金线
        a = TAU * k / 48
        o = K.box("Deck radial inlay", polar(2.75, a, ZD + 0.013), (2.8, 0.012, 0.006), GOLD, 0)
        o.rotation_euler[2] = a

    # ================================================================== 中柱
    K.STAGE[0] = "center"
    K.lathe("Drum plinth", [(ZD, 1.36), (ZD + 0.10, 1.36), (ZD + 0.16, 1.24), (ZD + 0.30, 1.24), (ZD + 0.34, 1.16), (ZD, 1.16)], CREAM, segments=96, bevel=0.006)
    K.lathe("Drum plinth gold", [(ZD + 0.10, 1.37), (ZD + 0.13, 1.37), (ZD + 0.13, 1.30), (ZD + 0.10, 1.30)], GOLD, segments=96)
    K.cyl("Drum core", (0, 0, (ZD + ZC) / 2), 1.13, ZC - ZD, BLUSH, verts=96, bevel=0)
    K.lathe("Drum cornice", [(ZC - 0.30, 1.16), (ZC - 0.24, 1.26), (ZC - 0.10, 1.26), (ZC - 0.06, 1.40), (ZC, 1.40), (ZC, 1.16)], CREAM, segments=96, bevel=0.006)
    K.lathe("Drum cornice gold", [(ZC - 0.10, 1.27), (ZC - 0.07, 1.27), (ZC - 0.07, 1.41), (ZC - 0.10, 1.41)], GOLD, segments=96)

    def drum_panel(i, a):
        mk = len(K.PARTS)
        zc = (ZD + 0.34 + ZC - 0.30) / 2
        hh = (ZC - 0.30) - (ZD + 0.34) - 0.16
        if i % 2 == 0:                                               # 镜子
            K.slab("Drum mirror frame", K.rounded_rect(0.46, hh, 0.22), 0.0, 0.03, GOLD, axis="Y", center=(0, 0, zc), bevel=0.006)
            K.slab("Drum mirror", K.rounded_rect(0.38, hh - 0.08, 0.18), 0.0, 0.036, MIRROR, axis="Y", center=(0, 0, zc), bevel=0.003)
        else:                                                        # 彩色画板，中间一个椭圆徽章
            K.slab("Drum painted panel", K.rounded_rect(0.44, hh, 0.10), 0.0, 0.022, (MINT, SKY, LILAC)[(i // 2) % 3], axis="Y", center=(0, 0, zc), bevel=0.005)
            K.slab("Drum panel frame", K.rounded_rect(0.50, hh + 0.06, 0.12), 0.0, 0.012, GOLD, axis="Y", center=(0, 0, zc), bevel=0.004)
            el = [(0.15 * math.cos(TAU * k / 40), 0.26 * math.sin(TAU * k / 40)) for k in range(40)]
            K.slab("Drum medallion frame", [(x * 1.16, z * 1.1) for x, z in el], 0.0, 0.032, GOLD, axis="Y", center=(0, 0, zc + 0.25), bevel=0.004)
            K.slab("Drum medallion", el, 0.0, 0.038, CREAM, axis="Y", center=(0, 0, zc + 0.25), bevel=0.003)
            ball("Drum medallion jewel", (0, -0.045, zc + 0.25), 0.05, JEWELS[(i // 2) % 3])
        place(mk, at_ring(1.13, a))
        K.cyl("Drum pilaster", polar(1.17, a + TAU / 32, zc), 0.035, (ZC - 0.30) - (ZD + 0.34), GOLD, verts=16, bevel=0)

    K.radial(16, drum_panel)
    for k in range(32):
        ball("Cornice bulb", polar(1.43, TAU * k / 32, ZC - 0.085), 0.034, BULB, sub=1)

    # ================================================================== 顶棚：辐条、天花、檐板、灯
    K.STAGE[0] = "canopy"
    K.cyl("Ceiling", (0, 0, ZC + 0.03), 4.22, 0.06, CREAM, verts=128, bevel=0.01)
    for k in range(16):
        a = TAU * k / 16 + TAU / 32
        o = K.box("Sweep beam", polar(2.75, a, ZC - 0.05), (2.95, 0.07, 0.10), WHITE, 0.008); o.rotation_euler[2] = a
        o = K.box("Sweep gold strip", polar(2.75, a, ZC - 0.105), (2.95, 0.03, 0.012), GOLD, 0); o.rotation_euler[2] = a
    K.lathe("Ceiling gold ring", [(ZC - 0.012, 2.75), (ZC, 2.75), (ZC, 2.82), (ZC - 0.012, 2.82)], GOLD, segments=128)

    PW, PZ0, PZ1 = 1.60, 3.48, 4.12        # 檐板：宽、下沿、上沿

    def panel_outline():
        """檐板的轮廓：下沿中间垂下一个圆弧，上沿拱起一道冠。"""
        h = PW / 2
        pts = [(-h, PZ0 + 0.10)]
        for k in range(1, 12):                                       # 下沿的垂弧
            u = k / 12
            pts.append((-h + PW * u, PZ0 + 0.10 - 0.16 * math.sin(math.pi * u) ** 1.6))
        pts.append((h, PZ0 + 0.10))
        for k in range(0, 13):                                       # 上沿的拱
            u = k / 12
            pts.append((h - PW * u, PZ1 + 0.24 * math.sin(math.pi * u) ** 2.2))
        return pts

    OUT = panel_outline()

    def fascia(i, a):
        mk = len(K.PARTS)
        col = (BLUSH, CREAM)[i % 2]
        K.slab("Rounding board", OUT, 0.0, 0.05, col, axis="Y", bevel=0.008)
        K.slab("Rounding board gold back", [(x * 1.03, PZ0 + 0.31 + (z - (PZ0 + 0.31)) * 1.07) for x, z in OUT], -0.012, 0.012, GOLD, axis="Y", bevel=0.004)
        el = [(0.36 * math.cos(TAU * k / 48), 0.21 * math.sin(TAU * k / 48)) for k in range(48)]
        K.slab("Board oval frame", [(x * 1.13, z * 1.2) for x, z in el], 0.0, 0.066, GOLD, axis="Y", center=(0, 0, 3.86), bevel=0.006)
        K.slab("Board oval", el, 0.0, 0.074, (MINT, SKY, LILAC, CREAM)[i % 4], axis="Y", center=(0, 0, 3.86), bevel=0.004)
        ball("Board jewel", (0, -0.085, 3.86), 0.06, JEWELS[i % 3])
        for k in range(12):                                          # 椭圆外面一圈小金珠
            ball("Board oval bead", (0.41 * math.cos(TAU * k / 12), -0.07, 3.86 + 0.255 * math.sin(TAU * k / 12)), 0.018, GOLD, sub=1)
        for s in (1, -1):                                            # 两侧的小涡卷
            K.tube("Board scroll", [(s * 0.50, -0.06, 3.70), (s * 0.62, -0.06, 3.78), (s * 0.66, -0.06, 3.92), (s * 0.58, -0.06, 4.02), (s * 0.50, -0.06, 3.96), (s * 0.54, -0.06, 3.89)],
                   0.014, GOLD, res=2, round_corners=2)
        for k in range(1, 12, 2):                                    # 下沿一串灯
            u = k / 12
            ball("Board bulb", (-PW / 2 + PW * u, -0.075, PZ0 + 0.135 - 0.16 * math.sin(math.pi * u) ** 1.6), 0.036, BULB, sub=1)
        for k in range(1, 12, 2):                                    # 上沿一串灯
            u = k / 12
            ball("Board bulb", (PW / 2 - PW * u, -0.07, PZ1 - 0.035 + 0.24 * math.sin(math.pi * u) ** 2.2), 0.036, BULB, sub=1)
        place(mk, at_ring(4.30, a))
        # 两块檐板之间：一个金色盾徽，上面一根小旗杆
        mk = len(K.PARTS)
        K.slab("Shield cartouche", [(-0.11, 4.05), (0.11, 4.05), (0.13, 3.80), (0.0, 3.52), (-0.13, 3.80)], 0.0, 0.07, GOLD, axis="Y", bevel=0.012)
        ball("Shield bulb", (0, -0.09, 3.86), 0.05, BULB, sub=1)
        K.cyl("Pennant mast", (0, -0.03, 4.47), 0.012, 0.86, GOLD, verts=10, bevel=0)
        ball("Pennant mast ball", (0, -0.03, 4.91), 0.026, GOLD, sub=1)
        K.slab("Pennant", [(0.0, 4.87), (0.0, 4.65), (0.30, 4.76)], -0.004, 0.004, (ROSE, TEAL, LILAC, BLUSH)[i % 4], axis="Y", center=(0.012, -0.03, 0), bevel=0, smooth=False)
        place(mk, at_ring(4.32, a + TAU / 32))

    K.radial(16, fascia)

    # ================================================================== 篷顶：16 片布，粉白相间，片与片之间一道金脊
    K.STAGE[0] = "roof"
    NG, NS, NA = 16, 16, 6
    R0, R1, Z0, Z1 = 4.38, 0.50, 4.20, 6.45

    def roof_pt(k, a, sag=0.0):
        r_ = K.lerp(R0, R1, k) * (1 - sag)
        return (r_ * math.cos(a), r_ * math.sin(a), Z0 + (Z1 - Z0) * k ** 1.32 - sag * 0.6 * (1 - k))

    for g in range(NG):
        a0, a1 = TAU * g / NG, TAU * (g + 1) / NG
        vs, fs = [], []
        for i in range(NS + 1):
            k = i / NS
            for j in range(NA + 1):
                u = j / NA
                vs.append(roof_pt(k, K.lerp(a0, a1, u), 0.035 * math.sin(math.pi * u) * (1 - k * 0.5)))   # 布在两根脊之间往下兜一点
        for i in range(NS):
            for j in range(NA):
                p = i * (NA + 1) + j
                fs.append((p, p + 1, p + NA + 2, p + NA + 1))
        K._mesh("Roof canvas gore", vs, fs, (PINK, WHITE)[g % 2], smooth=True, sharp=80)
        rib = [roof_pt(i / NS, a0) for i in range(NS + 1)]
        K.tube("Roof gold rib", [(x, y, z + 0.012) for x, y, z in rib], 0.030, GOLD, res=2, round_corners=0)
        for i in range(2, NS - 1, 2):
            x, y, z = rib[i]
            ball("Roof rib bulb", (x, y, z + 0.060), 0.040, BULB, sub=1)
    K.lathe("Roof eave gold band", [(Z0 - 0.05, R0 - 0.02), (Z0 + 0.03, R0 - 0.02), (Z0 + 0.03, R0 + 0.035), (Z0 - 0.05, R0 + 0.035)], GOLD, segments=128)

    def scallop(i, a):                                               # 篷檐垂下来的一圈小扇形
        mk = len(K.PARTS)
        w = TAU * R0 / 32 * 0.5
        pts = [(-w, 0.0)] + [(-w * math.cos(math.pi * k / 14), -0.30 * math.sin(math.pi * k / 14)) for k in range(1, 14)] + [(w, 0.0)]
        K.slab("Canopy scallop", pts, 0.0, 0.02, (CREAM, ROSE)[i % 2], axis="Y", center=(0, 0, Z0 - 0.05), bevel=0.004)
        ball("Scallop gold drop", (0, -0.01, Z0 - 0.375), 0.032, GOLD, sub=1)
        place(mk, at_ring(R0 + 0.03, a + TAU / 64))

    K.radial(32, scallop)

    # 尖顶：金色的葫芦顶，一圈灯，一面旗
    K.STAGE[0] = "crown"
    prof = [(Z1 - 0.06, 0.56), (Z1 + 0.04, 0.56), (Z1 + 0.10, 0.44)] + K.arc(Z1 + 0.42, 0.0, 0.40, -50, 75, 12) + [(Z1 + 0.86, 0.11), (Z1 + 0.96, 0.10)] + \
           K.arc(Z1 + 1.08, 0.0, 0.15, -45, 70, 10) + [(Z1 + 1.26, 0.03), (Z1 + 1.36, 0.012), (Z1 - 0.06, 0.012)]
    K.lathe("Crown finial", prof, GOLD, segments=64)
    for k in range(16):
        ball("Crown bulb", polar(0.58, TAU * k / 16, Z1 + 0.02), 0.042, BULB, sub=1)
    for k in range(8):
        a = TAU * k / 8
        K.tube("Crown scroll", [polar(0.40, a, Z1 + 0.20), polar(0.56, a, Z1 + 0.36), polar(0.62, a, Z1 + 0.56), polar(0.50, a, Z1 + 0.70), polar(0.42, a, Z1 + 0.62)], 0.016, GOLD, res=2, round_corners=2)
        ball("Crown scroll jewel", polar(0.63, a, Z1 + 0.56), 0.036, JEWELS[k % 3], sub=1)
    K.cyl("Flag mast", (0, 0, Z1 + 1.70), 0.012, 0.74, GOLD, verts=10, bevel=0)
    ball("Flag mast ball", (0, 0, Z1 + 2.08), 0.03, GOLD, sub=1)
    K.slab("Top flag", [(0.0, Z1 + 2.03), (0.0, Z1 + 1.72), (0.50, Z1 + 1.80), (0.36, Z1 + 1.875), (0.50, Z1 + 1.95)], -0.004, 0.004, ROSE, axis="Y", center=(0.012, 0, 0), bevel=0, smooth=False)

    # ================================================================== 马：外圈 10 匹，内圈 8 匹，一高一低
    K.STAGE[0] = "horses"
    idx = 0
    for ring_r, count, size, phase0 in ((3.30, 10, 0.86, 0.0), (2.25, 8, 0.78, 0.5)):
        for i in range(count):
            a = TAU * (i + phase0) / count
            up = 0.5 + 0.5 * math.sin(TAU * (i * 0.37 + phase0))
            z = ZD + 1.02 * size / 0.86 + 0.34 * up
            mk = len(K.PARTS)
            horse(f"Horse {idx + 1:02d}", PALETTES[idx % len(PALETTES)], seed=idx)
            # 逆时针转：马头朝切线方向，鬃毛飘的那一侧朝外
            M = Matrix.Translation(polar(ring_r, a, z)) @ Matrix.Rotation(a + math.pi / 2, 4, "Z") @ Matrix.Scale(size, 4)
            place(mk, M)
            px, py, _ = polar(ring_r, a, 0)
            off = Vector((0.02 * size, 0, 0))
            off.rotate(Matrix.Rotation(a + math.pi / 2, 3, "Z"))
            twisted_pole(f"Horse {idx + 1:02d}", px + off.x, py + off.y, ZD, ZC)
            K.cyl(f"Horse {idx + 1:02d} pole foot", (px + off.x, py + off.y, ZD + 0.03), 0.06, 0.05, GOLD, verts=20, bevel=0.006)
            K.cyl(f"Horse {idx + 1:02d} pole collar", (px + off.x, py + off.y, ZC - 0.04), 0.06, 0.07, GOLD, verts=20, bevel=0.006)
            idx += 1

rep = K.check()
out = os.path.join(ROOT, "out", "kit")
name = "horse" if opts.get("horse") else "carousel"
RES = tuple(int(v) for v in str(opts.get("res", "960x600")).split("x"))
if opts.get("preview"):
    if opts.get("horse"):
        K.preview(out, name, views=("hero", "side", "front"), closeups=(("head", (0.66, -0.0, 1.50), 0.42), ("saddle", (0.0, 0, 1.15), 0.6), ("tail", (-0.7, 0, 0.95), 0.6)),
                  samples=int(opts.get("samples", 48)), res=RES)
    else:
        K.preview(out, name, views=("hero", "front", "top"), closeups=(("horses", (2.6, -2.2, 1.6), 0.42), ("fascia", (1.5, -4.0, 3.9), 0.36), ("crown", (0, 0, 6.9), 0.40)),
                  samples=int(opts.get("samples", 48)), res=RES)

if opts.get("hero"):
    # 黄昏：天暗下来，三百多盏灯亮着，地面是刚洒过水的广场
    sc = K.render_setup(int(opts.get("samples", 160)), tuple(int(v) for v in str(opts.get("res", "1920x1200")).split("x")))
    w = sc.world; w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    N.clear()
    o_ = N.new("ShaderNodeOutputWorld"); bg = N.new("ShaderNodeBackground"); tc = N.new("ShaderNodeTexCoord"); sp = N.new("ShaderNodeSeparateXYZ"); rp = N.new("ShaderNodeValToRGB")
    L.new(tc.outputs["Generated"], sp.inputs[0]); L.new(sp.outputs["Z"], rp.inputs[0])
    e = rp.color_ramp.elements
    e[0].position = 0.0; e[0].color = (*srgb("#F3A7B8"), 1)
    e[1].position = 0.55; e[1].color = (*srgb("#23265E"), 1)
    m_ = e.new(0.16); m_.color = (*srgb("#8C6FC4"), 1)
    # 高处撒一点星星：细噪声里只留最亮的那几粒
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 520.0; nz.inputs["Detail"].default_value = 0.0
    L.new(tc.outputs["Generated"], nz.inputs["Vector"])
    st = N.new("ShaderNodeValToRGB"); st.color_ramp.elements[0].position = 0.80; st.color_ramp.elements[1].position = 0.82
    L.new(nz.outputs["Fac"], st.inputs[0])
    hi = N.new("ShaderNodeMapRange"); hi.inputs["From Min"].default_value = 0.16; hi.inputs["From Max"].default_value = 0.45; L.new(sp.outputs["Z"], hi.inputs["Value"])
    mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; L.new(st.outputs[0], mul.inputs[0]); L.new(hi.outputs[0], mul.inputs[1])
    mu2 = N.new("ShaderNodeMath"); mu2.operation = "MULTIPLY"; L.new(mul.outputs[0], mu2.inputs[0]); mu2.inputs[1].default_value = 6.0
    add = N.new("ShaderNodeMixRGB"); add.blend_type = "ADD"; add.inputs[0].default_value = 1.0
    L.new(rp.outputs[0], add.inputs[1]); L.new(mu2.outputs[0], add.inputs[2])
    L.new(add.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = float(opts.get("sky", 0.55)); L.new(bg.outputs[0], o_.inputs[0])
    gm, GN, GL, gb = K._new("Wet plaza")
    K._set(gb, Base_Color=(*srgb("#231F3A"), 1), Roughness=0.10, Specular_IOR_Level=0.8)
    me = bpy.data.meshes.new("plaza"); me.from_pydata([(-300, -300, -0.002), (300, -300, -0.002), (300, 300, -0.002), (-300, 300, -0.002)], [], [(0, 1, 2, 3)]); me.materials.append(gm)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("plaza", me))
    K._softbox("dusk key", (-14, -16, 13), (0, 0, 3), 12, 12, float(opts.get("key", 9000)), srgb("#FFD9C2"))
    sun = bpy.data.lights.new("dusk rim", "SUN"); sun.energy = float(opts.get("rim", 1.6)); sun.color = srgb("#9FB6FF"); sun.angle = math.radians(3)
    so = bpy.data.objects.new("dusk rim", sun); bpy.context.scene.collection.objects.link(so)
    so.rotation_euler = (Vector((0, 0, 3)) - Vector((15, 12, 9))).to_track_quat("-Z", "Y").to_euler()
    for k in range(16):                                              # 檐下的暖光：替灯泡把马照亮
        a = TAU * k / 16
        K.point_light("canopy glow", polar(3.6, a, ZC - 0.35), float(opts.get("warm", 60)), srgb("#FFCF8A"), 0.25)
    for k in range(6):
        K.point_light("drum glow", polar(1.9, TAU * k / 6, ZC - 0.4), float(opts.get("warm", 60)) * 0.7, srgb("#FFD9A0"), 0.25)
    sc.view_settings.exposure = float(opts.get("exposure", 0.0))
    os.makedirs(out, exist_ok=True)
    S = 8.9
    K.shoot(os.path.join(out, "carousel_hero.png"), (-108, -3.5, 2.08, 36), (0, 0, 3.6), S, fstop=8.0, target=(0, 0, 3.95))
    if opts.get("closeup"):
        K.shoot(os.path.join(out, "carousel_hero_close.png"), (-98, 2, 0.66, 55), (0, 0, 0), S, fstop=4.0, target=(1.0, -3.2, 1.85))

if opts.get("glb"):
    K.dump_parts(os.path.splitext(opts["glb"])[0] + "_parts.json")
    K.export_glb(opts["glb"])

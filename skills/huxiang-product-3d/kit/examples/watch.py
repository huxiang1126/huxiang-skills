"""示例：一块 40 mm 潜水表（原创款式，没有照着任何牌子做）。表背朝下平放，12 点朝 +Y，表冠在 +X。
blender -b --factory-startup -P kit/examples/watch.py -- --preview          # 多角度预览拼图 → out/kit/
blender -b --factory-startup -P kit/examples/watch.py -- --glb out/kit/watch.glb
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import pk as K
from pk import mm, clock

opts = K.args()
K.reset()
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# ---- 材质：先起名字。名字要是人话，后面分工序、改材质都靠它
steel = K.satin_metal("Satin brushed steel")
polish = K.polished_metal("Polished steel")
dial_m = K.sunburst("Sunburst blue dial", (0.012, 0.045, 0.13))
ceramic = K.enamel("Black ceramic insert", (0.008, 0.009, 0.012), 0.16, coat=0.6)
white = K.matte("White print", (0.86, 0.86, 0.82))
lum = K.lume("Lume", glow=0.12)
glass = K.crystal("Sapphire crystal")
strap_m = K.leather("Brown strap leather", (0.070, 0.030, 0.014), grain=900.0, rough=0.58, depth=0.00016)
thread = K.matte("Cream stitching", (0.80, 0.74, 0.60))
red = K.enamel("Red seconds hand", (0.55, 0.03, 0.02), 0.3)
dark = K.enamel("Dark recess", (0.01, 0.01, 0.01), 0.6)

# ---- 表壳：车出来的
K.STAGE[0] = "case"
K.cyl("Case back", (0, 0, mm(0.6)), mm(18.6), mm(1.2), steel, bevel=mm(0.3))
K.lathe("Case middle", [(mm(1.0), mm(18.6)), (mm(1.6), mm(19.6)), (mm(3.0), mm(20.0)), (mm(8.2), mm(20.0)), (mm(9.0), mm(19.4)),
                        (mm(9.0), mm(15.4)), (mm(1.0), mm(15.4))], steel, segments=160)
LUG = [(14.0, 2.0), (23.4, 1.2), (24.2, 2.2), (24.0, 4.2), (19.5, 8.2), (14.0, 8.6)]          # (y, z) 侧面轮廓
for sy in (1, -1):
    prof = [(mm(y * sy), mm(z)) for y, z in LUG]
    if sy < 0:
        prof.reverse()
    for x0, x1 in ((10.2, 13.6), (-13.6, -10.2)):
        K.slab("Lug", prof, mm(x0), mm(x1), steel, axis="X", bevel=mm(0.35))
    K.cyl("Spring bar", (0, mm(21.5 * sy), mm(3.4)), mm(0.9), mm(20.2), polish, axis="X", verts=32)

# ---- 表盘：一个圆盘，上面的东西都是绕圈排的
K.STAGE[0] = "dial"
ZD = mm(7.8)                                                                                   # 盘面高度
K.cyl("Dial", (0, 0, ZD - mm(0.2)), mm(15.35), mm(0.4), dial_m, bevel=0)
K.lathe("Rehaut ring", [(ZD, mm(15.4)), (mm(9.9), mm(15.4)), (mm(9.9), mm(15.05)), (ZD, mm(14.7))], polish, segments=160)


def minute_tick(i, a):
    big = i % 5 == 0
    o = K.box("Minute tick", clock(mm(14.0 if big else 14.2), a, ZD + mm(0.01)), (mm(0.22 if big else 0.1), mm(1.2 if big else 0.7), mm(0.02)), white, 0)
    o.rotation_euler[2] = -a


K.radial(60, minute_tick)


def index(i, a):
    p = clock(mm(11.9), a, ZD + mm(0.25))
    if i == 3:
        return                                                                                 # 3 点位是日历窗
    if i % 3 == 0:                                                                             # 12 / 6 / 9：长条
        w = 2.6 if i == 0 else 1.5
        o = K.box("Applied index frame", p, (mm(w), mm(3.4), mm(0.5)), polish, mm(0.12)); o.rotation_euler[2] = -a
        o = K.box("Index lume", (p[0], p[1], p[2] + mm(0.26)), (mm(w - 0.5), mm(2.9), mm(0.06)), lum, 0); o.rotation_euler[2] = -a
    else:                                                                                      # 其余：圆点
        K.cyl("Applied index frame", p, mm(1.25), mm(0.5), polish, verts=48, bevel=mm(0.1))
        K.cyl("Index lume", (p[0], p[1], p[2] + mm(0.26)), mm(0.95), mm(0.06), lum, verts=48, bevel=0)


K.radial(12, index)
K.box("Date window frame", (mm(11.6), 0, ZD + mm(0.12)), (mm(3.4), mm(2.6), mm(0.24)), polish, mm(0.1))
K.box("Date disc", (mm(11.6), 0, ZD + mm(0.2)), (mm(2.8), mm(2.0), mm(0.12)), white, 0)
K.text("Date numeral", "28", (mm(11.6), 0, ZD + mm(0.27)), mm(1.7), dark, right=(1, 0, 0), up=(0, 1, 0))
K.text("Dial name", "LAST BLUEPRINT", (0, mm(5.6), ZD + mm(0.01)), mm(1.15), white, right=(1, 0, 0), up=(0, 1, 0), spacing=1.15)
K.text("Dial line 1", "AUTOMATIC", (0, mm(-4.6), ZD + mm(0.01)), mm(0.95), white, right=(1, 0, 0), up=(0, 1, 0), spacing=1.2)
K.text("Dial line 2", "200m / 660ft", (0, mm(-6.2), ZD + mm(0.01)), mm(0.85), red, right=(1, 0, 0), up=(0, 1, 0), spacing=1.1)

# ---- 指针：三片拉伸出来的薄片，叠在一根轴上。10 点 08 分 36 秒
K.STAGE[0] = "hands"


def hand(name, outline, z0, z1, deg, mat, inset=None):
    o = K.slab(name, [(mm(x), mm(y)) for x, y in outline], z0, z1, mat, bevel=mm(0.05), smooth=False)
    o.rotation_euler[2] = -math.radians(deg)
    if inset:
        q = K.slab(name + " lume", [(mm(x), mm(y)) for x, y in inset], z1, z1 + mm(0.03), lum, bevel=0, smooth=False)
        q.rotation_euler[2] = -math.radians(deg)
    return o


hand("Hour hand", [(-0.9, -2.0), (0.9, -2.0), (1.15, 6.0), (0, 8.6), (-1.15, 6.0)], ZD + mm(0.7), ZD + mm(0.9), 304.0, polish,
     [(-0.6, 1.6), (0.6, 1.6), (0.75, 5.8), (0, 7.6), (-0.75, 5.8)])
hand("Minute hand", [(-0.7, -2.4), (0.7, -2.4), (0.9, 10.4), (0, 13.2), (-0.9, 10.4)], ZD + mm(1.05), ZD + mm(1.25), 51.6, polish,
     [(-0.42, 1.8), (0.42, 1.8), (0.55, 10.2), (0, 12.2), (-0.55, 10.2)])
hand("Seconds hand", [(-0.13, -4.4), (0.13, -4.4), (0.13, 13.6), (-0.13, 13.6)], ZD + mm(1.4), ZD + mm(1.5), 216.0, red)
a36 = math.radians(216.0)
K.cyl("Seconds counterweight", clock(mm(-4.0), a36, ZD + mm(1.45)), mm(0.75), mm(0.1), red, verts=32, bevel=0)
K.cyl("Seconds lume dot", clock(mm(10.2), a36, ZD + mm(1.47)), mm(0.6), mm(0.14), lum, verts=32, bevel=0)
K.cyl("Hand stack cap", (0, 0, ZD + mm(1.62)), mm(0.95), mm(0.36), polish, verts=48, bevel=mm(0.1))

# ---- 表圈：外面一圈币纹是 lathe 的 knurl，上面的字一个个摆
K.STAGE[0] = "bezel"
K.lathe("Bezel body", [(mm(9.0), mm(19.3)), (mm(11.0), mm(19.3)), (mm(11.6), mm(19.0)), (mm(11.6), mm(15.45)), (mm(9.9), mm(15.45)),
                       (mm(9.9), mm(15.4)), (mm(9.0), mm(15.4))], polish, segments=160)
K.lathe("Bezel coin edge", [(mm(9.15), mm(19.2)), (mm(9.15), mm(20.3)), (mm(10.95), mm(20.3)), (mm(10.95), mm(19.2))], steel,
        segments=480, knurl=mm(0.22), every=4)
K.lathe("Bezel ceramic insert", [(mm(11.55), mm(18.9)), (mm(11.78), mm(18.9)), (mm(11.78), mm(15.9)), (mm(11.55), mm(15.9))], ceramic, segments=160)
ZB = mm(11.79)


def bezel_mark(i, a):
    if i == 0:
        tri = [(mm(-1.5), mm(18.5)), (mm(0), mm(16.2)), (mm(1.5), mm(18.5))]
        K.slab("Bezel triangle", tri, ZB, ZB + mm(0.03), white, bevel=0, smooth=False)
        K.cyl("Bezel pearl", (0, mm(17.7), ZB + mm(0.1)), mm(0.55), mm(0.2), lum, verts=32, bevel=mm(0.05))
    elif i % 10 == 0:
        rad = (math.sin(a), math.cos(a), 0)
        tan = (math.cos(a), -math.sin(a), 0)
        K.text("Bezel numeral", str(i), clock(mm(17.4), a, ZB), mm(2.05), white, right=tan, up=rad)
    elif i % 5 == 0:
        o = K.box("Bezel bar", clock(mm(17.4), a, ZB), (mm(0.55), mm(2.3), mm(0.03)), white, 0); o.rotation_euler[2] = -a
    elif i < 15:
        o = K.box("Bezel minute dash", clock(mm(18.1), a, ZB), (mm(0.28), mm(0.95), mm(0.03)), white, 0); o.rotation_euler[2] = -a


K.radial(60, bezel_mark)

# ---- 表镜
K.STAGE[0] = "crystal"
K.cyl("Sapphire crystal", (0, 0, mm(11.0)), mm(15.38), mm(1.8), glass, verts=128, bevel=mm(0.25))

# ---- 表冠：车出来的，带防滑纹，朝 +X
K.STAGE[0] = "crown"
K.cyl("Crown tube", (mm(20.6), 0, mm(5.2)), mm(2.0), mm(1.6), polish, axis="X", verts=48)
K.lathe("Crown", [(0, mm(3.3)), (mm(3.4), mm(3.3)), (mm(3.9), mm(2.8)), (mm(3.9), mm(0.5)), (0, mm(0.5))], steel, center=(mm(21.5), 0, mm(5.2)),
        axis="X", segments=96, knurl=mm(0.3), every=4)
K.cyl("Crown cap", (mm(25.5), 0, mm(5.2)), mm(2.7), mm(0.3), polish, axis="X", verts=48, bevel=mm(0.1))
for sy in (1, -1):
    g = [(mm(19.0), mm(3.7 * sy)), (mm(22.4), mm(3.7 * sy)), (mm(22.4), mm(4.7 * sy)), (mm(19.0), mm(6.4 * sy))]
    if sy < 0:
        g.reverse()
    K.slab("Crown guard", g, mm(3.0), mm(7.4), steel, bevel=mm(0.3))

# ---- 表带：一条弯下来的侧面轮廓，横着拉出宽度
K.STAGE[0] = "strap"


def strap(name, y_end, sy):
    bottom = [(20.0, 1.9), (24.0, 0.9), (30.0, 0.2), (34.0, 0.0), (y_end - 1.0, 0.0), (y_end, 0.6)]
    top = [(y_end, 1.9), (y_end - 1.0, 2.5), (36.0, 3.2), (30.0, 3.6), (24.0, 4.6), (20.0, 5.0)]
    prof = [(mm(y * sy), mm(z)) for y, z in bottom + top]
    if sy < 0:
        prof.reverse()
    K.slab(name, prof, mm(-9.9), mm(9.9), strap_m, axis="X", bevel=mm(0.5))
    y = 37.5
    while y < y_end - 3.0:
        z = K.lerp(3.2, 2.5, (y - 36.0) / (y_end - 37.0))
        for x in (-8.5, 8.5):
            K.box("Stitch", (mm(x), mm(y * sy), mm(z + 0.03)), (mm(0.38), mm(1.7), mm(0.14)), thread, mm(0.05))
        y += 3.0


strap("Strap buckle side", 76.0, 1)
strap("Strap tail side", 104.0, -1)
for i in range(6):
    yh = -(62.0 + i * 6.0)
    z = K.lerp(3.2, 2.5, (-yh - 36.0) / (104.0 - 37.0))
    K.cyl("Strap hole", (0, mm(yh), mm(z - 0.2)), mm(0.95), mm(0.6), dark, verts=32, bevel=0)
K.box("Strap keeper", (0, mm(64.0), mm(1.95)), (mm(21.6), mm(4.2), mm(3.9)), strap_m, mm(0.6))
YB = 76.0
K.tube("Buckle frame", [(mm(-11.2), mm(YB - 1.5), mm(1.6)), (mm(-11.2), mm(YB + 7.5), mm(1.6)), (mm(11.2), mm(YB + 7.5), mm(1.6)),
                        (mm(11.2), mm(YB - 1.5), mm(1.6))], mm(1.0), polish, closed=True)
K.cyl("Buckle pin", (0, mm(YB + 3.0), mm(2.3)), mm(0.6), mm(9.6), polish, axis="Y", verts=24)

# ---- 落地、体检、看、交付
K.ground()
rep = K.check(expect_mm=(46.2, None, 11.9))
out = os.path.join(ROOT, "out", "kit")
if opts.get("preview"):
    K.preview(out, "watch", views=("hero", "top", "low"),
              closeups=(("dial", (0, 0, mm(9.0)), 0.9), ("crown", (mm(17.0), mm(-5.0), mm(8.0)), 0.42), ("lug", (mm(-12.0), mm(-21.0), mm(6.0)), 0.5)),
              samples=int(opts.get("samples", 40)), res=tuple(int(v) for v in str(opts.get("res", "960x600")).split("x")), cpu=bool(opts.get("cpu")))
if opts.get("glb"):
    K.dump_parts(os.path.splitext(opts["glb"])[0] + "_parts.json")
    K.export_glb(opts["glb"])

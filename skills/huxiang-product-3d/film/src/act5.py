"""第五幕 · 最后一张图纸（75.0–82.5 s）：从白里显出一张空白纸，打字机打出 I. J. Good 1965 年那半句话，片名砸下。
（82.5 s 之后的尾声在 act1.py --coda 里：回到那台相机。）"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import lb
import common as C
from common import F, FPS, seg, smooth, smoother, lerp

opts, _ = lb.args()
sc = lb.setup(opts, samples=48)
events = []
T0, T1 = 75.0, 82.5

paper = C.paper_mat("paper_last", (0.80, 0.79, 0.75), fibre=0.8, mottling=0.03)
lb.plane("paper", 4, 4, mat=paper)
lb.world_gradient((0.02, 0.02, 0.02), (0.02, 0.02, 0.02))
LP = float(opts.get("light", 0.42))
lb.softbox("key", (-1.2, 0.9, 0.7), (0, 0, 0), 0.6, 0.5, 150 * LP, (1.0, 0.90, 0.76), spread=math.radians(100), visible=False)
lb.softbox("top", (0.1, -0.1, 1.6), (0, 0, 0), 1.6, 1.2, 60 * LP, (0.92, 0.95, 1.0), visible=False)
ink = C.ink_mat("ink5", (0.012, 0.012, 0.016), rough=0.45)
red = C.ink_mat("red5", (0.50, 0.018, 0.008), rough=0.5)

Q1 = "\u201cthe last invention"
Q2 = "that man need ever make.”"
Q3 = "I. J. Good, 1965"
CS = 0.0135
lines = []
for body, y, t0, cps in ((Q1, 0.082, 76.1, 15.0), (Q2, 0.058, 77.5, 17.0), (Q3, 0.030, 79.2, 22.0)):
    w = len(body) * CS * 0.6
    o = C.text_obj("q", "", C.COURIER, CS, (-0.105 if body is not Q3 else 0.105 - w, y), 0, ink)
    lines.append((o, body, t0, len(body) / cps))
    for i, ch in enumerate(body):
        if ch != " ":
            events.append(dict(t=t0 + i / cps, kind="key"))
ZH = "第一台超智能机器，是人类需要完成的最后一项发明。"
wz = C.cjk_width(ZH, 0.0092)
C.cjk_line("zh", ZH, 0.0092, (-wz / 2, 0.0005), ink, F(79.0), per=1)
TITLE = "最后一张图纸"
TS = 0.040
wt = C.cjk_width(TITLE, TS, track=1.12)
tobjs, _ = C.cjk_line("title", TITLE, TS, (-wt / 2, -0.078), ink, F(80.55), per=0, track=1.12)
events.append(dict(t=80.55, kind="title"))
bar = C.stroke("bar", [(-wt / 2, -0.093), (wt / 2 - TS * 0.12, -0.093)], 0.0011, red)
C.draw_on(bar, F(80.9), F(81.5))


def cam(t):
    k = smooth(seg(t, 75.0, 82.5))
    tgt = Vector((0.0, -0.004, 0.0))
    loc = tgt + Vector((0, -0.012, lerp(1.22, 1.08, k)))
    sh = t - 80.55
    if 0 <= sh < 0.35:
        a = math.exp(-sh * 14) * 0.004
        loc += Vector((math.sin(sh * 95) * a, math.cos(sh * 75) * a, 0))
    return dict(loc=loc, target=tgt, lens=100, up=(0, 1, 0), fstop=16, roll=math.radians(lerp(1.2, 0.0, k)))


c = C.new_camera("cam5")
C.bake_camera(c, cam, F(T0) - 1, F(T1) + 1)
sc.camera = c


def per_frame(f):
    t = f / FPS
    for o, body, t0, dur in lines:
        o.data.body = body[: int(len(body) * seg(t, t0, t0 + dur))] if t >= t0 else ""
    sc.view_settings.exposure = float(opts.get("exposure", 0.0)) + 6.0 * (1 - smoother(seg(t, 75.0, 76.3)))


C.dump_events("a5", events)
C.render_range("a5", F(T0), F(T1) - 1, per_frame=per_frame, opts=opts)

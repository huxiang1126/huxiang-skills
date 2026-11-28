"""第三幕 · 图纸只有几百行（44–62 s） + 第四幕 · 它开始画图纸（62–75 s）——同一个世界，连着拍。
分镜（绝对秒）：
44.0–48.8  S1 俯视一张白纸（从上一幕的白里显出来）：十四行代码一行行打出来；红章 2017；第一句。
48.8–51.6  S2 镜头落到纸边：第一块板浮在代码上方，板上的数字乱跳（训练），然后定住；板开始一块块往上叠。
51.6–58.0  S3 一路后退、仰起：400 块板按指数越叠越快，长成一座灯塔，纸在塔脚下只有巴掌大。第二、三句（字一句比一句大）。计数。
58.0–62.0  S4 一道亮带从塔底跑到塔顶（它算了一次）。
62.0–64.4  S5 切到旁边一张空白纸：密密麻麻的小字一闪印满，第二座塔立起来，比第一座快。第四句。
64.4–72.6  S6 升起后退：纸一圈圈出现，塔一圈圈立起。第 r 圈和上一圈的间隔按 0.8 的等比缩短，所以在有限时间里（71.4 s）走完无穷圈。
72.6–75.0  S7 曝成白。
"""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import lb
import common as C
from common import F, FPS, seg, smooth, smoother, ease_out, ease_in, lerp, vlerp

opts, _ = lb.args()
sc = lb.setup(opts, samples=48)
sc.cycles.sample_clamp_indirect = 4.0
rng = random.Random(17)
T0, T1 = C.ACTS["a3"][0], C.ACTS["a4"][1]
events = []

WARM = (1.0, 0.70, 0.38)
VERM = (1.0, 0.13, 0.03)
SW, SH = 0.30, 0.27            # 纸
PL, PT, PITCH, PZ0 = 0.26, 0.0034, 0.0125, 0.024      # 板：边长、厚、层距、第一块的高度
NPL = 150
GP = 0.62                      # 网格间距
tnode, flick, wave, gain, lodgain = [], [], [], [], []

# ------------------------------------------------------------------ materials
def plate_mat():
    m, N, L, out = lb.new_mat("plate")
    b = N.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (0.012, 0.012, 0.014, 1)
    b.inputs["Roughness"].default_value = 0.42
    b.inputs["Coat Weight"].default_value = 0.0
    tc = N.new("ShaderNodeTexCoord")
    oi = N.new("ShaderNodeObjectInfo")
    # UV = 物体坐标 / 板宽 + 每块板自己的随机偏移 + 训练时的乱跳
    sca = lb.node(N, "ShaderNodeVectorMath", operation="SCALE"); L.new(tc.outputs["Object"], sca.inputs[0]); sca.inputs["Scale"].default_value = 0.42 / PL
    tv = N.new("ShaderNodeValue"); tnode.append(tv)
    fv = N.new("ShaderNodeValue"); flick.append(fv)
    t8 = lb.node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(tv.outputs[0], t8.inputs[0]); t8.inputs[1].default_value = 12.0
    fl = lb.node(N, "ShaderNodeMath", operation="FLOOR"); L.new(t8.outputs[0], fl.inputs[0])
    j1 = lb.node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(fl.outputs[0], j1.inputs[0]); j1.inputs[1].default_value = 0.6180339
    j2 = lb.node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(j1.outputs[0], j2.inputs[0]); L.new(fv.outputs[0], j2.inputs[1])
    r1 = lb.node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(oi.outputs["Random"], r1.inputs[0]); r1.inputs[1].default_value = 37.0
    off = lb.node(N, "ShaderNodeMath", operation="ADD"); L.new(j2.outputs[0], off.inputs[0]); L.new(r1.outputs[0], off.inputs[1])
    comb = N.new("ShaderNodeCombineXYZ"); L.new(off.outputs[0], comb.inputs[0])
    o2 = lb.node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(off.outputs[0], o2.inputs[0]); o2.inputs[1].default_value = 1.7
    L.new(o2.outputs[0], comb.inputs[1])
    add = lb.node(N, "ShaderNodeVectorMath", operation="ADD"); L.new(sca.outputs[0], add.inputs[0]); L.new(comb.outputs[0], add.inputs[1])
    img = N.new("ShaderNodeTexImage")
    img.image = bpy.data.images.load(os.path.join(lb.ASSETS, "weights_atlas.png"))
    img.image.colorspace_settings.name = "Non-Color"
    img.extension = "REPEAT"
    L.new(add.outputs[0], img.inputs[0])
    sp = N.new("ShaderNodeSeparateColor"); L.new(img.outputs[0], sp.inputs[0])
    col = N.new("ShaderNodeMix"); col.data_type = "RGBA"
    L.new(sp.outputs["Green"], col.inputs[0])
    col.inputs[6].default_value = (*WARM, 1); col.inputs[7].default_value = (*VERM, 1)
    # 只有朝上的面发光
    geo = N.new("ShaderNodeNewGeometry")
    sn = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Normal"], sn.inputs[0])
    upa = lb.node(N, "ShaderNodeMath", operation="ABSOLUTE"); L.new(sn.outputs["Z"], upa.inputs[0])
    upm = lb.node(N, "ShaderNodeMapRange"); lb.setin(upm, From_Min=0.0, From_Max=1.0, To_Min=0.55, To_Max=1.0); L.new(upa.outputs[0], upm.inputs["Value"])
    e1 = lb.node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(sp.outputs["Red"], e1.inputs[0]); L.new(upm.outputs[0], e1.inputs[1])
    # 亮带：世界 z 上的一道波
    wv = N.new("ShaderNodeValue"); wave.append(wv)
    gv = N.new("ShaderNodeValue"); gain.append(gv)
    sz = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sz.inputs[0])
    dz = lb.node(N, "ShaderNodeMath", operation="SUBTRACT"); L.new(sz.outputs["Z"], dz.inputs[0]); L.new(wv.outputs[0], dz.inputs[1])
    ab = lb.node(N, "ShaderNodeMath", operation="ABSOLUTE"); L.new(dz.outputs[0], ab.inputs[0])
    band = lb.node(N, "ShaderNodeMapRange"); lb.setin(band, From_Min=0.0, From_Max=0.34, To_Min=7.0, To_Max=0.0)
    L.new(ab.outputs[0], band.inputs["Value"])
    g1 = lb.node(N, "ShaderNodeMath", operation="ADD"); L.new(band.outputs[0], g1.inputs[0]); L.new(gv.outputs[0], g1.inputs[1])
    st = lb.node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(e1.outputs[0], st.inputs[0]); L.new(g1.outputs[0], st.inputs[1])
    L.new(col.outputs[2], b.inputs["Emission Color"])
    L.new(st.outputs[0], b.inputs["Emission Strength"])
    L.new(b.outputs[0], out.inputs[0])
    return m


def lod_mat():
    """远处的塔：一根盒子。侧面 = 一层层板的明暗条纹 × 数字图集；顶面 = 一整块数字；每座塔一道上行的亮带。"""
    m, N, L, out = lb.new_mat("lod_tower")
    geo = N.new("ShaderNodeNewGeometry")
    oi = N.new("ShaderNodeObjectInfo")
    tco = N.new("ShaderNodeTexCoord")
    so = N.new("ShaderNodeSeparateXYZ"); L.new(tco.outputs["Object"], so.inputs[0])
    sn = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Normal"], sn.inputs[0])
    top = lb.node(N, "ShaderNodeMath", operation="GREATER_THAN"); L.new(sn.outputs["Z"], top.inputs[0]); top.inputs[1].default_value = 0.5
    # 条纹
    d = lb.node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(so.outputs["Z"], d.inputs[0]); d.inputs[1].default_value = 110.0
    fr = lb.node(N, "ShaderNodeMath", operation="FRACT"); L.new(d.outputs[0], fr.inputs[0])
    slab = lb.node(N, "ShaderNodeMath", operation="GREATER_THAN"); L.new(fr.outputs[0], slab.inputs[0]); slab.inputs[1].default_value = 0.30
    vis = lb.node(N, "ShaderNodeMath", operation="MAXIMUM"); L.new(slab.outputs[0], vis.inputs[0]); L.new(top.outputs[0], vis.inputs[1])
    # UV：侧面 (x+y, z)，顶面 (x, y)
    r1 = lb.node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(oi.outputs["Random"], r1.inputs[0]); r1.inputs[1].default_value = 23.0
    xy = lb.node(N, "ShaderNodeMath", operation="ADD"); L.new(so.outputs["X"], xy.inputs[0]); L.new(so.outputs["Y"], xy.inputs[1])
    us = lb.node(N, "ShaderNodeMath", operation="MULTIPLY_ADD"); L.new(xy.outputs[0], us.inputs[0]); us.inputs[1].default_value = 0.42 / PL; L.new(r1.outputs[0], us.inputs[2])
    vs = lb.node(N, "ShaderNodeMath", operation="MULTIPLY_ADD"); L.new(so.outputs["Z"], vs.inputs[0]); vs.inputs[1].default_value = 110.0 / 78.77; L.new(r1.outputs[0], vs.inputs[2])
    side = N.new("ShaderNodeCombineXYZ"); L.new(us.outputs[0], side.inputs[0]); L.new(vs.outputs[0], side.inputs[1])
    ut = lb.node(N, "ShaderNodeMath", operation="MULTIPLY_ADD"); L.new(so.outputs["X"], ut.inputs[0]); ut.inputs[1].default_value = 0.42 / PL; L.new(r1.outputs[0], ut.inputs[2])
    vt = lb.node(N, "ShaderNodeMath", operation="MULTIPLY_ADD"); L.new(so.outputs["Y"], vt.inputs[0]); vt.inputs[1].default_value = 0.42 / PL; L.new(r1.outputs[0], vt.inputs[2])
    topv = N.new("ShaderNodeCombineXYZ"); L.new(ut.outputs[0], topv.inputs[0]); L.new(vt.outputs[0], topv.inputs[1])
    uv = N.new("ShaderNodeMix"); uv.data_type = "VECTOR"
    L.new(top.outputs[0], uv.inputs[0]); L.new(side.outputs[0], uv.inputs[4]); L.new(topv.outputs[0], uv.inputs[5])
    img = N.new("ShaderNodeTexImage")
    img.image = bpy.data.images.load(os.path.join(lb.ASSETS, "weights_atlas.png"), check_existing=True)
    img.image.colorspace_settings.name = "Non-Color"
    img.extension = "REPEAT"
    L.new(uv.outputs[1], img.inputs[0])
    sp = N.new("ShaderNodeSeparateColor"); L.new(img.outputs[0], sp.inputs[0])
    base = lb.node(N, "ShaderNodeMath", operation="MULTIPLY_ADD"); L.new(sp.outputs["Red"], base.inputs[0]); base.inputs[1].default_value = 1.0; base.inputs[2].default_value = 0.035
    # 上行亮带
    tv = N.new("ShaderNodeValue"); tnode.append(tv)
    a = lb.node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(so.outputs["Z"], a.inputs[0]); a.inputs[1].default_value = 1.3
    tt = lb.node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(tv.outputs[0], tt.inputs[0]); tt.inputs[1].default_value = -0.7
    s1 = lb.node(N, "ShaderNodeMath", operation="ADD"); L.new(a.outputs[0], s1.inputs[0]); L.new(tt.outputs[0], s1.inputs[1])
    s2 = lb.node(N, "ShaderNodeMath", operation="ADD"); L.new(s1.outputs[0], s2.inputs[0]); L.new(oi.outputs["Random"], s2.inputs[1])
    f2 = lb.node(N, "ShaderNodeMath", operation="FRACT"); L.new(s2.outputs[0], f2.inputs[0])
    pw = lb.node(N, "ShaderNodeMath", operation="POWER"); L.new(f2.outputs[0], pw.inputs[0]); pw.inputs[1].default_value = 10.0
    pm = lb.node(N, "ShaderNodeMath", operation="MULTIPLY_ADD"); L.new(pw.outputs[0], pm.inputs[0]); pm.inputs[1].default_value = 7.0; pm.inputs[2].default_value = 1.0
    gv = N.new("ShaderNodeValue"); lodgain.append(gv)
    # 一段亮一段暗：像夜里的楼，有的层在算，有的层歇着
    sg = lb.node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(so.outputs["Z"], sg.inputs[0]); sg.inputs[1].default_value = 16.0
    sgf = lb.node(N, "ShaderNodeMath", operation="FLOOR"); L.new(sg.outputs[0], sgf.inputs[0])
    sgv = N.new("ShaderNodeCombineXYZ"); L.new(sgf.outputs[0], sgv.inputs[0]); L.new(r1.outputs[0], sgv.inputs[1])
    wn = lb.node(N, "ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "2D"; L.new(sgv.outputs[0], wn.inputs["Vector"])
    sgm = lb.node(N, "ShaderNodeMapRange"); lb.setin(sgm, From_Min=0.60, From_Max=0.70, To_Min=0.015, To_Max=1.0); L.new(wn.outputs["Value"], sgm.inputs["Value"])
    sgt = lb.node(N, "ShaderNodeMath", operation="MAXIMUM"); L.new(sgm.outputs[0], sgt.inputs[0]); L.new(top.outputs[0], sgt.inputs[1])
    m0 = lb.node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(base.outputs[0], m0.inputs[0]); L.new(sgt.outputs[0], m0.inputs[1])
    m1 = lb.node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(m0.outputs[0], m1.inputs[0]); L.new(vis.outputs[0], m1.inputs[1])
    m2a = lb.node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(m1.outputs[0], m2a.inputs[0]); L.new(pm.outputs[0], m2a.inputs[1])
    # 从暗处升起来：塔脚暗，越往上越亮
    gz = lb.node(N, "ShaderNodeMath", operation="POWER"); L.new(so.outputs["Z"], gz.inputs[0]); gz.inputs[1].default_value = 1.6
    gr = lb.node(N, "ShaderNodeMapRange"); lb.setin(gr, From_Min=0.0, From_Max=1.0, To_Min=0.07, To_Max=1.0); L.new(gz.outputs[0], gr.inputs["Value"])
    m2 = lb.node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(m2a.outputs[0], m2.inputs[0]); L.new(gr.outputs[0], m2.inputs[1])
    m3 = lb.node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(m2.outputs[0], m3.inputs[0]); L.new(gv.outputs[0], m3.inputs[1])
    em = N.new("ShaderNodeEmission")
    cr = N.new("ShaderNodeMix"); cr.data_type = "RGBA"
    gt = lb.node(N, "ShaderNodeMath", operation="GREATER_THAN"); L.new(oi.outputs["Random"], gt.inputs[0]); gt.inputs[1].default_value = 0.92
    hl = lb.node(N, "ShaderNodeMath", operation="MAXIMUM"); L.new(gt.outputs[0], hl.inputs[0]); L.new(sp.outputs["Green"], hl.inputs[1])
    L.new(hl.outputs[0], cr.inputs[0]); cr.inputs[6].default_value = (*WARM, 1); cr.inputs[7].default_value = (*VERM, 1)
    L.new(cr.outputs[2], em.inputs[0]); L.new(m3.outputs[0], em.inputs[1])
    L.new(em.outputs[0], out.inputs[0])
    return m


def white_paper(name, emit=0.0, printed=False):
    m, N, L, out = lb.new_mat(name)
    b = N.new("ShaderNodeBsdfPrincipled")
    b.inputs["Roughness"].default_value = 0.8
    col = (0.80, 0.80, 0.77)
    if printed:
        # 机器印的图纸：密到读不出的小字（程序条纹），人看不懂
        tc = N.new("ShaderNodeTexCoord")
        mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / 0.0016, 1 / 0.0032, 1)
        L.new(tc.outputs["Object"], mp.inputs["Vector"])
        sx = N.new("ShaderNodeSeparateXYZ"); L.new(mp.outputs[0], sx.inputs[0])
        fy = lb.node(N, "ShaderNodeMath", operation="FRACT"); L.new(sx.outputs["Y"], fy.inputs[0])
        row = lb.node(N, "ShaderNodeMath", operation="LESS_THAN"); L.new(fy.outputs[0], row.inputs[0]); row.inputs[1].default_value = 0.5
        wn = lb.node(N, "ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "2D"
        fx = lb.node(N, "ShaderNodeVectorMath", operation="FLOOR"); L.new(mp.outputs[0], fx.inputs[0])
        L.new(fx.outputs[0], wn.inputs["Vector"])
        gl = lb.node(N, "ShaderNodeMath", operation="GREATER_THAN"); L.new(wn.outputs["Value"], gl.inputs[0]); gl.inputs[1].default_value = 0.3
        inkm = lb.node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(row.outputs[0], inkm.inputs[0]); L.new(gl.outputs[0], inkm.inputs[1])
        # 留页边
        so = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], so.inputs[0])
        ax = lb.node(N, "ShaderNodeMath", operation="ABSOLUTE"); L.new(so.outputs["X"], ax.inputs[0])
        ay = lb.node(N, "ShaderNodeMath", operation="ABSOLUTE"); L.new(so.outputs["Y"], ay.inputs[0])
        mx = lb.node(N, "ShaderNodeMath", operation="LESS_THAN"); L.new(ax.outputs[0], mx.inputs[0]); mx.inputs[1].default_value = SW / 2 - 0.014
        my = lb.node(N, "ShaderNodeMath", operation="LESS_THAN"); L.new(ay.outputs[0], my.inputs[0]); my.inputs[1].default_value = SH / 2 - 0.014
        mm = lb.node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(mx.outputs[0], mm.inputs[0]); L.new(my.outputs[0], mm.inputs[1])
        ink2 = lb.node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(inkm.outputs[0], ink2.inputs[0]); L.new(mm.outputs[0], ink2.inputs[1])
        cm = N.new("ShaderNodeMix"); cm.data_type = "RGBA"
        L.new(ink2.outputs[0], cm.inputs[0]); cm.inputs[6].default_value = (*col, 1); cm.inputs[7].default_value = (0.03, 0.03, 0.035, 1)
        L.new(cm.outputs[2], b.inputs["Base Color"])
        if emit:
            L.new(cm.outputs[2], b.inputs["Emission Color"])
    else:
        b.inputs["Base Color"].default_value = (*col, 1)
        b.inputs["Emission Color"].default_value = (*col, 1)
    b.inputs["Emission Strength"].default_value = emit
    L.new(b.outputs[0], out.inputs[0])
    return m


# ------------------------------------------------------------------ set
tbl = C.table_mat("table3", (0.012, 0.018, 0.016))
_r = next(n for n in tbl.node_tree.nodes if n.type == "MAP_RANGE")
_r.inputs["To Min"].default_value = 0.10
_r.inputs["To Max"].default_value = 0.22
lb.plane("table", 60, 60, loc=(0, 0, -0.0005), mat=tbl)
lb.plane("plain", 8e5, 8e5, loc=(0, 0, -0.002), mat=lb.principled("plain", (0.10, 0.10, 0.095), rough=0.6))
lb.world_gradient((0.0, 0.0, 0.0), (0.0015, 0.0015, 0.002))
hero_paper = C.paper_mat("paper2017", (0.82, 0.82, 0.79), fibre=0.5, mottling=0.015)
C.sheet("sheet0", -SW / 2, SW / 2, -SH / 2, SH / 2, hero_paper)
LP = float(opts.get("light", 1.0))
pool = bpy.data.lights.new("pool", "SPOT")
pool.energy = 95 * LP
pool.spot_size = math.radians(34)
pool.spot_blend = 0.9
pool.shadow_soft_size = 0.05
pool.color = (1.0, 0.97, 0.92)
po = lb.link(bpy.data.objects.new("pool", pool))
po.location = (0.05, -0.05, 1.3)
C.look_quat  # (keep import used)
po.rotation_euler = (math.radians(2), math.radians(2), 0)
for f, e in ((F(48.8), 95 * LP), (F(56.0), 16 * LP)):
    pool.energy = e
    pool.keyframe_insert("energy", frame=f)

ink = C.ink_mat("ink3", (0.01, 0.01, 0.012), rough=0.5)
red = C.ink_mat("red3", (0.55, 0.02, 0.008), rough=0.5)


def chalk(name, color=(0.80, 0.76, 0.66), e=0.55):
    m, N, L, out = lb.new_mat(name)
    b = N.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = 0.9
    b.inputs["Emission Color"].default_value = (*color, 1)
    b.inputs["Emission Strength"].default_value = e
    L.new(b.outputs[0], out.inputs[0])
    return m


chalk_w = chalk("chalk_w")
chalk_r = chalk("chalk_r", (1.0, 0.16, 0.05), 1.6)

# ------------------------------------------------------------------ the code: a blueprint a person can read
CODE = [
    "def attention(q, k, v):",
    "    w = softmax(q @ k.T / sqrt(d))",
    "    return w @ v",
    "",
    "def block(x):",
    "    x = x + attention(x, x, x)",
    "    x = x + mlp(norm(x))",
    "    return x",
    "",
    "def model(tokens):",
    "    x = embed(tokens)",
    "    for _ in range(layers):",
    "        x = block(x)",
    "    return unembed(x)",
]
CS, LH = 0.0078, 0.0121
code_objs = []
cx0, cy0 = -SW / 2 + 0.028, SH / 2 - 0.040
t = 44.9
for i, line in enumerate(CODE):
    if not line:
        t += 0.1
        continue
    o = C.text_obj(f"code{i}", "", C.COURIER, CS, (cx0, cy0 - i * LH), 0, ink, z=0.00006)
    dur = len(line) / 84.0
    code_objs.append((o, line, t, dur))
    events.append(dict(t=t, kind="typeline", dur=dur, n=len(line.strip())))
    t += dur + 0.06
CODE_END = t
print("CODE_END", round(CODE_END, 2))
# 红章 2017
sx, sy = SW / 2 - 0.074, SH / 2 - 0.040
st = [C.text_obj("st17", "2017", C.DIN, 0.0135, (sx + 0.0048, sy + 0.0042), 0, red, spacing=1.12, z=0.00006),
      C.stroke("st17b", [(sx, sy), (sx + 0.043, sy), (sx + 0.043, sy + 0.018), (sx, sy + 0.018)], 0.0008, red, closed=True)]
piv = Vector((sx + 0.0215, sy + 0.009, 0))
from mathutils import Quaternion
for o in st:
    th = math.radians(4.0)
    o.location = piv + Quaternion((0, 0, 1), th) @ (o.location - piv)
    o.rotation_euler = (0, 0, th)
    C.appear(o, F(44.55))
events.append(dict(t=44.55, kind="stamp"))
S1 = "这一台的图纸，只有几百行。"
w1 = C.cjk_width(S1, 0.0105)
C.cjk_line("a3", S1, 0.0105, (-w1 / 2, -SH / 2 + 0.027), ink, F(47.5), per=2, events=events, z=0.00006)

# ------------------------------------------------------------------ the tower: grown, not drawn
pm = plate_mat()
import bmesh
bm = bmesh.new()
bmesh.ops.create_cube(bm, size=1.0)
for v in bm.verts:
    v.co.x *= PL; v.co.y *= PL; v.co.z *= PT
bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.0006, segments=1, affect="EDGES")
plate_me = bpy.data.meshes.new("plate")
bm.to_mesh(plate_me); bm.free()
plate_me.materials.append(pm)
G0, G1 = 49.3, 56.6
kexp = math.log(NPL) / (G1 - G0)
tower0 = []
for i in range(NPL):
    o = lb.link(bpy.data.objects.new(f"p{i}", plate_me))
    z = PZ0 + i * PITCH
    tp = G0 + math.log(1 + i) / kexp
    o.location = (0, 0, z + 0.03)
    o.scale = (0.02, 0.02, 1)
    o.keyframe_insert("location", frame=F(tp))
    o.keyframe_insert("scale", frame=F(tp))
    o.location = (0, 0, z)
    o.scale = (1, 1, 1)
    dur = max(2, int(round(9 * (1 - i / NPL) ** 2)))
    o.keyframe_insert("location", frame=F(tp) + dur)
    o.keyframe_insert("scale", frame=F(tp) + dur)
    for fc in C.fcurves_of(o):
        for k in fc.keyframe_points:
            k.interpolation = "CUBIC"; k.easing = "EASE_OUT"
    C.appear(o, F(tp))
    tower0.append(tp)
    if i < 24:
        events.append(dict(t=tp, kind="plate", i=i))
events.append(dict(t=tower0[24], kind="plate_rush", dur=G1 - tower0[24], n=NPL - 24))
H0 = PZ0 + NPL * PITCH
print("TOWER H", round(H0, 2), "first plates", [round(x, 2) for x in tower0[:8]])

# 第二、三句和计数：写在桌面上，一句比一句大（镜头越退越远）
STR = 2.3


def desk_line(name, body, size, y, f0, per, mat=chalk_w, x=None, stretch=STR):
    w = C.cjk_width(body, size)
    objs, f1 = C.cjk_line(name, body, size, ((-w / 2) if x is None else x, y), mat, f0, per=per, events=events, z=0.0008)
    for o in objs:
        o.scale = (1, stretch, 1)
    return objs


S2, S3 = "其余的，是它自己长出来的。", "上千亿个数字。没有一个是人填的。"
desk_line("b3", S2, 0.030, -0.34, F(52.0), 2)
desk_line("c3", S3, 0.092, -0.98, F(55.4), 2)
cnt = C.text_obj("cnt3", "0", C.DIN, 0.080, (0.0, -0.66), 0, chalk_r, align="CENTER", spacing=1.05, z=0.0002)
cnt.scale = (1, STR, 1)
cnt.location.z = 0.0008
C.appear(cnt, F(53.4))
cl = C.text_obj("cnt3l", "参数", C.SONGTI, 0.020, (-0.0, -0.455), 0, chalk_w, align="CENTER", spacing=1.3, z=0.0002)
cl.scale = (1, STR, 1)
cl.location.z = 0.0008
C.appear(cl, F(53.4))


def count_at(t):
    """计数一直在涨，不停在某个数上：到本幕结束约三千亿，仍在走。"""
    if t < 49.3:
        return 0
    k = (t - 49.3) / (62.0 - 49.3)
    return int(10 ** (min(k, 1.6) ** 0.8 * 11.5))


def fmt(n):
    return f"{n:,}".replace(",", " ")


# ------------------------------------------------------------------ act 4: a self-similar rosette
# 第 g 代：比上一代大 GROW 倍、离中心远 GROW 倍、来得快 1/Q 倍。画面自相似，所以镜头按同样的倍数后退时，
# 构图不变，只有正中那张最初的纸越缩越小——这就是“指数增长”看起来的样子。
lm = lod_mat()
bm = bmesh.new()
bmesh.ops.create_cube(bm, size=1.0)
for v in bm.verts:
    v.co.x *= PL; v.co.y *= PL; v.co.z = v.co.z + 0.5
lod_me = bpy.data.meshes.new("lod")
bm.to_mesh(lod_me); bm.free()
lod_me.materials.append(lm)
printed = white_paper("printed", emit=0.55, printed=True)
bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
for v in bm.verts:
    v.co.x *= SW; v.co.y *= SH
sheet_me = bpy.data.meshes.new("sheetN")
bm.to_mesh(sheet_me); bm.free()
sheet_me.materials.append(printed)

T2 = 62.5                       # 第二张纸开始印（近景，真板子）
RING1 = 64.4                    # 第 2 代（第一圈）
Q = 0.88                        # 每一代的间隔是上一代的 0.88
D1 = 0.95
SING = RING1 + D1 / (1 - Q)     # 无穷代在这一刻走完
GROW = 1.25
R2 = 1.42                       # 第 2 代的半径
MRING = 20
NR = int(opts.get("rings", 50))
print("SINGULARITY", round(SING, 3))


def ring_time(g):               # g >= 2
    return RING1 + D1 * (1 - Q ** (g - 2)) / (1 - Q)


def ring_index(t):              # 连续的“现在到第几代了”
    x = 1 - (t - RING1) * (1 - Q) / D1
    if x <= 1e-9:
        return float(NR + 6)
    return min(2 + math.log(x) / math.log(Q), NR + 6.0)


sheet2 = lb.link(bpy.data.objects.new("sheet2", sheet_me.copy()))
sheet2.data.materials.clear()
print2 = white_paper("print2", emit=0.0, printed=True)
sheet2.data.materials.append(print2)
sheet2.location = (GP, 0, 0.0002)
sheet2.scale = (1, 0.001, 1)
sheet2.location.y = SH / 2
sheet2.keyframe_insert("scale", frame=F(T2))
sheet2.keyframe_insert("location", frame=F(T2))
sheet2.scale = (1, 1, 1)
sheet2.location.y = 0
sheet2.keyframe_insert("scale", frame=F(T2 + 0.45))
sheet2.keyframe_insert("location", frame=F(T2 + 0.45))
C.appear(sheet2, F(T2))
lamp2 = bpy.data.lights.new("pool2", "SPOT")
lamp2.energy = 0.0
lamp2.spot_size = math.radians(30); lamp2.spot_blend = 0.9; lamp2.color = (1.0, 0.97, 0.92)
l2 = lb.link(bpy.data.objects.new("pool2", lamp2))
l2.location = (GP, -0.03, 1.3)
for f, e in ((F(61.6), 0.0), (F(62.2), 55 * LP), (F(64.6), 55 * LP), (F(66.5), 10 * LP)):
    lamp2.energy = e
    lamp2.keyframe_insert("energy", frame=f)
events.append(dict(t=T2, kind="print", dur=0.45))
NP2 = 170
g2a, g2b = T2 + 0.5, T2 + 1.7
for i in range(NP2):
    o = lb.link(bpy.data.objects.new(f"q{i}", plate_me))
    z = PZ0 + i * PITCH
    tp = g2a + (g2b - g2a) * (i / NP2) ** 0.6
    o.location = (GP, 0, z)
    C.appear(o, F(tp))
events.append(dict(t=g2a, kind="tower_fast", dur=g2b - g2a))

n_nodes = 0
for g in range(2, NR + 1):
    S = GROW ** (g - 2)
    R = R2 * S
    tr = ring_time(g)
    gap = D1 * Q ** (g - 2)
    for k in range(MRING):
        th = 2 * math.pi * (k + 0.5 * (g % 2)) / MRING + rng.uniform(-0.03, 0.03)
        rr = R * rng.uniform(0.95, 1.05)
        x, y = math.cos(th) * rr, math.sin(th) * rr
        tp = tr + rng.uniform(0, 0.6) * gap
        s = lb.link(bpy.data.objects.new("sh", sheet_me))
        s.location = (x, y, 0.0002 * S)
        s.rotation_euler = (0, 0, th + math.pi / 2 + rng.uniform(-0.06, 0.06))
        s.scale = (S, S, S)
        C.appear(s, F(tp))
        tw = lb.link(bpy.data.objects.new("tw", lod_me))
        tw.location = (x, y, PZ0 * S)
        tw.rotation_euler = (0, 0, th + rng.uniform(-0.1, 0.1))
        h = H0 * S * rng.uniform(0.85, 1.35)
        tw.scale = (S, S, 0.001)
        f0 = F(tp + 0.3 * gap)
        tw.keyframe_insert("scale", frame=f0)
        tw.scale = (S, S, h)
        tw.keyframe_insert("scale", frame=f0 + max(2, int(1.25 * gap * FPS)))
        for fc in C.fcurves_of(tw):
            for kp in fc.keyframe_points:
                kp.interpolation = "CUBIC"; kp.easing = "EASE_OUT"
        C.appear(tw, f0)
        n_nodes += 1
print("ROSETTE nodes", n_nodes, "outer radius", round(R2 * GROW ** (NR - 2)), "m")
events.append(dict(t=RING1, kind="rings", q=Q, d1=D1, sing=SING, nr=NR, times=[round(ring_time(g), 4) for g in range(2, NR + 1)]))

S4 = "现在，它开始画图纸了。"
desk_line("d4", S4, 0.05, -0.50, F(62.9), 3, x=GP - C.cjk_width(S4, 0.05) / 2 + 0.1)

# ------------------------------------------------------------------ cameras
def cam3(t):
    # 俯视 → 纸边低机位（看前几块板）→ 一路退到全景
    A = dict(loc=Vector((0.0, -0.012, 1.52)), tgt=Vector((0.0, 0.0, 0.0)), lens=100.0)
    B = dict(loc=Vector((0.13, -0.36, 0.17)), tgt=Vector((0.0, 0.0, 0.035)), lens=70.0)
    Cc = dict(loc=Vector((0.40, -3.9, 1.72)), tgt=Vector((0.0, 0.0, 0.84)), lens=30.0)
    Dd = dict(loc=Vector((-0.55, -3.85, 1.66)), tgt=Vector((0.0, 0.0, 0.84)), lens=30.0)
    drift = smooth(seg(t, 44.0, 48.8))
    a_loc = A["loc"] + Vector((0, 0, -0.12 * drift))
    k1 = smoother(seg(t, 48.8, 51.0))
    k2 = smoother(seg(t, 51.4, 57.6))
    k3 = smooth(seg(t, 57.6, 62.0))
    loc = vlerp(a_loc, B["loc"], k1)
    tgt = vlerp(A["tgt"], B["tgt"], k1)
    lens = lerp(A["lens"], B["lens"], k1)
    if t > 51.4:
        # 指数式后退：板子越叠越快，镜头也越退越快
        e = (math.exp(3.2 * k2) - 1) / (math.exp(3.2) - 1)
        loc = vlerp(B["loc"], Cc["loc"], e)
        tgt = vlerp(B["tgt"], Cc["tgt"], smooth(e))
        lens = lerp(B["lens"], Cc["lens"], k2)
    if t > 57.6:
        loc = vlerp(Cc["loc"], Dd["loc"], k3)
        tgt = vlerp(Cc["tgt"], Dd["tgt"], k3)
    upv = Vector((0, 1, 0)).lerp(Vector((0, 0, 1)), smooth(seg(k1, 0.0, 0.5))).normalized()
    foc = (loc - Vector((0, 0, min(max(tgt.z, 0.03), 1.0)))).length
    return dict(loc=loc, target=tgt, lens=lens, up=upv, fstop=lerp(8.0, 4.0, k1) if t < 51.4 else lerp(4.0, 5.6, k2), focus=foc)


def cam4a(t):
    k = smooth(seg(t, 62.0, 64.4))
    tgt = Vector((GP + 0.02, lerp(-0.12, -0.05, k), lerp(0.02, 0.62, ease_in(k, 2))))
    loc = Vector((GP + lerp(0.42, 0.62, k), lerp(-1.25, -1.9, k), lerp(0.58, 0.50, k)))
    return dict(loc=loc, target=tgt, lens=lerp(50, 35, k), fstop=5.6, focus=(loc - Vector((GP, 0, 0.05))).length)


def cam4b(t):
    """从正上方看：最新的一圈永远落在画面边上，镜头跟着它的半径一起退。慢慢歪一点头、转一点身。"""
    gi = max(ring_index(t), 2.0)
    Rf = R2 * GROW ** (gi - 2)
    kt = smooth(seg(t, 64.4, 71.6))
    z = 2.0 * Rf + 1.6
    tilt = math.radians(lerp(0.5, 13.0, kt))
    spin = math.radians(-90 + 34.0 * kt)
    ctr = Vector((0.31, 0.0, 0.0))
    loc = ctr + Vector((math.cos(spin) * math.sin(tilt), math.sin(spin) * math.sin(tilt), math.cos(tilt))) * z
    upv = Vector((-math.cos(spin), -math.sin(spin), 0.35 * kt)).normalized()
    return dict(loc=loc, target=ctr, lens=28, up=upv, fstop=11.0, focus=z)


LAD = bool(opts.get("ladder"))
cams = {}
for name, fn, a, b in ((("c3", cam3, 44.0, 62.0),) if LAD else (("c3", cam3, 44.0, 62.0), ("c4a", cam4a, 62.0, 64.4), ("c4b", cam4b, 64.4, 75.0))):
    cam = C.new_camera("cam_" + name)
    cam.data.clip_end = 1e8
    C.bake_camera(cam, fn, F(a) - 1, F(b) + 1)
    cams[name] = cam


def cam_for(f):
    t = f / FPS
    return cams["c3"] if t < 62.0 else (cams["c4a"] if t < 64.4 else cams["c4b"])


lad_frame = None
if LAD:
    exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ladder.py"), encoding="utf-8").read(), "ladder.py", "exec"))

events.append(dict(t=62.0, kind="cut"))
events.append(dict(t=58.4, kind="forward", dur=1.9))
events.append(dict(t=49.3, kind="train", dur=1.5))
sc.render.use_motion_blur = not opts.get("nomb")
sc.render.motion_blur_shutter = 0.4
EM = float(opts.get("emit", 7.0))
LEM = float(opts.get("lodemit", 6.0))


def per_frame(f):
    t = f / FPS
    if LAD:
        lad_frame(t)
        t = min(t, 61.98)
    for n in tnode:
        n.outputs[0].default_value = t
    for n in flick:
        n.outputs[0].default_value = 1.0 if 49.3 <= t < 50.75 else 0.0
    wz = -5.0
    if 58.4 <= t <= 60.4 and not LAD:
        wz = lerp(-0.4, H0 + 0.5, seg(t, 58.4, 60.3))
    for n in wave:
        n.outputs[0].default_value = wz
    for n in gain:
        n.outputs[0].default_value = EM
    for n in lodgain:
        n.outputs[0].default_value = LEM
    for o, line, ts, dur in code_objs:
        n = int(len(line) * seg(t, ts, ts + dur)) if t >= ts else 0
        o.data.body = line[:n]
    cnt.data.body = fmt(count_at(t))
    ex = float(opts.get("exposure", 0.0))
    ex += 5.0 * (1 - smooth(seg(t, 44.0, 44.9)))            # 从上一幕的白里显出来
    ex += 8.0 * ease_in(seg(t, 70.6, SING), 2.4)            # 奇点：曝成白
    wbg = sc.world.node_tree.nodes.get("Background")
    if t >= SING - 0.021:
        ex += 30.0
        if wbg:
            wbg.inputs[0].default_value = (1, 1, 1, 1); wbg.inputs[1].default_value = 100.0
    sc.view_settings.exposure = ex


if LAD:
    C.dump_events("lad", lad_events)
    C.render_range("lad", F(LT0), F(LT1) - 1, per_frame=per_frame, opts=opts, cam_for=lambda f: cams["lad"])
else:
    C.dump_events("a34", events)
    a, b = F(T0), F(T1) - 1
    C.render_range("a34", a, b, per_frame=per_frame, opts=opts, cam_for=cam_for)

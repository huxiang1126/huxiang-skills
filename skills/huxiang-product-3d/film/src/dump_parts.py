"""导出每个零件的三角面（世界坐标）给画图纸用；同时记录零件名、材质、包围盒。"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
import lb
lb.setup({})
parts = lb.import_leica()
meta, arrs = [], {}
for i, o in enumerate(parts):
    me = o.data
    me.calc_loop_triangles()
    V = np.array([o.matrix_world @ v.co for v in me.vertices], dtype=np.float32)
    T = np.array([t.vertices[:] for t in me.loop_triangles], dtype=np.int32)
    arrs[f"v{i}"] = V; arrs[f"t{i}"] = T
    lo, hi = V.min(0), V.max(0)
    meta.append(dict(i=i, name=o.name, mat=[m.name for m in me.materials if m], lo=lo.tolist(), hi=hi.tolist(), ntri=len(T)))
np.savez_compressed(os.path.join(lb.ASSETS, "parts.npz"), **arrs)
json.dump(meta, open(os.path.join(lb.ASSETS, "parts.json"), "w"), ensure_ascii=False, indent=0)
print("DUMPED", len(parts))
# 字体能不能读
for f in ["/System/Library/Fonts/Supplemental/Songti.ttc", "/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf", "/System/Library/Fonts/Supplemental/Futura.ttc", "/System/Library/Fonts/Supplemental/Courier New.ttf", "/System/Library/Fonts/Supplemental/Didot.ttc"]:
    try:
        fo = bpy.data.fonts.load(f); print("FONT OK", fo.name, f)
    except Exception as e:
        print("FONT FAIL", f, e)

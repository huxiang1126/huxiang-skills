"""由 320 个零件的真实三角面投影出三视图轮廓（矢量折线），给 Blender 当铅笔线。
plan: 俯视 (x, y)；front: 正视，从镜头一侧看 (x, z)；side: 侧视 (y, z)。单位米。"""
import json, os
import numpy as np, cv2
A = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
Z = np.load(os.path.join(A, "parts.npz"))
meta = json.load(open(os.path.join(A, "parts.json")))
PX = 40000.0          # 每米像素：0.025 mm/px
PAD = 40
views = {"plan": (0, 1), "front": (0, 2), "side": (1, 2)}
out = {}
for vname, (a, b) in views.items():
    lo = np.array([min(m["lo"][a] for m in meta), min(m["lo"][b] for m in meta)])
    hi = np.array([max(m["hi"][a] for m in meta), max(m["hi"][b] for m in meta)])
    W, H = (np.ceil((hi - lo) * PX).astype(int) + 2 * PAD)
    union = np.zeros((H, W), np.uint8)
    strokes = []
    for m in meta:
        i = m["i"]
        V, T = Z[f"v{i}"], Z[f"t{i}"]
        P = ((V[:, [a, b]] - lo) * PX + PAD)
        # 只处理这个零件的局部窗口，省内存
        x0, y0 = np.floor(P.min(0)).astype(int) - 3
        x1, y1 = np.ceil(P.max(0)).astype(int) + 3
        mask = np.zeros((y1 - y0, x1 - x0), np.uint8)
        tri = np.round((P[T] - [x0, y0]) * 16).astype(np.int32)
        for t in tri:                                  # 逐个三角形填，再描边把相邻三角形之间的缝封死
            cv2.fillConvexPoly(mask, t, 255, lineType=cv2.LINE_8, shift=4)
        cv2.polylines(mask, list(tri), True, 255, 2, lineType=cv2.LINE_8, shift=4)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        union[y0:y1, x0:x1] |= mask
        cs, _ = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
        cs, hier = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
        for c, h in zip(cs, hier[0] if hier is not None else []):
            if cv2.arcLength(c, True) < 40:      # < 1 mm 周长的碎屑不要
                continue
            if h[3] >= 0 and cv2.contourArea(c) < 400:   # 小于 0.25 mm² 的孔是栅格噪声
                continue
            c = cv2.approxPolyDP(c, 1.2, True)[:, 0, :].astype(float)
            pts = ((c + [x0, y0] - PAD) / PX + lo)
            strokes.append(dict(part=i, pts=np.round(pts, 6).tolist()))
    cs, _ = cv2.findContours(union, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    sil = []
    for c in cs:
        if cv2.arcLength(c, True) < 200:
            continue
        c = cv2.approxPolyDP(c, 0.8, True)[:, 0, :].astype(float)
        sil.append(np.round((c - PAD) / PX + lo, 6).tolist())
    out[vname] = dict(lo=lo.tolist(), hi=hi.tolist(), strokes=strokes, silhouette=sil)
    print(vname, W, H, "strokes", len(strokes), "pts", sum(len(s["pts"]) for s in strokes), "sil", len(sil), sum(len(s) for s in sil))
json.dump(out, open(os.path.join(A, "outlines.json"), "w"))

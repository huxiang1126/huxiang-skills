"""把各个设施的“动起来要用的数据”写进乐园网页。
用法：python3 kit/park_page.py            → out/kit/park_view/index.html
      python3 kit/park_page.py 目录       → 把网页和各个 GLB 一起放进这个目录，可以直接当静态网站发布"""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "kit")
rig = {n: json.load(open(os.path.join(OUT, f"{n}.rig.json"))) for n in ("swing", "coaster", "teacups")}
html = open(os.path.join(ROOT, "kit", "park_page.html"), encoding="utf-8").read()
html = html.replace("/*RIG*/{}", json.dumps(rig, separators=(",", ":")))
import shutil, sys
site = sys.argv[1] if len(sys.argv) > 1 else None
assets = {}
ap = os.path.join(OUT, "park_view", "assets.json")
if not site and os.path.exists(ap):
    assets = json.load(open(ap))          # 模型另存在别处时，名字 → 地址；没有这个文件就读同目录下的 GLB
html = html.replace("/*ASSETS*/{}", json.dumps(assets))
dst = site or os.path.join(OUT, "park_view")
os.makedirs(dst, exist_ok=True)
open(os.path.join(dst, "index.html"), "w", encoding="utf-8").write(html)
if site:
    for n in ("carousel", "teacups", "swing", "balloons", "ship", "coaster", "circus", "tower", "ferris", "gate", "scenery"):
        shutil.copy(os.path.join(OUT, n + ".glb"), os.path.join(dst, n + ".glb"))
print("page", len(html) // 1024, "KB →", dst)

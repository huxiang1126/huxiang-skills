#!/usr/bin/env bash
# 从零渲出全片（v2）。可以中断，再跑会从断点接着渲。
# 用法：bash src/render_film.sh            环境变量：BLENDER（默认 blender）、PYTHON（默认 python3）
cd "$(dirname "$0")/.."
BL="${BLENDER:-blender}"
PY="${PYTHON:-python3}"
mkdir -p out renders
LOG=out/render_film.log
echo "=== start $(date +%H:%M:%S)" >> "$LOG"
act() {  # 名字 脚本 参数...
  local name="$1"; shift
  for try in 1 2 3; do
    echo "=== $name try $try $(date +%H:%M:%S)" >> "$LOG"
    find out/frames out/frames_v2 -name 'f_*.png' -size 0 -delete 2>/dev/null
    "$BL" -b --factory-startup -P "$@" >> "$LOG" 2>&1 && break
    sleep 5
  done
  echo "=== $name done $(date +%H:%M:%S)" >> "$LOG"
}
# 素材：零件数据、三视图线稿、数字图集（仓库里已带；删掉 assets 里对应文件才会重算）
[ -f assets/parts.npz ]        || "$BL" -b --factory-startup -P src/dump_parts.py >> "$LOG" 2>&1
[ -f assets/outlines.json ]    || "$PY" src/make_outlines.py >> "$LOG" 2>&1
[ -f assets/weights_atlas.png ] || "$PY" src/make_atlas.py >> "$LOG" 2>&1
# 各幕
act pro   src/pro.py   -- --samples 48 --adaptive 0.025 --dir frames_v2
act a1    src/act1.py  -- --samples 48 --adaptive 0.025
act a2h   src/act2.py  -- --head2 --samples 40 --adaptive 0.03 --dir frames_v2
act a2    src/act2.py  -- --samples 40 --adaptive 0.03
act a34   src/act34.py -- --samples 36 --adaptive 0.03 --to 72.30
act lad   src/act34.py -- --ladder --rings 2 --samples 36 --adaptive 0.03 --dir frames_v2
act a5    src/act5.py  -- --samples 28 --adaptive 0.03
act coda2 src/act1.py  -- --coda --v2 --samples 48 --adaptive 0.025 --to 90.58 --dir frames_v2
# 奇点之后的白场、片尾的黑场是直接生成的
"$PY" - <<'PYEOF' >> "$LOG" 2>&1
from PIL import Image
import os
for d, a, b, c in (("out/frames/a34", 1736, 1800, (255, 255, 255)), ("out/frames_v2/coda2", 2175, 2201, (0, 0, 0))):
    os.makedirs(d, exist_ok=True)
    for f in range(a, b):
        p = f"{d}/f_{f:05d}.png"
        if not os.path.exists(p):
            Image.new("RGB", (1920, 1080), c).save(p)
print("synth frames ok")
PYEOF
"$PY" src/score2.py >> "$LOG" 2>&1
bash src/finish2.sh "renders/last-blueprint.mp4" >> "$LOG" 2>&1 && echo "ALL DONE $(date +%H:%M:%S)" >> "$LOG" || echo "FINISH FAILED $(date +%H:%M:%S)" >> "$LOG"
tail -1 "$LOG"

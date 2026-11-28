#!/usr/bin/env bash
# v2 合成：按新时间线把 v1 的帧和 v2 新渲的四段接起来 → 同一套调色 → 配 score2.wav
set -euo pipefail
cd "$(dirname "$0")/.."
OUTF="${1:-renders/最后一张图纸_v2.mp4}"
ALL=out/frames_v2/all
mkdir -p "$(dirname "$OUTF")"
rm -rf "$ALL"; mkdir -p "$ALL"
n=0
seg() {  # 目录 起帧 止帧
  local dir="$1" a="$2" b="$3" f p
  for ((f=a; f<=b; f++)); do
    p="$(pwd)/$dir/$(printf 'f_%05d.png' "$f")"
    [ -s "$p" ] || { echo "MISSING $p"; exit 1; }
    ln -sf "$p" "$ALL/$(printf 'n_%05d.png' "$n")"
    n=$((n+1))
  done
}
seg out/frames_v2/pro   0    174
seg out/frames/a1       12   575
seg out/frames_v2/a2h   576  610
seg out/frames/a2       611  1055
seg out/frames/a34      1056 1401
seg out/frames_v2/lad   1402 1708
seg out/frames/a34      1488 1799
seg out/frames/a5       1800 1979
seg out/frames_v2/coda2 1980 2200
echo "frames linked: $n"
ffmpeg -v error -stats -y -framerate 24 -i "$ALL/n_%05d.png" -i out/score2.wav \
  -filter_complex "[0:v]format=gbrp,split=3[a][b][c];\
[b]curves=all='0/0 0.80/0 1/1',gblur=sigma=24[b2];\
[c]curves=all='0/0 0.88/0 1/1',gblur=sigma=6[c2];\
[a][b2]blend=all_mode=screen:all_opacity=0.55[ab];\
[ab][c2]blend=all_mode=screen:all_opacity=0.45,\
vignette=angle=PI/6.2:eval=init,\
noise=alls=5:allf=t,format=yuv420p[v]" \
  -map "[v]" -map 1:a -c:v libx264 -preset slow -crf "${CRF:-18}" -r 24 \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 \
  -c:a aac -b:a 256k -movflags +faststart "$OUTF"
ffprobe -v error -show_entries format=duration,size -of default=nw=1 "$OUTF"

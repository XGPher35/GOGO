#!/usr/bin/env bash
# sheet.sh <video> <out.png> [per_sec=4] [cols=10] — frame sheet labelled with each frame's own time.
set -euo pipefail
IN="$1"; OUT="$2"; PER="${3:-4}"; COLS="${4:-10}"
FONT=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf
FPS=$(ffprobe -v error -select_streams v:0 -show_entries stream=r_frame_rate -of csv=p=0 "$IN" | python3 -c "import sys; a,b=sys.stdin.read().split('/'); print(round(int(a)/int(b)))")
NF=$(ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=nb_read_frames -of csv=p=0 "$IN")
STEP=$(python3 -c "import sys; print(max(1, round(int(sys.argv[1]) / float(sys.argv[2]))))" "$FPS" "$PER")
ROWS=$(python3 -c "import math,sys; print(math.ceil(math.ceil(int(sys.argv[1]) / int(sys.argv[2])) / int(sys.argv[3])))" "$NF" "$STEP" "$COLS")
ffmpeg -v error -y -i "$IN" -vf \
  "drawtext=fontfile=$FONT:text='%{pts\:hms}':x=8:y=8:fontsize=44:fontcolor=white:box=1:boxcolor=black@0.6,select='not(mod(n\,$STEP))',scale=216:384,tile=${COLS}x${ROWS}:padding=2" \
  -fps_mode passthrough -frames:v 1 "$OUT"
echo "wrote $OUT (${COLS}x${ROWS}, every $STEP frames)"

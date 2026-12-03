#!/usr/bin/env bash
# finish.sh <raw.mp4> <final.mp4> [I=-14] [TP=-1.5] — two-pass loudnorm on the mix, video stream copied.
set -euo pipefail
IN="$1"; OUT="$2"; I="${3:--14}"; TP="${4:--1.5}"
M=$(ffmpeg -hide_banner -nostats -i "$IN" -af "loudnorm=I=$I:TP=$TP:LRA=11:print_format=json" -f null - 2>&1 \
  | python3 -c "import sys,json; t=sys.stdin.read(); a=t.rindex('{'); j=json.loads(t[a:t.index('}', a)+1]); print(':'.join(f'measured_{k}={j[\"input_\"+k]}' for k in ('i','tp','lra','thresh'))+f':offset={j[\"target_offset\"]}')")
ffmpeg -v error -y -i "$IN" -c:v copy -af "loudnorm=I=$I:TP=$TP:LRA=11:$M:linear=true,aresample=48000" \
  -c:a aac -b:a 192k -movflags +faststart "$OUT"
ffmpeg -hide_banner -nostats -i "$OUT" -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+(I|True peak|Peak):" | tr -s ' '
echo "wrote $OUT"

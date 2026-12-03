#!/usr/bin/env bash
# fx.sh: the ffmpeg clip effects used by the DF-style videos. Each writes a new mp4; sources are never modified.
#
#   fx.sh glitch   <in.mp4> <out.mp4>               grey banded-glitch for 0.45 s, then normal colour (H2 subject reveal)
#   fx.sh redflash <in.mp4> <out.mp4> [clipIn=0]    natural colour, hard white/deep-red duotone for the first 0.2 s (H3 author cut)
#   fx.sh grey     <in.mp4> <out.mp4>               whole clip greyscale (hue=s=0): the fan's guess / imagined scene (DF, measured 12-01)
#   fx.sh gifloop  <in.mp4> <out.mp4> [crop]        loop a Giphy mp4 to 4 s (optional ffmpeg crop=W:H:X:Y, e.g. to cut a caption)
#   fx.sh cut      <src.mp4> <out.mp4> <start> <dur> cut a clip from a source, scaled to 1080p height max (4K sources render slowly)
#
# GOTCHA: ffmpeg `split` forces ONE pixel format on both branches. Never put format=gray on a branch:
# it greys the whole clip. Use hue=s=0 instead (as below).
set -euo pipefail
cmd=${1:?}; in=${2:?}; out=${3:?}
case "$cmd" in
  glitch)
    ffmpeg -v error -y -i "$in" -filter_complex "[0]format=yuv420p,split[c][g];[g]hue=s=0,eq=contrast=1.4,geq=lum='p(X+50*gt(mod(floor(Y/26)*17+N*5\,13)\,9)*(2*mod(floor(Y/26)\,2)-1)\,Y)':cb=128:cr=128[gl];[c][gl]overlay=enable='lt(t,0.45)':format=yuv420" \
      -an -c:v libx264 -crf 18 -pix_fmt yuv420p "$out" ;;
  redflash)
    ss=${4:-0}
    ffmpeg -v error -y -ss "$ss" -i "$in" -filter_complex "[0]format=yuv420p,split[c][g];[g]hue=s=0,eq=contrast=1.8,format=rgb24,lutrgb=r='clip(val*0.45+145,0,255)':g='clip((val-95)*2.3,0,255)':b='clip((val-95)*2.3,0,255)',format=yuv420p[red];[c][red]overlay=enable='lt(t,0.2)':format=yuv420" \
      -an -c:v libx264 -crf 17 -pix_fmt yuv420p "$out" ;;
  grey)
    ffmpeg -v error -y -i "$in" -vf "hue=s=0,format=yuv420p" -an -c:v libx264 -crf 18 -pix_fmt yuv420p "$out" ;;
  gifloop)
    vf="scale=trunc(iw/2)*2:trunc(ih/2)*2"; [ -n "${4:-}" ] && vf="crop=$4,$vf"
    ffmpeg -v error -y -stream_loop 6 -i "$in" -t 4 -an -vf "$vf" -c:v libx264 -crf 18 -pix_fmt yuv420p "$out" ;;
  cut)
    ffmpeg -v error -y -ss "${4:?start}" -i "$in" -t "${5:?dur}" -an -vf "scale=-2:'min(1080,ih)'" -c:v libx264 -crf 18 -preset veryfast -pix_fmt yuv420p "$out" ;;
  *) echo "unknown fx: $cmd" >&2; exit 1 ;;
esac
# check: the first frames must not be black (some sources open on black, e.g. giorno_glare)
y=$(ffmpeg -hide_banner -i "$out" -vf "trim=end_frame=3,signalstats,metadata=print:key=lavfi.signalstats.YAVG" -f null - 2>&1 | grep -o 'YAVG=[0-9.]*' | head -1 | cut -d= -f2)
awk -v y="${y:-99}" 'BEGIN{ if (y < 25) print "WARNING: clip opens on black (YAVG " y "): set clipIn past it" }'
echo "wrote $out"

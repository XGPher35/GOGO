#!/usr/bin/env bash
# Download ONLY the part of a YouTube video we need (<=1080p, mp4) into library/sources/youtube/.
# The creator runs this (Claude doesn't download). Pick rows with tools/footage_find.py first.
# Usage:
#   tools/dl_clip.sh <url> [start-end] [label]   e.g. tools/dl_clip.sh https://youtu.be/XXXX 1:12-1:30 valentine_flag
#   tools/dl_clip.sh --id F0012 F0040 ...        rows from footage/footage_index.csv (url + shot_start/shot_end)
# No start-end = whole video (asks first if it's over 10 min). 1 s handle is added on each side of a section.
set -euo pipefail
W='/mnt/d/$JJFAD/WORK/claude_pipeline_rebuild_2026-11-30'
OUT='/mnt/d/$JJFAD/library/sources/youtube'
IDX="$W/footage/footage_index.csv"; LOG="$W/footage/downloads.csv"
MIN_FREE_GB=5; PAD=1
FMT='bv*[height<=1080][vcodec^=avc1]+ba[ext=m4a]/bv*[height<=1080]+ba/b[height<=1080]'

secs() { python3 -c "import sys;p=[float(x) for x in sys.argv[1].split(':')];s=0
for x in p: s=s*60+x
print(s)" "$1"; }

grab() {  # url section label
  local url=$1 sec=${2:-} label=${3:-}
  local free; free=$(df --output=avail -BG /mnt/d | tail -1 | tr -dc 0-9)
  (( free < MIN_FREE_GB )) && { echo "STOP: only ${free} GB free on /mnt/d (need ${MIN_FREE_GB})"; exit 3; }
  local args=(-f "$FMT" --merge-output-format mp4 --restrict-filenames --no-playlist --no-write-subs --no-embed-subs)
  local tail=""
  if [[ -n "$sec" ]]; then
    local a b; a=$(secs "${sec%-*}"); b=$(secs "${sec#*-}")
    a=$(python3 -c "print(max(0,$a-$PAD))"); b=$(python3 -c "print($b+$PAD)")
    args+=(--download-sections "*$a-$b" --force-keyframes-at-cuts)
    tail="_s${a%.*}-${b%.*}"
  else
    local dur; dur=$(yt-dlp --no-playlist --print duration "$url" 2>/dev/null | cut -d. -f1 || echo 0)
    if (( ${dur:-0} > 600 )); then read -rp "Whole video is $((dur/60)) min. Download all of it? [y/N] " ok; [[ $ok == y ]] || return 0; fi
  fi
  [[ -n "$label" ]] && tail="${tail}_${label}"
  local tmpl="$OUT/%(id)s_%(title).50s${tail}.%(ext)s"
  local file; file=$(yt-dlp "${args[@]}" -o "$tmpl" --print after_move:filepath "$url" | tail -1)
  [[ -f "$LOG" ]] || echo "date,index_id,url,section,file" > "$LOG"
  echo "$(date +%F_%T),${4:-},$url,${sec:-full},$file" >> "$LOG"
  echo "saved: $file"
}

if [[ "${1:-}" == "--id" ]]; then
  shift
  for id in "$@"; do
    row=$(python3 - "$IDX" "$id" <<'PY'
import csv,sys
for r in csv.DictReader(open(sys.argv[1])):
    if r['id']==sys.argv[2]:
        sec=f"{r['shot_start']}-{r['shot_end']}" if r.get('shot_start') and r.get('shot_end') else ''
        lab=(r.get('characters','').split(';')[0] or 'clip').strip()
        print(r['url'],sec or '-',lab,sep='\t'); break
PY
)
    [[ -z "$row" ]] && { echo "no row $id in $IDX"; continue; }
    IFS=$'\t' read -r url sec lab <<<"$row"; [[ "$sec" == "-" ]] && sec=""
    [[ -z "$url" ]] && { echo "$id has no url (already on disk?)"; continue; }
    grab "$url" "$sec" "$lab" "$id"
  done
else
  [[ $# -ge 1 ]] || { sed -n 2,8p "$0"; exit 1; }
  grab "$1" "${2:-}" "${3:-}" ""
fi
echo "Next: bash /mnt/d/\$JJFAD/WORK/clipbank_update.sh \"<saved file name>\"  (cuts it into shots + tags them)"

#!/usr/bin/env bash
# new_video.sh <slug>: scaffold plans/<slug>/ for a new DF-style Short (see PIPELINE_new_video.md)
set -euo pipefail
slug=${1:?usage: new_video.sh <slug>}
W=$(cd "$(dirname "$0")/.." && pwd); P="$W/plans/$slug"
[ -e "$P" ] && { echo "exists: $P" >&2; exit 1; }
mkdir -p "$P/public/audio" "$P/public/images" "$P/public/video" "$P/public/fonts"
cp "$W/plans/diavolo_punishment/public/fonts/"* "$P/public/fonts/"
sed -e "s#ABS_PATH#$W#g" -e "s#SLUG#$slug#g" "$W/templates/brief_dfstyle.json" > "$P/brief.json"
cp "$W/templates/script_v1.md" "$P/script_v1.md"
printf '# %s: build state\n- %s: scaffolded (tools/new_video.sh)\n' "$slug" "$(date +%F)" > "$P/HANDOFF.md"
echo "created $P; next: PIPELINE_new_video.md step 3 (script)"

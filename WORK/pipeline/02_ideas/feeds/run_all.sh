#!/usr/bin/env bash
# Usage: run_all.sh [R]   (default R = project root)
H="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
D="$H"; while [ ! -f "$D/fr_paths.py" ] && [ "$D" != / ]; do D="$(dirname "$D")"; done   # WORK/, wherever this folder sits
R="${1:-$(python3 "$D/fr_paths.py" --get root)}"
PY="$(python3 "$D/fr_paths.py" --get python)"
cd "$H" || exit 1
for s in yt_channels reddit news topics; do
  nice -n 19 "$PY" "$s.py" "$R" || echo "WARN: $s failed (continuing)" >&2
done

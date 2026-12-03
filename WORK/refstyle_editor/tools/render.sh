#!/usr/bin/env bash
# render.sh <edit.json> <out.mp4|out.png> [--still=<frame>] [--frames=a-b] [extra remotion flags]
# Wraps the edit in {"edit": ...} props and renders the RefStyle composition with this project's public dir.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
EDIT="$(realpath "$1")"; OUT="$(realpath -m "$2")"; shift 2
mkdir -p "$(dirname "$OUT")" "$HERE/.tmp"
PROPS="$HERE/.tmp/props-$$.json"
python3 -c 'import json,sys; print(json.dumps({"edit": json.load(open(sys.argv[1]))}))' "$EDIT" > "$PROPS"
cd "$HERE"
export TMPDIR="$HERE/.tmp"
MODE=render; ARGS=()
for a in "$@"; do
  case "$a" in
    --still=*) MODE=still; ARGS+=("--frame=${a#--still=}") ;;
    *) ARGS+=("$a") ;;
  esac
done
./node_modules/.bin/remotion "$MODE" src/index.ts RefStyle "$OUT" --props="$PROPS" --public-dir="$HERE/public" \
  --bundle-cache=false --log=warn "${ARGS[@]}"
rm -f "$PROPS"
echo "wrote $OUT"

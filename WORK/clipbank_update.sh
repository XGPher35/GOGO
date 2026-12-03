#!/usr/bin/env bash
# One repeatable import: discover -> index -> cut -> local-model names -> CSV.
set -euo pipefail
clipbank_update_work="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if [[ "${1:-}" == --help || "$#" -gt 1 ]]; then
  echo 'Usage: bash WORK/clipbank_update.sh [filename-or-folder]'
  echo 'Put new source videos under library/sources/. Omit the filter to process all eligible footage.'
  exit 0
fi
exec python3 "$clipbank_update_work/clipbank/progress.py" "$@"
